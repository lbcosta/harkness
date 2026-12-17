import json
import unittest
from datetime import datetime, timedelta, timezone

from tests.kit.helpers import (BASE_PROJECT, agy_answer, agy_usage, approved_change, claude_answer,
                               fake_calls, finding, git, report_text)

from kit import quota
from kit.loop import path_matches

CODE = {"src/camera.py": "v1"}


def on_branch(root, name="metrics.json"):
    return git(root, "show", f"change/001:changes/001/{name}")


def metrics(root):
    return json.loads(on_branch(root))


def gh_calls(script):
    return [c["argv"] for c in fake_calls(script, agents=("gh",))]


class IntegrateTests(unittest.TestCase):
    def test_kit_pushes_opens_and_merges(self):
        # CA29: push, PR and merge come from the kit.
        root, runner, script = approved_change(self, answers=[
            ("claude", claude_answer(files=CODE)), ("agy", agy_answer())])
        self.assertEqual(runner.advance("1"), "merged")
        calls = gh_calls(script)
        self.assertEqual([c[:2] for c in calls], [["pr", "create"], ["pr", "merge"]])
        self.assertIn("--merge", calls[1])
        remote = git(root, "ls-remote", "origin", "change/001")
        self.assertTrue(remote)
        self.assertEqual(git(root, "branch", "--show-current"), "main")
        summary = metrics(root)["summary"]
        self.assertEqual(summary["writer"], ["anthropic/writer-model"])
        self.assertEqual(summary["verifiers"], ["google/gemini-verifier"])
        self.assertEqual(metrics(root)["state"], "merged")

    def test_reviewed_path_waits_for_a_human_then_merges(self):
        # CA28
        root, runner, script = approved_change(self, answers=[
            ("claude", claude_answer(files={"route.toml": "# changed by the writer\n"})),
            ("agy", agy_answer())])
        self.assertEqual(runner.advance("1"), "waiting-human")
        self.assertEqual(gh_calls(script)[0][:2], ["issue", "create"])
        self.assertIn("route.toml", metrics(root)["reviewed_paths"])
        self.assertEqual(runner.approve("1", "Leo"), "in-progress")
        self.assertEqual(runner.advance("1"), "merged")

    def test_change_outside_the_list_merges_without_a_human(self):
        # CA28, second half
        root, runner, script = approved_change(self, answers=[
            ("claude", claude_answer(files={"src/route.toml.txt": "x"})), ("agy", agy_answer())])
        self.assertEqual(runner.advance("1"), "merged")
        self.assertNotIn(["issue", "create"], [c[:2] for c in gh_calls(script)])

    def test_issue_on_stop_has_reason_and_at_most_three_excerpts(self):
        # CA6b
        files = {f"src/f{i}.py": f"line {i}\n" for i in range(5)}
        root, runner, script = approved_change(self, answers=[
            ("claude", claude_answer(files=files)),
            ("agy", agy_answer(report_text([finding(code="security:prompt-injection")])))])
        self.assertEqual(runner.advance("1"), "stopped")
        issue = [c for c in gh_calls(script) if c[:2] == ["issue", "create"]][-1]
        title, body = issue[issue.index("--title") + 1], issue[issue.index("--body") + 1]
        self.assertIn("Change 001", title)
        self.assertIn("prompt injection", body)
        self.assertEqual(body.count("```diff"), 3)

    def test_failed_merge_stops_the_change(self):
        root, runner, script = approved_change(self, answers=[
            ("claude", claude_answer(files=CODE)), ("agy", agy_answer()),
            ("gh", {"exit": 1, "stderr": "no permission"})])
        self.assertEqual(runner.advance("1"), "stopped")
        self.assertIn("merge failed", json.loads(git(root, "show", "origin/change/001:changes/001/metrics.json"))["reason"])

    def test_fixes_is_carried_to_the_summary(self):
        from kit import config
        from kit.change import new_change
        root, runner, _ = approved_change(self, answers=[
            ("claude", claude_answer(files=CODE)), ("agy", agy_answer())])
        runner.advance("1")
        settings = config.load(root)
        self.assertEqual(new_change(root, settings, "fix the camera", fixes="001"), "002")
        m = json.loads(git(root, "show", "change/002:changes/002/metrics.json"))
        self.assertEqual(m["fixes"], "001")

    def test_summary_sums_tokens_per_provider_including_unpriced_gemini(self):
        from types import SimpleNamespace
        write_answer = claude_answer(files=CODE)
        write_answer["stdout"]["usage"]["cache_creation"] = {"ephemeral_1h_input_tokens": 999}
        write_answer["stdout"]["usage"]["output_tokens_details"] = {"thinking_tokens": 50}
        write_answer["stdout"]["usage"]["service_tier"] = "standard"
        write_answer["stdout"]["usage"]["nested_tokens"] = {"ignored": 1}
        write_answer["stdout"]["usage"]["flag_tokens"] = True
        no_usage_agy = {"stdout": {"event": "result", "result": {
            "status": "SUCCESS", "response": "not a report"}}, "exit": 0}
        root, runner, _ = approved_change(self, answers=[
            ("claude", write_answer),
            ("agy", no_usage_agy),
            ("agy", agy_answer(report_text([finding()]), input_tokens=500, output_tokens=100)),
            ("claude", claude_answer(files={"src/camera.py": "v2"})),
            ("agy", agy_answer(input_tokens=1200, output_tokens=300)),
        ])
        self.assertEqual(runner.advance("1"), "merged")
        summary = metrics(root)["summary"]
        self.assertEqual(summary["cost_unknown_calls"], 3)
        self.assertEqual(summary["tokens"], {
            "anthropic": {"input_tokens": 30, "output_tokens": 15,
                          "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0},
            "google": {"input_tokens": 1700, "output_tokens": 400, "total_tokens": 2100},
        })
        # Calls without a "usage" key at all are skipped cleanly.
        fake_change = SimpleNamespace(
            cost_usd=0.0,
            metrics={"calls": [
                {"provider": "google", "step": "verify", "cost_unknown": True},
                {"provider": "google", "step": "verify", "cost_unknown": True,
                 "usage": {"input_tokens": 50, "thinking_tokens": 10, "extra": "x"}},
            ]},
        )
        self.assertEqual(runner._summary(fake_change)["tokens"],
                         {"google": {"input_tokens": 50, "thinking_tokens": 10}})


class QuotaTests(unittest.TestCase):
    def write_reading(self, root, percent, resets_in_hours=2):
        resets = datetime(2026, 12, 17, 12, 0, tzinfo=timezone.utc) + timedelta(hours=resets_in_hours)
        (root / ".git" / quota.CLAUDE_STATE).write_text(
            json.dumps({"percent": percent, "resets_at": resets.isoformat()}))

    def test_without_reading_the_ceiling_is_recorded_inactive(self):
        # CA6c
        root, runner, _ = approved_change(self, answers=[
            ("claude", claude_answer(files=CODE)), ("agy", agy_answer())])
        runner.advance("1")
        status = metrics(root)["quota_ceiling"]
        self.assertTrue(status["anthropic"].startswith("inactive"))
        self.assertTrue(status["google"].startswith("inactive"))

    def test_claude_above_ceiling_waits_then_resumes_and_counts_hours(self):
        # CA6c and M5
        root, runner, script = approved_change(self, answers=[
            ("claude", claude_answer(files=CODE)), ("agy", agy_answer())])
        self.write_reading(root, 90)
        self.assertEqual(runner.advance("1"), "waiting-quota")
        self.assertEqual(len(fake_calls(script)), 1)  # only the spec
        start = runner.clock()
        runner.clock = lambda: start + timedelta(hours=3)  # past resets_at
        self.assertEqual(runner.advance("1"), "merged")
        waits = metrics(root)["quota_waits"]
        self.assertEqual((waits[0]["provider"], waits[0]["hours"]), ("anthropic", 3.0))

    def test_weekly_usage_does_not_block(self):
        # C49: only the 5-hour window counts.
        root, runner, _ = approved_change(self)
        event = {"type": "rate_limit_event", "rate_limit_info": {"unifiedWindows": {
            "five_hour": {"utilization": 0.2, "resetsAt": "2026-12-17T14:00:00Z"},
            "seven_day": {"utilization": 0.99, "resetsAt": "2026-12-20T00:00:00Z"}}}}
        quota.remember_claude(root, event)
        percent, _ = quota.claude_percent(root, runner.clock())
        self.assertAlmostEqual(percent, 20.0)

    def test_rate_limit_event_from_the_stream_is_remembered(self):
        event = {"type": "rate_limit_event",
                 "unifiedWindows": {"five_hour": {"utilization": 0.93, "resetsAt": "2026-12-17T14:00:00Z"}}}
        answer = claude_answer(files=CODE)
        answer["stdout"] = json.dumps(event) + "\n" + json.dumps(answer["stdout"])
        root, runner, script = approved_change(self, answers=[("claude", answer), ("agy", agy_answer())])
        # The writer reported 93%; the verify step's fallback check waits for quota.
        self.assertEqual(runner.advance("1"), "waiting-quota")

    def test_gemini_above_ceiling_goes_to_the_fallback(self):
        root, runner, script = approved_change(self, answers=[
            ("claude", claude_answer(files=CODE)),
            ("agy-usage", agy_usage(0.05)),
            ("claude", claude_answer(text=report_text()))])
        self.assertEqual(runner.advance("1"), "waiting-verifier")
        self.assertNotIn("agy", [c["agent"] for c in fake_calls(script)])

    def test_agy_usage_reads_only_the_five_hour_bucket(self):
        # The group's name mentions "weekly"; only the bucket's id and window count.
        data = agy_usage(0.99, weekly_remaining=0.01)["stdout"]
        self.assertEqual(list(quota._five_hour_fractions(data, "gemini-4-neon")), [0.99])

    def test_agy_usage_ignores_other_model_families(self):
        data = agy_usage(0.99)["stdout"]
        data["command"]["data"]["groups"][0]["buckets"].append(
            {"id": "claude-5h", "window": "5h", "remaining_fraction": 0.01})
        self.assertEqual(list(quota._five_hour_fractions(data, "gemini-4-neon")), [0.99])


class PathMatchTests(unittest.TestCase):
    def test_patterns(self):
        self.assertTrue(path_matches("kit/loop.py", "kit/**"))
        self.assertTrue(path_matches(".claude/skills/a/SKILL.md", ".claude/**"))
        self.assertTrue(path_matches("AGENTS.md", "AGENTS.md"))
        self.assertTrue(path_matches("CMakeLists.txt", "CMakeLists.txt"))
        self.assertFalse(path_matches("src/AGENTS.md", "AGENTS.md"))
        self.assertFalse(path_matches("src/kit/x.py", "kit/**"))
        self.assertTrue(path_matches(".github/workflows/ci.yml", ".github/workflows/**"))
        self.assertFalse(path_matches("a/b.toml", "*.toml"))


if __name__ == "__main__":
    unittest.main()


class PublishTests(unittest.TestCase):
    def test_branch_is_on_the_remote_from_kit_new(self):
        from tests.kit.helpers import make_repo
        from kit import config
        from kit.change import new_change
        root = make_repo(self)
        new_change(root, config.load(root), "x")
        self.assertTrue(git(root, "ls-remote", "origin", "change/001"))

    def test_stopped_change_branch_is_pushed_with_its_records(self):
        # The issue points at a branch that exists on GitHub, at its last state.
        root, runner, _ = approved_change(self, answers=[
            ("claude", claude_answer(files=CODE)),
            ("agy", agy_answer(report_text([finding(code="security:prompt-injection")])))])
        self.assertEqual(runner.advance("1"), "stopped")
        remote = json.loads(git(root, "show", "origin/change/001:changes/001/metrics.json"))
        self.assertEqual(remote["state"], "stopped")

    def test_refused_push_at_kit_new_leaves_nothing_and_explains(self):
        from tests.kit.helpers import make_repo
        from kit import config
        from kit.change import ChangeError, new_change
        root = make_repo(self)
        git(root, "remote", "set-url", "origin", str(root / "missing-remote"))
        with self.assertRaises(ChangeError) as caught:
            new_change(root, config.load(root), "x")
        self.assertIn("not created", str(caught.exception))
        self.assertEqual(git(root, "branch", "--list", "change/*"), "")
        self.assertEqual(git(root, "branch", "--show-current"), "main")

    def test_private_email_refusal_gets_the_noreply_hint(self):
        from kit.forge import push_hint
        message = push_hint("remote: error: GH007: Your push would publish a private email address.")
        self.assertIn("users.noreply.github.com", message)
