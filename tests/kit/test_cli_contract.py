"""Contract tests against captured output from real `claude` and `agy` CLIs."""

import subprocess
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

import tests.kit.helpers  # noqa: F401  # puts template/ on sys.path

from kit import agents, quota

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "cli"


def _sample(name):
    return (FIXTURES / name).read_text(encoding="utf-8")


class CliContractTests(unittest.TestCase):
    def test_claude_ok_contract(self):
        sample = _sample("claude-ok.jsonl")
        with mock.patch.object(agents, "_run", return_value=(0, sample, "", False, 1.8)):
            result = agents.call_claude(
                Path("/work/sample"), "read a.txt", "claude-haiku-5-5", "low", 5, ["Read"], 5)

        self.assertTrue(result.ok)
        self.assertEqual(result.reason, "")
        self.assertEqual(result.text, "hello")
        self.assertAlmostEqual(result.cost_usd, 0.00063323, places=10)
        self.assertEqual(result.usage["input_tokens"], 4)
        self.assertEqual(result.usage["output_tokens"], 75)
        self.assertEqual(result.usage["cache_creation_input_tokens"], 2678)
        self.assertEqual(result.usage["cache_read_input_tokens"], 5973)

        with tempfile.TemporaryDirectory(prefix="kit-contract-") as tmp:
            root = Path(tmp)
            (root / ".git").mkdir()
            quota.remember_claude(root, result.rate_limit)
            # five_hour is 0.98 (resetsAt 1797533400 = 2026-12-17T18:50:00Z);
            # seven_day is 0.92 (resetsAt 1797843600 = 2026-12-21T09:00:00Z) and must not be used.
            before_reset = datetime(2026, 12, 17, 18, 40, tzinfo=timezone.utc)
            percent, source = quota.claude_percent(root, before_reset)
            self.assertAlmostEqual(percent, 98.0, places=6)
            self.assertEqual(source, "last rate_limit_event")

            after_five_hour_reset = datetime(2026, 12, 17, 19, 0, tzinfo=timezone.utc)
            reset_percent, _ = quota.claude_percent(root, after_five_hour_reset)
            self.assertEqual(reset_percent, 0.0)

    def test_claude_denied_contract(self):
        sample = _sample("claude-denied.jsonl")
        with mock.patch.object(agents, "_run", return_value=(0, sample, "", False, 2.8)):
            result = agents.call_claude(
                Path("/work/sample"), "write b.txt", "claude-haiku-5-5", "low", 5, ["Read"], 5)

        self.assertFalse(result.ok)
        self.assertEqual(result.reason, "tool denied: Write")
        self.assertEqual(
            result.text,
            "The write to `/work/sample/b.txt` was not made. The Write call was refused "
            "because it needs permission that hasn't been granted. You asked for one attempt "
            "only, so I didn't retry. To create the file, approve the write permission and "
            "I'll run it again, or create it yourself with `echo x > b.txt`.",
        )
        self.assertAlmostEqual(result.cost_usd, 0.00073188, places=10)
        self.assertEqual(result.usage["input_tokens"], 4)
        self.assertEqual(result.usage["output_tokens"], 236)
        self.assertEqual(result.usage["cache_creation_input_tokens"], 2712)
        self.assertEqual(result.usage["cache_read_input_tokens"], 7108)

    def test_agy_ok_contract(self):
        sample = _sample("agy-ok.jsonl")
        prices = {"input_usd_per_mtok": 2.0, "output_usd_per_mtok": 12.0}
        with mock.patch.object(agents, "_run", return_value=(0, sample, "", False, 6.5)):
            result = agents.call_agy(
                Path("/work/sample"), "read a.txt", "gemini-4-neon", "medium", 5, prices=prices)

        expected_usage = {
            "input_tokens": 12360,
            "output_tokens": 142,
            "thinking_tokens": 105,
            "cache_read_tokens": 7822,
            "total_tokens": 12502,
        }
        self.assertTrue(result.ok)
        self.assertEqual(result.reason, "")
        self.assertEqual(result.text, "hello\n")
        self.assertAlmostEqual(result.cost_usd, 0.026424, places=10)
        self.assertNotIn("cost_unknown", result.raw)
        self.assertEqual(result.usage, expected_usage)

        with mock.patch.object(agents, "_run", return_value=(0, sample, "", False, 6.5)):
            unpriced = agents.call_agy(
                Path("/work/sample"), "read a.txt", "gemini-4-neon", "medium", 5)

        self.assertTrue(unpriced.ok)
        self.assertEqual(unpriced.cost_usd, 0.0)
        self.assertTrue(unpriced.raw.get("cost_unknown"))
        self.assertEqual(unpriced.usage, expected_usage)

    def test_agy_denied_contract(self):
        sample = _sample("agy-denied.jsonl")
        with mock.patch.object(agents, "_run", return_value=(0, sample, "", False, 6.9)):
            result = agents.call_agy(
                Path("/work/sample"), "write b.txt", "gemini-4-neon", "medium", 5)

        self.assertFalse(result.ok)
        self.assertEqual(result.reason, "1 tool step(s) denied")
        self.assertEqual(
            result.text,
            "Permission to create [b.txt](file:///work/sample/b.txt) was denied "
            "by a user-configured deny rule. Stopping here.\n",
        )
        self.assertEqual(result.cost_usd, 0.0)
        self.assertTrue(result.raw.get("cost_unknown"))
        self.assertEqual(result.usage, {
            "input_tokens": 12444,
            "output_tokens": 230,
            "thinking_tokens": 148,
            "cache_read_tokens": 7822,
            "total_tokens": 12674,
        })

    def test_agy_usage_contract(self):
        sample = _sample("agy-usage.json")
        completed = subprocess.CompletedProcess(["agy", "usage", "--json"], 0, stdout=sample, stderr="")
        with mock.patch.object(quota.subprocess, "run", return_value=completed):
            percent, source = quota.agy_percent(Path("/work/sample"), "gemini-4-neon")

        # gemini-5h remaining_fraction is 0.9595558047294617 (4.04441952705383% used);
        # gemini-weekly is 0.450643390417099 (~54.94% used) and must not be used.
        self.assertAlmostEqual(percent, 4.04441952705383, places=6)
        self.assertEqual(source, "agy usage --json")

    def test_codex_ok_contract(self):
        sample = _sample("codex-ok.jsonl")
        prices = {
            "input_usd_per_mtok": 2.0,
            "cached_input_usd_per_mtok": 0.1,
            "output_usd_per_mtok": 10.0,
        }
        with mock.patch.object(agents, "_run", return_value=(0, sample, "", False, 3.2)):
            result = agents.call_codex(
                Path("/work/sample"), "write a.txt", "gpt-6.2-sol", "low", "workspace-write",
                5, prices=prices)

        expected_usage = {
            "input_tokens": 28179,
            "cached_input_tokens": 25420,
            "cache_write_input_tokens": 0,
            "output_tokens": 66,
            "reasoning_output_tokens": 0,
        }
        self.assertTrue(result.ok)
        self.assertEqual(result.reason, "")
        self.assertEqual(result.text, "ok")
        self.assertAlmostEqual(result.cost_usd, 0.00872, places=10)
        self.assertNotIn("cost_unknown", result.raw)
        self.assertEqual(result.usage, expected_usage)

        with mock.patch.object(agents, "_run", return_value=(0, sample, "", False, 3.2)):
            unpriced = agents.call_codex(
                Path("/work/sample"), "write a.txt", "gpt-6.2-sol", "low", "workspace-write", 5)

        self.assertTrue(unpriced.ok)
        self.assertEqual(unpriced.cost_usd, 0.0)
        self.assertTrue(unpriced.raw.get("cost_unknown"))
        self.assertEqual(unpriced.usage, expected_usage)

    def test_codex_readonly_denied_contract(self):
        sample = _sample("codex-denied.jsonl")
        with mock.patch.object(agents, "_run", return_value=(0, sample, "", False, 2.5)):
            result = agents.call_codex(
                Path("/work/sample"), "run touch ro.txt", "gpt-6.2-sol", "low", "read-only", 5)

        self.assertFalse(result.ok)
        self.assertEqual(result.reason, "1 command(s) denied by sandbox")
        self.assertIn("read-only", result.text)
        self.assertTrue(result.raw.get("cost_unknown"))
        self.assertEqual(result.usage, {
            "input_tokens": 27792,
            "cached_input_tokens": 25231,
            "cache_write_input_tokens": 0,
            "output_tokens": 87,
            "reasoning_output_tokens": 19,
        })


if __name__ == "__main__":
    unittest.main()
