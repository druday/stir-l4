# Calibration version eval-c7 (December 2026)

A calibration version on the `evaluation` branch only. `main` stays at release 1.0.

- **What changed:** four recall rules in the code part of Step 8 (Search Strategy, decision D). The framing step, the
  seven readers, the merge and the proposed narrowing elements are those of eval-c5 and eval-c6, and so is the
  prompt text. The steps, elements, flows and stocks of STIR-L4 are unchanged.
- **Step 8 builder v8** (`eval/tools/step8_v8/`, run with `pipeline_v8.sh PMID`) is v7 plus:
  - **R8-2, a text anchor for each concept.** A reader who proposed a broad term counts as a supporter of the
    narrower terms inside it. The text term with the support of at least 5 of 7 readers that finds the most test
    records is added when the merge left it out, and is protected from pruning when all readers support it and it
    finds at least 90% of its block's test records.
  - **R8-3, the trial filter is tested.** If the fixed trial filter loses more than 5% of the development records, a
    completed form replaces it once. No design element is stacked on a trial filter.
  - **R8-4, headings do not push out a cheap text word.** A text word is kept when some test record would otherwise be
    found through headings only, while the word costs under 5% of the string.
  - **R8-5, pruning keeps every test record.** v7 protected two thirds of the readers' test records in pruning. v8
    protects all of them.
- **Tested and left out:** R8-1, repeated pruning on fresh costs. It cut size from 1.29x to 1.07x, but lost 8 of 1,398
  reference reports (0.57 points; limit 0.3), three of them in one review (limit one). A softer setting also failed.
- **How the rules were made:** ten agents diagnosed oversized or incomplete strings in groups 1 to 5, and one designed
  the rules. R8-5 was added after group 5 was scored, and was prompted by one of its reviews. The code was reviewed
  before the arms were run, and R8-5 before the freeze. The acceptance criteria were written before any arm was scored
  (`ACCEPTANCE_CRITERIA.txt`); a separate agent recomputed the scores and reached the same decisions.
- **Frozen before the held-out test:** commit 0be8a2f (checksums in `eval/tools/step8_v8/SHA256SUMS`).

## Results (relative recall against each review's own search; size = records / benchmark)

v7 and v8 are built from the same strand run of each review, so they differ by the Step 8 rules alone.

| Group | Role for v8 | Relative recall, v7 | Relative recall, v8 | Size, v7 | Size, v8 |
|---|---|---|---|---|---|
| 1 (5 reviews) | used to build the rules | 93/95 (98%) | 95/95 (100%) | 0.85x | 0.94x |
| 2 (5 reviews) | used to build the rules | 608/621 (98%) | 616/621 (99%) | 1.23x | 1.31x |
| 3 (5 reviews) | used to build the rules | 212/226 (94%) | 222/226 (98%) | 2.42x | 2.55x |
| 4 (6 reviews) | used to build the rules | 54/59 (92%) | 55/59 (93%) | 1.26x | 1.27x |
| 5 (5 reviews) | used to build the rules; held out for v7 | 384/397 (97%) | 388/397 (98%) | 0.91x | 0.99x |
| 6 (5 reviews) | held out; scored once after the freeze | 200/211 (95%) | 204/211 (97%) | 3.31x | 3.62x |

Group 6 per review (v7, then v8):

| Review | Relative recall | Records | Benchmark | Size |
|---|---|---|---|---|
| 41140449 | 5/5, 5/5 | 94, 94 | 24 (reported) | 3.92x, 3.92x |
| 41377907 | 57/61, 58/61 | 21,992, 22,844 | 1,247 (reported) | 17.64x, 18.32x |
| 39993397 | 39/39, 39/39 | 1,212, 1,228 | 2,005 (translated) | 0.60x, 0.61x |
| 40929171 | 83/89, 85/89 | 7,317, 9,292 | 5,929 (reported) | 1.23x, 1.57x |
| 42360746 | 16/17, 17/17 | 1,680, 1,886 | 552 (translated) | 3.04x, 3.42x |

Group 5 per review, v7 (its held-out test): 40040862 11/11 at 5.44x; 31585960 218/226 at 0.80x; 33428616 110/110 at
1.24x; 32544153 34/39 at 0.19x; 35697365 11/11 at 1.23x.

All 31 training reviews so far, v8: 1,580 of 1,609 reference reports (98.2%) on the 28 reviews with a reference set;
two reviews below 90% (34233900 12/14; 32544153 35/39), none below 80%; median size 1.28x; 16 of 28 at or under 1.5x.
Absolute recall of the included reports indexed in PubMed: 1,873 of 2,043 (91.7%); v7 1,840 (90.1%).

- **Pass rule:** recall is the gate (pooled at least 90%, no review below 80%). v8 passes it on group 6. Size is a
  tracked target of 1 to 1.5x by the end of the 50 training reviews, and **group 6 misses it**.
- **Open problem, size.** Without 41377907, group 6 is 12,500 records against 8,510 (1.47x). That review's string joins
  very general words (intervention, program, policy, digital) with OR, and the limit to children was refused
  because it lost 3 of 37 test records, just over the 5% allowed. This is the next target.
- **Correction, date cap.** PubMed is capped at each review's last search date (`capdate.py`). Before this version the
  cap was read from a field that holds the first search date when a review reports both. Two group 5 runs were stopped
  and restarted for this. One earlier review (29183961) keeps its first cap as a recorded deviation.
- **Correction to eval-c6.** 40040862 was listed there as excluded because its stored protocol record belonged to
  another review. The right record was found and the review is in group 5.
- **Limitation, agent surroundings.** The command-line client added text of its own to every agent conversation in
  all versions up to this one: the working folder path, which contains the review's PubMed ID, and an index of the
  investigator's project notes. The index names this study but holds no search, included study or result of any review,
  and the agents' PubMed tool blocks the review itself. The surroundings are removed from the next version on, and
  the searches of group 6 are built again without them to measure any effect.
- **Models:** framing and narrowing proposals, Claude Opus 5.6; readers, Claude Sonnet 5.6. Correction added with eval-c8:
  the CLI alias `sonnet` had moved from 5.5 to 5.6 before these runs, and this note first gave only the alias.
- **Limits:** one run per review; only the group 6 row tests v8; no reader test record is left as an independent check
  inside the builder; the reviews' own searches are translated to PubMed with listed approximations.
