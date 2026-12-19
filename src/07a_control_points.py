"""Control set (Matter, 1 Dec 2026): ordinary Romanian sites unrelated to EU funding, with known
construction or known no change. Points are drawn at random in a peri-urban ring (1.5-6 km) around
the 42 county-centre points used by Kohesio 2021-27; every drawn point is kept (no screening), so the
built share reflects ordinary development. Imagery: the earliest Wayback capture up to mid-2020 and the
latest from 2022 on, at least three calendar years apart."""
import sys, json, math, random, os
sys.path.insert(0, "src"); import wayback as w
from concurrent.futures import ThreadPoolExecutor
random.seed(20261218)
centres = [tuple(map(float, l.split()[0].split(","))) for l in open("data/raw/county_points_2127.txt")]
pts = []
N = 620
for i in range(N):
    lat0, lon0 = random.choice(centres)
    d = random.uniform(1500, 6000); a = random.uniform(0, 2 * math.pi)
    lat = lat0 + d * math.cos(a) / 111320; lon = lon0 + d * math.sin(a) / (111320 * math.cos(math.radians(lat0)))
    pts.append({"site_id": f"C{i+1:03d}", "lat": round(lat, 6), "lon": round(lon, 6), "centre": [lat0, lon0]})
def go_cached(p, o):
    p["captures"] = o["captures"]; caps = o["captures"]
    t0 = [c for c in caps if c["date"] <= "2020-06-30"]; t1 = [c for c in caps if c["date"] >= "2022-01-01"]
    p["t0"] = t0[0] if t0 else None; p["t1"] = t1[-1] if t1 else None
    if p["t0"] and p["t1"] and (int(p["t1"]["date"][:4]) - int(p["t0"]["date"][:4])) < 3: p["t1"] = None
    return p
def go(p):
    caps = w.captures(p["lat"], p["lon"])
    t0 = [c for c in caps if c["date"] <= "2020-06-30"]; t1 = [c for c in caps if c["date"] >= "2022-01-01"]
    p["captures"] = caps
    p["t0"] = t0[0] if t0 else None; p["t1"] = t1[-1] if t1 else None
    if p["t0"] and p["t1"] and (int(p["t1"]["date"][:4]) - int(p["t0"]["date"][:4])) < 3: p["t1"] = None
    return p
old = {p["site_id"]: p for p in json.load(open("control/points_all.json"))} if os.path.exists("control/points_all.json") else {}
with ThreadPoolExecutor(8) as ex:
    pts = list(ex.map(lambda p: go_cached(p, old[p["site_id"]]) if p["site_id"] in old else go(p), pts))
ok = [p for p in pts if p["t0"] and p["t1"]]
json.dump(pts, open("control/points_all.json", "w"), indent=1)
print("drawn", len(pts), "with before <= mid-2020 and after >= 2022, >= 3 years apart:", len(ok), flush=True)
