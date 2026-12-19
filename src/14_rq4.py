"""RQ4: share of projects (planned end <= 2023, new visible footprint, object-level site in the right county,
Wayback capture after the planned end) with no visible new structure at the site.
Main sample: the 'before' capture predates the planned start. Rogan-Gladen correction with the control-set
rates; Wilson intervals. 'No visible change' is a measurement outcome, not evidence of non-delivery."""
import sys, csv, json
sys.path.insert(0, "src"); import stats
R = {r["id"]: r for r in json.load(open("data/derived/project_images.json")) if r["t0"] and r["t1"] and r["t0"]["date"] < r["t1"]["date"]}
cm = set(json.load(open("data/derived/county_matched_ids.json")))
V = {(v["site_id"], v["vprompt"]): v for v in csv.DictReader(open("data/derived/project_vision.csv"))}
ce = json.load(open("data/derived/control_eval.json"))["methods"]
out = {}; rows = []
for name, ids in [("main", [i for i in R if i in cm and R[i]["t0_before_start"]]), ("all_pairs", [i for i in R if i in cm])]:
    for vp in ("p1", "p2"):
        pred = [V[(i, vp)]["change"] for i in ids if (i, vp) in V]
        n = len(pred); k = sum(p != "yes" for p in pred)
        p, lo, hi = stats.wilson(k, n)
        se = ce[f"vision_claude-sonnet-5-5_{vp}"]["all"]["sens"][0]; sp = ce[f"vision_claude-sonnet-5-5_{vp}"]["all"]["spec"][0]
        # prevalence of 'no change' (unchanged = negative class): observed share flagged unchanged = sp*q + (1-se)*(1-q)
        q = (p - (1 - se)) / (sp - (1 - se)) if sp - (1 - se) > 0 else float("nan")
        out[f"{name}_{vp}"] = {"n": n, "k_no_change": k, "share": p, "ci": [lo, hi], "rogan_gladen": max(0, min(1, q)), "sens": se, "spec": sp}
        if name == "main": rows += [{"id": i, "vprompt": vp, "change": V[(i, vp)]["change"]} for i in ids if (i, vp) in V]
json.dump(out, open("data/derived/results_rq4_detail.json", "w"), indent=1)
m1, m2, a1 = out["main_p1"], out["main_p2"], out["all_pairs_p1"]
mac = {"NProjChecked": str(m1["n"]), "NProjNoChangePOne": str(m1["k_no_change"]), "PctProjNoChange": f"{100*m1['share']:.0f}\\%",
       "PctProjNoChangeLo": f"{100*m1['ci'][0]:.0f}\\%", "PctProjNoChangeHi": f"{100*m1['ci'][1]:.0f}\\%",
       "PctProjNoChangeRG": f"{100*m1['rogan_gladen']:.0f}\\%", "PctProjNoChangePTwo": f"{100*m2['share']:.0f}\\%",
       "NProjAllPairs": str(a1["n"]), "PctProjNoChangeAll": f"{100*a1['share']:.0f}\\%",
       "NPairsTotal": str(len(R)), "NPairsBeforeStart": str(sum(R[i]["t0_before_start"] for i in R))}
json.dump(mac, open("data/derived/results_rq4.json", "w"), indent=1)
with open("data/derived/rq4_main_flags.csv", "w", newline="") as f:
    w = csv.DictWriter(f, ["id", "vprompt", "change"]); w.writeheader(); w.writerows(rows)
print(json.dumps(out, indent=1)); print(mac)
# Review of flagged sites (data/derived/rq4_flag_review.csv, by Claude, to be confirmed by a team member):
# off-site = geocoded point is not where the works are; ambiguous = right site, change hard to see.
import os
if os.path.exists("data/derived/rq4_flag_review.csv"):
    rv = list(csv.DictReader(open("data/derived/rq4_flag_review.csv")))
    off = sum(r["review"] == "off_site" for r in rv); amb = sum(r["review"] == "ambiguous_at_site" for r in rv)
    conf = sum(r["review"] == "no_change_at_site" for r in rv)
    n_eff = m1["n"] - off; ub = stats.zero_bound(n_eff) if conf == 0 else float("nan")
    se = ce["vision_claude-sonnet-5-5_p1"]["all"]["sens"][0]
    mac.update({"NFlagOffSite": str(off), "NFlagAmbiguous": str(amb), "NFlagConfirmed": str(conf), "NEffAtSite": str(n_eff),
                "UpperBoundNotBuilt": f"{100*ub:.0f}\\%", "UpperBoundNotBuiltAdj": f"{100*min(1, ub/se):.0f}\\%"})
    json.dump(mac, open("data/derived/results_rq4.json", "w"), indent=1); print("review", off, amb, conf, n_eff, ub)
