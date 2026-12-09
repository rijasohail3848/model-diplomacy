"""Build the long-form write-up: paper/borrowed_knowledge.html (+ PDF via headless Chrome).
Figures come from src/make_paper_figures.py (paper/fig_*.svg) and are inlined; the neighbour cards and
answer-flip strips are built from results/mechanism.json and results/dial.json.
Export:
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless --no-pdf-header-footer \
     --print-to-pdf=paper/borrowed_knowledge.pdf paper/borrowed_knowledge.html
"""
import html, json, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent.parent
P = ROOT / "paper"
MECH = json.load(open(ROOT / "results" / "mechanism.json"))
DIAL = json.load(open(ROOT / "results" / "dial.json"))


def svg(name):
    s = (P / name).read_text()
    s = re.sub(r"<\?xml.*?\?>|<!DOCTYPE.*?>", "", s, flags=re.S)
    return re.sub(r'<svg ([^>]*?)width="[^"]*" height="[^"]*"', r'<svg \1', s, count=1)


def fig(n, body, cap, cls=""):
    return f'<figure class="{cls}">{body}<figcaption><b>Figure {n}.</b> {cap}</figcaption></figure>'


def neighbour_cards(cities):
    det = {d["city"]: d for d in MECH["gap_detail"]}
    out = []
    for c in cities:
        d = det[c]; truth = d["truth"]
        def lst(ns):
            items = []
            for n in ns:
                ok = n.endswith(f"({truth})")
                items.append(f'<li class="{"ok" if ok else "no"}">{html.escape(n)}</li>')
            return "".join(items)
        out.append(f"""<div class="nb"><div class="nbh"><b>{c}</b> <span>is in {truth}. SmolLM2 says
        <i>{html.escape(d['recipient_said'].rstrip('.'))}</i>.</span></div>
        <div class="nbc"><div><h6>Nearest cities to SmolLM2's own key</h6><ol>{lst(d['own']['neighbours'])}</ol></div>
        <div><h6>Nearest cities to Qwen's rotated key</h6><ol>{lst(d['donor']['neighbours'])}</ol></div></div></div>""")
    return '<div class="nbs">' + "".join(out) + "</div>"


def flip_strips(cities, idx=(0, 2, 4, 6, 8, 10)):
    rows = {r["y"]: r for r in DIAL["per"]}
    head = "".join(f"<th>{DIAL['alphas'][i]:.1f}</th>" for i in idx)
    body = ""
    for c in cities:
        r = rows[c]
        cells = "".join(f'<td class="{"ok" if r["gens"][i][1] else "no"}">{html.escape(r["gens"][i][0].rstrip("."))}</td>' for i in idx)
        body += f"<tr><th>{c}</th>{cells}</tr>"
    return f'<table class="flip"><thead><tr><th>Donor share →</th>{head}</tr></thead><tbody>{body}</tbody></table>'


