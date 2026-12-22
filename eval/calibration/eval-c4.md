# Calibration version eval-c4 (December 2026)

A calibration version on the `evaluation` branch only. `main` stays at release 1.0.

- **Built from:** eval-c3 (prompt unchanged in c3.1 and c3.2), by `build_eval_c4.py` from `eval-c4_edits.json`.
- **How the edits were made:** five agents each diagnosed one group-1 review from its dialogues, tool calls and a
  block-by-block test of what each string missed; a sixth drafted general edits; a seventh checked them
  adversarially (exact match, no review-specific terms, conflicts with R1-R12, risk of over-broad strings) and
  revised every edit. The build script refuses any edit containing a term from an evaluation review.
- **Recurring causes:** (1) concepts narrowed to the protocol's or the team's literal words, while a search must be
  more sensitive than the criteria; (2) circular or narrow test sets; (3) qualifiers, measurement conditions and
  role words turned into AND blocks; (4) class members (older ones, comparators) struck, and categories searched by
  generic words alone; (5) pruning that dropped members and synonyms; (6) tightening by blocks that lose records.
- **Edits (Step 8):** sensitivity principle; qualifiers and role words are screening criteria; implied design shown
  as a DRAFT with and without a named validated filter; every class member kept, lists the protocol points to
  rebuilt by retrieval; test set admitted on the two starting concepts read broadly, covering every arm and member;
  a block that loses a test record is widened first; no pruning of members or synonyms; tightening order (design
  filter, term pruning, then a lossless block).
- **Harness changes made with eval-c4 (reported as deviations):** researcher prompt v4 (lists the team lacks are
  rebuilt by the assistant, not recorded as gaps; search terms within the summary's concepts are accepted; no
  narrower restating of the summary); fast Step 8 test with neutral packet-level hand-overs; PubMed tools 2.3
  (retries of NCBI error replies, a shared rate limit, faster block audit); size benchmark of review 39513185
  corrected from 1,061 (the CINAHL row) to 9,833 (the Ovid MEDLINE row).
