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
  <div class="series">RESEARCH NOTE · DECEMBER 2026</div>
  <h1>Borrowed Knowledge</h1>
  <p class="sub">When one AI model gets a fact wrong, a second model's internal "thought" about it can often fix the
  answer, with no retraining</p>
  <p class="author">Rija Sohail</p>
</header>

<section class="abstract">
<h4>Summary</h4>
<p>When a language model reads a word, it turns it into a long list of numbers that stands for what it knows about
that word. Researchers at Stanford recently showed that this list can be translated from one model to another with a
simple geometric step (a rotation), and the second model will use it as if it were its own. They also showed, as a
first example, that this can sometimes rescue facts the second model fails to recall. This note looks at that case in
depth: if the second model gets a fact <i>wrong</i>, how often can the first model's translated list correct it, in
which areas, in which languages, and why?</p>
<p>Often, yes. A small model that places the city of Carora in Canada says Venezuela once it receives the other
model's list for "Carora". Across thousands of facts, this fixes 48–56% of misplaced cities, 34% of drugs whose use the
model got wrong, and 25% of companies placed in the wrong country. The model's own list fixes only 8–16% of the same
facts, and random lists 0–6%. Looking at where the translated lists land explains why: they sit next to the right
city, among the right country's cities. The method also works when the first model reads the name in Arabic, Chinese
or Japanese. Two possible uses did not beat simpler methods, and both are reported.</p>
</section>

<h2><span>1</span>Introduction</h2>
<p>Ask a small AI model, SmolLM2, what the drug <i>thiamazole</i> treats, and it says "fungal infections". That is
wrong: thiamazole treats an overactive thyroid. A different small model, Qwen, answers correctly.</p>
<p>The usual fix would be to ask Qwen instead. This note looks at a different route. Inside Qwen, the word
"Thiamazole" becomes a list of about 1,500 numbers. That list can be translated into SmolLM2's internal "language" and
placed inside SmolLM2 while it is working on its answer. SmolLM2 then says "hyperthyroidism", which is correct. No
model is retrained, and no words pass between them, only numbers.</p>
<p>Two things make this interesting. First, the models were built by different teams, from different data, at
different sizes, yet one simple translation step lines up how they store things. Second, the translated list seems to
carry knowledge the second model is missing, not just a pointer to something it already knows. This note measures how
often that happens, checks it against controls, and looks at why it works.</p>

{fig(1, svg("fig_maps.svg"), "Each dot is a city as SmolLM2 stores it internally, flattened to two dimensions so it can be drawn. "
 "Cities from the same continent sit together. The rings are Qwen's versions of cities after translation; they land in "
 "the same groups. Right: the city of Carora. SmolLM2's own version (red cross) sits away from Venezuela, and SmolLM2 "
 "answers &ldquo;Canada&rdquo;. Qwen's translated version (star) lands among Venezuelan cities, and SmolLM2 answers "
 "&ldquo;Venezuela&rdquo;. (The 2-D view is chosen to separate continents and is fitted on SmolLM2 alone.)", "cover")}

<h2><span>2</span>Background</h2>
<div class="aside"><h5>Terms used in this note</h5>
<p><b>Language model</b>: an AI system that continues text, such as "Carora is a city in the country of …".
<b>Internal representation</b> (or <b>key</b>): the list of numbers a model forms after reading a word; it summarises what
the model associates with that word. <b>Donor</b>: the model the key is taken from (here Qwen2.5-1.5B).
<b>Recipient</b>: the model it is placed into (SmolLM2-1.7B or OLMo-2-1B). <b>Rotation</b>: a fixed geometric step that
turns one model's keys so they line up with the other's. <b>Layer</b>: models process text in stages; a layer is one stage.</p></div>
<p>In November 2026, Vivien Cheng, Jerry Liu, Morris Yau and Chris Ré at Stanford's Hazy Research published
<i>Plato's Key</i>.<sup>1</sup> They took the key a model forms for a word such as "France", learned a rotation that lines
one model's keys up with another's, and then swapped keys: in the second model, the key for "Vietnam" was replaced with
the first model's rotated key for "France". The second model then answered as if it had read "France". The name refers
to the idea that well-trained models end up with similar pictures of the world.</p>
<p>Most of their tests used facts both models already knew, so the swapped key only had to say <i>which</i> country was
meant. In a final proof of concept, they took facts the second model failed to recall but appears to store somewhere
(they call these <i>dark memories</i>) and showed that a rotated key from the first model recovers 18% of them. That
raises open questions this note takes up: how often a rotated key corrects wrong answers in general, whether this holds
beyond geography (medicines, companies) and across languages, and what the geometry looks like when it works.</p>
<div class="aside"><h5>An everyday comparison</h5>
<p>Picture two maps of the same region, drawn by different people at different angles and sizes. By matching a few
landmarks that appear on both, you can work out how to turn and resize one map to fit the other. After that, any point
on the first map can be found on the second. In this study the landmarks are facts both models know. The question is
what happens with a place the second map has drawn in the wrong spot.</p></div>

