import subprocess,itertools,csv,io,sys
from concurrent.futures import ThreadPoolExecutor
E="https://linkedopendata.eu/entity/"
themes={"TO04":"Q236692","TO06":"Q236694","TO07":"Q236695","TO09":"Q236697","TO10":"Q236698","TO05":"Q236693"}
regions=["Q2576733","Q2576722","Q2576726","Q2576728","Q2576729","Q2576727","Q2576737","Q2576738"]
def get(args):
    th,rg=args
    out=f"parts/{th}_{rg}.csv"
    cmd=["curl","-s","-m","300","-G","https://kohesio.ec.europa.eu/api/projects/download/csv",
      "--data-urlencode",f"country={E}Q28","--data-urlencode",f"programmingPeriod={E}Q7333084",
      "--data-urlencode",f"theme={E}{themes[th]}","--data-urlencode",f"region={E}{rg}","--data-urlencode","language=en","-o",out]
    subprocess.run(cmd)
    t=open(out,'rb').read().decode('utf-8','replace')
    csv.field_size_limit(10**9)
    n=len(list(csv.DictReader(io.StringIO(t))))
    return th,rg,n
import os; os.makedirs("parts",exist_ok=True)
with ThreadPoolExecutor(4) as ex:
    for r in ex.map(get, itertools.product(themes,regions)): print(*r, flush=True)
