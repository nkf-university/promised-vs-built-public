"""Fetch Kohesio project details (categories, coordinates, original-language text) for every
project in the Romania 2014-20 list download. Cached per project in data/raw/details/."""
import csv, io, glob, json, os, subprocess, time
from concurrent.futures import ThreadPoolExecutor
csv.field_size_limit(10**9)
ids = set()
for f in glob.glob("data/raw/list_parts/*.csv"):
    for r in csv.DictReader(io.StringIO(open(f, 'rb').read().decode('utf-8', 'replace'))):
        if r['ID'].startswith('Q'): ids.add(r['ID'])
os.makedirs("data/raw/details", exist_ok=True)
names = {}
for f in glob.glob("data/raw/list_parts/*.csv"):
    for r in csv.DictReader(io.StringIO(open(f, 'rb').read().decode('utf-8', 'replace'))):
        names[r['ID']] = r['PROJECT NAME']
import re
PH = r'(construct|build|rehabilit|moderni|extension|extend|expan|enlarg|road|street|bridge|school|kindergarten|nurser|garden|hospital|ambulator|centre|center|park|tram|depot|museum|hall|infrastructure|housing|block|water|sewer|bike|cycl|pedestrian|market|square|motorway|highway|railway|station|port|terminal|church|monument|castle|fortress|stadium|sport|pool|bypass|ring)'
pri = sorted(ids, key=lambda q: (0 if re.search(PH, names.get(q, ''), re.I) else 1, q))
todo = [q for q in pri if not os.path.exists(f"data/raw/details/{q}.json")]
print("ids", len(ids), "todo", len(todo), flush=True)
def get(q):
    for attempt in range(3):
        out = subprocess.run(["curl", "-s", "-m", "60", "-G", f"https://kohesio.ec.europa.eu/api/projects/{q}",
            "--data-urlencode", f"id=https://linkedopendata.eu/entity/{q}", "--data-urlencode", "language=en"],
            capture_output=True).stdout
        try:
            d = json.loads(out)
            if 'item' in d or 'label' in d:
                json.dump(d, open(f"data/raw/details/{q}.json", "w"), ensure_ascii=False); return 1
        except Exception: pass
        time.sleep(2)
    return 0
n = 0
with ThreadPoolExecutor(12) as ex:
    for i, ok in enumerate(ex.map(get, todo), 1):
        n += ok
        if i % 500 == 0: print(i, n, flush=True)
print("done", n, flush=True)
