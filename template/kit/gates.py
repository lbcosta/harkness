"""Runs the deterministic gates of ai-kit.toml before any LLM check (R8).

The writer gets a lean gates.md: one line per gate that passed and a bounded
excerpt of the one that failed. The full log stays on disk (C44).
"""

import subprocess
from dataclasses import dataclass

EXCERPT_LINES = 150


@dataclass
class GateRun:
    passed: bool
    report: str
    logs: list


def run_gates(root, change, commands, round_number):
    logs_dir = change.path("logs")
    logs_dir.mkdir(exist_ok=True)
    lines = [f"# Gates of change {change.id}, round {round_number}", ""]
    logs = []
    for command in commands:
        name, run = command["name"], command["run"]
        result = subprocess.run(run, shell=True, cwd=root, stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        log = logs_dir / f"round-{round_number}-{name}.log"
        log.write_text(f"$ {run}\n{result.stdout}\n[exit {result.returncode}]\n", encoding="utf-8")
        logs.append(change.relative(f"logs/{log.name}"))
        if result.returncode == 0:
            lines.append(f"- {name}: passed")
            continue
        # The first failure ends the round: later gates usually depend on it.
        output = result.stdout.splitlines()
        excerpt = output[-EXCERPT_LINES:]
        lines += [f"- {name}: FAILED (exit {result.returncode})", "",
                  f"Last {len(excerpt)} of {len(output)} lines; full log in `{logs[-1]}`:", "",
                  "```", *excerpt, "```"]
        return GateRun(False, "\n".join(lines) + "\n", logs)
    return GateRun(True, "\n".join(lines) + "\n", logs)
