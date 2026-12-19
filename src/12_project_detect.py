"""Image step on projects with a usable Wayback pair (capture after the planned end; 'before' capture
before the planned start where available). Methods frozen on the control set: Sonnet 5.5 with vision
prompts p2 (selected by the pre-set rule: best balanced accuracy on the calibration half) and p1
(best on the held-out half); Sentinel-2 local change with the calibration threshold, as a non-LLM baseline."""
import sys, json, csv, os
sys.path.insert(0, "src"); import llm, s2
sys.argv.append("--vision-only")
from importlib import import_module
cd = import_module("09_control_detect")
from concurrent.futures import ThreadPoolExecutor
R = [r for r in json.load(open("data/derived/project_images.json")) if r["t0"] and r["t1"] and r["t0"]["date"] < r["t1"]["date"]]
def vjob(a): return cd.vision(*a)
jobs = [(r["id"], "claude-sonnet-5-5", v, r["t0"]["date"], r["t1"]["date"], f"projects_tiles/{r['id']}_t0.jpg", f"projects_tiles/{r['id']}_t1.jpg", "project_vision")
        for r in R for v in ("p1", "p2")]
with ThreadPoolExecutor(8) as ex: V = list(ex.map(vjob, jobs))
with open("data/derived/project_vision.csv", "w", newline="") as f:
    w = csv.DictWriter(f, list(V[0].keys())); w.writeheader(); w.writerows(V)
print("vision", len(V), "parsed", sum(x["parsed"] for x in V), "total spent", round(llm.spent(), 3), flush=True)
def sjob(r):
    y0 = max(2017, int(r["start"][:4]) - 1); y1 = min(2025, int(r["end"][:4]) + 1)
    c = s2.change(r["lat"], r["lon"], y0, y1) if y1 > y0 else None
    return dict({"id": r["id"], "y0": y0, "y1": y1}, **(c or {}))
with ThreadPoolExecutor(6) as ex: S = list(ex.map(sjob, R))
with open("data/derived/project_s2.csv", "w", newline="") as f:
    keys = sorted(set().union(*[set(x) for x in S]), key=lambda k: (k != "id", k)); w = csv.DictWriter(f, keys); w.writeheader(); w.writerows(S)
print("s2", sum("delta_local" in x for x in S), "of", len(S))
