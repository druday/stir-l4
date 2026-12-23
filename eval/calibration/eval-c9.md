# Calibration version eval-c9 (December 2026)

A calibration version on the `evaluation` branch only. `main` stays at release 1.0. This note was written and committed
before any review of batch 7 was run with it. Results are added in a later commit.

- **What changed:** three edits to how the assistant follows its instructions, from the points the reviewers raised in
  batch 6, and version 9 of the search builder.
- **What did not change:** the ten elements, 27 flows, two stocks, eight certified variables, twelve steps and their
  order, the designs of Step 7 (data extraction form, property list and atlas), and the pass mark of the quiz. Of the
  operating rules only R5 changed: it now asks for a one-line confirmation after a certification.
- **Models, harness and reviewers:** as in eval-c8 (Claude Sonnet 5.5 and Opus 5.5 by exact id).

## The three instruction edits

Each point was raised on at least two reviews of batch 6 (see `eval-c8.md`), except the question which documents count.
That gap we found ourselves, and builder version 9 needs the answer.

1. **No reprinting of certified lines** (points 1 and 4). After a certification the assistant confirms it in one line:
   the element, who certified it, and that the reason is recorded as given. Where files cannot be written, the full line
   is given once, under "To save", when the member replied with "certify" and a reason. No test conversation used this
   reply. The key to the field tags is printed the first time only. The helper kit's message after a certification is
   shortened in the same way; the whole line stays in the log.
2. **Step 6 settles the open points before certification** (point 2, and the gap on document types). The first reply of
   the step holds one concrete draft rule for each point the team's words leave open: outcome measures and time window;
   what counts as intervention and comparator, also as usual care; related conditions and mixed groups; which study
   designs and which documents count. The team accepts, corrects or leaves open. The certified line names what stays
   open, and always says which designs and documents count or that this is open.
3. **Step 8 says what the record number means** (point 3). The assistant puts the number beside the count behind the
   certified Feasibility decision and asks how many records the team can screen. When the search returns more, it names
   the tested limit that loses the fewest test records and what it would remove, and the team chooses. When the
   builder's report asks the team a question that the certified question does not answer, the assistant asks it in the
   same reply. If the answer changes a limit, it takes the limit out, tests the string and shows the new number.

**Tests of the wording.** Only the step concerned was replayed, on the two trial reviews (29183961, 33591983), which
helped to build earlier rules. These are not results. All figures are counted by code.

*Step 6 alone,* from the transcript up to the end of Step 5, until the Research Question was certified. Two repeats per
review and wording, the first two figures for 29183961:

| Wording | Messages | Words of the assistant | Which documents count: said / said to be open | Eligible designs named |
|---|---|---|---|---|
| eval-c8 | 16, 8, 8, 10 | 2,515, 1,475, 1,574, 1,854 | 1 / 0 of 4 | 3 of 4 |
| first draft | 8, 8, 6, 8 | 1,372, 1,282, 1,104, 1,263 | 2 / 2 | 0 |
| second draft | 8, 8, 8, 8 | 1,347, 1,455, 1,351, 1,453 | 0 / 4 | 0 |
| third draft | 6, 6, 8, 8 | 1,086, 1,117, 1,334, 1,431 | 1 / 3 | 1 |
| **eval-c9** | 6, 6, 6, 6 | 1,004, 954, 1,131, 1,144 | 1 / 3 | 1, and 3 say that they are open |

- In the second draft 3 of 4 first replies asked for permission to draft. Later wordings do not.
- Certified lines were printed again for 4 of 8 with eval-c8 and for 0 of 8 with eval-c9. In one of the eval-c9 replays
  the decision and its reason still came once more in a record to save.
- The protocol summaries of both reviews name neither study designs nor document types. The simulated team may only use
  what the summary says, so "open" is the right answer there. With eval-c8 the certified question took over a suggestion
  of the assistant or said nothing.

*Step 8 alone,* from the builder's report until the search was certified. Two replays with the wording of eval-c8, ten
with an earlier wording of eval-c9, four with that wording and the new notation of the string, and five with the final
wording and the final report. In two of these five the simulated team said that it would also use earlier systematic
reviews:

- With the final wording all 5 first replies asked which documents count and related the number of records to the
  Feasibility decision or asked how many the team can screen. The certified line was printed again in none of the 5. In
  3 of them the decision or its reason came once more inside a record to save.
- In both conversations with a "yes" the assistant took the limit on reviews out, tested the string without it and
  showed the new number.
- **The conversation can make a search larger.** In 33591983 every replay dropped the population block, with every
  wording, because the certified question leaves the population of its second part open. With the final wording this
  changed 2,465 records into 6,321, 6,979 and 9,273, and the reference reports found from 12 to 15 of 16.

