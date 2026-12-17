"""Push, pull request, merge and warning issues: done by the kit, never by an
agent (R30), with the `gh` already signed in on the machine."""

import os
import shlex
import subprocess

from kit.change import ChangeError, git

MAX_EXCERPTS = 3
EXCERPT_LINES = 40


class Forge:
    def __init__(self, root, env=None):
        self.root = root
        self.env = dict(env if env is not None else os.environ)

    def _gh(self, *args):
        argv = [*shlex.split(self.env.get("KIT_GH_CMD", "gh")), *args]
        result = subprocess.run(argv, cwd=self.root, env=self.env, capture_output=True,
                                text=True, stdin=subprocess.DEVNULL)
        if result.returncode != 0:
            raise ChangeError(f"gh {' '.join(args[:2])} failed: {result.stderr.strip()[:300]}")
        return result.stdout.strip()

    def push(self, branch):
        try:
            git(self.root, "push", "--quiet", "-u", "origin", branch)
        except ChangeError as error:
            raise ChangeError(push_hint(str(error))) from None

    def open_and_merge(self, branch, base, title, body):
        url = self._gh("pr", "create", "--base", base, "--head", branch,
                       "--title", title, "--body", body)
        url = url.splitlines()[-1] if url else ""
        self._gh("pr", "merge", url or branch, "--merge")
        return url

    def issue(self, title, body):
        return self._gh("issue", "create", "--title", title, "--body", body).splitlines()[-1]


def diff_excerpts(root, base, exclude):
    """Up to three hunks of the change's diff, for the warning issue (R6)."""
    diff = git(root, "diff", f"{base}...HEAD", "--", ".", exclude, strip=False)
    hunks, current = [], None
    for line in diff.splitlines():
        if line.startswith("diff --git"):
            name = line.split(" b/", 1)[-1]
            continue
        if line.startswith("@@"):
            current = [f"{name}", line]
            hunks.append(current)
        elif current is not None and not line.startswith(("+++", "---", "index ")):
            current.append(line)
    return ["\n".join(h[:EXCERPT_LINES]) for h in hunks[:MAX_EXCERPTS]]


def push_hint(message):
    # GitHub refuses commits made with a private e-mail (GH007). The kit does
    # not change the user's git identity; it says how to fix it.
    if "GH007" in message or "email privacy" in message:
        return (message + "\nThe commits use a private e-mail. Set the noreply address in this "
                "clone: git config user.email <id>+<login>@users.noreply.github.com "
                "(GitHub, Settings, Emails), then run the kit again.")
    return message
