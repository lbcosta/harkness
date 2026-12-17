"""Shared fixtures for the kit's unit tests."""

import subprocess
import sys
import tempfile
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parents[2] / "template"
if str(TEMPLATE) not in sys.path:
    sys.path.insert(0, str(TEMPLATE))

from kit.negative_tests import BASE_PROJECT, BASE_ROUTE  # noqa: E402


def git(root, *args):
    return subprocess.run(["git", *args], cwd=root, check=True,
                          capture_output=True, text=True).stdout.strip()


def make_repo(test, route=BASE_ROUTE, project=BASE_PROJECT):
    folder = tempfile.TemporaryDirectory(prefix="kit-test-")
    test.addCleanup(folder.cleanup)
    root = Path(folder.name)
    git(root, "init", "--quiet", "--initial-branch=main")
    git(root, "config", "user.name", "kit tests")
    git(root, "config", "user.email", "kit@example.invalid")
    (root / "route.toml").write_text(route, encoding="utf-8")
    (root / "ai-kit.toml").write_text(project, encoding="utf-8")
    git(root, "add", ".")
    git(root, "commit", "--quiet", "-m", "setup")
    return root
