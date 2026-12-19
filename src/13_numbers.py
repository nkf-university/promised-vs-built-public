"""Writes paper/numbers.tex and paper/tab_control_rows.tex from the outputs. No number in the paper is typed by hand."""
import csv, json, glob, statistics, collections, unicodedata, os, sys
sys.path.insert(0, "src"); import stats
M = {}
def pct(x, d=0): return f"{100*x:.{d}f}\\%"
def fmt(x, d=2): return f"{x:.{d}f}"
M["NAllProjects"] = f"{len(glob.glob('data/raw/details/*.json')):,}".replace(",", "{,}")
F = list(csv.DictReader(open("data/derived/frame.csv"))); M["NFrame"] = f"{len(F):,}".replace(",", "{,}")
G = list(csv.DictReader(open("data/derived/gold_sample.csv")))
M["NDev"] = str(sum(r["split"] == "dev" for r in G)); M["NTest"] = str(sum(r["split"] == "test" for r in G))
dg = list(csv.DictReader(open("data/derived/llm_dev_grid.csv"))); M["NDevCalls"] = str(len(dg))
M["CostDevGrid"] = fmt(sum(float(r["cost_usd"]) for r in dg))
ma = json.load(open("data/derived/model_agreement.json"))
M["MinParseRate"] = pct(min(c["parse_rate"] for c in ma["configs"]))
st = ma["stability_v3_TS_same_as_first_run"]
M["StabFlipHaiku"] = pct(1 - st["claude-haiku-5-5"]["intervention_type"]); M["StabFlipSonnet"] = pct(1 - st["claude-sonnet-5-5"]["intervention_type"])
M["StabFlipVisMax"] = pct(max(1 - st[m]["visible_submetre"] for m in st))
mm = ma["model_model_kappa_intervention_v3_TS"].values(); M["MMKappaMin"] = fmt(min(mm)); M["MMKappaMax"] = fmt(max(mm))
to = ma["title_vs_titlesummary_kappa_site_specificity_v3"]; M["TitleOnlyKappaHaiku"] = fmt(to["claude-haiku-5-5"]); M["TitleOnlyKappaSonnet"] = fmt(to["claude-sonnet-5-5"])
P = list(csv.DictReader(open("data/derived/llm_production.csv")))
M["CostProduction"] = fmt(sum(float(r["cost_usd"]) for r in P)); M["CostPerProjectCents"] = fmt(100 * sum(float(r["cost_usd"]) for r in P) / len(P), 3)
ct = collections.Counter(r["intervention_type"] for r in P)
M["NEquipment"] = f"{ct['equipment_only']:,}".replace(",", "{,}"); M["NEnergy"] = str(ct["energy_renovation"]); M["NRehab"] = str(ct["building_rehabilitation"])
vis = [r for r in P if r["visible_submetre"] == "yes" and r["new_footprint"] == "yes"]
M["NVisibleNew"] = str(len(vis)); M["PctVisibleNew"] = pct(len(vis) / len(P))
M["PctLLMSpecific"] = pct(sum(r["site_specificity"] in ("address", "named_facility", "road_segment") for r in vis) / len(vis))
Gc = list(csv.DictReader(open("data/derived/geocodes.csv"))); gv = [g for g in Gc if g["visible_new"] == "1"]
M["NSiteHits"] = str(sum(g["hit_level"] == "site" for g in gv)); M["NLocalityHits"] = str(sum(g["hit_level"] == "locality" for g in gv)); M["NNoHit"] = str(sum(g["hit_level"] == "none" for g in gv))
Pi = {r["id"]: r for r in P}
M["NMissNamedFacility"] = str(sum(1 for g in gv if g["hit_level"] != "site" and Pi[g["id"]]["site_specificity"] == "named_facility"))
cache = json.load(open("data/derived/geocode_cache.json"))
def norm(s): return unicodedata.normalize("NFKD", (s or "")).encode("ascii", "ignore").decode().lower().replace("county", "").replace("judetul", "").replace("municipiul", "").strip()
cm = set()
for g in gv:
    if g["hit_level"] != "site": continue
    a = (cache.get(g["query"]) or {}).get("address", {}); hc = norm(a.get("county") or a.get("state") or a.get("city"))
    lc = norm(Pi[g["id"]]["county"]) if Pi[g["id"]]["county"] not in ("None", "") else ""
    if lc and hc and (lc in hc or hc in lc): cm.add(g["id"])
