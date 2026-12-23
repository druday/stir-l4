# Step 8 builder version 9: tests

All tests use training reviews only. The first test on reviews that no rule has seen is batch 7.

1. The correction and the limit on reviews: replay on 31 stored builds of the 5.6 models.
2. The rule on near terms: choice on 50 builds, one confirmation on 24 new builds of the 5.5 models.
3. The rule on limits.
4. The whole builder on the 31 training reviews, beside the same model without STIR-L4.
5. Tests of the code.

# Part 1. The correction and the limit on reviews

Criteria: `ACCEPTANCE_CRITERIA.txt`. "Fix" is the correction alone; "v9" is the correction with the limit on reviews (R9-1).

### Result

**All five training criteria pass. By the criteria file, the fix is adopted and R9-1 is adopted.** H1 to H3 on the next unseen batch are still open.

- Relative recall: 1,580 of 1,609 (98.2%) in v8 and with the fix, 1,577 (98.0%) in v9.
- Typical size: 1.56x in v8, 1.49x with the fix, 1.29x in v9. Nine reviews stay over 1.5x.
- The packet question said "yes" on 39379104 and "no" on the other 30, three times out of three on every review.
- Every string, record count and list of reports found equals the design's. One summary figure differs slightly (the median cut, see below).

**How much this shows.** Every string is the same as in the design's simulation, and the limits were set with that simulation known. So T1, T3, T4 and T5 show that the code does what was simulated; they are not new evidence that v9 works on other reviews. The new result here is the packet question (T2), and it met only one review that needed a "yes".

### Criteria (applied by code)

| Criterion | Limit | Observed | Result |
|---|---|---|---|
| T1 fix alone | at least 30 strings identical to v8; only 35697365 may change | 30 identical; 35697365 changed | **PASS** |
| T2 packet question | R9-1 off on 39379104; on in at least 27 of the other 30 | off on 39379104; on in 30 of 30 | **PASS** |
| T3 pooled recall, against the fix arm | falls by at most 0.3 points | 0.19 points (3 reports) | **PASS** |
| T3 per review | at most one reference report lost | one each on 34765951, 35140066, 40053352 | **PASS** |
| T3 lowest review | at least 80% | 85.7% (34233900, 12 of 14) | **PASS** |
| T4 typical size, against the fix arm | falls by at least 10% | 13.8% (1.493x to 1.286x) | **PASS** |
| T5 record counts | within 1% of the design's | all 93 counts equal | **PASS** |

I recomputed T3 and T4 with a separate script and got the same values.

### Pooled figures

| | v8 | fix | v9 |
|---|---|---|---|
| Reference reports found (28 reviews, 1,609) | 1,580 | 1,580 | 1,577 |
| Relative recall | 98.2% | 98.2% | 98.0% |
| Relative recall without 40053352 | 98.0% | 98.0% | 97.9% |
| Included reports found (31 reviews, 2,043) | 1,873 | 1,873 | 1,866 |
| Typical size (geometric mean, 28 reviews) | 1.56x | 1.49x | 1.29x |
| Pooled size (28 reviews) | 1.46x | 1.39x | 1.24x |
| Reviews over 1.5x / 1 to 1.5x / under 1x | 12 / 6 / 10 | 12 / 5 / 11 | 9 / 8 / 11 |
| Records, all 31 reviews | 212,466 | 202,406 | 179,008 |

R9-1 cuts 3.7% to 35.5% of the records on the 30 reviews where it acts (median 13.8%).

**Reports lost through R9-1 (7 of 1,873):**
- Reference reports: 30524708 (34765951), 31435958 (35140066), 34890916 (40053352).
- Other included reports: 9288412 (39513185), 1711689 and 11471862 (34752479), 26773921 (37965432).

### One row per review

Size is records divided by the benchmark. The last column but one gives the included reports found by fix / by v9 / in total; v8 finds the same number as fix on every review.