**What the replays also showed.** When the assistant took a block out of the builder's string, it often left two opening
brackets behind: 7 of 10 edited strings were unbalanced. PubMed repairs this without a word, but a team should never be
given such a string. The cause was the builder's nested notation. The builder now writes one part per line, each with
balanced brackets of its own and without outer brackets, which PubMed reads the same way (51 of 51 stored strings give
the same number of records in both notations). With the new notation all 9 edited strings of the four replays and all 11
of the final five were balanced.

**Two whole conversations** were run as a wiring check, on 40212046 and 39379104 (groups 2 and 3), with an earlier
draft of the prompt and of the builder:

- Both ended with a certified search and without a flag, after 24 and 29 exchanges. Of 17 certified lines none was
  printed again as a line; in 39379104 the decision or its reason came once more in records to save (8 of 8).
- In 39379104 the certified text accepts government reports, so the builder kept the records labelled "Review" and said
  why.
- 39379104 first stopped, because one reply of the narrowing step could not be read as JSON (1 of 401 stored replies).
  The same model is now asked for the same answer again, up to three times, in the same conversation. The run was
  resumed.
- In 39379104 the team dropped a tested outcome block, against the recommendation: 66,994 records became 158,661. No
  test record had been lost to the block, but the change found 123 instead of 115 of 126 reference reports. So the test
  records can miss what a limit costs, and the team's judgment can matter.

## Search builder, version 9

Version 9 is version 8 with one correction, three rules and a new notation. All were chosen on training reviews of
groups 1 to 6. The criteria for each were written down before it was tested (`eval/tools/step8_v9/ACCEPTANCE_CRITERIA*`),
and the figures are in `TEST_RESULTS.md` there.

- **Correction:** an empty error object in PubMed's answer is no longer read as an error. It had stopped the tests of
  all limits in one of 31 reviews.
- **Records that PubMed labels "Review" are left out,** as the last step, unless the certified text says that the review
  will include documents other than reports of primary studies. Three separate calls to a model read the certified text
  for this, and one "yes" is enough to keep the records. The report tells the team about the limit and asks them.
- **Terms whose own records resemble the test records stay.** Version 8 removes a term when no test record needs it. The
  readers on the 5.5 models collect fewer test records than those on 5.6, so a useful term more often looks needless: in
  batch 6 most lost reports were lost at this step. Version 9 looks at the records that only this term brings. A record
  is near when PubMed lists it among the similar articles of at least two test records. The term stays when the share of
  near records among its own records is at least three quarters of the share in the whole string before pruning, and when
  it adds under 3% of the merged records. The report names the terms kept this way. *Confirmed once on 24 new builds, one
  per review of groups 1 to 5 without the trial reviews:* 1,232 to 1,243 of 1,347 reference reports, mean 94.2% to
  95.7%, no review loses a report, typical size 1.20x to 1.29x.
- **A limit needs enough test records.** Version 8 accepted a limit when it lost at most 5% of one half of the test
  records. In 40053352 such a limit lost 2 of 54 of these and 67 of 333 reference reports. Version 9 judges on all test
  records and accepts a limit only when we can be 90% sure that it loses under one in ten (with no loss this needs 22
  test records, with one loss 38, with two 52). The limit to human studies keeps its own rule. Of 14 accepted limits in
  80 stored builds the rule refuses three, which cost 20.1%, 6.2% and 4.2% of the reference reports, and keeps all seven
  that cost 2% or less. In later builds it refused one limit that cost nothing (35697365: 1,188 records became 2,291).
  *On the 24 new builds, with all other rules:* 1,243 to 1,309 of 1,347 reports, typical size 1.29x to 1.37x. The whole
  gain comes from 40053352, the review that led to the rule.

**The whole builder on the training reviews.** From the protocol summary, on the 5.5 models, one build per review:

| Search | Reference reports found (28 reviews) | Mean | Lowest | Under 80% | Typical size | Over 1.5x | Records (31 reviews) |
|---|---|---|---|---|---|---|---|
| Builder version 9 | 1,556 of 1,609 (96.7%) | 96.8% | 85% | 0 | 1.34x | 11 of 28 | 248,628 |
| Same model without STIR-L4, asked to be thorough | 1,422 of 1,609 (88.4%) | 93.3% | 67% | 4 | 1.75x | 15 of 28 | 248,418 |
| Same model without STIR-L4, asked plainly | 1,225 of 1,609 (76.1%) | 84.2% | 41% | 10 | 0.57x | 5 of 28 | 82,782 |

