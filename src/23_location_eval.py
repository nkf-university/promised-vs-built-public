"""Location step against the map points placed by the two human coders (coder 1 = file coder_B, coder 2 = coder_A).
For every gold project with a geocoding query in the production output, Nominatim is asked once (cached,
1.1 s between requests), also for projects the pipeline did not send to the image step. Distances:
  coder 1 point vs. coder 2 point (do two people find the same site?)
  Kohesio's official point vs. the hand-placed point
  geocoder hit vs. the hand-placed point (is the hit inside the 60 m circle?)
Writes data/derived/location_eval.json."""
import csv, json, os, re, time, math, statistics, requests
S = requests.Session(); S.headers["User-Agent"] = "pvb-research/0.1 (HSG student project; contact via github.com/nkf-university)"
CACHE_F = "data/derived/geocode_cache_gold.json"
cache = json.load(open(CACHE_F)) if os.path.exists(CACHE_F) else {}
old = json.load(open("data/derived/geocode_cache.json"))
def nom(q):
    if q in old: return old[q]
    if q in cache: return cache[q]
    time.sleep(1.1)
    try: r = S.get("https://nominatim.openstreetmap.org/search", params={"q": q, "format": "jsonv2", "limit": 1, "countrycodes": "ro", "addressdetails": 1}, timeout=30).json()
    except Exception: return "ERR"
    cache[q] = r[0] if r else None; json.dump(cache, open(CACHE_F, "w")); return cache[q]
PLACE = {"city", "town", "village", "hamlet", "suburb", "municipality", "county", "state", "administrative", "neighbourhood", "quarter", "locality", "isolated_dwelling"}
def level(h):
    if not h: return "none"
    return "locality" if (h.get("category") in ("place", "boundary") or h.get("type") in PLACE) else "site"
def hav(a, b):
    R = 6371000; la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    return 2 * R * math.asin(math.sqrt(math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2))
gold = {g["id"]: g for g in csv.DictReader(open("data/derived/gold_sample.csv"))}
A = {r["id"]: r for r in csv.DictReader(open("human/clean/coder_A.csv"))}; B = {r["id"]: r for r in csv.DictReader(open("human/clean/coder_B.csv"))}
P = {p["id"]: p for p in csv.DictReader(open("data/derived/llm_production.csv")) if p["id"] in gold}
def pt(r): return (float(r["lat"]), float(r["lon"])) if r["lat"] else None
def koh(i):
    k = re.findall(r"[-\d.]+", gold[i]["coord"]); return (float(k[1]), float(k[0])) if len(k) >= 2 else None
def summ(d):
    d = sorted(d)
    if not d: return {"n": 0}
    return {"n": len(d), "median_m": statistics.median(d), "within_60m": sum(x <= 60 for x in d), "within_250m": sum(x <= 250 for x in d), "within_1km": sum(x <= 1000 for x in d),
            "over_1km": sum(x > 1000 for x in d), "over_20km": sum(x > 20000 for x in d), "max_km": d[-1] / 1000}
BUC = (44.4268, 26.1025)   # centre of Bucharest
rows = []; err = 0
for i in gold:
    a, b, k = pt(A[i]), pt(B[i]), koh(i); q = P[i]["geocode_query"]; h = None
    if q and q not in ("None", ""):
        h = nom(q)
        if h == "ERR": err += 1; h = None
    g = (float(h["lat"]), float(h["lon"])) if h else None
    rows.append({"id": i, "row": B[i]["row"], "B_point": bool(b), "A_point": bool(a), "B_spec": B[i]["site_specificity"], "A_spec": A[i]["site_specificity"],
                 "d_A_B": hav(a, b) if a and b else None, "koh_to_bucharest": hav(k, BUC) if k else None, "d_koh_B": hav(k, b) if k and b else None, "d_koh_A": hav(k, a) if k and a else None,
                 "query": q if q not in ("None", "") else None, "hit_level": level(h) if q and q not in ("None", "") else "no_query",
                 "d_geo_B": hav(g, b) if g and b else None, "d_geo_A": hav(g, a) if g and a else None, "pipeline_visible": int(P[i]["visible_submetre"] == "yes" and P[i]["new_footprint"] == "yes")})
out = {"n_gold": len(gold), "nominatim_errors": err, "n_B_points": sum(r["B_point"] for r in rows), "n_A_points": sum(r["A_point"] for r in rows), "n_both_points": sum(r["B_point"] and r["A_point"] for r in rows),
       "A_vs_B": summ([r["d_A_B"] for r in rows if r["d_A_B"] is not None]),
       "kohesio_vs_B": summ([r["d_koh_B"] for r in rows if r["d_koh_B"] is not None]), "kohesio_vs_A": summ([r["d_koh_A"] for r in rows if r["d_koh_A"] is not None]),
       "n_with_query": sum(r["query"] is not None for r in rows), "hit_levels": {l: sum(r["hit_level"] == l for r in rows) for l in ("site", "locality", "none", "no_query")},
       "geo_site_vs_B": summ([r["d_geo_B"] for r in rows if r["d_geo_B"] is not None and r["hit_level"] == "site"]),
       "geo_site_vs_A": summ([r["d_geo_A"] for r in rows if r["d_geo_A"] is not None and r["hit_level"] == "site"]),
       "geo_locality_vs_B": summ([r["d_geo_B"] for r in rows if r["d_geo_B"] is not None and r["hit_level"] == "locality"]),
       "B_points_by_hit": {l: sum(r["B_point"] and r["hit_level"] == l for r in rows) for l in ("site", "locality", "none", "no_query")}, "rows": rows}
# official point in Bucharest (within 15 km of the centre) although the hand-placed site is more than 20 km from it
out["kohesio_in_bucharest_site_elsewhere_B"] = sum(1 for r in rows if r["d_koh_B"] is not None and r["d_koh_B"] > 20000 and r["koh_to_bucharest"] <= 15000)
out["kohesio_in_bucharest_site_elsewhere_A"] = sum(1 for r in rows if r["d_koh_A"] is not None and r["d_koh_A"] > 20000 and r["koh_to_bucharest"] <= 15000)
out["kohesio_vs_B_within_5km"] = sum(1 for r in rows if r["d_koh_B"] is not None and r["d_koh_B"] <= 5000)
out["kohesio_vs_B_quartiles_km"] = [x / 1000 for x in statistics.quantiles([r["d_koh_B"] for r in rows if r["d_koh_B"] is not None], n=4)]
both = [r for r in rows if r["d_A_B"] is not None]
out["A_vs_B_agreeing_within_250m"] = sum(r["d_A_B"] <= 250 for r in both)
cons = [r for r in rows if r["d_A_B"] is not None and r["d_A_B"] <= 250]
out["kohesio_vs_consensus"] = summ([r["d_koh_B"] for r in cons if r["d_koh_B"] is not None])
out["geo_site_vs_consensus"] = summ([r["d_geo_B"] for r in cons if r["d_geo_B"] is not None and r["hit_level"] == "site"])
json.dump(out, open("data/derived/location_eval.json", "w"), indent=1)
print({k: v for k, v in out.items() if k != "rows"})
for r in rows:
    if r["d_geo_B"] is not None and r["hit_level"] == "site": print(r["row"], r["id"], "geo-B %.0f m" % r["d_geo_B"], "| A-B", None if r["d_A_B"] is None else round(r["d_A_B"]), "| koh-B %.1f km" % (r["d_koh_B"] / 1000), "|", r["query"][:70])
