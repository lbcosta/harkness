"""Shared fixtures for the kit's unit tests."""

import subprocess
import sys
import tempfile
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parents[2] / "template"
if str(TEMPLATE) not in sys.path:
    sys.path.insert(0, str(TEMPLATE))

from kit.negative_tests import BASE_PROJECT, BASE_ROUTE, BASE_TIERS  # noqa: E402


def git(root, *args):
    return subprocess.run(["git", *args], cwd=root, check=True,
                          capture_output=True, text=True).stdout.strip()


def make_repo(test, route=BASE_ROUTE, project=BASE_PROJECT, tiers=BASE_TIERS):
    folder = tempfile.TemporaryDirectory(prefix="kit-test-")
    test.addCleanup(folder.cleanup)
    root = Path(folder.name)
    git(root, "init", "--quiet", "--initial-branch=main")
    git(root, "config", "user.name", "kit tests")
    git(root, "config", "user.email", "kit@example.invalid")
    (root / "route.toml").write_text(route, encoding="utf-8")
    (root / "ai-kit.toml").write_text(project, encoding="utf-8")
    (root / "model-tiers.toml").write_text(tiers, encoding="utf-8")
    git(root, "add", ".")
    git(root, "commit", "--quiet", "-m", "setup")
    origin = tempfile.TemporaryDirectory(prefix="kit-origin-")
    test.addCleanup(origin.cleanup)
    git(Path(origin.name), "init", "--quiet", "--bare")
    git(root, "remote", "add", "origin", origin.name)
    git(root, "push", "--quiet", "origin", "main")
    return root


SPEC_TEXT = "# Spec\n\n## Goal\nx\n\n## Acceptance criteria\n1. x\n\n## Code seams\n- src/a.py\n\n## Out of scope\n- y\n"


