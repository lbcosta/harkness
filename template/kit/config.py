"""Loads and validates route.toml, ai-kit.toml and model-tiers.toml.

Every rule that must hold before the loop runs lives here, so a bad
configuration is rejected before any model is called (CA3).

route.toml names a tier per model step, never a model. ai-kit.toml names
the providers the project chose for each role, and model-tiers.toml says
which model each provider has at each tier. The kit resolves the model of
each step from the three files (R34, ADR 0015).
"""

import subprocess
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

ROUTE_FILE = "route.toml"
PROJECT_FILE = "ai-kit.toml"
TIERS_FILE = "model-tiers.toml"

PROVIDERS = {"anthropic", "google", "openai"}

# The CLI the kit drives for each provider in each role. A provider with no
# entry may be listed in model-tiers.toml but not chosen for that role until
# the kit has an adapter for it, proved by a spike (ADR 0015, ADR 0017).
ROLE_AGENTS = {
    "spec": {"anthropic": "claude", "openai": "codex"},
    "write": {"anthropic": "claude", "openai": "codex"},
    "verify": {"google": "agy", "openai": "codex"},
    "fallback": {"anthropic": "claude", "openai": "codex"},
}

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
    "spec": {"name", "tier", "effort", "max_attempts", "max_turns",
             "timeout_minutes", "allowed_tools", "done_when"},
    "write": {"name", "tier", "effort", "max_attempts", "max_turns",
              "timeout_minutes", "allowed_tools", "done_when"},
    # The AGY has no turn limit (spike S1), so verify has only a time limit.
    "verify": {"name", "tier", "effort", "timeout_minutes", "max_attempts",
               "max_rejections", "fallback_max_turns", "done_when"},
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
    "providers": {"spec", "write", "verify"},
}

TIER_ROW_KEYS = {"tier", "provider", "model"}
TIER_ROW_OPTIONAL = {"checked", "source", "note"}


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
        tiers = _read(root / TIERS_FILE)
    else:
        route = _read_ref(root, ref, ROUTE_FILE)
        project = _read_ref(root, ref, PROJECT_FILE)
        tiers = _read_ref(root, ref, TIERS_FILE)
    steps = _validate_route(route)
    _validate_project(project)
    table = _validate_tiers(tiers)
    steps = _resolve(steps, project["providers"], table)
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
    return steps


def _validate_model_step(step):
    tier = step["tier"]
    if not isinstance(tier, int) or isinstance(tier, bool) or tier < 1:
        raise ConfigError(f"route.toml: step {step.name!r} needs tier as a positive integer")
    if not isinstance(step["effort"], str) or not step["effort"].strip():
        raise ConfigError(f"route.toml: step {step.name!r} needs a non-empty 'effort'")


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


def _validate_tiers(tiers):
    """Returns {(provider, tier): model} from model-tiers.toml."""
    unknown = set(tiers) - {"models"}
    if unknown:
        raise ConfigError(f"model-tiers.toml: unknown keys {sorted(unknown)}")
    rows = tiers.get("models")
    if not isinstance(rows, list) or not rows:
        raise ConfigError("model-tiers.toml: no [[models]] declared")
    table, seen = {}, {}
    for row in rows:
        if not isinstance(row, dict) or not TIER_ROW_KEYS <= set(row) \
                or set(row) - TIER_ROW_KEYS - TIER_ROW_OPTIONAL:
            raise ConfigError(f"model-tiers.toml: each row needs {sorted(TIER_ROW_KEYS)}"
                              f" and may add {sorted(TIER_ROW_OPTIONAL)}")
        tier, provider, model = row["tier"], row["provider"], row["model"]
        if not isinstance(tier, int) or isinstance(tier, bool) or tier < 1:
            raise ConfigError(f"model-tiers.toml: tier of {model!r} must be a positive integer")
        if provider not in PROVIDERS:
            raise ConfigError(f"model-tiers.toml: unknown provider {provider!r}")
        if not isinstance(model, str) or not model.strip():
            raise ConfigError("model-tiers.toml: each row needs a non-empty 'model'")
        # The AGY also serves Claude models, so a Google row must name a
        # Gemini model, or a Claude model could verify a Claude writer (ADR 0002).
        if provider == "google" and not model.startswith("gemini-"):
            raise ConfigError(f"model-tiers.toml: Google row {model!r} is not a Gemini model")
        if (provider, tier) in table:
            raise ConfigError(f"model-tiers.toml: {provider} has two models at tier {tier}")
        if (provider, _base_model(model)) in seen:
            raise ConfigError(f"model-tiers.toml: {model!r} is listed in two tiers")
        table[(provider, tier)] = model
        seen[(provider, _base_model(model))] = tier
    return table


