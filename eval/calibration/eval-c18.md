# eval-c18 (24 December 2026)

## What the second batch on eval-c17 showed

Five further reviews of epoch 2 were run again on eval-c17 (36889791, 39724371, 40053352, 35236664, 39379104). All five ended with a certified protocol, the quiz was passed at the first try, no text of a registered record reached a run, and no choice of method was left open.

| | 36889791 | 39724371 | 40053352 | 35236664 | 39379104 | All five |
|---|---|---|---|---|---|---|
| Protocol score, 1 to 5, mean of 12 fields | 3.92 | 3.75 | 3.50 | 3.58 | 3.25 | 3.60 (first batch, other reviews: 3.58) |
| Included reports found, of those the review's own search finds (epoch 2) | 79 of 79 (79) | 85 of 86 (85) | 329 of 344 (322) | 84 of 85 (81) | 119 of 126 (119) | 696 of 720 (686) |
| Records against the review's own search (epoch 2) | 1.83x (5.0x) | 0.98x (0.90x) | 1.38x (0.85x) | 0.93x (5.95x) | 22.88x, weak yardstick (17.89x) | typical 2.21x (3.33x) |

- **Size.** On the four reviews with a sound yardstick the typical size is 1.23x (epoch 2: 2.18x); three of the four are within 1.5x. On all five it is 2.21x (epoch 2: 3.33x).
- **All indexed included reports.** 745 of 803 (epoch 2: 731); two lost against epoch 2 (20818193 in 39724371, 37401919 in 39379104) and 16 gained. Each loss is a word that the epoch 2 string held and this build does not; no rule of eval-c17 is the cause.
- **Score by field** (first batch in brackets): design 3.4 (3.6), population 3.0 (3.8), intervention 3.8 (4.0), comparator 4.0 (3.8), main outcomes 3.2 (3.8), additional outcomes 3.4 (3.4), effect measures 3.8 (3.8), searches 3.4 (2.8), data extraction 4.0 (4.0), risk of bias 3.8 (3.6), synthesis 3.6 (3.0), subgroups 3.8 (3.4).
- **The rule of eval-c17.md.** Its four conditions are met by the letter (mean not below 3.58; open choices of method at or under 1.25; no review loses more than one included report through a change of the version; the typical size on the sound yardsticks falls), so the changes are kept. The evidence is weak for the first and not specific to eval-c17 for the last, as the next section says.

## What the analysis found

Three analysts (size and coverage, fields, conversation) and a challenger went through the five runs; the challenger checked the findings that proposals rest on, dropped or merged the proposals, and gave one short list.

- **The score did not rise.** 3.60 against 3.58 is no gain: the reviews differ, the two readers' own mean fell from 3.53 to 3.47, and the settler scored outside both readers in 9 of 60 fields (first batch: 2). The spread between reviews moves a mean of five by about 0.11.
- **What the changes of eval-c17 did in the protocols.** Notes that other sources were only planned or conditional: 0 of 5 (first batch: 5 of 5). "No source retrieved" in the protocols: 0 (25). Software and a step after large heterogeneity: 5 of 5. Item 8 holds all 24 exclusions of the certified rules. The complete protocol was shown with its certification line in 5 of 5 runs and certified at the first showing in 3; the team's turns in Step 11 fell from 5.0 to 3.4 per run, and the protocol from 3,063 to 2,497 words.
- **What still costs score.** 25 of 60 fields are under 4, with 53 named lacks: 18 are things a general rule asks for and the protocol does not say, 8 stand under another heading or in a part the raters are not shown, 12 are wrong or unclear statements, 11 are differences of choice from the registered protocol, 4 are not borne out by the notes. Population (3.0): three protocols have no line on who is studied in item 8. Main outcomes (3.2): "none is ranked first" stands in 5 of 5, written before any member had rejected a ranking. Design (3.4): "trials if any" or "if found" in 2 of 5. "Additional outcomes: none" in 5 of 5. Six pointers to an item or rule number in the methods (first batch: none), which a registry form cannot follow.
- **A mean of 4 is not reachable by general rules on this way of rating.** If every lack that a general rule can meet were met, the batch would stand at about 3.8; 9 fields carry a difference of choice from the registered protocol, which the assistant never sees and no general rule may bring in.
- **Where the fall in size comes from.** The built strings stand at 1.18x (epoch 2: 1.02x) and now carry the coverage (576 of 594 reference reports on the sound four; epoch 2: 483); the talk on the search adds 4% where it had more than doubled the search in epoch 2. The fall belongs to the versions from eval-c13 to eval-c17 together. The two changes aimed at size in eval-c17 had no part in it: the rule on protected terms tested one term in five builds and removed none (its 10% is taken of the blocks as first joined, a bar that was higher than the whole final string in three builds), and no review met the main clause of the design rule (trials alone where the team names no design).
- **The one large search.** In 39379104 the team dropped the builder's outcome line in the talk (41,249 to 98,238 records; 110 to 119 of 126 reference reports). Four protected words of a list bring 59,914 of those records and no included report.
- **A fault of the builder.** A proposed limit that begins with NOT was joined with AND, and PubMed reads "AND NOT x" as "AND x". The builder so tested the opposite limit and reported that it "loses 53 of 53 test records"; the figure went to the team and into one protocol (1 of 18 stored builds of epoch 3, none of the 49 of epoch 2; the limit was not added).
- **The conversation.** 17 of 25 rules were certified word for word; none ended as recommended; the limit on records labelled Review stayed in 4 of 4 strings (first batch: taken out in 3 of 5). The team still only widens the search.

