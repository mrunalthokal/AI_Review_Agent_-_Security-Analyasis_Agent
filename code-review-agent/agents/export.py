"""Report downloads: JSON, HTML and PDF."""
import html
import json
from dataclasses import asdict

from fpdf import FPDF


def to_json(result):
    return json.dumps({"score": result["score"], "findings": [asdict(f) for f in result["findings"]]}, indent=2)


def to_html(result):
    return f"<meta charset='utf-8'><title>Code review</title><pre style='white-space:pre-wrap'>{html.escape(result['summary'])}</pre>"


def to_pdf(result):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=10)
    text = result["summary"].encode("latin-1", "replace").decode("latin-1")
    pdf.multi_cell(0, 6, text, new_x="LMARGIN", new_y="NEXT", wrapmode="CHAR")
    return bytes(pdf.output())
