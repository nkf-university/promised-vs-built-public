"""Figure: agreement of each prompt version and setting with coder 1 on the development split
(Cohen's kappa on the checkable label, input: title and summary), by model. Static figure for print."""
import json
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
T = json.load(open("data/derived/text_eval.json"))
COL = {"claude-haiku-5-5": "#257de0", "claude-haiku-4-5-20251001": "#f47230", "claude-sonnet-5-5": "#00b894"}
NAME = {"claude-haiku-5-5": "Haiku 5.5", "claude-haiku-4-5-20251001": "Haiku 4.5", "claude-sonnet-5-5": "Sonnet 5.5"}
MARK = {"claude-haiku-5-5": "o", "claude-haiku-4-5-20251001": "s", "claude-sonnet-5-5": "D"}
INK, MUTED, GRID = "#191919", "#666666", "#e3e3e3"
cfg = {(c["model"], c["prompt"], c["variant"]): c["checkable"]["kappa"] for c in T["dev_configs"] if c["input"] == "TS"}
xs = [("v1", "P", "v1"), ("v2", "P", "v2"), ("v3", "P", "v3"), ("v4", "P", "v4"), ("v5", "P", "v5"), ("v6", "P", "v6"), ("v3", "S", "schema"), ("v3", "R", "reason."), ("v3", "V", "vote")]
fig, ax = plt.subplots(figsize=(3.45, 2.35))
hh = T["A_vs_B"]["dev"]["checkable"]["kappa"]
ax.axhline(hh, color=MUTED, lw=0.9, ls=(0, (4, 3)), zorder=1)
ax.text(8.45, hh - 0.035, f"two coders: {hh:.2f}", ha="right", va="top", fontsize=6.5, color=MUTED)
ax.axvline(5.5, color=GRID, lw=0.8, zorder=0)
off = {"claude-haiku-5-5": -0.2, "claude-haiku-4-5-20251001": 0.0, "claude-sonnet-5-5": 0.2}
for m in COL:
    px = [i + off[m] for i, (p, v, _) in enumerate(xs) if (m, p, v) in cfg]; py = [cfg[(m, p, v)] for (p, v, _) in xs if (m, p, v) in cfg]
    ax.scatter(px, py, s=26, color=COL[m], marker=MARK[m], edgecolor="white", linewidth=0.7, zorder=3, label=NAME[m])
ax.set_xticks(range(len(xs))); ax.set_xticklabels([l for _, _, l in xs], fontsize=6.5, color=INK)
ax.set_ylim(0, 1); ax.set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1.0]); ax.tick_params(axis="y", labelsize=6.5, colors=MUTED, length=0); ax.tick_params(axis="x", length=0)
ax.set_ylabel("Cohen's κ, checkable label", fontsize=7, color=MUTED)
ax.yaxis.grid(True, color=GRID, lw=0.6); ax.set_axisbelow(True)
for sp in ("top", "right", "left"): ax.spines[sp].set_visible(False)
ax.spines["bottom"].set_color(GRID)
ax.text(2.5, 1.03, "prompt versions", ha="center", fontsize=6.5, color=MUTED); ax.text(7, 1.03, "settings of v3", ha="center", fontsize=6.5, color=MUTED)
leg = ax.legend(loc="lower right", bbox_to_anchor=(1.0, 0.0), fontsize=6.5, frameon=True, framealpha=1, edgecolor=GRID, handletextpad=0.2, borderpad=0.4, labelspacing=0.3)
for t in leg.get_texts(): t.set_color(INK)
fig.subplots_adjust(left=0.13, right=0.99, top=0.9, bottom=0.17)
fig.savefig("figures/prompts.pdf"); fig.savefig("figures/prompts.png", dpi=220); print("ok")
