# Iteration plan for the extraction prompt

Written on 20 December 2026 (committed as 901a1b3), after the development grid (v1 to v4) was scored against the human
coder on the 32 development projects, and before v5, v6 or any configuration below was run and before any
model output on the 28 test projects was compared with a human label.

## What the development errors show (three best title-and-summary configurations)

| Category | What happens | Count (Haiku 5.5, v3) |
|---|---|---|
| E1 hidden extension | Title says rehabilitation or modernisation, the summary adds an extension; model codes rehabilitation, no new footprint | 3 of 5 type errors |
| E2 unclear vs. no | The human codes footprint or visibility "unclear" (energy renovation, heritage restoration); the model answers "no" | 4 of 12 footprint errors, 9 of 12 visibility errors |
| E3 value outside the schema | multi_site returned as "unclear", "false" or empty | 6 of 9 multi-site errors |
| E4 networks | Water, sewer and district-heating networks: the human expects visible works, the model does not | 2 projects |

E2 and E4 are disagreements about the manual, not about the text; they go to the discussion, not into a prompt.

## Two prompt versions, one change each (parent: v3)

- **v5 = v3 + one instruction** ("read the whole summary; an added extension, body, hall or field decides the
  class"). Aimed at E1. Expectation: fewer extension-coded-as-rehabilitation errors and a higher kappa on the
  checkable label for Haiku 5.5; risk: rehabilitations over-coded as extensions.
- **v6 = v3 + two contrasting worked examples** (a rehabilitation title with an extension in the summary; a
  rehabilitation without one), no added instruction. Aimed at E1 by demonstration instead of instruction.
  Expectation: same direction as v5; larger gain for the smaller models, as with the examples added in v3.
  Both examples come from frame projects outside the gold sample (Q2740998, Q2745499).

## Three settings on the unchanged v3 prompt (not prompt versions)

- **S, schema-enforced output**: the answer is returned through a tool whose input schema lists the allowed
  values. Aimed at E3. Expectation: no value outside the schema; other fields unchanged.
- **R, built-in reasoning on** (the two 5.5 models; adaptive, effort high). Expectation: better footprint and
  visibility fields at higher cost.
- **V, majority vote over three runs** (uses the stability reruns already logged). Expectation: small gain
  where runs flip (3 to 8% of answers).

## Selection rule, fixed now

Candidates: every title-and-summary configuration (3 models x v1 to v6, plus S, R and V on v3).
1. Primary metric: Cohen's kappa against the human coder (sheet B) on the development split for the binary
   label the pipeline acts on, `checkable` (new footprint = yes and visible at sub-metre = yes).
2. Configurations within 0.02 of the best are tied; ties go to the higher kappa on `site_named`, then to the
   lower cost per project.
3. The winner is frozen and run once on the 28 test projects. The production configuration (v3, Haiku 5.5,
   fixed on 18 December before any human label existed) is scored on the same test projects and on all 60.

## Outcome on the development split and freeze (20 December 2026, committed as fcc3e96 before the test run)

Kappa on `checkable` against the human coder, 32 development projects: Haiku 4.5 with v2 0.86; Sonnet 5.5
with v3 and setting S, R or V 0.86 each; these four are tied under rule 2. Kappa on `site_named`: 0.66 for
Haiku 4.5 with v2, 0.87 for the three Sonnet settings. Cost per project: R 0.81, S 1.05, V 1.90 US cents.
**Frozen configuration: Claude Sonnet 5.5, prompt v3, title and summary, built-in reasoning on.**
Neither v5 nor v6 beat v3 for any model by more than 0.02 on the primary metric.
