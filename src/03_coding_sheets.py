"""Blank coding sheets for the two coders (same order, model output never included)."""
import csv
rows = list(csv.DictReader(open("data/derived/gold_sample.csv")))
cols = ["CODE_intervention_type", "CODE_new_footprint", "CODE_visible_submetre", "CODE_visible_10m", "CODE_multi_site",
        "CODE_site_text", "CODE_site_specificity", "CODE_locality", "CODE_county", "CODE_lat", "CODE_lon", "CODE_loc_confidence", "CODE_note"]
for c in ("A", "B"):
    with open(f"coding/coder_{c}.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["row", "id", "title", "summary"] + cols)
        for i, r in enumerate(rows, 1): w.writerow([i, r["id"], r["label_en"], (r["text_orig"] or r["text_kohesio"])] + [""] * len(cols))
print("sheets written", len(rows))
