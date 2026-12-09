# Case study: Model Diplomacy

**Can one AI model pass what it knows to another, with no training?**

![A donor model's key fixes facts the recipient gets wrong](figures/gap_test.png)

## Overview
Independent research project. Role: sole researcher. Done over three days (6–8 Dec 2026). I extended Stanford
Hazy Research's "Plato's Key" (Nov 2026), which moves a fact's internal representation from one model to
another with a single rotation. The original tested English names only, and showed as a proof of concept that rotated keys can unlock some
"dark memories" (facts the recipient stores but fails to recall). I tested how far this goes: does it work across
languages, how often does it fix facts the receiving model gets wrong, in which domains, and why?

Four findings:
1. **It fills knowledge gaps.** On cities an English model places in the wrong country, a key from another
   model fixed 56% and 48% of them on two different recipients, against 16% and 8% with their own keys.
   In two case studies it fixed 34% of drugs (vs 12%) and 28% of companies (vs 8%) that a small model got wrong.
2. **It works across languages.** A rotation learned from English alone carried keys built from Arabic,
   Chinese and Japanese names, but only as well as the donor knows each language.
3. **One idea failed.** The transfer ratio does not find a model's errors better than a simple 3-shot check.
4. **For technical terms, translation wins.** Drug names transferred from Chinese (44%) but not Japanese (5%),
   and simply translating the name first did better in both (71% and 44%).

## Problem
In November 2026, Stanford's Hazy Research lab showed that one language model's internal "key" for a fact
(the hidden state when it reads "France") can be moved into a different model using only a rotation and a
rescale. The receiving model then retrieves "Paris" as if it had read "France" itself. Across 12 models,
transfer reached a median 41%.

That work left two open questions:
- **Language.** Every experiment was in English. Is the shared space language-independent, or is it really
  an English space? Most small open models are trained mostly on English.
- **Knowledge.** Most swaps used facts both models already knew, so the key only had to say *which*
  entity. A final proof of concept recovered 18% of the recipient's "dark memories". How often, and in which
  domains, can a key fix facts the receiving model gets wrong?

My goal: test both honestly with small open models anyone can run, and report whatever came out.

## Process
**1. Map what's already done.** I read the original work closely and looked for follow-ups. Two
independent small-model replications existed, so "a new model pair" wasn't original any more. A new
language, and facts the recipient doesn't know, were.

**2. Design tests that are hard to argue with.** The rotation is learned from English facts both models
know. Foreign-language names and unknown facts appear only at test time, so nothing tested was used to fit.

**3. Build clean data.** About 1,800 facts from Wikidata (capitals, official languages, the country of
1,305 cities over 100k people), with foreign names from each language's Wikipedia, so there was no hand
translation. I dropped facts whose answer appears in the name ("Kuwait City").

**4. Controls first.** Every result is compared against a random rotation, a rotation fit on shuffled
pairs, the recipient's average key, and the recipient's own key. Swap layers were chosen on English
validation data only. Results are pooled over three random splits with 95% confidence intervals.

**5. Hunt for confounds.** Each one changed what I was willing to claim:
- Chinese first looked better than Arabic, but the runs used different recipients. I reran on the same pair.
- About half of the German and French names are spelled as in English ("Mali"), so the recipient reads them
  itself. I report those two languages separately, not as clean cross-lingual evidence.
- The French 0-shot prompt broke: the donor wrote "the most populous city…" instead of naming a capital.
  I excluded it from the test that depended on it rather than report a fake 1%.
- Some "knowledge gaps" were format issues (the recipient said "Sardinia, Italy"). I split them out; the
  result holds on confident wrong answers alone.
- To rule out the donor's key pushing common answers like "Nigeria", I scored its outputs against shuffled
  answers: 3–4%.

**6. Replicate before claiming.** The knowledge-gap result was rerun on a second recipient with its own gaps.

## Solution
A reusable pipeline (about 1,200 lines of Python) that takes any language and any pair of open models, for
example `run.py --lang zh --donor Qwen/Qwen2.5-1.5B --recipient allenai/OLMo-2-0425-1B`. Each run saves
every model output, a summary table with confidence intervals, and a chart.

Models from three organisations:
- China's **Qwen2.5-1.5B** (donor; reads Arabic, Chinese, Japanese, German, French)
- Hugging Face's **SmolLM2-1.7B** and the Allen Institute's **OLMo-2-1B** (recipients, English-focused)

Deliverables: code, data, all raw outputs, charts, and a full write-up with caveats.

## Results

### 1. A donor's key fixes facts the recipient gets wrong
Cities whose country the donor names correctly and the recipient gets wrong (each recipient on its own gaps):

| Key swapped in | → SmolLM2 (74 cities, 222 swaps) | → OLMo-2 (138 cities, 414 swaps) |
|---|---|---|
| **Donor's key, rotated** | **56.3%** (95% CI 49.7–62.7) | **47.8%** (43.1–52.6) |
| Recipient's own key | 16.2% | 8.2% |
| Random rotation | 0.9% | 0.5% |
| Donor key scored against shuffled answers | 3.8% | 2.8% |

- Examples: Machala "Brazil" → "Ecuador"; Carora "Canada" → "Venezuela"; Awka "India" → "Nigeria".
- On confident wrong answers alone, the donor's key fixed 53% (SmolLM2) and 48% (OLMo-2).
- Paired on the same swaps, the donor's key won 100 to 11 and 173 to 9.
- On facts both models know, the donor's key works as well as the recipient's own (86.5% vs 87.9%; 83.5% vs
  83.6%), so the swap doesn't damage what's already right.

### 1b. Case study: medical knowledge patching
Same test on drug → what it treats, a domain where wrong answers matter. My first pass counted 141 gaps,
but checking examples showed many were the recipient being right in other words ("seizures" for
"epilepsy"). On the 55 strict gaps, the donor's key gave a correct use 34% of the time vs 12% with the
recipient's own key and about 5% for random controls (p ≈ 7e-7). Examples: thiamazole "fungal infections" →
"hyperthyroidism"; velpatasvir "certain types of cancer" → "hepatitis C".

- Weaker than cities, and noisier, because Wikidata's list of uses is incomplete.
- If you can simply ask the donor, it is right on all of these by construction. The key matters only where
  text can't be passed, such as patching a deployed small model's internal state.

### 1c. Case study: company facts
A business version: 2,665 companies, where the small model often names the wrong country for a company's
headquarters. On the 238 companies where it named a wrong country, the donor's key gave the right one 28% of
the time vs 8% with its own key; random controls stayed under 1% (p ≈ 9e-34 over all 347 gaps). Examples: Axa
"Luxembourg" → "France"; Jungheinrich "Switzerland" → "Germany". The ceiling is lower than for cities
(49% vs 88% own-key accuracy on known facts), because the layers were tuned on cities.

### 2. It works across languages, as far as the donor knows the language
Same pair (Qwen → SmolLM2), rotation fit on English only, about 1,000 test swaps per language:

| Language | Key from the foreign name | Recipient reads the name itself | Donor names the capital (3-shot) |
|---|---|---|---|
| English name (reference) | 70–74% | – | – |
| Chinese | **53.1%** | 12.4% | 66% |
| Arabic | **42.7%** | 7.5% | 22% |
| Japanese | **40.2%** | 9.5% | 15% |

- An English-only model that can barely read Arabic or Japanese names answers about them 4–6× more often
  with the donor's key. Random-rotation controls stay under 4%.
- Transfer tracks fluency. Fact by fact, where the donor can name a capital in that language, its foreign
  key works 86–100% as well as its English key; where it can't, about half as well.
- A second recipient (OLMo-2) showed the same pattern for Chinese (48.9% vs 63.9% for English keys).

### 3. A negative result: not a better problem-finder
I asked whether the transfer ratio could audit what a model knows in each language. At the language
level it ranks with fluency (Spearman 0.90 across 5 languages, a small sample). At the fact level it adds
nothing beyond a 3-shot recall check (AUC 0.50, 95% CI 0.40–0.61). The cheap check is enough.

### 4. Technical terms: the key is a finding, not a tool
Could the key help a model use a foreign-language technical term, such as a drug name in a paper? I tested
drug → condition it treats, with the rotation fit on English names only, and compared against the obvious
alternative: have the donor translate the name, then ask the recipient.

| Method | Chinese drug names | Japanese drug names |
|---|---|---|
| Recipient reads the foreign name itself | 1% | 3% |
| **Donor's key from the foreign name** | **44%** | **5%** |
| Random controls | under 6% | under 6% |
| **Translate first, then ask** | **71%** | **44%** |

- In Chinese the key carries drug names well above controls; in Japanese (katakana) it does not, though the
  English-name key works in both.
- Translation beats the key in both languages, and where translation fails the key rarely rescues it.
- So for papers in another language, translate. The knowledge-gap result stays the strong one, because
  translation can't fix a fact the recipient gets wrong.

## Reflection
**What worked:** fitting only on English facts both models know made every result hard to argue with.
Running controls before looking at headline numbers kept me honest, and each confound check changed a claim.

**What surprised me:** I predicted the knowledge-gap test would fail, because I thought the key only says
*which* entity. It also carries part of what the donor knows about it. And I expected drug names to transfer
like city names in every language; Japanese didn't. Testing a plain translation baseline stopped me from
overselling a use case, and reading examples cut the medical gap set from 141 drugs to 55 real gaps.

**What I'd do differently:** my prompts are simpler than the original's (92% self-swap ceiling vs their
55%), so absolute numbers aren't comparable to theirs. I'd match their difficulty from day one, and check
every foreign-language prompt by hand before a long run (the French one failed).

**Limits:** one donor model; the knowledge-gap result covers one relation (city → country) and about 200
cities; "doesn't know" is judged by one plain prompt; the recipient still has to know the answer's name;
the drug test covers two languages (Arabic was stopped before finishing); the medical case study rests on 55
drugs and an incomplete answer list; the company test reused layers tuned on cities.

**Next:** more donors and relations for the knowledge-gap test (does it work for people, companies, dates?),
and packaging the pipeline as a library with a Colab notebook so others can run it on their own models.

**What I learned:** reading the original work closely, designing controls, and spotting confounds
matter more than compute.

---

## 2-minute verbal version
"Stanford showed last month that you can move a fact from one AI model into another with just a rotation,
no training. They tested English names, mostly on facts both models knew, with a small proof of concept on facts
the receiving model fails to recall. I pushed on both.
First, I found cities that an English model places in the wrong country, like saying Machala is in Brazil.
Passing in another model's internal representation fixed about half of them, on two different recipient
models, against under 2% for random controls. So the shared space carries knowledge, not just a pointer. It also fixed about a third of the drugs a small
model got wrong, like saying a thyroid drug treats fungal infections, and over a quarter of companies it
placed in the wrong country.
Second, I learned the rotation from English alone and fed in Arabic, Chinese and Japanese names. An
English-only model that can barely read those names answered about them 40–53% of the time, and transfer
tracked how well the donor knows each language. I also tested two ideas that didn't pan out, and reported
them: the ratio doesn't find errors better than a cheap check, and for drug names, translating first beats the key. Everything has controls, confidence intervals and replications, and I've kept all the code and raw outputs."
