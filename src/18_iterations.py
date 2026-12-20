"""Prompt iterations and settings after the development grid was scored (plan: prompts/ITERATION_PLAN.md).
  dev   : v5 and v6 (all three models), and settings S (schema-enforced output), R (built-in reasoning on)
          on the unchanged v3 prompt; title and summary; the 32 development projects.
  test  : one frozen configuration (argument: model prompt variant) on the 28 test projects, run once.
Outputs: data/derived/llm_iter_dev.csv, data/derived/llm_test_frozen.csv; every call in logs/llm_log.jsonl."""
import sys, csv, json, hashlib, itertools
sys.path.insert(0, "src"); import llm
from concurrent.futures import ThreadPoolExecutor
MODELS = ["claude-haiku-5-5", "claude-haiku-4-5-20251001", "claude-sonnet-5-5"]
PROMPTS = {v: open(f"prompts/{v}.txt").read() for v in ["v1", "v2", "v3", "v4", "v5", "v6"]}
PH = {v: hashlib.sha256(t.encode()).hexdigest()[:12] for v, t in PROMPTS.items()}
FIELDS = ["intervention_type", "new_footprint", "visible_submetre", "visible_10m", "multi_site", "site_text", "site_specificity", "locality", "county", "geocode_query"]
YNU = {"type": "string", "enum": ["yes", "no", "unclear"]}; STR = {"type": ["string", "null"]}
TOOL = {"name": "record_claim", "description": "Record the checkable claim extracted from the project record.",
        "input_schema": {"type": "object", "additionalProperties": False, "required": FIELDS, "properties": {
            "intervention_type": {"type": "string", "enum": ["new_building", "building_extension", "building_rehabilitation", "energy_renovation", "road_new", "road_upgrade", "other_linear", "public_space", "equipment_only", "non_physical"]},
            "new_footprint": YNU, "visible_submetre": YNU, "visible_10m": YNU, "multi_site": {"type": "string", "enum": ["yes", "no"]},
            "site_text": STR, "site_specificity": {"type": "string", "enum": ["address", "named_facility", "road_segment", "locality", "county_or_wider", "none"]},
            "locality": STR, "county": STR, "geocode_query": STR}}}
def extra_for(model, variant):
    if variant == "S":   # forced tool choice is not accepted by Sonnet 5.5; there the tool is offered and the prompt asks for it
        if model == "claude-sonnet-5-5": return {"tools": [TOOL], "tool_choice": {"type": "auto"}}
        return {"tools": [TOOL], "tool_choice": {"type": "tool", "name": "record_claim"}}
    if variant == "R": return {"thinking": {"type": "adaptive"}, "output_config": {"effort": "high"}}
    return None
def record(r): return f"Title: {r['label_en']}\nSummary: {r['text_orig'] or r['text_kohesio']}"
def job(a):
    r, m, v, variant, tag = a
    prompt = PROMPTS[v].replace("{record}", record(r))
    if variant == "S": prompt += "\nReturn the answer by calling the tool record_claim."
    rec = llm.call(m, prompt, f"{tag}|{variant}|rep0", temperature=0.0, max_tokens=4000 if variant == "R" else 900,
                   meta={"id": r["id"], "prompt": v, "prompt_sha": PH[v], "input": "TS", "variant": variant, "mode": tag}, extra=extra_for(m, variant))
    p = llm.parse_json(rec["reply"]) or {}
    out = {"id": r["id"], "model": m, "model_returned": rec["model_returned"], "prompt": v, "prompt_sha": PH[v], "input": "TS", "variant": variant,
           "parsed": int(bool(p)), "cost_usd": rec["cost_usd"], "in_tok": rec["input_tokens"], "out_tok": rec["output_tokens"], "date_utc": rec["date_utc"], "stop_reason": rec["stop_reason"]}
    for f in FIELDS: out[f] = p.get(f) if p else None
    return out
def write(path, res):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, list(res[0].keys())); w.writeheader(); w.writerows(res)
    print(path, len(res), "parsed", sum(x["parsed"] for x in res), "cost", round(sum(x["cost_usd"] for x in res), 3), "total spent", round(llm.spent(), 3))
if __name__ == "__main__":
    gold = list(csv.DictReader(open("data/derived/gold_sample.csv")))
    if sys.argv[1] == "dev":
        rows = [r for r in gold if r["split"] == "dev"]
        jobs = [(r, m, v, "P", "iter_dev") for r, m, v in itertools.product(rows, MODELS, ["v5", "v6"])]
        jobs += [(r, m, "v3", "S", "iter_dev") for r, m in itertools.product(rows, MODELS)]
        jobs += [(r, m, "v3", "R", "iter_dev") for r, m in itertools.product(rows, ["claude-haiku-5-5", "claude-sonnet-5-5"])]
        with ThreadPoolExecutor(10) as ex: res = list(ex.map(job, jobs))
        write("data/derived/llm_iter_dev.csv", res)
    elif sys.argv[1] == "test":
        m, v, variant = sys.argv[2:5]
        rows = [r for r in gold if r["split"] == "test"]
        reps = 3 if variant == "V" else 1
        res = []
        for k in range(reps):
            def j(r, k=k):
                o = job((r, m, v, "P" if variant == "V" else variant, f"test_frozen_r{k}")); o["rep"] = k; return o
            with ThreadPoolExecutor(10) as ex: res += list(ex.map(j, rows))
        write("data/derived/llm_test_frozen.csv", res)
