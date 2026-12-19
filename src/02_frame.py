"""Frame and samples. Input: Kohesio detail JSON per project (data/raw/details).
Frame: Romania 2014-20, at least one physical intervention category, planned end on or before
31 Dec 2023, start date known, a single location (not 'Multiple locations').
Gold sample: 60 projects, stratified by category group, 30 dev / 30 test; worked examples excluded.
Analysis sample: 400 further projects (stratified the same way) for the full pipeline."""
import json, glob, hashlib, re, html, csv, collections, os
SEED = "20261218"
EXAMPLES = {"Q2746122", "Q2746196", "Q2744357"}  # used as worked examples in prompt v3
GROUPS = [
 ("education", r"Education infrastructure|early childhood education and care"),
 ("health", r"^Health infrastructure"),
 ("social", r"Other social infrastructure|Community-led local development"),
 ("road", r"road|motorway"),
 ("urban_transport", r"Clean urban transport infrastructure|Cycle tracks|Intelligent transport systems|Railways|Other Railways"),
 ("culture_tourism", r"cultural and heritage assets|tourism|Natura 2000|biodiversity"),
 ("energy_renovation", r"Energy efficiency renovation"),
 ("environment", r"Water management|Waste water|Rehabilitation of industrial sites|Air quality|Airports|ports"),
]
def clean(t): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t or ""))).strip()
def group(labels):
    for g, pat in GROUPS:
        if any(re.search(pat, l, re.I) for l in labels): return g
    return None
rows = []
for f in sorted(glob.glob("data/raw/details/*.json")):
    d = json.load(open(f)); q = d.get("item") or os.path.basename(f)[:-5]
    labels = d.get("categoryLabels") or []
    g = group(labels)
    st, en = d.get("startTime") or "", d.get("endTime") or ""
    region = d.get("regionText") or ""
    coords = d.get("coordinates") or []
    rows.append({"id": q, "group": g, "start": st, "end": en, "region": region, "n_coords": len(coords),
        "coord": coords[0] if coords else "", "categories": " | ".join(labels),
        "label_en": clean(d.get("label")), "label_ro": clean(d.get("originalLabel")),
        "text_kohesio": clean(d.get("description")), "text_orig": clean(d.get("originalDescription")),
        "budget": d.get("budget"), "eu_budget": d.get("euBudget"), "program": d.get("program"),
        "beneficiary": "; ".join(b.get("beneficiaryLabel", "") if isinstance(b, dict) else str(b) for b in (d.get("beneficiaries") or []))})
print("details", len(rows))
frame = [r for r in rows if r["group"] and r["start"] and r["end"] and r["end"] <= "2023-12-31"
         and not r["region"].startswith("Multiple") and r["id"] not in EXAMPLES and (r["text_orig"] or r["text_kohesio"])]
print("frame", len(frame), collections.Counter(r["group"] for r in frame))
h = lambda q: hashlib.sha256((SEED + q).encode()).hexdigest()
by = collections.defaultdict(list)
for r in frame: by[r["group"]].append(r)
for g in by: by[g].sort(key=lambda r: h(r["id"]))
def alloc(n):
    tot = len(frame); a = {g: max(2, round(n * len(v) / tot)) for g, v in by.items()}
    while sum(a.values()) > n: a[max(a, key=a.get)] -= 1
    while sum(a.values()) < n: a[max(by, key=lambda g: len(by[g]) / a[g])] += 1
    return a
ga = alloc(60); gold = []
for g, k in ga.items():
    for i, r in enumerate(by[g][:k]): gold.append(dict(r, split="dev" if i % 2 == 0 else "test"))
gold_ids = {r["id"] for r in gold}
aa = alloc(400); analysis = []
for g, k in aa.items():
    rest = [r for r in by[g] if r["id"] not in gold_ids]
    analysis += rest[:k]
os.makedirs("data/derived", exist_ok=True)
def write(path, rs, extra=()):
    keys = ["id", "group"] + list(extra) + ["start", "end", "region", "n_coords", "coord", "categories", "label_en", "label_ro", "text_orig", "text_kohesio", "budget", "eu_budget", "program", "beneficiary"]
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, keys, extrasaction="ignore"); w.writeheader(); w.writerows(rs)
write("data/derived/frame.csv", frame); write("data/derived/gold_sample.csv", gold, ["split"]); write("data/derived/analysis_sample.csv", analysis)
print("gold", len(gold), ga); print("analysis", len(analysis))
