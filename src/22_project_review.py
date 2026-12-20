"""RQ4 with the two human reviews of the 31 main-sample projects.
  run  : new vision configurations on all project pairs (crops with the circle drawn)
  eval : reviewer agreement, what the reviews say about the 31, detector vs. reviewers, the first flag review
         vs. reviewers, and the zero-case bound. Writes data/derived/project_review_eval.json."""
import sys, csv, json, os, collections, importlib
sys.path.insert(0, "src"); import llm, stats
ch = importlib.import_module("21_control_human")
from concurrent.futures import ThreadPoolExecutor
RUNS = [("claude-sonnet-5-5", "p1c"), ("claude-sonnet-5-5", "p3"), ("claude-haiku-5-5", "p3"), ("claude-opus-5-5", "p3")]
def run():
    R = [r for r in json.load(open("data/derived/project_images.json")) if r["t0"] and r["t1"] and r["t0"]["date"] < r["t1"]["date"]]
    jobs = []
    for r in R:
        f0 = ch.circled(f"projects_tiles/{r['id']}_t0.jpg", f"projects_tiles_c/{r['id']}_t0.jpg"); f1 = ch.circled(f"projects_tiles/{r['id']}_t1.jpg", f"projects_tiles_c/{r['id']}_t1.jpg")
        jobs += [(r["id"], m, v, r["t0"]["date"], r["t1"]["date"], f0, f1, "project_vision_v2") for m, v in RUNS]
    with ThreadPoolExecutor(8) as ex: V = list(ex.map(lambda a: ch.vision(*a), jobs))
    with open("data/derived/project_vision_v2.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(V[0].keys())); w.writeheader(); w.writerows(V)
    print("project vision v2", len(V), "parsed", sum(x["parsed"] for x in V), "cost", round(sum(x["cost_usd"] for x in V), 3), "total", round(llm.spent(), 3))
def kap(a, b): return {"n": len(a), "agree": sum(x == y for x, y in zip(a, b)) / len(a), "kappa": stats.kappa(a, b), "ci": stats.boot_kappa(a, b, B=2000)}
def evaluate():
    R1 = {r["id"]: r for r in csv.DictReader(open("human/clean/project_review_R1.csv"))}
    R2 = {r["id"]: r for r in csv.DictReader(open("human/clean/project_review_R2.csv"))}
    ids = list(R1); assert ids == list(R2)
    out = {"n": len(ids)}
    out["site_agreement"] = kap([R1[i]["site"] for i in ids], [R2[i]["site"] for i in ids])
    out["outcome_agreement"] = kap([R1[i]["outcome"] for i in ids], [R2[i]["outcome"] for i in ids])
    out["site_counts"] = {"R1": dict(collections.Counter(R1[i]["site"] for i in ids)), "R2": dict(collections.Counter(R2[i]["site"] for i in ids))}
    out["outcome_counts"] = {"R1": dict(collections.Counter(R1[i]["outcome"] for i in ids)), "R2": dict(collections.Counter(R2[i]["outcome"] for i in ids))}
    out["site_table"] = {f"{a}|{b}": n for (a, b), n in collections.Counter((R1[i]["site"], R2[i]["site"]) for i in ids).items()}
    out["outcome_table"] = {f"{a}|{b}": n for (a, b), n in collections.Counter((R1[i]["outcome"], R2[i]["outcome"]) for i in ids).items()}
    out["map_lookup"] = {"R1": sum(R1[i]["map_lookup"] == "yes" for i in ids), "R2": sum(R2[i]["map_lookup"] == "yes" for i in ids)}
    both_on = [i for i in ids if R1[i]["site"] == "on_site" and R2[i]["site"] == "on_site"]
    one_on = [i for i in ids if (R1[i]["site"] == "on_site") != (R2[i]["site"] == "on_site")]
    both_off = [i for i in ids if R1[i]["site"] == "off_site" and R2[i]["site"] == "off_site"]
    out["n_both_on_site"], out["n_one_on_site"], out["n_both_off_site"] = len(both_on), len(one_on), len(both_off)
    out["n_none_on_site"] = sum(1 for i in ids if R1[i]["site"] != "on_site" and R2[i]["site"] != "on_site")
    out["both_on_outcomes"] = {f"{a}|{b}": n for (a, b), n in collections.Counter((R1[i]["outcome"], R2[i]["outcome"]) for i in both_on).items()}
    out["n_both_promised_visible"] = sum(R1[i]["outcome"] == "promised_visible" and R2[i]["outcome"] == "promised_visible" for i in ids)
    out["n_any_promised_visible"] = sum("promised_visible" in (R1[i]["outcome"], R2[i]["outcome"]) for i in ids)
    out["n_both_on_and_both_promised"] = sum(R1[i]["outcome"] == "promised_visible" and R2[i]["outcome"] == "promised_visible" for i in both_on)
    out["n_both_on_and_any_promised"] = sum("promised_visible" in (R1[i]["outcome"], R2[i]["outcome"]) for i in both_on)
    out["n_both_on_and_both_cant_tell"] = sum(R1[i]["outcome"] == "cant_tell" and R2[i]["outcome"] == "cant_tell" for i in both_on)
    def cand(R, i): return R[i]["site"] == "on_site" and R[i]["outcome"] == "no_visible_change"
    out["n_candidate_both"] = sum(cand(R1, i) and cand(R2, i) for i in ids)
    one = [i for i in ids if cand(R1, i) != cand(R2, i)]
    out["candidate_one_reviewer"] = [{"id": i, "item": R1[i]["item"], "R1": [R1[i]["site"], R1[i]["outcome"]], "R2": [R2[i]["site"], R2[i]["outcome"]]} for i in one]
    out["n_candidate_one"] = len(one)
    out["n_both_no_visible_change"] = sum(R1[i]["outcome"] == "no_visible_change" and R2[i]["outcome"] == "no_visible_change" for i in ids)
    out["both_no_change_sites"] = {f"{R1[i]['site']}|{R2[i]['site']}": 0 for i in ids if R1[i]["outcome"] == "no_visible_change" and R2[i]["outcome"] == "no_visible_change"}
    for i in ids:
        if R1[i]["outcome"] == "no_visible_change" and R2[i]["outcome"] == "no_visible_change": out["both_no_change_sites"][f"{R1[i]['site']}|{R2[i]['site']}"] += 1
    n = len(both_on); out["zero_bound_both_on"] = stats.zero_bound(n) if n and out["n_candidate_both"] == 0 else None
    # detectors on the 31
    V = collections.defaultdict(dict)
    for src in ("project_vision", "project_vision_v2"):
        for v in csv.DictReader(open(f"data/derived/{src}.csv")): V[(v["model"], v["vprompt"])][v["site_id"]] = v["change"]
    def human_change(R, i): return {"promised_visible": "yes", "other_construction_only": "yes", "no_visible_change": "no"}.get(R[i]["outcome"])
    hb = [i for i in ids if human_change(R1, i) and human_change(R2, i)]
    out["reviewers_change_agreement"] = kap([human_change(R1, i) for i in hb], [human_change(R2, i) for i in hb])
    out["detectors"] = {}
    for k, pr in sorted(V.items()):
        d = {"n_flag_no_change": sum(pr.get(i) != "yes" for i in ids), "answers": dict(collections.Counter(pr.get(i) or "none" for i in ids))}
        for name, R in (("R1", R1), ("R2", R2)):
            u = [i for i in ids if human_change(R, i)]
            tp = sum(human_change(R, i) == "yes" and pr.get(i) == "yes" for i in u); fn = sum(human_change(R, i) == "yes" and pr.get(i) != "yes" for i in u)
            tn = sum(human_change(R, i) == "no" and pr.get(i) != "yes" for i in u); fp = sum(human_change(R, i) == "no" and pr.get(i) == "yes" for i in u)
            d[name] = {"n": len(u), "tp": tp, "fn": fn, "tn": tn, "fp": fp, "sens": stats.wilson(tp, tp + fn), "spec": stats.wilson(tn, tn + fp),
                       "kappa": stats.kappa(["yes" if pr.get(i) == "yes" else "no" for i in u], [human_change(R, i) for i in u]),
                       "kappa_ci": stats.boot_kappa(["yes" if pr.get(i) == "yes" else "no" for i in u], [human_change(R, i) for i in u], B=2000)}
        bp = [i for i in ids if R1[i]["outcome"] == "promised_visible" and R2[i]["outcome"] == "promised_visible"]
        d["yes_on_both_promised"] = [sum(pr.get(i) == "yes" for i in bp), len(bp)]
        bn = [i for i in ids if R1[i]["outcome"] == "no_visible_change" and R2[i]["outcome"] == "no_visible_change"]
        d["yes_on_both_no_change"] = [sum(pr.get(i) == "yes" for i in bn), len(bn)]
        out["detectors"]["|".join(k)] = d
    # the first review of the 11 flags (made from the image pairs before the human review)
    rv = {r["id"]: r for r in csv.DictReader(open("data/derived/rq4_flag_review.csv"))}
    out["first_flag_review"] = [{"id": i, "item": R1[i]["item"], "first": rv[i]["review"], "R1": [R1[i]["site"], R1[i]["outcome"]], "R2": [R2[i]["site"], R2[i]["outcome"]]} for i in ids if i in rv]
    off = [x for x in out["first_flag_review"] if x["first"] == "off_site"]
    out["first_off_site_confirmed"] = {"n": len(off), "R1_off": sum(x["R1"][0] == "off_site" for x in off), "R2_off": sum(x["R2"][0] == "off_site" for x in off), "both_off": sum(x["R1"][0] == "off_site" and x["R2"][0] == "off_site" for x in off),
                                       "any_off": sum("off_site" in (x["R1"][0], x["R2"][0]) for x in off)}
    F = {f["id"]: f for f in csv.DictReader(open("data/derived/frame.csv"))}
    out["items"] = [{"item": R1[i]["item"], "id": i, "title": F[i]["label_en"][:90], "R1": [R1[i]["site"], R1[i]["outcome"]], "R2": [R2[i]["site"], R2[i]["outcome"]],
                     "sonnet_p1": V[("claude-sonnet-5-5", "p1")].get(i), "sonnet_p1c": V[("claude-sonnet-5-5", "p1c")].get(i), "haiku_p3": V[("claude-haiku-5-5", "p3")].get(i), "opus_p3": V[("claude-opus-5-5", "p3")].get(i)} for i in ids]
    json.dump(out, open("data/derived/project_review_eval.json", "w"), indent=1)
    for k in ("site_agreement", "outcome_agreement", "site_counts", "outcome_counts", "site_table", "n_both_on_site", "n_one_on_site", "n_both_off_site", "n_none_on_site", "both_on_outcomes", "n_both_promised_visible", "n_any_promised_visible",
              "n_both_on_and_both_promised", "n_both_on_and_any_promised", "n_candidate_both", "n_candidate_one", "candidate_one_reviewer", "n_both_no_visible_change", "both_no_change_sites", "zero_bound_both_on", "map_lookup", "first_off_site_confirmed"): print(k, out[k])
    for k, d in out["detectors"].items(): print(k, "flags", d["n_flag_no_change"], "| R1 se %.2f sp %.2f k %.2f n %d" % (d["R1"]["sens"][0], d["R1"]["spec"][0], d["R1"]["kappa"], d["R1"]["n"]), "| R2 se %.2f sp %.2f k %.2f n %d" % (d["R2"]["sens"][0], d["R2"]["spec"][0], d["R2"]["kappa"], d["R2"]["n"]), "| yes on both-promised", d["yes_on_both_promised"], "| yes on both-no-change", d["yes_on_both_no_change"])
    for x in out["first_flag_review"]: print(x)
if __name__ == "__main__":
    if sys.argv[1] == "run": run()
    evaluate()
