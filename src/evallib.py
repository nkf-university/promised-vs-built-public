"""Shared scoring helpers for the text step (human sheets vs. model output)."""
import csv, sys, math, random, collections
sys.path.insert(0, "src"); import stats
FIELDS = ["intervention_type", "new_footprint", "visible_submetre", "visible_10m", "multi_site", "site_specificity"]
SPECIFIC = {"address", "named_facility", "road_segment"}
def derive(r):
    """Two binary labels the pipeline acts on. Missing inputs give a missing label, never a guess."""
    d = dict(r)
    nf, vs, sp = (r.get("new_footprint") or ""), (r.get("visible_submetre") or ""), (r.get("site_specificity") or "")
    d["checkable"] = "" if not (nf and vs) else ("yes" if nf == "yes" and vs == "yes" else "no")
    d["site_named"] = "" if not sp else ("yes" if sp in SPECIFIC else "no")
    return d
ALL = FIELDS + ["checkable", "site_named"]
def human(c):
    return {r["id"]: derive(r) for r in csv.DictReader(open(f"human/clean/coder_{c}.csv"))}
def norm(v):
    if v is None: return ""
    s = str(v).strip().lower()
    return "" if s in ("none", "null", "nan") else s
def model_rows(path):
    out = []
    for r in csv.DictReader(open(path)):
        for f in FIELDS: r[f] = norm(r.get(f))
        out.append(derive(r))
    return out
def score(ref, pred, ids, field, B=2000, seed=20261220):
    """ref, pred: dicts id -> row. Items where the reference is missing are dropped and counted;
    a missing prediction counts as an error (it is never dropped)."""
    use = [i for i in ids if ref.get(i, {}).get(field)]
    a = [ref[i][field] for i in use]; b = [(pred.get(i) or {}).get(field) or "__missing__" for i in use]
    n = len(use)
    if n == 0: return {"n": 0}
    acc = sum(x == y for x, y in zip(a, b)) / n
    k = stats.kappa(a, b); rng = random.Random(seed); ks = []
    for _ in range(B):
        s = [rng.randrange(n) for _ in range(n)]; kk = stats.kappa([a[j] for j in s], [b[j] for j in s])
        if not math.isnan(kk): ks.append(kk)
    ks.sort()
    return {"n": n, "n_ref_missing": len(ids) - n, "n_pred_missing": sum(y == "__missing__" for y in b), "acc": acc, "kappa": k,
            "lo": ks[int(.025 * len(ks))] if ks else float("nan"), "hi": ks[int(.975 * len(ks)) - 1] if ks else float("nan"), "f1": stats.macro_f1(a, b)}
def boot_diff(ref, p1, p2, ids, field, B=2000, seed=20261220):
    """Paired bootstrap of kappa(ref, p1) - kappa(ref, p2) over items."""
    use = [i for i in ids if ref.get(i, {}).get(field)]
    a = [ref[i][field] for i in use]; b1 = [(p1.get(i) or {}).get(field) or "__missing__" for i in use]; b2 = [(p2.get(i) or {}).get(field) or "__missing__" for i in use]
    n = len(use); rng = random.Random(seed); ds = []
    for _ in range(B):
        s = [rng.randrange(n) for _ in range(n)]
        k1 = stats.kappa([a[j] for j in s], [b1[j] for j in s]); k2 = stats.kappa([a[j] for j in s], [b2[j] for j in s])
        if not (math.isnan(k1) or math.isnan(k2)): ds.append(k1 - k2)
    ds.sort(); d = stats.kappa(a, b1) - stats.kappa(a, b2)
    return {"n": n, "diff": d, "lo": ds[int(.025 * len(ds))], "hi": ds[int(.975 * len(ds)) - 1]}
