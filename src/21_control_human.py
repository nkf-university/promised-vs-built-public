"""Image step against the human labels (plan: prompts/vision/ITERATION_PLAN.md).
  run  : new vision runs on all control sites: p1c (p1, circle drawn), p3 (human instructions, circle drawn)
  eval : human-human agreement, first (model-made) labels vs. human labels, and every detector's 2 x 2 table
         against the human labels. Writes data/derived/control_human_eval.json."""
import sys, csv, json, os, base64, random, collections
sys.path.insert(0, "src"); import llm, stats
from PIL import Image, ImageDraw
from concurrent.futures import ThreadPoolExecutor
P = {p["site_id"]: p for p in json.load(open("control/points_used.json"))}
VP = {v: open(f"prompts/vision/{v}.txt").read() for v in ("p1", "p2", "p3")}
def circled(src, dst):
    if os.path.exists(dst): return dst
    im = Image.open(src).convert("RGB"); w = im.size[0]; r = 60 / 160 * w
    ImageDraw.Draw(im).ellipse([w / 2 - r, w / 2 - r, w / 2 + r, w / 2 + r], outline=(255, 255, 0), width=2)
    os.makedirs(os.path.dirname(dst), exist_ok=True); im.save(dst, quality=90); return dst
def img(path): return {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": base64.b64encode(open(path, "rb").read()).decode()}}
def vision(key, model, vname, d0, d1, f0, f1, tag):
    """vname: p1c or p3; both get crops with the circle drawn."""
    text = VP["p1" if vname == "p1c" else vname].replace("{date0}", d0).replace("{date1}", d1)
    content = [{"type": "text", "text": "Image 1:"}, img(f0), {"type": "text", "text": "Image 2:"}, img(f1), {"type": "text", "text": text}]
    r = llm.call(model, content, tag, temperature=0.0, max_tokens=3000 if "opus" in model else (1000 if "sonnet" in model else 400), meta={"site": key, "vprompt": vname})
    p = llm.parse_json(r["reply"]) or {}
    ans = p.get("change") if vname == "p1c" else {"built": "yes", "unchanged": "no", "unusable": "unusable"}.get(p.get("label"), p.get("label"))
    return {"site_id": key, "model": model, "vprompt": vname, "change": ans, "confidence": p.get("confidence"), "note": p.get("note"), "cost_usd": r["cost_usd"], "parsed": int(bool(p)), "date_utc": r["date_utc"]}
RUNS = [("claude-sonnet-5-5", "p1c"), ("claude-sonnet-5-5", "p3"), ("claude-haiku-5-5", "p1c"), ("claude-haiku-5-5", "p3"), ("claude-opus-5-5", "p3")]
def run():
    jobs = []
    for s, p in P.items():
        f0 = circled(f"control/tiles/{s}_t0.jpg", f"control/tiles_c/{s}_t0.jpg"); f1 = circled(f"control/tiles/{s}_t1.jpg", f"control/tiles_c/{s}_t1.jpg")
        jobs += [(s, m, v, p["t0"]["date"], p["t1"]["date"], f0, f1, "control_vision_v2") for m, v in RUNS]
    with ThreadPoolExecutor(8) as ex: V = list(ex.map(lambda a: vision(*a), jobs))
    with open("data/derived/control_vision_v2.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(V[0].keys())); w.writeheader(); w.writerows(V)
    print("vision v2", len(V), "parsed", sum(x["parsed"] for x in V), "cost", round(sum(x["cost_usd"] for x in V), 3), "total", round(llm.spent(), 3))
def kap(pairs):
    a, b = [x for x, _ in pairs], [y for _, y in pairs]
    return {"n": len(pairs), "agree": sum(x == y for x, y in pairs) / len(pairs), "kappa": stats.kappa(a, b), "ci": stats.boot_kappa(a, b, B=2000)}
def evaluate():
    M = {r["site_id"]: r for r in csv.DictReader(open("human/clean/control_pairs_packet_M.csv"))}
    N = {r["site_id"]: r for r in csv.DictReader(open("human/clean/control_pairs_packet_N.csv"))}
    C = {r["site_id"]: {"B": "built", "U": "unchanged", "X": "unusable"}[r["label"]] for r in csv.DictReader(open("control/labels_claude.csv"))}
    both = sorted(set(M) & set(N)); sites = sorted(set(M) | set(N))
    out = {"n_sites": len(sites), "n_M": len(M), "n_N": len(N), "n_overlap": len(both),
           "labels_M": dict(collections.Counter(r["label"] for r in M.values())), "labels_N": dict(collections.Counter(r["label"] for r in N.values()))}
    out["human_human"] = kap([(M[s]["label"], N[s]["label"]) for s in both])
    ub = [(M[s]["label"], N[s]["label"]) for s in both if "unusable" not in (M[s]["label"], N[s]["label"])]
    out["human_human_usable"] = kap(ub)
    ref = {}; disagree = []
    for s in sites:
        labs = {x[s]["label"] for x in (M, N) if s in x}
        if len(labs) == 1: ref[s] = labs.pop()
        else: disagree.append(s)
    out["n_disagree"] = len(disagree); out["disagree_sites"] = disagree
    out["ref_counts"] = dict(collections.Counter(ref.values()))
    out["first_labels_vs_M"] = kap([(C[s], M[s]["label"]) for s in M]); out["first_labels_vs_N"] = kap([(C[s], N[s]["label"]) for s in N])
    out["first_labels_vs_ref"] = kap([(C[s], ref[s]) for s in ref])
    out["first_vs_ref_table"] = {f"{h}|{c}": n for (h, c), n in collections.Counter((ref[s], C[s]) for s in ref).items()}
    use = [s for s in ref if ref[s] in ("built", "unchanged")]
    out["n_usable"] = len(use); out["n_built"] = sum(ref[s] == "built" for s in use); out["n_unchanged"] = sum(ref[s] == "unchanged" for s in use)
    out["first_labels_built_share_on_usable"] = sum(C[s] == "built" for s in use) / len(use)
    # the random halves of the first evaluation (src/11_control_eval.py), restricted to human-labelled sites
    L = sorted(s for s in C if C[s] in ("built", "unchanged")); rng = random.Random(20261219); rng.shuffle(L)
    cal0 = set(L[: len(L) // 2])
    cal = [s for s in use if s in cal0]; hold = [s for s in use if s not in cal0]
    out["n_cal"], out["n_hold"] = len(cal), len(hold)
    def table(pred, subset, truth=ref):
        tp = sum(truth[i] == "built" and pred.get(i) is True for i in subset); fn = sum(truth[i] == "built" and pred.get(i) is not True for i in subset)
        tn = sum(truth[i] == "unchanged" and pred.get(i) is not True for i in subset); fp = sum(truth[i] == "unchanged" and pred.get(i) is True for i in subset)
        se, sp = stats.wilson(tp, tp + fn), stats.wilson(tn, tn + fp)
        a = ["built" if pred.get(i) is True else "unchanged" for i in subset]; b = [truth[i] for i in subset]
        return {"tp": tp, "fn": fn, "tn": tn, "fp": fp, "sens": se, "spec": sp, "bal_acc": (se[0] + sp[0]) / 2 if tp + fn and tn + fp else None,
                "kappa": stats.kappa(a, b), "kappa_ci": stats.boot_kappa(a, b, B=2000), "n_no_answer": sum(1 for i in subset if i not in pred)}
    preds = {}
    for v in csv.DictReader(open("data/derived/control_vision.csv")):
        preds.setdefault((v["model"], v["vprompt"]), {})[v["site_id"]] = (v["change"] == "yes")
    V2 = list(csv.DictReader(open("data/derived/control_vision_v2.csv")))
    for v in V2: preds.setdefault((v["model"], v["vprompt"]), {})[v["site_id"]] = (v["change"] == "yes")
    costs = collections.defaultdict(float); answers = collections.defaultdict(collections.Counter)
    for src in ("control_vision", "control_vision_v2"):
        for v in csv.DictReader(open(f"data/derived/{src}.csv")):
            costs[(v["model"], v["vprompt"])] += float(v["cost_usd"]); answers[(v["model"], v["vprompt"])][v["change"] or "none"] += 1
    s2 = {r["site_id"]: float(r["delta_local"]) for r in csv.DictReader(open("data/derived/control_s2.csv")) if r.get("delta_local") not in (None, "")}
    thr = json.load(open("data/derived/control_eval.json"))["methods"]["S2_delta_local"]["threshold"]
    preds[("sentinel2", "delta")] = {s: v > thr for s, v in s2.items()}
    out["methods"] = {}
    for (m, v), pr in sorted(preds.items()):
        n_sites = sum(answers[(m, v)].values()) or len(pr)
        d = {"calibration": table(pr, cal), "holdout": table(pr, hold), "all": table(pr, use), "cost_usd": costs.get((m, v), 0.0), "cents_per_site": 100 * costs.get((m, v), 0.0) / max(1, n_sites),
             "answers": dict(answers.get((m, v), {})),
             "vs_first_labels_same_sites": table(pr, [s for s in use if C[s] in ("built", "unchanged")], truth=C)}
        if m == "sentinel2":
            pos = [s2[s] for s in use if s in s2 and ref[s] == "built"]; neg = [s2[s] for s in use if s in s2 and ref[s] == "unchanged"]
            d["auc"] = sum((p > n) + 0.5 * (p == n) for p in pos for n in neg) / (len(pos) * len(neg)); d["threshold"] = thr
        out["methods"][f"{m}|{v}"] = d
    # each human packet against the reference-free comparison: a labeller vs. the other on the overlap, as 2 x 2
    hh = [(M[s]["label"], N[s]["label"]) for s in both if "unusable" not in (M[s]["label"], N[s]["label"])]
    out["human_as_detector"] = {"n": len(hh), "agree": sum(a == b for a, b in hh) / len(hh)}
    # best detector vs. each packet separately, and on the overlap where both people agree
    cand = {k: v for k, v in out["methods"].items() if k.split("|")[0] != "sentinel2"}
    best = sorted(cand, key=lambda k: (-(round(cand[k]["calibration"]["bal_acc"] or 0, 2)), cand[k]["cents_per_site"]))
    top = max(cand[k]["calibration"]["bal_acc"] or 0 for k in cand)
    tied = [k for k in cand if (cand[k]["calibration"]["bal_acc"] or 0) >= top - 0.02]
    win = min(tied, key=lambda k: cand[k]["cents_per_site"]); out["winner"] = win; out["tied"] = tied
    pw = preds[tuple(win.split("|"))]
    for name, X in (("M", M), ("N", N)):
        u = [s for s in X if X[s]["label"] in ("built", "unchanged")]
        out[f"winner_vs_{name}"] = table(pw, u, truth={s: X[s]["label"] for s in u})
    ov = [s for s in both if M[s]["label"] == N[s]["label"] and M[s]["label"] in ("built", "unchanged")]
    out["winner_on_overlap_agreed"] = table(pw, ov)
    json.dump(out, open("data/derived/control_human_eval.json", "w"), indent=1)
    print("sites", len(sites), "overlap", len(both), "human-human", out["human_human"], "usable only", out["human_human_usable"])
    print("first labels vs ref", out["first_labels_vs_ref"], out["first_vs_ref_table"])
    print("usable", len(use), "built", out["n_built"], "unchanged", out["n_unchanged"], "cal", len(cal), "hold", len(hold), "disagree", disagree)
    for k, d in out["methods"].items():
        a, c, h = d["all"], d["calibration"], d["holdout"]
        print(f"{k:34s} all se {a['sens'][0]:.2f} sp {a['spec'][0]:.2f} bal {a['bal_acc']:.2f} k {a['kappa']:.2f} [{a['kappa_ci'][0]:.2f},{a['kappa_ci'][1]:.2f}] | cal bal {c['bal_acc']:.2f} | hold se {h['sens'][0]:.2f} sp {h['spec'][0]:.2f} bal {h['bal_acc']:.2f} | c/site {d['cents_per_site']:.3f} | {d['answers']}")
    print("winner", win, "tied", tied)
if __name__ == "__main__":
    if sys.argv[1] == "run": run()
    evaluate()
