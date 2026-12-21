# Promised vs. Built

Turning EU cohesion project records into claims that aerial imagery can check.

Research question: to what extent can large language models combined with aerial and satellite imagery provide a scalable, reliable and cost-effective approach to monitoring the physical implementation of infrastructure projects funded under EU cohesion policy?
Group project for *Prompt Engineering for Economists* (University of St. Gallen, course 5,241, autumn 2026).

Paper: `paper/main.pdf` (ACM format). Student IDs for the title page are set in `paper/student_ids.tex`. The numbers in its tables, figure captions and appendix are produced by the scripts in `src/` and written to `paper/numbers.tex` and `paper/numbers_final.tex`. The running text of Sections 1 to 10 follows the team's rewritten draft of 21 December, in which the figures are typed in.

## Authors

Seraphin Barth, Niklas Klement Fellner, Mario Frei, Leo Marti, Antoine Reil (University of St. Gallen).

## Use of AI

We used AI tools (Anthropic's Claude) for coding, analysis and drafting. The team set the direction of the work and checked the outputs. The LLM runs that are part of the method are documented in the paper and logged in `logs/llm_log.jsonl`.

## Reproduce

```
export ANTHROPIC_API_KEY=...        # your own key; never commit it
# first build (18-19 December 2026)
python src/00_download_lists.py     # Kohesio lists (theme x region)
python src/01_fetch_details.py      # project details (not included here, ~9k files)
python src/02_frame.py              # frame, gold sample, analysis sample
python src/04_llm_runs.py dev_grid  # then: stability, production
python src/08_geocode.py
python src/09_control_detect.py && python src/11_control_eval.py
python src/10_project_images.py && python src/12_project_detect.py
python src/13_numbers.py && python src/14_rq4.py   # paper/numbers.tex (needs the detail files)
# evaluation against the human labels (20 December 2026)
python src/16_human_clean.py        # human/raw/*.csv -> human/clean/*.csv + cleaning log
python src/18_iterations.py dev     # v5, v6, settings S and R on the development split
python src/18_iterations.py test claude-sonnet-5-5 v3 R   # frozen configuration, test split, once
python src/20_frame_sample_frozen.py && python src/24_funnel_sensitivity.py
python src/19_text_eval.py          # text step vs. the human coder
python src/21_control_human.py run  # vision p1c, p3 on the control sites, then the evaluation
python src/22_project_review.py run # vision on project pairs, then the two human reviews
python src/23_location_eval.py      # hand-placed points vs. Kohesio point and geocoder
python src/25_numbers_final.py && python src/fig_agreement.py && python src/fig_examples.py && python src/fig_prompts.py && python src/fig_distance.py
cd paper && pdflatex main && bibtex main && pdflatex main && pdflatex main
```

All LLM calls are logged in `logs/llm_log.jsonl` (model returned by the API, date, prompt hash, tokens, cost, raw reply) and cached, so rerunning the scripts rebuilds every table without new calls. Total API spend: $14.37 for 7,843 calls (token counts times published prices; the invoice is the authority). The scripts that draw on image crops fetch them again from Esri Wayback.

## Human labels

`human/raw/` holds the cell values of the returned sheets, `human/clean/` the cleaned versions and the cleaning log, `human/INSTRUCTIONS_*.md` and `coding/CODING_MANUAL.md` the written instructions, `human/packet_key.csv` the link between packet items and control sites. Two team members coded the 60 sample projects by hand. Person A (`coder_B`) is the reference for prompt selection; Person B (`coder_A`) gives the human-human agreement (paper, Appendix C).

File names and the names used in the paper:

| In the files | In the paper |
|---|---|
| `coder_B`, sheet B | Person A (text coding) |
| `coder_A`, sheet A | Person B (text coding) |
| `packet_M`, `packet_N` (control pairs) | Person A, Person B |
| `R1`, `R2` (project review) | Person A, Person B |
| `production` (Haiku 5.5, v3) | low-cost configuration, full run |
| `frozen` (Sonnet 5.5, v3, reasoning on) | selected configuration |
| variants `S`, `R`, `V` | v3 + schema, v3 + reasoning, v3 + vote |
| `prompts/vision/p1`, `p1c`, `p2`, `p3` | short question, short question with circle drawn, describe then decide, labelling instructions |

## Prompts

`prompts/v1.txt` to `v6.txt` (extraction) and `prompts/vision/p1.txt` to `p3.txt` (image step). `prompts/ITERATION_PLAN.md` and `prompts/vision/ITERATION_PLAN.md` record what was fixed before the iterations ran and what came out.

## Data sources

Kohesio (European Commission), OpenStreetMap Nominatim, Esri World Imagery Wayback, Copernicus Sentinel-2 via Microsoft Planetary Computer. Image tiles are not redistributed here.
