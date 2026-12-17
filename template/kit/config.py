"""Loads and validates route.toml and ai-kit.toml.

Every rule that must hold before the loop runs lives here, so a bad
configuration is rejected before any model is called (CA3).
"""

import subprocess
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

ROUTE_FILE = "route.toml"
PROJECT_FILE = "ai-kit.toml"

# Which provider each agent CLI belongs to. The verifier must come from a
# different provider than the writer (R3).
AGENT_PROVIDERS = {"claude": "anthropic", "agy": "google"}

# Step kinds the kit knows how to run. "approve" and "gates" call no model.
MODEL_STEPS = {"spec", "write", "verify"}
STEP_KINDS = MODEL_STEPS | {"approve", "gates", "integrate"}

# Ordering invariants the route may not break, whatever order it declares:
# a spec is approved before anything is built (R23), deterministic gates run
# before the LLM verifier (R8), and nothing is integrated unverified (R3).
REQUIRED_BEFORE = [
    ("spec", "approve"),
    ("approve", "write"),
    ("write", "gates"),
    ("gates", "verify"),
    ("verify", "integrate"),
]

STEP_KEYS = {
    "spec": {"name", "agent", "model", "effort", "max_attempts", "max_turns",
             "timeout_minutes", "allowed_tools", "done_when"},
    "write": {"name", "agent", "model", "effort", "max_attempts", "max_turns",
              "timeout_minutes", "allowed_tools", "done_when"},
    # The AGY has no turn limit (spike S1), so verify has only a time limit.
    "verify": {"name", "agent", "model", "effort", "timeout_minutes", "max_attempts",
               "max_rejections", "fallback_agent", "fallback_model",
               "fallback_effort", "fallback_max_turns", "done_when"},
    "approve": {"name", "done_when"},
    "gates": {"name", "done_when"},
    "integrate": {"name", "done_when"},
}
REQUIRED_STEP_KEYS = {
    "spec": STEP_KEYS["spec"] - {"name"},
    "write": STEP_KEYS["write"] - {"name"},
    "verify": STEP_KEYS["verify"] - {"name"},
    "approve": {"done_when"},
    "gates": {"done_when"},
    "integrate": {"done_when"},
}

PROJECT_KEYS = {
    "gates": {"commands"},
    "budget": {"max_cost_usd"},
    "quota": {"stop_at_percent"},
    "verify": {"fallback_merge_wait_hours"},
    "merge": {"base_branch", "human_review_paths"},
}


class ConfigError(Exception):
    """The configuration breaks a rule; the loop must not start."""


@dataclass(frozen=True)
class Step:
    name: str
    settings: dict = field(default_factory=dict)

    def __getitem__(self, key):
        return self.settings[key]

    def get(self, key, default=None):
        return self.settings.get(key, default)


@dataclass(frozen=True)
class Config:
    steps: list
    project: dict

    def step(self, name):
        for step in self.steps:
            if step.name == name:
                return step
        raise KeyError(name)

    @property
    def order(self):
        return [step.name for step in self.steps]


def load(root, ref=None):
    """Reads the configuration from the working tree, or from a git ref.

    The kit reads it from the base branch: a writer that edits route.toml or
    ai-kit.toml on a change branch must not change the rules of its own run.
    """
    root = Path(root)
    if ref is None:
        route = _read(root / ROUTE_FILE)
        project = _read(root / PROJECT_FILE)
    else:
        route = _read_ref(root, ref, ROUTE_FILE)
        project = _read_ref(root, ref, PROJECT_FILE)
    steps = _validate_route(route)
    _validate_project(project)
    return Config(steps=steps, project=project)


def _read_ref(root, ref, name):
    result = subprocess.run(["git", "show", f"{ref}:{name}"], cwd=root,
                            capture_output=True, text=True)
    if result.returncode != 0:
        raise ConfigError(f"{name} not found on {ref}")
    try:
        return tomllib.loads(result.stdout)
    except tomllib.TOMLDecodeError as error:
        raise ConfigError(f"{name} on {ref}: {error}") from None


