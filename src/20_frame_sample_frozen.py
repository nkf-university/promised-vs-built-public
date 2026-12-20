"""Does the choice of configuration move the funnel? Frozen configuration (Sonnet 5.5, v3, reasoning on) on a
random 300 frame projects outside the gold sample (hash order, seed 20261220), compared with the production
labels (Haiku 5.5, v3) for the same projects. Output: data/derived/llm_frame_sample_frozen.csv."""
import sys, csv, hashlib, importlib
sys.path.insert(0, "src"); it = importlib.import_module("18_iterations")
from concurrent.futures import ThreadPoolExecutor
gold = {g["id"] for g in csv.DictReader(open("data/derived/gold_sample.csv"))}
F = [r for r in csv.DictReader(open("data/derived/frame.csv")) if r["id"] not in gold]
F.sort(key=lambda r: hashlib.sha256(("20261220" + r["id"]).encode()).hexdigest()); F = F[:300]
with ThreadPoolExecutor(10) as ex: res = list(ex.map(lambda r: it.job((r, "claude-sonnet-5-5", "v3", "R", "frame_sample_frozen")), F))
it.write("data/derived/llm_frame_sample_frozen.csv", res)
