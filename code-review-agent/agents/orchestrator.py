"""Runs the two detection agents in parallel, merges, then remediates and summarizes."""
from concurrent.futures import ThreadPoolExecutor

from agents import analysis, remediation, security, summary
from agents.models import SEVERITY, health_score


def detect(code, language):
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = [pool.submit(a, code, language) for a in (analysis.analyze, security.scan)]
        merged = [f for j in jobs for f in j.result()]
    unique = {(f.rule, f.line, f.title): f for f in merged}.values()
    ordered = sorted(unique, key=lambda f: (-SEVERITY[f.severity], f.line))
    lines = code.splitlines()
    for i, f in enumerate(ordered, 1):
        f.id = f"F{i:02d}"
        f.snippet = lines[f.line - 1].strip() if 0 < f.line <= len(lines) else ""
        if f.rule == "SEC02":  # never echo secrets into reports or prompts
            f.snippet = f.snippet.split("=")[0] + "= '***'"
    return ordered


def review(submission):
    findings = detect(submission.code, submission.language)
    remediation.remediate(findings, submission.language)
    score = health_score(findings)
    return {"findings": findings, "score": score,
            "summary": summary.pr_summary(submission.filename, findings, score)}
