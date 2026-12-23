# Step 8 builder version 10: tests

Training reviews only (1 to 36). Both rules were designed on these reviews, so the figures of part 1 are no evidence of a gain.
The first test on reviews that no rule has seen is batch 8. The criteria and the rules that were tested and not taken are in
`ACCEPTANCE_CRITERIA.md`.

## 1. The 36 stored builds

The builder's last step was repeated from the stored answers of the readers, once with the rules of version 9 and once with
those of version 10, with the released code. With the two new switches off the code writes the stored version 9 string in
36 of 36. String A (from the protocol summary); reference reports for 33 reviews, included reports for all 36.

| | Reference reports | Mean | Lowest | Included reports | Typical size | Above 1.5x | Records | Terms | Characters |
|---|---|---|---|---|---|---|---|---|---|
| Version 9 | 1,881 of 1,946 | 96.2% | 82% | 2,159 | 1.27x | 13 of 33 | 256,701 | 1,589 | 46,707 |
| **Version 10** | 1,883 of 1,946 | 96.4% | 85% | 2,161 | 1.31x | 14 of 33 | 259,450 | 1,402 | 40,832 |

- No review has fewer reference reports or fewer included reports than with version 9.
- Other forms of a word (R10-2): 27 added in 16 reviews.
- Covered terms (R10-3): 214 left out in 32 reviews. PubMed gives the same number of records with and without them in every review.
- One term that looks covered is not, because PubMed reads it in another way than it is written: endoscopic therapy of biliary stricture*[tiab] (41140449). It stays.

| Review | Reference reports v9 / v10 / all | Records v9 | Records v10 | Forms added | Covered terms left out |
|---|---|---|---|---|---|
| 39513185 | 16 / 16 / 17 | 13,169 | 14,124 | "oesophageal temperature"[tiab] (+11); drugs[tiab] (+944) | 0 |
| 39720609 | 27 / 27 / 27 | 928 | 981 | "cerebral haemorrhage"[tiab] (+11); "intracerebral haemorrhage"[tiab] (+42) | 0 |
| 29183961 | 35 / 35 / 35 | 1,043 | 1,043 | none | 4 |
| 33591983 | 16 / 16 / 16 | 2,114 | 2,114 | none | 5 |
| 34752479 | no reference set | 1,227 | 1,227 | none | 2 |
| 40212046 | 27 / 27 / 27 | 1,377 | 1,429 | tumour necrosis factor[tiab] (+52) | 0 |
| 36889791 | 77 / 77 / 79 | 57,321 | 57,321 | none | 7 |
| 39724371 | 85 / 85 / 86 | 11,609 | 11,609 | none | 8 |
| 40053352 | 327 / 327 / 344 | 22,053 | 22,053 | none | 8 |
| 35236664 | 82 / 82 / 85 | 2,229 | 2,229 | none | 1 |
| 39379104 | 122 / 122 / 126 | 17,147 | 17,147 | none | 3 |
| 35140066 | 39 / 39 / 40 | 3,789 | 3,921 | rate[tiab] (+132) | 6 |
| 32404325 | 14 / 14 / 14 | 7,108 | 7,110 | noninsulin-dependent[tiab] (+2) | 3 |
| 34765951 | 23 / 23 / 24 | 1,643 | 1,686 | SGLT2[tiab] (+43) | 1 |
| 39378035 | 22 / 22 / 22 | 2,622 | 2,622 | none | 4 |
| 40040862 | 11 / 11 / 11 | 2,916 | 2,916 | none | 11 |
| 32437700 | 8 / 8 / 8 | 24,470 | 24,484 | co-infection[tiab] (+14) | 14 |
| 38596615 | no reference set | 1,564 | 1,564 | none | 4 |
| 41171824 | 23 / 23 / 24 | 4,463 | 4,552 | fetal[tiab] (+87); foetus*[tiab] (+2) | 7 |
| 41210387 | 11 / 11 / 13 | 331 | 331 | none | 12 |
| 37965432 | no reference set | 7,239 | 7,240 | psychoses[tiab] (+1) | 8 |
| 34233900 | 12 / 12 / 14 | 138 | 138 | none | 2 |
| 31585960 | 224 / 224 / 226 | 21,052 | 21,052 | none | 6 |
| 33428616 | 110 / 110 / 110 | 3,409 | 3,676 | MBI[tiab] (+267) | 3 |
| 32544153 | 39 / 39 / 39 | 16,633 | 16,640 | anti-bacterial*[tiab] (+3); Lao[tiab] (+4) | 6 |
| 35697365 | 10 / 10 / 11 | 2,291 | 2,291 | none | 14 |
| 41140449 | 5 / 5 / 5 | 58 | 58 | none | 9 |
| 41377907 | 57 / 57 / 61 | 15,966 | 15,990 | "under fives"[tiab] (+2); anti-microbial*[tiab] (+2); Lao[tiab] (+20) | 14 |
| 39993397 | 39 / 39 / 39 | 877 | 877 | none | 7 |
| 40929171 | 78 / 78 / 89 | 810 | 810 | none | 3 |
| 42360746 | 17 / 17 / 17 | 1,032 | 1,086 | "tumor marker*"[tiab] (+54) | 5 |
| 32142510 | 27 / 28 / 33 | 1,641 | 2,621 | fiber[tiab] (+691); fibers[tiab] (+207); fibres[tiab] (+64); bean[tiab] (+18) | 4 |
| 39374017 | 12 / 12 / 12 | 2,313 | 2,313 | none | 6 |
| 35360146 | 235 / 235 / 237 | 3,004 | 3,004 | none | 0 |
| 38659976 | 22 / 23 / 26 | 254 | 328 | celiac[tiab] (+50); "Barrett's oesophagus"[tiab] (+4); oesophagitis[tiab] (+20) | 19 |
| 38449838 | 29 / 29 / 29 | 861 | 863 | anti-seizure[tiab] (+2) | 8 |

