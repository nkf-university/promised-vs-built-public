# Promised vs. Built

Turning EU cohesion project records into claims that aerial imagery can check.
Group project for *Prompt Engineering for Economists* (University of St. Gallen, course 5,241, autumn 2026).

Paper: `paper/main.pdf` (ACM format). Every number in it is produced by the scripts in `src/` and written to `paper/numbers.tex`.

## Authors

Seraphin Barth, Niklas Klement Fellner, Mario Frei, Leo Marti, Antoine Reill (University of St. Gallen).

## Use of AI

We used AI tools (Anthropic's Claude) for coding, analysis and drafting. The team set the direction of the work and checked the outputs. The LLM runs that are part of the method are documented in the paper and logged in `logs/llm_log.jsonl`.

## Reproduce

```
export ANTHROPIC_API_KEY=...        # your own key; never commit it
python src/00_download_lists.py     # Kohesio lists (theme x region)
python src/01_fetch_details.py      # project details (not included here, ~9k files)
python src/02_frame.py              # frame, gold sample, analysis sample
python src/04_llm_runs.py dev_grid  # then: stability, production
python src/08_geocode.py
python src/09_control_detect.py && python src/11_control_eval.py
python src/10_project_images.py && python src/12_project_detect.py
python src/13_numbers.py && python src/14_rq4.py && python src/15_appendix_tables.py
cd paper && pdflatex main && bibtex main && pdflatex main && pdflatex main
```

All LLM calls are logged in `logs/llm_log.jsonl` (model returned by the API, date, prompt hash, tokens, cost, raw reply) and cached, so rerunning the scripts rebuilds every table without new calls. Total API spend: about $6.33 for 5,882 calls (token counts times published prices; the invoice is the authority).

## Data sources

Kohesio (European Commission), OpenStreetMap Nominatim, Esri World Imagery Wayback, Copernicus Sentinel-2 via Microsoft Planetary Computer. Image tiles are not redistributed here.
