"""Appendix tables generated from outputs."""
import json, csv, collections
ma = json.load(open("data/derived/model_agreement.json"))
short = {"claude-haiku-5-5": "Haiku 5.5", "claude-haiku-4-5-20251001": "Haiku 4.5", "claude-sonnet-5-5": "Sonnet 5.5"}
short.update({"claude-haiku-4-5-20251001": "Haiku 4.5"})
rows = [f"{short[c['model']]} & {c['prompt']} & {c['input']} & {c['n']} & {c['parse_rate']:.2f} & {c['share_visible_submetre_yes']:.2f} & {c['share_site_specific']:.2f} & {c['mean_in_tok']:.0f} & {c['cost_usd']:.3f} \\\\" for c in ma["configs"]]
open("paper/tab_devgrid_rows.tex", "w").write("\n".join(rows) + "\n")
rv = list(csv.DictReader(open("data/derived/rq4_flag_review.csv")))
F = {f["id"]: f for f in csv.DictReader(open("data/derived/frame.csv"))}
def esc(s): return s.replace("&", "\\&").replace("%", "\\%").replace("_", "\\_").replace("#", "\\#")
rows = [f"{r['id']} & {esc(F[r['id']]['label_en'][:70])} & {r['review'].replace('_', ' ')} & {esc(r['reason'])} \\\\" for r in rv]
open("paper/tab_flags_rows.tex", "w").write("\n".join(rows) + "\n")
L = [json.loads(l) for l in open("logs/llm_log.jsonl")]
by = collections.defaultdict(lambda: [0, 0.0, 0, 0])
for r in L:
    k = (r["run_tag"].split("|")[0].replace("_", " "), r["model_requested"])
    by[k][0] += 1; by[k][1] += r.get("cost_usd", 0); by[k][2] += r.get("input_tokens") or 0; by[k][3] += r.get("output_tokens") or 0
rows = [f"{esc(k[0])} & {short.get(k[1], esc(k[1]))} & {v[0]} & {v[2]:,} & {v[3]:,} & {v[1]:.2f} \\\\" for k, v in sorted(by.items())]
open("paper/tab_cost_rows.tex", "w").write("\n".join(rows) + "\n")
print("ok")
