"""Control-set evaluation: 2 x 2 tables, sensitivity (built sites flagged), specificity (unchanged sites not
flagged), balanced accuracy, with Wilson CIs. Sentinel-2 threshold chosen on a random half (seed fixed)
by balanced accuracy and reported on the other half; vision LLM needs no threshold ('yes' = change,
'no'/'unclear' = no change). Labels: Claude pre-labels (audit pending); high/medium-confidence subset as robustness."""
import sys, csv, json, random
sys.path.insert(0, "src"); import stats
L = {l["site_id"]: l for l in csv.DictReader(open("control/labels_claude.csv")) if l["label"] in ("B", "U")}
S2 = {r["site_id"]: r for r in csv.DictReader(open("data/derived/control_s2.csv"))}
V = list(csv.DictReader(open("data/derived/control_vision.csv"))) if __import__("os").path.exists("data/derived/control_vision.csv") else []
ids = sorted(L); rng = random.Random(20261219); rng.shuffle(ids)
cal, hold = set(ids[: len(ids) // 2]), set(ids[len(ids) // 2:])
def table(pred, subset):
    tp = sum(1 for i in subset if L[i]["label"] == "B" and pred.get(i) is True); fn = sum(1 for i in subset if L[i]["label"] == "B" and pred.get(i) is False)
    tn = sum(1 for i in subset if L[i]["label"] == "U" and pred.get(i) is False); fp = sum(1 for i in subset if L[i]["label"] == "U" and pred.get(i) is True)
    se, sp = stats.wilson(tp, tp + fn), stats.wilson(tn, tn + fp)
    return {"tp": tp, "fn": fn, "tn": tn, "fp": fp, "sens": se, "spec": sp, "bal_acc": (se[0] + sp[0]) / 2 if tp + fn and tn + fp else None, "n_missing": sum(1 for i in subset if pred.get(i) is None)}
out = {"n_built": sum(L[i]["label"] == "B" for i in ids), "n_unchanged": sum(L[i]["label"] == "U" for i in ids), "methods": {}}
for metric in ("delta_local", "delta_disc"):
    val = {i: float(S2[i][metric]) for i in ids if i in S2 and S2[i].get(metric) not in (None, "")}
    best = None
    for t in sorted(set(round(v, 3) for v in val.values())):
        tb = table({i: val[i] > t for i in val}, cal)
        if tb["bal_acc"] is not None and (best is None or tb["bal_acc"] > best[1]): best = (t, tb["bal_acc"])
    thr = best[0]; pred = {i: val[i] > thr for i in val}
    # AUC on all sites
    pos = [val[i] for i in val if L[i]["label"] == "B"]; neg = [val[i] for i in val if L[i]["label"] == "U"]
    auc = sum((p > n) + 0.5 * (p == n) for p in pos for n in neg) / (len(pos) * len(neg))
    out["methods"][f"S2_{metric}"] = {"threshold": thr, "calibration": table(pred, cal), "holdout": table(pred, hold), "all": table(pred, set(ids)), "auc_all": auc}
for m in sorted(set(v["model"] for v in V)):
    for p in sorted(set(v["vprompt"] for v in V)):
        pred = {v["site_id"]: (v["change"] == "yes") for v in V if v["model"] == m and v["vprompt"] == p and v["parsed"] == "1"}
        out["methods"][f"vision_{m}_{p}"] = {"calibration": table(pred, cal), "holdout": table(pred, hold), "all": table(pred, set(ids)),
            "all_conf": table(pred, {i for i in ids if L[i]["confidence"] in ("high", "medium")}),
            "cost_usd": sum(float(v["cost_usd"]) for v in V if v["model"] == m and v["vprompt"] == p)}
json.dump(out, open("data/derived/control_eval.json", "w"), indent=1)
for k, v in out["methods"].items():
    a = v["all"]; h = v["holdout"]
    print(f"{k:38s} all: sens {a['sens'][0]:.2f} spec {a['spec'][0]:.2f} bal {a['bal_acc']:.2f} | holdout bal {h['bal_acc']:.2f} | {v.get('threshold', '')} auc {v.get('auc_all', '')}")
print("n built", out["n_built"], "n unchanged", out["n_unchanged"])
