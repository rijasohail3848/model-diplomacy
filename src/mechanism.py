"""Mechanism analysis on cached keys (no model runs): where does the donor's rotated key land in the
recipient's space?

Uses the city keys cached by gap_test.py (Qwen2.5-1.5B -> SmolLM2-1.7B), seed 0 layers and split.
1. Alignment: for held-out cities both models know, is the nearest recipient key to the rotated donor key
   the same city? the same country? (vs a random rotation)
2. Neighbourhood vote for gap cities: among the 10 nearest known cities (in the recipient's space), what
   country is most common, around (a) the recipient's own key, (b) the donor's rotated key?
3. 2-D picture (PCA of the recipient's city keys) for the figure.
-> results/mechanism.json, paper/fig_maps.svg, paper/fig_neighbours.svg
"""
import json, pathlib, random, sys
from collections import Counter

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import run  # noqa: E402

ROOT = run.ROOT
G = ROOT / "results" / "gap_test"
LD_set, LR_set = [9, 16], [6, 10]
lA, lB = 16, 10  # seed-0 layer pair of the gap test
cont = json.load(open(ROOT / "data" / "country_continent.json"))
LABEL = json.load(open(ROOT / "data" / "country_label.json"))
lab = lambda f: LABEL.get(f["ans_id"], f["answers"][0])

# facts, filtered exactly as in gap_test.py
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
KD = np.load(G / "cache_D.npz")["keys"][:, LD_set.index(lA)]
KR = np.load(G / "cache_R.npz")["keys"][:, LR_set.index(lB)]
facts = [f for f in facts if f["pfe_D"] is not None and f["pfe_R"] is not None]
both = [f for f in facts if f["recall_D"] and f["recall_R"]]
city = [f for f in facts if f["rel"] == "country"]
gap = [f for f in city if f["recall_D"] and not f["recall_R"]]

rng = random.Random(0); nrng = np.random.default_rng(0)
bsubs = sorted({f["subj_id"] for f in both}); rng.shuffle(bsubs)
train = set(bsubs[:int(.7 * len(bsubs))])
ti = [sidx[s] for s in sorted(train)]
m_rot, m_rand = run.fit(KD[ti], KR[ti]), run.random_map(KD[ti], KR[ti], nrng)

known_city = [f for f in city if f["recall_D"] and f["recall_R"]]
heldK = [f for f in known_city if f["subj_id"] not in train]
pool = known_city  # neighbours are cities both models know
P = np.stack([KR[sidx[f["subj_id"]]] for f in pool])
mu = P.mean(0)


def unit(X):
    X = X - mu
    return X / np.linalg.norm(X, axis=-1, keepdims=True)


Pu = unit(P)


def nn(v, k=10, exclude=None):
    s = Pu @ unit(v[None])[0]
    order = np.argsort(-s)
    return [pool[i] for i in order if pool[i]["subj_id"] != exclude][:k]


# 1. alignment of held-out known cities
res = {}
for name, m in (("rot", m_rot), ("random", m_rand)):
    same_city = same_cty = 0
    for f in heldK:
        v = run.apply(m, KD[sidx[f["subj_id"]]][None])[0]
        top = nn(v, 1)[0]
        same_city += top["subj_id"] == f["subj_id"]; same_cty += top["ans_id"] == f["ans_id"]
    res[f"align_{name}"] = {"n": len(heldK), "same_city": same_city, "same_country": same_cty, "pool": len(pool)}

# 2. neighbourhood vote for gap cities
vote = {"own": 0, "donor": 0, "random": 0, "n": len(gap)}
detail = []
for f in gap:
    y = sidx[f["subj_id"]]
    vecs = {"own": KR[y], "donor": run.apply(m_rot, KD[y][None])[0], "random": run.apply(m_rand, KD[y][None])[0]}
    row = {"city": f["en"], "truth": lab(f), "recipient_said": f["gen_R"].strip().split("\n")[0][:30]}
    for k, v in vecs.items():
        nb = nn(v, 10, exclude=f["subj_id"])
        top_cty, cnt = Counter(n["ans_id"] for n in nb).most_common(1)[0]
        vote[k] += top_cty == f["ans_id"]
        row[k] = {"top_country": next(lab(n) for n in nb if n["ans_id"] == top_cty), "count": cnt,
                  "neighbours": [f'{n["en"]} ({lab(n)})' for n in nb[:5]]}
    detail.append(row)
res["vote"] = vote; res["gap_detail"] = detail
json.dump(res, open(ROOT / "results" / "mechanism.json", "w"), indent=1, ensure_ascii=False)
print({k: v for k, v in res.items() if k != "gap_detail"})
for d in detail:
    if d["city"] in ("Machala", "Awka", "Carora", "Gqeberha", "Dutse", "Sumbawanga"):
        print(d["city"], "| said", d["recipient_said"], "| own→", d["own"]["top_country"], d["own"]["neighbours"][:3],
              "| donor→", d["donor"]["top_country"], d["donor"]["neighbours"][:3])

# 3. PCA coordinates for the figure (recipient space), saved for the plotting script
# 2-D view chosen to separate continents (PCA to 50 dims, then linear discriminant analysis),
# fitted on the recipient's own keys only; the donor's rotated keys are then dropped into the same view.
Xc = P - mu
U, S, Vt = np.linalg.svd(Xc, full_matrices=False)
W50 = Vt[:50].T; Z = Xc @ W50
labs = np.array([cont.get(f["ans_id"], "?") for f in pool])
mz = Z.mean(0); Sw = np.zeros((50, 50)); Sb = np.zeros((50, 50))
for c in sorted(set(labs)):
    Zc = Z[labs == c]; mc = Zc.mean(0); Sw += (Zc - mc).T @ (Zc - mc); Sb += len(Zc) * np.outer(mc - mz, mc - mz)
ev, evec = np.linalg.eig(np.linalg.solve(Sw + 1e-3 * np.eye(50), Sb))
Wl = np.real(evec[:, np.argsort(-np.real(ev))[:2]])
proj = lambda V: ((V - mu) @ W50) @ Wl
D_proj = proj(np.stack([run.apply(m_rot, KD[sidx[f["subj_id"]]][None])[0] for f in pool]))
R_proj = proj(P)
# donor's own space PCA (no rotation), for the "two maps" panel
PD = np.stack([KD[sidx[f["subj_id"]]] for f in pool]); PDc = PD - PD.mean(0)
_, _, VtD = np.linalg.svd(PDc, full_matrices=False)
Dself = PDc @ VtD[:2].T  # donor space, plain PCA
mach = next(f for f in gap if f["en"] == "Carora")
my = sidx[mach["subj_id"]]
np.savez(ROOT / "results" / "mechanism_pca.npz", R=R_proj, D=D_proj, Dself=Dself,
         cont=np.array([cont.get(f["ans_id"], "?") for f in pool]), cty=np.array([lab(f) for f in pool]),
         ans=np.array([f["ans_id"] for f in pool]), name=np.array([f["en"] for f in pool]),
         train=np.array([f["subj_id"] in train for f in pool]),
         m_own=proj(KR[my][None])[0], m_donor=proj(run.apply(m_rot, KD[my][None])[0][None])[0],
         m_name=mach["en"], m_truth=mach["ans_id"])
print("featured:", mach["en"], lab(mach))