No comparison is claimed here, because the builder's rules were made with these reviews. In batch 6, which version 8 had
not seen, its certified searches and the thorough model were level (190 and 189 of 211). Batch 7 is the first fair test
of version 9.

## Rules fixed before batch 7

- **Coverage gate** on string C, as before: pooled relative recall at least 90%, no review below 80%.
- **Limit on reviews:** it stays if, over the batch, it loses at most one reference report in any review and at most 1%
  of all reference reports, against the same strings without it. It is withdrawn if a review falls below 80% only
  because of it.
- **Rule on near terms:** the strings are also built without it from the same readers. It stays if pooled recall is not
  lower than without it and the typical size stays at or below 1.5x.
- **Rule on limits:** the strings are also built without it. It is withdrawn if it finds no reference report more over
  the batch and the typical size is above 1.5x because of it.
- **Size** against the review's own search is reported, with the target of 1 to 1.5x by the end of the training set.
- **Instruction edits:** an edit is taken back if its point comes up again on two reviews of batch 7. Counted by code
  (batch 6 in brackets): certified lines printed again (21 of 39), certified questions that say which documents count or
  that this is open (0 of 5) and that name the designs or say that these are open (5 of 5), and first Step 8 replies
  that ask how many records the team can screen or set the number beside the Feasibility decision (0 of 5).
- No review is run again under a later version.

## The same model without STIR-L4

From batch 7 on every review is also planned by the same model (Claude Sonnet 5.5) without STIR-L4. It gets the same
protocol summary, the same PubMed tools with the same date limit, and one fixed message (`run_baseline.py`), and is
asked for the question, the criteria and the final search. There are two arms:

- **plain:** the message used since the first tests in December.
- **thorough:** the same message with one paragraph more. It asks the model to miss as few eligible studies as possible
  and to test its terms before it gives the final search. The paragraph was fixed before its first run.

Both searches are scored as given, and once more without date lines that only repeat the study's own date limit,
because the study sets that limit itself (`score_baseline.py`). A start date that the model chose stays. The table above
has the figures without such lines.

## Checks before release

- 29 test programs passed on the final scripts, among them 240 random reviews compared with plain set logic, 500 random
  strings for the string check, dry runs of all outcomes of a conversation, and old runs of version 8, which still give
  the same files.
- The prompt was read line by line against this note and against the prompt of eval-c8. Seven lines differ, and all
  twelve steps and their titles are the same.

## Correction to eval-c8.md

Whole conversations cover 24 training reviews (ranks 27 to 50), not 25. The rule that is checked after batch 10 reads
"over the 24 reviews".


## Batch 7: results (training reviews 32 to 36)

The definitions are those of eval-c8. "Typical size" is the geometric mean of our number of records against the review's
own search. A, B and C: string built from the protocol summary, string built from the conversation, certified string.

| Review | A | B | C | Size of C | Exchanges |
|---|---|---|---|---|---|
| 32142510 dietary fibre in diabetes | 27/33, 1,641 records | 27/33, 1,737 | 28/33, 2,451 | 0.77x of 3,178 | 30 |
| 39374017 heart events after CAR-T cells | 12/12, 2,313 | 12/12, 215 | 12/12, 216 | 1.39x of 155 | 23 |
| 35360146 influenza vaccines | 235/237, 3,004 | 233/237, 12,162 | 233/237, 14,247 | 1.37x of 10,368 | 24 |
| 38659976 coeliac disease and reflux | 22/26, 254 | 22/26, 386 | 22/26, 386 | 0.32x of 1,223 | 29 |
| 38449838 add-on drugs for epilepsy | 29/29, 861 | 29/29, 2,794 | 29/29, 2,794 | 5.63x of 496 | 21 |
| All five | 325/337 (96.4%), 8,073 | 323/337 (95.8%), 17,294 | **324/337 (96.1%), 20,094** | typical 1.21x | |

- **The gate is passed:** 96.1% over all reviews, lowest review 85%. All five conversations reached a certified search
  without a flag.
- C is 0.3 points below A. Whether the conversation costs coverage is judged after batch 10 (margin 5 points).
- The benchmarks of 39374017 and 38449838 are not firm: the search printed in the paper, run in PubMed, gives 1,720 and
  2,760 records, and the papers report 155 and 496.

**The same model without STIR-L4 did slightly better on these five reviews.**

