"""Human-human agreement on the 60 gold projects (run when coder_A.csv and coder_B.csv are complete)."""
import sys, csv, json
sys.path.insert(0, "src"); import stats
A = {r["id"]: r for r in csv.DictReader(open("coding/coder_A.csv"))}; B = {r["id"]: r for r in csv.DictReader(open("coding/coder_B.csv"))}
fields = ["intervention_type", "new_footprint", "visible_submetre", "visible_10m", "multi_site", "site_specificity"]
ids = [i for i in A if A[i]["CODE_intervention_type"] and B.get(i, {}).get("CODE_intervention_type")]
out = {"n_both_coded": len(ids)}
for f in fields:
    a = [A[i]["CODE_" + f].strip().lower() for i in ids]; b = [B[i]["CODE_" + f].strip().lower() for i in ids]
    out[f] = {"kappa": stats.kappa(a, b), "ci": stats.boot_kappa(a, b), "raw": sum(x == y for x, y in zip(a, b)) / max(1, len(ids))}
json.dump(out, open("data/derived/human_agreement.json", "w"), indent=1); print(json.dumps(out, indent=1))
