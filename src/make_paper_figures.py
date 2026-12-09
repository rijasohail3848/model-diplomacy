"""Figures for the write-up (paper/). One style: white surface, one accent blue for the donor key,
neutral greys for baselines, every bar direct-labelled. Numbers are copied from results/*.md
(gap_test*.md, med_gap_checks.md, company_gap.md, problem_finder.md, comparison.md, drugs_summary.md).
-> paper/fig_*.svg"""
import pathlib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import matplotlib.patheffects as pe
HALO = [pe.withStroke(linewidth=2.6, foreground="white")]

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "paper"; OUT.mkdir(exist_ok=True)
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
GREY, LIGHT, INK, INK2, GRID = "#8f98a3", "#d3d8de", "#191919", "#5c6670", "#e9ecef"
plt.rcParams.update({"font.family": "Helvetica Neue", "font.size": 9.5, "text.color": INK, "axes.labelcolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.edgecolor": "#c4cad1", "svg.fonttype": "none",
                     "axes.spines.top": False, "axes.spines.right": False, "axes.titleweight": "bold"})


def save(fig, name):
    fig.savefig(OUT / name, bbox_inches="tight", pad_inches=0.05)
    fig.savefig(ROOT / "figures" / name.replace(".svg", ".png"), dpi=200, bbox_inches="tight",
                pad_inches=0.08, facecolor="white"); plt.close(fig)


def bars(ax, x, vals, w, color, label, err=None, fmt="{:.0f}%"):
    yerr = None if err is None else np.array([[v - lo for v, (lo, hi) in zip(vals, err)], [hi - v for v, (lo, hi) in zip(vals, err)]])
    b = ax.bar(x, vals, w * 0.92, color=color, label=label, yerr=yerr, error_kw=dict(ecolor=INK2, lw=0.8, capsize=2))
    for xi, v, e in zip(x, vals, err or [None] * len(vals)):
        ax.text(xi, (e[1] if e else v) + 1.2, fmt.format(v), ha="center", va="bottom", fontsize=8.5, color=INK)
    return b


# ---- Fig 2: knowledge gaps across domains (95% Wilson CIs)
dom = ["Cities\n→ SmolLM2", "Cities\n→ OLMo-2", "Drugs\n(55 real gaps)", "Companies\n(347 gaps)"]
donor = [56.3, 47.8, 33.9, 25.1]; donor_ci = [(49.7, 62.7), (43.1, 52.6), (27, 41), (22.5, 27.8)]
own = [16.2, 8.2, 12.1, 7.8]; own_ci = [(11.9, 21.6), (5.9, 11.3), (8, 18), (6.3, 9.6)]
rnd = [0.9, 0.5, 5.5, 0.8]
fig, ax = plt.subplots(figsize=(6.2, 2.2))
x = np.arange(4); w = 0.28
bars(ax, x - w, donor, w, BLUE, "Donor model's key, rotated", donor_ci)
bars(ax, x, own, w, GREY, "Recipient's own key", own_ci)
bars(ax, x + w, rnd, w, LIGHT, "Random rotation")
ax.set_xticks(x, dom); ax.set_ylim(0, 72); ax.set_ylabel("Correct answers (%)")
ax.yaxis.grid(True, color=GRID, lw=0.6); ax.set_axisbelow(True); ax.tick_params(axis="x", length=0)
ax.legend(frameon=False, fontsize=8.5, loc="upper right")
save(fig, "fig_gaps.svg")

# ---- Fig 3: languages (dot plot), Qwen2.5-1.5B -> SmolLM2-1.7B, English-only rotation
langs = ["Japanese", "Arabic", "Chinese", "German*", "French*"]
reads = [9.5, 7.5, 12.4, 56.2, 58.4]; fx = [40.2, 42.7, 53.1, 54.4, 57.2]; en = [69.8, 73.8, 74.0, 71.6, 72.0]
fig, ax = plt.subplots(figsize=(6.2, 2.8))
y = np.arange(len(langs))[::-1]
for yi, a, b in zip(y, reads, fx):
    ax.plot([a, b], [yi, yi], color=LIGHT, lw=3, zorder=1, solid_capstyle="round")
ax.scatter(reads, y, s=55, color=ORANGE, zorder=3, label="Recipient reads the foreign name itself", edgecolor="white", lw=1.5)
ax.scatter(fx, y, s=70, color=BLUE, zorder=3, label="Donor's key from the foreign name", edgecolor="white", lw=1.5)
ax.scatter(en, y, s=55, color="white", zorder=3, label="Donor's key from the English name", edgecolor=GREY, lw=1.8)
for yi, a, b, c in zip(y, reads, fx, en):
    ax.text(b, yi + 0.28, f"{b:.0f}%", ha="center", fontsize=8, color=INK)
    if abs(a - b) < 8:  # German/French: dots overlap, so one combined label to the left
        ax.texts[-1].remove()
        ax.text(min(a, b) - 2.5, yi, f"key {b:.0f}% · reads {a:.0f}%", ha="right", va="center", fontsize=7.8, color=INK2)
    else:
        ax.text(a, yi + 0.28, f"{a:.0f}%", ha="center", fontsize=8, color=INK2)
    ax.text(c + 2.2, yi, f"{c:.0f}%", va="center", fontsize=8, color=INK2)
