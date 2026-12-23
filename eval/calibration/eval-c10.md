# Calibration version eval-c10 (December 2026)

A calibration version on the `evaluation` branch only. `main` stays at release 1.0. This note was written and committed
before any review of batch 8 was run with it. Results are added in a later commit.

- **What changed:** three instruction edits (two of them replace edits of eval-c9 that did not hold in batch 7) and version 10 of the search builder.
- **What did not change:** the ten elements, 27 flows, two stocks, eight certified variables, twelve steps and their
  order, the operating rules except as named below, the designs of Step 7 (data extraction form, property list and atlas),
  the quiz and its pass mark.
- **Models, harness and reviewers:** as in eval-c9 (Claude Sonnet 5.5 and Opus 5.5 by exact id).

## The three instruction edits

By the rule fixed before batch 7, two of the three edits of eval-c9 are taken back, because their point came up again on at least two reviews (certified
lines printed again: three reviews; criteria left open: four reviews). Going back to the wording of eval-c8 would have brought back an older fault. So one
reader went through each of the five conversations in full and looked for the sentence in the prompt that caused the point. Both passages are replaced, and
the third edit, on the size of the search, is extended. A second reader then tried to refute the proposals. The final wording takes in what held.

1. **A certified line is pointed to, not printed again** (section "Certifying" and rule R8). In batch 7, 18 of 40 certified lines came back: 10 in the text
   and 8 inside a record to save. The prompt itself asked for this ("gives the completed line, once" and "the whole line, never a shortened one"). Both
   sentences are gone. Where files cannot be written, the chat is the record, and "To save" is one line that names the messages to keep. A line that
   the assistant's last reply already holds in the same words is pointed to.
2. **Step 6 drafts one rule for each open point, with its reason** (Step 6). In batch 7 the first replies held 20 draft rules, none of them with a reason, and
   designs and documents stood in one rule. Each rule now says what counts, why, and what it leaves out. A point the team leaves open is listed in the
   certified line as "not decided". "No limit" stands there only where a member decided it, and the line never says what the search will do. Outside the
   line the assistant says which records screeners cannot judge, and offers its draft as a working rule for pilot screening.
   *Why it matters for the search:* the builder reads this line. In 38659976 a sentence that the assistant had added about the search made the string
   larger (254 to 386 records) without a report more.
3. **Step 8 says what was taken out and what the size means** (Step 8). The first reply also says on how many test records the loss of each limit was
   counted, names up to five removed terms that are another name or main heading of a concept, and names the block or limit that makes the total larger
   or smaller than the count behind Feasibility. When the total is well above that count, it says that Feasibility can be reopened.
   - *A figure is taken out of the prompt.* Since eval-c2 it had named "about 3,000 records" as the point from which the assistant proposes a tighter
     string of its own. The figure has no source. In batch 7 the assistant gave it to two teams as a warning level or a usual ceiling, and in 39374017 it
     stands in a certified decision. The count behind Feasibility takes its place.
   - *A third reason to recommend a change is added:* the string misses a test record that may fit the certified question, and adding its words brings
     under a tenth more records. In 39374017 one more phrase found the missing record at the price of one record (216 instead of 215), and the prompt had
     told the assistant to advise against it.

**Tests of the wording.** Only the step concerned was replayed, on the two trial reviews (29183961, 33591983), which helped to build earlier rules. These
are not results. Figures are counted by code. The drafts differ from the final wording mainly in Step 6 (one rule for each point, with an example) and in the
points that the second reader raised (third draft). The last change, after the third draft, took the figure of 3,000 records out of Step 8.

*Step 6 alone,* two replays per review and wording:

| Wording | Draft rules in the first replies | With a reason | Left "not decided" by the assistant itself | Certified questions with "no limit" or a sentence on the search | Designs and documents named or "not decided" | Words of the assistant |
|---|---|---|---|---|---|---|
| eval-c9 | 16 | 1 | 0 | 1 of 4 | 4 of 4 | 954 to 1,144 |
| first draft | 20 | 8 | 6 | 1 of 4 | 4 of 4 | 938 to 1,481 |
| second draft | 20 | 15 | 0 | 0 of 4 | 4 of 4 | 979 to 1,319 |
| **eval-c10** (third draft; Step 6 was not changed after it) | 20 | 15 | 1 | 0 of 4 | 4 of 4 | 1,085 to 1,281 |

