"""Download before/after Wayback crops for control sites and build labelling sheets (3 sites per image)."""
import sys, json, os
sys.path.insert(0, "src"); import wayback as w
from PIL import Image, ImageDraw
from concurrent.futures import ThreadPoolExecutor
pts = json.load(open("control/points_used.json"))
os.makedirs("control/tiles", exist_ok=True); os.makedirs("control/sheets", exist_ok=True)
def get(p):
    f0, f1 = f"control/tiles/{p['site_id']}_t0.jpg", f"control/tiles/{p['site_id']}_t1.jpg"
    if not os.path.exists(f1):
        w.crop(p["t0"]["release"], p["lat"], p["lon"]).save(f0, quality=88)
        w.crop(p["t1"]["release"], p["lat"], p["lon"]).save(f1, quality=88)
    return p
with ThreadPoolExecutor(6) as ex: pts = list(ex.map(get, pts))
for i in range(0, len(pts), 3):
    grp = pts[i:i+3]; rows = []
    for p in grp:
        a, b = Image.open(f"control/tiles/{p['site_id']}_t0.jpg"), Image.open(f"control/tiles/{p['site_id']}_t1.jpg")
        im = w.pair_image(a, b, f"{p['site_id']}  {p['t0']['date']}", f"{p['site_id']}  {p['t1']['date']}")
        rows.append(im)
    sheet = Image.new("RGB", (rows[0].width, sum(r.height + 6 for r in rows)), "white"); y = 0
    for r in rows: sheet.paste(r, (0, y)); y += r.height + 6
    sheet.save(f"control/sheets/sheet_{i//3+1:03d}.jpg", quality=85)
print("sites", len(pts), "sheets", (len(pts) + 2) // 3)
