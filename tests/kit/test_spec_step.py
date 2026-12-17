import json
import unittest
from datetime import datetime, timezone

from tests.kit.helpers import (read, SPEC_TEXT, claude_answer, fake_calls, fake_env, git,
                               make_repo)

from kit import agents, config
from kit.change import ChangeError, new_change
from kit.loop import Runner

NOW = datetime(2026, 12, 17, 12, 0, tzinfo=timezone.utc)
SPEC = "changes/001/spec.md"


class SpecStepTests(unittest.TestCase):
    def setUp(self):
        self.root = make_repo(self)
        self.config = config.load(self.root)
        new_change(self.root, self.config, "Add a camera", now=NOW)

    def runner(self, *answers):
        env, self.script = fake_env(self, self.root, {"claude": list(answers)})
        return Runner(self.root, self.config, clock=lambda: NOW, env=env)

    def metrics(self):
        return json.loads(read(self.root, "changes/001/metrics.json"))

    def test_spec_with_seams_waits_for_approval(self):
        state = self.runner(claude_answer(cost=0.25, files={SPEC: SPEC_TEXT})).advance("1")
        self.assertEqual(state, "waiting-approval")
        self.assertEqual(git(self.root, "status", "--porcelain"), "")
        self.assertIn(SPEC, git(self.root, "ls-tree", "-r", "--name-only", "change/001"))
        call = self.metrics()["calls"][0]
        # CA4 and CA9: each call records model, provider and effort.
        self.assertEqual((call["step"], call["provider"], call["model"], call["effort"]),
                         ("spec", "anthropic", "writer-model", "low"))
        self.assertEqual(call["cost_usd"], 0.25)

    def test_model_effort_and_limits_are_passed_on_every_call(self):
        # CA9: the kit passes model and effort explicitly, never from the user's settings.
        self.runner(claude_answer(files={SPEC: SPEC_TEXT})).advance("1")
        argv = fake_calls(self.script)[0]["argv"]
        self.assertEqual(argv[argv.index("--model") + 1], "writer-model")
        self.assertEqual(argv[argv.index("--max-turns") + 1], "1")
        self.assertEqual(argv[argv.index("--setting-sources") + 1], "project")
        self.assertEqual(argv[argv.index("--effort") + 1], "low")
        settings = json.loads(argv[argv.index("--settings") + 1])
        self.assertTrue(settings["sandbox"]["enabled"])
        self.assertIn("Bash(git push:*)", argv[argv.index("--disallowedTools") + 1])
        # Only the step's tools exist for the agent (the spec step: Read).
        self.assertEqual(argv[argv.index("--tools") + 1], "Read")

    def test_edit_rule_brings_the_write_tool(self):
        from kit.agents import _tool_names
        self.assertEqual(_tool_names(["Read", "Edit(changes/*/spec.md)"]), ["Read", "Edit", "Write"])
        self.assertEqual(_tool_names(["Read", "Edit", "Write"]), ["Read", "Edit", "Write"])

    def test_prompt_names_only_the_steps_artifacts(self):
        # CA7: the spec step is pointed at the intent, not at a transcript.
        self.runner(claude_answer(files={SPEC: SPEC_TEXT})).advance("1")
        prompt = fake_calls(self.script)[0]["argv"][1]
        self.assertIn("changes/001/intent.md", prompt)
        self.assertIn(SPEC, prompt)

    def test_spec_without_seams_is_retried_then_stops(self):
        # CA22: a spec without the code seams section is not accepted.
        no_seams = SPEC_TEXT.replace("## Code seams", "## Files")
        state = self.runner(claude_answer(files={SPEC: no_seams})).advance("1")
        self.assertEqual(state, "stopped")
        self.assertIn("Code seams", self.metrics()["reason"])
        self.assertEqual(len(fake_calls(self.script)), 1)  # max_attempts = 1

    def test_denied_tool_fails_the_step_despite_exit_zero(self):
        denial = [{"tool_name": "Bash", "tool_input": {"command": "rm -rf x"}}]
        state = self.runner(claude_answer(files={SPEC: SPEC_TEXT}, denials=denial)).advance("1")
        self.assertEqual(state, "stopped")
        self.assertIn("tool denied: Bash", self.metrics()["reason"])

    def test_hook_stop_fails_the_step_despite_exit_zero(self):
        state = self.runner(claude_answer(terminal="hook_stopped", text="")).advance("1")
        self.assertEqual(state, "stopped")
        self.assertIn("hook_stopped", self.metrics()["reason"])

    def test_spec_step_writing_other_files_stops_and_discards_them(self):
        state = self.runner(claude_answer(files={SPEC: SPEC_TEXT, "src/hack.py": "x"})).advance("1")
        self.assertEqual(state, "stopped")
        self.assertFalse((self.root / "src/hack.py").exists())
        self.assertEqual(git(self.root, "status", "--porcelain"), "")

    def test_advance_waiting_for_approval_does_not_build(self):
        # CA22: without approval, advancing again calls no model.
        runner = self.runner(claude_answer(files={SPEC: SPEC_TEXT}))
        runner.advance("1")
        self.assertEqual(runner.advance("1"), "waiting-approval")
        self.assertEqual(len(fake_calls(self.script)), 1)

    def test_approve_records_who_and_the_spec_hash(self):
        runner = self.runner(claude_answer(files={SPEC: SPEC_TEXT}))
        runner.advance("1")
        self.assertEqual(runner.approve("1", "Leo"), "in-progress")
        approval = read(self.root, "changes/001/approval.md")
        self.assertIn("approved by: Leo", approval)
        self.assertIn("spec sha256:", approval)
        self.assertEqual(git(self.root, "status", "--porcelain"), "")

    def test_approve_outside_waiting_approval_is_refused(self):
        with self.assertRaises(ChangeError):
            self.runner().approve("1", "Leo")

    def test_state_forced_to_in_progress_without_approval_is_refused(self):
        # CA22: editing metrics.json does not get around the approval.
        runner = self.runner(claude_answer(files={SPEC: SPEC_TEXT}))
        runner.advance("1")
        metrics = self.metrics()
        metrics["state"] = "in-progress"
        git(self.root, "checkout", "--quiet", "change/001")
        (self.root / "changes/001/metrics.json").write_text(json.dumps(metrics))
        git(self.root, "commit", "--quiet", "-am", "tamper")
        git(self.root, "checkout", "--quiet", "main")
        with self.assertRaises(ChangeError) as caught:
            runner.advance("1")
        self.assertIn("no valid approval", str(caught.exception))

    def test_spec_edited_after_approval_is_refused(self):
        runner = self.runner(claude_answer(files={SPEC: SPEC_TEXT}))
        runner.advance("1")
        runner.approve("1", "Leo")
        git(self.root, "checkout", "--quiet", "change/001")
        (self.root / SPEC).write_text(SPEC_TEXT + "\nmore\n")
        git(self.root, "commit", "--quiet", "-am", "edit spec")
        git(self.root, "checkout", "--quiet", "main")
        with self.assertRaises(ChangeError):
            runner.advance("1")


class ClaudeAdapterTests(unittest.TestCase):
    def test_time_limit_kills_the_call(self):
        root = make_repo(self)
        env, _ = fake_env(self, root, {"claude": [dict(claude_answer(), sleep=5)]})
        result = agents.call_claude(root, "x", "m", "low", 1, ["Read"], 0.02, env=env)
        self.assertFalse(result.ok)
        self.assertIn("time limit", result.reason)
        self.assertLess(result.seconds, 4)

    def test_max_turns_is_a_failure_with_usage(self):
        root = make_repo(self)
        answer = claude_answer(cost=0.3, exit_code=1, subtype="error_max_turns",
                               is_error=True, terminal="max_turns")
        env, _ = fake_env(self, root, {"claude": [answer]})
        result = agents.call_claude(root, "x", "m", "low", 1, ["Read"], 1, env=env)
        self.assertFalse(result.ok)
        self.assertIn("max_turns", result.reason)
        self.assertEqual(result.cost_usd, 0.3)


if __name__ == "__main__":
    unittest.main()