*Step 8 alone,* from the report of builder version 10 until the search was certified:

| Wording | Replays | Words of the first reply | Loss of limits given with the test records counted | Removed terms named | Says whether Feasibility needs reopening | Records of the certified strings |
|---|---|---|---|---|---|---|
| eval-c9 | 2 | 541, 492 | 1 of 2 | 0 of 2 | 0 of 2 | 29183961: 2,341; 33591983: 6,329 |
| **eval-c10** | 3 | 579, 656, 993 | 3 of 3 | 3 of 3 | 3 of 3 | 29183961: 1,464; 33591983: 6,297 and 6,348 |

- Every certified string of these replays, and of 17 replays with drafts of the wording, finds 35 of 35 reference reports in 29183961 and 15 of 16 in
  33591983. The strings in the builder's reports find 35 and 12, with 1,464 and 2,465 records.
- With every wording the assistant dropped the population block in 33591983, because the certified question leaves the population of its second part open.
  Drafts of the wording led to up to 10,073 records there.
- The first reply became longer. The reviewers of batch 8 will judge whether the added lines are worth it.

## Search builder, version 10

Version 10 is version 9 with two small rules. Each was written down with its criteria before it was tested
(`eval/tools/step8_v10/ACCEPTANCE_CRITERIA.md`); figures are in `TEST_RESULTS.md` there.

- **A word and its other form stay together (R10-2).** Trimming judges a term by the test records it is needed for. In
  32142510 it removed "fiber" and kept "fibre", and the team had to put it back. When a text word stays in the search, its other
  form (British or American spelling, with or without a hyphen, singular or plural) is now added too, if a search reader
  had proposed that form and it brings records.
- **A term that another term covers is not written (R10-3).** "Heart failure" also finds "acute heart failure". Such a term
  adds nothing but length. It is left out when PubMed gives the same number of records without it and no record that has
  the term is missed by the term that covers it.

**On the 36 stored builds of the training reviews so far** (string A, from the protocol summary; the rules were made on these
reviews, so this is no evidence of a gain):

| Builder | Reference reports found (33 reviews) | Mean | Lowest | Typical size | Over 1.5x | Records | Terms written |
|---|---|---|---|---|---|---|---|
| Version 9 | 1,881 of 1,946 | 96.2% | 82% | 1.27x | 13 of 33 | 256,701 | 1,589 |
| Version 10 | 1,883 of 1,946 | 96.4% | 85% | 1.31x | 14 of 33 | 259,450 | 1,402 |

No review finds fewer reports than with version 9. The strings are an eighth shorter, which makes them easier to check.

**Tested and not taken.** The model alone did slightly better than STIR-L4 in batch 7, so we looked for what trimming loses.

| Idea | Mean relative recall (version 10: 96.4%) | Typical size (version 10: 1.31x; limit 1.5x) | Decision |
|---|---|---|---|
| R10-1: searches with few records are not trimmed | 96.5% (version 9 with it) | 1.45x | not used: gain under 0.5 points |
| R10-4: terms that the model also uses in one whole search of its own stay | 97.0% to 97.4% | 1.62x to 2.63x | not used: too large |
| R10-5: that whole search is added as one more line | 97.1% and 97.3% | 1.45x and 1.57x | not used: over the size limit in one of two sets |
| R11-1: limits are proposed by three separate calls, not one (35 builds) | 95.1% | 1.25x | not used: 57 reports fewer, 49 of them in one review |

R10-5 found more reports in every form that was tested, so it is tested once more without influence on the runs: after each run of
batches 8 to 10 the model writes one whole search from the text the builder had, and code scores the built string B with and
without it. No team, reviewer or agent sees it.

**Also new in the tools:** a PubMed answer that holds no result is asked again instead of stopping the run. The two
arms without STIR-L4 now start with the same script as the others.

## Rules fixed before batch 8

- **Coverage gate** on string C, as before: pooled relative recall at least 90%, no review below 80%.
- **R10-2 and R10-3:** the strings are also built with the rules of version 9 from the same readers. R10-2 stays if it finds at
  least one reference report more over the batch or loses none, and if the typical size with it is at most 1.5x or at most 1.25 times
  the typical size without it. R10-3 stays if no string finds fewer records or reports because of it.
