# Calibration version eval-c2 (December 2026)

A calibration version of the release 1.0 prompt, on the `evaluation` branch only. `main` stays at release 1.0.

- **Built from:** eval-c1 (commit 5c5818b), by `build_eval_c2.py` (checked edits).
- **Evidence:** group 1 re-run on eval-c1, 5 reviews, one run each. Against the reports each review's own search
  finds in PubMed, eval-c1 found 72 of 95 (76%; v1.0 26 of 95), but its strings were 2 to 50 times the size of the
  reviews' own searches. With the pass rule (at least 90% of those reports, and no more records than the review's
  own search), no review passed.
- **Generality:** the edits are general rules. They contain no term, condition or study from any review in the
  evaluation. The size of each review's own search is never shown to STIR-L4.
- **Risk:** the 3,000-record trigger in (f) is a fixed number chosen during calibration; the validation set tests it.

## What changed and why

| Issue seen in group 1 (eval-c1) | Edit |
|---|---|
| The rule "two blocks; outcomes and design to screening" gave condition AND intervention strings with no trial filter, even when the criteria limited the design. | Step 8 (a): as many blocks as the criteria require, including a specific outcome; (b): a validated design filter whenever the design is restricted. |
| Short truncated stems matched thousands of unrelated records. | Step 8 (e): each term's added records and test-set yield checked by a tool call; costly terms with no yield dropped or made specific. |
| No step asked what the team could screen, or showed records per test-set report. | Step 8 (f): records and records per test-set record reported; the team's screening limit asked; above about 3,000 records a tighter version is shown beside the broad one. |
| One string placed the intervention and comparator inside the population block and left the outcome off one branch. | Step 8 (a): one concept per block, both compared interventions in one block; (g): logic check before certifying. |
