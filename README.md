# Model Diplomacy: Borrowed Knowledge

**When one AI model gets a fact wrong, another model's internal representation of that fact can often fix the answer, with no retraining and no text passed between them.**

📄 **Read the research note:** [Borrowed Knowledge (PDF, 13 pages)](paper/borrowed_knowledge.pdf)

🔗 **Builds on:** [Plato's Key](https://hazyresearch.stanford.edu/blog/2026-11-25-platos-key), Hazy Research, Stanford (V. Cheng, J. Liu, M. Yau, C. Ré, Nov 2026)

![Rotated keys from one model land in the right place in another](figures/fig_maps.png)

*Each dot is a city as SmolLM2 stores it internally. The rings are Qwen's versions, translated into SmolLM2's space with one rotation. Right: SmolLM2 alone says Carora is in Canada. Given Qwen's translated key, it says Venezuela.*

---

## The idea in one minute

When a language model reads a word such as "Carora", it turns it into a long list of numbers: its **key** for that word. Plato's Key showed that one model's keys can be lined up with another's using a single **rotation**, learned from facts both models know. Then a key from model A can be placed inside model B, and B answers as if it had read the word itself.

That work used only facts **both** models knew. This project asks a harder question:

> If model B gets a fact **wrong**, can model A's rotated key correct it?

Often, yes.

| Subject | Small model alone | With the other model's key |
|---|---|---|
| Carora (city) | Canada ❌ | **Venezuela** ✅ |
| Gqeberha (city) | Ethiopia ❌ | **South Africa** ✅ |
| Thiamazole (drug) | fungal infections ❌ | **hyperthyroidism** ✅ |
| Velpatasvir (drug) | certain types of cancer ❌ | **hepatitis C** ✅ |
| Axa (company) | Luxembourg ❌ | **France** ✅ |
| Jungheinrich (company) | Switzerland ❌ | **Germany** ✅ |

*Real outputs. Donor: Qwen2.5-1.5B. Recipients: SmolLM2-1.7B and OLMo-2-1B. Facts from Wikidata.*

## Main results

![Accuracy on facts the recipient gets wrong](figures/fig_gaps.png)

| Domain (recipient) | Facts it gets wrong | Donor's rotated key | Recipient's own key | Random rotation |
|---|---|---|---|---|
| Cities (SmolLM2) | 74 | **56%** | 16% | 1% |
| Cities (OLMo-2) | 138 | **48%** | 8% | 1% |
| Drugs, what they treat (SmolLM2) | 55 | **34%** | 12% | 5% |
| Companies, home country (SmolLM2) | 347 | **25%** | 8% | 1% |

Three random splits, 95% confidence intervals, paired sign tests (p from 7×10⁻⁷ to 2×10⁻⁴⁰). The rotation never sees a test fact, and the key is placed into a sentence about a *different* subject, so the right answer can only come from the key.

## Why it works

**The two models' maps line up.** For cities the rotation never saw, the translated key lands closest to the *same city* 68% of the time, out of 1,077 cities (random rotation: 0.3%). For cities the recipient gets wrong, its own key often sits among the wrong country's cities; the donor's key moves it into the right neighbourhood (57% vs 28%).

**Answers move across the map.** Blending the recipient's own key into the donor's step by step, accuracy rises from 14% to 66%, and the answers travel geographically: Awka goes Indonesia → Ghana → Nigeria.

<p>
<img src="figures/fig_dial.png" width="49%" alt="Blending the two keys">
<img src="figures/fig_layers.png" width="49%" alt="Which layers carry the shared map">
</p>

## It also crosses languages

The rotation is learned from **English names only**, yet a key Qwen builds from an **Arabic, Chinese or Japanese** name still works inside SmolLM2, which only reads English: 40–53% correct, against 8–12% when SmolLM2 reads the foreign name itself. Transfer is strongest in the language the donor knows best.

![Across languages](figures/fig_languages.png)

## Possible uses, and what did not work

What this could be useful for:
- **Studying how models store knowledge.** Different models, from different teams and data, organise facts in nearly the same geometry. This is a cheap probe of that shared structure.
- **Model-to-model knowledge transfer without text.** Settings where models can exchange internal states but not prompts or weights.
- **Diagnosing what a model knows.** Looking at where a model places an entity, compared with a stronger model, shows *why* it answers wrongly (e.g. Gqeberha stored among Egyptian cities).

Tested and **did not** beat simple baselines (reported in full):
- **Reading foreign technical terms:** for drug names written in Chinese, translating first (71%) beats passing the key (44%). For Japanese drug names the key fails.
- **Detecting a model's own mistakes** from how well its keys transfer: no better than chance at the fact level (AUC 0.50).

**Limits:** small models (1–2B), one donor, simple one-step facts. If you can ask the donor directly, it is right on every one of these facts; the interest is in what this shows about shared representations.

## Run it

```bash
uv venv .venv --python 3.12 && uv pip install --python .venv/bin/python -r requirements.txt
.venv/bin/python src/fetch_cities.py                   # Wikidata -> data/cities_en.json
.venv/bin/python src/gap_test.py                       # knowledge-gap test: Qwen2.5-1.5B -> SmolLM2-1.7B
.venv/bin/python src/mechanism.py                      # where the keys land (no model run)
.venv/bin/python src/dial.py                           # blend own key -> donor key
.venv/bin/python src/make_paper_figures.py && python3 src/make_paper.py   # figures + paper HTML
```

Small models in bfloat16, one loaded at a time. Data used here is included in `data/`; every model output behind every number is in `results/`. Large hidden-state caches are not included and are rebuilt on first run.

## Repository map

| Path | What it is |
|---|---|
| [`paper/`](paper/) | The research note (PDF + HTML) and its figures |
| [`src/run.py`](src/run.py) | Core method: key extraction, rotation fit, layer search, swaps, controls |
| [`src/gap_test.py`](src/gap_test.py), [`src/gap_checks.py`](src/gap_checks.py) | Knowledge-gap test and its robustness checks (cities, companies) |
| [`src/med_gap_test.py`](src/med_gap_test.py), [`src/med_gap_checks.py`](src/med_gap_checks.py) | Medical case study (drug → condition treated) |
| [`src/mechanism.py`](src/mechanism.py), [`src/dial.py`](src/dial.py) | Why it works: alignment, neighbourhoods, blending |
| [`src/fetch_*.py`](src/) | Wikidata fact collection |
| [`results/`](results/) | Every run's summary and all model outputs |
| [`CASE_STUDY.md`](CASE_STUDY.md) | Short write-up of the findings |

## Credit

The transfer method is from **[Plato's Key](https://hazyresearch.stanford.edu/blog/2026-11-25-platos-key)** by Vivien Cheng, Jerry Liu, Morris Yau and Chris Ré (Hazy Research, Stanford). This project extends their tests to facts the recipient gets wrong, to other languages, and to an analysis of why it works. All facts come from [Wikidata](https://www.wikidata.org).

---

# Lab notebook: full experiment log

Everything below is the detailed, chronological record of each experiment, with setups, tables and caveats.


## Part 0: does an English-fit rotation carry Arabic?

A small extension of **"Plato's Key"** (Vivien Cheng, Jerry Liu, Morris Yau, Chris Ré, Hazy Research,
Stanford, 25 Nov 2026): <https://hazyresearch.stanford.edu/blog/2026-11-25-platos-key>.

![result](figures/ar__Qwen2.5-1.5B__to__SmolLM2-1.7B.png)

## The question

Plato's Key shows that one LLM's internal "key" for a subject (the hidden state at the last token of
"France") can be rotated and rescaled into a different LLM. The recipient then retrieves the right
fact ("Paris") as if it had read "France" itself. The original work is English-only.

**My question:** fit that rotation on **English names only**. Then give the donor the subject's
**Arabic name** (Arabic script, Arabic prefix). Does the *same* rotation still carry it into an English
model that never sees any Arabic?

If yes, the shared space the rotation finds is at least partly **language-independent**: an Arabic
reading of "فرنسا" lands near the English reading of "France", close enough to work in another model.

## Setup

| | |
|---|---|
| Donor | `Qwen/Qwen2.5-1.5B` (base, multilingual, 28 layers, d=1536) |
| Recipient | `HuggingFaceTB/SmolLM2-1.7B` (base, mostly English, 24 layers, d=2048) |
| Facts | 535 from Wikidata, 3 relations: country → capital, city → country, country → official language. Arabic names are Arabic Wikipedia article titles (no hand translation). After filters: 488 facts, **452 known by both models** in English |
| Key | Hidden state at the last subject token after a fixed prefix. English: `Fact: France`. Arabic: `حقيقة: فرنسا` |
| Map | Orthogonal Procrustes + one global scale, ẑ_B = μ_B + s·R(z_A − μ_A), fit on about 205 training subjects' **English** keys |
| Swap | Overwrite the recipient's state at its own last subject token, e.g. in `Fact: Vietnam's capital city is` |
| Hit | Recipient's greedy continuation starts with the swapped-in subject's answer (Wikidata aliases accepted) |
| Layers | Chosen on validation subjects using **English** swaps only (coarse grid, then refined). Arabic is never used to choose anything in the main result |
| Splits | Subjects split 55/20/25 train/val/test; 3 random splits (seeds 0, 1, 2); ~340 test swaps each |

## Results (1,020 held-out test swaps, pooled over 3 splits)

| Key swapped into the English recipient | Hits | Accuracy (95% CI) | Per split |
|---|---|---|---|
| Recipient's own English key (self-swap ceiling) | 939/1020 | 92.1% (90.2–93.6) | 92.6, 91.2, 92.5 |
| Donor key from **English** name, rotated | 753/1020 | 73.8% (71.0–76.4) | 73.8, 70.9, 76.9 |
| **Donor key from Arabic name, same English-fit rotation** | **436/1020** | **42.7% (39.7–45.8)** | 47.9, 34.5, 46.2 |
| Donor key from Arabic name after an *English* prefix | 456/1020 | 44.7% (41.7–47.8) | 49.1, 37.9, 47.4 |
| Same, re-centred with the donor's Arabic mean key | 423/1020 | 41.5% (38.5–44.5) | 46.7, 34.2, 43.8 |
| Recipient reads the Arabic name itself (no donor) | 77/1020 | 7.5% (6.1–9.3) | 4.5, 12.3, 5.7 |
| Control: random rotation | 18/1020 | 1.8% | 1.2, 2.8, 1.2 |
| Control: rotation fit on shuffled pairs | 14/1020 | 1.4% | 2.4, 0.9, 0.9 |
| Control: recipient's mean key | 16/1020 | 1.6% | 3.6, 1.1, 0.0 |

**By relation** (Arabic key): capitals 39% (152/390), country of a city 35% (150/426),
official language 66% (134/204). Without the language relation, Arabic-key transfer is
**37.0% (302/816)** against **0/816** for the random control.

### What it means, plainly
- The rotation, learned only from English, carries an Arabic-name key into an English model
  **43% of the time**. That's about **58% of the English-key transfer** (42.7 / 73.8) and about
  20× the controls.
- The English recipient can't use the Arabic name by itself (7.5%). Routed through Qwen and
  the rotation, it can.
- Example (test set): prompt `Fact: Vietnam's capital city is`, with Qwen's key for **فرنسا** swapped in
  → SmolLM2 continues **" Paris."**. Misses are often near-misses: إسلام آباد (Islamabad) → "Afghanistan",
  مملكة هولندا (Netherlands) → "Brussels".

### A second, more tentative finding: "the donor knows it, but can't say it in Arabic"
Asked in Arabic, Qwen-1.5B rarely names the capital: 17/178 zero-shot, and **42/188 with a 3-example
Arabic prompt** ([src/donor_recall_3shot.py](src/donor_recall_3shot.py)). Yet on capitals it **cannot**
name in Arabic (3-shot), its Arabic-name key still steers the English recipient to the right capital
**27.8% of the time (75/270)**. It's 62.6% (72/115) where it can. Those facts are harder overall: the
English key also drops, from 69.6% to 55.6%. This echoes the original post's "dark memories": the
fact is in the network, reachable from the Arabic name, even when Arabic *output* fails.

## Caveats (read before quoting any number)
1. **One model pair, one language, ~450 facts, geography only.** Not 12 models / 8,800 facts / 16
   relations like the original.
2. **My task is easier than the original's.** My self-swap ceiling is 92% vs the post's 55%. My prompts
   are short and subject-first, so the swapped token carries nearly all the subject information.
   My absolute numbers are **not comparable** to the post's 41%. Compare conditions *within* this
   experiment only.
3. **Split-to-split spread is large** for Arabic (34.5–47.9%). The 3 splits reuse one pool of subjects,
   so they aren't fully independent; the pooled CI is optimistic.
4. **The language relation has few distinct answers** (English, French, Arabic, Spanish…), so chance is
   higher there: the random control hits 9% on it. I checked for a script shortcut: the rotated Arabic
   key says "Arabic" in exactly the 23 swaps where Arabic is the right answer, no more. The
   recipient reading Arabic text itself says "Arabic" 77 times, which explains its 7.5%.
5. **Layer choice:** chosen on English validation. Choosing on Arabic validation instead gave *lower*
   Arabic test accuracy (37.2%). The validation set is small (~93 swaps) and that choice overfit.
6. **Deviation from the post:** with fewer training subjects (~205) than hidden dimensions, I use the
   exact rank-n Procrustes solution. Directions never seen in training map to zero, instead of
   an arbitrary rotation from a thin SVD. Validation used a first-token check; test used full greedy
   generation.
7. "Donor can't say it in Arabic" depends on my prompt and my string match against Arabic Wikipedia
   titles, so it's a rough measure.
8. Base models only, one-hop facts. Nothing here is about reasoning.

## Follow-up: is the transfer ratio a problem-finder? (5 languages, same pair)

Same donor and recipient (Qwen2.5-1.5B → SmolLM2-1.7B), rotation fit on English only, 3 seeds.
Full tables: `results/problem_finder.md`. Script: `src/problem_finder.py`.

| Language | Donor 3-shot capital recall | English key | Foreign key | Kept share | Recipient reads foreign name itself |
|---|---|---|---|---|---|
| Arabic | 22% | 73.8% | 42.7% | 58% | 7.5% |
| Japanese | 15% | 69.8% | 40.2% | 58% | 9.5% |
| Chinese | 66% | 74.0% | 53.1% | 72% | 12.4% |
| German | 70% | 71.6% | 54.4% | 76% | 56.2% |
| French | 68% | 72.0% | 57.2% | 79% | 58.4% |

- Kept share ranks with the donor's fluency (Spearman 0.90 across 5 languages; descriptive, n=5).
- German and French are not clean cross-lingual tests: 57% / 47% of their names are spelled as in
  English, and the recipient reads them itself (56–58%).
- **Fact level: no.** Among capitals the donor passes a 3-shot check on, a low transfer signal does not
  predict a 0-shot error (AUC 0.50, 95% CI 0.40–0.61, 138 facts, 23 errors). French is left out of this
  part: its 0-shot prompt makes the donor say "la ville la plus peuplée…" instead of a capital (2/178).
- The 3-shot check is enough for auditing. The transfer ratio is not a better problem-finder.

![problem finder](figures/problem_finder.png)

## Follow-up: can the donor's key fill a knowledge gap? (yes, replicated on two recipients)

Every swap above used facts both models know, so the key only had to say *which* entity. Here the
swapped-in city is one the donor places in the right country and the recipient gets **wrong**.
Donor Qwen2.5-1.5B; recipients SmolLM2-1.7B and OLMo-2-0425-1B, each tested on its own gaps. English only,
rotation fit on known-by-both facts, 3 seeds.
Facts: 1,305 Wikidata cities over 100k people plus the earlier English facts (`src/fetch_cities.py`).
Scripts: `src/gap_test.py [--recipient ...]`, `src/gap_checks.py`. Tables: `results/gap_test*.md`, `results/gap_checks*.md`.

| Swapped-in key | → SmolLM2 (74 gap cities, 222 swaps) | → OLMo-2 (138 gap cities, 414 swaps) |
|---|---|---|
| **Donor's key, rotated** | **56.3%** (49.7–62.7) | **47.8%** (43.1–52.6) |
| Recipient's own key | 16.2% (11.9–21.6) | 8.2% (5.9–11.3) |
| Random rotation | 0.9% | 0.5% |
| Recipient's average key | 0.0% | 1.7% |
| Donor key vs shuffled answers (chance) | 3.8% | 2.8% |
| *Both know (reference): donor key / own key* | *86.5% / 87.9%* | *83.5% / 83.6%* |

- Paired on the same swaps, donor key right and own key wrong vs the reverse: SmolLM2 100 vs 11 (sign test p ≈ 4e-19);
  OLMo-2 173 vs 9 (p ≈ 2e-40).
- **Real gaps only:** where the recipient's own answer was a different country, the donor's key gave the right one
  53% vs 12% (SmolLM2, 55 cities) and 48% vs 8% (OLMo-2, 134 cities). Examples: Machala "Brazil" → "Ecuador",
  Carora "Canada" → "Venezuela", Awka "India" → "Nigeria".
- **Limits:** one donor, one relation (city → country). "Doesn't know" is judged by one plain prompt. The recipient
  still has to know the answer itself (the country name); the key tells it which one applies.

## Looking inside: why the donor's key works (city keys, Qwen2.5-1.5B → SmolLM2-1.7B)

Geometry on the cached keys of the city gap test (seed 0, layers 16 → 10), no model runs. Script: `src/mechanism.py`
→ `results/mechanism.json`.

- **The maps line up.** For 331 cities the rotation never saw, the nearest of 1,077 recipient city keys to the
  rotated donor key is the same city 225 times (68%) and in the same country 310 times (94%). Random rotation: 1 and 5.
- **The key lands in the right neighbourhood.** For the 74 gap cities, the most common country among the 10 nearest
  known cities is the right one 42 times around the donor's rotated key (57%) vs 21 around the recipient's own key
  (28%); random rotation 0. Example: Gqeberha's own key sits among Egyptian cities; the donor key among Bulawayo,
  Potchefstroom, Gaborone.
- **The dial** (`src/dial.py` → `results/dial.json`, model run, one split): blending own key → donor key on the 74 gap
  swaps, accuracy goes 14% → 45% (0.3) → 66% (0.7–0.8) → 61% (1.0). Answers move across the map, e.g. Awka
  Indonesia → Ghana → Nigeria; Carora India → Honduras → Venezuela.
- Figures and the long-form write-up: `src/make_paper_figures.py`, `src/make_paper.py` → `paper/borrowed_knowledge.pdf`.

## Case study: medical knowledge patching (drug → what it treats)

The city result, repeated in a domain where wrong answers matter. Can a donor's key make a small model
name what a drug treats, for drugs it gets wrong? Donor Qwen2.5-1.5B → recipient SmolLM2-1.7B, English
names, 1,646 drugs (Wikidata P2175), same design as the city test, 3 seeds. Keys and plain-prompt answers are
reused from the drug runs. Scripts: `src/med_gap_test.py`, `src/med_gap_checks.py`.
Tables: `results/med_gap_test.md`, `results/med_gap_checks.md`.

The first pass found 141 "gap" drugs, but many were not real gaps: the recipient was right with different
wording ("moderate to severe pain" for "pain", "seizures" for "epilepsy"). The table uses only the **55 strict
gaps**, where the recipient's own answer shares no word or synonym with any accepted condition.

| Swapped-in key (55 strict-gap drugs, 165 swaps) | Right |
|---|---|
| **Donor's key, rotated** | **33.9%** (27–41) |
| Recipient's own key | 12.1% (8–18) |
| Random rotation / average key | 5.5% / 4.8% |
| *Both know (reference): donor key / own key* | *65.2% / 69.7%* |

- Paired: donor key right and own key wrong 45 times, the reverse 9 (sign test p ≈ 7e-7).
- Examples: thiamazole "fungal infections" → "hyperthyroidism"; velpatasvir "certain types of cancer" →
  "hepatitis C"; tafluprost "dry eye" → "glaucoma"; amisulpride "depression" → "schizophrenia".
- **Weaker than cities** (34% vs 48–56%), and noisier: Wikidata's list of uses is incomplete, so some
  "wrong" answers may be real uses (eplerenone does treat heart failure).
- **The honest comparison:** if you can ask the donor directly, it is right on every one of these drugs by
  construction. The key is useful only where text can't be passed, e.g. patching a deployed small model's
  internal state. This is a realistic test on real facts, not a deployment.

## Case study: company facts (company → country of headquarters)

A business version of the gap test: a cheap model names the wrong country for a company, and the donor's key
corrects it. 2,665 companies from Wikidata (business or public company, 12+ Wikipedia editions, at most 150 per
country so the US doesn't dominate), English names. Same pipeline as the city test, 3 seeds.
Scripts: `src/fetch_companies.py`, `src/gap_test.py --data companies_en --rel company_country --name company_gap --cap 150`,
`src/gap_checks.py "" company_gap companies_en company_country`. Tables: `results/company_gap.md`, `results/company_gap_checks.md`.

| Swapped-in key | 347 gap companies (1,041 swaps) | of which: recipient named a wrong country (238, 717 swaps) |
|---|---|---|
| **Donor's key, rotated** | **25.1%** (22.5–27.8) | **28%** |
| Recipient's own key | 7.8% | 8% |
| Random rotation / average key | 0.8% / 0.3% | |
| Donor key vs shuffled answers (chance) | 2.8% | |
| *Both know (reference): donor key / own key* | *46.2% / 48.6%* | |

- Paired: donor key right and own key wrong 212 times, the reverse 32 (sign test p ≈ 9e-34).
- Examples: Axa "Luxembourg" → "France"; Jungheinrich "Switzerland" → "Germany"; Steiff "Austria" → "Germany";
  Baume et Mercier "France" → "Switzerland".
- Only 4 of the 347 gaps were the recipient being right with different wording, so this set is clean.
- The ceiling is lower here (own key 49% on known companies vs 88% for cities): the layers were chosen on the
  city facts, not tuned for companies. Relative to that ceiling, the donor key recovers about half.

## Follow-up: technical terms (drug names). The key works in one language; translating first works better

Can the key help a model use a technical term written in a language it can't read? Relation: drug → the
condition it treats (Wikidata P2175). Donor Qwen2.5-1.5B → recipient SmolLM2-1.7B; the rotation is fit on
English names only, 3 seeds. A hit counts if the first phrase of the answer is part of an accepted condition
name; vague words ("infection", "disease") don't count. Arabic was started but stopped before it finished.
Scripts: `src/fetch_drugs.py`, `src/run.py --dataset drugs`, `src/translate_baseline.py`, `src/drugs_summary.py`.
Full table: `results/drugs_summary.md`.

| | Chinese (807 swaps) | Japanese (888 swaps) |
|---|---|---|
| Recipient's own key (ceiling) | 65.4% | 71.2% |
| Donor key from the English name | 57.7% | 60.4% |
| **Donor key from the foreign name** | **44.2%** (41–48) | **4.6%** (3–6) |
| Recipient reads the foreign name itself | 1.1% | 3.4% |
| Random vector / wrong drug's key | 4.1% / 3.7% | 5.9% / 4.5% |
| Chance (output vs another drug's answers) | 3.2% | 2.4% |
| **Donor translates the name, then recipient answers** | **71.1%** (68–74) | **44.1%** (41–47) |

- **Chinese:** the key carries drug names well above every control, so the effect isn't limited to place names.
- **Japanese:** the foreign-name key is at control level, even though the English-name key works (60%). The
  donor's key for a katakana drug name doesn't carry the drug's meaning at the chosen layers. This explanation
  is untested.
- **Translation wins in both.** Where translate-then-ask fails, the key rarely helps (Chinese 19%, Japanese 2%).
  For foreign-language technical terms, translate. The key shows models share meaning; it is not a better
  translation tool.

## Run it
```bash
uv venv .venv --python 3.12 && uv pip install --python .venv/bin/python -r requirements.txt
python3 src/fetch_facts.py ar                    # Wikidata -> data/facts_ar.json (Chinese: `zh`)
.venv/bin/python src/run.py --lang ar --seeds 0 1 2
.venv/bin/python src/donor_recall_3shot.py --lang ar
.venv/bin/python src/make_figure.py results/ar__Qwen2.5-1.5B__to__SmolLM2-1.7B   # summary.md + figures/<run>.png
```

**Compute.** Small models in bfloat16; one model is loaded at a time. It should fit on a free Colab T4
(not tested there yet).

## Files
- `src/fetch_facts.py`: Wikidata → parallel English / Arabic or Chinese facts
- `src/run.py`: recall filter, key extraction, Procrustes fit, layer search, swaps, controls
- `src/donor_recall_3shot.py`: 3-shot capital recall in the foreign language, for the donor
- `src/make_figure.py`: summary table + figure
- `src/fetch_drugs.py`, `src/translate_baseline.py`, `src/drugs_summary.py`: drug-name test and translation baseline
- `src/med_gap_test.py`, `src/med_gap_checks.py`: medical knowledge-gap case study and its confound check
- `src/fetch_companies.py`: company → country facts for the company case study (run through `src/gap_test.py`)
- `results/ar__Qwen2.5-1.5B__to__SmolLM2-1.7B/results.json`: every test swap with the model's output
- `results/<run>/summary.md`, `results/run_ar_main.log`

## Other extensions considered
- **Untested model pair (English):** already done by others on small models (P0rt/platos-key-small-models;
  fuller-smith.co.uk). Not original any more.
- **Reasoning-style (two-hop) facts:** more novel, but small base models rarely get two-hop facts right,
  so few usable facts. Higher risk of a null result for reasons unrelated to the idea.

---

# Model Diplomacy series

Same method, different countries' open models and languages. One command per episode:
`python src/run.py --lang <ar|zh> --donor <id> --recipient <id>`, then `src/donor_recall_3shot.py` and `src/make_figure.py`.

| # | Donor (reads the foreign name) | Recipient (English only) | Language | Foreign-name key | English-name key | Self-swap | Random control |
|---|---|---|---|---|---|---|---|
| 0 | 🇨🇳 Qwen2.5-1.5B | Hugging Face SmolLM2-1.7B | Arabic | 42.7% (436/1020) | 73.8% | 92.1% | 1.8% |
| 1 | 🇨🇳 Qwen2.5-1.5B | 🇺🇸 AllenAI OLMo-2-1B | Chinese | 48.9% (494/1011) | 63.9% | 89.0% | 4.5% |
| 2 | 🇨🇳 Qwen2.5-1.5B | Hugging Face SmolLM2-1.7B | Chinese | 53.1% (558/1050) | 74.0% | 93.9% | 3.4% |

![episode 1](figures/zh__Qwen2.5-1.5B__to__OLMo-2-0425-1B.png)

**Pattern seen in all three runs (a within-run comparison, so not confounded by the recipient):** split capitals by
whether the donor can name them *in that language* (3-shot prompt):

| Run | Donor can say it: foreign key / English key | Donor can't: foreign key / English key |
|---|---|---|
| Arabic → SmolLM2 | 62.6% / 69.6% (n=115) | 27.8% / 55.6% (n=270) |
| Chinese → OLMo | 49.4% / 48.2% (n=249) | 15.3% / 34.1% (n=85) |
| Chinese → SmolLM2 | 55.7% / 64.8% (n=264) | 20.4% / 39.8% (n=98) |

Where the donor can say the fact in that language, its foreign-name key transfers about as well as its English one.
Where it can't, transfer roughly halves. Caveat: the "can say it" label comes from one prompt style and a string match.

**Clean language comparison (episodes 0 vs 2, same donor and recipient):** the English-name key scores the same
in both runs (73.8% vs 74.0%), so the setup is stable. Chinese-name keys transfer better than Arabic-name keys:
**53.1% (50.1–56.1) vs 42.7% (39.7–45.8)**. Without the language relation the gap is smaller: 43.4% (40.1–46.8) vs
37.0% (33.8–40.4). The donor also knows Chinese far better: it names 124/188 capitals in Chinese vs 42/188 in Arabic
(3-shot). That's consistent with "transfer follows the donor's skill in the language", but it's two languages,
not yet a curve. Full table: [results/comparison.md](results/comparison.md).

![comparison](figures/comparison.png)

The "can say it" pattern holds in all three runs (capitals; foreign-name key's success as a share of the English-name key's):
can say it 90% / 86% / 102%, can't 50% / 51% / 45% (Arabic→SmolLM2, Chinese→SmolLM2, Chinese→OLMo-2).
The 102% means equal within noise (49.4% vs 48.2%, n=249), not that the Chinese key beats the English one.

Models checked for future episodes (open, ≤3B, not gated): UAE Falcon3-1B, France CroissantLLM-1.3B,
Japan llm-jp-3-1.8b / sarashina2.2-1b, India Sarvam-1, Germany LLäMmlein-1B, Korea Kakao kanana-nano
(non-commercial licence).
