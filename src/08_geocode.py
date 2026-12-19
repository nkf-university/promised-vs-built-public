"""Geocode the LLM's site description with OpenStreetMap Nominatim (1 request per second, cached).
Level of the hit: 'site' when Nominatim returns a building, amenity, road or similar object;
'locality' when it returns a settlement or administrative area. Also: distance to the Kohesio point."""
import csv, json, os, time, math, re, requests
S = requests.Session(); S.headers["User-Agent"] = "pvb-research/0.1 (HSG student project; contact via github.com/nkf-university)"
CACHE_F = "data/derived/geocode_cache.json"
cache = json.load(open(CACHE_F)) if os.path.exists(CACHE_F) else {}
def nom(q):
    if q in cache: return cache[q]
    time.sleep(1.1)
    try: r = S.get("https://nominatim.openstreetmap.org/search", params={"q": q, "format": "jsonv2", "limit": 1, "countrycodes": "ro", "addressdetails": 1}, timeout=30).json()
    except Exception: r = []
    cache[q] = r[0] if r else None
    if len(cache) % 25 == 0: json.dump(cache, open(CACHE_F, "w"))
    return cache[q]
PLACE = {"city", "town", "village", "hamlet", "suburb", "municipality", "county", "state", "administrative", "neighbourhood", "quarter", "locality", "isolated_dwelling"}
def level(h):
    if not h: return "none"
    if h.get("category") in ("place", "boundary") or h.get("type") in PLACE: return "locality"
    return "site"
def hav(a, b):
    R = 6371000; la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    return 2 * R * math.asin(math.sqrt(math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2))
frame = {r["id"]: r for r in csv.DictReader(open("data/derived/frame.csv"))}
prod = list(csv.DictReader(open("data/derived/llm_production.csv")))
out = []
for i, p in enumerate(prod):
    if p["parsed"] != "1": continue
    vis = p["visible_submetre"] == "yes" and p["new_footprint"] == "yes"
    spec = p["site_specificity"] in ("address", "named_facility", "road_segment")
    h, q_used = None, None
    if vis and p["geocode_query"] and p["geocode_query"] != "None":
        h = nom(p["geocode_query"]); q_used = p["geocode_query"]
        if (not h) and p["locality"] and p["locality"] != "None":
            q_used = f"{p['locality']}, {p['county']}, Romania" if p["county"] and p["county"] != "None" else f"{p['locality']}, Romania"; h = nom(q_used)
    k = re.findall(r"[-\d.]+", frame[p["id"]]["coord"]); kp = (float(k[1]), float(k[0])) if len(k) >= 2 else None
    lat, lon = (float(h["lat"]), float(h["lon"])) if h else (None, None)
    out.append({"id": p["id"], "visible_new": int(vis), "llm_specific": int(spec), "query": q_used, "hit_level": level(h),
        "osm_class": (h or {}).get("category"), "osm_type": (h or {}).get("type"), "lat": lat, "lon": lon,
        "kohesio_lat": kp[0] if kp else None, "kohesio_lon": kp[1] if kp else None,
        "dist_to_kohesio_m": round(hav((lat, lon), kp)) if h and kp else None, "osm_name": (h or {}).get("display_name")})
    if i % 200 == 0: print(i, flush=True)
json.dump(cache, open(CACHE_F, "w"))
with open("data/derived/geocodes.csv", "w", newline="") as f:
    w = csv.DictWriter(f, list(out[0].keys())); w.writeheader(); w.writerows(out)
v = [o for o in out if o["visible_new"]]
print("parsed", len(out), "visible_new", len(v), "site-level hits", sum(o["hit_level"] == "site" for o in v), "locality hits", sum(o["hit_level"] == "locality" for o in v))
