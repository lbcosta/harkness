"""Calls the model CLIs headless and reads what they report.

Each call gets its model, effort and limits from route.toml, never from the
user's own settings (R9), and runs with a time limit enforced here, because
a CLI may hang without a terminal (C26).
"""

import json
import os
import shlex
import signal
import subprocess
import time
from dataclasses import dataclass, field

# No agent pushes, opens pull requests or merges: the kit does (R30).
CLAUDE_DENIED_TOOLS = [
    "Bash(git push:*)",
    "Bash(git commit:*)",
    "Bash(gh:*)",
    "WebFetch",
    "WebSearch",
]


@dataclass
class CallResult:
    agent: str
    provider: str
    model: str
    effort: str
    ok: bool
    reason: str = ""
    text: str = ""
    cost_usd: float = 0.0
    usage: dict = field(default_factory=dict)
    seconds: float = 0.0
    raw: dict = field(default_factory=dict)

    def record(self):
        return {
            "agent": self.agent, "provider": self.provider, "model": self.model,
            "effort": self.effort, "ok": self.ok, "reason": self.reason,
            "cost_usd": self.cost_usd, "usage": self.usage, "seconds": round(self.seconds, 3),
        }


def _command(agent, env):
    default = {"claude": "claude", "agy": "agy"}[agent]
    return shlex.split(env.get(f"KIT_{agent.upper()}_CMD", default))


def _run(argv, cwd, timeout_seconds, env):
    """Runs without a terminal; kills the whole process group on timeout."""
    started = time.monotonic()
    process = subprocess.Popen(argv, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               text=True, start_new_session=True)
    try:
        stdout, stderr = process.communicate(timeout=timeout_seconds)
        timed_out = False
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGKILL)
        stdout, stderr = process.communicate()
        timed_out = True
    return process.returncode, stdout, stderr, timed_out, time.monotonic() - started


def claude_argv(env, prompt, model, effort, max_turns, allowed_tools):
    settings = {
        # Spike S2 ran with the project's settings only; the sandbox is on in
        # the loop (R30). Key names to confirm on the real CLI (slice 6).
        "effortLevel": effort,
        "sandbox": {"enabled": True},
        "permissions": {"deny": CLAUDE_DENIED_TOOLS},
    }
    return [*_command("claude", env), "-p", prompt,
            "--output-format", "json",
            "--model", model,
            "--max-turns", str(max_turns),
            "--allowedTools", ",".join(allowed_tools),
            "--disallowedTools", ",".join(CLAUDE_DENIED_TOOLS),
            "--setting-sources", "project",
            "--strict-mcp-config",
            "--settings", json.dumps(settings)]


def call_claude(cwd, prompt, model, effort, max_turns, allowed_tools, timeout_minutes, env=None):
    env = dict(env if env is not None else os.environ)
    env["CLAUDE_CODE_DISABLE_AUTO_MEMORY"] = "1"
    argv = claude_argv(env, prompt, model, effort, max_turns, allowed_tools)
    code, stdout, stderr, timed_out, seconds = _run(argv, cwd, timeout_minutes * 60, env)
    result = CallResult(agent="claude", provider="anthropic", model=model, effort=effort,
                        ok=False, seconds=seconds)
    if timed_out:
        result.reason = f"time limit of {timeout_minutes} min reached"
        return result
    try:
        data = json.loads(stdout)
    except json.JSONDecodeError:
        result.reason = f"exit {code}, no JSON result: {stderr.strip()[:500]}"
        return result
    result.raw = data
    result.text = data.get("result") or ""
    result.cost_usd = float(data.get("total_cost_usd") or 0.0)
    result.usage = data.get("usage") or {}
    # A denial or a hook stop still exits 0 with subtype "success" (spike S2),
    # so the exit code alone does not say the step worked.
    denials = data.get("permission_denials") or []
    terminal = data.get("terminal_reason")
    if code != 0 or data.get("is_error"):
        result.reason = f"exit {code}, {data.get('subtype') or 'error'}, {terminal or 'no terminal_reason'}"
    elif denials:
        tools = sorted({d.get("tool_name", "?") for d in denials})
        result.reason = f"tool denied: {', '.join(tools)}"
    elif terminal != "completed":
        result.reason = f"stopped: {terminal or 'no terminal_reason'}"
    else:
        result.ok = True
    return result
