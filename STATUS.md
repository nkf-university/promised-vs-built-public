# STATUS (overnight build, 18-19 Dec 2026)

Spend cap: $40 (Anthropic key, Claude models only). Ledger: logs/cost_ledger.csv

- [x] S1 Pull Romania 2014-20 (Kohesio API, theme x region), detail fetch (categories, coords, RO text)
- [x] S2 Frame: physical categories, planned end <= 2023-12-31, single-location
- [x] S3 Gold sample 60 (30 dev / 30 test), blank coding sheets, coding manual
- [x] S4 Prompts v1-v4 frozen (hashes)
- [x] S5 Dev grid (3 models x 4 prompts x 2 languages on dev) + v3 stability reruns; logged
- [x] S6a Full extraction on whole frame (3,855; v3, Haiku 5.5)
- [x] S6b Geocoding (Nominatim) of 780 visible new-footprint projects
- [x] S7 Control set: points, Wayback before/after tiles, pre-labels (human audit pending)
- [x] S8 Sentinel-2 change detector on control set
- [x] S9 Vision LLM prompts on control set
- [x] S10 Apply image step to located projects
- [x] S11 Analysis, numbers.tex, figures
- [x] S12 Paper + appendix, compile, reread passes
- [x] S13 Morning report in Claude project (claude/overnight_report_2026-12-19.md)

## Done overnight (19 Dec, ~02:00)
- Compiled draft: paper/main.pdf (8 pages incl. appendix). Human-dependent numbers marked in red.
- Open: human coding (60), audit of 30 control labels, address check, review of 11 flags; then src/05 + scoring script, prompt freeze, single test run.

## Final evaluation (20 December 2026)
- [x] Human sheets returned and cleaned (text coding A and B, control pairs M and N, project reviews R1 and R2)
- [x] Development grid scored against the human coder; error categories; iteration plan committed before the runs
- [x] v5, v6, settings S, R, V on the development split; freeze (Sonnet 5.5, v3, reasoning on); test split run once
- [x] Detectors re-evaluated against human labels; vision prompts p1c and p3; project reviews; location check
- [x] paper/numbers_final.tex, generated tables, paper and appendix rebuilt

## Rework (21 December 2026)
- [x] One research question with three sub-questions (reliable, scalable, cost-effective); introduction rewritten around monitoring under moral hazard
- [x] Second text coder scored as a human coder: human-human agreement for the text step, model against both coders and against the labels both agree on
- [x] Plain names in the paper for the two people (Person A, Person B), configurations and image prompts (map in README)
- [x] Audit-chain figure, title block with student IDs, page numbers
- [x] Location section: share of official points more than 1 km from the site reported for both coders; median explained

## Revision after team comments (21 December 2026, second pass)
- [x] All annotations from the three commented PDFs turned into a checklist and worked through
- [x] Text rewritten in a more formal academic register; abstract, introduction and conclusion without unsupported claims
- [x] Cost figures stated with unit and basis (US cents per project record, one model call per record, tokens times list prices)
- [x] Five limitations, each with its reason and its consequence for the results
- [x] New figures: agreement by prompt version and model (figures/prompts.pdf), distance of official coordinates (figures/distance.pdf); consistent naming in the agreement figure
- [x] Title block: student ID under each name, university once

## Team rewrite of the main text (21 December 2026, third pass)
- [x] Running text of Sections 1 to 10, abstract and keywords replaced word for word by the team's rewritten draft (`promised_vs_built_rewritten.pdf`); tables, figures, captions, references and appendix unchanged
- [x] Rebuilt PDF compared with the draft: all 8,379 words of the draft's text found in order, paragraph by paragraph
- [x] Title page: Antoine Reil, student IDs for Fellner, Marti and Reil
- [ ] 16 `[CHECK]` markers from the draft are still printed in the text (switch: `\CHECK` in `paper/main.tex`)
- [ ] Student IDs for Seraphin Barth and Mario Frei
