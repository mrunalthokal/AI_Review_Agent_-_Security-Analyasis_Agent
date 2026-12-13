import html
from pathlib import Path

import streamlit as st

from agents import export
from agents.assistant import answer
from agents.fixer import corrected_file
from agents.llm import check_key
from agents.models import health_score
from agents.orchestrator import review
from config import BASE_DIR, GEMINI_API_KEY
from modules.code_submission import process_submission, process_upload
from rag.pipeline import build_index, get_store

st.set_page_config(page_title="CodeGuard AI · Code Review & Security", page_icon="🛡️", layout="wide")
state = st.session_state
state.setdefault("chat", [])
state.setdefault("code", "")
state.setdefault("filename", "pasted_code")
SEV = {"Critical": "#dc2626", "High": "#ea580c", "Medium": "#d97706", "Low": "#2563eb"}
esc = html.escape

CSS = """<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"], .stMarkdown, button, input, textarea {font-family:'Inter',sans-serif !important}
#MainMenu, footer, header {visibility:hidden}
.block-container {padding:1.2rem 2.5rem 3rem; max-width:1500px}
.hero {background:linear-gradient(120deg,#0f172a 0%,#312e81 55%,#4f46e5 100%); color:#fff; padding:30px 36px; border-radius:20px;
  display:flex; justify-content:space-between; align-items:center; margin-bottom:22px; box-shadow:0 12px 30px rgba(49,46,129,.28)}
.hero h1 {margin:0; font-size:30px; font-weight:800; letter-spacing:-.5px}
.hero p {margin:6px 0 0; opacity:.8; font-size:15px}
.mode {background:rgba(255,255,255,.14); padding:8px 16px; border-radius:999px; font-size:13px; font-weight:600; white-space:nowrap}
.dot {display:inline-block; width:9px; height:9px; border-radius:50%; margin-right:8px}
[data-testid="stVerticalBlockBorderWrapper"] {background:#fff; border:1px solid #e5e9f2 !important; border-radius:16px !important; box-shadow:0 2px 10px rgba(15,23,42,.05)}
.sh {display:flex; gap:12px; align-items:center; margin-bottom:6px}
.num {background:#eef2ff; color:#4f46e5; font-weight:800; width:34px; height:34px; border-radius:10px; display:flex; align-items:center; justify-content:center}
.sh b {font-size:18px; display:block} .sh small {color:#64748b; font-size:13px}
.pill {color:#fff; font-size:11px; font-weight:700; padding:3px 10px; border-radius:999px; letter-spacing:.4px}
.verdict {display:inline-block; font-weight:700; font-size:13px; padding:5px 14px; border-radius:999px; margin:6px 0 14px}
.kpis {display:grid; grid-template-columns:repeat(4,1fr); gap:12px; margin-bottom:14px}
.kpi {background:#f8fafc; border:1px solid #e5e9f2; border-radius:14px; padding:14px 16px}
.kpi small {color:#64748b; font-weight:600; font-size:12px; text-transform:uppercase; letter-spacing:.5px}
.kpi .v {font-size:30px; font-weight:800; margin-top:2px} .kpi .v span {font-size:14px; color:#94a3b8; font-weight:600}
.bar {height:7px; background:#e2e8f0; border-radius:9px; overflow:hidden; margin-top:8px} .bar i {display:block; height:100%; border-radius:9px}
.stack {display:flex; height:12px; border-radius:9px; overflow:hidden; background:#e2e8f0; margin:4px 0 8px}
.legend span {font-size:12px; font-weight:600; margin-right:14px; color:#334155}
.legend i {display:inline-block; width:9px; height:9px; border-radius:3px; margin-right:5px}
.fh {display:flex; gap:10px; align-items:center; flex-wrap:wrap; margin-bottom:2px}
.fh b {font-size:16px} .fh em {color:#64748b; font-style:normal; font-size:13px}
.empty {text-align:center; padding:50px 10px; color:#64748b} .empty div {font-size:46px}
.stButton>button, .stDownloadButton>button {border-radius:10px; font-weight:600; border:1px solid #d7ddeb; transition:.15s}
.stButton>button:hover, .stDownloadButton>button:hover {border-color:#4f46e5; color:#4f46e5; transform:translateY(-1px)}
.stButton>button[kind="primary"] {background:linear-gradient(120deg,#4f46e5,#7c3aed); border:none; color:#fff; padding:.55rem 1.6rem; box-shadow:0 6px 16px rgba(79,70,229,.35)}
.stButton>button[kind="primary"]:hover {color:#fff; filter:brightness(1.08)}
[data-testid="stExpander"] {border-radius:12px !important; border:1px solid #e5e9f2 !important}
.foot {text-align:center; color:#94a3b8; font-size:12px; margin-top:26px}
</style>"""


