# Borrowed Knowledge

**Rija Sohail** · December 2026 · [Research note (PDF)](paper/borrowed_knowledge.pdf)

[Plato's Key](https://hazyresearch.stanford.edu/blog/2026-11-25-platos-key) (Cheng, Liu, Yau, Ré, 2026) showed that a rotation and one global scale, fit in closed form, let one LLM use another's representations. As a proof of concept, rotated donor keys also unlocked 18% of a recipient's *dark memories*: facts it stores but fails to recall. How far does this go when the recipient gets a fact wrong? Does it hold beyond simple factual recall, across scripts, and what does the geometry look like when it works?

For example, SmolLM2-1.7B, prompted with "Fact: Carora is a city in the country of", answers "Canada". We take Qwen2.5-1.5B's hidden state at "Carora", rotate and scale it, and swap it in for SmolLM2's state at a *different* city. SmolLM2 answers "Venezuela" (Fig. 1).

![Rotated donor keys land among the right cities in the recipient's space](figures/fig_maps.png)

*Figure 1. City keys in SmolLM2's representation space (dots) and Qwen's rotated keys for held-out cities (rings), in a 2-D projection fit on SmolLM2's keys alone. Right: SmolLM2's own key for Carora sits away from Venezuela; Qwen's rotated key lands among Venezuelan cities.*

Our main findings:

- **Rotated donor keys correct facts the recipient gets wrong.** On cities the recipient places in the wrong country, the rotated donor key gives the right country 56% of the time for SmolLM2 and 48% for OLMo-2-1B, against 16% and 8% for the recipient's own key and under 1% for controls (Fig. 2).
- **The effect holds beyond geography.** Drugs (what they treat): 34% vs 12%. Companies (home country): 25% vs 8%.
- **The recipient misfiles; the donor key refiles.** A rotated key lands nearest the *same city* in 68% of held-out cases, out of 1,077. For misplaced cities, the recipient's own key often sits among the wrong country's cities, and the donor key moves it into the right neighbourhood (57% vs 28%; Fig. 3).
- **Keys cross scripts.** A rotation fit only on English names transfers keys built from Arabic, Chinese and Japanese names (40–53%, vs 8–12% when the recipient reads the name itself), in proportion to the donor's fluency (Fig. 5).

These results fit Plato's Key's reading of failed recall: often the recipient's representation is misplaced, not missing, and a better-placed key from another model can fix it.

## 1. Rotated keys correct wrong answers

We use Qwen2.5-1.5B as donor and SmolLM2-1.7B and OLMo-2-1B as recipients, with facts from Wikidata. A *gap fact* is one the donor answers correctly and the recipient does not. We fit the map on 70% of facts both models recall, never on gap facts, and swap each gap subject's key into a prompt about a different subject with a different answer, so a correct answer can only come from the swapped key.

![Accuracy on gap facts](figures/fig_gaps.png)

*Figure 2. Accuracy on facts the recipient gets wrong. Error bars: 95% Wilson intervals over three splits. Paired sign tests, donor vs own key: p = 4×10⁻¹⁹, 2×10⁻⁴⁰, 7×10⁻⁷, 9×10⁻³⁴. Random rotation and the recipient's mean key stay at 0–6%.*

| Subject | Recipient alone | With rotated donor key |
|---|---|---|
| Gqeberha | Ethiopia | **South Africa** |
| Thiamazole | fungal infections | **hyperthyroidism** |
| Velpatasvir | certain types of cancer | **hepatitis C** |
| Axa | Luxembourg | **France** |
| Jungheinrich | Switzerland | **Germany** |

The effect survives the obvious confounds. Restricting to cases where the recipient named a different country, the donor key is right 53% (SmolLM2) and 48% (OLMo-2) of the time. Scored against shuffled answers, donor-key outputs match only about 3%, so the key is not a bias toward common countries. For drugs, many first-pass "gaps" were rewordings ("seizures" for *epilepsy*); on 55 strict gaps with no shared word or synonym, the result held (34% vs 12%).

*One model's key can supply a fact another model gets wrong, across three domains and two recipients.*

## 2. Why it works: the donor key lands in the right neighbourhood

Plato's Key showed that representations are interchangeable. We look at *where* a rotated key lands in the recipient's space, using stored keys only.

- **The maps align closely.** For 331 held-out cities, the nearest recipient key to the rotated donor key is the same city in 225 cases (68%) and a city in the same country in 310 (94%). Under a random rotation: 0.3%.
- **Misplaced cities are misfiled.** Among the ten nearest known cities, the majority country is correct 57% of the time around the donor key and 28% around the recipient's own key. SmolLM2 files Gqeberha among Egyptian cities; Qwen's key places it next to Bulawayo, Potchefstroom and Gaborone.
- **Blending moves the answer across the map.** Interpolating from the recipient's key (0) to the donor's (1), accuracy rises from 14% to 66%, and intermediate answers move geographically: Awka goes Indonesia → Ghana → Nigeria; Carora goes India → Honduras → Venezuela (Fig. 3, left).
- **The shared map is broad.** Transfer is weak from the donor's first few layers and flat at 53–70% from layer 8 on (Fig. 3, right).

<p>
<img src="figures/fig_dial.png" width="49%" alt="Interpolating between own and donor key">
<img src="figures/fig_layers.png" width="49%" alt="Transfer accuracy by layer pair">
</p>

*Figure 3. Left: accuracy on 74 misplaced cities as the key moves from the recipient's own (0) to the rotated donor key (1). Right: validation transfer accuracy for each donor and recipient layer.*

*The recipient's own representation is often in the wrong place; a rotated key from another model puts it back.*

## 3. Keys cross scripts

We fit the rotation on English names only, then give the donor each name in Arabic, Chinese, Japanese, German or French. The recipient sees only English.

![Transfer across languages](figures/fig_languages.png)

*Figure 4. Qwen2.5-1.5B → SmolLM2-1.7B. Orange: recipient reads the foreign name. Blue: donor key from the foreign name. Grey ring: donor key from the English name. Random controls 2–4%.*

For non-Latin scripts the recipient alone gets 8–12% right; the donor's key from the same name, 40–53%. Per fact, a foreign key keeps 86–102% of the English key's accuracy when the donor can name the answer in that language (3-shot), and 45–51% when it cannot (Fig. 5).

![Transfer by donor fluency](figures/fig_fluency.png)

*Figure 5. Foreign-key accuracy as a share of English-key accuracy, split by whether the donor can name the capital in that language.*

*A language reaches the shared space only as well as the donor knows it.*

## 4. What did not work

- **Foreign technical terms.** Keys from Chinese drug names transfer (44% vs 1% reading the name), but translating first and querying in English is better (71%). For Japanese drug names the key fails (5%, control level).
- **Finding a model's errors.** Transfer rates track fluency across five languages (Spearman 0.90, n = 5) but do not flag individual errors beyond a 3-shot check (AUC 0.50).

![Drug names in other languages](figures/fig_drugs_translate.png)

## Looking ahead

Rotated keys from one LLM can correct another's wrong answers, and the geometry suggests why: models agree not only on which entity a name denotes but on where it sits among everything else they know. This is a small study (1–2B models, one donor, one-hop facts), and we have not yet checked which of our gap facts are dark memories in Plato's Key's sense. Natural next steps: more and larger model pairs, per-domain layer selection, and multi-hop relations.

## Reproduce

```bash
uv venv .venv --python 3.12 && uv pip install --python .venv/bin/python -r requirements.txt
.venv/bin/python src/fetch_cities.py          # Wikidata -> data/cities_en.json
.venv/bin/python src/gap_test.py              # gap test: Qwen2.5-1.5B -> SmolLM2-1.7B
.venv/bin/python src/mechanism.py             # where rotated keys land (no model run)
.venv/bin/python src/dial.py                  # interpolate own key -> donor key
.venv/bin/python src/make_paper_figures.py && python3 src/make_paper.py
```

Facts are in `data/` and every model output behind every number is in `results/`. Hidden-state caches are rebuilt on first run.

| Path | Contents |
|---|---|
| [`paper/`](paper/) | Research note (PDF, HTML) and figures |
| [`src/run.py`](src/run.py) | Key extraction, Procrustes fit, layer search, swaps, controls |
| [`src/gap_test.py`](src/gap_test.py), [`src/gap_checks.py`](src/gap_checks.py) | Gap test and confound checks (cities, companies) |
| [`src/med_gap_test.py`](src/med_gap_test.py), [`src/med_gap_checks.py`](src/med_gap_checks.py) | Drugs (condition treated) |
| [`src/mechanism.py`](src/mechanism.py), [`src/dial.py`](src/dial.py) | Alignment, neighbourhoods, interpolation |
| [`results/`](results/) | Per-run summaries and all outputs |

## Acknowledgements

The transfer method is from [Plato's Key](https://hazyresearch.stanford.edu/blog/2026-11-25-platos-key) by Vivien Cheng, Jerry Liu, Morris Yau and Chris Ré (Hazy Research, Stanford). Facts are from [Wikidata](https://www.wikidata.org).

---

# Lab notebook

The full chronological record of each experiment, with setups, tables and caveats.

## Part 0: does an English-fit rotation carry Arabic?

A small extension of **"Plato's Key"** (Vivien Cheng, Jerry Liu, Morris Yau, Chris Ré, Hazy Research,
Stanford, 25 Nov 2026): <https://hazyresearch.stanford.edu/blog/2026-11-25-platos-key>.

![result](figures/ar__Qwen2.5-1.5B__to__SmolLM2-1.7B.png)

## The question

Plato's Key shows that one LLM's internal "key" for a subject (the hidden state at the last token of
"France") can be rotated and rescaled into a different LLM. The recipient then retrieves the right
fact ("Paris") as if it had read "France" itself. The original work tests English names only.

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