| Review | Ref. found v8 | fix | v9 | Ref. set | Records v8 | fix | v9 | Benchmark | Size v8 | fix | v9 | Included: fix / v9 / all | Packet answer |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 33591983 | 16 | 16 | 16 | 16 | 3,154 | 3,154 | 2,807 | 897 | 3.52 | 3.52 | 3.13 | 19 / 19 / 19 | no (no, no, no) |
| 29183961 | 35 | 35 | 35 | 35 | 1,603 | 1,603 | 1,034 | 1,948 | 0.82 | 0.82 | 0.53 | 36 / 36 / 38 | no (no, no, no) |
| 39513185 | 17 | 17 | 17 | 17 | 9,227 | 9,227 | 7,820 | 9,833 | 0.94 | 0.94 | 0.80 | 36 / 35 / 39 | no (no, no, no) |
| 39720609 | 27 | 27 | 27 | 27 | 2,036 | 2,036 | 1,725 | 4,425 | 0.46 | 0.46 | 0.39 | 30 / 30 / 31 | no (no, no, no) |
| 34752479 | - | - | - | none | 2,637 | 2,637 | 2,417 | - | - | - | - | 27 / 25 / 62 | no (no, no, no) |
| 40212046 | 27 | 27 | 27 | 27 | 1,892 | 1,892 | 1,522 | 465 | 4.07 | 4.07 | 3.27 | 44 / 44 / 46 | no (no, no, no) |
| 36889791 | 79 | 79 | 79 | 79 | 12,762 | 12,762 | 11,693 | 10,098 | 1.26 | 1.26 | 1.16 | 86 / 86 / 88 | no (no, no, no) |
| 39724371 | 85 | 85 | 85 | 86 | 8,760 | 8,760 | 8,254 | 11,624 | 0.75 | 0.75 | 0.71 | 87 / 87 / 104 | no (no, no, no) |
| 40053352 | 340 | 340 | 339 | 344 | 32,862 | 32,862 | 28,049 | 19,749 | 1.66 | 1.66 | 1.42 | 344 / 343 / 350 | no (no, no, no) |
| 35236664 | 85 | 85 | 85 | 85 | 3,255 | 3,255 | 2,382 | 3,411 | 0.95 | 0.95 | 0.70 | 97 / 97 / 97 | no (no, no, no) |
| 32404325 | 13 | 13 | 13 | 14 | 5,500 | 5,500 | 4,616 | 2,075 | 2.65 | 2.65 | 2.22 | 19 / 19 / 20 | no (no, no, no) |
| 34765951 | 23 | 23 | 22 | 24 | 1,949 | 1,949 | 1,568 | 2,183 | 0.89 | 0.89 | 0.72 | 23 / 22 / 24 | no (no, no, no) |
| 35140066 | 40 | 40 | 39 | 40 | 5,080 | 5,080 | 4,850 | 2,595 | 1.96 | 1.96 | 1.87 | 41 / 40 / 42 | no (no, no, no) |
| 39378035 | 22 | 22 | 22 | 22 | 2,252 | 2,252 | 2,101 | 1,896 | 1.19 | 1.19 | 1.11 | 25 / 25 / 25 | no (no, no, no) |
| 39379104 | 124 | 124 | 124 | 126 | 18,456 | 18,456 | 18,456 | 4,294 | 4.30 | 4.30 | 4.30 | 148 / 148 / 164 | yes (yes, yes, yes) |
| 32437700 | 8 | 8 | 8 | 8 | 3,995 | 3,995 | 3,428 | 2,963 | 1.35 | 1.35 | 1.16 | 8 / 8 / 8 | no (no, no, no) |
| 38596615 | - | - | - | none | 872 | 872 | 745 | 788 | 1.11 | 1.11 | 0.95 | 4 / 4 / 5 | no (no, no, no) |
| 41171824 | 23 | 23 | 23 | 24 | 6,401 | 6,401 | 5,789 | 4,963 | 1.29 | 1.29 | 1.17 | 23 / 23 / 24 | no (no, no, no) |
| 41210387 | 12 | 12 | 12 | 13 | 958 | 958 | 863 | 1,034 | 0.93 | 0.93 | 0.83 | 12 / 12 / 15 | no (no, no, no) |
| 37965432 | - | - | - | none | 15,777 | 15,777 | 12,178 | 168 | 93.91 | 93.91 | 72.49 | 100 / 99 / 108 | no (no, no, no) |
| 34233900 | 12 | 12 | 12 | 14 | 336 | 336 | 294 | 221 | 1.52 | 1.52 | 1.33 | 20 / 20 / 23 | no (no, no, no) |
| 40040862 | 11 | 11 | 11 | 11 | 2,179 | 2,179 | 1,784 | 342 | 6.37 | 6.37 | 5.22 | 11 / 11 / 11 | no (no, no, no) |
| 31585960 | 221 | 221 | 221 | 226 | 15,871 | 15,871 | 15,278 | 17,538 | 0.90 | 0.90 | 0.87 | 221 / 221 / 226 | no (no, no, no) |
| 33428616 | 110 | 110 | 110 | 110 | 3,754 | 3,754 | 3,478 | 3,024 | 1.24 | 1.24 | 1.15 | 122 / 122 / 139 | no (no, no, no) |
| 32544153 | 35 | 35 | 35 | 39 | 1,557 | 1,557 | 1,486 | 5,586 | 0.28 | 0.28 | 0.27 | 36 / 36 / 42 | no (no, no, no) |
| 35697365 | 11 | 11 | 11 | 11 | 13,997 | 3,937 | 3,407 | 11,063 | 1.27 | 0.36 | 0.31 | 13 / 13 / 14 | no (no, no, no) |
| 41140449 | 5 | 5 | 5 | 5 | 94 | 94 | 72 | 24 | 3.92 | 3.92 | 3.00 | 9 / 9 / 23 | no (no, no, no) |
| 41377907 | 58 | 58 | 58 | 61 | 22,844 | 22,844 | 20,587 | 1,247 | 18.32 | 18.32 | 16.51 | 63 / 63 / 70 | no (no, no, no) |
| 39993397 | 39 | 39 | 39 | 39 | 1,228 | 1,228 | 949 | 2,005 | 0.61 | 0.61 | 0.47 | 44 / 44 / 45 | no (no, no, no) |
| 40929171 | 85 | 85 | 85 | 89 | 9,292 | 9,292 | 7,706 | 5,929 | 1.57 | 1.57 | 1.30 | 105 / 105 / 117 | no (no, no, no) |
| 42360746 | 17 | 17 | 17 | 17 | 1,886 | 1,886 | 1,670 | 552 | 3.42 | 3.42 | 3.03 | 20 / 20 / 24 | no (no, no, no) |

