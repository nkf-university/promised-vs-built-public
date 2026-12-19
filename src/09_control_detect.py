"""Run both image methods on the control set (labels were frozen in git before this script ran).
(a) Sentinel-2 local built-score change (src/s2.py), years of the two Wayback captures (min 2017).
(b) Vision LLM: prompts p1 (minimal) and p2 (definitions + describe-then-decide), Haiku 5.5 and Sonnet 5.5."""
import sys, json, csv, base64, hashlib, os
sys.path.insert(0, "src"); import llm, s2
from concurrent.futures import ThreadPoolExecutor
P = {p["site_id"]: p for p in json.load(open("control/points_used.json"))}
L = [l for l in csv.DictReader(open("control/labels_claude.csv")) if l["label"] in ("B", "U")]
VP = {v: open(f"prompts/vision/{v}.txt").read() for v in ("p1", "p2")}
def img(path): return {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": base64.b64encode(open(path, "rb").read()).decode()}}
def vision(site, model, v, d0, d1, f0, f1, tag):
    content = [{"type": "text", "text": "Image 1:"}, img(f0), {"type": "text", "text": "Image 2:"}, img(f1),
               {"type": "text", "text": VP[v].replace("{date0}", d0).replace("{date1}", d1)}]
    r = llm.call(model, content, tag, temperature=0.0, max_tokens=1000 if "sonnet" in model else 400, meta={"site": site, "vprompt": v})
    p = llm.parse_json(r["reply"]) or {}
    return {"site_id": site, "model": model, "vprompt": v, "change": p.get("change"), "change_type": p.get("change_type"),
            "confidence": p.get("confidence"), "cost_usd": r["cost_usd"], "parsed": int(bool(p)), "date_utc": r["date_utc"]}
def s2job(l):
    p = P[l["site_id"]]; y0, y1 = int(p["t0"]["date"][:4]), int(p["t1"]["date"][:4])
    c = s2.change(p["lat"], p["lon"], max(2017, y0), min(2025, y1))
    return dict({"site_id": l["site_id"], "y0": max(2017, y0), "y1": min(2025, y1)}, **(c or {}))
def run_s2():
    with ThreadPoolExecutor(6) as ex: S2 = list(ex.map(s2job, L))
    with open("data/derived/control_s2.csv", "w", newline="") as f:
        keys = sorted(set().union(*[set(x) for x in S2]), key=lambda k: (k != "site_id", k))
        w = csv.DictWriter(f, keys); w.writeheader(); w.writerows(S2)
    print("s2 done", sum(1 for x in S2 if "delta_local" in x), "of", len(S2), flush=True)
def run_vision():
    jobs = [(l["site_id"], m, v, P[l["site_id"]]["t0"]["date"], P[l["site_id"]]["t1"]["date"],
             f"control/tiles/{l['site_id']}_t0.jpg", f"control/tiles/{l['site_id']}_t1.jpg", "control_vision")
            for l in L for m in ("claude-haiku-5-5", "claude-sonnet-5-5") for v in ("p1", "p2")]
    with ThreadPoolExecutor(8) as ex: V = list(ex.map(lambda a: vision(*a), jobs))
    with open("data/derived/control_vision.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(V[0].keys())); w.writeheader(); w.writerows(V)
    print("vision", len(V), "parsed", sum(x["parsed"] for x in V), "cost", round(sum(x["cost_usd"] for x in V), 3), "total", round(llm.spent(), 3))
if __name__ == "__main__":
    if "--vision-only" not in sys.argv: run_s2()
    run_vision()
