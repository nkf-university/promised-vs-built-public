"""Writes paper/numbers_final.tex and the generated table rows (paper/tabf_*.tex) from the evaluation outputs
of scripts 16 to 24 and from the call log. paper/numbers.tex (script 13, run on 19 December with the full
Kohesio download) stays as it is; nothing in the paper is typed by hand."""
import csv, json, collections, datetime, statistics, hashlib
T = json.load(open("data/derived/text_eval.json")); C = json.load(open("data/derived/control_human_eval.json"))
R = json.load(open("data/derived/project_review_eval.json")); L = json.load(open("data/derived/location_eval.json"))
FS = json.load(open("data/derived/funnel_sensitivity.json")); MA = json.load(open("data/derived/model_agreement.json"))
M = {}
def k2(x): return f"{x:.2f}"
def pct(x, d=0): return f"{100*x:.{d}f}\\%"
def esc(s): return str(s).replace("\u2014", "--").replace("\u2013", "--").replace("\\", "").replace("&", "\\&").replace("%", "\\%").replace("_", "\\_").replace("#", "\\#").replace("$", "\\$").replace("~", " ").replace("^", "")
def ci(d): return f"{d['kappa']:.2f} [{d['lo']:.2f}, {d['hi']:.2f}]"
def put(prefix, d):
    M[prefix] = k2(d["kappa"]); M[prefix + "Lo"] = k2(d["lo"]); M[prefix + "Hi"] = k2(d["hi"]); M[prefix + "N"] = str(d["n"]); M[prefix + "Acc"] = pct(d["acc"])
SHORT = {"claude-haiku-5-5": "Haiku 5.5", "claude-haiku-4-5-20251001": "Haiku 4.5", "claude-sonnet-5-5": "Sonnet 5.5", "claude-opus-5-5": "Opus 5.5", "sentinel2": "Sentinel-2"}
FN = {"intervention_type": "Type", "new_footprint": "Foot", "visible_submetre": "Vis", "visible_10m": "VisTen", "multi_site": "Multi", "site_specificity": "Spec", "checkable": "Chk", "site_named": "Site"}
# ---------------- text step
for f, n in FN.items():
    put("KAB" + n, T["A_vs_B"]["all"][f]); put("KProd" + n, T["production_vs_B_all"][f]); put("KFroAll" + n, T["frozen_vs_B_all"][f])
    put("KFroTest" + n, T["frozen_vs_B_test"][f]); put("KProdTest" + n, T["production_vs_B_test"][f]); put("KABTest" + n, T["A_vs_B"]["test"][f]); put("KABClean" + n, T["A_vs_B"]["not_exposed"][f])
M["NNotExposed"] = str(T["n_not_exposed"])
M["KABDevChk"] = k2(T["A_vs_B"]["dev"]["checkable"]["kappa"]); M["KABTestChk"] = k2(T["A_vs_B"]["test"]["checkable"]["kappa"])
M["UsdFrozenPerThousand"] = f"{10 * FS['frozen_cents_per_project']:.2f}"; M["UsdProdPerThousand"] = f"{1000 * sum(float(r['cost_usd']) for r in __import__('csv').DictReader(open('data/derived/llm_production.csv'))) / sum(1 for _ in open('data/derived/llm_production.csv')) :.2f}"
def sgn(x): return "0.00" if abs(x) < 0.005 else f"{x:+.2f}".replace("+", "$+$").replace("-", "$-$")
def putd(prefix, d): M[prefix] = sgn(d["diff"]); M[prefix + "Lo"] = f"{d['lo']:.2f}".replace("-", "$-$"); M[prefix + "Hi"] = f"{d['hi']:.2f}".replace("-", "$-$")
putd("DFroProdTestChk", T["diff_frozen_minus_production_test"]["checkable"]); putd("DFroProdAllChk", T["diff_frozen_minus_production_all"]["checkable"])
putd("DFroAAllChk", T["diff_frozen_minus_A_all"]["checkable"]); putd("DProdAAllChk", T["diff_production_minus_A_all"]["checkable"]); putd("DFroATestChk", T["diff_frozen_minus_A_test"]["checkable"])
putd("DFroProdAllType", T["diff_frozen_minus_production_all"]["intervention_type"]); putd("DProdATestChk", T["diff_production_minus_A_test"]["checkable"])
for nm, key in (("Prod", "filter_production_all"), ("Fro", "filter_frozen_all"), ("A", "filter_A_all"), ("FroTest", "filter_frozen_test"), ("ProdTest", "filter_production_test")):
    d = T[key]; M[nm + "TP"] = str(d["tp"]); M[nm + "FN"] = str(d["fn"]); M[nm + "FP"] = str(d["fp"]); M[nm + "TN"] = str(d["tn"])
    M[nm + "Recall"] = pct(d["recall"][0]); M[nm + "Precision"] = pct(d["precision"][0]); M[nm + "NPos"] = str(d["tp"] + d["fn"]); M[nm + "NFlag"] = str(d["tp"] + d["fp"])
for m, d in T["H1"].items(): putd("HOne" + m.split()[0] + {"5.5": "Five", "4.5": "Four"}[m.split()[1]], d)
for m, d in T["H2"]["site_specificity"].items(): putd("HTwo" + m.split()[0] + {"5.5": "Five", "4.5": "Four"}[m.split()[1]], d)
cfgs = {(c["model"], c["prompt"], c["input"], c["variant"]): c for c in T["dev_configs"]}
M["NDevConfigs"] = str(len(cfgs))
def dv(m, p, i="TS", v="P"): return cfgs[(m, p, i, v)]
MODELS = ["claude-haiku-5-5", "claude-haiku-4-5-20251001", "claude-sonnet-5-5"]
rows = []
desc = [("v1", "P", "Keys and allowed values only"), ("v2", "P", "v1 + role, purpose, definitions and cue words"), ("v3", "P", "v2 + three worked examples"),
        ("v4", "P", "v2 + an evidence key written first"), ("v5", "P", "v3 + instruction: an added extension decides the class"), ("v6", "P", "v3 + two contrasting examples for the same error"),
        ("v3", "S", "Output forced into a fixed schema"), ("v3", "R", "Model's built-in reasoning switched on"), ("v3", "V", "Majority vote of three runs")]