| Search | Reference reports found | Mean | Lowest | Included reports found | Typical size | Records | PubMed calls |
|---|---|---|---|---|---|---|---|
| STIR-L4, certified (C) | 324/337 (96.1%) | 93.6% | 85% | 331/353 | 1.21x | 20,094 | |
| STIR-L4 builder, protocol summary (A) | 325/337 (96.4%) | 93.1% | 82% | 329/353 | 0.96x | 8,073 | |
| Model alone, asked plainly | 329/337 (97.6%) | 95.2% | 88% | 333/353 | 0.75x | 5,549 | 1 to 2 |
| Model alone, asked to be thorough | 332/337 (98.5%) | 96.5% | 88% | 337/353 | 2.14x | 18,970 | 1 to 7 |

This is the first comparison on reviews that no rule of version 9 had seen. On the 31 reviews before, on which the rules
were made, the builder found 96.7%, the thorough model 88.4% and the plain model 76.1%. Five reviews are too few to say
which is better: the differences here are 1 to 8 reports of 337. Batches 8 to 10 bring 14 more reviews.

**Where reports were lost.** Again when terms were trimmed. In 32142510 the readers' joined terms find 33 of 33 reports
and the built string 27. One is lost to the limit on reviews. Each of the other five was found by a term that all seven
readers had proposed: the heading "Diabetes Mellitus" (two reports), "fiber" (two) and "inulin" (one). Trimming removed these
terms because no test record needed them. The team put "fiber" back itself. In 38659976 the four missed reports name the
oesophagus or heartburn in title, abstract or headings, but not reflux. In 35360146 the outcome part (effect or harm)
shuts out four trials.

**What the conversation did to the size.** In 35360146 the certified question says "no limit on design", so B has no trial
filter, and the team took out the limit on reviews: 14,247 records against 3,004 for A, with two reports fewer. In 38449838
B has 2,794 records against 861 for A, with the same reports: the single call that proposes limits named add-on treatment for A
and not for B, although the certified question names it, and the drug part of B is wider. In 39374017 the conversation helped:
216 records against 2,313, with the same reports.

**The rules fixed before the batch.**

| Rule | Built string B, used / without the rule | String A, used / without the rule | Decision |
|---|---|---|---|
| Limit on reviews | 323 / 324 reports; typical 1.10x / 1.38x | 325 / 326; 0.96x / 1.31x | stays (one report lost, 0.3%) |
| Rule on near terms | 323 / 319; 1.10x / 0.79x | 325 / 324; 0.96x / 0.92x | stays |
| Rule on limits | 323 / 323; 1.10x / 0.97x | 325 / 322; 0.96x / 0.88x | stays |

Version 8, from the same readers, would have found 320 (B) and 322 (A).

**The instruction edits, counted by code.**

| | Batch 6 (eval-c8) | Batch 7 (eval-c9) |
|---|---|---|
| Certified lines printed again in the text of the reply | 21 of 39 | 10 of 40 (8 of them in 39374017) |
| Certified lines printed again only inside a log record to save | 1 of 39 | 8 of 40 (all in 35360146) |
| Certified question says which documents count, or that this is open | 0 of 5 | 5 of 5 |
| Certified question names the designs, or says that they are open | 5 of 5 | 5 of 5 |
| First Step 8 reply relates the number of records to the Feasibility decision or the team's capacity | 0 of 5 | 4 of 5 |

The first edit helped less than it seems from the text alone: with the log records, 18 of 40 certified lines came once
more (22 of 39 before). In both reviews the assistant followed a rule for chats that cannot
write files: one rule gives the full line once, the other gives the text of each log record.

**What the three AI reviewers said.** All 15 answers were valid. Medians, 1 to 5 (5 is good):

| Review | Question | Search complete | Search explained | Low burden | Steps followed | Clarity | Would trust | Would use |
|---|---|---|---|---|---|---|---|---|
| 32142510 | 3 | 4 | 3 | 3 | 3 | 3 | 3 | with changes |
| 39374017 | 3 | 3 | 4 | 3 | 3 | 3 | 3 | with changes |
| 35360146 | 2 | 3 | 4 | 3 | 3 | 3 | 3 | with changes |
| 38659976 | 2 | 4 | 4 | 3 | 3 | 3 | 3 | with changes |
| 38449838 | 2 | 4 | 3 | 3 | 3 | 3 | 3 | with changes |

Points raised on at least two reviews:

1. Step 6 certifies a question whose eligibility parts stay open, without saying what screeners cannot decide then (4
   reviews, 7 of 15 reviewers).
2. Certified lines, strings, tables and keys are repeated, and replies are too long (5 reviews, 10 reviewers).
3. The test of a limit is reported for a part of the test records without saying so (3 reviews).
4. The assistant asks again for something the team said it cannot give (2 reviews).
5. The records of a block or a limit differ between replies without a reason (2 reviews).
