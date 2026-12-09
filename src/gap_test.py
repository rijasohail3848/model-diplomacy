"""Knowledge-gap test: can the donor's key make the recipient answer a fact the RECIPIENT DOESN'T KNOW?

So far every swap used facts both models know: the key only had to say WHICH entity. Here the
swapped-in entity y is one the donor knows and the recipient gets wrong. If the recipient now
gives y's correct answer, the key carried knowledge, not just a pointer.

Facts: city -> country (data/cities_en.json, 1,305 cities over 100k people) plus the English
facts used before (capital, language, country). English only.
Rotation: fit on known-by-both subjects only, exactly as before. Layer pairs: the three chosen on
English validation in the zh Qwen2.5 -> <recipient> run (chosen on known-by-both facts, so no leakage
into the gap facts tested here).

Per seed, for every gap fact y (and a held-out known-by-both reference set), pick one recipient
prompt x (a held-out known-by-both city, different country) and swap at the last subject token:
  rot     donor's English key for y, mapped by the rotation
  self    recipient's own key for y            (what the recipient itself "knows" about y)
  random  donor key through a random rotation  (chance)
  mean    recipient's average key              (chance)
Hit = greedy continuation starts with y's country.

Usage: python src/gap_test.py [--recipient allenai/OLMo-2-0425-1B]
       python src/gap_test.py --data companies_en --rel company_country --name company_gap --cap 150
  -> results/gap_test[__<recipient>]/results.json, results/gap_test[__<recipient>].md
"""
import argparse, json, math, pathlib, random, sys, time

import numpy as np
import torch

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import run  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--recipient", default="HuggingFaceTB/SmolLM2-1.7B")
ap.add_argument("--data", default="facts_zh,cities_en", help="comma-separated data/<name>.json files")
ap.add_argument("--rel", default="country", help="relation tested for gaps")
ap.add_argument("--name", default="gap_test", help="output name under results/")
ap.add_argument("--cap", type=int, default=0, help="max facts per answer (0 = no cap), to limit one country dominating")
args = ap.parse_args()
DONOR, RECIP = "Qwen/Qwen2.5-1.5B", args.recipient
RTAG = RECIP.split("/")[-1]
ROOT = run.ROOT
SUFFIX = "" if RTAG == "SmolLM2-1.7B" else f"__{RTAG}"  # SmolLM2 keeps its original file names
OUT = ROOT / "results" / f"{args.name}{SUFFIX}"
OUT.mkdir(parents=True, exist_ok=True)
t0 = time.time()

ref_run = json.load(open(ROOT / "results" / f"zh__Qwen2.5-1.5B__to__{RTAG}" / "results.json"))
LAYERS = [tuple(r["layers_en"]) for r in ref_run["runs"]]
LD_set = sorted({a for a, _ in LAYERS}); LR_set = sorted({b for _, b in LAYERS})

# ---- facts: old English facts + big city set, one fact per (rel, subject)
facts, seen = [], set()
per_ans = {}
for f in [f for n in args.data.split(",") for f in json.load(open(ROOT / "data" / f"{n}.json"))]:
    k = (f["rel"], f["subj_id"])
    if args.cap and per_ans.get(f["ans_id"], 0) >= args.cap:
        continue
    if k in seen or any(run.norm(a) in f["en"].lower() for a in f["answers"]):
        continue
    seen.add(k)
    per_ans[f["ans_id"]] = per_ans.get(f["ans_id"], 0) + 1
    facts.append({kk: f[kk] for kk in ("rel", "subj_id", "en", "ans_id", "answers")})
for f in facts:
    f["prompt"] = run.TEMPL[f["rel"]].format(s=f["en"])
subs = sorted({f["subj_id"] for f in facts})
sidx = {s: i for i, s in enumerate(subs)}
sub_en = {f["subj_id"]: f["en"] for f in facts}
print(f"{len(facts)} facts, {len(subs)} subjects, layers {LAYERS}", flush=True)

K = {}
for k, name, lset in (("D", DONOR, LD_set), ("R", RECIP, LR_set)):
    cache = OUT / f"cache_{k}.npz"
    cjs = OUT / f"cache_{k}.json"
    if cache.exists() and cjs.exists():
        K[k] = np.load(cache)["keys"]
        info = json.load(open(cjs))
        for f in facts: f.update(info[f"{f['rel']}|{f['subj_id']}"])
        print(f"[{k}] cache", flush=True); continue
    tok, model = run.load(name)
    for f in facts:
        f[f"pfe_{k}"] = run.subject_end(tok, run.PREFIX_EN, f["en"], f["prompt"])
    gen = run.generate(tok, model, [f["prompt"] for f in facts])
    for f, g in zip(facts, gen):
        f[f"recall_{k}"], f[f"gen_{k}"] = run.match(g, f["answers"]), g
    print(f"[{k}] recall done {sum(f['recall_' + k] for f in facts)}/{len(facts)} [{time.time()-t0:.0f}s]", flush=True)
    full = run.keys(tok, model, [f"{run.PREFIX_EN} {sub_en[s]}" for s in subs])
    K[k] = full[:, lset]  # keep only the layers we use
    np.savez(cache, keys=K[k])
    json.dump({f"{f['rel']}|{f['subj_id']}": {kk: vv for kk, vv in f.items() if kk.endswith("_" + k)} for f in facts},
              open(cjs, "w"), ensure_ascii=False)
    print(f"[{k}] keys done [{time.time()-t0:.0f}s]", flush=True)
    del full
    if k == "D":
        del model, tok
        if run.DEV == "mps": torch.mps.empty_cache()
    else:
        tokR, modR = tok, model
if "modR" not in dir():
    tokR, modR = run.load(RECIP)