<h2><span>3</span>Method</h2>
<p><b>Models and facts.</b> The donor is Qwen2.5-1.5B. The recipients are SmolLM2-1.7B and OLMo-2-1B. All facts come
from Wikidata, a public database, so every answer can be checked: about 1,300 cities with over 100,000 people (which
country is it in?), 1,646 drugs (what does it treat?) and 2,665 companies (which country is it based in?), with at most
150 companies per country so that American firms do not dominate.</p>
{fig(2, METHOD_SVG, "How one test works. The donor reads &ldquo;Fact: Carora&rdquo; and its key is taken. The key is rotated to "
 "fit the recipient, then placed into the recipient while it reads a sentence about a different city (Lyon). If the "
 "recipient now names Carora's country, that answer can only have come from the transferred key.")}
<p><b>Learning the rotation.</b> The rotation is learned from 70% of the facts that both models answer correctly, and
then fixed. Technically, the keys are centred and related by an orthogonal Procrustes rotation with a single scale
factor, ẑ<sub>B</sub> = μ<sub>B</sub> + s·R(z<sub>A</sub> − μ<sub>A</sub>). The layers to read from and write into are chosen on
a separate set of known facts.</p>
<p><b>Gap facts.</b> A fact is a <i>gap fact</i> if the donor answers it correctly and the recipient does not. For
example, Qwen knows Carora is in Venezuela; SmolLM2 says Canada. Gap facts are never used to learn the rotation, so the
test is fair.</p>
<p><b>The swap.</b> For each gap fact, the donor's key is placed into the recipient while it reads a sentence about a
different subject with a different answer (Figure 2). This makes the test strict: the right answer cannot come from the
sentence itself.</p>
<p><b>Comparisons.</b> Each result is compared with: the recipient's <i>own</i> key for the same subject (what the
recipient already knows); the donor's key turned by a <i>random</i> rotation; the recipient's <i>average</i> key; and a
check of whether the answers simply favour popular countries. Every test is repeated on three random splits of the data,
with 95% confidence intervals and a paired significance test. As a sanity check, on facts both models know, the
donor's rotated key works about as well as the recipient's own key (86.5% vs 87.9% for SmolLM2), so the rotation itself
loses very little.</p>

<h2><span>4</span>Results: fixing wrong answers</h2>
<p>SmolLM2 places 74 cities in the wrong country that Qwen places correctly; OLMo-2 does this for 138. They include
Awka (said: India, actually Nigeria) and Gqeberha (said: Ethiopia, actually South Africa). With Qwen's rotated key, the
recipients name the right country for 56% and 48% of these cities. With their own keys, 16% and 8%. With randomly
rotated keys, under 1% (Figure 3).</p>
{fig(3, svg("fig_gaps.svg"), "How often the recipient gives the right answer on facts it normally gets wrong, using three kinds of "
 "key. Error bars show 95% confidence intervals across three data splits (cities: 222 and 414 tests; drugs: 165; "
 "companies: 1,041). The difference between the donor's key and the recipient's own key is highly significant in all "
 "four cases (p from 7×10<sup>−7</sup> to 2×10<sup>−40</sup>).")}
<p>Some "wrong" answers are really formatting. For Sassari, SmolLM2 says "Sardinia, Italy", which is correct but does not
start with the country. Counting only cases where the recipient named a <i>different country</i>, the donor key still
gives the right one 53% of the time for SmolLM2 (55 cities; own key 12%) and 48% for OLMo-2 (134 cities; own key 8%).
And when the donor-key answers are checked against randomly shuffled correct answers, they match only about 3% of the
time, so the effect is not just a lean toward common countries.</p>

<h2><span>5</span>Why it works: where the donor's key lands</h2>
<p>The results above show <i>that</i> the donor's key carries knowledge. This section looks at <i>why</i>, by asking
where the translated keys end up inside the recipient. It uses the stored city keys from the SmolLM2 test; apart from one
experiment, no model needs to be run.</p>
<div class="tiles">
 <div><b>68%</b><span>of new cities: the translated key lands closest to the same city, out of 1,077</span></div>
 <div><b>94%</b><span>it lands closest to a city in the same country</span></div>
 <div><b>0.3%</b><span>same city if the rotation is random</span></div>
