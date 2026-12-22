# Calibration version eval-c6 (December 2026)

A calibration version on the `evaluation` branch only. `main` stays at release 1.0.

- **What changed:** three size rules in the code part of Step 8 (Search Strategy, decision D). The framing step, the
  seven readers, the merge and the proposed narrowing elements are those of eval-c5, and so is the prompt text.
- **Step 8 builder v7** (`eval/tools/step8_v7/`, run with `pipeline_v7.sh PMID`) is v6 plus:
  - **R5, one form per term.** A term chosen both quoted and unquoted is one term. In v6 each form hid the other's
    cost, so a costly heading was tested last and could survive on one test record. The forms are now merged and
    the survivor's true cost is measured before pruning.
  - **R6, evidence floor.** A text word that costs under 1% of the merged string is kept without a test only if it
    finds at least one record of the readers' test set. The rule is switched off when the narrowed string finds
    fewer than 40 test records.
  - **R7, humans limit.** When the protocol agent proposed it, the limit is added if it loses no development record
    the string still finds. It no longer needs a 30% cut.
- **How the rules were made:** four agents diagnosed why v6 strings were large (one review at 17x, two at about 2x,
  three carried over, and one across all reviews); a fifth designed rules with measured effects on the 14
  reproducible development reviews; a sixth tried to refute them and revised two of the three; two more reviewed
  the production code before the freeze. No rule contains a term, condition or study from an evaluation review.
- **Rejected on the numbers:** lowering or removing the 1% floor; restricting costly terms to title or major topic;
  relaxing the 30% minimum cut for narrowing elements; a cost test at pruning. Each lost reference reports.
- **Frozen before the held-out test:** commit 6c5654b (checksums in `eval/tools/step8_v7/SHA256SUMS`).

## Results (relative recall against each review's own search; size = records / benchmark)

v6 and v7 are built from the same strand run of each review, so they differ by the Step 8 rules alone.

| Group | Role for v7 | Relative recall, v6 | Relative recall, v7 | Lowest review, v7 | Size, v6 | Size, v7 |
|---|---|---|---|---|---|---|
| 1 (5 reviews) | used to build the rules | 93/95 (98%) | 93/95 (98%) | 93% | 1.19x | 0.85x |
| 2 (5 reviews) | used to build the rules | 608/621 (98%) | 608/621 (98%) | 91% | 1.39x | 1.23x |
| 3 (5 reviews) | used to build the rules | 215/226 (95%) | 212/226 (94%) | 92% | 14.96x | 2.42x |
| 4 (6 reviews) | held out; scored once after the freeze | 55/59 (93%) | 54/59 (92%) | 85% | 1.34x | 1.26x |

Group 4 per review (v6, then v7):

| Review | Relative recall | Records | Benchmark | Size |
|---|---|---|---|---|
| 32437700 | 8/8, 8/8 | 4,085, 3,995 | 2,963 (reported) | 1.38x, 1.35x |
| 41171824 | 23/24, 23/24 | 6,622, 6,401 | 4,963 (reported) | 1.33x, 1.29x |
| 41210387 | 11/13, 11/13 | 1,263, 919 | 1,034 (reported) | 1.22x, 0.89x |
| 34233900 | 13/14, 12/14 | 288, 272 | 221 (translated) | 1.30x, 1.23x |
| 38596615 | not scored: its printed search finds 0 of its 5 indexed reports | 1,023, 872 | 788 (reported) | absolute 4/5, 4/5 |
| 37965432 | not scored: its search has a full-text limit that cannot be rebuilt | 14,477, 12,880 | none usable | absolute 98/108, 98/108 |

Absolute recall of the included reports indexed in PubMed, group 4: v6 165/183, v7 164/183; the reviews' own
searches as translated 85/183. On the four reviews with a relative-recall score: v6 63/70, v7 62/70, own searches 59/70.

- **Pass rule:** recall is the gate (pooled at least 90%, no review below 80%); size is a tracked target of 1 to
  1.5x by the end of the 50 training reviews. Both builders pass the recall gate on group 4, and both are inside
  the size target there.
- **Size benchmarks changed in this version.** Flow diagrams were read for every review without a reported MEDLINE
  yield; five show one and it replaced the translated count (33591983 = 897; 32404325 = 2,075; 34765951 = 2,183;
  39379104 = 4,294; 32437700 = 2,963). The eval-c5 figures for groups 1 and 3 (1.24x, 9.70x) used translated
  counts and are superseded by the v6 column above.
- **One review was excluded:** 40040862, whose stored protocol record belonged to a different review. (Corrected in
  eval-c7: the right record was found and the review is in group 5.)
- **Open problem:** six development reviews stay above 1.5x under v7 (33591983 2.89x, 40212046 4.07x, 32404325
  2.65x, 35140066 1.96x, 39379104 4.07x, 40053352 1.57x). The diagnosis attributes most of this to reviews whose
  own search is narrower than their protocol summary (fewer outcomes, a population block, or date and language
  limits the summary does not state).
- **Models:** framing and narrowing proposals, Claude Opus 5.6; readers, Claude Sonnet (CLI alias `sonnet`).
- **Limits:** one run per review; group 4 has four reviews with a relative-recall score and 59 reference reports;
  v7's rules were set on groups 1 to 3, so only the group 4 row is a test; R6 and its switch use the validation
  third of the readers' test set; the reviews' own searches are translated to PubMed with listed approximations.
