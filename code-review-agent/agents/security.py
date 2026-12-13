"""Security Vulnerability Agent: line-based OWASP pattern rules."""
import re

from agents.models import Finding

SQL = r"""(?i)["'].*\b(select\s.+\sfrom|insert\s+into|update\s+\w+\s+set|delete\s+from)\b.*(["']\s*\+|\{\w+|%s["']\s*%|\.format\()"""
# id, languages, regex, title, severity, OWASP, advice, example
RULES = [
 ("SEC01", "pj", SQL, "SQL injection", "Critical", "A03 Injection", "Use parameterized queries.",
  {"python": 'conn.execute("SELECT * FROM users WHERE name = ?", (name,))',
   "java": 'PreparedStatement ps = c.prepareStatement("SELECT * FROM users WHERE name = ?");\nps.setString(1, name);'}),
 ("SEC02", "pj", r"""(?i)\b\w*(password|passwd|secret|api_?key|token)\w*\s*=\s*["'][^"']{4,}["']""", "Hardcoded secret", "High", "A07 Authentication Failures", "Load secrets from the environment or a vault, and rotate the exposed one.",
  {"python": 'API_KEY = os.environ["API_KEY"]', "java": 'String password = System.getenv("DB_PASSWORD");'}),
 ("SEC03", "p", r"(?<![.\w])(eval|exec)\(", "Dynamic code execution", "Critical", "A03 Injection", "Never evaluate input; parse it instead.", {"python": "value = ast.literal_eval(text)"}),
 ("SEC04", "pj", r"os\.system\(|shell\s*=\s*True|Runtime\.getRuntime\(\)\.exec\(", "Command injection risk", "Critical", "A03 Injection", "Pass arguments as a list without a shell.",
  {"python": 'subprocess.run(["ping", "-c", "1", host], check=True)', "java": 'new ProcessBuilder("ping", "-c", "1", host).start();'}),
 ("SEC05", "pj", r"""pickle\.loads?\(|yaml\.load\((?!.*SafeLoader)|\.readObject\(\)""", "Unsafe deserialization", "High", "A08 Integrity Failures", "Use a data-only format such as JSON.",
  {"python": "data = json.loads(payload)", "java": "User u = new ObjectMapper().readValue(json, User.class);"}),
 ("SEC06", "pj", r"""hashlib\.(md5|sha1)\(|getInstance\(\s*"(MD5|SHA-?1|DES)""", "Weak cryptography", "High", "A02 Cryptographic Failures", "Use bcrypt/Argon2 for passwords, SHA-256 or AES-GCM otherwise.",
  {"python": "bcrypt.hashpw(pw.encode(), bcrypt.gensalt())", "java": 'MessageDigest.getInstance("SHA-256");'}),
 ("SEC07", "pj", r"verify\s*=\s*False|ALLOW_ALL_HOSTNAME|NoopHostnameVerifier", "TLS verification disabled", "High", "A02 Cryptographic Failures", "Keep certificate verification on.", {"python": "requests.get(url, timeout=10)"}),
 ("SEC08", "p", r"debug\s*=\s*True", "Debug mode enabled", "Medium", "A05 Misconfiguration", "Disable debug outside development.", {"python": "app.run(debug=False)"}),
 ("SEC09", "pj", r"csrf_exempt|csrf\(\)\.disable\(\)|csrf\.disable", "CSRF protection disabled", "High", "A01 Broken Access Control", "Keep CSRF tokens enabled for cookie-authenticated requests.", {}),
 ("SEC10", "pj", r"mark_safe\(|render_template_string\(|print(ln)?\(.*request\.getParameter", "Cross-site scripting risk", "High", "A03 Injection", "Encode output for its context; use auto-escaping templates.",
  {"python": 'render_template("page.html", name=name)', "java": "out.println(Encode.forHtml(value));"}),
]


def scan(code, language):
    found = []
    for n, line in enumerate(code.splitlines(), 1):
        if line.strip().startswith(("#", "//", "*", "/*")):
            continue
        for rid, langs, rx, title, sev, cat, advice, ex in RULES:
            if language[0] in langs and re.search(rx, line):
                found.append(Finding("Security", rid, title, sev, n, cat, advice, ex.get(language, "")))
    return found
