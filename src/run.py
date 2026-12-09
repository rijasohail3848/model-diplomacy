"""Plato's Key, cross-lingual extension (Arabic by default; Chinese also supported).

Question: a rotation fit ONLY on English keys maps a donor LLM's subject keys into a
recipient LLM. Does the same rotation also carry a key the donor built from the name
of the subject in ANOTHER LANGUAGE (Arabic script + Arabic prefix) into an English-speaking recipient?

Recipe follows Hazy Research's "Plato's Key" post (Cheng, Liu, Yau, Re, 2026-11-25):
key = hidden state at the last subject token; map = orthogonal Procrustes + one global
scale, z_B = mu_B + s R (z_A - mu_A); swap layers chosen on validation by transfer
accuracy; hit = recipient greedily generates the donor subject's answer.

Usage: python src/run.py --donor Qwen/Qwen2.5-1.5B --recipient HuggingFaceTB/SmolLM2-1.7B
"""
import argparse, json, pathlib, random, re, time

import numpy as np
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

ROOT = pathlib.Path(__file__).resolve().parent.parent
DEV = "mps" if torch.backends.mps.is_available() else "cpu"
DT = torch.bfloat16

PREFIX_EN = "Fact:"
PREFIX_FX = {"ar": "حقيقة:", "zh": "事实：", "de": "Fakt:", "fr": "Fait :", "ja": "事実："}  # "Fact:" in each language
TEMPL = {  # subject-first, so the key only sees PREFIX_EN + subject
    "capital": "Fact: {s}'s capital city is",
    "language": "Fact: {s}'s official language is",
    "country": "Fact: {s} is a city in the country of",
    "treats": "Fact: {s} is a medication used to treat",
    "company_country": "Fact: {s} is a company headquartered in the country of",
}
FX_CAPITAL = {"ar": "حقيقة: عاصمة {s} هي", "zh": "事实：{s}的首都是", "de": "Fakt: Die Hauptstadt von {s} ist",
              "fr": "Fait : La capitale de {s} est", "ja": "事実：{s}の首都は"}  # donor's own recall in that language


# ---------------------------------------------------------------- models / text
def load(name):
    tok = AutoTokenizer.from_pretrained(name)
    tok.padding_side = "left"
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    model = AutoModelForCausalLM.from_pretrained(name, dtype=DT).to(DEV).eval()
    return tok, model


def layers_of(model):
    return model.model.layers


def norm(s):
    s = s.strip().lower().lstrip("\"'“ ")
    return s[4:] if s.startswith("the ") else s


GENERIC = {"infection", "infections", "disease", "diseases", "disorder", "disorders", "cancer", "cancers",
           "syndrome", "inflammation", "certain", "various", "the"}


def match(text, answers, loose=False):
    """Hit if the continuation starts with an accepted answer.
    loose (drug facts only): also a hit if the first phrase of the continuation (up to . , ; newline,
    at least 3 characters, not a generic word like "infection") appears inside an accepted answer,
    e.g. "tuberculosis" for "Disseminated tuberculosis", "HIV" for "HIV infection"."""
    t = norm(text)
    if any(t.startswith(norm(a)) for a in answers if norm(a)):
        return True
    if not loose:
        return False
    head = re.split(r"[.,;\n]| and | or ", t, maxsplit=1)[0].strip()
    if len(head) < 3 or head in GENERIC:
        return False
    return any(re.search(r"\b" + re.escape(head) + r"\b", a.lower()) for a in answers)


@torch.no_grad()
def generate(tok, model, prompts, n_new=8, bs=48, hook_fn=None):
    """Greedy continuation. hook_fn(batch_slice) -> (layer_index, vecs, pos_from_end) or None."""
    outs = []
    for i in range(0, len(prompts), bs):
        enc = tok(prompts[i:i + bs], return_tensors="pt", padding=True).to(DEV)
        handle = None
        if hook_fn is not None:
            layer, vecs, pfe = hook_fn(slice(i, i + bs))
            handle = layers_of(model)[layer - 1].register_forward_hook(_patch(vecs, pfe))
        try:
            g = model.generate(**enc, max_new_tokens=n_new, do_sample=False, pad_token_id=tok.pad_token_id)
        finally:
            if handle: handle.remove()
        outs += tok.batch_decode(g[:, enc["input_ids"].shape[1]:], skip_special_tokens=True)
    return outs