json.dump(sorted(cm), open("data/derived/county_matched_ids.json", "w"))
M["NCountyMatch"] = str(len(cm))
d = sorted(float(g["dist_to_kohesio_m"]) for g in gv if g["id"] in cm and g["dist_to_kohesio_m"] not in ("", "None"))
M["MedianKohesioDistKm"] = fmt(statistics.median(d) / 1000, 1); M["PctKohesioFar"] = pct(sum(x > 1000 for x in d) / len(d)); M["PctKohesioFarTwenty"] = pct(sum(x > 20000 for x in d) / len(d))
pts = json.load(open("control/points_used.json")); L = list(csv.DictReader(open("control/labels_claude.csv")))
dc = json.load(open("control/draw_counts.json")); M["NControlDrawn"] = f"{dc['drawn']:,}".replace(",", "{,}"); M["NControlKept"] = str(len(pts)); M["NControlUsable"] = str(dc["usable"])
lc = collections.Counter(l["label"] for l in L); M["NControlBuilt"] = str(lc["B"]); M["NControlUnchanged"] = str(lc["U"]); M["NControlUnusable"] = str(lc["X"]); M["NControl"] = str(lc["B"] + lc["U"])
ce = json.load(open("data/derived/control_eval.json")); me = ce["methods"]
M["AUCSTwo"] = fmt(me["S2_delta_local"]["auc_all"])
M["BalSonnetPOneHold"] = fmt(me["vision_claude-sonnet-5-5_p1"]["holdout"]["bal_acc"]); M["BalSonnetPTwoHold"] = fmt(me["vision_claude-sonnet-5-5_p2"]["holdout"]["bal_acc"])
M["BalSonnetPOneCal"] = fmt(me["vision_claude-sonnet-5-5_p1"]["calibration"]["bal_acc"]); M["BalSonnetPTwoCal"] = fmt(me["vision_claude-sonnet-5-5_p2"]["calibration"]["bal_acc"])
c = me["vision_claude-sonnet-5-5_p1"]["calibration"]; M["NCalBuilt"] = str(c["tp"] + c["fn"])
best = max(me, key=lambda k: me[k]["holdout"]["bal_acc"] or 0)
M["ControlBestMethod"] = "Claude Sonnet~5.5 with the minimal vision prompt"; M["ControlBestBalAcc"] = fmt(me[best]["holdout"]["bal_acc"])
_h = me["vision_claude-sonnet-5-5_p1"]["holdout"]
M["NHoldBuilt"] = str(_h["tp"] + _h["fn"]); M["NHoldUnch"] = str(_h["tn"] + _h["fp"])
M["SensSonHold"] = fmt(_h["sens"][0]); M["SensSonHoldLo"] = fmt(_h["sens"][1]); M["SensSonHoldHi"] = fmt(_h["sens"][2])
names = {"S2_delta_local": "Sentinel-2 index, $\\Delta$ (disc net of ring)", "S2_delta_disc": "Sentinel-2 index, disc only",
         "vision_claude-haiku-5-5_p1": "Haiku 5.5, prompt p1", "vision_claude-haiku-5-5_p2": "Haiku 5.5, prompt p2",
         "vision_claude-sonnet-5-5_p1": "Sonnet 5.5, prompt p1", "vision_claude-sonnet-5-5_p2": "Sonnet 5.5, prompt p2"}
rows = []
for k in names:
    h = me[k]["holdout"]; a = me[k]["all"]
    rows.append(f"{names[k]} & {h['sens'][0]:.2f} [{h['sens'][1]:.2f}, {h['sens'][2]:.2f}] & {h['spec'][0]:.2f} [{h['spec'][1]:.2f}, {h['spec'][2]:.2f}] & {a['bal_acc']:.2f} \\\\")
open("paper/tab_control_rows.tex", "w").write("\n".join(rows) + "\n")
if os.path.exists("data/derived/results_rq4.json"):
    r = json.load(open("data/derived/results_rq4.json"))
    for k, v in r.items(): M[k] = v
M["TotalSpend"] = fmt(sum(json.loads(l).get("cost_usd", 0) for l in open("logs/llm_log.jsonl")))
M["NCallsTotal"] = f"{sum(1 for _ in open('logs/llm_log.jsonl')):,}".replace(",", "{,}")
for k in ["NProjChecked", "PctProjNoChange"]: M.setdefault(k, "\\pending{" + k + "}")
with open("paper/numbers.tex", "w") as f:
    for k, v in sorted(M.items()): f.write(f"\\newcommand{{\\{k}}}{{{v}}}\n")
print(len(M), "macros"); print({k: M[k] for k in list(M)[:60]})
