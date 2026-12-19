"""What can be measured before human labels exist: parse rates, cost, run-to-run stability and agreement
between models and prompts on the dev projects. Model-model agreement is NOT accuracy (Matter, block 4)."""
import sys, csv, json, collections, itertools
sys.path.insert(0, "src"); import stats
G = list(csv.DictReader(open("data/derived/llm_dev_grid.csv"))); S = list(csv.DictReader(open("data/derived/llm_stability.csv")))
F = ["intervention_type", "new_footprint", "visible_submetre", "visible_10m", "site_specificity"]
cfg = collections.defaultdict(dict)
for r in G: cfg[(r["model"], r["prompt"], r["input"])][r["id"]] = r
res = {"configs": []}
for (m, v, i), d in sorted(cfg.items()):
    rs = list(d.values())
    res["configs"].append({"model": m, "prompt": v, "input": i, "n": len(rs), "parse_rate": sum(int(r["parsed"]) for r in rs) / len(rs),
        "cost_usd": sum(float(r["cost_usd"]) for r in rs), "mean_in_tok": sum(int(r["in_tok"] or 0) for r in rs) / len(rs),
        "share_visible_submetre_yes": sum(r["visible_submetre"] == "yes" for r in rs) / len(rs),
        "share_site_specific": sum(r["site_specificity"] in ("address", "named_facility", "road_segment") for r in rs) / len(rs)})
# stability: v3/TS rep0 (grid) vs rep1, rep2
stab = {}
base = {(r["model"], r["id"]): r for r in G if r["prompt"] == "v3" and r["input"] == "TS"}
for m in sorted(set(r["model"] for r in S)):
    for f in F:
        same = []
        for r in S:
            if r["model"] != m: continue
            b = base.get((m, r["id"]))
            if b: same.append(r[f] == b[f])
        stab.setdefault(m, {})[f] = sum(same) / len(same) if same else None
res["stability_v3_TS_same_as_first_run"] = stab
# agreement between models (v3, TS) and between prompts (Sonnet 5.5, TS) on intervention_type
ids = sorted(set(r["id"] for r in G)); ms = sorted(set(r["model"] for r in G))
ag = {}
for m1, m2 in itertools.combinations(ms, 2):
    a = [cfg[(m1, "v3", "TS")].get(i, {}).get("intervention_type") for i in ids]; b = [cfg[(m2, "v3", "TS")].get(i, {}).get("intervention_type") for i in ids]
    ag[f"{m1} vs {m2}"] = stats.kappa(a, b)
res["model_model_kappa_intervention_v3_TS"] = ag
pv = {}
for p1, p2 in itertools.combinations(["v1", "v2", "v3", "v4"], 2):
    a = [cfg[("claude-sonnet-5-5", p1, "TS")].get(i, {}).get("intervention_type") for i in ids]; b = [cfg[("claude-sonnet-5-5", p2, "TS")].get(i, {}).get("intervention_type") for i in ids]
    pv[f"{p1} vs {p2}"] = stats.kappa(a, b)
res["prompt_prompt_kappa_intervention_sonnet_TS"] = pv
ti = {}
for m in ms:
    a = [cfg[(m, "v3", "TS")].get(i, {}).get("site_specificity") for i in ids]; b = [cfg[(m, "v3", "T")].get(i, {}).get("site_specificity") for i in ids]
    ti[m] = stats.kappa(a, b)
res["title_vs_titlesummary_kappa_site_specificity_v3"] = ti
json.dump(res, open("data/derived/model_agreement.json", "w"), indent=1)
print(json.dumps({k: v for k, v in res.items() if k != "configs"}, indent=1))
for c in res["configs"]: print(c["model"][:18], c["prompt"], c["input"], round(c["parse_rate"], 2), round(c["cost_usd"], 3), round(c["share_visible_submetre_yes"], 2), round(c["share_site_specific"], 2))
