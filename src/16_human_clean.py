"""Read the returned human sheets (human/raw/*.csv: the cell values of the returned Excel files, exported
unchanged; the Excel files themselves are not kept because they carry personal metadata), normalise values to the codebook and write
human/clean/*.csv plus human/clean/cleaning_log.csv. No label is imputed: a value outside the codebook that
cannot be mapped to exactly one allowed value by the rules below becomes missing and is counted.

Sheets
  coder_A.csv, coder_B.csv          text coding of the 60 gold projects (coding/CODING_MANUAL.md)
  control_pairs_packet_M/N.csv      built / unchanged / unusable on control-site photo pairs
  project_review_R1/R2.csv          site and outcome review of the 31 main-sample projects
Mapping rules (each use is written to the log)
  R1 trailing spaces, capitals -> stripped, lower case
  R2 a cue word or definition from the manual typed instead of the class it defines -> that class
     ('thermal rehabilitation', 'thermal insulation' -> energy_renovation;
      'bypass or motorway on a new alignment' -> road_new)
  R3 a one-letter typo of an allowed value -> that value ('road_segmen' -> road_segment)
  R4 'changed' in a control-pair sheet -> built (confirmed by the labeller on 20 Dec 2026)
  R5 anything else outside the codebook ('unclear' for intervention type or multi-site, a place name in the
     specificity column, an empty cell) -> missing
  R6 coordinates typed without the decimal point (8 digits) -> decimal point after the second digit
  R7 a cell holding two coordinates -> no single point; kept as text, excluded from distances
"""
import csv, os, re
RAW, OUT = "human/raw", "human/clean"
os.makedirs(OUT, exist_ok=True)
LOG = []
def log(sheet, item, col, raw, clean, rule): LOG.append({"sheet": sheet, "item": item, "column": col, "raw": repr(raw), "clean": clean, "rule": rule})
def load(f):
    return [{k: (v if v != "" else None) for k, v in r.items()} for r in csv.DictReader(open(f"{RAW}/{f}", newline=""))]
ALLOWED = {
 "intervention_type": {"new_building", "building_extension", "building_rehabilitation", "energy_renovation", "road_new", "road_upgrade", "other_linear", "public_space", "equipment_only", "non_physical"},
 "new_footprint": {"yes", "no", "unclear"}, "visible_submetre": {"yes", "no", "unclear"}, "visible_10m": {"yes", "no", "unclear"},
 "multi_site": {"yes", "no"}, "site_specificity": {"address", "named_facility", "road_segment", "locality", "county_or_wider", "none"},
 "loc_confidence": {"high", "low"}}
R2 = {"thermal rehabilitation": "energy_renovation", "thermal insulation": "energy_renovation", "bypass or motorway on a new alignment": "road_new"}
R3 = {"road_segmen": "road_segment"}
def code(sheet, item, col, v):
    if v is None or str(v).strip() == "":
        if col != "loc_confidence": log(sheet, item, col, v, "", "R5 empty -> missing")
        return ""
    s = " ".join(str(v).split()).lower()
    if s in ALLOWED[col]:
        if s != str(v): log(sheet, item, col, v, s, "R1")
        return s
    if s in R2: log(sheet, item, col, v, R2[s], "R2"); return R2[s]
    if s in R3: log(sheet, item, col, v, R3[s], "R3"); return R3[s]
    log(sheet, item, col, v, "", "R5 outside codebook -> missing"); return ""
def coord(sheet, item, col, v):
    if v is None or str(v).strip() == "": return ""
    s = str(v).strip()
    if len(s.split()) > 1: log(sheet, item, col, v, "", "R7 two coordinates in one cell"); return ""
    s = s.replace(",", ".")
    if re.fullmatch(r"\d{8}", s): t = s[:2] + "." + s[2:]; log(sheet, item, col, v, t, "R6"); s = t
    try: x = float(s)
    except ValueError: log(sheet, item, col, v, "", "R5 not a number"); return ""
    lo, hi = (43.5, 48.5) if col == "lat" else (20.0, 30.0)
    if not lo < x < hi: log(sheet, item, col, v, "", "R5 outside Romania"); return ""
    return f"{x:.6f}"
gold = {g["id"]: g for g in csv.DictReader(open("data/derived/gold_sample.csv"))}
for c in ("A", "B"):
    rows = load(f"coder_{c}.csv"); assert [r["id"] for r in rows] == list(gold), "order differs from gold sample"
    out = []
    for r in rows:
        o = {"row": int(r["row"]), "id": r["id"], "split": gold[r["id"]]["split"]}
        for k in ("intervention_type", "new_footprint", "visible_submetre", "visible_10m", "multi_site", "site_specificity", "loc_confidence"):
            o[k] = code(f"coder_{c}", r["row"], k, r["CODE_" + k])
        for k in ("site_text", "locality", "county", "note"): o[k] = " ".join(str(r["CODE_" + k]).split()) if r["CODE_" + k] not in (None, "") else ""
        o["lat"], o["lon"] = coord(f"coder_{c}", r["row"], "lat", r["CODE_lat"]), coord(f"coder_{c}", r["row"], "lon", r["CODE_lon"])
        if not (o["lat"] and o["lon"]): o["lat"] = o["lon"] = ""
        out.append(o)
    with open(f"{OUT}/coder_{c}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(out[0])); w.writeheader(); w.writerows(out)
key = {r["item"]: r["site_id"] for r in csv.DictReader(open("human/packet_key.csv"))}
for p in ("M", "N"):
    out = []
    for r in load(f"control_pairs_packet_{p}.csv"):
        v = str(r["label"] or "").strip().lower()
        if v == "changed": log(f"packet_{p}", r["item"], "label", r["label"], "built", "R4"); v = "built"
        if v not in ("built", "unchanged", "unusable"): log(f"packet_{p}", r["item"], "label", r["label"], "", "R5"); v = ""
        out.append({"item": r["item"], "site_id": key[r["item"]], "label": v, "confidence": str(r["confidence"] or "").strip().lower(), "note": r["note"] or ""})
    with open(f"{OUT}/control_pairs_packet_{p}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(out[0])); w.writeheader(); w.writerows(out)
for p in ("R1", "R2"):
    out = [{"item": r["item"], "id": r["kohesio_id"], "site": r["site"], "outcome": r["outcome"], "confidence": r["confidence"], "map_lookup": r["map_lookup"], "note": r["note"] or ""} for r in load(f"project_review_{p}.csv")]
    with open(f"{OUT}/project_review_{p}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(out[0])); w.writeheader(); w.writerows(out)
with open(f"{OUT}/cleaning_log.csv", "w", newline="") as f:
    w = csv.DictWriter(f, list(LOG[0])); w.writeheader(); w.writerows(LOG)
import collections
print(len(LOG), "log lines"); print(collections.Counter((l["sheet"], l["rule"][:2]) for l in LOG))
for l in LOG:
    if l["rule"][:2] in ("R2", "R3", "R5", "R6", "R7") and not (l["rule"].startswith("R5 empty") and l["column"] in ("loc_confidence",)): print(l)
