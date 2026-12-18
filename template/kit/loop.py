"""Runs the route of a change, one step after another (R1).

The next step is derived from the change's state and artifacts, never chosen
by an agent, so a step cannot be skipped or run out of order.
"""

import hashlib
import re
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from kit import agents, quota, report
from kit.forge import Forge, diff_excerpts
from kit.gates import run_gates
from kit.change import ChangeError, git
from kit.state import Change

PROMPTS = Path(__file__).resolve().parent / "prompts"

SPEC_FILE = "spec.md"
APPROVAL_FILE = "approval.md"
GATES_FILE = "gates.md"
SEAMS_HEADING = "## Code seams"


def utcnow():
    return datetime.now(timezone.utc)


def render(name, **values):
    text = (PROMPTS / f"{name}.md").read_text(encoding="utf-8")
    for key, value in values.items():
        text = text.replace("{" + key + "}", str(value))
    return text


def path_matches(path, pattern):
    """Glob match for human_review_paths: `**` crosses folders, `*` does not."""
    regex, i = "", 0
    while i < len(pattern):
        if pattern.startswith("**", i):
            regex, i = regex + ".*", i + 2
        elif pattern[i] == "*":
            regex, i = regex + "[^/]*", i + 1
        elif pattern[i] == "?":
            regex, i = regex + "[^/]", i + 1
        else:
            regex, i = regex + re.escape(pattern[i]), i + 1
    return re.fullmatch(regex, path) is not None


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _sum_tokens(calls):
    totals = {}
    for call in calls:
        usage = call.get("usage")
        provider = call.get("provider")
        if not provider or not isinstance(usage, dict):
            continue
        for key, value in usage.items():
            if key.endswith("_tokens") and isinstance(value, (int, float)) and not isinstance(value, bool):
                bucket = totals.setdefault(provider, {})
                bucket[key] = bucket.get(key, 0) + value
    return totals


