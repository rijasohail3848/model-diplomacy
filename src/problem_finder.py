"""Is the transfer ratio a useful problem-finder? (same donor/recipient pair, 5 languages)

Question: does foreign-key transfer flag facts the donor gets WRONG in that language,
beyond what a simple 3-shot recall check already tells us?

Two probes of the donor's own knowledge, both capitals, both in the foreign language:
  3-shot  : donor_recall_3shot.json   (the cheap check we compare against)
  0-shot  : recall_D_fx in results.json (a different prompt; this is the "error" target)
An error the 3-shot check misses = 3-shot right, 0-shot wrong.

Transfer signal per capital subject y: among test swaps where the ENGLISH key moved y's fact
(rot hit), the share where the FOREIGN key also moved it (rot_fx hit). Pooled over seeds.

Tests:
  A. Language level: kept share (rot_fx / rot accuracy) vs 3-shot recall rate.
  B. Fact level: among facts the 3-shot check passes, does a low transfer signal predict a
     0-shot error? AUC with bootstrap 95% CI (0.5 = no information).
For German/French, names spelled the same as English are reported separately.

Usage: python src/problem_finder.py   -> results/problem_finder.md, figures/problem_finder.png
"""
import json, pathlib
from collections import defaultdict

import numpy as np
import matplotlib.pyplot as plt

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAIR = "Qwen2.5-1.5B__to__SmolLM2-1.7B"
LANGS = {"ar": "Arabic", "zh": "Chinese", "ja": "Japanese", "de": "German", "fr": "French"}
rng = np.random.default_rng(0)
# French 0-shot prompt fails as a probe: the donor continues "la ville la plus peuplée..." instead of
# naming a capital (2/178), so 0-shot "errors" there are prompt failures, not knowledge gaps.
EXCLUDE_B = {"fr": "0-shot French prompt does not elicit a capital name (2/178), so the error target is invalid"}


def auc(score, label):
    """P(score of a positive > score of a negative), ties count half. Positive = error."""
    pos, neg = score[label == 1], score[label == 0]
    if len(pos) == 0 or len(neg) == 0:
        return np.nan
    return ((pos[:, None] > neg[None]).mean() + .5 * (pos[:, None] == neg[None]).mean())


def auc_ci(score, label, n=2000):
    a = auc(score, label)
    bs = []
    for _ in range(n):
        i = rng.integers(0, len(score), len(score))
        b = auc(score[i], label[i])
        if not np.isnan(b): bs.append(b)
    return a, np.percentile(bs, [2.5, 97.5]) if bs else (np.nan, np.nan)


rows, lang_rows = [], []
for L, name in LANGS.items():
    d = ROOT / "results" / f"{L}__{PAIR}"
    if not (d / "results.json").exists() or not (d / "donor_recall_3shot.json").exists():
        print("missing", L); continue
    R = json.load(open(d / "results.json"))
    shot3 = json.load(open(d / "donor_recall_3shot.json"))
    caps = {f["en"]: f for f in R["facts"] if f["rel"] == "capital" and f.get("answer_fx")}
    # pooled accuracies (all relations) for the language-level view
    acc = {c: (sum(r["res"][f"en_selected/{c}"]["hits"] for r in R["runs"]),
               sum(r["res"][f"en_selected/{c}"]["n"] for r in R["runs"])) for c in ("rot", "rot_fx", "self_fx")}
    # per-subject transfer signal, capitals only
    en_hit, both = defaultdict(int), defaultdict(int)
    for r in R["runs"]:
        en = r["res"]["en_selected/rot"]["per"]
        fx = r["res"]["en_selected/rot_fx"]["per"]
        for e, f in zip(en, fx):
            assert e["y"] == f["y"] and e["x"] == f["x"]
            if e["rel"] != "capital" or not e["hit"]: continue
            en_hit[e["y"]] += 1
            both[e["y"]] += f["hit"]
    n3 = [v["ok"] for v in shot3.values()]
    lang_rows.append({"lang": L, "name": name, "rot": acc["rot"], "rot_fx": acc["rot_fx"], "self_fx": acc["self_fx"],
                      "shot3": (sum(n3), len(n3)),
                      "shot0": (sum(f.get("recall_D_fx", False) for f in caps.values()), len(caps))})
    for y, k in en_hit.items():
        f = caps.get(y)
        s3 = shot3.get(f["subj_id"]) if f else None
        if f is None or s3 is None or f.get("recall_D_fx") is None: continue
        rows.append({"lang": L, "y": y, "transfer": both[y] / k, "n_swaps": k, "shot3": s3["ok"],
                     "shot0": f["recall_D_fx"], "same_name": f["en"].lower() == f["fx"].lower()})

pct = lambda h_n: 100 * h_n[0] / h_n[1] if h_n[1] else float("nan")
out = ["# Problem-finder test: does foreign-key transfer catch errors a 3-shot check misses?", "",
       f"Pair: {PAIR.replace('__to__', ' → ')}. Rotation fit on English only. 3 seeds pooled.", "",
       "## A. Language level", "",
       "| Language | 3-shot capital recall | 0-shot capital recall | English key | Foreign key | Kept share | Recipient reads foreign name |",
       "|---|---|---|---|---|---|---|"]
