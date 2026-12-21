# Calibration version eval-c1 (December 2026)

This is a calibration version of the release 1.0 prompt, made during the STIR-L4 evaluation study. It is on the
`evaluation` branch only. `main` stays at release 1.0 until the final calibrated version is frozen.

- **Built from:** release 1.0 as on `main` (commit 82b8a0e), by `build_eval_c1.py` (checked edits).
- **Evidence:** training group 1 of the evaluation, 5 reviews, one run each. Every run passed the calibration
  quiz (16/16) and reached a certified search strategy. Across the 5 reviews, the final PubMed strings retrieved
  48 of the 189 included reports indexed in PubMed (25%). The same model without STIR-L4 retrieved 100 (53%).
- **Generality:** the edits are general rules. They contain no term, condition or study from any review in the
  evaluation.

## What changed and why

| Issue seen in group 1 | Edit |
|---|---|
| Every concept the objective named became an AND block (outcomes, design, adults, adverse effects, cost). One string with a required cost block found none of a review's included reports. | Step 8 (a): the population or condition AND the intervention or exposure; outcomes, settings, qualifiers and secondary aims are left to screening; several aims share one string. |
| Ad hoc design blocks (for example randomized AND placebo). | Step 8 (b): a design block only when the criteria restrict design, using a validated filter found by retrieval. |
| A category concept ("medications") was searched only as a category, never as its members. | Step 8 (c): categories are expanded into their members by retrieval (MeSH tree, pharmacological actions, headings of relevant records). |
| No recall check when the team named no known studies. | Step 8 (d): a test set from scoping records, confirmed by a member and checked by a tool call. |
| What each narrowing block cost was never shown. | Step 8 (d): the cost of each block beyond the first two, in records and test-set records. |
| The status line stayed at an earlier open step for many replies while planning moved on. | Status line: name the step being worked on, and add any earlier step still open. |
