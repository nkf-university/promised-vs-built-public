"""Frozen vs. production configuration on 300 random frame projects: how many projects would enter or leave
the image step if the frozen configuration had run on the frame. Writes data/derived/funnel_sensitivity.json."""
import sys, csv, json
sys.path.insert(0, "src"); import evallib as E, stats
FR = {m["id"]: m for m in E.model_rows("data/derived/llm_frame_sample_frozen.csv")}
PR = {m["id"]: m for m in E.model_rows("data/derived/llm_production.csv") if m["id"] in FR}
ids = list(FR); n = len(ids)
a = [PR[i]["checkable"] for i in ids]; b = [FR[i]["checkable"] for i in ids]
out = {"n": n, "production_yes": sum(x == "yes" for x in a), "frozen_yes": sum(x == "yes" for x in b), "both_yes": sum(x == "yes" and y == "yes" for x, y in zip(a, b)),
       "only_production": sum(x == "yes" and y != "yes" for x, y in zip(a, b)), "only_frozen": sum(x != "yes" and y == "yes" for x, y in zip(a, b)),
       "kappa_checkable": stats.kappa(a, b), "kappa_ci": stats.boot_kappa(a, b, B=2000),
       "kappa_type": stats.kappa([PR[i]["intervention_type"] for i in ids], [FR[i]["intervention_type"] for i in ids]),
       "production_share": stats.wilson(sum(x == "yes" for x in a), n), "frozen_share": stats.wilson(sum(x == "yes" for x in b), n),
       "cost_usd": sum(float(r["cost_usd"]) for r in csv.DictReader(open("data/derived/llm_frame_sample_frozen.csv")))}
out["frozen_cents_per_project"] = 100 * out["cost_usd"] / n
json.dump(out, open("data/derived/funnel_sensitivity.json", "w"), indent=1); print(out)
