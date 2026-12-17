"""Reads subscription usage before a step, for the quota ceiling (R6, C47).

Only the 5-hour window counts; the weekly limit is not checked (C49).
A reading that cannot be had leaves the ceiling inactive, and the kit
records that (CA6c).
"""

import json
import os
import shlex
import subprocess
from datetime import datetime, timezone
from pathlib import Path

CLAUDE_STATE = "kit-quota.json"  # inside .git/, shared by every change


def _percent(value):
    # The CLIs report a fraction or a percentage; both become a percentage.
    value = float(value)
    return value * 100 if value <= 1 else value


def remember_claude(root, rate_limit_event):
    """Keeps the last 5-hour reading the writer's calls reported (spike S2)."""
    windows = _find(rate_limit_event, "unifiedWindows") or {}
    window = windows.get("five_hour") or {}
    if "utilization" not in window:
        return
    path = Path(root) / ".git" / CLAUDE_STATE
    path.write_text(json.dumps({"percent": _percent(window["utilization"]),
                                "resets_at": window.get("resetsAt")}), encoding="utf-8")


def claude_percent(root, now):
    path = Path(root) / ".git" / CLAUDE_STATE
    if not path.exists():
        return None, "no 5-hour reading from claude yet"
    data = json.loads(path.read_text(encoding="utf-8"))
    resets = _time(data.get("resets_at"))
    if resets and now >= resets:
        return 0.0, "the 5-hour window has reset since the last reading"
    return data["percent"], "last rate_limit_event"


def agy_percent(root, model, env=None):
    env = dict(env if env is not None else os.environ)
    argv = [*shlex.split(env.get("KIT_AGY_CMD", "agy")), "usage", "--json"]
    try:
        result = subprocess.run(argv, cwd=root, env=env, capture_output=True, text=True,
                                stdin=subprocess.DEVNULL, timeout=60)
        data = json.loads(result.stdout)
    except (subprocess.TimeoutExpired, json.JSONDecodeError, OSError):
        return None, "`agy usage --json` gave no reading"
    readings = list(_five_hour_fractions(data, model))
    if not readings:
        return None, "no 5-hour window in `agy usage --json`"
    # The tightest matching group decides.
    return max((1 - r) * 100 for r in readings), "agy usage --json"


def _five_hour_fractions(node, model):
    # Seen on AGY 1.5.32: command.data.groups[].buckets[] with
    # {"id": "gemini-5h", "window": "5h", "remaining_fraction": 0.99}.
    # Only the bucket's own id and window are read: the labels around it
    # also name the weekly buckets.
    family = model.split("-")[0].lower()
    if isinstance(node, dict):
        if "remaining_fraction" in node:
            window = str(node.get("window", "")).lower()
            bucket = str(node.get("id", "")).lower()
            if window == "5h" and (not bucket or bucket.startswith(family)):
                yield float(node["remaining_fraction"])
        for value in node.values():
            yield from _five_hour_fractions(value, model)
    elif isinstance(node, list):
        for item in node:
            yield from _five_hour_fractions(item, model)


def _find(node, key):
    if isinstance(node, dict):
        if key in node:
            return node[key]
        for value in node.values():
            found = _find(value, key)
            if found is not None:
                return found
    return None


def _time(text):
    if not text:
        return None
    if isinstance(text, (int, float)):
        return datetime.fromtimestamp(text, timezone.utc)
    try:
        return datetime.fromisoformat(str(text).replace("Z", "+00:00"))
    except ValueError:
        return None
