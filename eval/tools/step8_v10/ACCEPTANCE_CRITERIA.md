# A search that is already small is not trimmed further (candidate rule R10-1)

Written on 23 December 2026, 04:08 UTC, before any result of the give-back test was read. What was known then: over 36
training reviews the version 9 searches that lose most reports are the smallest ones (810, 254, 331, 1,641 and 138
records), and in 32142510 the untrimmed search found 33 of 33 reference reports and the trimmed one 27.

**Rule.** After trimming, terms that were removed are given back while the search returns at most N records. Nothing
changes for a search that returns more than N records.

**Options tested.** N = 1,000, 1,500, 2,000 or 3,000. Order of giving back: cheapest first; most readers first; highest
share of near records first. Separately: a limit that the builder had accepted is dropped again when the search without
it still returns at most N records.

**Choice**, on string A of all 36 training reviews (batches 1 to 7; reviews whose search returns more than N keep their
version 9 string):
1. Typical size (geometric mean of records against the review's own search) at most 1.5x over all reviews with a usable
   benchmark.
2. Among the options that meet 1: the highest mean relative recall. If a smaller N comes within 0.3 points of it, the
   smaller N is taken. If two orders come within 0.2 points at the same N, cheapest first is taken, because it is the
   easiest to explain.
3. The rule is used only if mean relative recall rises by at least 0.5 points and pooled relative recall does not fall.
4. The limit option is added only if it brings at least 0.3 points more on top of the chosen option and 1 still holds.

**Test on new data.** Batch 8 (five reviews) is the first test. The strings without the rule are built from the same
readers. The rule stays if it finds at least one reference report more over the batch or loses none, and the typical
size with it is at most 1.5x or at most 1.25 times the typical size without it.

# A word and its other spelling stay together (candidate rule R10-2)

Written on 23 December 2026, 04:11 UTC, after seeing one case (32142510: trimming removed fiber[tiab] and kept
fibre[tiab]) and before any test over the other reviews.

**Rule.** When a text word or phrase stays in the search, its British or American spelling variant, and its singular or
plural form, also stays (or is put back) if the search readers had proposed it. Variants are found by code from fixed
letter patterns (ae/e, oe/e, our/or, re/er, ise/ize, yse/yze, ll/l, ph/f in sulph/sulf, hyphen or space, final s),
within one concept and one field tag. It applies to every search, small or large.

**Choice**, on string A of all 36 training reviews, on top of R10-1:
1. No reference report is lost (it only adds terms).
2. Typical size rises by at most a factor 1.10 and stays at or below 1.5x.
3. It is used if it finds at least one reference report more, or if it changes the size by less than a factor 1.03:
   then it is worth having because a search that holds one spelling only would not pass a librarian's check (PRESS).

**Test on new data:** batch 8, as for R10-1.

# Decisions, 23 December 2026, 04:16 UTC (string A of all 36 training reviews)

R10-1 (small searches are not trimmed further): NOT used. With all 21 tests in, N = 1,500, 2,000 and 3,000 miss criterion 1
(typical size 1.54x, 1.60x and 1.70x). N = 1,000 meets it (1.45x), with 0.33 points more mean relative recall than version 9
(96.54% against 96.21%), under the 0.5 points asked for in criterion 3. The limit option found no reference report more.
(The first reading, with 19 tests in, gave 1.41x, 1.47x, 1.51x and 1.57x and the same decision.)

R10-2 (other spelling): used. Tested on top of version 9, because R10-1 is not used: 2 reference reports more (1,883 of
1,946), none lost, typical size 1.270x to 1.309x (factor 1.03), lowest review 82% to 85%.

# A term that a broader term already covers is left out of the written string (candidate rule R10-3)

Written on 23 December 2026, 04:16 UTC. Known then: by wording alone, 211 of 1,589 terms of the 36 final strings (13%) are
covered by another term of the same line. No PubMed count had been made.

**Rule.** As the last step, a text word or phrase is left out when another text term of the same line covers it by its
wording (the same word under a shorter truncation, or a phrase that contains the other word or phrase), and PubMed gives
the same number of records and the same test records without it.

**Used if** in all 36 reviews the string finds the same number of records and the same reference reports as before, and at
least 5% of the terms go. Reason: a shorter line is easier to read, to check and to explain; it cannot change the recall.

# Decision on R10-3, 23 December 2026, 04:22 UTC: used

Tested with the real code of version 10 (step8_v10.py, --rules frozen10) on the 36 stored builds, together with R10-2. With
both switches off the code gives the stored version 9 string in 36 of 36. The step left out 215 terms (13% of 1,606); in
every review the string finds the same number of records and the same reports with and without them, and no term had to
stay after the PubMed count. The strings are 13% shorter (46,707 to 40,585 characters).
Version 10 against version 9 on these 36 reviews: 1,883 against 1,881 of 1,946 reference reports, mean relative recall
96.4% against 96.2%, lowest review 85% against 82%, included reports 2,161 against 2,159, typical size 1.31x against 1.27x,
259,092 against 256,701 records. The rules were designed on these reviews, so this is no evidence of a gain; batch 8 is the test.

# A term that the model also uses when it writes one whole search by itself stays (candidate rule R10-4)

Written on 23 December 2026, 04:30 UTC, after the result of batch 7 and the traces of its missed reports were read, and
before any test of this rule. Known then: over batch 7 the same model without STIR-L4 found 329 (asked plainly) and 332
(asked to be thorough) of 337 reference reports, version 9 found 325 from the protocol summary; in 32142510 the merged
reader terms found 33 of 33 and the trimmed string 27.

**Rule.** Trimming judges a term by the test records it is needed for. With few test records a useful specific name looks
needless. A second opinion is the model's own complete search from the same protocol summary (one message, same tools).
A term that a search reader proposed and trimming removed is put back when that search also uses the word (same word by
the spelling key, in the same concept).

**Options tested,** each on top of version 10 (R10-2 and R10-3), string A of all 36 training reviews:
P the plain search; T the thorough search; E either; V6 and V5 instead of a second search: at least 6 or 5 of the 7
readers proposed the term. For comparison only, not a candidate: U, the version 10 string OR the whole plain search.

**Choice.**
1. Typical size at most 1.5x, at most two reviews more than with version 10 above 1.5x, and pooled records at most 1.25
   times those of version 10.
2. Among the options that meet 1: the highest mean relative recall; if a simpler option (V6, V5, then P) comes within 0.3
   points, the simpler one is taken.
3. Used only if mean relative recall rises by at least 0.5 points and no reference report is lost.

These reviews have been seen many times. So even a rule that passes is only a candidate, and batch 8 tests it with the
strings built without it from the same readers.

# Decision on R10-4, 23 December 2026, 04:33 UTC: NOT used

All options miss criterion 1 (typical size with version 10: 1.31x; P 1.62x, T 1.75x, E 1.81x, V6 2.33x, V5 2.63x). Mean
relative recall rose from 96.42% to 96.97% (P), 97.17% (T), 97.39% (E), 97.18% (V6) and 97.21% (V5). The comparison U
(version 10 OR the whole plain search) found 1,897 of 1,946, mean 97.52%, at 1.58x and 291,259 records (version 10:
1,883, 259,092). It was named as a comparison only, so it is not adopted from this test.

# A second, whole search is added as one more line (candidate rule R10-5)

Written on 23 December 2026, 04:33 UTC, after the result of U above and before any test of this form.

**Rule.** Beside the seven readers, the model writes one whole search by itself, from the same text, without seeing the
readers' terms or the test records. The final search is the concept search OR this second search, and the builder's NOT
lines (animal studies, records labelled "Review") apply to both. In the written string it is one line, "OR (...)", after
the concept lines and accepted limits and before the NOT lines; PubMed reads lines from left to right. The idea is the
one of the whole step: independent opinions, put together by a fixed rule. It protects against the weak point of
trimming, which judges terms by few test records.

**Options tested,** on top of version 10, string A of all 36 training reviews, with the stored plain searches of the model:
W1 always added; W2 added only if the search with it returns at most twice the records of the concept search; W3 as W2,
or at most 2,000 records in all.

**Choice.** 1. Typical size at most 1.5x, at most two reviews more than with version 10 above 1.5x, pooled records at most
1.25 times those of version 10. 2. Highest mean relative recall among the options that meet 1; W1 is taken if it comes
within 0.2 points (simplest). 3. Used only if mean relative recall rises by at least 0.5 points and at most one reference
report is lost over all reviews (through the NOT lines none can be lost against version 10).

**Test on new data.** Batch 8, with the strings built without it from the same readers. It stays if it finds at least one
reference report more over the batch, and the typical size with it is at most 1.5x or at most 1.25 times the size without.

**What it means for the comparison with the model alone.** The second search is a new call on the certified text, not the
run used as comparison arm. The paper has to say that the builder contains such a search.

# Decision on R10-5, 23 December 2026, 04:36 UTC: used, form W1

On string A of all 36 training reviews, with the stored plain searches of the model (one run each):
version 10 found 1,883 of 1,946 (mean 96.42%, included 2,161), typical size 1.309x, 14 of 33 above 1.5x, 259,092 records;
with the second search (W1) 1,894 of 1,946 (mean 97.34%, included 2,182), 1.470x, 14 of 33, 282,127 records. No reference
report lost. All criteria are met. W2 and W3 give the same figures, because no search was more than doubled (highest 1.97
times, 40212046). W1 is used. As a safety check, not as a tuned rule, a second search is left out when it cannot be read,
when PubMed reports an error for it, or when it would more than double the records and lift them above 2,000; the report
then says so. This check never applied in the 36 reviews. For comparison: with the thorough search as the second one, 1,910
of 1,946 at 2.262x.

**Confirmation still to do before release:** the second search written new, by the builder's own message (search only), on
the same 36 reviews. The rule goes into version 10 only if, with these new searches, criteria 1 and 3 of R10-5 hold again.

# Confirmation of R10-5 in the form W1, 23 December 2026, 04:39 UTC: FAILED on size

New second searches by the builder's own message (second_search.py, one new call per review, 36 of 36 usable at the first try):
1,900 of 1,946 (mean 97.51%, included 2,187), no report lost, but typical size 1.591x (limit 1.5x); 16 of 33 above 1.5x,
299,753 records. Criterion 3 holds, criterion 1 does not. So W1 does not go into version 10.

# R10-5 in a corrected form, W4, and with one rule less, W5

Written on 23 December 2026, 04:39 UTC, before any test of W4 or W5; the second set of new searches (second_b) is not scored yet.

W4. In W1 the limits that the builder tested and accepted (for example the trial filter or an outcome part) apply to the
concept search only. A limit that the team accepts has to hold for the whole search. So the line "OR (second search)" stands
directly after the concept lines, and every limit stands after it. No number is tuned.
W5. As W4, without the rule on near terms (R9-2). R9-2 was made for the same weak point of trimming that the second search
covers, and it makes the search larger. If the second search does this work, R9-2 is not needed, and the builder is simpler.

**Decision,** on both sets of new second searches (second and second_b), string A of all 36 training reviews:
1. In both sets: typical size at most 1.5x, at most two reviews more than with version 10 above 1.5x, pooled records at most
   1.25 times those of version 10.
2. In both sets: mean relative recall at least 0.5 points higher than with version 10. At most one reference report lost.
3. If W4 and W5 both meet 1 and 2, W5 is taken when its mean relative recall is at most 0.3 points lower than that of W4
   (one rule less), else W4. If neither meets them, version 10 has no second search.

# Decision on W4 and W5, 23 December 2026, 04:42 UTC: NOT used in version 10

| String A, 36 training reviews | Reference reports (of 1,946) | Mean | Lowest | Included | Typical size | Above 1.5x | Records |
|---|---|---|---|---|---|---|---|
| Version 10 | 1,883 | 96.42% | 85% | 2,161 | 1.309x | 14 of 33 | 259,092 |
| W4, first set of new searches | 1,896 | 97.08% | 85% | 2,180 | 1.454x | 14 | 285,254 |
| W4, second set | 1,895 | 97.32% | 85% | 2,185 | 1.567x | 15 | 275,408 |
| Version 10 without the near rule | 1,868 | 95.19% | 71% | 2,142 | 1.232x | 14 | 240,570 |
| W5, first set | 1,889 | 96.38% | 77% | 2,169 | 1.389x | 14 | 270,735 |
| W5, second set | 1,889 | 96.86% | 85% | 2,176 | 1.504x | 15 | 259,573 |

W4 meets the criteria on the first set and misses the size limit on the second (1.567x; one review with a very small search,
41140449, grows from 58 to 450 records and finds 6 more included reports there). W5 misses criterion 2 on both sets, so the
near rule (R9-2) earns its place. As written before the test: version 10 has no second search.

**What happens with it.** Recall rose in all four tests, so the idea is not dropped. In batches 8 to 10 one second search is
written for every review after its run (second_search.py, from the hand-over text of string B), and W4 is scored by code
beside the built string. No team, reviewer or agent sees it. It goes into the frozen version before the validation set only if, over
the 14 reviews of batches 8 to 10, against the built string B: pooled relative recall is higher by at least 0.5 points,
the typical size with it is at most 1.5x, and at most two more reviews lie above 1.5x. Else it is dropped for good.

## Repairs of R10-2 and R10-3 after two independent checks (23 December 2026, 05:00 UTC)

Two testers tried to break the two rules, one with 201 PubMed requests on the 36 stored builds and 320 made-up reviews, one with
the test series of the whole flow. No crash, no lost record and no lost test record was found. These faults were repaired. None of
the repairs was chosen by looking at the reference reports.

- R10-2 did not do what its text says. Closed forms were not recognised (SGLT-2 and SGLT2, co-infection and coinfection), and
  neither were plurals in -ies, -ses, -as and -os and plurals of abbreviations. They are now. All 546 pairs of reader
  terms that the rule joins on the 36 reviews were listed and read (158 wordings; the other pairs differ only in quotation marks,
  capitals, hyphen or space). Each is one word in two forms.
- R10-2 joined two words that differ: pulse (heart) and pulses (legumes). Words like these (pulses, economics, genetics and others)
  are now kept apart, and so are CAR-T and CART, AED and ED.
- R10-2: before a form is added, both counts are asked again, so that one wrong answer cannot add a form.
- R10-3 now also asks PubMed whether any record has the term and not the term that covers it. If so, the term stays. On the stored
  builds this concerns one term (41140449).
- Five sentences of the builder report were not true for some builds. They were corrected.
- Two numbers in the builder's record or report were wrong (the records after trimming, and the words kept without a test). They were corrected.

Results on the same 36 builds, by the criteria above:

| | Found of 1,946 | Mean | Lowest | Included | Typical size | Above 1.5x | Terms | Characters |
|---|---|---|---|---|---|---|---|---|
| Version 9 | 1,881 | 96.21% | 82% | 2,159 | 1.270x | 13 of 33 | 1,589 | 46,707 |
| Version 10 before the repairs | 1,883 | 96.42% | 85% | 2,161 | 1.309x | 14 of 33 | 1,391 | 40,585 |
| Version 10 | 1,883 | 96.42% | 85% | 2,161 | 1.313x | 14 of 33 | 1,402 | 40,832 |

27 forms are added in 16 reviews (17 in 9 reviews before), 214 covered terms are left out. No review has fewer reports than with version 9. The
decision stays: both rules are used.

## Limits are proposed three times (candidate rule R11-1)

Written on 23 December 2026, 05:10 UTC, before any new call was made. Known then: in batch 7 the one call that proposes limits named
add-on treatment for string A of 38449838 and not for string B, although both texts name it (861 against 2,794 records). In the 36
stored builds a limit other than "people only" is accepted in 6 reviews; where it is, it removes 36% to 83% of the records.

**Rule.** The step that proposes limits (one call to Claude Opus 5.5) is asked three times, each time as a new conversation with the
same message. Limits of the same kind (outcome, population, design) that share at least one word or heading are taken as one limit, and
their blocks are joined with OR, so the limit is as broad as all proposals together. Each limit is then tested by code as before
(removes at least 30%, and all test records make us 90% sure that it loses under 10%).

**Test.** The 36 stored builds of the training reviews (string A), version 10, with the stored first call and two new calls each.

**Used if** all of these hold against version 10 with one call:
1. at most two reference reports fewer over all 1,946, no review below 80%, mean relative recall at most 0.2 points lower;
2. the typical size falls by at least 5%, or the records in total fall by at least 10%.

For information: the silent second search (R10-5, form W4) on top, with the two stored sets of second searches; its criteria are those in
CRITERIA_enough.md (typical size at most 1.5x and mean relative recall at least 0.5 points higher than version 10, in both sets).

A rule that passes is a candidate for eval-c11. Batch 9 tests it against strings built with the first call only.

### Result and decision (23 December 2026, 05:24 UTC): not used

35 of the 36 builds were compared (one of the 72 new calls, for 35236664, gave no answer; the decision does not depend on it). 32 of them have a
reference set.

| | Reference reports found | Mean | Lowest | Typical size | Records |
|---|---|---|---|---|---|
| Version 10, limits proposed once | 1,801 of 1,861 | 96.4% | 85% | 1.34x | 257,221 |
| Version 10, limits proposed three times | 1,744 of 1,861 | 95.1% | 81% | 1.25x | 221,155 |

Criterion 2 holds (records 14% fewer), criterion 1 does not: 57 reports fewer, mean 1.3 points lower. 49 of the 57 come from one review
(40053352: an outcome limit lost 1 of 70 test records, and 49 of the 327 reports that the search had found). Three other reviews lost 5, 2 and 1.
The three calls together propose broader blocks, so more outcome limits pass the test on the test records (7 instead of 3), and the test records
do not warn of what these limits lose. In 38449838 the add-on limit was accepted either way. With the second search on top the picture is the same.

What it teaches: a limit on the outcome is the riskiest limit, and the rule "at most 10% lost with 90% certainty" on the test records was too hopeful in
40053352 (1 of 70 lost there, 15% of the reports lost in truth). The number of proposals must not be raised. The limits accepted with one call are watched
batch by batch.