</div>
<p><b>The two maps line up.</b> Take 331 cities that were not used to learn the rotation. For each, translate Qwen's key
and find the closest city key inside SmolLM2. In 225 cases it is the very same city, and in 310 a city in the same
country (Figure 1, left).</p>
<p><b>Neighbourhoods.</b> For each of the 74 cities SmolLM2 gets wrong, look at the ten closest known cities around
SmolLM2's own key, and around Qwen's translated key, and ask which country appears most. Around Qwen's key it is the
right country in 42 cases (57%); around SmolLM2's own key, in 21 (28%); with a random rotation, never. In other words,
SmolLM2 often stores the city in the wrong neighbourhood, and the donor's key moves it to the right one.</p>
<div class="keep">{neighbour_cards(["Carora", "Gqeberha", "Awka"])}
<p class="tcap"><b>Figure 4.</b> The five closest known cities inside SmolLM2, around its own key (left) and around Qwen's
translated key (right). Green: a city in the correct country. For Gqeberha, SmolLM2's own key sits among Egyptian
cities; Qwen's key sits among southern African ones.</p></div>

<p><b>A gradual blend.</b> If the donor's key really drives the answer, mixing the two keys should change the answer
step by step. The two keys were blended from 100% SmolLM2's own to 100% Qwen's, and the 74 tests re-run at each step.</p>
{fig(5, svg("fig_dial.svg"), "Share of the 74 misplaced cities answered correctly as the blend moves from SmolLM2's own key (left) "
 "to Qwen's translated key (right). One data split.")}
<p>Accuracy rises from 14% to 66% at a 70–80% blend, and is 61% with Qwen's key alone. The individual answers usually move
toward the right place in stages rather than jumping (Table 1). For Awka, SmolLM2 first says Indonesia, then Ghana (the
right region), then Nigeria (the right country).</p>
{flip_strips(["Awka", "Gqeberha", "Carora", "Dutse"])}
<p class="tcap"><b>Table 1.</b> SmolLM2's answer at each blend, from its own key (0.0) to Qwen's key (1.0). Green: correct.</p>

<p><b>Which stage of the model.</b> Models process text in layers. Taking Qwen's key from its first few layers works
poorly (27–46%); from layer 8 onwards, almost any combination works at 53–70% (Figure 6). The shared structure is spread
across the middle of both models, not tied to one exact stage.</p>
{fig(6, svg("fig_layers.svg"), "Success rate for each pair of layers: the layer the key is taken from in Qwen (across) and the layer "
 "it is placed into in SmolLM2 (up). Measured on facts both models know, averaged over three splits.")}

<h2><span>6</span>Two more domains: medicines and companies</h2>
<p><b>Medicines.</b> A first run found 141 drugs that SmolLM2 seemed to get wrong. Reading the answers showed that many
were right but worded differently from the database: "seizures" instead of <i>epilepsy</i>, or "moderate to severe pain"
instead of <i>pain</i>. Keeping only the 55 drugs where SmolLM2's answer shared no word or synonym with any correct use,
Qwen's key gave a correct use 34% of the time (95% CI 27–41), SmolLM2's own key 12%, and random keys about 5%. Example:
for velpatasvir, SmolLM2 says "certain types of cancer"; with Qwen's key it says "hepatitis C", which is correct.</p>
<p><b>Companies.</b> Of 347 companies SmolLM2 placed in the wrong country, Qwen's key fixed 25%, against 8% for SmolLM2's
own key and under 1% for random keys. For example, SmolLM2 says the insurer Axa is from Luxembourg; with Qwen's key it
says France. This domain has a lower ceiling: the layers were chosen using cities, and even on companies both models
know, SmolLM2's own key is right only 49% of the time.</p>
<div class="tblock"><table class="ex">
<thead><tr><th>Subject</th><th>SmolLM2 alone</th><th>With Qwen's key</th></tr></thead>
<tbody>
<tr><td>Thiamazole (drug)</td><td class="bad">fungal infections</td><td class="good">hyperthyroidism</td></tr>
<tr><td>Velpatasvir (drug)</td><td class="bad">certain types of cancer</td><td class="good">hepatitis C</td></tr>
<tr><td>Tafluprost (drug)</td><td class="bad">dry eye</td><td class="good">glaucoma</td></tr>
<tr><td>Amisulpride (drug)</td><td class="bad">depression</td><td class="good">schizophrenia</td></tr>
<tr><td>Axa (company)</td><td class="bad">Luxembourg</td><td class="good">France</td></tr>
<tr><td>Steiff (company)</td><td class="bad">Austria</td><td class="good">Germany</td></tr>
<tr><td>Jungheinrich (company)</td><td class="bad">Switzerland</td><td class="good">Germany</td></tr>
</tbody></table>
<p class="tcap"><b>Table 2.</b> Real answers (first words of each). Every corrected answer matches Wikidata.</p></div>

