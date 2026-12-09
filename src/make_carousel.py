"""LinkedIn document carousel (1080x1350 portrait slides, dark theme) for Model Diplomacy.
Writes posts/carousel.html; export to PDF with:
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless --no-pdf-header-footer \
     --print-to-pdf=posts/model_diplomacy_carousel.pdf posts/carousel.html
Every number comes from results/*.md (see README)."""
import base64, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
img = lambda p: "data:image/png;base64," + base64.b64encode((ROOT / p).read_bytes()).decode()

S = []  # (kicker, html)
S.append(("", """
<div class="hero">
  <div class="tag">MODEL DIPLOMACY</div>
  <h1>A small AI model said a thyroid drug treats <span class="bad">fungal infections</span>.</h1>
  <h1 class="b">Another model fixed it.</h1>
  <p class="lead">No retraining. No text passed between them.<br>Just one rotation between their internal spaces.</p>
  <div class="swipe">Swipe →</div>
</div>"""))
S.append(("The starting point", """
<h2>Stanford found that AI models share a hidden "map"</h2>
<p>Hazy Research's <b>Plato's Key</b> (Nov 2026) showed you can take one model's internal representation of a
fact and move it into a different model with a single rotation. The other model then uses it as its own.</p>
<div class="box"><b>But they only tested facts both models already knew.</b><br>
So the moved representation only had to say <i>which</i> thing you meant.</div>
<p class="muted">Full credit to Vivien Cheng, Jerry Liu, Morris Yau and Chris Ré for the method.</p>"""))
S.append(("My question", """
<h2>Can it carry knowledge the other model is <span class="hl">missing</span>?</h2>
<p>If model A knows a fact and model B gets it wrong, does moving A's representation make B answer correctly?</p>
<p>If yes, the shared map holds knowledge, not just a pointer.</p>
<div class="box">Example: asked which country Machala is in, SmolLM2 says <span class="bad">Brazil</span>.
Qwen knows it's <span class="good">Ecuador</span>.<br>Can Qwen's internal representation of "Machala" make SmolLM2 say Ecuador?</div>
<p class="muted">I predicted it would fail.</p>"""))
S.append(("How it works", """
<h2>Three steps, no training</h2>
<div class="flow">
  <div class="step"><span>1</span><div><b>Donor model</b> (Qwen2.5-1.5B) reads a name, e.g. "Thiamazole". I take its hidden state.</div></div>
  <div class="arrow">↓</div>
  <div class="step"><span>2</span><div><b>Rotate it</b> into the recipient's space. The rotation is learned only from facts <i>both</i> models know.</div></div>
  <div class="arrow">↓</div>
  <div class="step"><span>3</span><div><b>Swap it into the recipient</b> (SmolLM2-1.7B or OLMo-2-1B) mid-sentence, and read what it answers.</div></div>
</div>
<p class="muted">Tested only on facts the donor knows and the recipient gets wrong.</p>"""))
S.append(("Results", f"""
<h2>It fixed 25–56% of wrong answers, in 3 domains</h2>
<img src="{img('figures/gap_domains_dark.png')}">
<p>With its own representation, the recipient got only 8–16% right. Random controls: 0–6%. Every gap is
statistically clear (paired sign tests, p &lt; 1e-6).</p>"""))
S.append(("Real examples", """
<h2>Recipient alone → with the donor's key</h2>
<table>
<tr><td>Thiamazole</td><td class="bad">fungal infections</td><td class="good">hyperthyroidism</td></tr>
<tr><td>Velpatasvir</td><td class="bad">certain types of cancer</td><td class="good">hepatitis C</td></tr>
<tr><td>Tafluprost</td><td class="bad">dry eye</td><td class="good">glaucoma</td></tr>
<tr><td>Axa</td><td class="bad">Luxembourg</td><td class="good">France</td></tr>
<tr><td>Jungheinrich</td><td class="bad">Switzerland</td><td class="good">Germany</td></tr>
<tr><td>Machala</td><td class="bad">Brazil</td><td class="good">Ecuador</td></tr>
</table>
<p class="muted">Drugs: what it treats. Companies and cities: which country.</p>"""))
S.append(("Across languages", """
<h2>It even works when the donor reads another language</h2>
<p>Rotation learned from English only. The donor reads the name in another language; the recipient only sees English.</p>
<div class="stats">
  <div><b>53%</b><span>Chinese name</span></div><div><b>43%</b><span>Arabic name</span></div>
  <div><b>40%</b><span>Japanese name</span></div><div><b>74%</b><span>English name</span></div>
</div>
<p>The recipient reading those names itself: 8–12%. Transfer tracks how well the donor knows each language.</p>"""))
S.append(("What didn't work", """
<h2>Two ideas failed, and I'm reporting both</h2>
<div class="box"><b>Drug names in other languages:</b> just translating the name first beat this method
(Chinese 71% vs 44%; Japanese 44% vs 5%).</div>
<div class="box"><b>Finding a model's errors:</b> the transfer score found mistakes no better than a simple
3-example check (AUC 0.50).</div>
<p>And one catch I fixed: 141 "drug gaps" were really 55. The rest were right answers in other words
("seizures" vs "epilepsy"). The result held on the 55.</p>"""))
S.append(("Limits and next", """
<h2>What this is, and isn't</h2>
<ul>
<li>One donor model; all models are small (1–2B parameters)</li>
<li>If you can just ask the donor, it's right on all of these. This is a finding about how models share knowledge, not a product</li>
<li>Answer lists come from Wikidata, which is incomplete</li>
</ul>
<p><b>Next:</b> more model pairs, including bigger ones.</p>
<div class="box">Code, data and every model output:<br><b>github.com/rijasohail3848</b> (link in the comments)</div>"""))