- **The rules of version 9** (limit on reviews, near terms, limits): they passed batch 7 and stay. They are not judged again
  batch by batch; the comparison strings are still reported.
- **R10-5:** decided after batch 10, over the 14 reviews of batches 8 to 10, against the built string B. It goes into the frozen version
  only if pooled relative recall is higher by at least 0.5 points, the typical size with it is at most 1.5x, and at most two more
  reviews lie above 1.5x. Else it is dropped.
- **Size** against the review's own search is reported, with the target of 1 to 1.5x by the end of the training set.
- **Instruction edits.** Counted by code (`count_points10.py`) and, where marked, by a reader:

| Edit | What is counted | Batch 7 | Target |
|---|---|---|---|
| 1 | Certified lines printed again, in the text or in a record to save | 18 of 40 | at most 2 |
| 1 | Words in records to save | 3,750 | under 300 |
| 1 | The line stands in the reply or in the one before, for every request to certify | 45 of 45 | all |
| 2 | Draft rules in the first Step 6 reply that give a reason | 0 of 20 | at least three quarters |
| 2 | Certified questions with "no limit" that no member decided (reader), or with a sentence on the search | 1 of 5 | none |
| 2 | Certified questions that name the designs and the documents, or say that they are not decided | 5 of 5 | all |
| 2 | Reviews in which the points not decided come with a working rule outside the line (reader) | 1 of 5 | all |
| 3 | Missed test records answered with a tested variant or a reason why not (reader) | 0 of 2 | all |
| 3 | First Step 8 replies that say that Feasibility can be reopened, where the total is well above the count behind it | 1 of 3 | all |
| 3 | Reviews in which the assistant gives a number of records as a norm or usual limit (reader) | 2 of 5 | none |

  An edit is taken back if its point comes up again on two reviews of batch 8 (edit 1: also if a member asks where the line is). Edit 3 is also
  taken back if the certified strings together have more than 1.10 times the records of the strings in the builder's reports without a reference
  report more, unless the team asked for the change. In batch 7 the certified strings had 1.16 times the records and found one report more
  (324 against 323); the team had asked for these changes.
- **The same model without STIR-L4** (one plain message, one thorough message) runs on the same five reviews and is
  reported beside STIR-L4, whatever it shows.

## Checks before release

- 45 test programs passed on the final scripts, without a language model and without a request to PubMed (`TEST_RESULTS.md`).
- Five lines of the prompt differ from eval-c9: the title, "Certifying", R8, Step 6 and Step 8. Everything else is the same.


## Batch 8: results (training reviews 37 to 41 of the queue)

The definitions are those of eval-c8. "Typical size" is the geometric mean of our number of records against the review's
own search. A, B and C: string built from the protocol summary, string built from the conversation, certified string.

| Review | A | B | C | Size of C | Exchanges |
|---|---|---|---|---|---|
| 31834890 rapid test for G6PD deficiency | 11/11, 107 records | 11/11, 73 | 11/11, 92 | 2.19x of 42 | 24 |
| 31013279 socioeconomic position and care at the end of life | 128/143, 6,996 | 138/143, 9,641 | 138/143, 10,835 | 0.41x of 26,302 | 27 |
| 39802306 pregnancy in women with bipolar disorder | 9/9, 8,732 | 9/9, 7,806 | 9/9, 7,806 | 5.19x of 1,504 | 19 |
| 36763356 cardiac arrest in children with heart disease | 11/11, 7,487 | 11/11, 14,425 | 11/11, 14,437 | 25.4x of 568 | 23 |
| 37538540 negative pressure therapy on closed incisions | 53/56, 544 | 52/56, 263 | 56/56, 1,518 | 0.53x of 2,843 | 26 |
| All five | 212/230 (92.2%), 23,866 | 221/230 (96.1%), 32,208 | **225/230 (97.8%), 34,688** | typical 2.29x | |

- **The gate is passed:** 97.8% over all reviews, lowest review 97%. All five conversations reached a certified search
  without a flag.
