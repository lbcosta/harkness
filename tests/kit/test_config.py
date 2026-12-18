import unittest

from tests.kit.helpers import BASE_PROJECT, BASE_ROUTE, BASE_TIERS, TEMPLATE, make_repo

from kit import config


def reorder(names):
    blocks = {}
    for block in BASE_ROUTE.split("[[steps]]")[1:]:
        name = block.split('name = "', 1)[1].split('"', 1)[0]
        blocks[name] = "[[steps]]" + block
    return "".join(blocks[name] for name in names)


class ConfigTests(unittest.TestCase):
    def load(self, route=BASE_ROUTE, project=BASE_PROJECT, tiers=BASE_TIERS):
        return config.load(make_repo(self, route, project, tiers))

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

    def test_blank_model_in_the_tier_table_is_refused(self):
        # CA9
        tiers = BASE_TIERS.replace('model = "gemini-verifier"', 'model = " "')
        self.assertRejected("each row needs a non-empty 'model'", tiers=tiers)

    def test_tier_must_be_a_positive_integer(self):
        # CA34
        route = BASE_ROUTE.replace('name = "spec"\ntier = 2', 'name = "spec"\ntier = "top"')
        self.assertRejected("step 'spec' needs tier as a positive integer", route=route)

    def test_models_come_from_the_tiers_and_providers(self):
        # CA34: each role gets the model of its provider at its tier.
        steps = self.load()
        self.assertEqual((steps.step("write")["agent"], steps.step("write")["model"]),
                         ("claude", "writer-model"))
        verify = steps.step("verify")
        self.assertEqual((verify["agent"], verify["provider"], verify["model"]),
                         ("agy", "google", "gemini-verifier"))

    def test_fallback_goes_one_tier_up_when_it_would_be_the_writers_model(self):
        # CA34, R3: the writer's provider verifies one tier up, never with the writer's model.
        verify = self.load().step("verify")
        self.assertEqual((verify["fallback_agent"], verify["fallback_model"], verify["fallback_effort"]),
                         ("claude", "fallback-model", "low"))

    def test_fallback_goes_one_tier_down_from_the_top_tier(self):
        # CA34: a tier 1 writer leaves no tier above, so the fallback takes tier 2.
        route = BASE_ROUTE.replace('name = "write"\ntier = 2', 'name = "write"\ntier = 1') \
            .replace('name = "verify"\ntier = 2', 'name = "verify"\ntier = 1')
        tiers = BASE_TIERS + '\n[[models]]\ntier = 1\nprovider = "google"\nmodel = "gemini-top"\n'
        steps = self.load(route=route, tiers=tiers)
        self.assertEqual(steps.step("write")["model"], "fallback-model")
        self.assertEqual(steps.step("verify")["fallback_model"], "writer-model")

    def test_two_models_at_one_tier_are_refused(self):
        # CA34
        tiers = BASE_TIERS + '\n[[models]]\ntier = 2\nprovider = "google"\nmodel = "gemini-other"\n'
        self.assertRejected("google has two models at tier 2", tiers=tiers)

    def test_shipped_configuration_resolves_to_the_decided_models(self):
        # CA34: the template's files give the models Leo chose on 2026-12-17.
        files = {name: (TEMPLATE / name).read_text(encoding="utf-8")
                 for name in ("route.toml", "ai-kit.toml", "model-tiers.toml")}
        steps = self.load(files["route.toml"], files["ai-kit.toml"], files["model-tiers.toml"])
        verify = steps.step("verify")
        self.assertEqual(
            (steps.step("spec")["model"], steps.step("write")["model"],
             verify["model"], verify["fallback_model"]),
            ("claude-opus-5-5", "claude-sonnet-5-5", "gemini-4-neon", "claude-opus-5-5"))

    def test_shipped_configuration_with_openai_writer_resolves_decided_models(self):
        # ADR 0017: OpenAI (Codex) as spec/write/fallback with Google (AGY) as verifier.
        files = {name: (TEMPLATE / name).read_text(encoding="utf-8")
                 for name in ("route.toml", "ai-kit.toml", "model-tiers.toml")}
        project = (files["ai-kit.toml"]
                   .replace('spec = ["anthropic"]', 'spec = ["openai"]')
                   .replace('write = ["anthropic"]', 'write = ["openai"]')
                   .replace('verify = ["google", "anthropic"]', 'verify = ["google", "openai"]'))
        steps = self.load(files["route.toml"], project, files["model-tiers.toml"])
        verify = steps.step("verify")
        self.assertEqual(
            (steps.step("spec")["model"], steps.step("write")["model"],
             verify["model"], verify["fallback_model"]),
            ("gpt-6.3-astra", "gpt-6.2-sol", "gemini-4-neon", "gpt-6.3-astra"))
        self.assertEqual(
            (steps.step("spec")["agent"], steps.step("write")["agent"],
             verify["agent"], verify["fallback_agent"]),
            ("codex", "codex", "agy", "codex"))

    def test_prices_accept_optional_cached_rate_and_reject_bool(self):
        good = (BASE_PROJECT + '\n[prices."openai-model"]\n'
                'input_usd_per_mtok = 2.0\ncached_input_usd_per_mtok = 0.1\noutput_usd_per_mtok = 10.0\n')
        self.assertEqual(self.load(project=good).project["prices"]["openai-model"]["cached_input_usd_per_mtok"], 0.1)
        bad = (BASE_PROJECT + '\n[prices."openai-model"]\n'
               'input_usd_per_mtok = true\noutput_usd_per_mtok = 10.0\n')
        self.assertRejected("non-negative numbers", project=bad)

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
