"""Medical knowledge-gap test: can the donor's key make the recipient name what a drug treats,
for drugs the RECIPIENT gets wrong?

Same design as gap_test.py (cities), on drug -> condition (Wikidata P2175), English names only.
Reuses the English keys and plain-prompt recall already cached by the drug runs
(results/drugs_{zh,ja,ar}__...), pooled by drug: the English prompt and keys do not depend on the
language of the run, so the same drug has the same key in every cache.

Gap drug  = donor's plain answer matches an accepted condition, recipient's doesn't.
Rotation  = fit on 70% of drugs both models know (same as before). Layers: the English-selected
            pairs from the Chinese drug run (chosen on known-by-both drugs, no leakage into gaps).
Conditions on gap drugs: rot (donor key, rotated), self (recipient's own key), random (random
rotation), mean (recipient's average key); plus rot/self on held-out known-by-both drugs.
Chance: rot outputs matched against a random OTHER drug's conditions.
Split: recipient's plain answer was vague ("a variety of infections") vs named a specific wrong condition.

-> results/med_gap_test/results.json, results/med_gap_test.md
"""
import json, math, pathlib, random, re, sys, time

import numpy as np
import torch

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import run  # noqa: E402

ROOT = run.ROOT
DONOR, RECIP = "Qwen/Qwen2.5-1.5B", "HuggingFaceTB/SmolLM2-1.7B"
OUT = ROOT / "results" / "med_gap_test"
OUT.mkdir(parents=True, exist_ok=True)
t0 = time.time()
LAYERS = [tuple(r["layers_en"]) for r in
          json.load(open(ROOT / "results" / "drugs_zh__Qwen2.5-1.5B__to__SmolLM2-1.7B" / "results.json"))["runs"]]

# ---- pool facts, recall and English keys across the three drug caches
facts, KD, KR = {}, {}, {}
for L in ("zh", "ja", "ar"):
    d = ROOT / "results" / f"drugs_{L}__Qwen2.5-1.5B__to__SmolLM2-1.7B"
    data = json.load(open(ROOT / "data" / f"drugs_{L}.json"))
    data = [f for f in data if not any(run.norm(a) in f["en"].lower() for a in f["answers"])]
    subs = sorted({f["subj_id"] for f in data}); sidx = {s: i for i, s in enumerate(subs)}
    iD, iR = json.load(open(d / "cache_D.json")), json.load(open(d / "cache_R.json"))
    zD, zR = np.load(d / "cache_D.npz")["en"], np.load(d / "cache_R.npz")["en"]
    for f in data:
        s = f["subj_id"]
        if s in facts: continue
        k = f"treats|{s}"
        if k not in iD or k not in iR or iD[k]["pfe_D"] is None or iR[k]["pfe_R"] is None: continue
        facts[s] = {"subj_id": s, "en": f["en"], "answers": f["answers"],
                    "prompt": run.TEMPL["treats"].format(s=f["en"]), "pfe_R": iR[k]["pfe_R"],
                    "gen_D": iD[k]["gen_D"], "gen_R": iR[k]["gen_R"],
                    "recall_D": run.match(iD[k]["gen_D"], f["answers"], True),
                    "recall_R": run.match(iR[k]["gen_R"], f["answers"], True)}
        KD[s] = zD[sidx[s]][[a for a, _ in LAYERS]]  # [3, d] at the donor layers of the 3 seeds
        KR[s] = zR[sidx[s]][[b for _, b in LAYERS]]
facts = list(facts.values())
both = [f for f in facts if f["recall_D"] and f["recall_R"]]
gap = [f for f in facts if f["recall_D"] and not f["recall_R"]]

VAGUE = re.compile(r"\b(infections?|diseases?|disorders?|conditions?|variety|various|certain|symptoms?|problems?|"
                   r"illness(es)?|ailments?|types?|range|number|several|many|treatment)\b")
for f in gap:
    head = re.split(r"[.,;\n]| and | or ", run.norm(f["gen_R"]), maxsplit=1)[0].strip()
    f["recipient_vague"] = bool(len(head) < 3 or VAGUE.search(head))
print(f"{len(facts)} drugs  donor knows {sum(f['recall_D'] for f in facts)}  recipient knows "
      f"{sum(f['recall_R'] for f in facts)}  both {len(both)}  gap {len(gap)} "
      f"(recipient vague {sum(f['recipient_vague'] for f in gap)}, specific-wrong {sum(not f['recipient_vague'] for f in gap)})",
      flush=True)

tokR, modR = run.load(RECIP)


def wilson(h, n, z=1.96):
    if n == 0: return (float("nan"),) * 2
    p = h / n; d = 1 + z * z / n; c = p + z * z / (2 * n); r = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((c - r) / d, (c + r) / d)


