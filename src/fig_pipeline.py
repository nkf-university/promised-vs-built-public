import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
fig, ax = plt.subplots(figsize=(7.0, 2.6)); ax.set_xlim(-0.15, 10.1); ax.set_ylim(0, 3.6); ax.axis("off")
def box(x, y, w, h, t, ls="-", fc="#f2f2f2"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.03", fc=fc, ec="black", ls=ls, lw=0.9))
    ax.text(x + w / 2, y + h / 2, t, ha="center", va="center", fontsize=7.2)
def arr(x0, y0, x1, y1, ls="-"): ax.annotate("", (x1, y1), (x0, y0), arrowprops=dict(arrowstyle="->", lw=0.9, ls=ls))
box(0.0, 2.2, 1.9, 1.1, "Kohesio record\ntitle + summary\n(Romania 2014-20)")
box(2.4, 2.2, 1.9, 1.1, "Step 1: LLM prompt\nclaim: type, new\nfootprint, visible?, site", fc="#dfe9f5")
box(4.8, 2.2, 1.9, 1.1, "Step 2: geocoder\nsite point\n(OpenStreetMap)")
box(7.2, 2.2, 2.7, 1.1, "Step 3: before/after at site\nvision LLM on 0.3-0.6 m Wayback,\nSentinel-2 index (10 m), reviewers", fc="#dfe9f5")
arr(1.9, 2.75, 2.4, 2.75); arr(4.3, 2.75, 4.8, 2.75); arr(6.7, 2.75, 7.2, 2.75)
box(0.9, 0.2, 2.6, 1.0, "Reference: human coder (sheet B)\nand a second sheet\n60 projects (dev / test)", ls="--", fc="white")
box(3.9, 0.2, 2.6, 1.0, "Address check: hand-placed\npoints vs. geocoder\nand Kohesio point", ls="--", fc="white")
box(6.9, 0.2, 3.0, 1.0, "Control set: ordinary sites\nlabelled by people,\nbuilt / unchanged (2 x 2)", ls="--", fc="white")
arr(2.2, 1.2, 3.2, 2.2, "--"); arr(5.2, 1.2, 5.6, 2.2, "--"); arr(8.4, 1.2, 8.5, 2.2, "--")
plt.tight_layout(); plt.savefig("figures/pipeline.pdf"); plt.savefig("figures/pipeline.png", dpi=150)
