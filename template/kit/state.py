"""The state of a change, kept in changes/NNN/metrics.json (R19)."""

import json
from pathlib import Path

from kit.change import CHANGES_DIR, METRICS_FILE, ChangeError

STATES = {
    "open", "waiting-approval", "in-progress", "waiting-quota",
    "waiting-verifier", "waiting-human", "stopped", "merged",
}


class Change:
    def __init__(self, root, change_id):
        self.root = Path(root)
        self.id = change_id
        self.folder = self.root / CHANGES_DIR / change_id
        self.branch = f"change/{change_id}"
        path = self.folder / METRICS_FILE
        if not path.exists():
            raise ChangeError(f"change {change_id} not found")
        self.metrics = json.loads(path.read_text(encoding="utf-8"))

    @property
    def state(self):
        return self.metrics["state"]

    def path(self, name):
        return self.folder / name

    def relative(self, name):
        return str(self.path(name).relative_to(self.root))

    def save(self):
        text = json.dumps(self.metrics, indent=2) + "\n"
        self.path(METRICS_FILE).write_text(text, encoding="utf-8")

    def set_state(self, state, now, reason=None):
        assert state in STATES, state
        self.metrics["state"] = state
        entry = {"state": state, "at": now.isoformat()}
        if reason:
            entry["reason"] = reason
        self.metrics["state_history"].append(entry)
        if reason:
            self.metrics["reason"] = reason
        else:
            self.metrics.pop("reason", None)
        self.save()

    def record_call(self, step, attempt, result, now):
        entry = {"step": step, "round": self.round, "attempt": attempt,
                 "at": now.isoformat(), **result.record()}
        self.metrics["calls"].append(entry)
        self.save()

    @property
    def round(self):
        # A round is one write-gates-verify cycle; a rejection opens the next.
        return self.metrics.get("round", 1)

    def calls(self, step, this_round=False):
        return [c for c in self.metrics["calls"] if c["step"] == step
                and (not this_round or c.get("round", 1) == self.round)]

    @property
    def cost_usd(self):
        return round(sum(c.get("cost_usd", 0.0) for c in self.metrics["calls"]), 6)
