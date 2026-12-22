# Calibration version eval-c5 (December 2026)

A calibration version on the `evaluation` branch only. `main` stays at release 1.0.

- **What changed:** only how Step 8 (Search Strategy, decision D) turns the question into a PubMed string. The ten
  elements, the 27 flows and the 12 steps of STIR-L4 are unchanged, and the prompt text is that of eval-c4.
- **Step 8 builder v6** (`eval/tools/step8_v6/`, run with `pipeline_v6.sh PMID`):
  1. One framing step fixes the concepts every eligible study must be about.
  2. Seven independent readers, each with a different discovery route, propose terms for each concept and collect
     a test set of eligible primary studies, each marked as found by citation or by search.
  3. Code merges the terms (`merge_v4.py`): terms are counted by distinct readers, chosen on a development part of
     the pooled test set and reported on a held-out validation part.
  4. A judge proposes narrowing elements the protocol names; code decides (`step8_v6.py`). An element is added only
     if it removes at least 30% of the records, loses at most 5% of the development records, and loses at most
     max(1, 5%) of the development records found by citation. One fixed observational-design block is tested on
     every review that has no design filter, under the same rule.
  5. Code prunes in the final string. It protects each concept's anchor heading and the text words that appear in
     the protocol summary, keeps any text word that costs under 1% of the merged string, and tests every other term.
- **How the rules were made:** four agents each diagnosed one failure of the previous builder on group 2 (stage by
  stage: merged, narrowed, pruned), a fifth designed general rules with measured effects, a sixth tried to refute
  them and revised three of the four. No rule contains a term, condition or study from an evaluation review.
- **Frozen before the held-out test:** commit cb6d7c3 (checksums in `eval/tools/step8_v6/SHA256SUMS`).

## Results (relative recall against each review's own search; size = records / benchmark)

| Group | Role | Pooled relative recall | Lowest review | Pooled size |
|---|---|---|---|---|
| 1 (5 reviews) | used to build the rules | 93/95 (98%) | 93% | 1.24x |
| 2 (5 reviews) | failures shaped the rules | 608/621 (98%) | 91% | 1.39x |
| 3 (5 reviews) | held out; run once after the freeze | 215/226 (95%) | 92% | 9.70x |

Group 3 per review: 32404325 13/14 at 2.16x; 34765951 22/24 at 0.60x; 35140066 40/40 at 2.02x; 39378035 21/22 at
1.36x; 39379104 119/126 at 16.71x. Absolute recall of the included reports indexed in PubMed, group 3: this
builder 250/275, the reviews' own searches 226/275.

- **Pass rule (updated 2026-12-22):** recall is the gate (pooled at least 90%, no review below 80%); size is a
  tracked target of 1 to 1.5x by the end of the 50 training reviews. Group 3 passes the recall gate.
- **Open problem:** size on reviews whose two concepts are both very broad (39379104: 180,284 records against
  10,788). Without that review, group 3 is 14,830 records against 9,327 (1.59x).
- **Models:** framing and narrowing proposals, Claude Opus 5.6; readers, Claude Sonnet (CLI alias `sonnet`).
- **Limits:** one run per review; the reviews' own searches are translated to PubMed with listed approximations;
  for four of the five group 3 reviews the size benchmark is the translated search's count, since the review
  reports no MEDLINE yield.