ax.set_yticks(y, langs); ax.set_xlim(0, 85); ax.set_xlabel("Correct answers (%), ~1,000 test swaps per language")
ax.set_ylim(-0.8, len(langs) - 0.2)
ax.xaxis.grid(True, color=GRID, lw=0.6); ax.set_axisbelow(True); ax.tick_params(axis="y", length=0)
ax.spines["left"].set_visible(False)
ax.legend(frameon=False, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.28), ncol=3, handletextpad=0.2, columnspacing=1)
save(fig, "fig_languages.svg")

# ---- Fig 4: fluency split (kept share of the English key's transfer)
runs = ["Arabic → SmolLM2", "Chinese → SmolLM2", "Chinese → OLMo-2"]
can = [90, 86, 102]; cant = [50, 51, 45]
fig, ax = plt.subplots(figsize=(6.2, 2.5))
x = np.arange(3); w = 0.34
bars(ax, x - w / 2, can, w, BLUE, "Donor can name the capital in that language")
bars(ax, x + w / 2, cant, w, LIGHT, "Donor can't")
ax.axhline(100, color=INK2, lw=0.8, ls=(0, (3, 3)))
ax.text(2.62, 101.5, "as good as English", fontsize=7.5, color=INK2, ha="right", va="bottom")
ax.set_xticks(x, runs); ax.set_ylim(0, 122); ax.set_ylabel("Foreign key as % of\nEnglish key")
ax.tick_params(axis="x", length=0); ax.legend(frameon=False, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.14), ncol=2)
save(fig, "fig_fluency.svg")

# ---- Fig 5: drug names in another language: key vs translate-then-ask
fig, ax = plt.subplots(figsize=(6.2, 2.6))
x = np.arange(2); w = 0.26
bars(ax, x - w, [1.1, 3.4], w, LIGHT, "Recipient reads the name itself")
bars(ax, x, [44.2, 4.5], w, BLUE, "Donor's key from the foreign name")
bars(ax, x + w, [71.1, 44.1], w, AQUA, "Donor translates, then recipient answers")
ax.set_xticks(x, ["Chinese drug names\n(201 drugs, 805 swaps)", "Japanese drug names\n(224 drugs, 885 swaps)"])
ax.set_ylim(0, 85); ax.set_ylabel("Correct use named (%)"); ax.tick_params(axis="x", length=0)
ax.yaxis.grid(True, color=GRID, lw=0.6); ax.set_axisbelow(True)
ax.legend(frameon=False, fontsize=8, loc="upper right")
save(fig, "fig_drugs_translate.svg")
print("wrote", sorted(p.name for p in OUT.glob("fig_*.svg")))

# ---- Fig: the two maps line up (from results/mechanism_pca.npz, written by src/mechanism.py)
M = np.load(ROOT / "results" / "mechanism_pca.npz")
R2, D2, contc, ctyc, names, trainm = M["R"], M["D"], M["cont"], M["cty"], M["name"], M["train"]
CC = {"South America": BLUE, "Africa": ORANGE, "Europe": AQUA}
fig, axs = plt.subplots(1, 2, figsize=(6.4, 3.0), gridspec_kw=dict(wspace=0.08))
for ax in axs:
    ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values(): s.set_visible(False)
ax = axs[0]
other = ~np.isin(contc, list(CC))
ax.scatter(R2[other, 0], R2[other, 1], s=5, color=LIGHT, lw=0, label="Other continents")
for c, col in CC.items():
    k = contc == c
    ax.scatter(R2[k, 0], R2[k, 1], s=6, color=col, lw=0, alpha=.85, label=c)
held = ~trainm
for c, col in CC.items():
    k = (contc == c) & held
    ax.scatter(D2[k, 0], D2[k, 1], s=16, facecolor="none", edgecolor=col, lw=0.7)
ax.set_title("SmolLM2's city keys (dots), with Qwen's\nrotated keys for unseen cities (rings)", fontsize=8.5, color=INK, loc="left")
ax.legend(frameon=False, fontsize=7, loc="upper center", bbox_to_anchor=(0.5, 0.0), ncol=4, markerscale=2, handletextpad=0.05, columnspacing=0.6)
# zoom: Carora
ax = axs[1]
own, don = M["m_own"], M["m_donor"]
sa = contc == "South America"; ven = ctyc == "Venezuela"
ax.scatter(R2[other, 0], R2[other, 1], s=5, color=LIGHT, lw=0)
for c, col in CC.items():
    k = contc == c; ax.scatter(R2[k, 0], R2[k, 1], s=6, color=col, lw=0, alpha=.35)
