"""Summarise the drug-name (science term) test: pooled hits over 3 seeds, Wilson CIs,
a shuffled-answer chance baseline for the loose matcher, and the translate-then-ask baseline.
Writes results/drugs_summary.md and results/drugs_summary.json."""
import json, math, pathlib, random, sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from run import match  # same loose matcher as the experiment

ROOT = pathlib.Path(__file__).resolve().parent.parent
RES = ROOT / "results"
LANGS = {"zh": "Chinese", "ja": "Japanese"}
CONDS = [("self", "Recipient's own key (ceiling)"), ("rot", "Donor key from English name"),
         ("rot_fx", "Donor key from foreign name"), ("self_fx", "Recipient reads foreign name itself"),
         ("random", "Random vector"), ("shuffled", "Wrong drug's key"), ("mean", "Average key")]


def wilson(h, n, z=1.96):
    if n == 0: return (0, 0)
    p = h / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; m = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (c - m, c + m)


def fmt(h, n):
    lo, hi = wilson(h, n)
    return f"{100*h/n:.1f}% ({100*lo:.0f}–{100*hi:.0f}) [{h}/{n}]"


out, md = {}, ["# Science terms: drug names across languages", "",
               "Donor Qwen2.5-1.5B → recipient SmolLM2-1.7B. Relation: drug → condition it treats (Wikidata P2175).",
               "Pooled over 3 seeds; 95% Wilson intervals. Arabic was started but stopped before finishing (too slow), so it is not reported.", ""]
rng = random.Random(0)
for L, name in LANGS.items():
    d = RES / f"drugs_{L}__Qwen2.5-1.5B__to__SmolLM2-1.7B"
    R = json.load(open(d / "results.json"))
    ans = {f["en"]: f["answers"] for f in R["facts"]}
    names = list(ans)
    pooled = {}
    for c, _ in CONDS:
        h = n = 0
        for r in R["runs"]:
            res = r["res"][f"en_selected/{c}"]
            h += res["hits"]; n += res["n"]
        pooled[c] = (h, n)
    # chance: does the rot_fx output match a random OTHER drug's answers? (5 draws per swap)
    ch = cn = 0
    for r in R["runs"]:
        for p in r["res"]["en_selected/rot_fx"]["per"]:
            for _ in range(5):
                o = rng.choice(names)
                while o == p["y"]: o = rng.choice(names)
                ch += match(p["gen"], ans[o], True); cn += 1
    tb = json.load(open(d / "translate_baseline.json"))
    right = {p["y"] for p in tb["per"] if p["hit"]}
    # key hit rate on test drugs where translate-then-ask succeeded vs failed
    split = {True: [0, 0], False: [0, 0]}
    for r in R["runs"]:
        for p in r["res"]["en_selected/rot_fx"]["per"]:
            if p["y"] in ans and any(q["y"] == p["y"] for q in tb["per"]):
                s = split[p["y"] in right]; s[0] += p["hit"]; s[1] += 1
    out[L] = {"meta": R["meta"], "pooled": pooled, "chance_shuffled_answers": [ch, cn],
              "translate": {k: tb[k] for k in ("n_drugs", "n_swaps", "translation_exact", "key_rot_fx",
                                               "recipient_reads_foreign", "translate_then_ask")},
              "key_when_translation_right": split[True], "key_when_translation_wrong": split[False]}
    m = R["meta"]
    md += [f"## {name}", "",
           f"{m['n_facts']} drugs; donor knows {m['donor_known']}, recipient knows {m['recipient_known']}, both {m['n_known_both']}.", "",
           "| Condition | Hit rate |", "|---|---|"]
    md += [f"| {lab} | {fmt(*pooled[c])} |" for c, lab in CONDS]
    md += [f"| Chance: output matched against a random other drug's answers | {fmt(ch, cn)} |", "",
           f"Translate-then-ask, on the same {tb['n_drugs']} test drugs ({tb['n_swaps']} swaps, same weighting):", "",
           "| Method | Hit rate |", "|---|---|",
           f"| Recipient reads the foreign name itself | {fmt(*tb['recipient_reads_foreign'])} |",
           f"| Cross-lingual key | {fmt(*tb['key_rot_fx'])} |",
           f"| Donor translates the name, recipient answers | {fmt(*tb['translate_then_ask'])} |", "",
           f"Donor's translation exactly right: {tb['translation_exact']}/{tb['n_drugs']}. "
           f"Key hit rate where translate-then-ask succeeded: {fmt(*split[True])}; where it failed: {fmt(*split[False])}.", ""]

md += ["## Reading", "",
       "- Chinese: the foreign-name key moves the recipient well above every control, so the effect is not limited to place names.",
       "- Japanese: the foreign-name key is at control level. The English-name key still works, so the map is fine; the donor's key for a katakana drug name does not carry the drug's meaning at the layers chosen. (Untested explanation.)",
       "- In both languages, translating the name first and then asking beats the key. Where translation fails, the key rarely rescues it.",
       "- Practical conclusion: for foreign-language technical terms, translate. The key is evidence about shared meaning between models, not a better translation tool.", ""]
(RES / "drugs_summary.md").write_text("\n".join(md))
json.dump(out, open(RES / "drugs_summary.json", "w"), indent=1, ensure_ascii=False)
print("\n".join(md))