def head(n, title, sub):
    st.markdown(f'<div class="sh"><div class="num">{n}</div><div><b>{title}</b><small>{sub}</small></div></div>', unsafe_allow_html=True)


def pill(sev):
    return f'<span class="pill" style="background:{SEV[sev]}">{sev.upper()}</span>'


def tone(score):
    return "#16a34a" if score >= 80 else "#d97706" if score >= 50 else "#dc2626"


def kpi(label, score):
    return (f'<div class="kpi"><small>{label}</small><div class="v">{score}<span> / 100</span></div>'
            f'<div class="bar"><i style="width:{score}%;background:{tone(score)}"></i></div></div>')


dot, label = ("#22c55e", "Gemini AI connected") if GEMINI_API_KEY else ("#fbbf24", "Offline mode · no API key")
st.markdown(CSS + f"""<div class="hero"><div><h1>🛡️ CodeGuard AI</h1>
<p>Multi-agent code review &amp; security analysis for Python and Java</p></div>
<div class="mode"><span class="dot" style="background:{dot}"></span>{label}</div></div>""", unsafe_allow_html=True)


@st.cache_resource(show_spinner="Preparing knowledge base...")
def ensure_index():
    if not get_store().count():
        build_index()


try:
    ensure_index()
except Exception as e:
    st.warning(f"Knowledge base not ready ({type(e).__name__}). Check your Gemini key.")


def clear_result():
    state.pop("review", None)
    state.chat = []


def load_sample():
    clear_result()
    state.code = (BASE_DIR / "sample_code" / "vulnerable.py").read_text(encoding="utf-8")
    state.filename = "vulnerable.py"
    state.language = "python"


def load_upload():
    up = state.upload
    if not up:
        return
    clear_result()
    sub = process_upload(up.name, up.getvalue())
    state.code, state.filename = sub.code, Path(up.name).name
    if sub.language in ("python", "java"):
        state.language = sub.language


def edited():
    state.filename = "pasted_code"
    clear_result()


left, right = st.columns(2, gap="large")
with left, st.container(border=True):
    head(1, "Submit code", "Paste code or upload a .py / .java file")
    a, b = st.columns([3, 1])
    choice = a.selectbox("Language", ["python", "java"], key="language", label_visibility="collapsed")
    b.button("Load sample", on_click=load_sample, use_container_width=True)
    st.file_uploader("Upload", type=["py", "java"], key="upload", on_change=load_upload, label_visibility="collapsed")
    st.text_area("Code", key="code", height=280, on_change=edited, placeholder="Paste your code here...", label_visibility="collapsed")
    c1, c2, _ = st.columns([1.1, 1.3, 2])
    if c1.button("🔍 Analyze", type="primary"):
        clear_result()
        sub = process_submission(state.code, state.filename, choice)
        if sub.valid:
            with st.spinner("Agents reviewing..."):
                state.review = (sub, review(sub))
        else:
            for i in sub.issues:
                st.error(f"Line {i.line}: {i.message}" if i.line else i.message)
    if c2.button("Test Gemini key"):
        ok, message = check_key()
        (st.success if ok else st.error)(message)

sub, result = state.get("review", (None, None))
findings = result["findings"] if result else []