for p, v, text in desc:
    cells = []
    for m in MODELS:
        c = cfgs.get((m, p, "TS", v)); cells.append(k2(c["checkable"]["kappa"]) if c else "--")
    lab = p if v == "P" else {"S": "v3\\,+\\,schema", "R": "v3\\,+\\,reasoning", "V": "v3\\,+\\,vote"}[v]
    rows.append(f"{lab} & {text} & {cells[0]} & {cells[1]} & {cells[2]} \\\\")
    if p == "v6": rows.append("\\midrule")
open("paper/tabf_prompt_dev_rows.tex", "w").write("\n".join(rows) + "\n")
# full dev table for the appendix
rows = []
for c in sorted(T["dev_configs"], key=lambda c: (MODELS.index(c["model"]), c["input"] != "TS", c["prompt"], c["variant"])):
    setting = {"P": "", "S": " + schema", "R": " + reasoning", "V": " + vote"}[c["variant"]]
    rows.append(f"{SHORT[c['model']]} & {c['prompt']}{setting} & {'with summary' if c['input'] == 'TS' else 'title only'} & {c['intervention_type']['kappa']:.2f} & {c['new_footprint']['kappa']:.2f} & {c['visible_submetre']['kappa']:.2f} & "
                f"{c['checkable']['kappa']:.2f} [{c['checkable']['lo']:.2f}, {c['checkable']['hi']:.2f}] & {c['chk_fn']}/{c['chk_fp']} & {c['site_named']['kappa']:.2f} & {c['multi_site']['kappa']:.2f} & {c['out_of_schema_multi_site']} & {c['ext_as_rehab']} & {c['parse_rate']:.2f} & {c['cents_per_project']:.3f} \\\\")
open("paper/tabf_dev_full_rows.tex", "w").write("\n".join(rows) + "\n")
def kd(m, p, i="TS", v="P", f="checkable"): return k2(dv(m, p, i, v)[f]["kappa"])
M["KDevProdChk"] = kd("claude-haiku-5-5", "v3"); M["KDevHFourVTwoChk"] = kd("claude-haiku-4-5-20251001", "v2"); M["KDevFroChk"] = kd("claude-sonnet-5-5", "v3", v="R")
M["KDevSonVThreeChk"] = kd("claude-sonnet-5-5", "v3"); M["KDevHFiveVOneChk"] = kd("claude-haiku-5-5", "v1")
M["KDevHFourVTwoSite"] = kd("claude-haiku-4-5-20251001", "v2", f="site_named"); M["KDevFroSite"] = kd("claude-sonnet-5-5", "v3", v="R", f="site_named")
M["KDevHFiveSchemaChk"] = kd("claude-haiku-5-5", "v3", v="S"); M["KDevSonSchemaChk"] = kd("claude-sonnet-5-5", "v3", v="S"); M["KDevHFiveReasonChk"] = kd("claude-haiku-5-5", "v3", v="R")
M["KDevHFiveVFiveChk"] = kd("claude-haiku-5-5", "v5"); M["KDevHFiveVSixChk"] = kd("claude-haiku-5-5", "v6"); M["KDevHFourVFiveChk"] = kd("claude-haiku-4-5-20251001", "v5")
M["ExtRehabHFiveVThree"] = str(dv("claude-haiku-5-5", "v3")["ext_as_rehab"]); M["ExtRehabHFiveVFive"] = str(dv("claude-haiku-5-5", "v5")["ext_as_rehab"])
M["ChkFPHFiveVThree"] = str(dv("claude-haiku-5-5", "v3")["chk_fp"]); M["ChkFPHFiveVFive"] = str(dv("claude-haiku-5-5", "v5")["chk_fp"]); M["ChkFNHFiveVFive"] = str(dv("claude-haiku-5-5", "v5")["chk_fn"]); M["ChkFNHFiveVThree"] = str(dv("claude-haiku-5-5", "v3")["chk_fn"])
M["OOSHFiveVThree"] = str(dv("claude-haiku-5-5", "v3")["out_of_schema_multi_site"]); M["OOSHFiveVTwo"] = str(dv("claude-haiku-5-5", "v2")["out_of_schema_multi_site"]); M["OOSSonSchema"] = str(dv("claude-sonnet-5-5", "v3", v="S")["out_of_schema_multi_site"]); M["OOSSonVThree"] = str(dv("claude-sonnet-5-5", "v3")["out_of_schema_multi_site"])
M["KDevHFiveReasonType"] = kd("claude-haiku-5-5", "v3", v="R", f="intervention_type"); M["KDevHFiveVThreeType"] = kd("claude-haiku-5-5", "v3", f="intervention_type")
M["KDevHFiveReasonVis"] = kd("claude-haiku-5-5", "v3", v="R", f="visible_submetre"); M["KDevHFiveVThreeVis"] = kd("claude-haiku-5-5", "v3", f="visible_submetre")
M["CentsFrozenDev"] = f"{dv('claude-sonnet-5-5', 'v3', v='R')['cents_per_project']:.2f}"; M["CentsSonSchema"] = f"{dv('claude-sonnet-5-5', 'v3', v='S')['cents_per_project']:.2f}"; M["CentsSonVote"] = f"{dv('claude-sonnet-5-5', 'v3', v='V')['cents_per_project']:.2f}"
_mm = {"claude-haiku-5-5": "HFive", "claude-haiku-4-5-20251001": "HFour", "claude-sonnet-5-5": "Son"}; _pp = {"v1": "VOne", "v2": "VTwo", "v3": "VThree", "v4": "VFour", "v5": "VFive", "v6": "VSix"}
for _m, _ms in _mm.items():
    for _p, _ps in _pp.items(): M[f"KDev{_ms}{_ps}Chk"] = kd(_m, _p)
    for _v, _vs in (("S", "Schema"), ("R", "Reason"), ("V", "Vote")):
        if (_m, "v3", "TS", _v) in cfgs: M[f"KDev{_ms}{_vs}Chk"] = kd(_m, "v3", v=_v)
