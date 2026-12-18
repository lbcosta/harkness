"""A stand-in for the `claude`, `agy` and `codex` CLIs that replays recorded answers.

The kit's tests and negative tests point KIT_CLAUDE_CMD, KIT_AGY_CMD or
KIT_CODEX_CMD at `python3 -m kit.fake_model claude|agy|codex`, so the loop runs
end to end without spending quota (R31).

KIT_GH_CMD may point at `python3 -m kit.fake_model gh` too.

KIT_FAKE_SCRIPT names a JSON file: {"claude": [answer, ...], "agy": [...], "codex": [...]}.
Each call takes the next answer of its agent. An answer may hold:
  files   {path: content} written under the current folder (a writer's edit)
  stdout  a JSON object or a string printed to stdout
  stderr  a string printed to stderr
  exit    the exit code (default 0)
  sleep   seconds to wait first (to trip a time limit)
Every call is appended to KIT_FAKE_SCRIPT + ".calls.jsonl" with its argv and
working folder, so tests can check what the kit passed.
"""

import json
import os
import sys
import time
from pathlib import Path


def main(argv):
    agent = argv[0]
    if agent == "agy" and argv[1:2] == ["usage"]:
        # `agy usage --json` has its own answers, so it does not consume the
        # verifier's (key "agy-usage"; none means no reading).
        agent = "agy-usage"
    script = Path(os.environ["KIT_FAKE_SCRIPT"])
    answers = json.loads(script.read_text(encoding="utf-8")).get(agent, [])
    counter = script.with_name(script.name + f".{agent}.count")
    index = int(counter.read_text()) if counter.exists() else 0
    counter.write_text(str(index + 1))
    with open(script.with_name(script.name + ".calls.jsonl"), "a", encoding="utf-8") as log:
        log.write(json.dumps({"agent": agent, "argv": argv[1:], "cwd": os.getcwd()}) + "\n")

    if index >= len(answers) and agent == "agy-usage":
        print("{}")
        return 0
    if index >= len(answers) and agent == "gh":
        # The forge needs no script: every gh call succeeds with a URL.
        print("https://github.com/owner/repo/pull/1")
        return 0
    if index >= len(answers):
        print(f"fake_model: no answer left for {agent} call {index + 1}", file=sys.stderr)
        return 97
    answer = answers[index]
    time.sleep(answer.get("sleep", 0))
    for path, content in answer.get("files", {}).items():
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    stdout = answer.get("stdout", "")
    print(stdout if isinstance(stdout, str) else json.dumps(stdout))
    if answer.get("stderr"):
        print(answer["stderr"], file=sys.stderr)
    return answer.get("exit", 0)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
