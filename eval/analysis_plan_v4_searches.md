# Statistical analysis plan for the STIR-L4 search study

Fourth version, 23 December 2026, before any validation or test result.

**Changed in this version, by the investigator's decisions of 23 December 2026.** Each was made after training results were known.

1. The main comparison is with an ordinary request (`alone_ordinary`), a new search. The second version named `alone_thorough`, which had found as many reports as STIR-L4 on the later training reviews. It stays as the second comparison and is always reported beside the main one.
2. The size target is up to 2 times the own search (before: 1 to 1.5), because records can be screened with the help of AI. When this was decided, 18 reviews of the second pass over the training set counted: typical size 2.10, 10 of 18 above 1.5. The number above 1.5 is still reported.
3. All training reviews are run a second time on one version before the version is frozen. Rules: `eval/calibration/epoch2.md` in the public repository.
4. `alone_plain` is not run in validation or test.

**Fourth version.** The expected precision (section 9) is worked out again from the second pass, as planned. It is much lower than the third version said. Points that two independent checkers of the analysis code found unclear are settled in sections 2 to 8 and 10. No outcome, comparison or limit changed.

The investigator has decided: recall is the pass mark, size is a target, the test set is what is reported, validation and test wait for confirmation. The rest is proposed (list in section 13). Earlier changes: `changes_since_6_december.md`.

## 1. Question

Do searches planned with STIR-L4 find more of the reports that published systematic reviews included than searches by the same main language model without it, and with how many records? The main model is Claude Sonnet 5.5. Two steps of the STIR-L4 search builder use Claude Opus 5.5.

## 2. Reviews and searches

100 published reviews with a PROSPERO protocol: 50 training, 20 validation, 30 test. Every search is run in PubMed as of the date of the review's own search. Each review has one run per search in training and two independent ones in validation and test.

- `stirl4`: certified at the end of the STIR-L4 conversation with a simulated team
- `stirl4_builder`: made by the STIR-L4 search builder from the protocol summary, without a conversation
- `alone_ordinary`: main model without STIR-L4, same summary and PubMed tool, asked as a person would start and told that it may ask questions; the simulated team answers
- `alone_thorough`: the same model, summary and tool, asked once, in one message, to be thorough
- `alone_plain`: the same in one message, asked plainly (training only)
- `own`: the review's own search in PubMed, a reference and not a competitor

**Version.** Abstract and methods name the version tested and say that public release 1.0 has no search builder.

**Test reviews.** The first 30 eligible ones in the random queue. If there are fewer, the journal search is repeated once, on 31 January 2027. None is added after the first test run.

**Date lines.** The study sets the date limit, so all date lines, start dates too, are taken out of all tested searches by one rule (`date_lines.py`). It covers dates, ranges, lists of years and "last 10 years". A date that the rule cannot take out is taken out by hand, and the search is named.

## 3. Measures

- **Included reports:** share of the review's included reports in PubMed that the search finds.
- **Reference reports:** the same share among the reports that the own search finds (relative recall).
- **Size:** records (at least 1) divided by the records of the own search, as reported or else run again. Unsound benchmarks are marked by the written rule at extraction, before any search is planned, and give no size. A review whose own search cannot be reproduced has no reference reports and no size, even if it reports a number of records.

## 4. Main outcome and main comparison (proposal)

The main outcome is the share of included reports. It needs no reproduced own search, so every review counts.

The main comparison is `stirl4` against `alone_ordinary` on the test reviews, within each review. `stirl4` against `alone_thorough` is the second comparison: same figures without a p value, same readings, stated in the abstract with the main one. If the two readings differ, the conclusion says so. It tests the whole process: conversation, simulated team and search builder. `stirl4` against `stirl4_builder` always stands next to it, and the ratio of records with its interval beside the difference.

Every review counts the same, because the question is what a team can expect for its own review. Pooled shares support no conclusion.

## 5. Other outcomes

**Pass mark for `stirl4`:** pooled share of reference reports at least 90%, no review under 80%, judged on the mean of the two runs. The lowest single run and the number under 80% stand beside it. With about 28 test reviews this is stricter than for training groups of five. If it is missed, the report says by how many reviews; the main comparison is read as before.

**Also reported:** size (geometric mean, reviews over 2 and over 1.5; target up to 2, judged on the mean); how often the last search of the ordinary request differs from its first; effort per run (models, conversations, PubMed calls, output tokens, minutes); stopped runs; a figure of difference against ratio of records, one point per review.

## 6. How the figures are made

The two runs of a review are averaged first, records and sizes on the log scale, then the reviews.

Intervals are 95% bootstrap intervals from 100,000 random draws of whole reviews, because the reports of one review belong together. With 20 or 30 reviews the usual percentile interval is too short: in simulated studies it held the true mean difference in 91 to 93%. An expanded one, which cuts off less at each end (Hesterberg 2015, doi 10.1080/00031305.2015.1089789), held it in 94% and is used throughout. The t interval did as well and is printed as a check. Shares of a single search are less certain (87 to 94%).

An exact sign-flip test gives a p value for the main comparison on the test reviews only. The interval decides, not p. Seed: 20261223.

## 7. Runs that fail