M["KDevTitleOnlyBest"] = k2(max(c["checkable"]["kappa"] for c in T["dev_configs"] if c["input"] == "T")); M["KDevTSBest"] = k2(max(c["checkable"]["kappa"] for c in T["dev_configs"] if c["input"] == "TS"))
# hypotheses and iteration rows
rows = []
def dfmt(d): return sgn(d["diff"]) + f" [{d['lo']:.2f}, {d['hi']:.2f}]".replace("-", "$-$")
for lab, key, sub in (("H1: v3 $-$ v1, intervention type", "H1", None), ("H1 on the checkable label: v3 $-$ v1", "H1_checkable", None), ("H2: title+summary $-$ title, site specificity (v3)", "H2", "site_specificity"),
                      ("H2 on the checkable label (v3)", "H2", "checkable"), ("v5 $-$ v3, checkable", "iter_vs_v3", "v5"), ("v6 $-$ v3, checkable", "iter_vs_v3", "v6"),
                      ("v3 + schema $-$ v3, checkable", "settings_vs_v3", "S"), ("v3 + reasoning $-$ v3, checkable", "settings_vs_v3", "R"), ("v3 + vote $-$ v3, checkable", "settings_vs_v3", "V")):
    d = T[key] if sub is None else T[key][sub]
    rows.append(f"{lab} & " + " & ".join(dfmt(d[m]) if m in d else "--" for m in ("Haiku 5.5", "Haiku 4.5", "Sonnet 5.5")) + " \\\\")
open("paper/tabf_hyp_rows.tex", "w").write("\n".join(rows) + "\n")
# main results table (test and all 60)
rows = []
cp = float(open("paper/numbers.tex").read().split("\\CostPerProjectCents}{")[1].split("}")[0])
for lab, vs, filt, cents in (("Coder 2 (second person)", "A_vs_B", "filter_A_all", "--"), ("Low-cost: Haiku 5.5, v3", "production_vs_B", "filter_production_all", f"{cp:.2f}"),
                             ("Selected: Sonnet 5.5, v3, reasoning on", "frozen_vs_B", "filter_frozen_all", f"{FS['frozen_cents_per_project']:.2f}")):
    t = T["A_vs_B"]["test"] if vs == "A_vs_B" else T[vs + "_test"]; a = T["A_vs_B"]["all"] if vs == "A_vs_B" else T[vs + "_all"]; f = T[filt]
    rows.append(f"{lab} & {t['intervention_type']['kappa']:.2f} & {ci(t['checkable'])} & {a['intervention_type']['kappa']:.2f} & {ci(a['checkable'])} & {f['tp']}/{f['tp']+f['fn']} & {f['tp']}/{f['tp']+f['fp']} & {cents} \\\\")
open("paper/tabf_text_main_rows.tex", "w").write("\n".join(rows) + "\n")
# sheet agreement by field
rows = []
names = {"intervention_type": "Intervention type (10 classes)", "new_footprint": "New footprint (yes / no / unclear)", "visible_submetre": "Visible at sub-metre", "visible_10m": "Visible at 10 m", "multi_site": "Several sites",
         "site_specificity": "Site specificity (6 classes)", "checkable": "Checkable (footprint and sub-metre both yes)", "site_named": "Site named (address, facility or road)"}
for f, nm in names.items():
    a = T["A_vs_B"]["all"][f]; p = T["production_vs_B_all"][f]; z = T["frozen_vs_B_all"][f]; c = T["A_vs_B"]["not_exposed"][f]
    rows.append(f"{nm} & {a['n']} & {100*a['acc']:.0f} & {ci(a)} & {c['kappa']:.2f} & {100*p['acc']:.0f} & {ci(p)} & {100*z['acc']:.0f} & {ci(z)} \\\\")
open("paper/tabf_fields_rows.tex", "w").write("\n".join(rows) + "\n")
# disagreements on the checkable label, all 60, by reading
gold = {g["id"]: g for g in csv.DictReader(open("data/derived/gold_sample.csv"))}
B = {r["id"]: r for r in csv.DictReader(open("human/clean/coder_B.csv"))}
dis = [d for d in T["disagreements"] if d["field"] == "checkable"]
def reading(d):
    bt, bf, bv = d["B_fields"]; mt, mf, mv = d["model_fields"]
    if bt == "energy_renovation" and d["human_B"] == "yes": return "E2", "human counts an energy renovation as new visible footprint; manual says no"
    if d["human_B"] == "no" and bf == "yes" and bv == "unclear" and d["model"] == "yes": return "E2", "extension or new works of unstated size: human `unclear', model `yes'"
    if d["human_B"] == "no" and bf == "unclear" and d["model"] == "yes": return "E2", "works described vaguely: human `unclear', model `yes'"
    if d["human_B"] == "yes" and bt == "building_extension" and mt == "building_rehabilitation": return "E1", "extension named only in the summary, model codes rehabilitation"
    if d["human_B"] == "yes" and bt in ("other_linear", "building_rehabilitation", "road_upgrade") : return "E4", "networks, streets or underground works: human expects visible works, model does not"
    if d["human_B"] == "yes": return "E5", "model answers `unclear' or `no' on footprint or visibility where the human is sure"
    return "E6", "model sees new visible works where the human sees none"
cat = collections.defaultdict(lambda: collections.Counter()); rows = []
for d in dis:
    c, txt = reading(d); cat[d["config"]][c] += 1
for d in sorted(dis, key=lambda d: (d["config"] != "frozen", d["split"], d["id"])):
    if d["config"] != "frozen": continue
    c, txt = reading(d)
    rows.append(f"{d['id']} & {d['split']} & {esc(d['title'][:58])} & {esc('/'.join(x or '?' for x in d['B_fields']))} & {esc('/'.join(x or '?' for x in d['model_fields']))} & {d['sheet_A']} & {c} \\\\")
open("paper/tabf_disagree_rows.tex", "w").write("\n".join(rows) + "\n")
for cfgname, short in (("production", "Prod"), ("frozen", "Fro")):
    M[f"NDis{short}"] = str(sum(cat[cfgname].values())); M[f"NDis{short}ASides"] = str(sum(1 for d in dis if d["config"] == cfgname and d["sheet_A"] == d["model"]))
    for c in ("E1", "E2", "E4", "E5", "E6"): M[f"NDis{short}{ {'E1':'One','E2':'Two','E4':'Four','E5':'Five','E6':'Six'}[c] }"] = str(cat[cfgname][c])
