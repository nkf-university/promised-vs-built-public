"""Text step, scored against the human sheets. Writes data/derived/text_eval.json.
Two team members coded the 60 projects by hand. Coder 1 (file coder_B) is the reference, because the selection
rule was fixed against it; coder 2 (file coder_A) gives the human-human agreement that the models are compared with.
Splits: dev (32) for everything that was tuned; test (28) for the frozen configuration, run once;
all 60 for the production configuration, which was fixed before any human label existed."""
import sys, csv, json, collections
sys.path.insert(0, "src"); import evallib as E, stats
A, B = E.human("A"), E.human("B")
gold = {g["id"]: g for g in csv.DictReader(open("data/derived/gold_sample.csv"))}
ALLIDS = list(gold); DEV = [i for i in gold if gold[i]["split"] == "dev"]; TEST = [i for i in gold if gold[i]["split"] == "test"]
SHORT = {"claude-haiku-5-5": "Haiku 5.5", "claude-haiku-4-5-20251001": "Haiku 4.5", "claude-sonnet-5-5": "Sonnet 5.5"}
# rows on which coder 2 was not fully blind: had seen information about coder 1's codes, or took outside advice (Appendix C)
EXPOSED = {1, 5, 6, 7, 8, 10, 12, 13, 14, 17, 19, 20, 22, 25, 27, 29, 30, 33, 34, 36, 38, 42, 43, 44, 49, 50, 53, 57, 59, 60}
rowno = {r["id"]: int(r["row"]) for r in csv.DictReader(open("human/clean/coder_B.csv"))}
out = {"n_dev": len(DEV), "n_test": len(TEST)}
# ---- configurations on dev
cfg = collections.defaultdict(dict); cost = collections.defaultdict(list); parsed = collections.defaultdict(list)
def add(path, default_variant="P"):
    raw = list(csv.DictReader(open(path)))
    for r, m in zip(raw, E.model_rows(path)):
        k = (m["model"], m["prompt"], m["input"], r.get("variant") or default_variant)
        cfg[k][m["id"]] = m; cost[k].append(float(r["cost_usd"])); parsed[k].append(int(r["parsed"]))
add("data/derived/llm_dev_grid.csv"); add("data/derived/llm_iter_dev.csv")
S = collections.defaultdict(lambda: collections.defaultdict(list)); scost = collections.defaultdict(list)
for r, m in zip(csv.DictReader(open("data/derived/llm_stability.csv")), E.model_rows("data/derived/llm_stability.csv")):
    S[m["model"]][m["id"]].append(m); scost[m["model"]].append(float(r["cost_usd"]))
def vote(runs):
    v = {}
    for f in E.FIELDS:
        c = collections.Counter(x[f] for x in runs).most_common()
        v[f] = c[0][0] if (len(c) == 1 or c[0][1] > c[1][1]) else runs[0][f]
    return E.derive(v)
for m in S:
    k = (m, "v3", "TS", "V")
    for i in DEV: cfg[k][i] = vote([cfg[(m, "v3", "TS", "P")][i]] + S[m][i])
    cost[k] = [c * 3 for c in cost[(m, "v3", "TS", "P")]]; parsed[k] = [1]
def allowed(r, f):
    ok = {"multi_site": {"yes", "no"}, "new_footprint": {"yes", "no", "unclear"}, "visible_submetre": {"yes", "no", "unclear"}}
    return r[f] in ok[f]
rows = []
for k in sorted(cfg):
    d = {"model": k[0], "prompt": k[1], "input": k[2], "variant": k[3], "cents_per_project": 100 * sum(cost[k]) / len(cost[k]), "parse_rate": sum(parsed[k]) / len(parsed[k]),
         "out_of_schema_multi_site": sum(1 for i in DEV if not allowed(cfg[k][i], "multi_site")),
         "ext_as_rehab": sum(1 for i in DEV if B[i]["intervention_type"] == "building_extension" and cfg[k][i]["intervention_type"] == "building_rehabilitation"),
         "chk_fp": sum(1 for i in DEV if B[i]["checkable"] == "no" and cfg[k][i]["checkable"] == "yes"),
         "chk_fn": sum(1 for i in DEV if B[i]["checkable"] == "yes" and cfg[k][i]["checkable"] != "yes")}
    for f in E.ALL: d[f] = E.score(B, cfg[k], DEV, f)
    rows.append(d)
