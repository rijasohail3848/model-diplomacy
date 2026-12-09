"""The dial: blend the recipient's own key with the donor's rotated key, v(a) = (1-a)*own + a*donor,
on the same gap swaps as gap_test.py seed 0 (Qwen2.5-1.5B -> SmolLM2-1.7B, layers 16 -> 10), and record
how often the recipient gives the right country at each a. Also records, per swap, the answer at each a,
so the figure can show individual answers flipping.
-> results/dial.json"""
import json, pathlib, random, sys

import numpy as np
import torch

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import run  # noqa: E402

ROOT = run.ROOT
G = ROOT / "results" / "gap_test"
LD_set, LR_set = [9, 16], [6, 10]
lA, lB = 16, 10
facts, seen = [], set()
for f in json.load(open(ROOT / "data" / "facts_zh.json")) + json.load(open(ROOT / "data" / "cities_en.json")):
    k = (f["rel"], f["subj_id"])
    if k in seen or any(run.norm(a) in f["en"].lower() for a in f["answers"]):
        continue
    seen.add(k); facts.append(dict(f))
subs = sorted({f["subj_id"] for f in facts}); sidx = {s: i for i, s in enumerate(subs)}
for k in "DR":
    info = json.load(open(G / f"cache_{k}.json"))
    for f in facts: f.update(info[f"{f['rel']}|{f['subj_id']}"])
for f in facts: f["prompt"] = run.TEMPL[f["rel"]].format(s=f["en"])
KD = np.load(G / "cache_D.npz")["keys"][:, LD_set.index(lA)]
KR = np.load(G / "cache_R.npz")["keys"][:, LR_set.index(lB)]
facts = [f for f in facts if f["pfe_D"] is not None and f["pfe_R"] is not None]
both = [f for f in facts if f["recall_D"] and f["recall_R"]]
rng = random.Random(0)
bsubs = sorted({f["subj_id"] for f in both}); rng.shuffle(bsubs)
train = set(bsubs[:int(.7 * len(bsubs))])
ti = [sidx[s] for s in sorted(train)]
m_rot = run.fit(KD[ti], KR[ti])

byname = {(f["rel"], f["en"]): f for f in facts}
per = json.load(open(G / "results.json"))["runs"][0]["res"]["gap/rot"]["per"]
P = [(byname[("country", e["x"])], byname[("country", e["y"])]) for e in per]
yi = [sidx[y["subj_id"]] for _, y in P]
own, donor = KR[yi], run.apply(m_rot, KD[yi])
prompts = [x["prompt"] for x, _ in P]; pfe = torch.tensor([x["pfe_R"] for x, _ in P])
tok, model = run.load("HuggingFaceTB/SmolLM2-1.7B")
alphas = [round(a, 2) for a in np.linspace(0, 1, 11)]
out = {"alphas": alphas, "n": len(P), "acc": [], "per": [{"x": x["en"], "y": y["en"], "truth": y["answers"], "gens": []} for x, y in P]}
for a in alphas:
    v = torch.tensor(((1 - a) * own + a * donor).astype(np.float32))
    gen = run.generate(tok, model, prompts, hook_fn=lambda sl: (lB, v[sl], pfe[sl]))
    hits = [run.match(g, y["answers"]) for g, (_, y) in zip(gen, P)]
    out["acc"].append(sum(hits) / len(hits))
    for r, g, h in zip(out["per"], gen, hits): r["gens"].append([g.strip().split("\n")[0][:30], bool(h)])
    print(f"a={a:.1f}  {sum(hits)}/{len(hits)} = {100*sum(hits)/len(hits):.1f}%", flush=True)
json.dump(out, open(ROOT / "results" / "dial.json", "w"), indent=1, ensure_ascii=False)