# stability
st = MA["stability_v3_TS_same_as_first_run"]
rows = [f"{SHORT[m]} & " + " & ".join(f"{100*(1-st[m][f]):.0f}" for f in ("intervention_type", "new_footprint", "visible_submetre", "visible_10m", "site_specificity")) + " \\\\" for m in MODELS]
open("paper/tabf_stability_rows.tex", "w").write("\n".join(rows) + "\n")
# frame sample
M["NFrameSample"] = str(FS["n"]); M["FSProdYes"] = str(FS["production_yes"]); M["FSFroYes"] = str(FS["frozen_yes"]); M["FSBoth"] = str(FS["both_yes"]); M["FSOnlyProd"] = str(FS["only_production"]); M["FSOnlyFro"] = str(FS["only_frozen"])
M["FSProdShare"] = pct(FS["production_share"][0]); M["FSFroShare"] = pct(FS["frozen_share"][0]); M["FSKappa"] = k2(FS["kappa_checkable"]); M["FSKappaLo"] = k2(FS["kappa_ci"][0]); M["FSKappaHi"] = k2(FS["kappa_ci"][1])
M["CentsFrozen"] = f"{FS['frozen_cents_per_project']:.2f}"; M["CostRatioFrozen"] = f"{FS['frozen_cents_per_project']/cp:.0f}"
F = list(csv.DictReader(open("data/derived/frame.csv"))); eu = sum(float(r["eu_budget"]) for r in F)
M["FrameEUBn"] = f"{eu/1e9:.1f}"; M["FrameControlCostMn"] = f"{0.021*eu/1e6:.0f}"; M["CostFrozenFrame"] = f"{FS['frozen_cents_per_project']*len(F)/100:.0f}"
P = {p["id"]: p for p in csv.DictReader(open("data/derived/llm_production.csv"))}
M["VisibleEUBn"] = f"{sum(float(r['eu_budget']) for r in F if P[r['id']]['visible_submetre']=='yes' and P[r['id']]['new_footprint']=='yes')/1e9:.1f}"
ids31 = [x["id"] for x in R["items"]]; Fd = {r["id"]: r for r in F}
M["MainEUMn"] = f"{sum(float(Fd[i]['eu_budget']) for i in ids31)/1e6:.0f}"; M["MainEUMedianMn"] = f"{statistics.median(float(Fd[i]['eu_budget']) for i in ids31)/1e6:.1f}"
# ---------------- location
M["NBPoints"] = str(L["n_B_points"]); M["NAPoints"] = str(L["n_A_points"]); M["NABPoints"] = str(L["A_vs_B"]["n"]); M["MedABm"] = f"{L['A_vs_B']['median_m']:.0f}"
M["NABSixty"] = str(L["A_vs_B"]["within_60m"]); M["NABTwoFifty"] = str(L["A_vs_B"]["within_250m"]); M["NABOverOne"] = str(L["A_vs_B"]["over_1km"])
kb = L["kohesio_vs_B"]; M["MedKohBkm"] = f"{kb['median_m']/1000:.1f}"; M["NKohB"] = str(kb["n"]); M["NKohBOverOne"] = str(kb["over_1km"]); M["PctKohBOverOne"] = pct(kb["over_1km"] / kb["n"]); M["NKohBOverTwenty"] = str(kb["over_20km"]); M["PctKohBOverTwenty"] = pct(kb["over_20km"] / kb["n"]); M["NKohBWithinOne"] = str(kb["within_1km"])
M["NKohBBucharest"] = str(L["kohesio_in_bucharest_site_elsewhere_B"]); M["NKohABucharest"] = str(L["kohesio_in_bucharest_site_elsewhere_A"]); M["NKohBWithinFive"] = str(L["kohesio_vs_B_within_5km"])
M["PctKohAOverOne"] = pct(L["kohesio_vs_A"]["over_1km"] / L["kohesio_vs_A"]["n"])
M["KFroAAllChkTwo"] = k2(T["frozen_vs_A_all"]["checkable"]["kappa"]); M["KFroAAllTypeTwo"] = k2(T["frozen_vs_A_all"]["intervention_type"]["kappa"]); M["KProdAAllChkTwo"] = k2(T["production_vs_A_all"]["checkable"]["kappa"])
_ag = T["vs_agreed"]; M["NAgreedChk"] = str(_ag["frozen"]["checkable"]["n"]); M["NAgreedType"] = str(_ag["frozen"]["intervention_type"]["n"])
M["KFroAgreedChk"] = k2(_ag["frozen"]["checkable"]["kappa"]); M["AccFroAgreedChk"] = pct(_ag["frozen"]["checkable"]["acc"]); M["AccFroAgreedType"] = pct(_ag["frozen"]["intervention_type"]["acc"])
M["KProdAgreedChk"] = k2(_ag["production"]["checkable"]["kappa"]); M["AccProdAgreedChk"] = pct(_ag["production"]["checkable"]["acc"]); M["AccProdAgreedType"] = pct(_ag["production"]["intervention_type"]["acc"])
ka = L["kohesio_vs_A"]; M["MedKohAkm"] = f"{ka['median_m']/1000:.1f}"; M["NKohA"] = str(ka["n"]); M["NKohAOverOne"] = str(ka["over_1km"])
M["NGoldQuery"] = str(L["n_with_query"]); M["NGoldSiteHit"] = str(L["hit_levels"]["site"]); M["NGoldLocHit"] = str(L["hit_levels"]["locality"]); M["NGoldNoHit"] = str(L["hit_levels"]["none"])
gb = L["geo_site_vs_B"]; M["NGeoB"] = str(gb["n"]); M["MedGeoBm"] = f"{gb['median_m']:.0f}"; M["NGeoBSixty"] = str(gb["within_60m"]); M["NGeoBTwoFifty"] = str(gb["within_250m"]); M["NGeoBOverOne"] = str(gb["over_1km"])
M["NBPointsNoHit"] = str(L["B_points_by_hit"]["none"] + L["B_points_by_hit"]["locality"])
rows = [f"Coder 1 point vs.\\ coder 2 point & {L['A_vs_B']['n']} & {L['A_vs_B']['median_m']:.0f} m & {L['A_vs_B']['within_60m']} & {L['A_vs_B']['within_250m']} & {L['A_vs_B']['over_1km']} & {L['A_vs_B']['over_20km']} \\\\",
        f"Official point vs.\\ coder 1 point & {kb['n']} & {kb['median_m']/1000:.1f} km & {kb['within_60m']} & {kb['within_250m']} & {kb['over_1km']} & {kb['over_20km']} \\\\",
        f"Official point vs.\\ coder 2 point & {ka['n']} & {ka['median_m']/1000:.1f} km & {ka['within_60m']} & {ka['within_250m']} & {ka['over_1km']} & {ka['over_20km']} \\\\",
        f"Geocoder hit vs.\\ coder 1 point & {gb['n']} & {gb['median_m']:.0f} m & {gb['within_60m']} & {gb['within_250m']} & {gb['over_1km']} & {gb['over_20km']} \\\\",
        f"Geocoder hit vs.\\ coder 2 point & {L['geo_site_vs_A']['n']} & {L['geo_site_vs_A']['median_m']:.0f} m & {L['geo_site_vs_A']['within_60m']} & {L['geo_site_vs_A']['within_250m']} & {L['geo_site_vs_A']['over_1km']} & {L['geo_site_vs_A']['over_20km']} \\\\"]