def _patch(vecs, pos_from_end):
    """Overwrite the hidden state at one position per row (only on the full-prompt pass)."""
    def hook(mod, inp, out):
        h = out[0] if isinstance(out, tuple) else out
        if h.shape[1] == 1:
            return out
        rows = torch.arange(h.shape[0], device=h.device)
        cols = h.shape[1] - 1 - pos_from_end.to(h.device)
        h[rows, cols] = vecs.to(h.device, h.dtype)
        return out
    return hook


@torch.no_grad()
def keys(tok, model, texts, bs=48):
    """Hidden state at the LAST token of each text, every layer: [N, L+1, d] float32."""
    out = []
    for i in range(0, len(texts), bs):
        enc = tok(texts[i:i + bs], return_tensors="pt", padding=True).to(DEV)
        hs = model(**enc, output_hidden_states=True).hidden_states
        out.append(torch.stack([h[:, -1].float().cpu() for h in hs], 1))
    return torch.cat(out).numpy()


@torch.no_grad()
def first_token_hits(tok, model, prompts, pfe, layer, vecs, targets, bs=64):
    """Validation metric: does the next-token argmax equal the first token of the target answer?"""
    hits = []
    for i in range(0, len(prompts), bs):
        enc = tok(prompts[i:i + bs], return_tensors="pt", padding=True).to(DEV)
        hd = layers_of(model)[layer - 1].register_forward_hook(_patch(vecs[i:i + bs], pfe[i:i + bs]))
        try:
            logits = model(**enc).logits[:, -1]
        finally:
            hd.remove()
        pred = logits.argmax(-1).cpu().tolist()
        hits += [p in t for p, t in zip(pred, targets[i:i + bs])]
    return np.array(hits)


def subject_end(tok, prefix, subj, full):
    """Tokens after the last subject token in `full`, or None if tokenization does not split cleanly."""
    a = tok(prefix + " " + subj, add_special_tokens=True)["input_ids"]
    b = tok(full, add_special_tokens=True)["input_ids"]
    return len(b) - len(a) if b[:len(a)] == a else None


# ---------------------------------------------------------------- maps
def fit(A, B, rng=None, shuffle=False):
    muA, muB = A.mean(0), B.mean(0)
    Ac, Bc = A - muA, B - muB
    if shuffle:
        Ac = Ac[rng.permutation(len(Ac))]
    # Procrustes R = U V^T from SVD(Bc^T Ac). With n training keys < hidden size, Bc^T Ac has rank <= n,
    # so a thin SVD would fill the remaining directions with an arbitrary (LAPACK-dependent) rotation.
    # We compute the exact rank-n solution via QR (fast) and map directions unseen in training to zero.
    Qa, Ra = np.linalg.qr(Ac.T)  # dA x n
    Qb, Rb = np.linalg.qr(Bc.T)  # dB x n
    u, _, vt = np.linalg.svd(Rb @ Ra.T, full_matrices=False)
    R = (Qb @ u) @ (vt @ Qa.T)  # dB x dA
    s = np.linalg.norm(Bc) / np.linalg.norm(Ac)
    return muA, muB, R, s


def random_map(A, B, rng):
    muA, muB = A.mean(0), B.mean(0)
    dB, dA = B.shape[1], A.shape[1]
    Q, _ = np.linalg.qr(rng.standard_normal((max(dA, dB), min(dA, dB))))
    R = Q if dB >= dA else Q.T
    s = np.linalg.norm(B - muB) / np.linalg.norm(A - muA)
    return muA, muB, R, s


