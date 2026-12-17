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
    rate_limit: dict = field(default_factory=dict)

    def record(self):
        extra = {"cost_unknown": True} if self.raw.get("cost_unknown") else {}
        return {**extra,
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


def _tool_names(rules):
    # "Edit(changes/*/spec.md)" is a permission rule for the tool "Edit". In
    # Claude Code an Edit rule also lets Write create the file at that path,
    # while a Write(path) rule is denied even on the right path (2.1.347), so
    # an Edit rule brings the Write tool with it.
    names = []
    for rule in rules:
        name = rule.split("(", 1)[0]
        for tool in ([name, "Write"] if name == "Edit" and "(" in rule else [name]):
            if tool not in names:
                names.append(tool)
    return names


def claude_argv(env, prompt, model, effort, max_turns, allowed_tools):
    settings = {
        # The sandbox is on in the loop (R30). Key name to confirm on the
        # real CLI (slice 6).
        "sandbox": {"enabled": True},
        "permissions": {"deny": CLAUDE_DENIED_TOOLS},
    }
    # stream-json carries the rate_limit_event with the 5-hour usage, which
    # the plain json result lacks (spike S2).
    return [*_command("claude", env), "-p", prompt,
            "--output-format", "stream-json", "--verbose",
            "--model", model,
            "--effort", effort,
            "--max-turns", str(max_turns),
            # Only the step's tools exist for the agent: a tool it sees but is
            # denied would end the attempt as a denial.
            "--tools", ",".join(_tool_names(allowed_tools)),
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
    data, rate_limit = {}, {}
    for line in stdout.splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(event, dict):
            continue
        if event.get("type") == "result":
            data = event
        elif event.get("type") == "rate_limit_event":
            rate_limit = event
    result.rate_limit = rate_limit
    if not data:
        result.reason = f"exit {code}, no result event: {stderr.strip()[:500]}"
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


# The verifier only reads: writing, commands, URLs and MCP are denied in the
# call itself (spike S1). Without these rules the AGY writes and runs freely.
AGY_DENY = ["write_file(*)", "command(*)", "execute_url(*)", "read_url(*)", "mcp(*)"]


def agy_argv(env, prompt, model, effort):
    settings = {"permissions": {"deny": AGY_DENY}}
    # In the AGY the effort is part of the model name (gemini-4-neon-medium).
    return [*_command("agy", env), "-p", prompt,
            "--output-format", "stream-json",
            "--model", f"{model}-{effort}",
            "--settings", json.dumps(settings)]


def parse_agy_stream(stdout):
    """Returns (final result, denied steps) from the AGY's stream-json output.

    Seen on AGY 1.5.32: the result comes as {"event": "result", "result": {...}}
    and each tool step as {"event": "step_update", "step_update": {...}}. A
    denied tool exits 0 with status SUCCESS and an empty stderr; it shows only
    as a step with state ERROR (spike S1).
    """
    final, denied = {}, []
    for line in stdout.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(event, dict):
            continue
        kind = event.get("event")
        body = event.get(kind) if isinstance(event.get(kind), dict) else event
        if body.get("state") == "ERROR":
            denied.append(body)
        if kind == "result" or "status" in body:
            final = body
    return final, denied


def agy_cost(usage, prices):
    """List-price cost, or None when the model has no price in ai-kit.toml.

    Input counts at the full price, with no cache discount (C29).
    """
    if not prices:
        return None
    return (usage.get("input_tokens", 0) * prices["input_usd_per_mtok"]
            + usage.get("output_tokens", 0) * prices["output_usd_per_mtok"]) / 1_000_000


def call_agy(cwd, prompt, model, effort, timeout_minutes, prices=None, env=None):
    env = dict(env if env is not None else os.environ)
    argv = agy_argv(env, prompt, model, effort)
    code, stdout, stderr, timed_out, seconds = _run(argv, cwd, timeout_minutes * 60, env)
    result = CallResult(agent="agy", provider="google", model=model, effort=effort,
                        ok=False, seconds=seconds)
    if timed_out:
        result.reason = f"time limit of {timeout_minutes} min reached"
        return result
    final, denied = parse_agy_stream(stdout)
    result.raw = final
    result.usage = final.get("usage") or {}
    cost = agy_cost(result.usage, prices)
    if cost is None:
        result.raw = dict(final, cost_unknown=True)
    else:
        result.cost_usd = cost
    result.text = final.get("response") or final.get("result") or final.get("text") or ""
    if code != 0 or final.get("status") != "SUCCESS":
        reason = final.get("finished_reason") or stderr.strip()[:500] or "no final event"
        result.reason = f"exit {code}, status {final.get('status')}, {reason}"
    elif denied:
        result.reason = f"{len(denied)} tool step(s) denied"
    else:
        result.ok = True
    return result
