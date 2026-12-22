"""Offline, escaped T12 evidence view from an actual recorded evaluation."""
from html import escape
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parent


def render():
    data = json.loads((ROOT / "t12_evidence.json").read_text(encoding="utf8"))
    rows, chunks = data["authorized_rows"], data["policy"]
    if not rows or not chunks:
        raise ValueError("Both evidence sets are required")
    sections = ["""<!doctype html><html lang="en"><meta charset="utf-8">
<title>Ferncastle · T12 evidence</title>
<style>
body{margin:4% auto;max-width:1100px;color:#192e36;font:16px/1.55 system-ui;padding:0 4%}
header{border-top:6px solid #0d7259}h2{margin-top:2em}h3{color:#0d604a}
article{break-inside:avoid;border-top:1px solid #bbc9c3;padding:8px}
dl{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:6px}
dt,small{font-size:13px;color:#48626a}dd{margin:0;font-weight:600}
pre{white-space:pre-wrap;font:inherit}code{overflow-wrap:anywhere}
</style><header>FERNCASTLE HOME · ISOLATED POSTGRESQL
<h1>T12 · Return evidence</h1></header>""",
                f"<p>{len(rows)} authorized line records read across the account. "
                "The latest order supplies the return lines. Earlier records are shown for audit.</p>",
                "<h2>Database projections</h2>"]
    for row in rows:
        sections.append("<article><dl>")
        for field, value in row.items():
            sections.append(f"<div><dt>{escape(field)}</dt><dd>{escape(str(value))}</dd></div>")
        sections.append("</dl></article>")
    sections.append(f"<h2>Policy · {len(chunks)} retrieved passages</h2>")
    sections.append(f"<small>{escape(chunks[0]['source'])} · {escape(chunks[0]['model'])}</small>")
    for p in chunks:
        sections.append(f"""<article><h3>{p['rank']} · §{escape(p['section'])} {escape(p['heading'])}</h3>
<small>{escape(p['id'])} · pages {p['first_page']}–{p['last_page']} · cosine {p['score']:.4f}</small>
<pre>{escape(p['text'])}</pre></article>""")
    (ROOT / "T12_evidence.html").write_text("\n".join(sections) + "</html>", encoding="utf8")


if __name__ == "__main__":
    render()