def apply(m, Z, muA_override=None):
    muA, muB, R, s = m
    mu = muA if muA_override is None else muA_override
    return (muB + s * (Z - mu) @ R.T).astype(np.float32)


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--donor", default="Qwen/Qwen2.5-1.5B")
    ap.add_argument("--recipient", default="HuggingFaceTB/SmolLM2-1.7B")
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2])
    ap.add_argument("--ys_per_x", type=int, default=3)
    ap.add_argument("--lang", default="ar", choices=sorted(PREFIX_FX))
    ap.add_argument("--dataset", default="facts", help="data/<dataset>_<lang>.json, e.g. drugs")
    args = ap.parse_args()
    L = args.lang
    tag = f"{L}__{args.donor.split('/')[-1]}__to__{args.recipient.split('/')[-1]}"
    if args.dataset != "facts":
        tag = f"{args.dataset}_{tag}"
    out_dir = ROOT / "results" / tag
    out_dir.mkdir(parents=True, exist_ok=True)
    t0 = time.time()

    facts = json.load(open(ROOT / "data" / f"{args.dataset}_{L}.json"))
    # Drop facts whose answer appears inside the subject ("Kuwait City" -> Kuwait): copying, not recall.
    facts = [f for f in facts if not any(norm(a) in f["en"].lower() for a in f["answers"])]
    for f in facts:
        f["prompt"] = TEMPL[f["rel"]].format(s=f["en"])

    # One model in memory at a time, to keep memory use low. Each phase is cached to disk.
    subs = sorted({f["subj_id"] for f in facts})
    sub_en = {f["subj_id"]: f["en"] for f in facts}
    sub_fx = {f["subj_id"]: f["fx"] for f in facts}
    sidx = {s: i for i, s in enumerate(subs)}
    K = {}
    capf = [f for f in facts if f["rel"] == "capital" and f.get("answer_fx")]
    tokR = modR = None
    for k, name in (("D", args.donor), ("R", args.recipient)):
        cache = out_dir / f"cache_{k}.npz"
        cache_js = out_dir / f"cache_{k}.json"
        if cache.exists() and cache_js.exists():
            z = np.load(cache)
            K[f"{k}_en"], K[f"{k}_fx"] = z["en"], z["fx"]
            if k == "D": K["D_mix"] = z["mix"]
            info = json.load(open(cache_js))
            for f in facts:
                f.update(info.get(f"{f['rel']}|{f['subj_id']}", {}))
            print(f"[{k}] loaded cache", flush=True)
            continue
        tok, model = load(name)
        for f in facts:
            f[f"pfe_{k}"] = subject_end(tok, PREFIX_EN, f["en"], f["prompt"])
        gen = generate(tok, model, [f["prompt"] for f in facts])  # English recall, plain prompt
        for f, g in zip(facts, gen):
            f[f"recall_{k}"], f[f"gen_{k}"] = match(g, f["answers"], f["rel"] == "treats"), g
        if k == "D":  # donor's own recall of capitals in the foreign language (judged by that Wikipedia's title)
            gen = generate(tok, model, [FX_CAPITAL[L].format(s=f["fx"]) for f in capf], n_new=10)
            for f, g in zip(capf, gen):
                f["recall_D_fx"], f["gen_D_fx"] = f["answer_fx"].split()[0] in g, g
        print(f"[{k}] recall done [{time.time()-t0:.0f}s]", flush=True)
        # keys per subject: depend only on prefix + subject, so one key per subject
        K[f"{k}_en"] = keys(tok, model, [f"{PREFIX_EN} {sub_en[s]}" for s in subs])
        K[f"{k}_fx"] = keys(tok, model, [f"{PREFIX_FX[L]} {sub_fx[s]}" for s in subs])
        extra = {}
        if k == "D":
            K["D_mix"] = extra["mix"] = keys(tok, model, [f"{PREFIX_EN} {sub_fx[s]}" for s in subs])
        np.savez(cache, en=K[f"{k}_en"], fx=K[f"{k}_fx"], **extra)
        json.dump({f"{f['rel']}|{f['subj_id']}": {kk: vv for kk, vv in f.items() if kk.endswith(f"_{k}") or
                   kk.endswith(f"_{k}_fx")} for f in facts}, open(cache_js, "w"), ensure_ascii=False)
        print(f"[{k}] keys done [{time.time()-t0:.0f}s]", flush=True)
        if k == "D":
            del model, tok
            if DEV == "mps": torch.mps.empty_cache()
        else:
            tokR, modR = tok, model
    if modR is None:  # recipient came from cache: load it for swapping
        tokR, modR = load(args.recipient)

    facts = [f for f in facts if f.get("pfe_D") is not None and f.get("pfe_R") is not None]
    known = [f for f in facts if f["recall_D"] and f["recall_R"]]
    capf = [f for f in capf if f in facts]
    print(f"facts {len(facts)}  donor knows {sum(f['recall_D'] for f in facts)}  "
          f"recipient knows {sum(f['recall_R'] for f in facts)}  both {len(known)}  "
          f"donor capital-in-foreign-lang {sum(f.get('recall_D_fx', False) for f in capf)}/{len(capf)}", flush=True)

    LD, LR = K["D_en"].shape[1] - 1, K["R_en"].shape[1] - 1
    lo_hi = lambda Lx: (max(1, round(.08 * Lx)), round(.70 * Lx))
    gridD = list(range(lo_hi(LD)[0], lo_hi(LD)[1] + 1, 2))  # coarse grid, refined around the best cell below
    gridR = list(range(lo_hi(LR)[0], lo_hi(LR)[1] + 1, 2))

    def first_ids(answers):
        return {tokR(" " + a, add_special_tokens=False)["input_ids"][0] for a in answers}

    all_runs = []
    for seed in args.seeds:
        rng = random.Random(seed)
        nrng = np.random.default_rng(seed)
        order = subs[:]
        rng.shuffle(order)
        n = len(order)
        split = {s: ("train" if i < .55 * n else "val" if i < .75 * n else "test") for i, s in enumerate(order)}

        train_subs = sorted({f["subj_id"] for f in known if split[f["subj_id"]] == "train"})
        ti = [sidx[s] for s in train_subs]

        def pairs(part, k):
            pool = [f for f in known if split[f["subj_id"]] == part]
            P = []
            for x in pool:
                cands = [y for y in pool if y["rel"] == x["rel"] and y["ans_id"] != x["ans_id"]
                         and not set(map(norm, y["answers"])) & set(map(norm, x["answers"]))
                         and not match(x["gen_R"], y["answers"], y["rel"] == "treats")]
                for y in rng.sample(cands, min(k, len(cands))):
                    P.append((x, y))
            return P

        val, test = pairs("val", 1), pairs("test", args.ys_per_x)

        def vecs_for(P, cond, lA, lB, maps):
            yi = [sidx[y["subj_id"]] for _, y in P]
            if cond == "self":
                return K["R_en"][yi, lB]
            if cond == "self_fx":  # recipient reads the foreign-language name itself, no donor
                return K["R_fx"][yi, lB]
            if cond == "mean":
                return np.repeat(maps["rot"][1][None], len(P), 0)
            src = {"rot": "D_en", "rot_fx": "D_fx", "rot_mix": "D_mix", "rot_fx_recenter": "D_fx",
                   "random": "D_en", "shuffled": "D_en"}[cond]
            m = maps["rot" if cond.startswith("rot") else cond]
            mu = maps["muA_fx"] if cond == "rot_fx_recenter" else None
            return apply(m, K[src][yi, lA], mu)

        def build_maps(lA, lB, controls=False):
            A, B = K["D_en"][ti, lA], K["R_en"][ti, lB]
            m = {"rot": fit(A, B), "muA_fx": K["D_fx"][ti, lA].mean(0)}
            if controls:
                m.update(shuffled=fit(A, B, nrng, shuffle=True), random=random_map(A, B, nrng))
            return m

        # ---- 3. pick swap layers on VALIDATION, English condition only
        vp = [x["prompt"] for x, _ in val]
        vpfe = torch.tensor([x["pfe_R"] for x, _ in val])
        vtg = [first_ids(y["answers"]) for _, y in val]
        grid = {}

        def score(cells, conds):
            for lA, lB in cells:
                if not (1 <= lA < LD and 1 <= lB < LR) or all((c, lA, lB) in grid for c in conds):
                    continue
                maps = build_maps(lA, lB)
                for cond in conds:
                    v = torch.tensor(vecs_for(val, cond, lA, lB, maps))
                    grid[(cond, lA, lB)] = float(first_token_hits(tokR, modR, vp, vpfe, lB, v, vtg).mean())

        score([(a, b) for a in gridD for b in gridR], ("rot", "rot_fx"))  # coarse, step 2
        argbest = lambda c: max((k[1:] for k in grid if k[0] == c), key=lambda x: grid[(c,) + x])
        for cond in ("rot", "rot_fx"):  # refine +-1 around each condition's best coarse cell
            a0, b0 = argbest(cond)
            score([(a0 + i, b0 + j) for i in (-1, 0, 1) for j in (-1, 0, 1)], (cond,))
        best, best_fx = argbest("rot"), argbest("rot_fx")
        print(f"seed {seed}: train subj {len(ti)} val {len(val)} test {len(test)}  "
              f"best EN layers {best} val {grid[('rot',)+best]:.3f} | best FX layers {best_fx} "
              f"val {grid[('rot_fx',)+best_fx]:.3f}  [{time.time()-t0:.0f}s]", flush=True)

        # ---- 4. TEST: full greedy generation
        tp = [x["prompt"] for x, _ in test]
        tpfe = torch.tensor([x["pfe_R"] for x, _ in test])
        res = {}
        conds = ["self", "rot", "rot_fx", "rot_mix", "rot_fx_recenter", "self_fx", "random", "shuffled", "mean"]
        for lay_name, (lA, lB) in (("en_selected", best), ("fx_selected", best_fx)):
            maps = build_maps(lA, lB, controls=True)
            for cond in (conds if lay_name == "en_selected" else ["self", "rot", "rot_fx", "rot_fx_recenter"]):
                v = torch.tensor(vecs_for(test, cond, lA, lB, maps))
                gen = generate(tokR, modR, tp, hook_fn=lambda sl: (lB, v[sl], tpfe[sl]))
                hits = [match(g, y["answers"], y["rel"] == "treats") for g, (_, y) in zip(gen, test)]
                res[f"{lay_name}/{cond}"] = {"acc": float(np.mean(hits)), "hits": int(sum(hits)), "n": len(hits),
                                             "per": [{"x": x["en"], "y": y["en"], "y_fx": y["fx"], "rel": x["rel"],
                                                      "gen": g, "hit": h, "y_recall_D_fx": y.get("recall_D_fx")}
                                                     for g, (x, y), h in zip(gen, test, hits)]}
        all_runs.append({"seed": seed, "layers_en": best, "layers_fx": best_fx,
                         "LD": LD, "LR": LR, "n_train_subj": len(ti), "n_val": len(val),
                         "grid": {f"{c}|{a}|{b}": g for (c, a, b), g in grid.items()}, "res": res})
        print("  " + "  ".join(f"{k.split('/')[1] if k.startswith('en') else 'FX-sel:'+k.split('/')[1]}="
                               f"{r['acc']:.3f}" for k, r in res.items()), flush=True)

        json.dump(all_runs, open(out_dir / "partial_runs.json", "w"), ensure_ascii=False)

    meta = {"lang": L, "donor": args.donor, "recipient": args.recipient, "n_facts": len(facts), "n_known_both": len(known),
            "donor_known": sum(f["recall_D"] for f in facts), "recipient_known": sum(f["recall_R"] for f in facts),
            "donor_capital_fx": [sum(f.get("recall_D_fx", False) for f in capf), len(capf)],
            "runtime_s": time.time() - t0}
    json.dump({"meta": meta, "runs": all_runs, "facts": facts}, open(out_dir / "results.json", "w"),
              ensure_ascii=False, indent=1)
    print("done", meta, flush=True)


if __name__ == "__main__":
    main()
