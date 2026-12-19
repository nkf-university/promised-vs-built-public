"""LLM runs. Modes:
  dev_grid   : 3 models x 4 prompts x 2 inputs (title+summary, title only) on the 30 dev projects
  stability  : v3, title+summary, 2 extra runs per model on dev
  production : default configuration (v3, Haiku 5.5, title+summary) on the whole frame,
               used only to feed the geocoding and image steps; the scored test run happens once after the
               human labels exist and the prompt is frozen.
Outputs: logs/llm_log.jsonl (every call) and data/derived/llm_<mode>.csv (parsed)."""
import sys, csv, json, hashlib, itertools
sys.path.insert(0, "src"); import llm
from concurrent.futures import ThreadPoolExecutor
MODELS = ["claude-haiku-5-5", "claude-haiku-4-5-20251001", "claude-sonnet-5-5"]
PROMPTS = {v: open(f"prompts/{v}.txt").read() for v in ["v1", "v2", "v3", "v4"]}
PH = {v: hashlib.sha256(t.encode()).hexdigest()[:12] for v, t in PROMPTS.items()}
FIELDS = ["intervention_type", "new_footprint", "visible_submetre", "visible_10m", "multi_site", "site_text", "site_specificity", "locality", "county", "geocode_query"]
def record(r, inp):
    s = r["text_orig"] or r["text_kohesio"]
    return f"Title: {r['label_en']}\nSummary: {s}" if inp == "TS" else f"Title: {r['label_en']}"
def job(args):
    r, m, v, inp, rep, tag = args
    prompt = PROMPTS[v].replace("{record}", record(r, inp))
    rec = llm.call(m, prompt, f"{tag}|rep{rep}", temperature=0.0, max_tokens=900 if v == "v4" else 700,
                   meta={"id": r["id"], "prompt": v, "prompt_sha": PH[v], "input": inp, "rep": rep, "mode": tag})
    p = llm.parse_json(rec["reply"]) or {}
    out = {"id": r["id"], "model": m, "model_returned": rec["model_returned"], "prompt": v, "prompt_sha": PH[v], "input": inp, "rep": rep,
           "parsed": int(bool(p)), "cost_usd": rec["cost_usd"], "in_tok": rec["input_tokens"], "out_tok": rec["output_tokens"], "date_utc": rec["date_utc"]}
    for f in FIELDS: out[f] = p.get(f) if p else None
    out["evidence"] = p.get("evidence") if p else None
    return out
def run(mode):
    gold = list(csv.DictReader(open("data/derived/gold_sample.csv")))
    if mode == "dev_grid":
        rows = [r for r in gold if r["split"] == "dev"]
        jobs = [(r, m, v, i, 0, "dev_grid") for r, m, v, i in itertools.product(rows, MODELS, PROMPTS, ["TS", "T"])]
    elif mode == "stability":
        rows = [r for r in gold if r["split"] == "dev"]
        jobs = [(r, m, "v3", "TS", k, "stability") for r, m, k in itertools.product(rows, MODELS, [1, 2])]
    elif mode == "production":
        rows = list(csv.DictReader(open("data/derived/frame.csv"))) + [r for r in gold if False]
        jobs = [(r, "claude-haiku-5-5", "v3", "TS", 0, "production") for r in rows]
    with ThreadPoolExecutor(14) as ex: res = list(ex.map(job, jobs))
    with open(f"data/derived/llm_{mode}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(res[0].keys())); w.writeheader(); w.writerows(res)
    print(mode, len(res), "parsed", sum(x["parsed"] for x in res), "cost", round(sum(x["cost_usd"] for x in res), 3), "total spent", round(llm.spent(), 3))
if __name__ == "__main__": run(sys.argv[1])
