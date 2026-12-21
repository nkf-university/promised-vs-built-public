"""Figure: distance between the official Kohesio point and the site placed by hand by each coder
(log scale). Hollow markers: official point in Bucharest although the site is elsewhere. Static figure for print."""
import json, random
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
L = json.load(open("data/derived/location_eval.json"))
BLUE, ORANGE, INK, MUTED, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e3e3e3"
rng = random.Random(20261221)
fig, ax = plt.subplots(figsize=(3.45, 1.55))
for y, (key, lab) in enumerate((("d_koh_A", "Person B"), ("d_koh_B", "Person A"))):
    rows = [r for r in L["rows"] if r[key] is not None]
    for r in rows:
        buc = r[key] > 20000 and r["koh_to_bucharest"] <= 15000
        ax.scatter(r[key] / 1000, y + rng.uniform(-0.2, 0.2), s=16, facecolor="white" if buc else BLUE, edgecolor=BLUE, linewidth=0.9, zorder=3)
    over = sum(r[key] > 1000 for r in rows)
    ax.text(900, y, f"{over} of {len(rows)}\nbeyond 1 km", va="center", ha="left", fontsize=6.3, color=INK)
ax.axvline(1, color=MUTED, lw=0.9, ls=(0, (4, 3)), zorder=1); ax.text(1, 1.52, "1 km", ha="center", va="bottom", fontsize=6.3, color=MUTED)
ax.set_xscale("log"); ax.set_xlim(0.05, 800); ax.set_xticks([0.1, 1, 10, 100]); ax.set_xticklabels(["0.1", "1", "10", "100"], fontsize=6.5, color=MUTED)
ax.set_yticks([0, 1]); ax.set_yticklabels(["Person B", "Person A"], fontsize=7, color=INK); ax.set_ylim(-0.5, 1.5)
ax.set_xlabel("Distance from official point to hand-placed site (km, log scale)", fontsize=6.8, color=MUTED)
ax.tick_params(length=0); ax.xaxis.grid(True, color=GRID, lw=0.6); ax.set_axisbelow(True)
for sp in ("top", "right", "left"): ax.spines[sp].set_visible(False)
ax.spines["bottom"].set_color(GRID)
fig.subplots_adjust(left=0.14, right=0.80, top=0.90, bottom=0.27)
fig.savefig("figures/distance.pdf"); fig.savefig("figures/distance.png", dpi=220); print("ok")
