# Iteration plan for the image step

Written on 20 December 2026 (committed as b7c15a7), after the human labels for 60 control sites came back and before any of the
runs below was made or scored.

## What the review of the first runs showed

1. **The circle was never drawn.** Prompts p1 and p2 refer to a yellow circle of 60 m radius, but
   `src/09_control_detect.py` sent the raw crops without it. The human labellers saw the circle. Haiku 5.5
   answered "unclear" for 99 of 132 sites under p1.
2. **The reference labels were too strict.** The first labels (made by Claude from the same crops) call 38 of
   132 usable sites built. On the 60 sites that people labelled, the people mark built about twice as often,
   mostly small additions (a garage, a paved yard), and never the reverse.

## Two changes, one at a time

- **p1c = p1 with the circle drawn on both crops.** Text unchanged. Expectation: fewer "unclear" answers
  (Haiku 5.5), higher sensitivity.
- **p3 = the written instructions the human labellers received, turned into a prompt, with the circle
  drawn.** Expectation: answers closer to the human labels than p1c, mainly through higher sensitivity for
  small additions; risk: more unchanged sites called built.

Models: Sonnet 5.5 (p1c, p3), Haiku 5.5 (p1c, p3), Opus 5.5 (p3) as a larger-model check.

## Reference and selection rule, fixed now

Reference: the human label of a site; for the 15 sites that two packets share, the label both agree on.
Sites where the two disagree and sites a person marked unusable are left out and counted. A model answer of
"unclear" or "unusable" on a usable site counts as "no change".
Selection: the calibration half of the existing random split (seed 20261219), restricted to human-labelled
sites; highest balanced accuracy wins; a tie within 0.02 goes to the cheaper configuration. The held-out
half is reported once. The winner is then applied to the project pairs.

## Outcome (20 December 2026, after the runs)

Calibration half (30 sites): Haiku 5.5 with p3 has the best balanced accuracy (0.74) and is the rule's winner.
Held-out half (22 sites, 4 of them unchanged): 0.58, below Sonnet 5.5 with p1 (0.83). No detector is declared
frozen; the project results rest on the two human reviews, and every detector is scored against them.
