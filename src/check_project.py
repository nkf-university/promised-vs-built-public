"""Prototype: check_project(id) -> claim, site, before/after crops and flag for one Kohesio project,
from the logged outputs (no new API calls needed for projects already processed)."""
import csv, json, sys
def check_project(qid):
    P = {p["id"]: p for p in csv.DictReader(open("data/derived/llm_production.csv"))}
    G = {g["id"]: g for g in csv.DictReader(open("data/derived/geocodes.csv"))}
    R = {r["id"]: r for r in json.load(open("data/derived/project_images.json"))}
    V = {(v["site_id"], v["vprompt"]): v for v in csv.DictReader(open("data/derived/project_vision.csv"))}
    p = P.get(qid); g = G.get(qid, {}); r = R.get(qid, {})
    if not p: return {"id": qid, "status": "not in frame"}
    out = {"id": qid, "claim": {k: p[k] for k in ("intervention_type", "new_footprint", "visible_submetre", "site_text", "site_specificity", "locality", "county")},
           "site": {k: g.get(k) for k in ("query", "hit_level", "lat", "lon", "dist_to_kohesio_m")},
           "images": {"before": (r.get("t0") or {}).get("date"), "after": (r.get("t1") or {}).get("date"),
                      "files": [f"projects_tiles/{qid}_t0.jpg", f"projects_tiles/{qid}_t1.jpg"] if r.get("t1") else []}}
    v = V.get((qid, "p1"))
    if p["visible_submetre"] != "yes" or p["new_footprint"] != "yes": out["flag"] = "not checkable from above"
    elif g.get("hit_level") != "site": out["flag"] = "site not found"
    elif not v: out["flag"] = "no image after planned end"
    else: out["flag"] = "visible change" if v["change"] == "yes" else "no visible change: review"
    return out
if __name__ == "__main__": print(json.dumps(check_project(sys.argv[1]), indent=1, ensure_ascii=False))
