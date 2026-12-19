"""(8 x 8 grid of 50 m cells on a 400 m view.) Candidate 'built' control sites (Matter: places where recent imagery shows ordinary new construction).
1 km x 1 km Wayback views (before <= 2019, after >= 2023) at random points in the peri-urban ring of
large Romanian cities, with a 10 x 10 grid (100 m cells). A human (or Claude, audited) marks cells where a
new building or paved surface appears; the cell centre becomes a candidate site, which then goes through
the same 160 m labelling pass as every other control site."""
import sys, json, math, random, os
sys.path.insert(0, "src"); import wayback as w
from PIL import Image, ImageDraw
from concurrent.futures import ThreadPoolExecutor
random.seed(7)
# suburban communes with strong housing growth (chosen by name before looking at imagery)
cities = {"Floresti-CJ": (46.7460, 23.4900), "Baciu-CJ": (46.7900, 23.5250), "Bragadiru-IF": (44.3710, 25.9750), "Popesti-Leordeni-IF": (44.3800, 26.1700),
          "Chiajna-IF": (44.4580, 25.9750), "Voluntari-IF": (44.4900, 26.1400), "Dumbravita-TM": (45.7970, 21.2400), "Giroc-TM": (45.6950, 21.2350),
          "Valea-Lupului-IS": (47.1800, 27.5000), "Miroslava-IS": (47.1500, 27.5200), "Selimbar-SB": (45.7650, 24.1850), "Sanmartin-BH": (47.0050, 21.9600),
          "Tarlungeni-BV": (45.6550, 25.6500), "Ovidiu-CT": (44.2600, 28.5600)}
os.makedirs("control/discovery", exist_ok=True)
views = []
for name, (lat0, lon0) in cities.items():
    for k in range(2):
        d = random.uniform(0, 900); a = random.uniform(0, 2 * math.pi)
        views.append({"view": f"V{len(views)+1:02d}", "city": name, "lat": lat0 + d * math.cos(a) / 111320, "lon": lon0 + d * math.sin(a) / (111320 * math.cos(math.radians(lat0)))})
def go(v):
    caps = w.captures(v["lat"], v["lon"])
    t0 = [c for c in caps if c["date"] <= "2019-12-31"]; t1 = [c for c in caps if c["date"] >= "2022-01-01"]
    if not t0 or not t1: return None
    v["t0"], v["t1"] = t0[0], t1[-1]
    ims = [w.crop(c["release"], v["lat"], v["lon"], half_m=200, z=18, out_px=480) for c in (v["t0"], v["t1"])]
    out = Image.new("RGB", (970, 504), "white"); dr = ImageDraw.Draw(out)
    for i, (im, c) in enumerate(zip(ims, (v["t0"], v["t1"]))):
        d2 = ImageDraw.Draw(im)
        for g in range(1, 8): d2.line([(g * 60, 0), (g * 60, 480)], fill=(255, 255, 0), width=1); d2.line([(0, g * 60), (480, g * 60)], fill=(255, 255, 0), width=1)
        for g in range(8): d2.text((g * 60 + 2, 2), "ABCDEFGH"[g], fill=(255, 255, 0)); d2.text((2, g * 60 + 12), str(g), fill=(255, 255, 0))
        out.paste(im, (i * 490, 24)); dr.text((i * 490 + 4, 4), f"{v['view']} {v['city']} {c['date']}", fill="black")
    out.save(f"control/discovery/{v['view']}.jpg", quality=85)
    return v
with ThreadPoolExecutor(6) as ex: views = [v for v in ex.map(go, views) if v]
json.dump(views, open("control/discovery/views.json", "w"), indent=1); print("views", len(views))