## Changes of eval-c18

**Prompt** (17,675 words before, 17,805 after; 14 exact replacements, eval/calibration/eval-c18_edits.py), from the challenger's short list, read before any run by two checkers.

| | Step | Change |
|---|---|---|
| S1 | 10 | Item 8 has one labelled line for each part of the question (participants; intervention or exposure; comparator; outcomes; designs; documents). Where the criteria are silent on who is studied or on the documents, the assistant recommends a rule with its reason, the wide reading written out where the team's words set no limit. |
| S2 | 10 | Which main outcome comes first is recommended with its reason from the objective; "none is ranked first" only after a member has rejected a ranking. For an outcome named by a wide word, measures that count for it are named as examples that do not narrow it. "Additional outcomes: none" takes its reason from the objective. |
| S3 | 6 | A design rule says of each design that it counts or is left out, never "if any" or "if found". Rule 5 carries its reason and says nothing of reviews as a source. |
| S5 | 11 | Each sentence of the protocol names its subject and reads alone; no pointer to an item or rule number in the methods. |
| S6 | 8, 11 | Other sources by their own names, never by kind alone; a platform only where a member has named it, never as a GAP. |
| S7 | 11 | Three sentences cut that nothing depends on. |

**Builder** (eval/tools/step8_v11, CHANGES.md section 9; configuration 14, not frozen): a proposed limit that begins with NOT is not tested and not added, and the report says so. The right join is left for an offline replay.

**Report of a batch:** the readers' mean beside the settled mean, the number of fields where the settler scores outside both readers, and the counts by which this version is judged (batch_tests.py).

Not changed: the quiz and its key, the instructions of the simulated team, the rating form, the words for the raters, the scale and the rater model, Step 7.

## The check before the run

Two checkers read the version before any run, one the wording in place and one the code. Neither found a block. Taken from them:

- S2 said "none is ranked first (only then)", and "then" also covered a rejected measure or time point, so a member who accepted the ranking and rejected a time point would have had the ranking written over. It now reads "(only where the ranking was rejected)".
- The builder fix looked only at the first three letters of a limit. It now reads the first word inside any opening brackets ("(NOT x)" is dropped by PubMed in the same way; a word such as Notch is no longer caught), and the report says why such a limit is not tested.
- The counts by which the batch is judged were tightened or widened in eight places, and two were added, so that the fix of the builder shows in a count and not only by its absence.

Expected by the wording checker: no more exchanges per run than before (the reason inside rule 5 saves a round in Step 6); where the team wants two outcomes equal, the ranking will be rejected and the protocol ends as before; "trials if any" may turn into "trials left out", which is watched.

## Looked at and not taken

- **The 10% of the rule on protected terms measured on the final string.** In 39379104 it would take the search from 98,238 to about 38,000 records with the same included reports. It needs an offline replay first: the stored costs at joining do not predict the test on the final string, and the gain so far lies in one review with a weak yardstick.
- **The form of the trial filter.** On eleven stored certified strings of ten training reviews the fixed form finds 748 included reports with 43,856 records, the completed form 755 with 53,105, and no filter 779. 21% more records for 7 more reports: the rule that chooses the form stays.
- **Two cuts** that shorten the sentences which keep a method from being left open and a sentence from being taken out on a reviewer's word; twelve smaller proposals that rest on one run each.

## What is said openly

- The score has not risen in two batches. The challenger expects about 3.7 from this version, and a mean of 4 lies above what general rules can reach while the yardstick is the registered text.
- The fall in size cannot be credited to the design rule or to builder version 11.
- The example reply under "Your turn" may steer the team: where it named an option, the team chose it in 7 of 7 cases counted. No rule was made; it is counted from now on.
- The design rule of eval-c17 (trials alone where the team names no design) and the marks of recommended rules are still untested by any run.
- Epoch 3 is development on training reviews; its figures are no evidence that STIR-L4 works.

## How the changes are judged

The third batch (35140066, 32404325, 34765951, 39378035, 32437700; 40040862 is left out because it was rerun twice in this epoch already) runs on eval-c18. Reported as before (score by field, open choices, included reports of both kinds against epoch 2, size on all and on the sound yardsticks, rule 4 and the trials filter, the talk on the search), with the readers' mean and these counts (second batch in brackets):

1. Population field names age and country or setting in at least 4 of 5 protocols (0); the settler names age, sex, country or setting as missing in at most 1 field under 4 (3).
2. "None is ranked first" in at most 2 of 5 protocols (5); a missing first outcome named by the settler in at most 1 field (3); "Additional outcomes: none" with a reason that names a refusal or what was read: 0 (2).
3. "If any" or "if found" in rule 4 or the design field: 0 of 5 (2); a certified rule 5 that speaks of reviews as a way to find studies: 0 (1).
4. A proposed limit that begins with NOT and is tested all the same: 0 (1); a report or protocol that gives a limit a loss of every test record: 0 (2 places).
5. Pointers to an item or rule number in the methods: at most 1 in five protocols (6).
6. Item 9 with a source by kind alone or two names joined by "or": 0 of 5 (3).

The changes are kept if the settled mean is not below 3.60 and the readers' mean not below 3.47, the open choices of method stay at or under 1.25 per protocol, no review loses more than one included report against epoch 2 through a change of this version, and at least 4 of the 6 counts pass. The ranking clause of S2 is dropped if the team rejects the ranking in 3 or more of 5 runs; the line on who is studied if 2 or more members reject it.