for r in lang_rows:
    out.append(f"| {r['name']} | {r['shot3'][0]}/{r['shot3'][1]} = {pct(r['shot3']):.0f}% | "
               f"{r['shot0'][0]}/{r['shot0'][1]} = {pct(r['shot0']):.0f}% | {pct(r['rot']):.1f}% | {pct(r['rot_fx']):.1f}% | "
               f"{pct(r['rot_fx']) / pct(r['rot']) * 100:.0f}% | {pct(r['self_fx']):.1f}% |")
if len(lang_rows) >= 3:
    x = np.array([pct(r["shot3"]) for r in lang_rows]); y = np.array([pct(r["rot_fx"]) / pct(r["rot"]) for r in lang_rows])
    rho = np.corrcoef(np.argsort(np.argsort(x)), np.argsort(np.argsort(y)))[0, 1]
    out += ["", f"Spearman rank correlation, 3-shot recall vs kept share, across {len(lang_rows)} languages: "
            f"{rho:.2f} (n={len(lang_rows)}, descriptive only)."]

out += ["", "## B. Fact level (capitals)", "",
        "Error = donor gets the capital wrong with a 0-shot prompt in that language.",
        "Transfer signal = share of swaps where the foreign key worked, among swaps where the English key worked.",
        "AUC = how well a LOW transfer signal ranks errors above non-errors (0.5 = no information).", "",
        *[f"Excluded from part B: {LANGS[lg]}: {why}." for lg, why in EXCLUDE_B.items()], "",
        "| Subset | Facts | 0-shot errors | Error rate if transfer ≥ 0.5 | Error rate if transfer < 0.5 | AUC (95% CI) |",
        "|---|---|---|---|---|---|"]


def line(label, sub):
    if len(sub) < 10:
        out.append(f"| {label} | {len(sub)} | – | – | – | too few |"); return None
    t = np.array([r["transfer"] for r in sub]); e = np.array([0 if r["shot0"] else 1 for r in sub])
    hi, lo = e[t >= .5], e[t < .5]
    a, ci = auc_ci(-t, e) if min(e.sum(), len(e) - e.sum()) >= 5 else (np.nan, None)  # need 5+ of each class
    rate = lambda v: f"{v.sum()}/{len(v)} = {100 * v.mean():.0f}%" if len(v) else "–"
    out.append(f"| {label} | {len(sub)} | {e.sum()} | {rate(hi)} | {rate(lo)} | "
               + (f"{a:.2f} ({ci[0]:.2f}–{ci[1]:.2f}) |" if not np.isnan(a) else "n/a (under 5 of one class) |"))
    return a, ci


rows_all = rows
rows = [r for r in rows if r["lang"] not in EXCLUDE_B]
pass3 = [r for r in rows if r["shot3"]]
res_main = line("**All languages, 3-shot passes**", pass3)
line("All languages, 3-shot passes, names differ from English", [r for r in pass3 if not r["same_name"]])
line("All languages, 3-shot fails", [r for r in rows if not r["shot3"]])
line("All languages, all facts (no 3-shot filter)", rows)
for L, name in LANGS.items():
    if L not in EXCLUDE_B: line(f"{name}, 3-shot passes", [r for r in pass3 if r["lang"] == L])
for L in ("de",):
    line(f"{LANGS[L]}, 3-shot passes, same spelling as English", [r for r in pass3 if r["lang"] == L and r["same_name"]])

(ROOT / "results" / "problem_finder.md").write_text("\n".join(out) + "\n")
json.dump(rows_all, open(ROOT / "results" / "problem_finder_rows.json", "w"), ensure_ascii=False, indent=1)
print("\n".join(out))

# figure: kept share vs 3-shot recall, one dot per language
if lang_rows:
    plt.rcParams["font.family"] = ["DejaVu Sans"]
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    for r in lang_rows:
        xx, yy = pct(r["shot3"]), pct(r["rot_fx"]) / pct(r["rot"]) * 100
        same = r["lang"] in ("de", "fr")  # about half the names are spelled as in English
        ax.scatter(xx, yy, s=70, zorder=3, color="white" if same else "#257de0", edgecolors="#257de0", linewidths=1.6)
        ax.annotate(r["name"] + (" *" if same else ""), (xx, yy), textcoords="offset points",
                    xytext=(7, -12) if r["lang"] == "ar" else (7, 4), fontsize=10)
    ax.set_xlabel("Donor names the capital in that language (3-shot, %)")
    ax.set_ylabel("Foreign key's transfer as % of English key's")
    ax.set_title("Does transfer track how well the donor knows the language?", fontsize=11, loc="left")
    for s in ("top", "right"): ax.spines[s].set_visible(False)
    fig.text(.01, .01, "* hollow: about half the names are spelled as in English, so the recipient can partly read them itself.",
             fontsize=7.5, color="#555")
    ax.grid(alpha=.25)
    fig.tight_layout(rect=(0, .04, 1, 1))
    fig.savefig(ROOT / "figures" / "problem_finder.png", dpi=200)
