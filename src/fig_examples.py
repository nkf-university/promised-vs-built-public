"""Figure: two main-sample projects, before and after (Esri World Imagery Wayback), with the 60 m circle.
(a) both reviewers: on site, promised structure visible. (b) both reviewers: circle off site."""
import json
from PIL import Image, ImageDraw, ImageFont
R = {r["id"]: r for r in json.load(open("data/derived/project_images.json"))}
rows = [("Q2747525", "(a) New nursery and kindergarten, Buftea: both reviewers see the promised building"),
        ("Q4611322", "(b) Airport terminal extension, Ia\u0219i: the geocoded point lies on the runway, not at the terminal")]
try: font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 13); small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 12)
except Exception: font = small = ImageFont.load_default()
W, pad = 320, 10
out = Image.new("RGB", (2 * W + pad, 2 * (W + 44) + 6), "white"); d = ImageDraw.Draw(out); y = 0
for qid, cap in rows:
    r = R[qid]; d.text((2, y + 2), cap, fill="black", font=font)
    for j, t in enumerate(("t0", "t1")):
        im = Image.open(f"projects_tiles_c/{qid}_{t}.jpg").resize((W, W)); out.paste(im, (j * (W + pad), y + 40))
        d.text((j * (W + pad) + 2, y + 22), ("before: " if j == 0 else "after: ") + r[t]["date"], fill="black", font=small)
    y += W + 44 + 6
out.save("figures/example_pairs.jpg", quality=92); print(out.size, {q: (R[q]["t0"]["date"], R[q]["t1"]["date"], R[q]["start"], R[q]["end"]) for q, _ in rows})
