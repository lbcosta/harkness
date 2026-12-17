"""Runs the route of a change, one step after another (R1).

The next step is derived from the change's state and artifacts, never chosen
by an agent, so a step cannot be skipped or run out of order.
"""

import hashlib
import os
from datetime import datetime, timezone
from pathlib import Path

from kit import agents
from kit.change import ChangeError, git
from kit.state import Change

PROMPTS = Path(__file__).resolve().parent / "prompts"

SPEC_FILE = "spec.md"
APPROVAL_FILE = "approval.md"
SEAMS_HEADING = "## Code seams"


def utcnow():
    return datetime.now(timezone.utc)


def render(name, **values):
    text = (PROMPTS / f"{name}.md").read_text(encoding="utf-8")
    for key, value in values.items():
        text = text.replace("{" + key + "}", str(value))
    return text


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class Runner:
    def __init__(self, root, config, clock=utcnow, env=None):
        self.root = Path(root)
        self.config = config
        self.clock = clock
        self.env = dict(env if env is not None else os.environ)

    # ---- entry points -------------------------------------------------

    def advance(self, change_id):
        """Runs steps until the change waits for someone, stops or merges."""
        change = self._open(change_id)
        while True:
            state = change.state
            if state == "open":
                self._spec(change)
            elif state == "in-progress":
                if not self._approved(change):
                    # CA22: nothing is built without an approved spec.
                    raise ChangeError(f"change {change.id} has no valid approval; run `kit approve {change.id}`")
                return self._build(change)
            else:
                return state
            if change.state in ("waiting-approval", "stopped"):
                return change.state

    def approve(self, change_id, approver):
        change = self._open(change_id)
        if change.state != "waiting-approval":
            raise ChangeError(f"change {change.id} is {change.state}; there is nothing to approve")
        spec = change.path(SPEC_FILE)
        now = self.clock()
        # The approval names the exact spec it approves: a spec edited after
        # the approval no longer matches, and the build refuses it.
        change.path(APPROVAL_FILE).write_text(
            f"# Approval of change {change.id}\n\n"
            f"- approved by: {approver}\n"
            f"- at: {now.isoformat()}\n"
            f"- spec sha256: {sha256(spec)}\n",
            encoding="utf-8")
        change.set_state("in-progress", now)
        self._commit(change, [change.relative(APPROVAL_FILE)], f"change {change.id}: spec approved")
        return change.state

    # ---- steps --------------------------------------------------------

    def _spec(self, change):
        step = self.config.step("spec")
        spec_path = change.path(SPEC_FILE)
        while len(change.calls("spec")) < step["max_attempts"]:
            attempt = len(change.calls("spec")) + 1
            prompt = render("spec", change_id=change.id,
                            intent_path=change.relative("intent.md"),
                            spec_path=change.relative(SPEC_FILE))
            result = agents.call_claude(
                self.root, prompt, step["model"], step["effort"], step["max_turns"],
                step["allowed_tools"], step["timeout_minutes"], env=self.env)
            if result.ok:
                problem = self._spec_problem(spec_path)
                if problem:
                    result.ok, result.reason = False, problem
            change.record_call("spec", attempt, result, self.clock())
            stray = self._changed_files(exclude=[change.relative(SPEC_FILE), change.relative("metrics.json")])
            if stray:
                # The spec step may write only the spec (R30).
                self._discard()
                return self._stop(change, f"spec step changed files other than the spec: {', '.join(stray)}")
            if result.ok:
                change.set_state("waiting-approval", self.clock())
                self._commit(change, [change.relative(SPEC_FILE)], f"change {change.id}: spec")
                return
        self._stop(change, f"spec step failed {step['max_attempts']} time(s): {result.reason}")

    def _build(self, change):
        # Filled by the write, gates, verify and integrate steps (slices 3 to 5).
        raise ChangeError("the write step is not implemented yet")

    # ---- helpers ------------------------------------------------------

    def _open(self, change_id):
        change_id = f"{int(change_id):03d}"
        if git(self.root, "status", "--porcelain"):
            raise ChangeError("the working tree has uncommitted changes")
        git(self.root, "checkout", "--quiet", f"change/{change_id}")
        return Change(self.root, change_id)

    def _approved(self, change):
        approval = change.path(APPROVAL_FILE)
        spec = change.path(SPEC_FILE)
        if not approval.exists() or not spec.exists():
            return False
        return f"- spec sha256: {sha256(spec)}" in approval.read_text(encoding="utf-8")

    @staticmethod
    def _spec_problem(spec_path):
        if not spec_path.exists():
            return "the spec was not written"
        lines = [line.strip() for line in spec_path.read_text(encoding="utf-8").splitlines()]
        if SEAMS_HEADING not in lines:
            return f"the spec has no '{SEAMS_HEADING}' section"
        return ""

    def _changed_files(self, exclude=()):
        out = git(self.root, "status", "--porcelain", "--untracked-files=all", strip=False)
        paths = [line[3:] for line in out.splitlines() if line]
        return sorted(p for p in paths if p not in exclude)

    def _discard(self):
        git(self.root, "checkout", "--quiet", "--", ".")
        git(self.root, "clean", "--quiet", "-fd")

    def _stop(self, change, reason):
        change.set_state("stopped", self.clock(), reason=reason)
        self._commit(change, [], f"change {change.id}: stopped")
        return change.state

    def _commit(self, change, paths, message, trailers=()):
        git(self.root, "add", change.relative("metrics.json"), *paths)
        body = message + ("\n\n" + "\n".join(trailers) if trailers else "")
        git(self.root, "commit", "--quiet", "-m", body)