open("paper/tabf_location_rows.tex", "w").write("\n".join(rows) + "\n")
# ---------------- control set
M["NCtrlHuman"] = str(C["n_sites"]); M["NCtrlM"] = str(C["n_M"]); M["NCtrlN"] = str(C["n_N"]); M["NCtrlOverlap"] = str(C["n_overlap"])
hh = C["human_human"]; M["KHH"] = k2(hh["kappa"]); M["KHHLo"] = k2(hh["ci"][0]); M["KHHHi"] = k2(hh["ci"][1]); M["AgreeHH"] = pct(hh["agree"]); M["NHHAgree"] = str(round(hh["agree"] * hh["n"]))
hu = C["human_human_usable"]; M["KHHUse"] = k2(hu["kappa"]); M["KHHUseLo"] = k2(hu["ci"][0]); M["KHHUseHi"] = k2(hu["ci"][1]); M["NHHUse"] = str(hu["n"]); M["NHHUseAgree"] = str(round(hu["agree"] * hu["n"]))
M["NCtrlDisagree"] = str(C["n_disagree"]); M["NCtrlUse"] = str(C["n_usable"]); M["NCtrlBuiltH"] = str(C["n_built"]); M["NCtrlUnchH"] = str(C["n_unchanged"]); M["NCtrlUnusableH"] = str(C["ref_counts"].get("unusable", 0))
Cl = {r["site_id"]: r["label"] for r in csv.DictReader(open("control/labels_claude.csv"))}; hs = {r["site_id"] for p in "MN" for r in csv.DictReader(open(f"human/clean/control_pairs_packet_{p}.csv"))}
M["PctFirstBuiltSubset"] = pct(sum(Cl[s] == "B" for s in hs) / len(hs)); M["PctFirstBuiltAll"] = pct(sum(v == "B" for v in Cl.values()) / len(Cl)); M["NFirstBuiltSubset"] = str(sum(Cl[s] == "B" for s in hs))
_c = C["methods"]["claude-sonnet-5-5|p1"]["calibration"]; _h = C["methods"]["claude-sonnet-5-5|p1"]["holdout"]
M["NCalBuiltH"] = str(_c["tp"] + _c["fn"]); M["NCalUnchH"] = str(_c["tn"] + _c["fp"]); M["NHoldBuiltH"] = str(_h["tp"] + _h["fn"]); M["NHoldUnchH"] = str(_h["tn"] + _h["fp"])
M["CSonPThreeTP"] = str(C["methods"]["claude-sonnet-5-5|p3"]["all"]["tp"]); M["CHaiPOneTP"] = str(C["methods"]["claude-haiku-5-5|p1"]["all"]["tp"]); M["CHaiPOneCTP"] = str(C["methods"]["claude-haiku-5-5|p1c"]["all"]["tp"])
M["CSonPOneTN"] = str(C["methods"]["claude-sonnet-5-5|p1"]["all"]["tn"]); M["CSonPOneCTN"] = str(C["methods"]["claude-sonnet-5-5|p1c"]["all"]["tn"]); M["CSTwoTP"] = str(C["methods"]["sentinel2|delta"]["all"]["tp"]); M["COpusPThreeTP"] = str(C["methods"]["claude-opus-5-5|p3"]["all"]["tp"])
M["NCtrlCal"] = str(C["n_cal"]); M["NCtrlHold"] = str(C["n_hold"]); M["PctCtrlBuiltH"] = pct(C["n_built"] / C["n_usable"]); M["PctCtrlBuiltFirst"] = pct(C["first_labels_built_share_on_usable"])
fl = C["first_labels_vs_ref"]; M["KFirst"] = k2(fl["kappa"]); M["KFirstLo"] = k2(fl["ci"][0]); M["KFirstHi"] = k2(fl["ci"][1]); M["NFirst"] = str(fl["n"]); M["AgreeFirst"] = pct(fl["agree"])
ft = C["first_vs_ref_table"]; M["NFirstMissed"] = str(ft.get("built|unchanged", 0)); M["NFirstOver"] = str(ft.get("unchanged|built", 0)); M["NFirstBothBuilt"] = str(ft.get("built|built", 0)); M["NFirstBothUnch"] = str(ft.get("unchanged|unchanged", 0))
order = ["claude-sonnet-5-5|p1", "claude-sonnet-5-5|p1c", "claude-sonnet-5-5|p2", "claude-sonnet-5-5|p3", "claude-opus-5-5|p3", "claude-haiku-5-5|p1", "claude-haiku-5-5|p1c", "claude-haiku-5-5|p2", "claude-haiku-5-5|p3", "sentinel2|delta"]
vname = {"p1": "short question", "p1c": "short question, circle drawn", "p2": "describe, then decide", "p3": "labellers' instructions", "delta": "index, 10 m"}
rows, rows_full = [], []
for k in order:
    d = C["methods"][k]; m, v = k.split("|"); a, c, h = d["all"], d["calibration"], d["holdout"]
    w = " $\\ast$" if k == C["winner"] else ""
    rows.append(f"{SHORT[m]}, {vname[v]}{w} & {a['tp']}/{a['tp']+a['fn']} & {a['tn']}/{a['tn']+a['fp']} & {a['bal_acc']:.2f} & {a['kappa']:.2f} [{a['kappa_ci'][0]:.2f}, {a['kappa_ci'][1]:.2f}] & {c['bal_acc']:.2f} & {h['bal_acc']:.2f} & {d['cents_per_site']:.2f} \\\\")
    f1 = d["vs_first_labels_same_sites"]; ans = d["answers"]
    rows_full.append(f"{SHORT[m]}, {vname[v]} & {a['sens'][0]:.2f} [{a['sens'][1]:.2f}, {a['sens'][2]:.2f}] & {a['spec'][0]:.2f} [{a['spec'][1]:.2f}, {a['spec'][2]:.2f}] & {c['sens'][0]:.2f}/{c['spec'][0]:.2f} & {h['sens'][0]:.2f}/{h['spec'][0]:.2f} & {f1['sens'][0]:.2f}/{f1['spec'][0]:.2f} & {ans.get('unclear', 0) + ans.get('unusable', 0) + ans.get('none', 0)} \\\\")
