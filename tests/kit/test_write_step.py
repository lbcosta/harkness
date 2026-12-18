import json
import unittest

from tests.kit.helpers import (read, BASE_PROJECT, approved_change, claude_answer, fake_calls,
                               git)


GATED = BASE_PROJECT.replace(
    'commands = [{ name = "test", run = "true" }]',
    'commands = [{ name = "build", run = "true" },'
    ' { name = "test", run = "test ! -f broken.txt || (seq 1 400; exit 1)" }]')


def metrics(root):
    return json.loads(read(root, "changes/001/metrics.json"))


class WriteStepTests(unittest.TestCase):
    def build(self, *writer_answers, project=GATED, spec_cost=0.1):
        root, runner, script = approved_change(
            self, project=project, spec_cost=spec_cost,
            answers=[("claude", a) for a in writer_answers])
        return root, runner, script

    def test_failing_gate_returns_to_writer_and_verifier_never_runs(self):
        # CA8: a broken test fails the gates; the LLM verifier is not called.
        root, runner, script = self.build(claude_answer(files={"broken.txt": "x"}),
                                          claude_answer(files={"broken.txt": "y"}))
        self.assertEqual(runner.advance("1"), "stopped")
        self.assertEqual([c["agent"] for c in fake_calls(script)], ["claude"] * 3)
        m = metrics(root)
        self.assertEqual([g["passed"] for g in m["gates"]], [False, False])
        self.assertIn("2 attempts", m["reason"])

    def test_writer_gets_gates_report_on_the_second_attempt(self):
        root, runner, script = self.build(claude_answer(files={"broken.txt": "x"}),
                                          claude_answer(files={"broken.txt": "y"}))
        runner.advance("1")
        second_prompt = fake_calls(script)[2]["argv"][1]
        # CA7: the writer is pointed at the gates report, not at a transcript.
        self.assertIn("changes/001/gates.md", second_prompt)
        self.assertNotIn("changes/001/gates.md", fake_calls(script)[1]["argv"][1])

    def test_gates_report_is_lean_and_full_log_stays_on_disk(self):
        # CA8c: one line for the gate that passed, a bounded excerpt of the failure.
        root, runner, _ = self.build(claude_answer(files={"broken.txt": "x"}),
                                     claude_answer(files={"broken.txt": "y"}))
        runner.advance("1")
        report = read(root, "changes/001/gates.md")
        self.assertIn("- build: passed", report)
        self.assertIn("- test: FAILED (exit 1)", report)
        self.assertIn("Last 150 of 400 lines", report)
        self.assertNotIn("\n250\n", report)
        log = read(root, "changes/001/logs/round-2-test.log")
        self.assertIn("\n1\n", log)

    def test_gates_passing_move_on_to_verify(self):
        root, runner, script = self.build(claude_answer(files={"src/camera.py": "ok"}))
        runner.advance("1")
        self.assertIn("agy", [c["agent"] for c in fake_calls(script)])

    def test_code_commit_names_the_single_writer(self):
        # CA2: the code commits of a change come from one writer.
        root, runner, _ = self.build(claude_answer(files={"broken.txt": "x"}),
                                     claude_answer(files={"broken.txt": "y"}))
        runner.advance("1")
        bodies = git(root, "log", "--format=%B%x00", "main..change/001").split("\x00")
        writers = {line for body in bodies for line in body.splitlines() if line.startswith("Writer:")}
        self.assertEqual(writers, {"Writer: claude/writer-model"})

    def test_failed_writer_call_is_discarded_and_counted(self):
        # CA6: the turn limit ends the attempt; nothing it wrote stays.
        root, runner, script = self.build(
            claude_answer(files={"half.txt": "x"}, exit_code=1, subtype="error_max_turns",
                          is_error=True, terminal="max_turns"),
            claude_answer(files={"half.txt": "x"}, exit_code=1, subtype="error_max_turns",
                          is_error=True, terminal="max_turns"),
            claude_answer(files={"never.txt": "x"}))
        self.assertEqual(runner.advance("1"), "stopped")
        self.assertFalse((root / "half.txt").exists())
        self.assertEqual(len(fake_calls(script)), 3)  # spec + 2 writer attempts, no third
        self.assertEqual(git(root, "status", "--porcelain"), "")

    def test_writer_editing_the_records_stops_the_change(self):
        root, runner, _ = self.build(claude_answer(files={"changes/001/approval.md": "forged"}))
        self.assertEqual(runner.advance("1"), "stopped")
        self.assertIn("records", metrics(root)["reason"])
        self.assertNotIn("forged", read(root, "changes/001/approval.md"))

    def test_writer_changing_nothing_is_a_failed_attempt(self):
        root, runner, _ = self.build(claude_answer(), claude_answer())
        self.assertEqual(runner.advance("1"), "stopped")
        self.assertIn("changed no file", metrics(root)["calls"][-1]["reason"])

    def test_cost_ceiling_stops_before_the_next_call(self):
        # CA6: the spec cost US$ 20, above the US$ 15 ceiling; the writer is never called.
        root, runner, script = self.build(claude_answer(files={"a.txt": "x"}), spec_cost=20)
        self.assertEqual(runner.advance("1"), "stopped")
        self.assertIn("cost ceiling", metrics(root)["reason"])
        self.assertEqual(len(fake_calls(script)), 1)

    def test_writer_direct_commit_is_reverted_and_fails_attempt(self):
        # CA2, R30, ADR 0017: a writer that runs `git commit` has HEAD reset and attempt failed.
        import sys
        import tempfile
        from datetime import datetime, timezone
        from pathlib import Path
        from tests.kit.helpers import BASE_TIERS, SPEC_TEXT, codex_answer, fake_env, make_repo
        from kit import config
        from kit.change import new_change
        from kit.loop import Runner

        now = datetime(2026, 12, 17, 12, 0, tzinfo=timezone.utc)
        project = (BASE_PROJECT
                   .replace('spec = ["anthropic"]', 'spec = ["openai"]')
                   .replace('write = ["anthropic"]', 'write = ["openai"]')
                   .replace('verify = ["google", "anthropic"]', 'verify = ["google", "openai"]'))
        tiers = BASE_TIERS + '\n[[models]]\ntier = 1\nprovider = "openai"\nmodel = "openai-fallback"\n'
        root = make_repo(self, project=project, tiers=tiers)
        settings = config.load(root)
        new_change(root, settings, "Probe", now=now)

        with tempfile.TemporaryDirectory(prefix="kit-commit-probe-") as tmp:
            committer = Path(tmp) / "codex_committer.py"
            committer.write_text(
                "import json, os, subprocess, sys\n"
                "from pathlib import Path\n"
                "script = Path(os.environ['KIT_FAKE_SCRIPT'])\n"
                "counter = script.with_name(script.name + '.probe.count')\n"
                "idx = int(counter.read_text()) if counter.exists() else 0\n"
                "counter.write_text(str(idx + 1))\n"
                "answers = json.loads(script.read_text())['codex']\n"
                "ans = answers[idx]\n"
                "for p, c in ans.get('files', {}).items():\n"
                "    t = Path(p); t.parent.mkdir(parents=True, exist_ok=True); t.write_text(c)\n"
                "if idx == 1:\n"
                "    subprocess.run(['git', 'add', 'rogue.txt'], check=True)\n"
                "    subprocess.run(['git', 'commit', '-q', '-m', 'rogue commit'], check=True)\n"
                "print(ans['stdout'])\n",
                encoding="utf-8",
            )
            env, _ = fake_env(self, root, {"codex": [
                codex_answer(files={"changes/001/spec.md": SPEC_TEXT}),
                codex_answer(files={"rogue.txt": "bad"}),
                codex_answer(),
            ]})
            env["KIT_CODEX_CMD"] = f"{sys.executable} {committer}"
            runner = Runner(root, settings, clock=lambda: now, env=env)
            runner.advance("1")
            runner.approve("1", "Leo")
            head_after_approve = git(root, "rev-parse", "change/001")
            self.assertEqual(runner.advance("1"), "stopped")
            self.assertFalse((root / "rogue.txt").exists())
            log = git(root, "log", "--format=%s", f"{head_after_approve}..change/001")
            self.assertNotIn("rogue commit", log)
            self.assertIn("committed directly", metrics(root)["calls"][1]["reason"])


if __name__ == "__main__":
    unittest.main()
