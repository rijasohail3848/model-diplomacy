"""Figure for the knowledge-gap result across three domains (numbers from results/*.md).
-> figures/gap_domains.png"""
import matplotlib.pyplot as plt, numpy as np
dom = ["Cities\n(SmolLM2)", "Cities\n(OLMo-2)", "Drugs\n(55 real gaps)", "Companies\n(347 gaps)"]
donor = [56.3, 47.8, 33.9, 25.1]; own = [16.2, 8.2, 12.1, 7.8]; rnd = [0.9, 0.5, 5.5, 0.8]
x = np.arange(len(dom)); w = .27
fig, ax = plt.subplots(figsize=(8, 4.2), dpi=200)
for i, (v, lab, c) in enumerate(((donor, "Donor model's key", "#2a6fdb"), (own, "Recipient's own key", "#9aa5b1"),
                                  (rnd, "Random control", "#d8dde3"))):
    b = ax.bar(x + (i - 1) * w, v, w, label=lab, color=c)
    ax.bar_label(b, fmt="%.0f%%", fontsize=8, padding=2)
ax.set_xticks(x, dom, fontsize=9); ax.set_ylabel("Facts answered correctly (%)"); ax.set_ylim(0, 65)
ax.set_title("Facts a small model gets wrong, fixed by another model's key (no training)", fontsize=10)
ax.spines[["top", "right"]].set_visible(False); ax.legend(frameon=False, fontsize=8)
fig.tight_layout(); fig.savefig("figures/gap_domains.png")

# dark version for the carousel
plt.rcParams.update({"text.color": "#e6e8eb", "axes.labelcolor": "#e6e8eb", "xtick.color": "#c9ced6", "ytick.color": "#c9ced6"})
fig, ax = plt.subplots(figsize=(8, 5), dpi=220, facecolor="#11141a")
ax.set_facecolor("#11141a")
for i, (v, lab, c) in enumerate(((donor, "Donor model's key", "#4f9cff"), (own, "Recipient's own key", "#7d8794"),
                                  (rnd, "Random control", "#3a404a"))):
    b = ax.bar(x + (i - 1) * w, v, w, label=lab, color=c)
    ax.bar_label(b, fmt="%.0f%%", fontsize=9, padding=2, color="#e6e8eb")
ax.set_xticks(x, dom, fontsize=10); ax.set_ylabel("Wrong answers fixed (%)"); ax.set_ylim(0, 65)
for s in ("top", "right"): ax.spines[s].set_visible(False)
for s in ("left", "bottom"): ax.spines[s].set_color("#4a505a")
ax.legend(frameon=False, fontsize=9)
fig.tight_layout(); fig.savefig("figures/gap_domains_dark.png", facecolor=fig.get_facecolor())
