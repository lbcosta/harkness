import unittest

from tests.kit.helpers import BASE_PROJECT, BASE_ROUTE, make_repo

from kit import config


def reorder(names):
    blocks = {}
    for block in BASE_ROUTE.split("[[steps]]")[1:]:
        name = block.split('name = "', 1)[1].split('"', 1)[0]
        blocks[name] = "[[steps]]" + block
    return "".join(blocks[name] for name in names)


class ConfigTests(unittest.TestCase):
    def load(self, route=BASE_ROUTE, project=BASE_PROJECT):
        return config.load(make_repo(self, route, project))

    def assertRejected(self, message, **files):
        with self.assertRaises(config.ConfigError) as caught:
            self.load(**files)
        self.assertIn(message, str(caught.exception))

    def test_route_order_comes_from_route_file(self):
        # CA1: the order of the steps is the order written in route.toml.
        self.assertEqual(self.load().order,
                         ["spec", "approve", "write", "gates", "verify", "integrate"])

    def test_every_model_step_declares_model_and_effort(self):
        # CA9: a model step without an effort is refused.
        route = BASE_ROUTE.replace('effort = "low"\nmax_attempts = 2\nmax_turns = 1\ntimeout_minutes = 1\nallowed_tools = ["Read", "Edit"]',
                                   'max_attempts = 2\nmax_turns = 1\ntimeout_minutes = 1\nallowed_tools = ["Read", "Edit"]')
        self.assertRejected("step 'write' is missing ['effort']", route=route)

    def test_blank_model_is_refused(self):
        # CA9
        route = BASE_ROUTE.replace('model = "gemini-verifier"', 'model = " "')
        self.assertRejected("needs a non-empty 'model'", route=route)

    def test_write_cannot_run_before_approval(self):
        # R23: the route may not put the writer before the approval.
        self.assertRejected("step 'approve' must come before 'write'",
                            route=reorder(["spec", "write", "approve", "gates", "verify", "integrate"]))

    def test_gates_cannot_be_skipped_by_order(self):
        # R8: deterministic gates run before the LLM verifier.
        self.assertRejected("step 'gates' must come before 'verify'",
                            route=reorder(["spec", "approve", "write", "verify", "gates", "integrate"]))

    def test_limits_must_be_positive_integers(self):
        # R6
        route = BASE_ROUTE.replace("max_turns = 1\ntimeout_minutes = 1\nallowed_tools = [\"Read\", \"Edit\"]",
                                   "max_turns = 0\ntimeout_minutes = 1\nallowed_tools = [\"Read\", \"Edit\"]")
        self.assertRejected("step 'write' needs max_turns as a positive integer", route=route)

    def test_verify_has_no_turn_limit_key(self):
        # The AGY has no turn limit (spike S1); a max_turns on verify would be ignored, so it is refused.
        route = BASE_ROUTE.replace("max_rejections = 2", "max_rejections = 2\nmax_turns = 30")
        self.assertRejected("step 'verify' has unknown keys ['max_turns']", route=route)

    def test_project_needs_at_least_one_gate(self):
        # R8
        project = BASE_PROJECT.replace('commands = [{ name = "test", run = "true" }]', "commands = []")
        self.assertRejected("[gates] needs at least one command", project=project)

    def test_quota_threshold_cannot_pass_100(self):
        project = BASE_PROJECT.replace("stop_at_percent = 85", "stop_at_percent = 185")
        self.assertRejected("stop_at_percent must be at most 100", project=project)

    def test_missing_budget_is_refused(self):
        # R6: the cost ceiling cannot be left out.
        project = BASE_PROJECT.replace("[budget]\nmax_cost_usd = 15\n", "")
        self.assertRejected("section [budget] is required", project=project)

    def test_missing_route_file_is_reported(self):
        root = make_repo(self)
        (root / "route.toml").unlink()
        with self.assertRaises(config.ConfigError) as caught:
            config.load(root)
        self.assertIn("route.toml not found", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