ax.scatter(R2[ven, 0], R2[ven, 1], s=26, color=BLUE, edgecolor=INK, lw=0.6, zorder=3, label="Venezuelan cities")
ax.scatter(*own, s=90, marker="X", color="#ec4647", edgecolor="white", lw=0.8, zorder=4)
ax.scatter(*don, s=170, marker="*", color=BLUE, edgecolor=INK, lw=0.6, zorder=4)
ax.annotate("", xy=don, xytext=own, arrowprops=dict(arrowstyle="-|>", color=INK2, lw=1.1, shrinkA=6, shrinkB=8), zorder=3)
ax.annotate("SmolLM2's own key\n(it says \"Canada\")", own, xytext=(-10, 4), textcoords="offset points", fontsize=7.5, color="#c53b3b", ha="right", path_effects=HALO, weight="bold")
ax.annotate("Qwen's rotated key\n(it says \"Venezuela\")", don, xytext=(-12, -22), textcoords="offset points", fontsize=7.5, color=BLUE, ha="right", path_effects=HALO, weight="bold")
pts = np.vstack([R2[ven], own[None], don[None]])
lo, hi = pts.min(0), pts.max(0); pad = (hi - lo) * 0.45 + 0.1
ax.set_xlim(lo[0] - pad[0], hi[0] + pad[0] * 1.6); ax.set_ylim(lo[1] - pad[1], hi[1] + pad[1])
ax.set_title("Zoom: Carora, Venezuela", fontsize=8.5, color=INK, loc="left")
ax.legend(frameon=False, fontsize=7, loc="upper center", bbox_to_anchor=(0.5, 0.0), handletextpad=0.1)
save(fig, "fig_maps.svg")
fig.savefig(OUT / "fig_maps_preview.png", dpi=160, bbox_inches="tight")

# ---- Fig: where the shared map lives (validation grid, English keys, zh run Qwen -> SmolLM2, 3 seeds averaged)
import json
from matplotlib.colors import LinearSegmentedColormap
RR = json.load(open(ROOT / "results" / "zh__Qwen2.5-1.5B__to__SmolLM2-1.7B" / "results.json"))
LDs, LRs = list(range(2, 21, 2)), list(range(2, 17, 2))
H = np.array([[np.mean([r["grid"][f"rot|{a}|{b}"] for r in RR["runs"]]) for a in LDs] for b in LRs]) * 100
cmap = LinearSegmentedColormap.from_list("blues", ["#f4f8fd", "#a9cdf5", "#257de0", "#0b3f80"])
fig, ax = plt.subplots(figsize=(6.0, 3.0))
im = ax.imshow(H, origin="lower", cmap=cmap, vmin=0, vmax=max(80, H.max()), aspect="auto")
for i in range(len(LRs)):
    for j in range(len(LDs)):
        ax.text(j, i, f"{H[i, j]:.0f}", ha="center", va="center", fontsize=6.8, color="white" if H[i, j] > 45 else INK2)
ax.set_xticks(range(len(LDs)), [f"{a}" for a in LDs]); ax.set_yticks(range(len(LRs)), [f"{b}" for b in LRs])
ax.set_xlabel("Donor layer read from (Qwen2.5-1.5B, 28 layers)"); ax.set_ylabel("Recipient layer\nswapped into (SmolLM2, 24)")
for s in ax.spines.values(): s.set_visible(False)
ax.tick_params(length=0)
cb = fig.colorbar(im, ax=ax, fraction=0.035, pad=0.02); cb.outline.set_visible(False); cb.ax.tick_params(labelsize=7, length=0)
cb.set_label("Correct (%)", fontsize=7.5, color=INK2)
save(fig, "fig_layers.svg")

# ---- Fig: the dial (results/dial.json from src/dial.py)
DL = json.load(open(ROOT / "results" / "dial.json"))
al = np.array(DL["alphas"]); acc = np.array(DL["acc"]) * 100
fig, ax = plt.subplots(figsize=(6.0, 2.4))
ax.fill_between(al, acc, color=BLUE, alpha=.08, lw=0)
ax.plot(al, acc, color=BLUE, lw=2, marker="o", ms=4.5, mfc="white", mew=1.6)
for a, v in zip(al, acc):
    if a in (0.0, 0.3, 0.7, 1.0):
        ax.text(a, v + 4, f"{v:.0f}%", ha="center", fontsize=8, color=INK)
ax.set_xticks([0, .2, .4, .6, .8, 1], ["0\nown key", "0.2", "0.4", "0.6", "0.8", "1\ndonor key"])
ax.set_ylim(0, 80); ax.set_xlim(-0.03, 1.03); ax.set_ylabel("Right country (%)")
ax.set_xlabel("Share of the donor's key in the blend", labelpad=2)
ax.yaxis.grid(True, color=GRID, lw=0.6); ax.set_axisbelow(True)
save(fig, "fig_dial.svg")
