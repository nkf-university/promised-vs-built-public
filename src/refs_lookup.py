import requests, json, time
cand = json.load(open("paper/refs_candidates.json"))
Q = {"gilardi2023": "ChatGPT outperforms crowd workers for text-annotation tasks",
 "calderon2025": "The Alternative Annotator Test for LLM-as-a-Judge",
 "bachtrogler2023": "EU cohesion policy on the ground: analyzing small-scale effects using satellite data",
 "benyishay2017": "Geocoding aid projects satellite evaluation BenYishay",
 "decarolis2020": "Decarolis bureaucratic competence procurement outcomes public works",
 "fazekas2016": "From corruption to state capture: a new analytical framework with empirical applications from Hungary",
 "cohen1960": "A coefficient of agreement for nominal scales",
 "landis1977": "The measurement of observer agreement for categorical data",
 "wilson1927": "Probable inference, the law of succession, and statistical inference",
 "hanley1983": "If nothing goes wrong, is everything all right? Interpreting zero numerators",
 "korinek2023": "Generative AI for Economic Research: Use Cases and Implications for Economists",
 "gentzkow2019": "Text as Data Gentzkow Kelly Taddy",
 "becker2010": "Going NUTS: The effect of EU Structural Funds on regional performance",
 "charron2014": "Regional governance matters: quality of government within European Union member states",
 "olken2007": "Monitoring Corruption: Evidence from a Field Experiment in Indonesia",
 "henderson2012": "Measuring Economic Growth from Outer Space",
 "drusch2012": "Sentinel-2: ESA's Optical High-Resolution Mission for GMES Operational Services",
 "zha2003": "Use of normalized difference built-up index in automatically mapping urban areas from TM imagery"}
for k, q in Q.items():
    for attempt in range(3):
        try:
            r = requests.get("https://api.openalex.org/works", params={"search": q, "per_page": 3, "mailto": "noreply@anthropic.com"}, timeout=30).json()
            cand[k + "_oa"] = [{"title": i.get("title"), "authors": [a["author"]["display_name"] for a in i.get("authorships", [])][:6], "year": i.get("publication_year"),
                "journal": ((i.get("primary_location") or {}).get("source") or {}).get("display_name"), "doi": i.get("doi"),
                "volume": (i.get("biblio") or {}).get("volume"), "issue": (i.get("biblio") or {}).get("issue"), "first_page": (i.get("biblio") or {}).get("first_page"), "last_page": (i.get("biblio") or {}).get("last_page"), "cited": i.get("cited_by_count")} for i in r["results"]]
            break
        except Exception: time.sleep(3)
    time.sleep(1)
json.dump(cand, open("paper/refs_candidates.json", "w"), indent=1, ensure_ascii=False)
for k in Q:
    v = cand.get(k + "_oa") or [{}]
    t = v[0] if v else {}
    print(f"{k}: {t.get('authors', [])[:3]} {t.get('year')} | {str(t.get('title'))[:80]} | {str(t.get('journal'))[:35]} | {t.get('doi')} | v{t.get('volume')} p{t.get('first_page')}-{t.get('last_page')}")
