"""Reads the verifier's report and checks it against the fixed taxonomy (R5, C31)."""

import json
import re

TAXONOMY = (
    "spec:gap",
    "code:defect",
    "test:weak",
    "scope:creep",
    "security:vulnerability",
    "security:prompt-injection",
)
INJECTION = "security:prompt-injection"


class ReportError(Exception):
    """The report cannot be read or uses a code outside the taxonomy."""


def parse(text):
    blocks = re.findall(r"```json\s*(.*?)```", text, flags=re.DOTALL)
    raw = blocks[-1] if blocks else text
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as error:
        raise ReportError(f"the report is not valid JSON: {error}") from None
    if not isinstance(data, dict):
        raise ReportError("the report is not a JSON object")
    findings = data.get("findings")
    notes = data.get("notes", [])
    if not isinstance(findings, list):
        raise ReportError("the report has no 'findings' list")
    if not isinstance(notes, list) or not all(isinstance(n, str) for n in notes):
        raise ReportError("'notes' must be a list of strings")
    for finding in findings:
        if not isinstance(finding, dict) or not isinstance(finding.get("summary"), str):
            raise ReportError("each finding needs a 'summary'")
        if finding.get("code") not in TAXONOMY:
            # CA5b: a code outside the list rejects the whole report.
            raise ReportError(f"finding code {finding.get('code')!r} is not in the taxonomy")
    return findings, notes


def render(change_id, number, verifier, findings, notes):
    lines = [f"# Verification {number} of change {change_id}", "",
             f"- verifier: {verifier}",
             f"- verdict: {'rejected' if findings else 'approved'}", ""]
    lines.append("## Findings")
    lines.append("")
    if not findings:
        lines.append("None.")
    for index, finding in enumerate(findings, 1):
        where = finding.get("file", "")
        if finding.get("line"):
            where += f":{finding['line']}"
        lines.append(f"- **V{number}-F{index}** `{finding['code']}` {where}: {finding['summary']}")
        if finding.get("evidence"):
            lines.append(f"  - evidence: {finding['evidence']}")
    lines += ["", "## Notes", ""]
    lines += [f"- {note}" for note in notes] or ["None."]
    return "\n".join(lines) + "\n"