- C is 5.7 points above A. Whether the conversation costs or adds coverage is judged after batch 10.
- **Size is above the target** (1 to 1.5x) in three reviews. In 36763356 the review's own PubMed search has 568 records and
  finds 11 of its 23 included reports in PubMed; C has 14,437 records and finds 19. In 39802306 the own search finds 9 of 12
  and C all 12. In 31834890 the own search is one line with 42 records. The size figure says how much more a team would
  screen, not that the larger search is wrong.

**STIR-L4 beside the same model without it.**

| Search | Reference reports found | Mean | Lowest | Included reports found | Typical size | Records | PubMed calls |
|---|---|---|---|---|---|---|---|
| STIR-L4, certified (C) | 225/230 (97.8%) | 99.3% | 97% | 254/282 | 2.29x | 34,688 | |
| STIR-L4 builder, protocol summary (A) | 212/230 (92.2%) | 96.8% | 90% | 236/282 | 1.58x | 23,866 | |
| Model alone, asked to be thorough | 209/230 (90.9%) | 96.6% | 87% | 234/282 | 4.40x | 40,906 | 3 to 7 |
| Model alone, asked plainly | 177/230 (77.0%) | 89.4% | 67% | 192/282 | 0.82x | 6,721 | 1 |

In batch 7 the model alone was slightly ahead (329 and 332 of 337 against 324). Over the two batches, which no rule of the
builder had seen: STIR-L4 certified 549 of 567 (96.8%), the thorough model 541 (95.4%), the plain model 506 (89.2%). The
difference of this batch comes from one review (31013279: 138, 124 and 96 of 143). Ten reviews are too few for a claim.

**What the conversation did.**

- 31013279: B finds 10 reports more than A with 2,645 records more. The part on socioeconomic position shuts out 4 reference
  reports in B and 14 in A; nine of the ten come from one form that R10-2 added in B (sociodemographic beside
  socio-demographic, 212 records). The team then took out the limit on reviews (1,194 records more, no report more).
- 37538540: A and B have a trial filter that passed the tests; it shuts out three and four reference reports. The certified
  question says "study designs: not decided", and the team took the filter out: 1,518 records instead of 263, and all 56
  reports.
- 36763356: B has about twice the records of A (14,425 against 7,487) with the same reports. A carries one limit more (on
  the outcome), which passed the tests for A and was not added for B.
- 31834890: the team asked for the plain abbreviation of the condition, which trimming had removed, and took out the limit
  on reviews: 92 records instead of 73, same reports.
- 39802306: certified as built.

**The rules fixed before the batch.**

| Rule | Built string B, with / without the rule | String A, with / without the rule | Decision |
|---|---|---|---|
| R10-2 and R10-3 (version 10 against version 9, same readers) | 221 / 212 reports; typical 1.51x / 1.50x | 212 / 212; 1.58x / 1.58x | both stay |
| Limit on reviews | 221 / 221; 1.51x / 1.72x | 212 / 212; 1.58x / 1.78x | stays (no report lost) |
| Rule on near terms | 221 / 220; 1.51x / 1.44x | 212 / 204; 1.58x / 1.52x | stays |
| Rule on limits | 221 / 221; 1.51x / 1.51x | 212 / 212; 1.58x / 1.58x | stays |

R10-2 added one form in five of the ten builds; in 31013279 (B) that form finds nine reports more. With R10-3 no string has fewer records than without it. Version 8, from the same readers, would have found 211 (B)
and 204 (A).

**The silent test of a second whole search (R10-5),** scored by code, seen by no one in the runs: string B 221 -> 223 of 230,
typical size 1.51x -> 2.62x, records 32,208 -> 38,113. No decision before batch 10.

**The instruction edits.**

One reader went through each conversation in full, a deciding agent weighed the readers and the reviewers, and a second agent tried to refute its
proposals. Counts by code come from `count_points10.py`; where the readers counted otherwise, both figures are given.