class Runner:
    def __init__(self, root, config, clock=utcnow, env=None):
        self.root = Path(root)
        self.config = config
        self.clock = clock
        self.env = dict(env if env is not None else os.environ)

    # ---- entry points -------------------------------------------------

    def advance(self, change_id):
        """Runs steps until the change waits for someone, stops or merges."""
        try:
            return self._advance(change_id)
        finally:
            self._back_to_base()

    def approve(self, change_id, approver, false_blocks=()):
        try:
            return self._approve(change_id, approver, false_blocks)
        finally:
            self._back_to_base()

    def _back_to_base(self):
        base = self.config.project["merge"]["base_branch"]
        current = git(self.root, "branch", "--show-current")
        if current.startswith("change/"):
            self._publish(current)
        if current != base:
            self._discard()
            git(self.root, "checkout", "--quiet", base)

    def _publish(self, branch):
        """Pushes the change's branch so GitHub shows where it stands."""
        try:
            Forge(self.root, self.env).push(branch)
        except ChangeError as error:
            print(f"kit: warning: {error}", file=sys.stderr)

    def _advance(self, change_id):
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
            elif state == "waiting-quota":
                self._leave_quota_wait(change)
                if change.state == "waiting-quota":
                    return change.state
            elif state == "waiting-verifier":
                self._recheck_with_gemini(change)
                if change.state != "in-progress":
                    return change.state
            else:
                return state
            if change.state in ("waiting-approval", "stopped"):
                return change.state

    def _approve(self, change_id, approver, false_blocks=()):
        change = self._open(change_id)
        now = self.clock()
        if false_blocks:
            return self._mark_false_blocks(change, approver, false_blocks)
        if change.state == "waiting-approval":
            spec = change.path(SPEC_FILE)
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
        if change.state in ("waiting-verifier", "waiting-human"):
            # A human lets the merge go on: after the wait for the Gemini check
            # (R3) or because the change touches a reviewed path (R29).
            name = f"merge-approval-{change.round}.md"
            change.path(name).write_text(
                f"# Merge approval of change {change.id}\n\n"
                f"- approved by: {approver}\n- at: {now.isoformat()}\n"
                f"- state approved: {change.state}\n- commit: {git(self.root, 'rev-parse', 'HEAD')}\n",
                encoding="utf-8")
            change.metrics["merge_approved"] = change.state
            change.metrics["phase"] = "integrate"
            change.set_state("in-progress", now)
            self._commit(change, [change.relative(name)], f"change {change.id}: merge approved")
            return change.state
        raise ChangeError(f"change {change.id} is {change.state}; there is nothing to approve")

    def _mark_false_blocks(self, change, approver, false_blocks):
        known = {f["id"] for v in change.metrics.get("verifications", []) for f in v["findings"]}
        unknown = sorted(set(false_blocks) - known)
        if unknown:
            raise ChangeError(f"unknown findings: {', '.join(unknown)}")
        marks = change.metrics.setdefault("false_blocks", [])
        for finding in false_blocks:
            marks.append({"finding": finding, "code": "verifier:false-block",
                          "by": approver, "at": self.clock().isoformat()})
        change.save()
        self._commit(change, [], f"change {change.id}: verifier:false-block {', '.join(false_blocks)}")
        return change.state

    # ---- steps --------------------------------------------------------

    def _spec(self, change):
        step = self.config.step("spec")
        spec_path = change.path(SPEC_FILE)
        while len(change.calls("spec")) < step["max_attempts"]:
            if self._over_budget(change):
                return self._stop_for_budget(change)
            if self._quota_blocked(change, step["provider"]):
                return
            attempt = len(change.calls("spec")) + 1
            prompt = render("spec", change_id=change.id,
                            intent_path=change.relative("intent.md"),
                            spec_path=change.relative(SPEC_FILE))
            head_before = git(self.root, "rev-parse", "HEAD")
            result = self._call_step_agent(step, prompt, sandbox="workspace-write")
            if self._revert_direct_commits(head_before):
                result.ok, result.reason = False, "the spec agent committed directly"
                change.record_call("spec", attempt, result, self.clock())
                return self._stop(change, result.reason)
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
        steps = {"write": self._write, "gates": self._gates,
                 "verify": self._verify, "integrate": self._integrate}
        while change.state == "in-progress":
            steps[change.metrics.setdefault("phase", "write")](change)
        return change.state

    def _next_phase(self, change, after):
        # The order comes from route.toml (R1).
        order = self.config.order
        change.metrics["phase"] = order[order.index(after) + 1]
        change.save()

    def _write(self, change):
        step = self.config.step("write")
        # Gate failures count against the writer's attempts in this round;
        # verifier rejections count apart, against max_rejections (C40).
        attempts = len(change.calls("write", this_round=True))
        if attempts >= step["max_attempts"]:
            # CA6: no call beyond the limit.
            last = change.metrics.get("feedback") or "none"
            return self._stop(change, f"the writer used all {step['max_attempts']} attempts; last feedback: {last}")
        if self._over_budget(change):
            return self._stop_for_budget(change)
        if self._quota_blocked(change, step["provider"]):
            return

        feedback = change.metrics.get("feedback")
        prompt = render(
            "write", change_id=change.id,
            intent_path=change.relative("intent.md"),
            spec_path=change.relative(SPEC_FILE),
            change_folder=change.relative("") + "/",
            gate_names=", ".join(g["name"] for g in self.config.project["gates"]["commands"]),
            feedback=(f"- why the last round failed: `{feedback}`\n" if feedback else ""))
        head_before = git(self.root, "rev-parse", "HEAD")
        result = self._call_step_agent(step, prompt, sandbox="workspace-write")
        if self._revert_direct_commits(head_before):
            result.ok, result.reason = False, "the writer committed directly"

        changed = self._changed_files(exclude=[change.relative("metrics.json")])
        records = [p for p in changed if p.startswith(change.relative("") + "/")]
        if result.ok and records:
            result.ok, result.reason = False, f"the writer edited the change's records: {', '.join(records)}"
        elif result.ok and not changed:
            result.ok, result.reason = False, "the writer changed no file"
        change.record_call("write", attempts + 1, result, self.clock())

        if not result.ok:
            # A failed attempt leaves nothing behind; the next one starts clean.
            self._discard()
            change.save()
            if records:
                return self._stop(change, result.reason)
            self._commit(change, [], f"change {change.id}: write attempt {attempts + 1} failed")
            return

        self._next_phase(change, "write")
        # CA2: every code commit of the change comes from its single writer.
        self._commit(change, changed, f"change {change.id}: write attempt {attempts + 1}",
                     trailers=[f"Change: {change.id}",
                               f"Writer: {result.agent}/{result.model}"])

    def _gates(self, change):
        round_number = len(change.calls("write"))
        run = run_gates(self.root, change, self.config.project["gates"]["commands"], round_number)
        change.path(GATES_FILE).write_text(run.report, encoding="utf-8")
        change.metrics.setdefault("gates", []).append(
            {"round": round_number, "passed": run.passed, "at": self.clock().isoformat()})
        if run.passed:
            change.metrics["feedback"] = None
            self._next_phase(change, "gates")
        else:
            # CA8: a failing gate goes back to the writer; the verifier does not run.
            change.metrics["feedback"] = change.relative(GATES_FILE)
            change.metrics["phase"] = "write"
            change.save()
        self._commit(change, [change.relative(GATES_FILE), *run.logs],
                     f"change {change.id}: gates round {round_number} "
                     + ("passed" if run.passed else "failed"))

    def _verify(self, change):
        step = self.config.step("verify")
        if change.metrics.get("verify_attempts", 0) >= step["max_attempts"]:
            return self._stop(change, f"no usable verification after {step['max_attempts']} attempts: "
                                      f"{change.metrics.get('verify_problem', '')}")
        if self._over_budget(change):
            return self._stop_for_budget(change)
        if self._quota_blocked(change, step["fallback_provider"]):
            # The fallback may be needed; with its provider above the ceiling, wait.
            return
        prompt = self._verify_prompt(change)
        if self._quota_blocked(change, step["provider"], check_only=True):
            # Primary verifier above the ceiling counts as unavailable: the fallback
            # verifies and the merge waits for the primary check (R3, C20).
            result = agents.CallResult(agent=step["agent"], provider=step["provider"],
                                       model=step["model"], effort=step["effort"], ok=False,
                                       reason=f"{step['provider']} 5-hour usage above the quota ceiling")
        else:
            result = self._call_primary_verifier(change, step, prompt)
        verifier = "gemini" if step["provider"] == "google" else step["provider"]
        if not result.ok:
            # Primary quota gone or verifier failed: the fallback verifies (R3), and
            # the merge will wait for the primary provider (C20).
            result = self._call_fallback(change, step, prompt)
            verifier = "fallback"
        self._conclude_verification(change, step, result, verifier)

    def _recheck_with_gemini(self, change):
        step = self.config.step("verify")
        if self._over_budget(change):
            return self._stop_for_budget(change)
        if self._quota_blocked(change, step["provider"], check_only=True):
            result = agents.CallResult(agent=step["agent"], provider=step["provider"],
                                       model=step["model"], effort=step["effort"], ok=False,
                                       reason=f"{step['provider']} 5-hour usage above the quota ceiling")
        else:
            result = self._call_primary_verifier(change, step, self._verify_prompt(change))
        if result.ok:
            change.set_state("in-progress", self.clock())
            verifier = "gemini" if step["provider"] == "google" else step["provider"]
            return self._conclude_verification(change, step, result, verifier)
        waited = self.clock() - datetime.fromisoformat(change.metrics["waiting_verifier_since"])
        hours = self.config.project["verify"]["fallback_merge_wait_hours"]
        if waited.total_seconds() >= hours * 3600 and not change.metrics.get("verifier_wait_expired"):
            # Past the wait, a human decides with `kit approve` (R3, CA3b).
            change.metrics["verifier_wait_expired"] = self.clock().isoformat()
            self._notify(change, f"verified only by the fallback; no Gemini check after {hours} h")
        change.save()
        self._commit(change, [], f"change {change.id}: still waiting for the Gemini check")

    def _verify_prompt(self, change):
        base = self.config.project["merge"]["base_branch"]
        folder = change.path(f"verify/round-{change.round}")
        folder.mkdir(parents=True, exist_ok=True)
        exclude = f":(exclude){change.relative('')}/"
        (folder / "full.diff").write_text(
            git(self.root, "diff", f"{base}...HEAD", "--", ".", exclude, strip=False), encoding="utf-8")
        incremental = ""
        previous = change.metrics.get("verifications", [])
        if previous:
            # From the second round on, the verifier gets its last report and
            # the diff since the commit it verified (C45).
            last = previous[-1]
            (folder / "since-last.diff").write_text(
                git(self.root, "diff", last["commit"], "HEAD", "--", ".", exclude, strip=False),
                encoding="utf-8")
            incremental = (f"- your previous report: `{last['report']}`\n"
                           f"- what changed since you verified: `{change.relative(f'verify/round-{change.round}/since-last.diff')}`\n"
                           "Check first that your previous findings are fixed.\n")
        self._commit(change, [change.relative(f"verify/round-{change.round}")],
                     f"change {change.id}: verification input, round {change.round}")
        return render(
            "verify", change_id=change.id,
            intent_path=change.relative("intent.md"),
            spec_path=change.relative(SPEC_FILE),
            gates_path=change.relative(GATES_FILE),
            diff_path=change.relative(f"verify/round-{change.round}/full.diff"),
            incremental=incremental)

    def _prices_for(self, model, effort):
        prices = self.config.project.get("prices", {})
        return prices.get(f"{model}-{effort}") or prices.get(model)

    def _call_step_agent(self, step, prompt, sandbox="workspace-write", fallback=False):
        agent = step["fallback_agent" if fallback else "agent"]
        model = step["fallback_model" if fallback else "model"]
        effort = step["fallback_effort" if fallback else "effort"]
        if agent == "claude":
            max_turns = step["fallback_max_turns"] if fallback else step["max_turns"]
            tools = ["Read", "Grep", "Glob"] if fallback else step["allowed_tools"]
            result = agents.call_claude(
                self.root, prompt, model, effort, max_turns, tools,
                step["timeout_minutes"], env=self.env)
            quota.remember_claude(self.root, result.rate_limit)
            return result
        if agent == "agy":
            return agents.call_agy(
                self.root, prompt, model, effort, step["timeout_minutes"],
                prices=self._prices_for(model, effort), env=self.env)
        if agent == "codex":
            return agents.call_codex(
                self.root, prompt, model, effort, sandbox, step["timeout_minutes"],
                prices=self._prices_for(model, effort), env=self.env)
        raise ChangeError(f"unsupported agent {agent!r}")

    def _call_primary_verifier(self, change, step, prompt):
        head_before = git(self.root, "rev-parse", "HEAD")
        result = self._call_step_agent(step, prompt, sandbox="read-only", fallback=False)
        return self._after_verifier_call(change, result, head_before)

    def _call_fallback(self, change, step, prompt):
        head_before = git(self.root, "rev-parse", "HEAD")
        result = self._call_step_agent(step, prompt, sandbox="read-only", fallback=True)
        return self._after_verifier_call(change, result, head_before)

    def _after_verifier_call(self, change, result, head_before):
        if self._revert_direct_commits(head_before):
            change.save()
            result.ok, result.reason = False, "the verifier committed directly"
        else:
            written = self._changed_files(exclude=[change.relative("metrics.json")])
            if written:
                # CA29: a verifier that writes fails, and what it wrote is dropped.
                self._discard()
                change.save()
                result.ok, result.reason = False, f"the verifier wrote files: {', '.join(written)}"
        change.record_call("verify", change.metrics.get("verify_attempts", 0) + 1, result, self.clock())
        return result

    def _conclude_verification(self, change, step, result, verifier):
        findings = notes = None
        if result.ok:
            try:
                findings, notes = report.parse(result.text)
            except report.ReportError as error:
                # CA5b: a report outside the taxonomy counts as a verifier attempt.
                result.ok, problem = False, str(error)
        else:
            problem = result.reason
        if findings is None:
            change.metrics["verify_attempts"] = change.metrics.get("verify_attempts", 0) + 1
            change.metrics["verify_problem"] = problem
            change.save()
            return self._commit(change, [], f"change {change.id}: verification failed: {problem[:72]}")

        number = len(change.metrics.get("verifications", [])) + 1
        name = f"verification-{number}.md"
        label = f"{result.agent}/{result.model} ({verifier})"
        for index, finding in enumerate(findings, 1):
            finding["id"] = f"V{number}-F{index}"
        change.path(name).write_text(report.render(change.id, number, label, findings, notes),
                                     encoding="utf-8")
        change.metrics.setdefault("verifications", []).append({
            "number": number, "round": change.round, "verifier": verifier,
            "provider": result.provider, "model": result.model,
            "verdict": "rejected" if findings else "approved",
            "findings": [{"id": f["id"], "code": f["code"]} for f in findings],
            "commit": git(self.root, "rev-parse", "HEAD"),
            "report": change.relative(name),
        })
        change.metrics["verify_attempts"] = 0
        change.metrics.pop("verify_problem", None)
        paths = [change.relative(name)]

        if any(f["code"] == report.INJECTION for f in findings):
            # R32: planted instructions stop the change at once, no new round.
            self._notify(change, "the verifier reported a prompt injection")
            change.set_state("stopped", self.clock(), reason=f"prompt injection reported in {name}")
            return self._commit(change, paths, f"change {change.id}: stopped, prompt injection")
        if findings:
            change.metrics["rejections"] = change.metrics.get("rejections", 0) + 1
            if change.metrics["rejections"] >= step["max_rejections"]:
                # C40: the second rejection stops the change; no third round.
                self._notify(change, f"rejected {change.metrics['rejections']} times by the verifier")
                change.set_state("stopped", self.clock(),
                                 reason=f"rejected {change.metrics['rejections']} times; see {name}")
                return self._commit(change, paths, f"change {change.id}: stopped after rejections")
            change.metrics["round"] = change.round + 1
            change.metrics["feedback"] = change.relative(name)
            change.metrics["phase"] = "write"
            change.save()
            return self._commit(change, paths, f"change {change.id}: verification {number} rejected")
        if verifier == "fallback":
            change.metrics["waiting_verifier_since"] = self.clock().isoformat()
            change.set_state("waiting-verifier", self.clock())
            return self._commit(change, paths, f"change {change.id}: approved by the fallback, waiting for Gemini")
        self._next_phase(change, "verify")
        return self._commit(change, paths, f"change {change.id}: verification {number} approved")

    def _integrate(self, change):
        base = self.config.project["merge"]["base_branch"]
        changed = git(self.root, "diff", "--name-only", f"{base}...HEAD", "--", ".",
                      self._records_exclude(change)).splitlines()
        patterns = self.config.project["merge"]["human_review_paths"]
        reviewed = sorted(p for p in changed if any(path_matches(p, x) for x in patterns))
        if reviewed and change.metrics.get("merge_approved") != "waiting-human":
            # R29: governance, CI or dependency files wait for a human.
            change.metrics["reviewed_paths"] = reviewed
            self._notify(change, f"touches paths that need human review: {', '.join(reviewed)}")
            change.set_state("waiting-human", self.clock())
            return self._commit(change, [], f"change {change.id}: waiting for human review")

        # The merged state is recorded before the push, so the merged branch
        # carries it; a failed merge records the stop on top.
        change.metrics["merged_at"] = self.clock().isoformat()
        change.metrics["summary"] = self._summary(change)
        change.set_state("merged", self.clock())
        self._commit(change, [], f"change {change.id}: merged")
        forge = Forge(self.root, self.env)
        title = f"change {change.id}: {self._intent_line(change)}"
        body = (f"Change {change.id}, run by the kit.\n\n"
                f"- spec: `{change.relative(SPEC_FILE)}`\n"
                f"- verifications: {len(change.metrics.get('verifications', []))}\n"
                f"- cost at list price: US$ {change.cost_usd:.2f}\n")
        try:
            forge.push(change.branch)
            url = forge.open_and_merge(change.branch, base, title, body)
        except ChangeError as error:
            change.metrics.pop("merged_at", None)
            self._notify(change, f"the merge failed: {error}")
            change.set_state("stopped", self.clock(), reason=f"the merge failed: {error}")
            self._commit(change, [], f"change {change.id}: merge failed")
            try:
                forge.push(change.branch)
            except ChangeError:
                pass
            return
        change.metrics["pull_request"] = url
        git(self.root, "checkout", "--quiet", base)
        try:
            git(self.root, "pull", "--quiet", "--ff-only", "origin", base)
        except ChangeError:
            pass

    def _summary(self, change):
        calls = change.metrics["calls"]
        verifications = change.metrics.get("verifications", [])
        return {
            "cost_usd": change.cost_usd,
            "cost_unknown_calls": sum(1 for c in calls if c.get("cost_unknown")),
            "tokens": _sum_tokens(calls),
            "verification_rounds": len(verifications),
            "writer": sorted({f"{c['provider']}/{c['model']}" for c in calls if c["step"] == "write"}),
            "verifiers": sorted({f"{v['provider']}/{v['model']}" for v in verifications}),
            "quota_wait_hours": round(sum(w["hours"] for w in change.metrics.get("quota_waits", [])), 3),
            "fixes": change.metrics.get("fixes"),
        }

    def _intent_line(self, change):
        lines = [line for line in change.path("intent.md").read_text(encoding="utf-8").splitlines()
                 if line.strip() and not line.startswith("#")]
        return (lines[0] if lines else "change")[:72]

    def _records_exclude(self, change):
        return f":(exclude){change.relative('')}/"

    def _notify(self, change, why):
        """Opens the warning issue, in English, with up to three diff excerpts (R6, C33)."""
        base = self.config.project["merge"]["base_branch"]
        body = [f"The kit needs a human for change {change.id}.", "",
                f"- why: {why}", f"- state: {change.state}", f"- branch: `{change.branch}`",
                f"- records: `{change.relative('')}/`", "",
                f"To let a waiting merge go on: `python3 -m kit approve {change.id}`.",
                f"To mark a wrong finding: `python3 -m kit approve {change.id} --false-block <finding>`.", ""]
        for excerpt in diff_excerpts(self.root, base, self._records_exclude(change)):
            body += ["```diff", excerpt, "```", ""]
        entry = {"why": why, "at": self.clock().isoformat()}
        # The issue points at the branch, so it must be on GitHub first.
        self._publish(change.branch)
        try:
            entry["issue"] = Forge(self.root, self.env).issue(
                f"Change {change.id}: {why}"[:120], "\n".join(body))
        except ChangeError as error:
            entry["issue_error"] = str(error)
        change.metrics.setdefault("notifications", []).append(entry)
        change.save()

    # ---- quota ceiling (R6, C47; only the 5-hour window, C49) -----------

    def _quota_reading(self, provider):
        if provider == "anthropic":
            return quota.claude_percent(self.root, self.clock())
        if provider == "google":
            return quota.agy_percent(self.root, self.config.step("verify")["model"], env=self.env)
        return None, f"no 5-hour quota reader for {provider}"

    def _quota_blocked(self, change, provider, check_only=False):
        percent, source = self._quota_reading(provider)
        ceiling = self.config.project["quota"]["stop_at_percent"]
        status = change.metrics.setdefault("quota_ceiling", {})
        # CA6c: without a reading the ceiling is inactive, and that is recorded.
        status[provider] = ("inactive: " + source) if percent is None else f"active ({source})"
        if percent is None or percent < ceiling:
            change.save()
            return False
        if check_only:
            return True
        change.metrics["waiting_quota"] = {"provider": provider, "since": self.clock().isoformat(),
                                           "resume_state": change.state, "percent": percent}
        change.set_state("waiting-quota", self.clock(),
                         reason=f"{provider} 5-hour usage at {percent:.0f}%, ceiling {ceiling}%")
        self._commit(change, [], f"change {change.id}: waiting for {provider} quota")
        return True

    def _leave_quota_wait(self, change):
        wait = change.metrics["waiting_quota"]
        percent, _ = self._quota_reading(wait["provider"])
        if percent is not None and percent >= self.config.project["quota"]["stop_at_percent"]:
            return
        since = datetime.fromisoformat(wait["since"])
        # M5: hours blocked by quota, per provider.
        change.metrics.setdefault("quota_waits", []).append({
            "provider": wait["provider"], "from": wait["since"], "to": self.clock().isoformat(),
            "hours": round((self.clock() - since).total_seconds() / 3600, 3)})
        del change.metrics["waiting_quota"]
        change.set_state(wait["resume_state"], self.clock())
        self._commit(change, [], f"change {change.id}: quota back")

    def _over_budget(self, change):
        return change.cost_usd >= self.config.project["budget"]["max_cost_usd"]

    def _stop_for_budget(self, change):
        ceiling = self.config.project["budget"]["max_cost_usd"]
        return self._stop(change, f"cost ceiling reached: US$ {change.cost_usd:.2f} of US$ {ceiling}")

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

    def _revert_direct_commits(self, head_before):
        if git(self.root, "rev-parse", "HEAD") == head_before:
            return False
        git(self.root, "reset", "--quiet", "--hard", head_before)
        self._discard()
        return True

    def _stop(self, change, reason):
        self._notify(change, reason)
        change.set_state("stopped", self.clock(), reason=reason)
        self._commit(change, [], f"change {change.id}: stopped")
        return change.state

    def _commit(self, change, paths, message, trailers=()):
        git(self.root, "add", change.relative("metrics.json"), *paths)
        staged = subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=self.root)
        if staged.returncode == 0:
            return
        body = message + ("\n\n" + "\n".join(trailers) if trailers else "")
        git(self.root, "commit", "--quiet", "-m", body)
