"""Safe one-line automatic edits. Anything not covered needs a manual fix."""
import re


def fix_line(rule, line, language, code):
    new = line
    if language == "python":
        if rule == "SEC01" and "sqlite3" in code:
            new = re.sub(r"""(\.execute\()"([^"]*=\s*)'?"\s*\+\s*([A-Za-z_]\w*)(?:\s*\+\s*"'")?\)""", r'\1"\2?", (\3,))', line)
        elif rule == "SEC02":
            new = re.sub(r"""^(\s*)(\w+)\s*=\s*(["'])[^"']*\3\s*$""", r'\1\2 = __import__("os").environ["\2"]', line)
        elif rule == "SEC06":
            new = re.sub(r"hashlib\.(md5|sha1)\(", "hashlib.sha256(", line)
        elif rule == "SEC07":
            new = re.sub(r"verify\s*=\s*False", "verify=True", line)
        elif rule == "SEC08":
            new = re.sub(r"debug\s*=\s*True", "debug=False", line)
        elif rule == "QLT05":
            new = re.sub(r"except\s*:", "except Exception:", line)
    elif rule == "QLT09":
        new = re.sub(r'\b([\w.]+)\s*==\s*("[^"]*")', r"\2.equals(\1)", line)
    return new if new != line else None


def corrected_file(code, language, findings):
    lines, fixes = code.splitlines(), {}
    for f in findings:
        if 0 < f.line <= len(lines):
            new = fix_line(f.rule, lines[f.line - 1], language, code)
            if new:
                lines[f.line - 1] = new
                fixes[f.id] = new.strip()
    return "\n".join(lines), fixes