34752479, 37965432 and 38596615 have no reference set. They count in T1, T2, T5 and the included-report totals, not in T3 or T4.

### The packet question

- 93 calls to claude-sonnet-5-5 (31 reviews, three calls each). Every answer was usable at the first try; no client failure, no other model.
- All answers were saved and hashed before the replay was built and scored. The question was not changed.
- On 39379104 all three calls gave the same quote, which ends "Government reports, or reports from international authoritative agencies."
- **One positive case only.** The question was written knowing that this packet accepts government reports, and it names such reports as an example. Catching it is weak evidence that other wordings would be caught.
- **The 30 "no" cases were easy.** After scoring I ran a keyword search on their packets (guideline, literature or narrative review, meta-analysis, government, agency, policy paper, editorial, commentary, opinion, book, grey literature, consensus); I did not read them in full. No hit says that other documents are eligible, and 36889791 excludes them. So I found no wrong "no", but no borderline packet was tested either.

### Differences from the design

**One summary figure.** The median cut of R9-1 is 13.8% here and 13.4% in the design. I could not reproduce 13.4% exactly: the same 30 reviews give 13.3% on the v8 strings and 13.8% on the fix strings. The counts behind it are equal, so only the way the median was taken differs.

**No other difference:**
- All 31 v8 strings and all 31 fix strings are the same as the design's. The v9 strings are the fix strings with the clause added, except on 39379104, where v9 = fix.
- All 93 record counts are equal. Because the strings are the same, 59 of them came from the design's cache. But the builder also asked PubMed for the error object of its final strings, and those answers carry a count: 92 of the 93 were confirmed this way, all equal. The one not asked again is v8 on 35697365 (13,997), which equals the earlier score. All this happened on one day, so it says nothing about later changes in PubMed.
- The same reports are found in all three arms on every review. The design had worked out the reports lost to R9-1 from stored publication types; here PubMed was asked, and the same seven are lost.
- v8 as rebuilt equals v8 as scored earlier in `scores.json` on all 31 reviews (records, included and reference reports).
- With both switches off, step8_v9.py gives the v8 string on all 31 reviews. Before this run that had been shown on one.