open("paper/tabf_control_rows.tex", "w").write("\n".join(rows) + "\n"); open("paper/tabf_control_full_rows.tex", "w").write("\n".join(rows_full) + "\n")
def cm(prefix, k):
    a = C["methods"][k]["all"]; M[prefix + "Sens"] = k2(a["sens"][0]); M[prefix + "Spec"] = k2(a["spec"][0]); M[prefix + "Bal"] = k2(a["bal_acc"]); M[prefix + "K"] = k2(a["kappa"]); M[prefix + "KLo"] = k2(a["kappa_ci"][0]); M[prefix + "KHi"] = k2(a["kappa_ci"][1])
    M[prefix + "TP"] = str(a["tp"]); M[prefix + "FP"] = str(a["fp"]); M[prefix + "CalBal"] = k2(C["methods"][k]["calibration"]["bal_acc"]); M[prefix + "HoldBal"] = k2(C["methods"][k]["holdout"]["bal_acc"]); M[prefix + "Cents"] = f"{C['methods'][k]['cents_per_site']:.2f}"
cm("CSonPOne", "claude-sonnet-5-5|p1"); cm("CSonPOneC", "claude-sonnet-5-5|p1c"); cm("CSonPThree", "claude-sonnet-5-5|p3"); cm("COpusPThree", "claude-opus-5-5|p3"); cm("CHaiPThree", "claude-haiku-5-5|p3"); cm("CHaiPOne", "claude-haiku-5-5|p1"); cm("CHaiPOneC", "claude-haiku-5-5|p1c"); cm("CSTwo", "sentinel2|delta")
for _k, _n in (("claude-sonnet-5-5|p2", "CSonPTwo"), ("claude-sonnet-5-5|p3", "CSonPThree")):
    M[_n + "TP"] = str(C["methods"][_k]["all"]["tp"]); M[_n + "TN"] = str(C["methods"][_k]["all"]["tn"])
