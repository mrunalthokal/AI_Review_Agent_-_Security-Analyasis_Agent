"""Code Analysis Agent: smells, complexity and anti-patterns (Python AST, javalang)."""
import ast
import re

import javalang

from agents.models import Finding

MAX_COMPLEXITY, MAX_PARAMS, MAX_LINES, MAX_METHODS = 10, 5, 50, 15


def _f(rule, title, sev, line, cat, advice, example=""):
    return Finding("Code Analysis", rule, title, sev, line, cat, advice, example)


def _size_checks(name, line, params, complexity, length):
    out = []
    if params > MAX_PARAMS:
        out.append(_f("QLT01", f"{name}: {params} parameters", "Medium", line, "Code smell", "Group related parameters into an object."))
    if complexity > MAX_COMPLEXITY:
        out.append(_f("QLT02", f"{name}: complexity {complexity}", "High" if complexity > 20 else "Medium", line, "Complexity", "Extract functions and use early returns."))
    if length > MAX_LINES:
        out.append(_f("QLT03", f"{name}: {length} lines long", "Medium", line, "Code smell", "Split into smaller functions."))
    return out


def _python(code):
    out = []
    for n in ast.walk(ast.parse(code)):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            branches = (ast.If, ast.For, ast.While, ast.ExceptHandler, ast.IfExp, ast.comprehension)
            cc = 1 + sum(isinstance(x, branches) for x in ast.walk(n))
            cc += sum(len(x.values) - 1 for x in ast.walk(n) if isinstance(x, ast.BoolOp))
            args = [a for a in n.args.posonlyargs + n.args.args + n.args.kwonlyargs if a.arg not in ("self", "cls")]
            out += _size_checks(n.name, n.lineno, len(args), cc, n.end_lineno - n.lineno + 1)
            if any(isinstance(d, (ast.List, ast.Dict, ast.Set)) for d in n.args.defaults):
                out.append(_f("QLT04", f"{n.name}: mutable default argument", "Medium", n.lineno, "Anti-pattern", "Default to None and create inside.", "def f(items=None):\n    items = items or []"))
        elif isinstance(n, ast.ExceptHandler):
            if n.type is None or all(isinstance(s, ast.Pass) for s in n.body):
                out.append(_f("QLT05", "Bare or silent except", "Medium", n.lineno, "Poor practice", "Catch specific exceptions and log them.", "except ValueError:\n    logger.exception('Invalid value')"))
        elif isinstance(n, ast.ClassDef):
            if sum(isinstance(b, ast.FunctionDef) for b in n.body) > MAX_METHODS:
                out.append(_f("QLT06", f"{n.name}: god class", "Medium", n.lineno, "Design anti-pattern", "Split by responsibility."))
        elif isinstance(n, ast.ImportFrom) and any(a.name == "*" for a in n.names):
            out.append(_f("QLT07", "Wildcard import", "Low", n.lineno, "Poor practice", "Import the names you use."))
    return out


def _block_length(lines, start):
    depth, opened = 0, False
    for i in range(start - 1, len(lines)):
        text = re.sub(r'"(\\.|[^"\\])*"|//.*', "", lines[i])
        depth += text.count("{") - text.count("}")
        opened = opened or "{" in text
        if opened and depth <= 0:
            return i - start + 2
    return 1


def _java(code):
    out, lines, T = [], code.splitlines(), javalang.tree
    tree = javalang.parse.parse(code)
    for _, m in tree.filter(T.MethodDeclaration):
        branches = (T.IfStatement, T.ForStatement, T.WhileStatement, T.DoStatement, T.CatchClause, T.TernaryExpression, T.SwitchStatementCase)
        cc = 1 + sum(isinstance(x, branches) for _, x in m)
        line = m.position.line
        out += _size_checks(m.name, line, len(m.parameters), cc, _block_length(lines, line))
    for _, c in tree.filter(T.ClassDeclaration):
        if len(c.methods) > MAX_METHODS:
            out.append(_f("QLT06", f"{c.name}: god class", "Medium", c.position.line, "Design anti-pattern", "Split by responsibility."))
    patterns = [
        (r"catch\s*\([^)]*\)\s*\{\s*\}", "QLT05", "Empty catch block", "Medium", "Log or rethrow the exception.", 'catch (IOException e) {\n    logger.error("Read failed", e);\n}'),
        (r"^\s*import\s+[\w.]+\.\*;", "QLT07", "Wildcard import", "Low", "Import the classes you use.", ""),
        (r"System\.out\.print|\.printStackTrace\(\)", "QLT08", "Console output instead of logging", "Low", "Use a logger.", 'logger.info("...");'),
        (r'[=!]=\s*"|"\s*[=!]=', "QLT09", "String compared with == or !=", "Medium", "Use equals().", '"admin".equals(role)'),
    ]
    for rx, rid, title, sev, advice, ex in patterns:
        for m in re.finditer(rx, code, re.M):
            out.append(_f(rid, title, sev, code[:m.start()].count("\n") + 1, "Poor practice", advice, ex))
    return out


def analyze(code, language):
    return _python(code) if language == "python" else _java(code)