METHOD_SVG = """
<svg viewBox="0 0 620 250" xmlns="http://www.w3.org/2000/svg" font-family="Helvetica Neue, Helvetica, Arial" font-size="12.5">
 <defs><marker id="ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto">
   <path d="M0,0 L10,5 L0,10 z" fill="#5c6670"/></marker></defs>
 <rect x="10" y="20" width="180" height="150" rx="10" fill="#f3f7fd" stroke="#257de0"/>
 <text x="100" y="44" text-anchor="middle" font-weight="700" fill="#191919">Donor model (Qwen)</text>
 <text x="100" y="72" text-anchor="middle" fill="#5c6670">reads</text>
 <text x="100" y="94" text-anchor="middle" font-weight="700" fill="#257de0">"Fact: Carora"</text>
 <text x="100" y="124" text-anchor="middle" fill="#5c6670">hidden state at the</text>
 <text x="100" y="140" text-anchor="middle" fill="#5c6670">last token = the "key"</text>
 <circle cx="100" cy="158" r="6" fill="#257de0"/>
 <line x1="192" y1="95" x2="252" y2="95" stroke="#5c6670" stroke-width="1.5" marker-end="url(#ar)"/>
 <rect x="255" y="55" width="110" height="80" rx="10" fill="#fff" stroke="#8f98a3" stroke-dasharray="4 3"/>
 <text x="310" y="84" text-anchor="middle" font-weight="700" fill="#191919">Rotate</text>
 <text x="310" y="102" text-anchor="middle" fill="#5c6670">+ rescale</text>
 <text x="310" y="122" text-anchor="middle" font-size="11" fill="#8f98a3">fit on shared facts</text>
 <line x1="367" y1="95" x2="427" y2="95" stroke="#5c6670" stroke-width="1.5" marker-end="url(#ar)"/>
 <rect x="430" y="20" width="180" height="150" rx="10" fill="#fafafa" stroke="#8f98a3"/>
 <text x="520" y="44" text-anchor="middle" font-weight="700" fill="#191919">Recipient (SmolLM2)</text>
 <text x="520" y="72" text-anchor="middle" fill="#5c6670">its own prompt:</text>
 <text x="520" y="92" text-anchor="middle" fill="#191919">"Fact: <tspan fill="#ec4647" text-decoration="line-through">Lyon</tspan><tspan fill="#257de0" font-weight="700">●</tspan> is a city</text>
 <text x="520" y="108" text-anchor="middle" fill="#191919">in the country of …"</text>
 <text x="520" y="136" text-anchor="middle" fill="#5c6670">key swapped in at "Lyon"</text>
 <text x="520" y="158" text-anchor="middle" font-weight="700" fill="#00a07f">→ "Venezuela"</text>
 <text x="310" y="210" text-anchor="middle" fill="#5c6670" font-size="12">Alone, SmolLM2 says Carora is in <tspan fill="#ec4647" font-weight="700">Canada</tspan>.
   With Qwen's rotated key it says <tspan fill="#00a07f" font-weight="700">Venezuela</tspan>.</text>
 <text x="310" y="232" text-anchor="middle" fill="#8f98a3" font-size="11">The prompt is about a different city, so the right answer can only come from the swapped key.</text>
</svg>"""