<h2><span>7</span>Across languages</h2>
<p>The rotation is learned from English names only. To see whether it works for other languages, Qwen was given each
name in Arabic, Chinese, Japanese, German or French, and its key was placed into SmolLM2, which only ever saw English.
For example, Qwen reads <span lang="ar">فرنسا</span> (France in Arabic), and SmolLM2, reading an English sentence about
another country, answers "Paris".</p>
{fig(7, svg("fig_languages.svg"), "Qwen → SmolLM2 on capitals, countries and languages. Orange: SmolLM2 reads the foreign name "
 "itself. Blue: Qwen's key from the foreign name. Grey ring: Qwen's key from the English name. Random controls: 2–4%. "
 "*German and French names are often spelled the same as in English (57% and 47% of cases), so SmolLM2 can read them.")}
<p>For Arabic, Chinese and Japanese, SmolLM2 reading the name itself gets 8–12% right; with Qwen's key from the same name,
40–53%. Chinese works best, and the likely reason is simple: Qwen knows Chinese best. Given three examples, it can name
124 of 188 capitals in Chinese, 42 in Arabic and 29 in Japanese. The same pattern appears fact by fact: when Qwen can
name a capital in that language, its foreign key works about as well as its English key (86–102%); when it cannot, about
half as well (45–51%).</p>
{fig(8, svg("fig_fluency.svg"), "How well the foreign-language key works compared with the English key, split by whether Qwen can "
 "name that capital in the foreign language. 102% is within normal variation of 100%.")}

<h2><span>8</span>What did not work</h2>
<p><b>Reading technical terms in other languages.</b> Could the key help a model understand a drug name written in
Chinese, say in a research paper? It helps: 44% correct, against 1% when SmolLM2 reads the Chinese name itself. But a
simpler approach works better. Asking Qwen to translate the name into English and then asking SmolLM2 gives 71%. For
Japanese drug names the key does not work at all (5%, the same as random), even though Qwen's key from the English name
works (60%).</p>
{fig(9, svg("fig_drugs_translate.svg"), "Drug names written in Chinese or Japanese. Translating the name first and then asking "
 "works better than passing the key.")}
<p><b>Spotting a model's mistakes.</b> If a foreign-language key transfers poorly, maybe Qwen does not really know that
fact in that language. Across five languages, transfer does rise with how well Qwen knows the language. But for
individual facts, it is no better than chance at finding Qwen's mistakes once a simple three-example check has been run
(AUC 0.50, where 0.5 means no better than a coin flip).</p>

<h2><span>9</span>What this means, and its limits</h2>
<p>Across cities, medicines and companies, and on two different recipient models, a translated key from one model often
fixes facts the other gets wrong, far more often than any control. The analysis suggests a simple explanation: the two
models agree not only on <i>which</i> thing a name refers to, but on <i>where</i> it belongs among everything else they
know. When the donor's key carries a city into the right neighbourhood, the recipient reads the answer from there.</p>
<ul>
<li><b>Small scale.</b> One donor and two recipients, all small (1–2 billion parameters), and simple one-step facts.</li>
<li><b>Not a replacement for asking.</b> If the donor can simply be asked, it is right on all of these facts. The value of
the result is what it shows about how models store knowledge.</li>
<li><b>The recipient must know the answer word.</b> The key helps SmolLM2 choose Venezuela; it cannot teach it a country
it has never heard of.</li>
<li><b>Imperfect labels.</b> "Gets it wrong" is judged from one question, and Wikidata's lists of drug uses are incomplete.</li>
<li><b>Dark memories not separated.</b> Plato's Key distinguishes facts the recipient stores but fails to recall; this
note has not yet checked which of its gap facts are of that kind.</li>
<li><b>Related work</b> on aligning and combining models has not yet been reviewed in full.</li>
</ul>
<p>Next steps include more model pairs, larger models, choosing layers for each domain, and harder kinds of facts.</p>

<h2 class="nonum">Credit and reproducibility</h2>
<p>The transfer method is from Hazy Research at Stanford. All facts are from Wikidata. Every test uses three random splits,
except the blending experiment (one split). Code, data and every model answer behind every number are available.</p>
<p class="refs"><sup>1</sup> V. Cheng, J. Liu, M. Yau, C. Ré. <i>Plato's Key.</i> Hazy Research blog, Stanford, 25 Nov 2026.
hazyresearch.stanford.edu/blog/2026-11-25-platos-key<br>Code and data: github.com/rijasohail3848/model-diplomacy</p>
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
.nonum {{ margin-top: 22pt; }}
.refs {{ font-size: 8.6pt; color: #4f5963; line-height: 1.5; }}
sup {{ font-size: 7pt; line-height: 0; }}
"""

html_doc = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Borrowed Knowledge: Rija Sohail</title>
<style>{CSS}</style></head><body>{BODY}</body></html>"""
(P / "borrowed_knowledge.html").write_text(html_doc)
print("wrote paper/borrowed_knowledge.html")