def _read(path):
    try:
        with open(path, "rb") as handle:
            return tomllib.load(handle)
    except FileNotFoundError:
        raise ConfigError(f"{path.name} not found in {path.parent}") from None
    except tomllib.TOMLDecodeError as error:
        raise ConfigError(f"{path.name}: {error}") from None


def _validate_route(route):
    unknown = set(route) - {"steps"}
    if unknown:
        raise ConfigError(f"route.toml: unknown keys {sorted(unknown)}")
    raw_steps = route.get("steps")
    if not isinstance(raw_steps, list) or not raw_steps:
        raise ConfigError("route.toml: no [[steps]] declared")

    steps = []
    for raw in raw_steps:
        name = raw.get("name")
        if name not in STEP_KINDS:
            raise ConfigError(f"route.toml: unknown step {name!r}")
        # An unknown key is an error, not a silent no-op: a key such as
        # "enabled = false" must not look like it turned a step off.
        unknown = set(raw) - STEP_KEYS[name]
        if unknown:
            raise ConfigError(f"route.toml: step {name!r} has unknown keys {sorted(unknown)}")
        missing = REQUIRED_STEP_KEYS[name] - set(raw)
        if missing:
            raise ConfigError(f"route.toml: step {name!r} is missing {sorted(missing)}")
        steps.append(Step(name=name, settings=dict(raw)))

    names = [step.name for step in steps]
    for kind in STEP_KINDS:
        if names.count(kind) == 0:
            # Removing the verify step is how one would switch verification
            # off, and R3 forbids that.
            raise ConfigError(f"route.toml: step {kind!r} is required")
        if names.count(kind) > 1:
            raise ConfigError(f"route.toml: step {kind!r} is declared twice")
    for before, after in REQUIRED_BEFORE:
        if names.index(before) > names.index(after):
            raise ConfigError(f"route.toml: step {before!r} must come before {after!r}")

    by_name = {step.name: step for step in steps}
    for name in MODEL_STEPS:
        _validate_model_step(by_name[name])
    _validate_limits(by_name)
    _validate_verifier(by_name["write"], by_name["verify"])
    return steps


def _validate_model_step(step):
    if step["agent"] not in AGENT_PROVIDERS:
        raise ConfigError(f"route.toml: step {step.name!r} uses unknown agent {step['agent']!r}")
    for key in ("model", "effort"):
        if not isinstance(step[key], str) or not step[key].strip():
            raise ConfigError(f"route.toml: step {step.name!r} needs a non-empty {key!r}")


def _validate_limits(by_name):
    checks = [
        ("spec", "max_attempts"), ("spec", "max_turns"),
        ("write", "max_attempts"), ("write", "max_turns"),
        ("verify", "max_attempts"), ("verify", "max_rejections"),
        ("verify", "fallback_max_turns"),
    ]
    for name in ("spec", "write", "verify"):
        value = by_name[name]["timeout_minutes"]
        if not isinstance(value, (int, float)) or isinstance(value, bool) or value <= 0:
            raise ConfigError(f"route.toml: step {name!r} needs timeout_minutes as a positive number")
    for name, key in checks:
        value = by_name[name][key]
        if not isinstance(value, int) or isinstance(value, bool) or value < 1:
            raise ConfigError(f"route.toml: step {name!r} needs {key} as a positive integer")
    for name in ("spec", "write"):
        tools = by_name[name]["allowed_tools"]
        if not isinstance(tools, list) or not all(isinstance(t, str) for t in tools):
            raise ConfigError(f"route.toml: step {name!r} needs allowed_tools as a list of strings")


EFFORT_SUFFIXES = ("-low", "-medium", "-high", "-xhigh", "-max")


def _base_model(model):
    # "claude-sonnet-5-5-medium" names the same model as "claude-sonnet-5-5".
    for suffix in EFFORT_SUFFIXES:
        if model.endswith(suffix):
            return model[: -len(suffix)]
    return model


