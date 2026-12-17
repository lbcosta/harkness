import json
import unittest
from datetime import datetime, timezone

from tests.kit.helpers import read, git, make_repo

from kit import config
from kit.change import ChangeError, new_change

NOW = datetime(2026, 12, 17, 12, 0, tzinfo=timezone.utc)


class NewChangeTests(unittest.TestCase):
    def setUp(self):
        self.root = make_repo(self)
        self.config = config.load(self.root)

    def test_creates_folder_intent_metrics_and_branch(self):
        # CA5: the change has its own folder, on its own branch.
        change_id = new_change(self.root, self.config, "Add a camera", now=NOW)
        self.assertEqual(change_id, "001")
        folder = self.root / "changes" / "001"
        self.assertIn("Add a camera", read(self.root, "changes/001/intent.md"))
        metrics = json.loads(read(self.root, "changes/001/metrics.json"))
        self.assertEqual(metrics["state"], "open")
        self.assertEqual(metrics["created_at"], NOW.isoformat())
        self.assertEqual(metrics["route"], self.config.order)
        # The kit leaves the repository on the base branch (it reads its
        # configuration and code from there).
        self.assertEqual(git(self.root, "branch", "--show-current"), "main")
        self.assertEqual(git(self.root, "status", "--porcelain"), "")

    def test_numbers_skip_open_change_branches(self):
        # A change still on its branch keeps its number.
        new_change(self.root, self.config, "first", now=NOW)
        self.assertEqual(new_change(self.root, self.config, "second", now=NOW), "002")
        self.assertIn("change/002", git(self.root, "branch", "--list", "change/*"))

    def test_new_change_starts_from_base_branch(self):
        new_change(self.root, self.config, "first", now=NOW)
        new_change(self.root, self.config, "second", now=NOW)
        # The second branch does not carry the first change's folder.
        self.assertNotIn("changes/001", git(self.root, "ls-tree", "-r", "--name-only", "change/002"))

    def test_dirty_tree_is_refused(self):
        (self.root / "stray.txt").write_text("x")
        with self.assertRaises(ChangeError):
            new_change(self.root, self.config, "x", now=NOW)
        self.assertEqual(git(self.root, "branch", "--list", "change/*"), "")

    def test_empty_intent_is_refused(self):
        with self.assertRaises(ChangeError):
            new_change(self.root, self.config, "   ", now=NOW)


if __name__ == "__main__":
    unittest.main()