runs = []
for seed, (lA, lB) in enumerate(LAYERS):
    rng = random.Random(seed); nrng = np.random.default_rng(seed)
    bs_ = sorted(f["subj_id"] for f in both); rng.shuffle(bs_)
    train = set(bs_[:int(.7 * len(bs_))])
    A = np.stack([KD[s][seed] for s in sorted(train)]); B = np.stack([KR[s][seed] for s in sorted(train)])
    m_rot, m_rand = run.fit(A, B), run.random_map(A, B, nrng)
    held = [f for f in both if f["subj_id"] not in train]

    def pairs(ys):
        P = []
        for y in ys:
            c = [x for x in held if x["subj_id"] != y["subj_id"] and not set(x["answers"]) & set(y["answers"])
                 and not run.match(x["gen_R"], y["answers"], True)]
            if c: P.append((rng.choice(c), y))
        return P

    res = {}
    for name, ys, conds in (("gap", gap, ("rot", "self", "random", "mean")), ("known", held, ("rot", "self"))):
        P = pairs(ys)
        Dy = np.stack([KD[y["subj_id"]][seed] for _, y in P])
        V = {"rot": run.apply(m_rot, Dy), "self": np.stack([KR[y["subj_id"]][seed] for _, y in P]),
             "random": run.apply(m_rand, Dy), "mean": np.repeat(m_rot[1][None], len(P), 0)}
        prompts = [x["prompt"] for x, _ in P]
        pfe = torch.tensor([x["pfe_R"] for x, _ in P])
        for c in conds:
            v = torch.tensor(V[c])
            gen = run.generate(tokR, modR, prompts, hook_fn=lambda sl: (lB, v[sl], pfe[sl]))
            hits = [run.match(g, y["answers"], True) for g, (_, y) in zip(gen, P)]
            res[f"{name}/{c}"] = {"hits": int(sum(hits)), "n": len(hits),
                                  "per": [{"x": x["en"], "y": y["en"], "gen": g, "hit": bool(h),
                                           "recipient_plain": y["gen_R"], "donor_plain": y["gen_D"],
                                           "vague": y.get("recipient_vague")}
                                          for g, (x, y), h in zip(gen, P, hits)]}
    runs.append({"seed": seed, "layers": [lA, lB], "n_train": len(train), "res": res})
    print(f"seed {seed} {(lA, lB)}: " + "  ".join(f"{k}={r['hits']}/{r['n']}" for k, r in res.items())
          + f"  [{time.time()-t0:.0f}s]", flush=True)

json.dump({"meta": {"donor": DONOR, "recipient": RECIP, "n_drugs": len(facts), "n_both": len(both), "n_gap": len(gap),
                    "layers": LAYERS}, "runs": runs}, open(OUT / "results.json", "w"), ensure_ascii=False, indent=1)

# ---- summary
ans = {f["en"]: f["answers"] for f in facts}; names = list(ans); crng = random.Random(0)


def pooled(key, filt=lambda e: True):
    es = [e for r in runs for e in r["res"][key]["per"] if filt(e)]
    return sum(e["hit"] for e in es), len(es)


def row(label, h, n):
    lo, hi = wilson(h, n)
    return f"| {label} | {h}/{n} | {100*h/n:.1f}% ({100*lo:.1f}–{100*hi:.1f}) |"


ch = cn = 0
for r in runs:
    for e in r["res"]["gap/rot"]["per"]:
        for _ in range(5):
            o = crng.choice(names)
            while o == e["y"]: o = crng.choice(names)
            ch += run.match(e["gen"], ans[o], True); cn += 1
b = c = 0
for r in runs:
    for a_, s_ in zip(r["res"]["gap/rot"]["per"], r["res"]["gap/self"]["per"]):
        b += a_["hit"] and not s_["hit"]; c += s_["hit"] and not a_["hit"]
n = b + c
p = min(1.0, 2 * sum(math.comb(n, i) for i in range(0, min(b, c) + 1)) / 2 ** n) if n else float("nan")
lines = ["# Medical knowledge-gap test (drug → condition it treats)", "",
         f"Donor {DONOR} → recipient {RECIP}. {len(facts)} drugs (English names, Wikidata P2175); donor knows "
         f"{sum(f['recall_D'] for f in facts)}, recipient {sum(f['recall_R'] for f in facts)}, both {len(both)}.",
         f"Gap drugs: donor names a correct condition, recipient doesn't ({len(gap)}). 3 seeds, pooled.", "",
         "| Swapped-in key | Hits | Rate (95% CI) |", "|---|---|---|",
         row("Gap drugs: donor's key, rotated", *pooled("gap/rot")),
         row("Gap drugs: recipient's own key", *pooled("gap/self")),
         row("Gap drugs: random rotation", *pooled("gap/random")),
         row("Gap drugs: recipient's average key", *pooled("gap/mean")),
         row("Chance: donor-key output vs another drug's conditions", ch, cn),
         row("Known by both (reference): donor's key", *pooled("known/rot")),
         row("Known by both (reference): own key", *pooled("known/self")), "",
         "Split by what the recipient said on its own:", "", "| Recipient's plain answer | Donor key | Own key |", "|---|---|---|"]
for lab, v in (("named a specific wrong condition", False), ("vague (\"various infections\")", True)):
    hr, nr = pooled("gap/rot", lambda e: e["vague"] == v); hs, ns = pooled("gap/self", lambda e: e["vague"] == v)
    lines.append(f"| {lab} | {hr}/{nr} = {100*hr/max(nr,1):.0f}% | {hs}/{ns} = {100*hs/max(ns,1):.0f}% |")
lines += ["", f"Paired on the same swaps: donor key right & own key wrong = {b}; the reverse = {c}; sign test p = {p:.2g}.",
          "", "Examples where the recipient alone named a wrong condition and the donor's key fixed it:", ""]
ex = [e for r in runs for e in r["res"]["gap/rot"]["per"] if e["hit"] and e["vague"] is False]
seen = set()
for e in ex:
    if e["y"] in seen: continue
    seen.add(e["y"])
    lines.append(f"- {e['y']}: alone {e['recipient_plain'].strip()[:40]!r} → with donor key {e['gen'].strip()[:40]!r}")
    if len(seen) == 10: break
(ROOT / "results" / "med_gap_test.md").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