BODY = f"""
<header class="title">
  <div class="series">DECEMBER 2026 · RESEARCH NOTE</div>
  <h1>Borrowed Knowledge</h1>
  <p class="author">Rija Sohail</p>
</header>

<p class="intro"><i>Plato's Key</i><sup>1</sup> showed that one language model can use another's internal representations
through a rotation and one global scale, fit in closed form. As a proof of concept, rotated keys from a donor model
also unlocked 18% of a recipient's <i>dark memories</i>: facts it stores but fails to recall. How far does this go?
When a model gets a fact wrong, how often can another model's representation correct it, does this hold beyond simple
geography, does it cross languages, and what does the geometry look like when it works?</p>

<p class="intro">Often, quite far. SmolLM2-1.7B, prompted with "Fact: Carora is a city in the country of",
answers "Canada". We take Qwen2.5-1.5B's hidden state at "Carora", rotate and scale it, and swap it in for SmolLM2's
state at a <i>different</i> city. SmolLM2 now answers "Venezuela" (Fig. 1). No weights change, and no text passes
between the models.</p>

{fig(1, svg("fig_maps.svg"), "Where city representations sit inside SmolLM2. Dots: SmolLM2's own keys for cities it knows, "
 "coloured by continent. Rings: Qwen's keys for held-out cities after rotation. The 2-D view is a projection that separates "
 "continents, fit on SmolLM2's keys alone. Right: for Carora, SmolLM2's own key (cross) sits away from Venezuela and it "
 "answers &ldquo;Canada&rdquo;; Qwen's rotated key (star) lands among Venezuelan cities and it answers &ldquo;Venezuela&rdquo;.", "cover")}

<p class="lead">Our main findings:</p>
<ul class="findings">
<li><b>Rotated keys correct wrong answers.</b> On cities the recipient places in the wrong country, a rotated donor key
gives the right country 56% of the time for SmolLM2 and 48% for OLMo-2-1B, against 16% and 8% with the recipient's own
key and under 1% for random rotations (Fig. 3).</li>
<li><b>The effect holds beyond geography.</b> On drugs the recipient gets wrong (what does it treat?), 34% vs 12%. On
companies placed in the wrong country, 25% vs 8%.</li>
<li><b>The recipient misfiles; the donor key refiles.</b> A rotated key lands nearest the <i>same city</i> in 68% of
held-out cases, out of 1,077. For misplaced cities, the recipient's own key often sits among the wrong country's cities;
the donor key moves it to the right neighbourhood (57% vs 28%; Fig. 4). Blending the two keys moves the answer across
the map, one region at a time (Fig. 5).</li>
<li><b>Keys cross scripts.</b> A rotation fit only on English names transfers keys built from Arabic, Chinese and Japanese
names (40–53%, vs 8–12% when the recipient reads the name itself), in proportion to how well the donor knows the
language (Figs. 7–8).</li>
</ul>
<p>These results fit Plato's Key's reading of failed recall: often a model's representation of a fact is misplaced
rather than missing, and a better-placed key from another model can put it right.</p>

<h2><span>1</span>Rotated keys correct wrong answers</h2>
<p>Factual recall in language models resembles a key–value lookup. Early and middle layers build a <i>key</i> at the last
token of the subject ("Carora"), a vector of about 1,500–2,000 numbers; later layers use it to retrieve the answer
("Venezuela"). Following Plato's Key, we map keys between models with an orthogonal Procrustes rotation and one global
scale, ẑ<sub>B</sub> = μ<sub>B</sub> + s·R(z<sub>A</sub> − μ<sub>A</sub>), and swap the mapped key into the recipient (Fig. 2).</p>
{fig(2, METHOD_SVG, "One swap. The donor's key for the subject is rotated and scaled, then written over the recipient's key "
 "for a different subject inside the recipient's own prompt. If the recipient now gives the donor subject's answer, it can "
 "only have come from the swapped key.")}
<p>The donor is Qwen2.5-1.5B; the recipients are SmolLM2-1.7B and OLMo-2-1B, built by different groups on different data.
Facts come from Wikidata: about 1,300 cities (country), 1,646 drugs (condition treated) and 2,665 companies (country, at
most 150 per country). A <i>gap fact</i> is one the donor answers correctly and the recipient does not. We fit the map on
70% of the facts both models recall, select swap layers on a separate validation set, and never use gap facts for either.
We compare the rotated donor key against the recipient's own key for the same subject, a random rotation, the
recipient's mean key, and donor-key outputs scored against shuffled answers, over three random splits.</p>
{fig(3, svg("fig_gaps.svg"), "Accuracy on facts the recipient gets wrong. Error bars: 95% Wilson intervals over three splits "
 "(cities 222 and 414 swaps; drugs 165; companies 1,041). Paired sign tests, donor key vs own key: p = 4×10<sup>−19</sup>, "
 "2×10<sup>−40</sup>, 7×10<sup>−7</sup>, 9×10<sup>−34</sup>.")}
<p><b>A rotated donor key corrects about half of misplaced cities.</b> SmolLM2 places 74 cities in the wrong country that Qwen
places correctly, OLMo-2 138, among them Awka (said India, actually Nigeria) and Gqeberha (said Ethiopia, actually South
Africa). The rotated donor key gives the right country for 56.3% and 47.8% of them. On facts both models know, the same
map performs on par with the recipient's own key (86.5% vs 87.9% for SmolLM2), so little is lost in translation.</p>
<p><b>The effect survives the obvious confounds.</b> Some gaps are formatting: for Sassari, SmolLM2 answers "Sardinia,
Italy". Restricting to cases where the recipient named a different country, the donor key is right 53% (SmolLM2, 55
cities) and 48% (OLMo-2, 134 cities) of the time. Scored against shuffled answers, donor-key outputs match about 3%, so
the key does not simply push toward common countries.</p>
<p><b>The effect holds for medicines and companies.</b> A first pass found 141 drugs that SmolLM2 seemed to get wrong, but
many answers were right and worded differently ("seizures" for <i>epilepsy</i>). On the 55 strict gaps, where the answer
shares no word or synonym with any accepted condition, the donor key is right 33.9% of the time (95% CI 27–41), the own
key 12.1% and controls about 5%. On 347 misplaced companies, only 4 of them rewordings, the donor key is right 25.1% of
the time against 7.8%. Companies have a lower ceiling: layers were chosen on cities, and even on companies both models
know, the recipient's own key scores 49%.</p>
<div class="tblock"><table class="ex">
<thead><tr><th>Subject</th><th>Recipient alone</th><th>With rotated donor key</th></tr></thead>
<tbody>
<tr><td>Thiamazole (drug)</td><td class="bad">fungal infections</td><td class="good">hyperthyroidism</td></tr>
<tr><td>Velpatasvir (drug)</td><td class="bad">certain types of cancer</td><td class="good">hepatitis C</td></tr>
<tr><td>Tafluprost (drug)</td><td class="bad">dry eye</td><td class="good">glaucoma</td></tr>
<tr><td>Amisulpride (drug)</td><td class="bad">depression</td><td class="good">schizophrenia</td></tr>
<tr><td>Axa (company)</td><td class="bad">Luxembourg</td><td class="good">France</td></tr>
<tr><td>Steiff (company)</td><td class="bad">Austria</td><td class="good">Germany</td></tr>
<tr><td>Jungheinrich (company)</td><td class="bad">Switzerland</td><td class="good">Germany</td></tr>
</tbody></table>
<p class="tcap"><b>Table 1.</b> SmolLM2's answers (first words). Every corrected answer matches Wikidata.</p></div>
<p class="take">One model's key can supply a fact another model gets wrong, across three domains and two recipients.</p>

<h2><span>2</span>The donor key lands in the right neighbourhood</h2>
<p>Plato's Key showed that representations are interchangeable. Here we ask <i>where</i> a rotated key lands in the
recipient's space, using the stored city keys from the SmolLM2 experiment. Except for the blending experiment, no model
is run.</p>
<div class="tiles">
 <div><b>68%</b><span>held-out cities whose rotated key is nearest the same city, out of 1,077</span></div>
 <div><b>94%</b><span>nearest a city in the same country</span></div>
 <div><b>0.3%</b><span>same city under a random rotation</span></div>
</div>
<p><b>The two maps align closely.</b> For 331 cities not used to fit the map, the recipient key nearest to the rotated donor
key belongs to the same city in 225 cases and to a city in the same country in 310 (Fig. 1, left).</p>
<p><b>Misplaced cities are misfiled.</b> For each of the 74 cities SmolLM2 gets wrong, we take the ten nearest known cities
around SmolLM2's own key and around Qwen's rotated key. The most common country among them is correct for 57% of cities
around the donor key, 28% around the own key, and none under a random rotation (Fig. 4).</p>
<div class="keep">{neighbour_cards(["Carora", "Gqeberha", "Awka"])}
<p class="tcap"><b>Figure 4.</b> The five nearest known cities in SmolLM2's space, around its own key (left) and Qwen's
rotated key (right). Green: correct country. SmolLM2 files Gqeberha among Egyptian cities; Qwen's key places it among
southern African ones.</p></div>
<p><b>Blending moves the answer across the map.</b> We interpolate between the two keys, (1−α)·own + α·donor, and re-run
the 74 swaps at each α. Accuracy rises from 14% at α = 0 to 66% at α = 0.7–0.8 and is 61% at α = 1 (Fig. 5). Answers
rarely jump straight to the right one; they move geographically, often through the right region first (Table 2).</p>
{fig(5, svg("fig_dial.svg"), "Accuracy on 74 misplaced cities as the key moves from SmolLM2's own (α = 0) to Qwen's rotated key "
 "(α = 1). One split.")}
{flip_strips(["Awka", "Gqeberha", "Carora", "Dutse"])}
<p class="tcap"><b>Table 2.</b> SmolLM2's answer at selected α. Green: correct.</p>
<p><b>The shared map is broad.</b> Transfer is weak when the key is read from the donor's first few layers (27–46%) and
flat at 53–70% from donor layer 8 onward (Fig. 6). The alignment is a property of the middle of both networks, not of
one lucky layer pair.</p>
{fig(6, svg("fig_layers.svg"), "Validation transfer accuracy on facts both models know, for each donor layer (across) and "
 "recipient layer (up), averaged over three splits.")}
<p class="take">The recipient's representation is often in the wrong place. A rotated key from another model puts it back.</p>

<h2><span>3</span>Keys cross scripts</h2>
<p>We fit the rotation on English names only. Then we give the donor each name in Arabic, Chinese, Japanese, German or
French, rotate its key with the English-fit map, and swap it into SmolLM2, which sees only English. For example, Qwen
reads <span lang="ar">فرنسا</span> (France), and SmolLM2, prompted about a different country's capital, answers "Paris".</p>
{fig(7, svg("fig_languages.svg"), "Qwen2.5-1.5B → SmolLM2-1.7B on capital, country and language facts. Orange: the recipient reads "
 "the foreign name. Blue: the donor's key from the foreign name. Grey ring: the donor's key from the English name. Random "
 "controls: 2–4%. *German and French names match English in 57% and 47% of facts, which is why SmolLM2 can read them.")}
<p><b>An English-fit rotation carries non-Latin scripts.</b> For Arabic, Chinese and Japanese names, SmolLM2 alone gets
8–12% right; with the donor's key from the same name, 40–53%.</p>
<p><b>Transfer follows the donor's fluency.</b> Chinese transfers best, and Qwen knows it best: with three examples it names
124 of 188 capitals in Chinese, 42 in Arabic and 29 in Japanese. Per fact, a foreign key keeps 86–102% of the English
key's accuracy when the donor can name the capital in that language, and 45–51% when it cannot (Fig. 8).</p>
{fig(8, svg("fig_fluency.svg"), "Foreign-key accuracy as a share of English-key accuracy, split by whether the donor can name the "
 "capital in that language (3-shot). 102% is within noise of 100%.")}
<p class="take">A language reaches the shared space only as well as the donor knows it.</p>

<h2><span>4</span>What did not work</h2>
<p><b>Reading foreign technical terms.</b> Keys from Chinese drug names transfer (44%, vs 1% when SmolLM2 reads the name),
but having the donor translate the name and querying in English works better (71%). For Japanese drug names, written in
katakana, the key is at control level (5%) while the English-name key works (60%).</p>
{fig(9, svg("fig_drugs_translate.svg"), "Drug names in Chinese or Japanese. Translating first beats passing the key in both languages.")}
<p><b>Flagging a model's errors.</b> Transfer rates rank with the donor's fluency across five languages (Spearman 0.90,
n = 5), but at the level of single facts they do not identify the donor's mistakes beyond a 3-shot check (AUC 0.50, 95% CI
0.40–0.61).</p>
<p class="take">The key shows that models share meaning. It is not a better translator or error detector.</p>

<h2 class="nonum">Looking ahead</h2>
<p>A closed-form rotation lets one model correct another's wrong answers, and the geometry suggests why: models agree not
only on which entity a name denotes but on where it sits among everything else they know. This is a small study, with one
donor, two recipients of 1–2B parameters, and one-hop facts. If the donor can simply be asked, it is right on every gap
fact by construction, so the result is about shared representations rather than a replacement for asking. The recipient
must already be able to produce the answer word; the key selects, it does not teach a new name. We have not yet checked
which of our gap facts are dark memories in Plato's Key's sense, and "gets it wrong" rests on one prompt.</p>
<p>Two directions seem most promising: understanding the shared geometry, with more and larger model pairs, per-domain
layer selection and multi-hop facts; and asking when another model's representation is a cheaper fix than retraining.</p>

<h2 class="nonum">Acknowledgements</h2>
<p>The transfer method is from Hazy Research at Stanford. Facts are from Wikidata. Code, data and every model output
behind every number are at github.com/rijasohail3848/model-diplomacy.</p>
<p class="refs"><sup>1</sup> V. Cheng, J. Liu, M. Yau, C. Ré. <i>Plato's Key.</i> Hazy Research blog, Stanford, 25 Nov 2026.
hazyresearch.stanford.edu/blog/2026-11-25-platos-key</p>
"""

