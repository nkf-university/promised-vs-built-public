"""Image step on projects: visible new-footprint projects whose site Nominatim found at object level
(building, amenity, road), with planned end on or before 31 Dec 2023. For each: Wayback captures;
'before' = latest capture before the planned start (else earliest available, flagged),
'after' = latest capture after the planned end. Then Sentinel-2 change (start year - 1 vs end year + 1)
and the frozen vision prompt (chosen on the control set)."""
import sys, csv, json, os, random
sys.path.insert(0, "src"); import wayback as w
from concurrent.futures import ThreadPoolExecutor
random.seed(20261218)
frame = {r["id"]: r for r in csv.DictReader(open("data/derived/frame.csv"))}
geo = [g for g in csv.DictReader(open("data/derived/geocodes.csv")) if g["visible_new"] == "1" and g["hit_level"] == "site"]
os.makedirs("projects_tiles", exist_ok=True)
def go(g):
    r = frame[g["id"]]; lat, lon = float(g["lat"]), float(g["lon"])
    caps = w.captures(lat, lon)
    before = [c for c in caps if c["date"] < r["start"]]; after = [c for c in caps if c["date"] > r["end"]]
    rec = {"id": g["id"], "lat": lat, "lon": lon, "start": r["start"], "end": r["end"], "captures": caps,
           "t0": before[-1] if before else (caps[0] if caps else None), "t0_before_start": bool(before),
           "t1": after[-1] if after else None}
    if rec["t0"] and rec["t1"] and rec["t0"]["date"] < rec["t1"]["date"]:
        f0, f1 = f"projects_tiles/{g['id']}_t0.jpg", f"projects_tiles/{g['id']}_t1.jpg"
        if not os.path.exists(f1):
            w.crop(rec["t0"]["release"], lat, lon).save(f0, quality=88); w.crop(rec["t1"]["release"], lat, lon).save(f1, quality=88)
    return rec
with ThreadPoolExecutor(6) as ex: recs = list(ex.map(go, geo))
json.dump(recs, open("data/derived/project_images.json", "w"), indent=1)
ok = [r for r in recs if r["t0"] and r["t1"] and r["t0"]["date"] < r["t1"]["date"]]
print("site-level visible projects", len(recs), "with image after end", sum(bool(r["t1"]) for r in recs), "pair usable", len(ok), "of which before-start image", sum(r["t0_before_start"] for r in ok))