out["dev_configs"] = rows
# ---- hypotheses on dev (paired bootstrap over projects)
out["H1"] = {SHORT[m]: E.boot_diff(B, cfg[(m, "v3", "TS", "P")], cfg[(m, "v1", "TS", "P")], DEV, "intervention_type") for m in SHORT}
out["H1_checkable"] = {SHORT[m]: E.boot_diff(B, cfg[(m, "v3", "TS", "P")], cfg[(m, "v1", "TS", "P")], DEV, "checkable") for m in SHORT}
out["H2"] = {f: {SHORT[m]: E.boot_diff(B, cfg[(m, "v3", "TS", "P")], cfg[(m, "v3", "T", "P")], DEV, f) for m in SHORT} for f in ("site_specificity", "site_named", "checkable")}
out["iter_vs_v3"] = {v: {SHORT[m]: E.boot_diff(B, cfg[(m, v, "TS", "P")], cfg[(m, "v3", "TS", "P")], DEV, "checkable") for m in SHORT} for v in ("v5", "v6")}
out["settings_vs_v3"] = {s: {SHORT[m]: E.boot_diff(B, cfg[(m, "v3", "TS", s)], cfg[(m, "v3", "TS", "P")], DEV, "checkable") for m in SHORT if (m, "v3", "TS", s) in cfg} for s in ("S", "R", "V")}
# ---- sheets against each other
out["A_vs_B"] = {name: {f: E.score(B, A, ids, f) for f in E.ALL} for name, ids in (("all", ALLIDS), ("dev", DEV), ("test", TEST), ("not_exposed", [i for i in ALLIDS if rowno[i] not in EXPOSED]))}
out["n_not_exposed"] = sum(1 for i in ALLIDS if rowno[i] not in EXPOSED)
# ---- production and frozen configurations
PROD = {m["id"]: m for m in E.model_rows("data/derived/llm_production.csv") if m["id"] in gold}
FRO = {m["id"]: m for m in E.model_rows("data/derived/llm_test_frozen.csv")}
FRO_ALL = dict(FRO); FRO_ALL.update({i: cfg[("claude-sonnet-5-5", "v3", "TS", "R")][i] for i in DEV})
out["n_gold_in_production"] = len(PROD)
for name, ids in (("all", ALLIDS), ("dev", DEV), ("test", TEST)):
    out[f"production_vs_B_{name}"] = {f: E.score(B, PROD, ids, f) for f in E.ALL}
    out[f"production_vs_A_{name}"] = {f: E.score(A, PROD, ids, f) for f in E.ALL}
    out[f"frozen_vs_B_{name}"] = {f: E.score(B, FRO_ALL, ids, f) for f in E.ALL}
    out[f"frozen_vs_A_{name}"] = {f: E.score(A, FRO_ALL, ids, f) for f in E.ALL}
    out[f"diff_frozen_minus_production_{name}"] = {f: E.boot_diff(B, FRO_ALL, PROD, ids, f) for f in E.ALL}
    out[f"diff_production_minus_A_{name}"] = {f: E.boot_diff(B, PROD, A, ids, f) for f in E.ALL}
    out[f"diff_frozen_minus_A_{name}"] = {f: E.boot_diff(B, FRO_ALL, A, ids, f) for f in E.ALL}
def two_by_two(ref, pred, ids):
    tp = sum(ref[i]["checkable"] == "yes" and pred[i]["checkable"] == "yes" for i in ids); fn = sum(ref[i]["checkable"] == "yes" and pred[i]["checkable"] != "yes" for i in ids)
    fp = sum(ref[i]["checkable"] == "no" and pred[i]["checkable"] == "yes" for i in ids); tn = sum(ref[i]["checkable"] == "no" and pred[i]["checkable"] != "yes" for i in ids)
    return {"tp": tp, "fn": fn, "fp": fp, "tn": tn, "recall": stats.wilson(tp, tp + fn), "precision": stats.wilson(tp, tp + fp)}