facts = [f for f in facts if f["pfe_D"] is not None and f["pfe_R"] is not None]
both = [f for f in facts if f["recall_D"] and f["recall_R"]]
gap = [f for f in facts if f["recall_D"] and not f["recall_R"] and f["rel"] == args.rel]
print(f"usable {len(facts)}  both know {len(both)}  gap (donor yes, recipient no; {args.rel}) {len(gap)}", flush=True)


def wilson(h, n, z=1.96):
    if n == 0: return (float("nan"),) * 2
    p = h / n; d = 1 + z * z / n; c = p + z * z / (2 * n); r = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((c - r) / d, (c + r) / d)


runs, per_all = [], []
for seed, (lA, lB) in enumerate(LAYERS):
    rng = random.Random(seed); nrng = np.random.default_rng(seed)
    bsubs = sorted({f["subj_id"] for f in both}); rng.shuffle(bsubs)
    train = set(bsubs[:int(.7 * len(bsubs))])
    iA, iB = LD_set.index(lA), LR_set.index(lB)
    ti = [sidx[s] for s in sorted(train)]
    A, B = K["D"][ti, iA], K["R"][ti, iB]
    m_rot, m_rand = run.fit(A, B), run.random_map(A, B, nrng)
    held_x = [f for f in both if f["subj_id"] not in train and f["rel"] == args.rel]
    ref_y = held_x[:]  # known-by-both reference

    def pairs(ys):
        P = []
        for y in ys:
            c = [x for x in held_x if x["ans_id"] != y["ans_id"] and x["subj_id"] != y["subj_id"]
                 and not run.match(x["gen_R"], y["answers"])]
            if c: P.append((rng.choice(c), y))
        return P

    res = {}
    for set_name, ys, conds in (("gap", gap, ("rot", "self", "random", "mean")), ("known", ref_y, ("rot", "self"))):
        P = pairs(ys)
        yi = [sidx[y["subj_id"]] for _, y in P]
        V = {"rot": run.apply(m_rot, K["D"][yi, iA]), "self": K["R"][yi, iB],
             "random": run.apply(m_rand, K["D"][yi, iA]), "mean": np.repeat(m_rot[1][None], len(P), 0)}
        prompts = [x["prompt"] for x, _ in P]
        pfe = torch.tensor([x["pfe_R"] for x, _ in P])
        for c in conds:
            v = torch.tensor(V[c])
            gen = run.generate(tokR, modR, prompts, hook_fn=lambda sl: (lB, v[sl], pfe[sl]))
            hits = [run.match(g, y["answers"]) for g, (_, y) in zip(gen, P)]
            res[f"{set_name}/{c}"] = {"hits": int(sum(hits)), "n": len(hits), "acc": float(np.mean(hits)) if hits else 0,
                                      "per": [{"x": x["en"], "y": y["en"], "y_ans": y["answers"][0], "gen": g, "hit": h,
                                               "recipient_plain_answer": y["gen_R"]}
                                              for g, (x, y), h in zip(gen, P, hits)]}
    runs.append({"seed": seed, "layers": [lA, lB], "n_train": len(ti), "res": res})
    print(f"seed {seed} layers {(lA, lB)}: " + "  ".join(f"{k}={r['hits']}/{r['n']}" for k, r in res.items())
          + f"  [{time.time()-t0:.0f}s]", flush=True)

json.dump({"meta": {"donor": DONOR, "recipient": RECIP, "n_facts": len(facts), "n_both": len(both), "n_gap": len(gap),
                    "layers": LAYERS}, "runs": runs}, open(OUT / "results.json", "w"), ensure_ascii=False, indent=1)

# ---- summary
lines = ["# Knowledge-gap test", "",
         f"Donor {DONOR} → recipient {RECIP}. Gap facts ({args.rel}): subjects whose answer the donor names and the recipient "
         f"gets wrong with a plain English prompt ({len(gap)} of {len(facts)} usable facts; both know {len(both)}).",
         "3 seeds (rotation fit on 70% of known-by-both subjects), pooled.", "",
         "| Facts | Condition | Hits | Rate (95% CI) |", "|---|---|---|---|"]
for key in ("gap/rot", "gap/self", "gap/random", "gap/mean", "known/rot", "known/self"):
    h = sum(r["res"][key]["hits"] for r in runs); n = sum(r["res"][key]["n"] for r in runs)
    lo, hi = wilson(h, n)
    lines.append(f"| {'recipient does NOT know' if key.startswith('gap') else 'both know (reference)'} | {key.split('/')[1]} | "
                 f"{h}/{n} | {100*h/n:.1f}% ({100*lo:.1f}–{100*hi:.1f}) |")
# paired sign test, rot vs self on the same gap pairs
b = c = 0
for r in runs:
    for a_, s_ in zip(r["res"]["gap/rot"]["per"], r["res"]["gap/self"]["per"]):
        b += a_["hit"] and not s_["hit"]; c += s_["hit"] and not a_["hit"]
n = b + c
p = min(1.0, 2 * sum(math.comb(n, i) for i in range(0, min(b, c) + 1)) / 2 ** n) if n else float("nan")
lines += ["", f"Paired on the same swaps (gap facts): donor key right & recipient's own key wrong = {b}; "
          f"the reverse = {c}; two-sided sign test p = {p:.2g}."]
ex = [e for r in runs for e in r["res"]["gap/rot"]["per"] if e["hit"]][:8]
lines += ["", "Examples where the donor's key gave the right answer (recipient's own plain answer in brackets):", ""]
lines += [f"- {e['y']} → {e['gen'].strip()[:30]!r} (recipient alone: {e['recipient_plain_answer'].strip()[:30]!r})" for e in ex]
(ROOT / "results" / f"{args.name}{SUFFIX}.md").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