## 2. Attempts to break the two rules

An independent tester worked on a draft of version 10, with 201 PubMed requests on the 36 stored builds and with the real script
on a made-up PubMed (320 random reviews, and about 160 reviews with one wrong answer planted).

- No crash, no lost record and no lost test record. Version 10 found every record of version 9 in 320 of 320 made-up reviews.
- When PubMed fails in the new steps the build stops and leaves no result (90 of 90).
- Faults found, all repaired before the release: closed forms (SGLT-2 and SGLT2) and several kinds of plural were not recognised;
  "pulse" and "pulses" were taken for one word; a term that PubMed reads in another way than it is written was called covered;
  one wrong answer could add a form that brings nothing; five sentences of the builder report were not true for some builds.
- After the repair the 546 pairs of reader terms that the rule joins on the 36 reviews were read one by one. Each is one word in
  two forms. The script tests itself on 71 pairs that must match and 35 that must not (pulse and pulses, economic and economics,
  CAR-T and CART, AED and ED, poet and pet).

## 3. The builder reports

The report was written for all 36 builds by the released code and compared with the builder's record by code: numbers, names, no
term in two contradicting lines, every main word where the report says it is. All checks passed.

## 4. The test series of the whole planning flow

45 tests, no language model, no PubMed request. All 45 pass on the released scripts.

- **Whole flow with stand-ins:** 27 made-up runs (61 commands): normal, stopped and resumed, refused, string A, comparison, reviewers. Every run ends with
  the right exit code, and after a stop between builder and Step 8 the report is word for word the same.
- **36 stored builds, made again from stored PubMed answers:** the strings of version 9 and of version 10 are the ones in the table above, in all 36. The report
  lines on other forms and covered terms agree with the builder's record, and the string check is right for the shorter strings.
- **240 random made-up reviews against set logic:** 0 wrong. Without the two switches the script writes what version 9 writes.
- **Earlier versions:** stored conversations of version 9 are scored with the same figures and the same table. A stopped conversation of version 9 has to be
  finished with the scripts of version 9.
- **Do the tests notice faults?** 18 faults were made on purpose in a copy, one at a time. The tests noticed 17. The missed one took away the second check
  of a covered term, the count of the whole search. A made-up case for it was added, the fault is now noticed, and the whole series was run again.

The first run on the draft of version 10 failed 5 of the 45 tests: two wrong numbers in the builder's record or report, two report lines that could contradict each
other, a viewer script that did not know version 10, and configurations for versions 8 and 9 that no longer fitted. All five were repaired. The tests that
expected the old behaviour were then adapted (a hyphen is read as a space; a term that PubMed reads in another way than it is written stays and is recorded
as such), and the whole series was run again.