### Points to keep in mind

1. **The recall margin is small.** Three of the four reports that T3 allows are gone; five would have failed it. 34233900 stands at 12 of 14, and one more lost report would put it at 79%.
2. **The reader records give no warning.** R9-1 removes none of the reader test records on any review, because the merge had already taken reviews out of that set. The packet question is the only guard.
3. **PubMed's empty error object occurs on 35697365 only**, on four test queries (P1, O1, H1 and the observational-design block) and on the final string. PubMed still reads one term there differently from how it is written (see the code report).
4. **Nine reviews stay over 1.5x:** 41377907 (16.51), 40040862 (5.22), 39379104 (4.30), 40212046 (3.27), 33591983 (3.13), 42360746 (3.03), 41140449 (3.00), 32404325 (2.22), 35140066 (1.87).

### How it was run

- No code was changed. The hashes of the question, scripts and criteria were written to a file before the first call and are still the same.
- The first launch of the 30 remaining packet questions stopped on a command-length limit of `xargs` before anything was asked. I started it again through a small wrapper.
- PubMed: one process, 959 queries (899 to build, 60 to score).

# Part 2. The rule on near terms (R9-2)

Criteria: `ACCEPTANCE_CRITERIA_pruning.md`. The rule was chosen on 19 builds of the 5.5 models (7 reviews) and the 31
builds of the 5.6 models. Then the real builder ran once with it on 24 new builds of the 5.5 models, one per review.

| | Version 8 | With the rule |
|---|---|---|
| Reference reports found (21 reviews) | 1,232 of 1,347 (91.5%) | 1,243 of 1,347 (92.3%) |
| Mean over reviews | 94.2% | 95.7% |
| Lowest review | 71% | 76% |
| Typical size | 1.20x | 1.29x |
| Reviews over 1.5x | 7 of 21 | 7 of 21 |

All figures are with the limit on reviews. K1 passed (pooled 0.8 and mean 1.5 points higher), K2 passed (no review lost
a report), K3 passed (1.29x; without the limit on reviews 1.46x), K4 passed (no review more over 1.5x), K5 passed.