M["CSTwoAUC"] = k2(C["methods"]["sentinel2|delta"]["auc"]); M["HaiPOneUnclear"] = str(C["methods"]["claude-haiku-5-5|p1"]["answers"].get("unclear", 0)); M["HaiPOneCUnclear"] = str(C["methods"]["claude-haiku-5-5|p1c"]["answers"].get("unclear", 0))
M["CtrlWinner"] = {"claude-haiku-5-5|p3": "Haiku~5.5 with p3"}.get(C["winner"], esc(C["winner"]))
f1 = C["methods"]["claude-sonnet-5-5|p1"]["vs_first_labels_same_sites"]; M["CSonPOneFirstSens"] = k2(f1["sens"][0]); M["CSonPOneFirstSpec"] = k2(f1["spec"][0]); M["CSonPOneFirstBal"] = k2(f1["bal_acc"])
M["CSonPOneMissed"] = str(C["methods"]["claude-sonnet-5-5|p1"]["all"]["fn"])
# ---------------- project review
M["NRev"] = str(R["n"]); sa, oa = R["site_agreement"], R["outcome_agreement"]
M["KRevSite"] = k2(sa["kappa"]); M["KRevSiteLo"] = k2(sa["ci"][0]); M["KRevSiteHi"] = k2(sa["ci"][1]); M["AgreeRevSite"] = pct(sa["agree"])
M["KRevOut"] = k2(oa["kappa"]); M["KRevOutLo"] = k2(oa["ci"][0]); M["KRevOutHi"] = k2(oa["ci"][1]); M["AgreeRevOut"] = pct(oa["agree"])
M["NROneOn"] = str(R["site_counts"]["R1"].get("on_site", 0)); M["NROneOff"] = str(R["site_counts"]["R1"].get("off_site", 0)); M["NRTwoOn"] = str(R["site_counts"]["R2"].get("on_site", 0)); M["NRTwoOff"] = str(R["site_counts"]["R2"].get("off_site", 0)); M["NRTwoCant"] = str(R["site_counts"]["R2"].get("cant_tell", 0))
M["NROneLookup"] = str(R["map_lookup"]["R1"]); M["NRTwoLookup"] = str(R["map_lookup"]["R2"])
M["NBothOn"] = str(R["n_both_on_site"]); M["NOneOn"] = str(R["n_one_on_site"]); M["NNoneOn"] = str(R["n_none_on_site"]); M["NBothOff"] = str(R["n_both_off_site"]); M["PctBothOn"] = pct(R["n_both_on_site"] / R["n"])
M["NBothPromised"] = str(R["n_both_promised_visible"]); M["NAnyPromised"] = str(R["n_any_promised_visible"]); M["PctBothPromised"] = pct(R["n_both_promised_visible"] / R["n"]); M["PctAnyPromised"] = pct(R["n_any_promised_visible"] / R["n"])
M["NBothOnAnyPromised"] = str(R["n_both_on_and_any_promised"]); M["NBothOnBothCant"] = str(R["n_both_on_and_both_cant_tell"]); M["NBothOnOther"] = str(R["n_both_on_site"] - R["n_both_on_and_any_promised"] - R["n_both_on_and_both_cant_tell"])
M["NCandBoth"] = str(R["n_candidate_both"]); M["NCandOne"] = str(R["n_candidate_one"]); M["BoundBothOn"] = pct(R["zero_bound_both_on"]); M["NBothNoChange"] = str(R["n_both_no_visible_change"])
ra = R["reviewers_change_agreement"]; M["KRevChange"] = k2(ra["kappa"]); M["KRevChangeLo"] = k2(ra["ci"][0]); M["KRevChangeHi"] = k2(ra["ci"][1]); M["NRevChange"] = str(ra["n"])
d = R["detectors"]["claude-sonnet-5-5|p1"]
M["DetFlags"] = str(d["n_flag_no_change"]); M["DetROneSens"] = f"{d['R1']['tp']}/{d['R1']['tp']+d['R1']['fn']}"; M["DetROneSpec"] = f"{d['R1']['tn']}/{d['R1']['tn']+d['R1']['fp']}"; M["DetRTwoSens"] = f"{d['R2']['tp']}/{d['R2']['tp']+d['R2']['fn']}"; M["DetRTwoSpec"] = f"{d['R2']['tn']}/{d['R2']['tn']+d['R2']['fp']}"
M["DetROneK"] = k2(d["R1"]["kappa"]); M["DetROneKLo"] = k2(d["R1"]["kappa_ci"][0]); M["DetROneKHi"] = k2(d["R1"]["kappa_ci"][1]); M["DetRTwoK"] = k2(d["R2"]["kappa"]); M["DetRTwoKLo"] = k2(d["R2"]["kappa_ci"][0]); M["DetRTwoKHi"] = k2(d["R2"]["kappa_ci"][1])
M["DetYesBothPromised"] = f"{d['yes_on_both_promised'][0]} of {d['yes_on_both_promised'][1]}"; M["DetYesBothNoChange"] = f"{d['yes_on_both_no_change'][0]} of {d['yes_on_both_no_change'][1]}"
M["DetROneTP"] = str(d["R1"]["tp"]); M["DetROneNPos"] = str(d["R1"]["tp"] + d["R1"]["fn"]); M["DetROneTN"] = str(d["R1"]["tn"]); M["DetROneNNeg"] = str(d["R1"]["tn"] + d["R1"]["fp"])
M["DetRTwoTP"] = str(d["R2"]["tp"]); M["DetRTwoNPos"] = str(d["R2"]["tp"] + d["R2"]["fn"]); M["DetRTwoTN"] = str(d["R2"]["tn"]); M["DetRTwoNNeg"] = str(d["R2"]["tn"] + d["R2"]["fp"])
_cand = R["candidate_one_reviewer"]; M["NCandOneOtherOff"] = str(sum(1 for x in _cand if "off_site" in (x["R1"][0], x["R2"][0])))
w = R["detectors"][C["winner"]]; M["WinFlags"] = str(w["n_flag_no_change"]); M["WinYesBothPromised"] = f"{w['yes_on_both_promised'][0]} of {w['yes_on_both_promised'][1]}"; M["WinROneSens"] = f"{w['R1']['tp']}/{w['R1']['tp']+w['R1']['fn']}"
fo = R["first_off_site_confirmed"]; M["NFirstOff"] = str(fo["n"]); M["NFirstOffAny"] = str(fo["any_off"]); M["NFirstOffBoth"] = str(fo["both_off"])
ab = {"on_site": "on", "off_site": "off", "cant_tell": "?", "promised_visible": "promised", "other_construction_only": "other", "no_visible_change": "none", "unusable": "unusable"}
rows = []
for x in R["items"]:
    rows.append(f"{x['item']} & {x['id']} & {esc(x['title'][:64])} & {ab[x['R1'][0]]} & {ab[x['R1'][1]]} & {ab[x['R2'][0]]} & {ab[x['R2'][1]]} & {x['sonnet_p1'] or '--'} & {x['sonnet_p1c'] or '--'} & {x['haiku_p3'] or '--'} \\\\")
open("paper/tabf_review_rows.tex", "w").write("\n".join(rows) + "\n")
rows = []
for k in ("claude-sonnet-5-5|p1", "claude-sonnet-5-5|p1c", "claude-sonnet-5-5|p2", "claude-sonnet-5-5|p3", "claude-opus-5-5|p3", "claude-haiku-5-5|p3"):
    d = R["detectors"][k]; m, v = k.split("|")
    rows.append(f"{SHORT[m]}, {vname[v]} & {d['n_flag_no_change']} & {d['R1']['tp']}/{d['R1']['tp']+d['R1']['fn']} & {d['R1']['tn']}/{d['R1']['tn']+d['R1']['fp']} & {d['R1']['kappa']:.2f} & {d['R2']['tp']}/{d['R2']['tp']+d['R2']['fn']} & {d['R2']['tn']}/{d['R2']['tn']+d['R2']['fp']} & {d['R2']['kappa']:.2f} & {d['yes_on_both_promised'][0]}/{d['yes_on_both_promised'][1]} & {d['yes_on_both_no_change'][0]}/{d['yes_on_both_no_change'][1]} \\\\")