- **(a) Technical stop** (process, network, PubMed or file error): started again up to three times, for every search alike. A run is given up only after the third restart. Then the other run stands alone. If neither ends, the review is named and left out for all searches.
- **(b) No usable search** (opening quiz not passed, stall, limit of exchanges, certified too early or not at all, refused by PubMed): counts as nothing found, even if the files hold a search. Not repeated. No records, no size. A search that finds 0 records is a normal search with size 1 record, unless PubMed's answer shows that it refused the search.
- `alone_ordinary` has no certificate. After 20 exchanges it is asked for its search, and that search is scored; the number of such runs is reported.
- **(c) The published review leaks into a run, STIR-L4 is named in a run of the ordinary request, or another model than the study's is used or offered:** invalid. The cause is removed and the run repeated.
- **(d) Fewer than five of seven readers in the search builder:** the run counts and is marked.

## 8. Checks

None replaces the main result.

1. Without the runs of case (b).
2. Each review left out in turn: does the reading change?
3. Median difference; reviews better, equal and worse.
4. Searches as written, with date lines.
5. Without test reviews that had a preprint, protocol paper or earlier edition before the model's training cutoff (listed before the first test run; an empty list means none).
6. Both runs of `alone_thorough` joined with OR (more effort). A failed run adds nothing.
7. Size against the own search run again.

## 9. Expected precision

From the second pass: 50 training reviews, one run of `stirl4` each on eval-c12, against one run of `alone_thorough`. `alone_ordinary` has no scored training run yet, so this is only a guide for the main comparison. The difference has a standard deviation of 18.7 points (15.6 to 23.3, used for the brackets). One run that stopped at the opening quiz carries much of it: without that run it is 13.5. Two runs per review in validation and test should make it somewhat smaller.

| | 20 reviews | 30 reviews |
|---|---|---|
| Half width of the interval, points | 8.7 (7.3 to 10.9) | 7.0 (5.8 to 8.7) |
| True difference shown in 8 of 10 studies, points | 12.3 (10.3 to 15.4) | 9.9 (8.3 to 12.3) |
| Ratio of records known within a factor of | 1.7 | 1.6 |

So 30 test reviews can show only a large difference, about 10 points. "Open" is a likely result, and it would not mean that the two are equal. The third version expected 4.6 points, from a standard deviation of 8.7 for `stirl4_builder` and earlier versions.

In the second pass `stirl4` found 83.4% of the included reports, mean per review, and `alone_thorough` 86.2%: 2.8 points fewer (8.7 fewer to 1.8 more), 0.9 fewer without the quiz stop, with 0.83 times the records (0.59 to 1.15). `stirl4_builder` found 87.3%. `alone_plain` found 75.3%, 8.1 points fewer than `stirl4` (1.3 to 14.1). These are training reviews, on which STIR-L4 was developed and the other searches were not.

## 10. Reading the result

What the 95% interval of the main difference shows:

- **Gain:** above zero. STIR-L4 found more.
- **Loss:** below zero. STIR-L4 found fewer.
- **Level:** includes zero, wholly between -5 and +5 points. Both found the same share to within 5 points.
- **Not worse:** includes zero, lower end above -5. STIR-L4 was not worse by more than 5 points.
- **Open:** any other with zero. A loss of more than 5 points cannot be ruled out.

In the last three no difference was shown. Only a gain supports STIR-L4. The report then adds that it is a gain of the whole process, not at equal effort, and that a broader search cannot be ruled out as the reason, unless the ratio of records lies wholly at or below 1.

"Level" and "not worse" need check 1 to agree: the interval without failed runs must meet the same conditions. If it does not, the result is open. The study set the 5 points for its own searches before batch 6; they are one report in a review with 20.

Without a gain of `stirl4` over `stirl4_builder`, the test does not show that the conversation adds to the search builder.

All other figures are descriptive, training and validation included. Validation gets no reading. Validation and test are not joined.

## 11. What the result can and cannot show

- The team was simulated and knew only the protocol summary. The result holds for this set-up, not for real teams.
- The models may know registrations, preprints or included studies of the test reviews. This can raise all shares, so they are no promise for new topics.
- The reference is what each review included and PubMed holds.
- Steps 9 to 12 and the quality of the plans are not tested.

## 12. What is fixed, and when

- Before the first validation run, this plan, scripts, models, requests and lists of reviews are registered publicly. Versions, checksums, link: [to be filled in].
- After that only faults that stop a run are repaired, and reported. If a rule changes, validation counts as training.
- The test runs on the frozen version whether or not validation meets the pass mark. It is analysed once, when complete.
- All searches are published as run. Every departure from this plan is reported. `commands.sh` holds the exact calls.

## 13. To be confirmed (section in brackets)

1. Main outcome (4)
2. Main comparison: decided on 23 December 2026 (ordinary request; thorough request beside it)
3. Margin of 5 points, and the readings (10)
4. Date lines out in all searches (2)
5. Rules for runs that fail (7)
6. Pass mark on the mean of two runs (5)
7. Claude Opus 5.5 in the search builder, stated openly (1)
8. Rule and date for a short test set (2)
9. Test even if validation misses the pass mark (12)
10. Public registration before validation (12)