| Review | Reference set | Version 8: found | records | With the rule: found | records | Terms kept |
|---|---|---|---|---|---|---|
| 31585960 | 226 | 224 | 19,500 | 224 | 21,052 | 4 |
| 32404325 | 14 | 14 | 7,058 | 14 | 7,108 | 1 |
| 32437700 | 8 | 8 | 23,491 | 8 | 24,470 | 2 |
| 32544153 | 39 | 38 | 14,983 | 39 | 16,633 | 23 |
| 33428616 | 110 | 110 | 3,409 | 110 | 3,409 | 0 |
| 34233900 | 14 | 10 | 113 | 12 | 138 | 5 |
| 34752479 | none | - | 1,227 | - | 1,227 | 0 |
| 34765951 | 24 | 23 | 1,634 | 23 | 1,643 | 2 |
| 35140066 | 40 | 39 | 3,789 | 39 | 3,789 | 2 |
| 35236664 | 85 | 79 | 1,932 | 82 | 2,229 | 9 |
| 35697365 | 11 | 10 | 1,187 | 10 | 1,188 | 1 |
| 36889791 | 79 | 75 | 51,356 | 77 | 57,321 | 3 |
| 37965432 | none | - | 7,239 | - | 7,239 | 0 |
| 38596615 | none | - | 1,556 | - | 1,564 | 2 |
| 39378035 | 22 | 22 | 2,622 | 22 | 2,622 | 0 |
| 39379104 | 126 | 121 | 14,999 | 122 | 17,147 | 11 |
| 39513185 | 17 | 16 | 10,933 | 16 | 13,169 | 11 |
| 39720609 | 27 | 27 | 924 | 27 | 928 | 1 |
| 39724371 | 86 | 85 | 11,347 | 85 | 11,609 | 2 |
| 40040862 | 11 | 11 | 2,037 | 11 | 2,916 | 4 |
| 40053352 | 344 | 260 | 11,626 | 261 | 12,132 | 7 |
| 40212046 | 27 | 27 | 1,296 | 27 | 1,377 | 5 |
| 41171824 | 24 | 23 | 4,382 | 23 | 4,463 | 2 |
| 41210387 | 13 | 10 | 314 | 11 | 331 | 2 |

# Part 3. The rule on limits (R9-3)

Criteria: `ACCEPTANCE_CRITERIA_limits.md`. A limit that the builder had accepted costs the reference reports that the
search finds without it and not with it.

- **L1 passed.** One of 14 accepted limits in 80 stored builds cost more than 10% (40053352, outcome words, 67 of 333).
  The rule refuses it. It also refuses two that cost 6.2% (40929171) and 4.2% (41171824, 5.6 models).
- **L2 passed.** All seven limits that cost 2% or less are kept. Counting the builds that were finished later, it is 10
  of 11: a limit on outcome words in 35697365 is refused although it cost nothing (one of 37 test records lost).
- **L3 passed** on the 24 new builds with all rules of version 9: 1,243 to 1,309 of 1,347 reports (92.3% to 97.2%), mean
  95.7% to 96.6%, lowest review 76% to 85%, typical size 1.29x to 1.37x. The rule changed two of the 24 strings; the
  whole gain (66 reports) comes from 40053352, the review that led to the rule.
- **L4 passed.** The report says for each limit how many test records it loses and why it was or was not added.
- **What the rule cannot see.** In a whole conversation on 39379104 a limit on outcome words lost none of 71 test records
  and still cost 8 of 123 reference reports (6.5%). The test records do not stand for all studies.

# Part 4. The whole builder on the 31 training reviews

One build per review on the 5.5 models, from the protocol summary, with the final code; the last steps were replayed on
stored readers. The rules were made with these reviews, so this is not a fair comparison with the other two rows.

| Search | Reference reports found | Mean | Lowest | Under 80% | Included reports found | Typical size | Over 1.5x | Records |
|---|---|---|---|---|---|---|---|---|
| Builder version 9, from the protocol summary | 1,556 of 1,609 (96.7%) | 96.8% | 85% | 0 | 1,830 of 2,043 (89.6%) | 1.34x | 11 of 28 | 248,628 |
| Same model without STIR-L4, thorough | 1,422 of 1,609 (88.4%) | 93.3% | 67% | 4 | 1,683 of 2,043 (82.4%) | 1.75x | 15 of 28 | 248,418 |
| Same model without STIR-L4, plain | 1,225 of 1,609 (76.1%) | 84.2% | 41% | 10 | 1,438 of 2,043 (70.4%) | 0.57x | 5 of 28 | 82,782 |

Against the thorough model version 9 finds more reference reports in 10 reviews, the same number in 12 and fewer in 6.

