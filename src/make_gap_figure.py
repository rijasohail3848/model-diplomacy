"""Headline figure for the knowledge-gap test: figures/gap_test.png (reads results/gap_test*/results.json)."""
import json, pathlib

import matplotlib.pyplot as plt
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
RUNS = [("SmolLM2-1.7B", "gap_test"), ("OLMo-2-1B", "gap_test__OLMo-2-0425-1B")]
CONDS = [("rot", "Donor's key (rotated)"), ("self", "Recipient's own key"), ("random", "Random rotation")]
COL = {"rot": "#257de0", "self": "#9db9d9", "random": "#d0d0d0"}

fig, ax = plt.subplots(figsize=(7.2, 4.2))
w = .26
for i, (label, d) in enumerate(RUNS):
    R = json.load(open(ROOT / "results" / d / "results.json"))
    n_facts = R["meta"]["n_gap"]
    for j, (c, name) in enumerate(CONDS):
        h = sum(r["res"][f"gap/{c}"]["hits"] for r in R["runs"]); n = sum(r["res"][f"gap/{c}"]["n"] for r in R["runs"])
        x = i + (j - 1) * w
        ax.bar(x, 100 * h / n, w * .92, color=COL[c], label=name if i == 0 else None)
        ax.text(x, 100 * h / n + 1.2, f"{100*h/n:.0f}%", ha="center", fontsize=10,
                fontweight="bold" if c == "rot" else "normal")
    RUNS[i] = (f"→ {label}\n({n_facts} cities it gets wrong)", d)
ax.set_xticks(range(len(RUNS)), [r[0] for r in RUNS], fontsize=10)
ax.set_ylabel("Recipient names the right country (%)")
ax.set_ylim(0, 70)
ax.set_title("A donor model's key fixes facts the recipient gets wrong", loc="left", fontsize=12)
ax.legend(frameon=False, fontsize=9, loc="upper right")
for s in ("top", "right"): ax.spines[s].set_visible(False)
fig.text(.01, .01, "Donor: Qwen2.5-1.5B. Rotation fit on English facts both models know. City → country, 3 seeds pooled.",
         fontsize=7.5, color="#555")
fig.tight_layout(rect=(0, .04, 1, 1))
fig.savefig(ROOT / "figures" / "gap_test.png", dpi=200)
print("saved figures/gap_test.png")