def _validate_verifier(write, verify):
    # R3: another provider verifies; the fallback may share the writer's
    # provider but never its model.
    if AGENT_PROVIDERS[verify["agent"]] == AGENT_PROVIDERS[write["agent"]]:
        raise ConfigError("route.toml: the verifier must come from a different provider than the writer")
    # The AGY also serves Claude models, so the agent alone does not prove the
    # verifier is Gemini (ADR 0002).
    if verify["agent"] == "agy" and not verify["model"].startswith("gemini-"):
        raise ConfigError("route.toml: the verifier run by agy must use a Gemini model")
    if _base_model(verify["model"]) == _base_model(write["model"]):
        raise ConfigError("route.toml: the verifier must not use the writer's model")
    if verify["fallback_agent"] not in AGENT_PROVIDERS:
        raise ConfigError(f"route.toml: unknown fallback_agent {verify['fallback_agent']!r}")
    if _base_model(verify["fallback_model"]) == _base_model(write["model"]):
        raise ConfigError("route.toml: the fallback verifier must not use the writer's model")
    for key in ("fallback_model", "fallback_effort"):
        if not isinstance(verify[key], str) or not verify[key].strip():
            raise ConfigError(f"route.toml: step 'verify' needs a non-empty {key!r}")


OPTIONAL_PROJECT_SECTIONS = {"prices"}
PRICE_KEYS = {"input_usd_per_mtok", "output_usd_per_mtok"}


def _validate_project(project):
    unknown = set(project) - set(PROJECT_KEYS) - OPTIONAL_PROJECT_SECTIONS
    # [prices."<model>"] gives the list price of a model whose CLI reports
    # tokens but no dollars (the AGY). Without it, that cost is recorded as
    # unknown and left out of the ceiling and of M1.
    for model, prices in project.get("prices", {}).items():
        if not isinstance(prices, dict) or set(prices) != PRICE_KEYS:
            raise ConfigError(f"ai-kit.toml: [prices.\"{model}\"] needs exactly {sorted(PRICE_KEYS)}")
        if not all(isinstance(v, (int, float)) and v >= 0 for v in prices.values()):
            raise ConfigError(f"ai-kit.toml: [prices.\"{model}\"] values must be non-negative numbers")
    if unknown:
        raise ConfigError(f"ai-kit.toml: unknown sections {sorted(unknown)}")
    for section, keys in PROJECT_KEYS.items():
        values = project.get(section)
        if not isinstance(values, dict):
            raise ConfigError(f"ai-kit.toml: section [{section}] is required")
        unknown = set(values) - keys
        if unknown:
            raise ConfigError(f"ai-kit.toml: [{section}] has unknown keys {sorted(unknown)}")
        missing = keys - set(values)
        if missing:
            raise ConfigError(f"ai-kit.toml: [{section}] is missing {sorted(missing)}")

    commands = project["gates"]["commands"]
    if not isinstance(commands, list) or not commands:
        raise ConfigError("ai-kit.toml: [gates] needs at least one command")
    for command in commands:
        if not isinstance(command, dict) or set(command) != {"name", "run"}:
            raise ConfigError("ai-kit.toml: each gate command needs exactly 'name' and 'run'")

    for section, key in (("budget", "max_cost_usd"), ("quota", "stop_at_percent"),
                         ("verify", "fallback_merge_wait_hours")):
        value = project[section][key]
        if not isinstance(value, (int, float)) or isinstance(value, bool) or value <= 0:
            raise ConfigError(f"ai-kit.toml: [{section}] {key} must be a positive number")
    if project["quota"]["stop_at_percent"] > 100:
        raise ConfigError("ai-kit.toml: [quota] stop_at_percent must be at most 100")

    paths = project["merge"]["human_review_paths"]
    if not isinstance(paths, list) or not all(isinstance(p, str) for p in paths):
        raise ConfigError("ai-kit.toml: [merge] human_review_paths must be a list of strings")