| Review | Reference set | Version 9 found | records | size | Thorough found | records | size |
|---|---|---|---|---|---|---|---|
| 33591983 | 16 | 16 | 2,114 | 2.36x | 15 | 2,396 | 2.67x |
| 29183961 | 35 | 35 | 1,043 | 0.54x | 35 | 1,681 | 0.86x |
| 39513185 | 17 | 16 | 13,169 | 1.34x | 14 | 6,003 | 0.61x |
| 39720609 | 27 | 27 | 928 | 0.21x | 27 | 13,937 | 3.15x |
| 34752479 | none | - | 1,227 | - | - | 3,730 | - |
| 40212046 | 27 | 27 | 1,377 | 2.96x | 27 | 5,482 | 11.79x |
| 36889791 | 79 | 77 | 57,321 | 5.68x | 79 | 34,779 | 3.44x |
| 39724371 | 86 | 85 | 11,609 | 1.00x | 84 | 22,709 | 1.95x |
| 40053352 | 344 | 327 | 22,053 | 1.12x | 266 | 11,189 | 0.57x |
| 35236664 | 85 | 82 | 2,229 | 0.65x | 85 | 3,005 | 0.88x |
| 32404325 | 14 | 14 | 7,108 | 3.43x | 14 | 8,072 | 3.89x |
| 34765951 | 24 | 23 | 1,643 | 0.75x | 21 | 1,374 | 0.63x |
| 35140066 | 40 | 39 | 3,789 | 1.46x | 39 | 7,354 | 2.83x |
| 39378035 | 22 | 22 | 2,622 | 1.38x | 22 | 1,914 | 1.01x |
| 39379104 | 126 | 122 | 17,147 | 3.99x | 84 | 39,556 | 9.21x |
| 32437700 | 8 | 8 | 24,470 | 8.26x | 8 | 16,503 | 5.57x |
| 38596615 | none | - | 1,564 | 1.98x | - | 167 | 0.21x |
| 41171824 | 24 | 23 | 4,463 | 0.90x | 24 | 20,669 | 4.16x |
| 41210387 | 13 | 11 | 331 | 0.32x | 12 | 5,360 | 5.18x |
| 37965432 | none | - | 7,239 | 43.09x | - | 7,728 | 46.00x |
| 34233900 | 14 | 12 | 138 | 0.62x | 10 | 161 | 0.73x |
| 40040862 | 11 | 11 | 2,916 | 8.53x | 11 | 2,067 | 6.04x |
| 31585960 | 226 | 224 | 21,052 | 1.20x | 201 | 10,831 | 0.62x |
| 33428616 | 110 | 110 | 3,409 | 1.13x | 110 | 4,163 | 1.38x |
| 32544153 | 39 | 39 | 16,633 | 2.98x | 34 | 2,438 | 0.44x |
| 35697365 | 11 | 10 | 2,291 | 0.21x | 11 | 3,785 | 0.34x |
| 41140449 | 5 | 5 | 58 | 2.42x | 5 | 94 | 3.92x |
| 41377907 | 61 | 57 | 15,966 | 12.80x | 48 | 1,403 | 1.13x |
| 39993397 | 39 | 39 | 877 | 0.44x | 39 | 7,194 | 3.59x |
| 40929171 | 89 | 78 | 810 | 0.14x | 80 | 1,728 | 0.29x |
| 42360746 | 17 | 17 | 1,032 | 1.87x | 17 | 946 | 1.71x |

# Part 5. Tests of the code

- 29 test programs passed on the final scripts: every rule alone and together; 240 random reviews against plain set
  logic (no difference); 500 random strings for the check of brackets and blocks (no difference); the packet question
  with all kinds of answers; refusal of wrong settings, of changed scripts and of incomplete reports.
- Runs with version 8 settings give the same files as before (1,964 files of the dry runs, none differs), and stopped
  runs of version 8 can be resumed.
- The new notation (one part per line) gives the same number of records as the old one for 51 of 51 stored strings.
- An unreadable reply of a model in the builder is asked for again in the same conversation, up to three times. Tested
  with the one real case (1 of 401 stored replies) and with dry runs in which the reply stays unreadable.