def _providers(providers, role):
    names = providers[role]
    if not isinstance(names, list) or not names or not all(isinstance(n, str) for n in names):
        raise ConfigError(f"ai-kit.toml: [providers] {role} must be a non-empty list of providers")
    for name in names:
        if name not in PROVIDERS:
            raise ConfigError(f"ai-kit.toml: [providers] {role} names unknown provider {name!r}")
    if len(set(names)) != len(names):
        raise ConfigError(f"ai-kit.toml: [providers] {role} lists a provider twice")
    return names


def _agent(role, provider):
    agent = ROLE_AGENTS[role].get(provider)
    if agent is None:
        raise ConfigError(f"ai-kit.toml: the kit has no adapter to run {provider} as {role} yet")
    return agent


def _model(table, provider, tier, step):
    model = table.get((provider, tier))
    if model is None:
        raise ConfigError(f"model-tiers.toml: no {provider} model at tier {tier} for step {step!r}")
    return model


def _resolve(steps, providers, table):
    """Fills agent, provider and model of each model step from its tier."""
    resolved = {}
    for role in ("spec", "write"):
        names = _providers(providers, role)
        # Every provider listed must be one the kit can run in that role, so
        # no entry is a silent no-op. The kit uses the first.
        agents = [_agent(role, name) for name in names]
        step = next(s for s in steps if s.name == role)
        resolved[role] = {"agent": agents[0], "provider": names[0],
                          "model": _model(table, names[0], step["tier"], role)}

    write = resolved["write"]
    verify = next(s for s in steps if s.name == "verify")
    names = _providers(providers, "verify")
    # R3: the verifier is the first provider in the list that is not the writer's.
    others = [name for name in names if name != write["provider"]]
    if not others:
        raise ConfigError("ai-kit.toml: the verifier must come from a different provider than the writer")
    primary = others[0]
    rest = names[names.index(primary) + 1:]
    if len(rest) != 1:
        raise ConfigError("ai-kit.toml: [providers] verify needs exactly one fallback after "
                          f"{primary!r}, used when {primary} is unavailable")
    fallback = rest[0]
    fallback_model = _model(table, fallback, verify["tier"], "verify")
    if fallback == write["provider"] and _base_model(fallback_model) == _base_model(write["model"]):
        # The writer's provider may verify, never with the writer's model:
        # one tier up, or one down from the top tier.
        tier = verify["tier"] - 1 if verify["tier"] > 1 else verify["tier"] + 1
        fallback_model = _model(table, fallback, tier, "verify")
    resolved["verify"] = {
        "agent": _agent("verify", primary), "provider": primary,
        "model": _model(table, primary, verify["tier"], "verify"),
        "fallback_agent": _agent("fallback", fallback), "fallback_provider": fallback,
        "fallback_model": fallback_model, "fallback_effort": verify["effort"],
    }
    if _base_model(fallback_model) == _base_model(write["model"]):
        raise ConfigError("model-tiers.toml: the fallback verifier must not use the writer's model")

    return [Step(name=s.name, settings={**s.settings, **resolved.get(s.name, {})}) for s in steps]


OPTIONAL_PROJECT_SECTIONS = {"prices"}
PRICE_KEYS = {"input_usd_per_mtok", "output_usd_per_mtok"}
PRICE_OPTIONAL_KEYS = {"cached_input_usd_per_mtok"}


def _validate_project(project):
    unknown = set(project) - set(PROJECT_KEYS) - OPTIONAL_PROJECT_SECTIONS
    # [prices."<model>"] gives the list price of a model whose CLI reports
    # tokens but no dollars (AGY and Codex). Without it, that cost is recorded
    # as unknown and left out of the ceiling and of M1.
    for model, prices in project.get("prices", {}).items():
        if not isinstance(prices, dict) or not PRICE_KEYS <= set(prices) \
                or set(prices) - PRICE_KEYS - PRICE_OPTIONAL_KEYS:
            raise ConfigError(
                f"ai-kit.toml: [prices.\"{model}\"] needs {sorted(PRICE_KEYS)}"
                f" and may add {sorted(PRICE_OPTIONAL_KEYS)}")
        if not all(isinstance(v, (int, float)) and not isinstance(v, bool) and v >= 0
                   for v in prices.values()):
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