with right, st.container(border=True):
    head(2, "Findings", "Health score, severity and category breakdown")
    if not result:
        st.markdown('<div class="empty"><div>📋</div><b>No analysis yet</b><br>Add code and click Analyze.</div>', unsafe_allow_html=True)
    else:
        bad = any(f.severity in ("Critical", "High") for f in findings)
        text, color = (("Changes requested", "#dc2626") if bad else
                       ("Approved with suggestions", "#d97706") if findings else ("No issues detected", "#16a34a"))
        sec_n = sum(f.agent == "Security" for f in findings)
        security = health_score([f for f in findings if f.agent == "Security"])
        quality = health_score([f for f in findings if f.agent != "Security"])
        st.markdown(f'<span class="verdict" style="background:{color}1a;color:{color}">● {text}</span>', unsafe_allow_html=True)
        st.markdown('<div class="kpis">' + kpi("Health score", result["score"]) + kpi("Security", security) + kpi("Quality", quality)
                    + f'<div class="kpi"><small>Findings</small><div class="v">{len(findings)}</div><div class="bar"><i style="width:100%;background:#4f46e5"></i></div></div></div>',
                    unsafe_allow_html=True)
        total = max(len(findings), 1)
        counts = {s: sum(f.severity == s for f in findings) for s in SEV}
        st.markdown('<div class="stack">' + "".join(f'<i style="width:{n / total * 100}%;background:{SEV[s]}"></i>' for s, n in counts.items() if n)
                    + '</div><div class="legend">' + "".join(f'<span><i style="background:{SEV[s]}"></i>{s} {n}</span>' for s, n in counts.items()) + "</div>",
                    unsafe_allow_html=True)
        labels = {"All": f"All ({len(findings)})", "Security": f"Security ({sec_n})", "Quality": f"Quality ({len(findings) - sec_n})"}
        view = st.radio("Show", list(labels), format_func=labels.get, horizontal=True, key="view")
        shown = [f for f in findings if view == "All" or (f.agent == "Security") == (view == "Security")]
        for f in shown:
            with st.expander(f"{f.id} · {f.severity} · {f.title} · line {f.line}"):
                st.code(f.snippet, language=sub.language)
                st.write(f.explanation)
        if not shown:
            st.info("No findings detected in this category.")
        with st.expander(f"📄 Analyzed code ({sub.language})"):
            st.code(sub.code, language=sub.language, line_numbers=True, height=240)
        d = st.columns(4)
        d[0].download_button("⬇ md", result["summary"], "review.md")
        d[1].download_button("⬇ json", export.to_json(result), "review.json")
        d[2].download_button("⬇ html", export.to_html(result), "review.html")
        d[3].download_button("⬇ pdf", export.to_pdf(result), "review.pdf")

if result:
    fixed, fixes = corrected_file(sub.code, sub.language, findings)
    st.write("")
    with st.container(border=True):
        head(3, "Recommendations", "Wrong lines and corrected code, most severe first")
        for n, f in enumerate(findings, 1):
            if f not in shown:
                continue
            with st.container(border=True):
                st.markdown(f'<div class="fh">{pill(f.severity)}<b>#{n} {esc(f.title)}</b><em>{esc(f.category)} · line {f.line} · {f.id}</em></div>',
                            unsafe_allow_html=True)
                st.code(f"{f.line}: {f.snippet}", language=sub.language)
                if f.id in fixes:
                    st.markdown(":green[**✔ Corrected code**]")
                    st.code(fixes[f.id], language=sub.language)
                else:
                    st.markdown(":red[**No safe automatic edit.**] Change this one by hand.")
                    if f.example:
                        st.caption("Example fix")
                        st.code(f.example, language=sub.language)
                st.write(f.explanation)
                if f.references:
                    st.caption("📚 " + "; ".join(f.references))
        if fixes:
            st.markdown("**Corrected file** (automatic edits only; review before using)")
            st.code(fixed, language=sub.language)
            a, b, _ = st.columns([1, 1.3, 4])
            a.download_button("⬇ Download", fixed, "corrected" + (".java" if sub.language == "java" else ".py"))
            if b.button("Verify fix (re-analyze)"):
                check = process_submission(fixed, sub.filename, sub.language)
                if check.valid:
                    st.info(f"{len(findings)} findings before, {len(review(check)['findings'])} after.")
                else:
                    st.error("The corrected file has a syntax error. Fix it by hand.")
    st.write("")
    with st.container(border=True):
        head(4, "Pull request review summary", "Executive overview, severity breakdown and prioritized fix list")
        st.markdown(result["summary"])

st.write("")
with st.container(border=True):
    head(5 if result else 3, "Secure-coding assistant", "Ask about a finding or secure coding. Answers use the knowledge base")
    with st.form("ask", clear_on_submit=True):
        question = st.text_input("Question", placeholder="e.g. Why is F01 dangerous?", label_visibility="collapsed")
        if st.form_submit_button("Ask") and question:
            text, sources = answer(question, findings, state.chat)
            if sources:
                text += "\n\n*Retrieved: " + "; ".join(sources) + "*"
            state.chat += [{"role": "user", "content": question}, {"role": "assistant", "content": text}]
    for m in state.chat:
        st.chat_message(m["role"]).markdown(m["content"])

st.markdown('<div class="foot">CodeGuard AI · Multi-agent code review with RAG</div>', unsafe_allow_html=True)