slides = "".join(f"""<section class="slide">{f'<div class="kicker">{k}</div>' if k else ''}{h}
<footer><span>Rija Sohail · Model Diplomacy</span><span>{i+1}/{len(S)}</span></footer></section>""" for i, (k, h) in enumerate(S))
page = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>Model Diplomacy carousel</title><style>
@page {{ size: 1080px 1350px; margin: 0 }}
* {{ box-sizing: border-box }}
body {{ margin: 0; background: #0b0d11; font-family: -apple-system, "Helvetica Neue", system-ui, sans-serif; color: #e6e8eb }}
.slide {{ width: 1080px; height: 1350px; padding: 96px 90px 80px; position: relative; overflow: hidden;
  background: radial-gradient(1200px 700px at 85% -10%, #1d2a44 0%, #0f1218 55%, #0b0d11 100%); page-break-after: always }}
.kicker {{ color: #4f9cff; font-weight: 700; letter-spacing: .12em; text-transform: uppercase; font-size: 26px; margin-bottom: 28px }}
h1 {{ font-size: 76px; line-height: 1.1; margin: 0 0 24px; font-weight: 800 }}
h1.b {{ color: #4f9cff }}
h2 {{ font-size: 60px; line-height: 1.12; margin: 0 0 40px; font-weight: 800 }}
p, li {{ font-size: 34px; line-height: 1.45; color: #c9ced6 }}
p b, li b {{ color: #fff }}
ul {{ padding-left: 34px }} li {{ margin-bottom: 18px }}
.muted {{ color: #8a929e; font-size: 28px }}
.hl {{ color: #4f9cff }} .bad {{ color: #ff7a7a }} .good {{ color: #5fd38a }}
.hero {{ display: flex; flex-direction: column; justify-content: center; height: 100% }}
.tag {{ display: inline-block; align-self: flex-start; border: 2px solid #4f9cff; color: #4f9cff; padding: 10px 22px;
  border-radius: 40px; font-weight: 700; letter-spacing: .14em; font-size: 24px; margin-bottom: 56px }}
.lead {{ font-size: 38px; margin-top: 36px }}
.swipe {{ position: absolute; right: 90px; bottom: 150px; color: #4f9cff; font-size: 34px; font-weight: 700 }}
.box {{ background: #171c26; border: 1px solid #2a3242; border-left: 6px solid #4f9cff; border-radius: 14px;
  padding: 30px 34px; font-size: 32px; line-height: 1.45; margin: 30px 0; color: #d7dbe1 }}
.flow .step {{ display: flex; gap: 28px; align-items: flex-start; background: #171c26; border: 1px solid #2a3242;
  border-radius: 16px; padding: 30px; font-size: 32px; line-height: 1.4; color: #d7dbe1 }}
.flow .step span {{ flex: 0 0 64px; height: 64px; border-radius: 50%; background: #4f9cff; color: #0b0d11;
  font-weight: 800; font-size: 34px; display: flex; align-items: center; justify-content: center }}
.arrow {{ text-align: center; color: #4f9cff; font-size: 44px; margin: 10px 0 }}
img {{ width: 100%; border-radius: 14px; margin: 0 0 30px }}
table {{ width: 100%; border-collapse: collapse; font-size: 33px; margin-bottom: 30px }}
td {{ padding: 24px 10px; border-bottom: 1px solid #2a3242 }} td:first-child {{ font-weight: 700; color: #fff }}
td.bad::after {{ content: "  →"; color: #8a929e }}
.stats {{ display: grid; grid-template-columns: 1fr 1fr; gap: 24px; margin: 40px 0 }}
.stats div {{ background: #171c26; border: 1px solid #2a3242; border-radius: 16px; padding: 30px; text-align: center }}
.stats b {{ display: block; font-size: 84px; color: #4f9cff }} .stats span {{ font-size: 30px; color: #c9ced6 }}
.stats div:last-child b {{ color: #8a929e }}
footer {{ position: absolute; left: 90px; right: 90px; bottom: 50px; display: flex; justify-content: space-between;
  color: #6b7380; font-size: 24px; border-top: 1px solid #222936; padding-top: 22px }}
</style></head><body>{slides}</body></html>"""
(ROOT / "posts" / "carousel.html").write_text(page)
print(f"wrote posts/carousel.html, {len(S)} slides")
