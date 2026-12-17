"""Creates a change: its folder, its intent and its branch (R5)."""

import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

CHANGES_DIR = "changes"
METRICS_FILE = "metrics.json"
INTENT_FILE = "intent.md"


class ChangeError(Exception):
    """The change cannot be created or advanced."""


def git(root, *args, strip=True):
    result = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)
    if result.returncode != 0:
        raise ChangeError(f"git {' '.join(args)} failed: {result.stderr.strip()}")
    return result.stdout.strip() if strip else result.stdout


def next_number(root):
    # Counts both merged changes and open change branches, so a change still
    # waiting on its branch does not get its number reused.
    folder = Path(root) / CHANGES_DIR
    numbers = [int(p.name) for p in folder.iterdir()
               if p.is_dir() and re.fullmatch(r"\d{3,}", p.name)] if folder.is_dir() else []
    for branch in git(root, "branch", "--list", "change/*", "--format=%(refname:short)").split():
        match = re.fullmatch(r"change/(\d{3,})", branch)
        if match:
            numbers.append(int(match.group(1)))
    return max(numbers, default=0) + 1


def new_change(root, config, intent, now=None, fixes=None):
    """Creates changes/NNN/ on a new branch change/NNN cut from the base branch."""
    root = Path(root)
    intent = intent.strip()
    if not intent:
        raise ChangeError("the intent is empty")
    now = now or datetime.now(timezone.utc)
    base = config.project["merge"]["base_branch"]

    if git(root, "status", "--porcelain"):
        raise ChangeError("the working tree has uncommitted changes")
    git(root, "checkout", "--quiet", base)

    number = next_number(root)
    change_id = f"{number:03d}"
    branch = f"change/{change_id}"
    git(root, "checkout", "--quiet", "-b", branch)

    folder = root / CHANGES_DIR / change_id
    folder.mkdir(parents=True)
    (folder / INTENT_FILE).write_text(f"# Change {change_id}\n\n{intent}\n", encoding="utf-8")
    metrics = {
        "change": change_id,
        "branch": branch,
        "state": "open",
        "created_at": now.isoformat(),
        "route": config.order,
        "calls": [],
        "state_history": [{"state": "open", "at": now.isoformat()}],
    }
    if fixes:
        # M4: a change that fixes or reverts a merged one names it.
        metrics["fixes"] = f"{int(fixes):03d}"
    (folder / METRICS_FILE).write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")

    git(root, "add", str(folder.relative_to(root)))
    git(root, "commit", "--quiet", "-m", f"change {change_id}: intent")
    try:
        # The branch is on GitHub from the start, so a warning issue can point
        # at it, and a push the remote refuses shows up before any model runs.
        git(root, "push", "--quiet", "-u", "origin", branch)
    except ChangeError as error:
        from kit.forge import push_hint
        git(root, "checkout", "--quiet", base)
        git(root, "branch", "--quiet", "-D", branch)
        raise ChangeError(f"change {change_id} not created: {push_hint(str(error))}") from None
    # The kit always leaves the repository on the base branch, so the next
    # run imports the kit and reads the configuration from there.
    git(root, "checkout", "--quiet", base)
    return change_id