SANS = '"Avenir Next", Helvetica, sans-serif'
CSS = f"""
@page {{ size: 6.5in 9in; margin: 0.6in 0.62in 0.7in; }}
@page {{ @bottom-center {{ content: counter(page); font: 8.5pt {SANS}; color: #8f98a3; }} }}
@page :first {{ @bottom-center {{ content: none; }} }}
* {{ box-sizing: border-box; }}
html {{ -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
body {{ margin: 0; font: 10.4pt/1.52 Charter, "Iowan Old Style", Georgia, serif; color: #1d2329; hyphens: auto; }}
.title {{ padding: 0.12in 0 0.08in; }}
.series {{ font: 600 7.6pt/1 {SANS}; letter-spacing: .14em; color: #257de0; }}
h1 {{ font: 700 30pt/1.05 {SANS}; letter-spacing: -.01em; margin: 12pt 0 8pt; }}
.sub {{ font-size: 12pt; line-height: 1.38; color: #3d4650; margin: 0 0 10pt; }}
.author {{ font: 600 10pt {SANS}; margin: 0; }}
.hero {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 7pt; margin: 8pt 0 5pt; }}
.card {{ border: 1px solid #e1e5ea; border-radius: 8px; padding: 7pt 9pt; font-family: {SANS}; background: #fbfcfd; }}
.card .k {{ display: block; font-size: 6.6pt; letter-spacing: .12em; text-transform: uppercase; color: #8f98a3; }}
.card b {{ display: block; font-size: 10pt; margin: 1pt 0 3pt; }}
.card s {{ display: block; color: #c53b3b; font-size: 8.6pt; text-decoration-thickness: 1px; }}
.card em {{ display: block; color: #00875f; font-style: normal; font-weight: 700; font-size: 9.2pt; }}
.card em::before {{ content: "→ "; color: #8f98a3; font-weight: 400; }}
.herocap {{ font: 8.2pt/1.4 {SANS}; color: #5c6670; margin: 0 0 10pt; }}
.herocap .r {{ color: #c53b3b; }} .herocap .g {{ color: #00875f; }}
.abstract {{ background: #f5f7f9; border-radius: 8px; padding: 11pt 14pt; margin: 0 0 6pt; break-inside: avoid; }}
.abstract h4 {{ font: 700 8pt {SANS}; letter-spacing: .12em; text-transform: uppercase; color: #5c6670; margin: 0 0 5pt; }}
.abstract p {{ margin: 0 0 5pt; font-size: 9.1pt; line-height: 1.45; }}
h2 {{ font: 700 15pt/1.2 {SANS}; margin: 20pt 0 7pt; break-after: avoid; }}
h2 span {{ display: inline-block; width: 24pt; color: #257de0; }}
h3 {{ font: 700 11.5pt {SANS}; margin: 15pt 0 5pt; break-after: avoid; }}
p {{ margin: 0 0 8pt; orphans: 3; widows: 3; }}
ol, ul {{ margin: 0 0 9pt; padding-left: 16pt; }} li {{ margin-bottom: 4pt; }}
figure {{ margin: 12pt 0; break-inside: avoid; }}
figure svg {{ width: 100%; height: auto; display: block; }}
figcaption, .tcap {{ font: 8.2pt/1.42 {SANS}; color: #4f5963; margin-top: 6pt; }}
.tcap {{ margin-bottom: 10pt; }}
.aside {{ background: #f3f7fd; border-left: 3px solid #257de0; padding: 10pt 13pt 4pt; margin: 12pt 0; break-inside: avoid; border-radius: 0 6px 6px 0; }}
.aside.warn {{ background: #fff7f1; border-left-color: #f47230; }}
.aside h5 {{ font: 700 9.5pt {SANS}; margin: 0 0 4pt; }}
.aside p {{ font-size: 9.6pt; }}
.quiz {{ border: 1px dashed #b9c1ca; border-radius: 8px; padding: 10pt 13pt; margin: 12pt 0; font-size: 9.8pt; break-inside: avoid; }}
.quiz .ans {{ display: block; margin-top: 6pt; font: 8.6pt/1.4 {SANS}; color: #5c6670; }}
.tiles {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 8pt; margin: 10pt 0 12pt; break-inside: avoid; }}
.tiles div {{ border-top: 3px solid #257de0; background: #f5f8fc; border-radius: 0 0 8px 8px; padding: 8pt 10pt; font-family: {SANS}; }}
.tiles div:last-child {{ border-top-color: #c4cad1; }}
.tiles b {{ display: block; font-size: 22pt; line-height: 1.05; color: #257de0; }}
.tiles div:last-child b {{ color: #8f98a3; }}
.tiles span {{ font-size: 7.8pt; line-height: 1.35; color: #4f5963; display: block; margin-top: 3pt; }}
.nbs {{ display: flex; flex-direction: column; gap: 7pt; margin: 10pt 0 2pt; break-inside: avoid; }}
.nb {{ border: 1px solid #e1e5ea; border-radius: 8px; padding: 7pt 10pt; font-family: {SANS}; }}
.nbh {{ font-size: 9pt; margin-bottom: 4pt; }} .nbh span {{ color: #5c6670; }}
.nbc {{ display: grid; grid-template-columns: 1fr 1fr; gap: 12pt; }}
.nb h6 {{ font-size: 6.8pt; letter-spacing: .1em; text-transform: uppercase; color: #8f98a3; margin: 0 0 2pt; }}
.nb ol {{ margin: 0; padding-left: 13pt; font-size: 7.9pt; line-height: 1.4; }} .nb li {{ margin: 0; }}
.nb li.ok {{ color: #00875f; font-weight: 600; }} .nb li.no {{ color: #6b7580; }}
.okc {{ color: #00875f; font-weight: 700; }} .noc {{ color: #c53b3b; }} .starc {{ color: #257de0; }}
table.flip {{ width: 100%; border-collapse: collapse; font: 8.1pt/1.25 {SANS}; margin: 8pt 0 2pt; break-inside: avoid; table-layout: fixed; }}
table.flip th, table.flip td {{ padding: 4pt 3pt; border-bottom: 1px solid #e6e9ed; text-align: center; }}
table.flip thead th {{ font-size: 7pt; color: #5c6670; border-bottom: 1.2px solid #1d2329; }}
table.flip tbody th {{ text-align: left; font-weight: 700; }}
table.flip td.no {{ color: #c53b3b; }} table.flip td.ok {{ color: #00875f; font-weight: 700; background: #effaf5; }}
table.ex {{ width: 100%; border-collapse: collapse; font: 9pt/1.3 {SANS}; margin: 10pt 0 2pt; }}
table.ex th {{ text-align: left; font-weight: 700; font-size: 7.8pt; letter-spacing: .08em; text-transform: uppercase; color: #5c6670; border-bottom: 1.2px solid #1d2329; padding: 4pt 6pt; }}
table.ex td {{ padding: 4pt 6pt; border-bottom: 1px solid #e6e9ed; }}
td.bad {{ color: #c53b3b; }} td.good {{ color: #00875f; font-weight: 600; }}
.tblock, .keep {{ break-inside: avoid; }}
.journey {{ display: grid; grid-template-columns: 1.25fr 1fr 1fr; gap: 9pt; margin: 8pt 0 2pt; font-family: {SANS}; break-inside: avoid; }}
.day h6 {{ font-size: 7.4pt; letter-spacing: .12em; text-transform: uppercase; color: #257de0; margin: 0 0 5pt; border-bottom: 1px solid #d8dde3; padding-bottom: 3pt; }}
.st {{ position: relative; padding: 0 0 6pt 13pt; font-size: 7.8pt; line-height: 1.33; }}
.st::before {{ content: "●"; position: absolute; left: 0; top: 0; font-size: 8pt; }}
.st.ok::before {{ color: #00875f; }} .st.no::before {{ color: #c53b3b; }} .st.star::before {{ content: "★"; color: #257de0; font-size: 9pt; top: -1pt; }}
.st b {{ display: block; font-size: 8.3pt; }} .st span {{ color: #4f5963; }}
.intro {{ font-size: 10.4pt; }}
.lead {{ margin: 6pt 0 4pt; font-weight: 700; }}
ul.findings {{ padding-left: 14pt; }} ul.findings li {{ margin-bottom: 5pt; }}
.take {{ border-left: 3px solid #257de0; padding: 2pt 0 2pt 10pt; margin: 12pt 0 4pt; font-style: italic; color: #2b3640; break-inside: avoid; }}
figure.cover {{ margin: 8pt 0 6pt; }} figure.cover svg {{ width: 90%; margin: 0 auto; }}
.nonum {{ margin-top: 22pt; }}
.refs {{ font-size: 8.6pt; color: #4f5963; line-height: 1.5; }}
sup {{ font-size: 7pt; line-height: 0; }}
"""

html_doc = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Borrowed Knowledge: Rija Sohail</title>
<style>{CSS}</style></head><body>{BODY}</body></html>"""
(P / "borrowed_knowledge.html").write_text(html_doc)
print("wrote paper/borrowed_knowledge.html")
