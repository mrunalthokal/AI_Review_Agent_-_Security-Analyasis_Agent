"""PR Summary Agent."""
from collections import Counter

from agents.models import SEVERITY


def pr_summary(filename, findings, score):
    counts = Counter(f.severity for f in findings)
    if counts["Critical"] or counts["High"]:
        verdict = "Changes requested"
    else:
        verdict = "Approve with comments" if findings else "No issues detected by the current rules"
    security = sum(f.agent == "Security" for f in findings)
    out = [f"# Code Review: {filename}", "", "## Executive overview",
           f"**{verdict}.** Health score **{score}/100**. {len(findings)} findings: "
           f"{security} security, {len(findings) - security} quality.",
           "", "## Severity breakdown", "| Severity | Count |", "|---|---|"]
    out += [f"| {s} | {counts[s]} |" for s in SEVERITY]
    out += ["", "## Prioritized fix list"]
    out += [f"{i}. **[{f.severity}] {f.id} {f.title}** (line {f.line}): {f.advice}"
            for i, f in enumerate(findings, 1)] or ["Nothing to fix."]
    return "\n".join(out)
