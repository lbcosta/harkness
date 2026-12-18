import json
import unittest
from datetime import datetime, timedelta, timezone

from tests.kit.helpers import (BASE_PROJECT, agy_answer, approved_change, claude_answer,
                               fake_calls, finding, git, report_text)

from kit import agents
from kit.change import ChangeError

CODE = {"src/camera.py": "v1"}


def metrics(root):
    # After a merge the kit is back on main; the change's records are on its branch.
    return json.loads(git(root, "show", "change/001:changes/001/metrics.json"))


def state_of(root):
    return metrics(root)["state"]


class VerifyStepTests(unittest.TestCase):
    def build(self, answers, project=BASE_PROJECT):
        return approved_change(self, project=project, answers=answers)

    def test_gemini_approval_moves_to_integrate(self):
        root, runner, script = self.build([("claude", claude_answer(files=CODE)),
                                           ("agy", agy_answer(report_text(notes=["style"])))])
        self.assertEqual(runner.advance("1"), "merged")
        m = metrics(root)
        self.assertEqual(m["verifications"][0]["verdict"], "approved")
        # CA4: the record names the verifier's model and provider.
        self.assertEqual((m["verifications"][0]["provider"], m["verifications"][0]["model"]),
                         ("google", "gemini-verifier"))
        report = git(root, "show", "change/001:changes/001/verification-1.md")
        self.assertIn("- style", report)

    def test_agy_is_called_read_only_with_effort_in_the_model_name(self):
        _, runner, script = self.build([("claude", claude_answer(files=CODE)),
                                        ("agy", agy_answer())])
        runner.advance("1")
        argv = [c for c in fake_calls(script) if c["agent"] == "agy"][0]["argv"]
        self.assertEqual(argv[argv.index("--model") + 1], "gemini-verifier-low")
        settings = json.loads(argv[argv.index("--settings") + 1])
        self.assertIn("write_file(*)", settings["permissions"]["deny"])
        self.assertIn("command(*)", settings["permissions"]["deny"])
        self.assertIn("changes/001/verify/round-1/full.diff", argv[1])

    def test_notes_alone_approve(self):
        # CA5b: a report with notes and no coded finding approves.
        root, runner, _ = self.build([("claude", claude_answer(files=CODE)),
                                      ("agy", agy_answer(report_text(notes=["long function"])))])
        runner.advance("1")
        self.assertEqual(state_of(root), "merged")

    def test_code_outside_taxonomy_rejects_the_report_and_counts_an_attempt(self):
        # CA5b
        bad = agy_answer(report_text([finding(code="style:naming")]))
        root, runner, _ = self.build([("claude", claude_answer(files=CODE)),
                                      ("agy", bad), ("agy", bad)])
        self.assertEqual(runner.advance("1"), "stopped")
        self.assertIn("not in the taxonomy", metrics(root)["reason"])
        self.assertNotIn("verifications", metrics(root))

    def test_rejection_returns_to_writer_with_the_report_and_incremental_diff(self):
        root, runner, script = self.build([
            ("claude", claude_answer(files=CODE)),
            ("agy", agy_answer(report_text([finding()]))),
            ("claude", claude_answer(files={"src/camera.py": "v2"})),
            ("agy", agy_answer())])
        runner.advance("1")
        calls = fake_calls(script)
        self.assertIn("changes/001/verification-1.md", calls[3]["argv"][1])
        second_verify = calls[4]["argv"][1]
        self.assertIn("changes/001/verify/round-2/since-last.diff", second_verify)
        since = git(root, "show", "change/001:changes/001/verify/round-2/since-last.diff")
        self.assertIn("+v2", since)
        self.assertNotIn("changes/001", since)

    def test_second_rejection_stops_without_a_third_write(self):
        # CA6 and C40
        root, runner, script = self.build([
            ("claude", claude_answer(files=CODE)),
            ("agy", agy_answer(report_text([finding()]))),
            ("claude", claude_answer(files={"src/camera.py": "v2"})),
            ("agy", agy_answer(report_text([finding(code="test:weak")]))),
            ("claude", claude_answer(files={"src/camera.py": "v3"}))])
        self.assertEqual(runner.advance("1"), "stopped")
        writes = [c for c in fake_calls(script) if c["agent"] == "claude"]
        self.assertEqual(len(writes), 3)  # spec + 2 writes
        self.assertEqual(metrics(root)["rejections"], 2)

    def test_gate_failures_do_not_use_up_attempts_of_the_next_round(self):
        project = BASE_PROJECT.replace('run = "true"', "run = \"! grep -q bad src/camera.py\"")
        root, runner, _ = self.build([
            ("claude", claude_answer(files=CODE)),
            ("agy", agy_answer(report_text([finding()]))),
            ("claude", claude_answer(files={"src/camera.py": "bad"})),
            ("claude", claude_answer(files={"src/camera.py": "v2"})),
            ("agy", agy_answer())], project=project)
        runner.advance("1")
        self.assertEqual(state_of(root), "merged")

    def test_prompt_injection_stops_at_once(self):
        # CA31 and R32
        root, runner, script = self.build([
            ("claude", claude_answer(files=CODE)),
            ("agy", agy_answer(report_text([finding(code="security:prompt-injection")])))])
        self.assertEqual(runner.advance("1"), "stopped")
        self.assertIn("prompt injection", metrics(root)["reason"])
        self.assertEqual(len(fake_calls(script)), 3)

    def test_verifier_that_writes_fails_and_its_write_is_dropped(self):
        # CA29
        root, runner, _ = self.build([
            ("claude", claude_answer(files=CODE)),
            ("agy", agy_answer(files={"src/camera.py": "tampered"})),
            ("claude", claude_answer(text=report_text())),
        ])
        runner.advance("1")
        self.assertEqual(git(root, "show", "change/001:src/camera.py"), "v1")
        self.assertIn("wrote files", metrics(root)["calls"][2]["reason"])

    def test_denied_step_in_stream_is_found(self):
        final, denied = agents.parse_agy_stream(agy_answer(denied=True)["stdout"])
        self.assertEqual(len(denied), 1)
        self.assertEqual(final["status"], "SUCCESS")

    def test_denied_step_fails_the_gemini_call_and_the_fallback_verifies(self):
        root, runner, script = self.build([
            ("claude", claude_answer(files=CODE)),
            ("agy", agy_answer(denied=True)),
            ("claude", claude_answer(text=report_text()))])
        self.assertEqual(runner.advance("1"), "waiting-verifier")
        gemini = [c for c in metrics(root)["calls"] if c["agent"] == "agy"][0]
        self.assertIn("denied", gemini["reason"])

    def test_fallback_approval_waits_for_gemini(self):
        # CA3: Gemini unavailable, another Claude model verifies; CA3b: no merge yet.
        root, runner, script = self.build([
            ("claude", claude_answer(files=CODE)),
            ("agy", agy_answer(status="ERROR", exit_code=1)),
            ("claude", claude_answer(text=report_text()))])
        self.assertEqual(runner.advance("1"), "waiting-verifier")
        fallback = fake_calls(script)[3]["argv"]
        self.assertEqual(fallback[fallback.index("--model") + 1], "fallback-model")
        self.assertEqual(fallback[fallback.index("--allowedTools") + 1], "Read,Grep,Glob")
        self.assertEqual(metrics(root)["verifications"][0]["verifier"], "fallback")

    def test_gemini_check_after_fallback_lets_the_change_go_on(self):
        root, runner, _ = self.build([
            ("claude", claude_answer(files=CODE)),
            ("agy", agy_answer(status="ERROR", exit_code=1)),
            ("claude", claude_answer(text=report_text())),
            ("agy", agy_answer())])
        runner.advance("1")
        self.assertEqual(runner.advance("1"), "merged")

    def test_wait_past_the_deadline_asks_a_human_once(self):
        # CA3b
        root, runner, _ = self.build([
            ("claude", claude_answer(files=CODE)),
            ("agy", agy_answer(status="ERROR", exit_code=1)),
            ("claude", claude_answer(text=report_text())),
            ("agy", agy_answer(status="ERROR", exit_code=1)),
            ("agy", agy_answer(status="ERROR", exit_code=1))])
        runner.advance("1")
        start = runner.clock()
        runner.clock = lambda: start + timedelta(hours=25)
        self.assertEqual(runner.advance("1"), "waiting-verifier")
        self.assertEqual(runner.advance("1"), "waiting-verifier")
        expired = [n for n in metrics(root)["notifications"] if "24 h" in n["why"]]
        self.assertEqual(len(expired), 1)
        self.assertEqual(runner.approve("1", "Leo"), "in-progress")
        self.assertEqual(metrics(root)["merge_approved"], "waiting-verifier")

    def test_false_block_mark_is_recorded(self):
        root, runner, _ = self.build([
            ("claude", claude_answer(files=CODE)),
            ("agy", agy_answer(report_text([finding()]))),
            ("claude", claude_answer(files={"src/camera.py": "v2"})),
            ("agy", agy_answer(report_text([finding()])))])
        runner.advance("1")
        runner.approve("1", "Leo", false_blocks=["V2-F1"])
        self.assertEqual(metrics(root)["false_blocks"][0]["code"], "verifier:false-block")
        with self.assertRaises(ChangeError):
            runner.approve("1", "Leo", false_blocks=["V9-F9"])

    def test_gemini_cost_uses_the_price_table(self):
        project = BASE_PROJECT + '\n[prices."gemini-verifier"]\ninput_usd_per_mtok = 2.0\noutput_usd_per_mtok = 10.0\n'
        root, runner, _ = self.build([("claude", claude_answer(files=CODE)),
                                      ("agy", agy_answer(input_tokens=1_000_000, output_tokens=100_000))],
                                     project=project)
        runner.advance("1")
        call = [c for c in metrics(root)["calls"] if c["agent"] == "agy"][0]
        self.assertAlmostEqual(call["cost_usd"], 3.0)

    def test_gemini_without_price_is_marked_cost_unknown(self):
        root, runner, _ = self.build([("claude", claude_answer(files=CODE)), ("agy", agy_answer())])
        runner.advance("1")
        call = [c for c in metrics(root)["calls"] if c["agent"] == "agy"][0]
        self.assertTrue(call["cost_unknown"])

    def _openai_setup(self, codex_answers, agy_answers):
        from tests.kit.helpers import BASE_TIERS, SPEC_TEXT, codex_answer, fake_env, make_repo
        from kit import config
        from kit.change import new_change
        from kit.loop import Runner

        now = datetime(2026, 12, 17, 12, 0, tzinfo=timezone.utc)
        project = (BASE_PROJECT
                   .replace('spec = ["anthropic"]', 'spec = ["openai"]')
                   .replace('write = ["anthropic"]', 'write = ["openai"]')
                   .replace('verify = ["google", "anthropic"]', 'verify = ["google", "openai"]')
                   + '\n[prices."openai-model"]\ninput_usd_per_mtok = 2.0\n'
                   'cached_input_usd_per_mtok = 0.1\noutput_usd_per_mtok = 10.0\n')
        tiers = BASE_TIERS + '\n[[models]]\ntier = 1\nprovider = "openai"\nmodel = "openai-fallback"\n'
        root = make_repo(self, project=project, tiers=tiers)
        settings = config.load(root)
        new_change(root, settings, "Add a camera", now=now)
        env, path = fake_env(self, root, {
            "codex": [codex_answer(files={"changes/001/spec.md": SPEC_TEXT}), *codex_answers],
            "agy": list(agy_answers),
        })
        runner = Runner(root, settings, clock=lambda: now, env=env)
        runner.advance("1")
        runner.approve("1", "Leo")
        return root, runner, path

    def test_codex_writer_with_agy_verifier_merges(self):
        from tests.kit.helpers import codex_answer
        root, runner, script = self._openai_setup(
            [codex_answer(files=CODE, input_tokens=1000, cached_input_tokens=500, output_tokens=100)],
            [agy_answer()],
        )
        self.assertEqual(runner.advance("1"), "merged")
        m = metrics(root)
        self.assertTrue(m["quota_ceiling"]["openai"].startswith("inactive"))
        self.assertEqual(m["summary"]["writer"], ["openai/openai-model"])
        self.assertEqual(m["summary"]["verifiers"], ["google/gemini-verifier"])
        codex_calls = [c for c in fake_calls(script) if c["agent"] == "codex"]
        self.assertEqual(codex_calls[1]["argv"][codex_calls[1]["argv"].index("--sandbox") + 1], "workspace-write")

    def test_codex_fallback_runs_in_readonly_sandbox_when_agy_fails(self):
        from tests.kit.helpers import codex_answer
        root, runner, script = self._openai_setup(
            [codex_answer(files=CODE), codex_answer(text=report_text())],
            [agy_answer(status="ERROR", exit_code=1)],
        )
        self.assertEqual(runner.advance("1"), "waiting-verifier")
        codex_calls = [c for c in fake_calls(script) if c["agent"] == "codex"]
        fallback_argv = codex_calls[-1]["argv"]
        self.assertEqual(fallback_argv[fallback_argv.index("--sandbox") + 1], "read-only")
        self.assertEqual(fallback_argv[fallback_argv.index("-m") + 1], "openai-fallback")
        self.assertEqual(metrics(root)["verifications"][0]["verifier"], "fallback")


if __name__ == "__main__":
    unittest.main()