open("paper/tabf_review_det_rows.tex", "w").write("\n".join(rows) + "\n")
# ---------------- cleaning log and sheets
CL = list(csv.DictReader(open("human/clean/cleaning_log.csv")))
cc = collections.Counter((l["sheet"], l["rule"][:2]) for l in CL)
M["NCleanBMapped"] = str(cc[("coder_B", "R2")] + cc[("coder_B", "R3")] + cc[("coder_B", "R1")]); M["NCleanBMissing"] = str(sum(1 for l in CL if l["sheet"] == "coder_B" and l["rule"].startswith("R5")))
M["NCleanADecimals"] = str(cc[("coder_A", "R6")] // 2); M["NCleanChanged"] = str(cc[("packet_M", "R4")])
# ---------------- log: calls, cost, runtime per run
LOG = [json.loads(l) for l in open("logs/llm_log.jsonl")]
M["TotalSpendFinal"] = f"{sum(r.get('cost_usd', 0) for r in LOG):.2f}"; M["NCallsFinal"] = f"{len(LOG):,}".replace(",", "{,}")
first = [r for r in LOG if r["date_utc"] < "2026-12-20"]; M["SpendFirst"] = f"{sum(r.get('cost_usd', 0) for r in first):.2f}"; M["SpendSecond"] = f"{sum(r.get('cost_usd', 0) for r in LOG if r['date_utc'] >= '2026-12-20'):.2f}"; M["NCallsSecond"] = f"{len(LOG) - len(first):,}".replace(",", "{,}")
runname = {"production": "Full run, low-cost configuration", "dev_grid": "Development grid (v1 to v4, two inputs)", "stability": "Stability reruns (v3)", "iter_dev": "Iterations on development data",
           "test_frozen_r0": "Selected configuration, test split", "frame_sample_frozen": "Selected configuration, frame sample", "control_vision": "Control sites, first two image prompts", "control_vision_v2": "Control sites, two further image prompts",
           "project_vision": "Funded sites, first two image prompts", "project_vision_v2": "Funded sites, two further image prompts", "pilot_smoke": "Pilot", "pilot_smoke_nothink": "Pilot"}
by = collections.defaultdict(lambda: {"n": 0, "cost": 0.0, "in": 0, "out": 0, "t0": None, "t1": None, "temp": set(), "think": set()})
for r in LOG:
    k = (runname.get(r["run_tag"].split("|")[0], r["run_tag"].split("|")[0]), r["model_returned"] or r["model_requested"]); b = by[k]
    b["n"] += 1; b["cost"] += r.get("cost_usd", 0); b["in"] += r.get("input_tokens") or 0; b["out"] += r.get("output_tokens") or 0
    b["t0"] = min(b["t0"] or r["date_utc"], r["date_utc"]); b["t1"] = max(b["t1"] or r["date_utc"], r["date_utc"])
    b["temp"].add("0" if r.get("temperature") == 0 else "default")
    tag = r["run_tag"]; isR = "|R|" in tag or tag.startswith("test_frozen") or tag.startswith("frame_sample_frozen")
    b["think"].add("on" if isR else ("off" if (r.get("thinking_disabled") or "haiku-4-5" in (r["model_requested"] or "")) else "default"))
ordr = list(dict.fromkeys(runname.values()))
rows = []
for (run, model), b in sorted(by.items(), key=lambda kv: (ordr.index(kv[0][0]) if kv[0][0] in ordr else 99, kv[0][1])):
    mins = (datetime.datetime.fromisoformat(b["t1"]) - datetime.datetime.fromisoformat(b["t0"])).total_seconds() / 60
    rows.append(f"{run} & \\path{{{model}}} & {b['t0'][:10]} & {'/'.join(sorted(b['temp']))} & {'/'.join(sorted(b['think']))} & {b['n']:,} & {b['in']:,} & {b['out']:,} & {mins:.0f} & {b['cost']:.2f} \\\\")
open("paper/tabf_runs_rows.tex", "w").write("\n".join(rows) + "\n")
PH = {v: hashlib.sha256(open(f"prompts/{v}.txt").read().encode()).hexdigest()[:12] for v in ("v1", "v2", "v3", "v4", "v5", "v6")}
PH.update({v: hashlib.sha256(open(f"prompts/vision/{v}.txt").read().encode()).hexdigest()[:12] for v in ("p1", "p2", "p3")})
open("paper/tabf_hash_rows.tex", "w").write("\n".join(f"\\path{{{'prompts/' + (v if v[0] == 'v' else 'vision/' + v) + '.txt'}}} & \\texttt{{{h}}} & {len(open('prompts/' + (v if v[0] == 'v' else 'vision/' + v) + '.txt').read().split())} \\\\" for v, h in PH.items()) + "\n")
with open("paper/numbers_final.tex", "w") as f:
    for k, v in sorted(M.items()):
        assert k.isalpha(), k
        f.write(f"\\newcommand{{\\{k}}}{{{v}}}\n")
print(len(M), "macros written")
for k in ("KProdChk", "KProdChkLo", "KProdChkHi", "KFroTestChk", "KFroAllChk", "KABChk", "DFroAAllChk", "DFroAAllChkLo", "DFroAAllChkHi", "DProdAAllChk", "DProdAAllChkLo", "DProdAAllChkHi", "NDisProd", "NDisFro", "NDisFroTwo", "NDisFroOne", "NDisFroFour", "NDisFroFive", "NDisFroSix", "FrameEUBn", "FrameControlCostMn", "CostFrozenFrame", "TotalSpendFinal", "NCallsFinal", "SpendFirst", "SpendSecond", "CtrlWinner", "NBothOnOther", "MainEUMn"): print(k, M[k])
# ---------------- prompt snippets for Appendix B (cut from the prompt files, so the appendix cannot drift from what was run)
v2, v3, v4, v5, v6 = (open(f"prompts/{v}.txt").read() for v in ("v2", "v3", "v4", "v5", "v6"))
i = v3.index("WORKED EXAMPLES"); j = v3.index("PROJECT RECORD")
open("paper/snip_v3_examples.txt", "w").write(v3[i:j].rstrip() + "\n")
a = v4.index("Return one JSON object."); b = v4.index("intervention_type, the main physical work")
open("paper/snip_v4_evidence.txt", "w").write(v4[a:b].rstrip() + "\n")
a = v5.index("Read the whole summary before you choose."); b = v5.index("new_footprint:")
open("paper/snip_v5_rule.txt", "w").write(v5[a:b].rstrip() + "\n")
a = v6.index("Example 4"); b = v6.index("PROJECT RECORD")
open("paper/snip_v6_examples.txt", "w").write(v6[a:b].rstrip() + "\n")
assert v3.replace(v3[i:j], "") == v2, "v3 is not v2 plus the examples block"
