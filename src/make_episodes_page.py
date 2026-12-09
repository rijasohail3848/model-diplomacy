"""Render all LinkedIn post drafts (posts/EP*.md) into one preview page: posts/episodes.html.
Figures are embedded, so the page works on its own. Each card shows the post text as it would be pasted, its figure, the first comment, and a copy button."""
import base64, html, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent.parent
cards = []
for p in sorted((ROOT / "posts").glob("EP*.md")):
    s = p.read_text()
    title = s.splitlines()[0].lstrip("# ").replace(" (draft, edit freely)", "")
    if title.startswith("LinkedIn post draft"): title = "Model Diplomacy, Episode 0: Arabic → English"
    fig = re.search(r"Attach: `([^`]+)`", s)
    parts = s.split("\n---\n")
    body = parts[1].strip() if len(parts) > 1 else s
    comment = ""
    if len(parts) > 2:
        m = re.search(r"First comment:\**\s*\n(.*?)(\n\n#|\n## |\Z)", parts[2], re.S)
        comment = m.group(1).strip() if m else ""
    words = len(body.split())
    cards.append(f"""
<article class="card" id="{p.stem}">
  <header><h2>{html.escape(title)}</h2>
    <span class="meta">{words} words · {len(body)} characters · {p.name}</span>
    <button onclick="copyText('{p.stem}-body', this)">Copy post</button></header>
  <div class="post" id="{p.stem}-body">{html.escape(body)}</div>
  {f'<img src="data:image/png;base64,{base64.b64encode((ROOT / fig.group(1)).read_bytes()).decode()}" alt="figure for {p.stem}">' if fig and (ROOT / fig.group(1)).exists() else ''}
  {f'<div class="comment"><b>First comment</b><div id="{p.stem}-comment">{html.escape(comment)}</div><button onclick="copyText(&quot;{p.stem}-comment&quot;, this)">Copy comment</button></div>' if comment else ''}
</article>""")
nav = "".join(f'<a href="#{p.stem}">{p.stem[:4]}</a>' for p in sorted((ROOT / "posts").glob("EP*.md")))
page = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>Model Diplomacy: all episodes</title>
<style>
body{{font:15px/1.5 -apple-system,system-ui,sans-serif;background:#0f1115;color:#e6e8eb;margin:0}}
nav{{position:sticky;top:0;background:#171a21;border-bottom:1px solid #2a2f3a;padding:10px 20px;display:flex;gap:14px;align-items:center;z-index:1}}
nav b{{margin-right:10px}} nav a{{color:#71b7fb;text-decoration:none;font-weight:600}}
main{{max-width:620px;margin:20px auto;padding:0 12px}}
.card{{background:#1b1f27;border:1px solid #2a2f3a;border-radius:10px;padding:18px 20px;margin-bottom:28px}}
header{{display:flex;flex-wrap:wrap;align-items:baseline;gap:8px;margin-bottom:12px}}
h2{{font-size:17px;margin:0;flex:1 1 100%}} .meta{{color:#9aa3ae;font-size:12px;flex:1}}
.post{{white-space:pre-wrap}} img{{width:100%;margin-top:14px;border:1px solid #2a2f3a;border-radius:6px;background:#fff}}
.comment{{margin-top:14px;padding:10px 12px;background:#232833;border-radius:8px;white-space:pre-wrap;font-size:14px}}
button{{border:1px solid #71b7fb;color:#71b7fb;background:transparent;border-radius:16px;padding:3px 12px;cursor:pointer;font-weight:600}}
.comment button{{margin-top:6px}}
</style></head><body>
<nav><b>Model Diplomacy</b>{nav}</nav><main>{''.join(cards)}</main>
<script>function copyText(id,b){{navigator.clipboard.writeText(document.getElementById(id).innerText);b.textContent='Copied';setTimeout(()=>b.textContent=b.textContent.replace('Copied','Copied ✓'),0)}}</script>
</body></html>"""
(ROOT / "posts" / "episodes.html").write_text(page)
print("wrote posts/episodes.html with", len(cards), "episodes")