out["filter_production_all"] = two_by_two(B, PROD, ALLIDS); out["filter_frozen_all"] = two_by_two(B, FRO_ALL, ALLIDS); out["filter_A_all"] = two_by_two(B, A, ALLIDS)
AGREED = {f: {i: B[i] for i in ALLIDS if B[i][f] and A[i][f] == B[i][f]} for f in ("checkable", "intervention_type")}
out["vs_agreed"] = {name: {f: E.score(AGREED[f], P, list(AGREED[f]), f) for f in AGREED} for name, P in (("production", PROD), ("frozen", FRO_ALL))}
out["vs_agreed_test"] = {name: {f: E.score(AGREED[f], P, [i for i in TEST if i in AGREED[f]], f) for f in AGREED} for name, P in (("production", PROD), ("frozen", FRO_ALL))}
out["filter_production_test"] = two_by_two(B, PROD, TEST); out["filter_frozen_test"] = two_by_two(B, FRO_ALL, TEST)
tok = list(csv.DictReader(open("data/derived/llm_test_frozen.csv")))
out["frozen_test_cost"] = sum(float(r["cost_usd"]) for r in tok); out["frozen_cents_per_project"] = 100 * out["frozen_test_cost"] / len(tok)
# disagreement lists for the appendix (test split, frozen and production)
dis = []
for i in ALLIDS:
    for name, P in (("production", PROD), ("frozen", FRO_ALL)):
        for f in ("checkable", "intervention_type"):
            if B[i][f] and P[i][f] != B[i][f]:
                dis.append({"id": i, "split": gold[i]["split"], "config": name, "field": f, "human_B": B[i][f], "sheet_A": A[i][f], "model": P[i][f],
                            "B_fields": [B[i]["intervention_type"], B[i]["new_footprint"], B[i]["visible_submetre"]],
                            "model_fields": [P[i]["intervention_type"], P[i]["new_footprint"], P[i]["visible_submetre"]], "title": gold[i]["label_en"][:110]})
out["disagreements"] = dis
json.dump(out, open("data/derived/text_eval.json", "w"), indent=1)
def show(d, fs=E.ALL): return " ".join(f"{f[:9]}={d[f]['kappa']:.2f}[{d[f]['lo']:.2f},{d[f]['hi']:.2f}]" for f in fs)
key = ["intervention_type", "checkable", "site_named", "new_footprint", "visible_submetre"]
for name in ("all", "test"):
    print(f"\n== {name}")
    print("A vs B         ", show(out["A_vs_B"][name], key))
    print("production vs B", show(out[f"production_vs_B_{name}"], key))
    print("frozen vs B    ", show(out[f"frozen_vs_B_{name}"], key))
    print("frozen-prod    ", {f: (round(out[f'diff_frozen_minus_production_{name}'][f]['diff'], 2), round(out[f'diff_frozen_minus_production_{name}'][f]['lo'], 2), round(out[f'diff_frozen_minus_production_{name}'][f]['hi'], 2)) for f in key[:3]})
    print("prod-A         ", {f: (round(out[f'diff_production_minus_A_{name}'][f]['diff'], 2), round(out[f'diff_production_minus_A_{name}'][f]['lo'], 2), round(out[f'diff_production_minus_A_{name}'][f]['hi'], 2)) for f in key[:3]})
print("vs agreed labels", {n: {f: (v[f]["n"], round(v[f]["acc"], 2), round(v[f]["kappa"], 2)) for f in v} for n, v in out["vs_agreed"].items()})
print("frozen vs A all", show(out["frozen_vs_A_all"], key)); print("production vs A all", show(out["production_vs_A_all"], key))
print("\nA vs B not exposed (n=%d)" % out["n_not_exposed"], show(out["A_vs_B"]["not_exposed"], key))
print("filter production all", out["filter_production_all"]); print("filter frozen all", out["filter_frozen_all"]); print("filter A all", out["filter_A_all"])
print("H1", {m: (round(v["diff"], 2), round(v["lo"], 2), round(v["hi"], 2)) for m, v in out["H1"].items()})
print("H2 spec", {m: (round(v["diff"], 2), round(v["lo"], 2), round(v["hi"], 2)) for m, v in out["H2"]["site_specificity"].items()})
print("accuracy: prod all", {f: round(out["production_vs_B_all"][f]["acc"], 2) for f in key}, "frozen test", {f: round(out["frozen_vs_B_test"][f]["acc"], 2) for f in key})