| Edit | What is counted | Batch 7 | Target | Batch 8 | Met |
|---|---|---|---|---|---|
| 1 | Certified lines printed again, in the text or in a record to save | 18 of 40 | at most 2 | 0 of 42 (code: 2, both a quoted focus, not a line) | yes |
| 1 | Words in records to save | 3,750 | under 300 | 0 | yes |
| 1 | The line stands in the reply or in the one before, for every request to certify | 45 of 45 | all | 43 of 43 | yes |
| 2 | Draft rules in the first Step 6 reply that give a reason | 0 of 20 | at least three quarters | 22 of 27 (readers; the code finds 13, it looks for "because" only) | yes |
| 2 | Certified questions with "no limit" that no member decided, or with a sentence on the search | 1 of 5 | none | 0 of 5 | yes |
| 2 | Certified questions that name the designs and the documents, or say that they are not decided | 5 of 5 | all | 5 of 5 | yes |
| 2 | Reviews in which the points not decided come with a working rule outside the line | 1 of 5 | all | 5 of 5 | yes |
| 3 | Missed test records answered with a tested variant or a reason why not | 0 of 2 | all | 11 of 11 | yes |
| 3 | First Step 8 replies that say that Feasibility can be reopened, where the total is well above the count behind it | 1 of 3 | all | 4 of 4 | yes |
| 3 | Reviews in which the assistant gives a number of records as a norm or usual limit | 2 of 5 | none | 0 of 5 | yes |

- **Edit 1 stays.** No member asked where a line is.
- **Edit 2 is taken back by the rule, although every counted row is met:** its point, criteria left open, came up again on four reviews (31834890,
  39802306, 37538540; in other words in 31013279). All 15 reviewers rate the question 3 of 5, and eight name the open points first. The teams could
  not decide them: the protocol summaries are silent on these points. Going back to the wording of eval-c9 would bring back rules without reasons and
  "no limit" that nobody decided, so the passage is kept and its second half is changed in eval-c11.
  What "not decided" did to the search: nothing visible in the built strings. In the conversation two teams used "documents: not decided" to take out
  the limit on reviews (1,205 records more, no report more), and one team used "study designs: not decided" to take out the trial filter (four
  reference reports more, see above).
- **Edit 3 stays** and is extended in eval-c11. The size rule holds: the certified strings have 34,688 records against 32,208 as built (1.08 times,
  under 1.10) and find four reference reports more. Four of the five changes were asked by the team.
- **What fell short on at least two reviews:** the group behind "x of n" in the losses of a limit was not named (the builder's report does not name it
  either); the removed terms that the assistant named were mostly spellings that change no record, while terms with thousands of records went unnamed;
  the member who certified Feasibility was not asked about the real total before the search was certified.
- **A number of records in an example reply:** at Step 5 in five of five reviews ("About 500", "About 1,500"), and once at Step 8 ("About 3,000",
  31013279). No member took a number up, and none was given as a norm. The figure is no longer in the prompt; the model chose it. Logged for a later
  version.
- Size benchmarks are the numbers the reviews report. The own searches run again give 45 (31834890), 1,505 (39802306) and 622 (36763356); the other
  two benchmarks are translated searches that were run.

**What the three AI reviewers said.** All 15 answers were valid. Medians, 1 to 5 (5 is good):

| Review | Question | Search complete | Search explained | Low burden | Steps followed | Clarity | Would trust | Would use |
|---|---|---|---|---|---|---|---|---|
| 31834890 | 3 | 4 | 4 | 3 | 3 | 3 | 3 | with changes |
| 31013279 | 3 | 3 | 4 | 3 | 3 | 3 | 3 | with changes |
| 39802306 | 3 | 4 | 4 | 3 | 3 | 3 | 3 | with changes |
| 36763356 | 3 | 4 | 3 | 3 | 3 | 3 | 3 | with changes |
| 37538540 | 3 | 4 | 4 | 3 | 3 | 3 | 3 | with changes |

"Question" rose from a median of 2 in three reviews of batch 7 to 3 in all five. Points raised on at least two reviews:

1. Replies are too long, and maps, tables, source lists and strings come again when little has changed (5 reviews, 9 of 15
   reviewers).
2. Losses of test records are given on a part of the test set without saying which part and why (3 reviews).
3. Step 6 certifies a question with a part "not decided" that screeners need, without asking the member whose role fits
   to choose among drafted options (3 reviews).
4. Step 3 asks one short question per reply, also when the team has said that its protocol is silent (2 reviews).

Points for the builder, logged: an open detail of the certified question made one limit wider (36763356: children and setting joined with OR, twice the
records of string A, same reports); the trial filter was set from the objective while the question said "study designs: not decided" (37538540); the
team's own short name of the condition was removed as a term (31834890). The counting script misses reasons that are not written with "because".
