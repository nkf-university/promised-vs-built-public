"""Figure: agreement with people, by step (Cohen's kappa with 95% bootstrap intervals).
Orange diamond = a second annotator or reviewer; blue dot = a model. Static figure for print."""
import json
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
T = json.load(open("data/derived/text_eval.json")); C = json.load(open("data/derived/control_human_eval.json")); R = json.load(open("data/derived/project_review_eval.json"))
BLUE, ORANGE, INK, MUTED, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e3e3e3"
def t(d): return (d["kappa"], d["lo"], d["hi"])
def c(k): a = C["methods"][k]["all"]; return (a["kappa"], a["kappa_ci"][0], a["kappa_ci"][1])
panels = [
 ("(a) Text step: checkable from above?",
  [("Second sheet", t(T["A_vs_B"]["all"]["checkable"]), "h"), ("Frozen (Sonnet 5.5)", t(T["frozen_vs_B_all"]["checkable"]), "m"), ("Production (Haiku 5.5)", t(T["production_vs_B_all"]["checkable"]), "m")]),
 ("(b) Image step, ordinary sites: built?",
  [(f"Second labeller (n={C['human_human_usable']['n']})", (C["human_human_usable"]["kappa"], *C["human_human_usable"]["ci"]), "h"), ("Sonnet 5.5, p1c", c("claude-sonnet-5-5|p1c")), ("Sonnet 5.5, p1", c("claude-sonnet-5-5|p1")),
   ("Opus 5.5, p3", c("claude-opus-5-5|p3")), ("Haiku 5.5, p3", c("claude-haiku-5-5|p3")), ("Sentinel-2 index", c("sentinel2|delta"))]),
 ("(c) Image step, funded sites: new construction?",
  [(f"R1 vs. R2 (n={R['reviewers_change_agreement']['n']})", (R["reviewers_change_agreement"]["kappa"], *R["reviewers_change_agreement"]["ci"]), "h"),
   (f"Sonnet p1 vs. R1 (n={R['detectors']['claude-sonnet-5-5|p1']['R1']['n']})", (R["detectors"]["claude-sonnet-5-5|p1"]["R1"]["kappa"], *R["detectors"]["claude-sonnet-5-5|p1"]["R1"]["kappa_ci"]), "m"),
   (f"Sonnet p1 vs. R2 (n={R['detectors']['claude-sonnet-5-5|p1']['R2']['n']})", (R["detectors"]["claude-sonnet-5-5|p1"]["R2"]["kappa"], *R["detectors"]["claude-sonnet-5-5|p1"]["R2"]["kappa_ci"]), "m")])]
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7.5})
hs = [len(p[1]) for p in panels]
fig, axes = plt.subplots(3, 1, figsize=(3.45, 4.4), gridspec_kw={"height_ratios": [h + 1.4 for h in hs]}, sharex=True)
for ax, (title, rows) in zip(axes, panels):
    n = len(rows)
    for i, row in enumerate(rows):
        name, (k, lo, hi) = row[0], row[1]; kind = row[2] if len(row) > 2 else "m"; y = n - 1 - i
        col, mk = (ORANGE, "D") if kind == "h" else (BLUE, "o")
        ax.plot([lo, hi], [y, y], color=col, lw=2, solid_capstyle="round", zorder=2)
        ax.plot([k], [y], marker=mk, ms=5.5, color=col, mec="white", mew=1.2, zorder=3)
        ax.text(1.03, y, f"{k:.2f}", va="center", ha="left", color=INK, fontsize=7.5)
    ax.set_yticks(range(n)); ax.set_yticklabels([r[0] for r in rows][::-1], color=INK)
    ax.set_ylim(-0.7, n - 0.3); ax.set_xlim(-0.02, 1.0)
    ax.text(-0.86, 1.05, title, transform=ax.transAxes, ha="left", va="bottom", fontsize=7.4, color=INK, fontweight="bold")
    ax.axvline(0.8, color=MUTED, lw=0.6, ls=(0, (2, 2)), zorder=1); ax.axvline(0.667, color=MUTED, lw=0.6, ls=(0, (1, 2)), zorder=1)
    for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(GRID); ax.tick_params(axis="y", length=0); ax.tick_params(axis="x", colors=MUTED, length=2)
    ax.grid(axis="x", color=GRID, lw=0.5); ax.set_axisbelow(True)
axes[-1].set_xlabel("Cohen's κ with 95% bootstrap interval", color=MUTED)
axes[0].text(0.81, 2.42, "0.80", ha="left", va="center", fontsize=6, color=MUTED); axes[0].text(0.657, 2.42, "0.67", ha="right", va="center", fontsize=6, color=MUTED)
from matplotlib.lines import Line2D
fig.legend(handles=[Line2D([0], [0], marker="D", color=ORANGE, lw=2, ms=5, mec="white", label="another person or sheet"), Line2D([0], [0], marker="o", color=BLUE, lw=2, ms=5, mec="white", label="a model")],
           loc="lower center", ncol=2, frameon=False, fontsize=7, bbox_to_anchor=(0.5, -0.005), handlelength=1.6)
fig.subplots_adjust(left=0.46, right=0.89, top=0.955, bottom=0.14, hspace=0.50)
fig.savefig("figures/agreement.pdf"); fig.savefig("figures/agreement.png", dpi=220)
print("ok")
