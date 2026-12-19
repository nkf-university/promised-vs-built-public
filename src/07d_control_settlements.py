"""Control set, final design (decided 19 Dec 2026, before any detector was run on control sites).
The first random draw (07a: ring around county centres) produced mostly fields, forest and sea,
which says little about the setting of funded projects. Matter asked for sites 'of the same kind of
topology'. Final draw: for a random set of frame projects that the geocoder placed, move 250-700 m
in a random direction (so the site is not the project itself) and keep the point if Wayback has a
capture up to mid-2020 and one from 2022 on, at least two calendar years apart (four offsets per anchor, at most two kept). Two metadata queries per
point: the release of 31 Dec 2019 (or the closest one before) gives the 'before' capture, the newest
release gives the 'after' capture."""
import sys, csv, json, math, random, os, datetime
sys.path.insert(0, "src"); import wayback as w
from concurrent.futures import ThreadPoolExecutor
random.seed(20261219)
geo = [g for g in csv.DictReader(open("data/derived/geocodes.csv")) if g["lat"] and g["lat"] != "None"]
random.shuffle(geo)
k2019 = max([k for k in w.REL if w.rel_date(k) <= datetime.date(2020, 6, 30)], key=w.rel_date)
klast = w.REL[-1]
pts = []
for i, (g, j) in enumerate((g, j) for g in geo for j in range(4)):
    lat0, lon0 = float(g["lat"]), float(g["lon"]); d = random.uniform(250, 700); a = random.uniform(0, 2 * math.pi)
    pts.append({"site_id": f"S{i+1:04d}", "lat": round(lat0 + d * math.cos(a) / 111320, 6),
                "lon": round(lon0 + d * math.sin(a) / (111320 * math.cos(math.radians(lat0))), 6), "anchor_project": g["id"]})
def go(p):
    a, b = w.capture_at(k2019, p["lat"], p["lon"]), w.capture_at(klast, p["lat"], p["lon"])
    p["t0"], p["t1"] = a, b
    p["ok"] = bool(a and b and a["date"] <= "2020-06-30" and b["date"] >= "2022-01-01" and int(b["date"][:4]) - int(a["date"][:4]) >= 2)
    return p
with ThreadPoolExecutor(8) as ex: pts = list(ex.map(go, pts))
from collections import Counter
cnt = Counter(); ok = []
for p in pts:
    if p["ok"] and cnt[p["anchor_project"]] < 2: cnt[p["anchor_project"]] += 1; ok.append(p)
ok = ok[:210]
json.dump(ok, open("control/points_used.json", "w"), indent=1)
print("drawn", len(pts), "usable", sum(p["ok"] for p in pts), "kept", len(ok), flush=True)
