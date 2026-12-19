"""Esri World Imagery Wayback: capture dates per location and before/after image crops."""
import json, math, re, io, datetime, urllib.parse, requests, functools
from PIL import Image
CFG = json.load(open("data/raw/wayback_config.json"))
REL = sorted(CFG, key=lambda k: CFG[k]["itemTitle"])
def rel_date(k):
    m = re.search(r"(\d{4}-\d{2}-\d{2})", CFG[k]["itemTitle"]); return datetime.date.fromisoformat(m.group(1))
# one release per half-year from 2014 on (captures repeat across releases)
SAMPLED = []
_seen = set()
for k in REL:
    d = rel_date(k)
    if d.year >= 2014 and (d.year, d.month <= 6) not in _seen:
        _seen.add((d.year, d.month <= 6)); SAMPLED.append(k)
if REL[-1] not in SAMPLED: SAMPLED.append(REL[-1])
S = requests.Session(); S.headers["User-Agent"] = "pvb-research/0.1 (HSG student project)"
def capture_at(k, lat, lon):
    u = CFG[k]["metadataLayerUrl"] + "/5/query"
    p = {"geometry": f"{lon},{lat}", "geometryType": "esriGeometryPoint", "inSR": 4326, "spatialRel": "esriSpatialRelIntersects",
         "outFields": "SRC_DATE2,SRC_RES,SRC_ACC", "returnGeometry": "false", "f": "json"}
    for _ in range(3):
        try:
            f = S.get(u, params=p, timeout=20).json().get("features", [])
            if f and f[0]["attributes"].get("SRC_DATE2"):
                a = f[0]["attributes"]
                return {"release": k, "date": datetime.datetime.fromtimestamp(a["SRC_DATE2"]/1000, datetime.UTC).date().isoformat(), "res_m": a.get("SRC_RES")}
            return None
        except Exception: pass
    return None
def captures(lat, lon):
    out = {}
    for k in SAMPLED:
        c = capture_at(k, lat, lon)
        if c and c["date"] not in out: out[c["date"]] = c
    return [out[d] for d in sorted(out)]
def _tile(k, z, x, y):
    u = CFG[k]["itemURL"].replace("{level}", str(z)).replace("{row}", str(y)).replace("{col}", str(x))
    for _ in range(3):
        try:
            r = S.get(u, timeout=30)
            if r.status_code == 200: return Image.open(io.BytesIO(r.content)).convert("RGB")
        except Exception: pass
    return Image.new("RGB", (256, 256))
def crop(k, lat, lon, half_m=80, z=18, out_px=320):
    """Square crop centred on (lat, lon), half-width half_m metres, from release k."""
    n = 2 ** z
    xf = (lon + 180) / 360 * n
    yf = (1 - math.log(math.tan(math.radians(lat)) + 1 / math.cos(math.radians(lat))) / math.pi) / 2 * n
    mpp = 156543.03392 * math.cos(math.radians(lat)) / n  # metres per pixel
    hp = half_m / mpp
    x0, x1, y0, y1 = (xf * 256 - hp), (xf * 256 + hp), (yf * 256 - hp), (yf * 256 + hp)
    tx0, tx1, ty0, ty1 = int(x0 // 256), int(x1 // 256), int(y0 // 256), int(y1 // 256)
    mosaic = Image.new("RGB", ((tx1 - tx0 + 1) * 256, (ty1 - ty0 + 1) * 256))
    for tx in range(tx0, tx1 + 1):
        for ty in range(ty0, ty1 + 1):
            mosaic.paste(_tile(k, z, tx, ty), ((tx - tx0) * 256, (ty - ty0) * 256))
    box = (int(x0 - tx0 * 256), int(y0 - ty0 * 256), int(x1 - tx0 * 256), int(y1 - ty0 * 256))
    return mosaic.crop(box).resize((out_px, out_px))
def pair_image(img_a, img_b, label_a, label_b, radius_frac=60/160):
    """Side-by-side image with a circle marking the check radius (default 60 m of a 160 m box)."""
    from PIL import ImageDraw
    w, h = img_a.size
    out = Image.new("RGB", (2 * w + 10, h + 24), "white")
    for i, (im, lab) in enumerate([(img_a, label_a), (img_b, label_b)]):
        im = im.copy(); d = ImageDraw.Draw(im); r = radius_frac * w
        d.ellipse([w/2 - r, h/2 - r, w/2 + r, h/2 + r], outline=(255, 255, 0), width=2)
        out.paste(im, (i * (w + 10), 24)); ImageDraw.Draw(out).text((i * (w + 10) + 4, 4), lab, fill="black")
    return out
