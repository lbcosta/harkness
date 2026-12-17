"""Negative tests: prove that each lock of the loop blocks what it must (R31).

Run with `python3 -m kit.negative_tests` from the folder that holds `kit/`.
Each scenario builds a throwaway git repository with a valid configuration,
breaks one rule, runs the kit and checks that it refused and created nothing.
Exit code 1 means a lock let a scenario through (CA30).

Scenarios in this version: CA3 (configuration). The scenarios of CA6, CA8
and CA22 arrive with the steps they lock.
"""

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

KIT_PARENT = Path(__file__).resolve().parent.parent

BASE_ROUTE = """
[[steps]]
name = "spec"
agent = "claude"
model = "writer-model"
effort = "low"
max_attempts = 1
max_turns = 1
timeout_minutes = 1
allowed_tools = ["Read"]
done_when = "spec written"

[[steps]]
name = "approve"
done_when = "approved"

[[steps]]
name = "write"
agent = "claude"
model = "writer-model"
effort = "low"
max_attempts = 1
max_turns = 1
timeout_minutes = 1
allowed_tools = ["Read", "Edit"]
done_when = "written"

[[steps]]
name = "gates"
done_when = "gates pass"

[[steps]]
name = "verify"
agent = "agy"
model = "verifier-model"
effort = "low"
timeout_minutes = 1
max_rejections = 2
fallback_agent = "claude"
fallback_model = "fallback-model"
fallback_effort = "low"
done_when = "approved"

[[steps]]
name = "integrate"
done_when = "merged"
"""

BASE_PROJECT = """
[gates]
commands = [{ name = "test", run = "true" }]

[budget]
max_cost_usd = 15

[quota]
stop_at_percent = 85

[verify]
fallback_merge_wait_hours = 24

[merge]
base_branch = "main"
human_review_paths = ["route.toml"]
"""

VERIFY_START = BASE_ROUTE.index('name = "verify"') - len("[[steps]]\n")
VERIFY_END = BASE_ROUTE.index("[[steps]]", VERIFY_START + 1)


def _without_verify(route):
    return route[:VERIFY_START] + route[VERIFY_END:]


# (CA, description, change to route.toml)
SCENARIOS = [
    ("CA3", "verifier uses the writer's model",
     lambda r: r.replace('model = "verifier-model"', 'model = "writer-model"')),
    ("CA3", "verifier from the writer's provider",
     lambda r: r.replace('agent = "agy"', 'agent = "claude"')),
    ("CA3", "fallback verifier uses the writer's model",
     lambda r: r.replace('fallback_model = "fallback-model"', 'fallback_model = "writer-model"')),
    ("CA3", "verify step removed", _without_verify),
    ("CA3", "verify step switched off by a key",
     lambda r: r.replace('max_rejections = 2', 'max_rejections = 2\nenabled = false')),
    ("CA3", "verify step moved before the gates",
     lambda r: _move_verify_before_gates(r)),
]


def _move_verify_before_gates(route):
    verify = route[VERIFY_START:VERIFY_END]
    rest = _without_verify(route)
    gates = rest.index('[[steps]]\nname = "gates"')
    return rest[:gates] + verify + rest[gates:]


def _git(root, *args):
    subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)


_ROOTS = []


def _repo(route, project):
    root = Path(tempfile.mkdtemp(prefix="kit-negative-"))
    _ROOTS.append(root)
    _git(root, "init", "--quiet", "--initial-branch=main")
    _git(root, "config", "user.name", "kit negative tests")
    _git(root, "config", "user.email", "kit@example.invalid")
    (root / "route.toml").write_text(route, encoding="utf-8")
    (root / "ai-kit.toml").write_text(project, encoding="utf-8")
    _git(root, "add", ".")
    _git(root, "commit", "--quiet", "-m", "setup")
    return root


def _run_kit(root, *args):
    env = dict(os.environ, PYTHONPATH=str(KIT_PARENT))
    return subprocess.run([sys.executable, "-m", "kit", "--root", str(root), *args],
                          capture_output=True, text=True, env=env)


def _refused(root, result):
    # Refused means a non-zero exit and no change folder or branch left behind.
    branches = subprocess.run(["git", "branch", "--list", "change/*"], cwd=root,
                              capture_output=True, text=True).stdout.strip()
    return result.returncode != 0 and not (root / "changes").exists() and not branches


def main():
    try:
        return _run_scenarios()
    finally:
        for root in _ROOTS:
            shutil.rmtree(root, ignore_errors=True)


def _run_scenarios():
    baseline = _repo(BASE_ROUTE, BASE_PROJECT)
    result = _run_kit(baseline, "new", "baseline")
    if result.returncode != 0:
        print(f"FAIL baseline configuration was refused: {result.stderr.strip()}")
        return 1
    print("ok   baseline configuration accepted")

    failures = 0
    for ca, description, mutate in SCENARIOS:
        root = _repo(mutate(BASE_ROUTE), BASE_PROJECT)
        result = _run_kit(root, "new", "scenario")
        if _refused(root, result):
            print(f"ok   {ca}: {description} -> {result.stderr.strip()}")
        else:
            failures += 1
            print(f"FAIL {ca}: {description} was not refused")
    print(f"{len(SCENARIOS) - failures} of {len(SCENARIOS)} scenarios blocked")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