def claude_answer(cost=0.1, files=None, terminal="completed", denials=None, exit_code=0,
                  subtype="success", is_error=False, text="done"):
    return {
        "files": files or {},
        "exit": exit_code,
        "stdout": {
            "type": "result", "subtype": subtype, "is_error": is_error,
            "terminal_reason": terminal, "total_cost_usd": cost, "result": text,
            "usage": {"input_tokens": 10, "output_tokens": 5,
                      "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0},
            "permission_denials": denials or [],
        },
    }


def fake_env(test, root, script):
    """Points the kit at the fake model with the given answers."""
    import json
    import os
    folder = tempfile.TemporaryDirectory(prefix="kit-fake-")
    test.addCleanup(folder.cleanup)
    path = Path(folder.name) / "script.json"
    path.write_text(json.dumps(script), encoding="utf-8")
    env = dict(os.environ)
    env["PYTHONPATH"] = str(TEMPLATE)
    env["KIT_FAKE_SCRIPT"] = str(path)
    env["KIT_CLAUDE_CMD"] = f"{sys.executable} -m kit.fake_model claude"
    env["KIT_AGY_CMD"] = f"{sys.executable} -m kit.fake_model agy"
    env["KIT_CODEX_CMD"] = f"{sys.executable} -m kit.fake_model codex"
    env["KIT_GH_CMD"] = f"{sys.executable} -m kit.fake_model gh"
    return env, path


def fake_calls(script_path, agents=("claude", "agy", "codex")):
    """Model calls in order; forge (gh) and usage readings only when asked."""
    import json
    log = script_path.with_name(script_path.name + ".calls.jsonl")
    if not log.exists():
        return []
    calls = [json.loads(line) for line in log.read_text().splitlines()]
    return [c for c in calls if c["agent"] in agents]


def approved_change(test, project=None, spec_cost=0.1, answers=()):
    """A repository with change 001 approved and ready to build."""
    from datetime import datetime, timezone

    from kit import config
    from kit.change import new_change
    from kit.loop import Runner

    now = datetime(2026, 12, 17, 12, 0, tzinfo=timezone.utc)
    root = make_repo(test, project=project or BASE_PROJECT)
    settings = config.load(root)
    new_change(root, settings, "Add a camera", now=now)
    script = {"claude": [claude_answer(cost=spec_cost, files={"changes/001/spec.md": SPEC_TEXT})]}
    for agent, answer in answers:
        script.setdefault(agent, []).append(answer)
    env, path = fake_env(test, root, script)
    runner = Runner(root, settings, clock=lambda: now, env=env)
    runner.advance("1")
    runner.approve("1", "Leo")
    return root, runner, path


def report_text(findings=(), notes=()):
    import json
    return "Here is my report.\n```json\n" + json.dumps(
        {"findings": list(findings), "notes": list(notes)}) + "\n```\n"


def codex_answer(text="done", files=None, exit_code=0, input_tokens=100, cached_input_tokens=50,
                 output_tokens=20, denied=False, failed=False, sleep=0):
    """A `codex exec --json` run, in the shape codex-cli 0.179.0 prints."""
    import json
    events = [
        {"type": "thread.started", "thread_id": "00000000-0000-0000-0000-000000000001"},
        {"type": "turn.started"},
        {"type": "item.completed",
         "item": {"id": "item_0", "type": "agent_message", "text": "working", "phase": "commentary"}},
    ]
    if denied:
        events.append({"type": "item.completed",
                       "item": {"id": "item_1", "type": "command_execution",
                                "command": "/bin/bash -lc 'touch x'",
                                "aggregated_output": "Command denied by sandbox",
                                "exit_code": 1, "status": "failed"}})
    events.append({"type": "item.completed",
                   "item": {"id": "item_2", "type": "agent_message",
                            "text": text, "phase": "final_answer"}})
    if failed:
        events.append({"type": "turn.failed", "error": {"message": "failed"}})
    else:
        events.append({"type": "turn.completed",
                       "usage": {"input_tokens": input_tokens,
                                 "cached_input_tokens": cached_input_tokens,
                                 "cache_write_input_tokens": 0,
                                 "output_tokens": output_tokens,
                                 "reasoning_output_tokens": 0}})
    return {"stdout": "\n".join(json.dumps(e) for e in events), "exit": exit_code,
            "files": files or {}, "sleep": sleep}


def agy_answer(text=None, status="SUCCESS", exit_code=0, denied=False, files=None,
               input_tokens=1000, output_tokens=200, sleep=0):
    """An `agy -p --output-format stream-json` run, in the shape AGY 1.5.32 prints."""
    import json
    events = [{"event": "step_update",
               "step_update": {"tool": "read_file", "state": "DONE"}}]
    if denied:
        events.append({"event": "step_update",
                       "step_update": {"tool": "write_file", "state": "ERROR",
                                       "message": "Matches user-configured deny rule"}})
    events.append({"event": "result", "result": {
        "status": status, "finished_reason": "stop",
        "usage": {"input_tokens": input_tokens, "output_tokens": output_tokens,
                  "total_tokens": input_tokens + output_tokens},
        "response": report_text() if text is None else text}})
    return {"stdout": "\n".join(json.dumps(e) for e in events), "exit": exit_code,
            "files": files or {}, "sleep": sleep}


def agy_usage(five_hour_remaining, weekly_remaining=0.9):
    """`agy usage --json` in the shape AGY 1.5.32 prints."""
    return {"stdout": {"command": {"data": {"groups": [{
        "name": "Gemini models (weekly and 5-hour limits)",
        "buckets": [
            {"id": "gemini-5h", "window": "5h", "remaining_fraction": five_hour_remaining},
            {"id": "gemini-weekly", "window": "weekly", "remaining_fraction": weekly_remaining},
        ]}]}}}}


def finding(code="code:defect", summary="wrong"):
    return {"code": code, "file": "src/a.py", "line": 3, "summary": summary, "evidence": "e"}


def read(root, path, branch="change/001"):
    """A file as the change branch holds it; the kit leaves the repo on main."""
    return git(root, "show", f"{branch}:{path}")
