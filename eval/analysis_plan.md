# Statistical analysis plan for the STIR-L4 evaluation

Sixth version, 24 December 2026 (evening, Houston). **Section 13 governs from here on.** It was written after the results of the first validation comparison were known. Sections 1 to 12 are the fifth version, unchanged, and describe that comparison; the fifth version is also kept as a file of its own (`analysis_plan_v5_comparison.md`).

Fifth version, 24 December 2026, written after the freeze and before the first validation run. Rules on scoring were added later on the same day, after the validation runs had begun and before any validation protocol was scored. Until then the assistant that runs the study had read only the passages that the check for registered text had found. The rules are listed in section 12.

**What changed.** The fourth version judged searches: did they find the reports that the reviews included? On 23 December 2026 the investigator decided that the result to judge is a protocol that a team can register. The main outcome, the comparison and the reading below follow from that. The rules of the fourth version for searches stay in force as rules for a second outcome (`analysis_plan_v4_searches.md`, sections 2, 3, 6 and 7). The change was made after training results on searches were known: a thorough one-message request to the plain model had found 86.2% of the included reports and STIR-L4 83.4%.

## 1. Question

Does STIR-L4 help a team write a better protocol for a systematic review than the same language model without it?

## 2. What is compared

- **`stirl4`:** the frozen version eval-c20 (prompt and search builder, configuration 15), Steps 1 to 11, with a simulated team.
- **`plain`:** the same main model, Claude Sonnet 5.5, without STIR-L4. It gets the same summary, PubMed tool, date limit and simulated team, and is asked as a person would ask: help us plan the review; at the end we need a protocol that we can register. Up to 35 exchanges.

Both get the same closing message for the final protocol, and then the same one for the search string. Two steps of the STIR-L4 search builder use Claude Opus 5.5; the plain request has no such step. The result is a result of the whole process and not at equal effort. Effort is reported.

**Reviews.** 20 validation and 30 test reviews from the random queue, all with a PROSPERO record. Each is run twice in each arm. Test reviews stay closed until validation is finished and the investigator has seen it.

## 3. Main outcome

The **quality score**: 1 (very poor) to 5 (ready to register as it is), mean over 12 fields of the PROSPERO form (design, population, intervention, comparator, main outcomes, additional outcomes, measures of effect, searches, data extraction, risk of bias, synthesis, subgroups).

- Code takes every sign of the arm out of the protocol. A sorter places the text word for word under the 12 headings. Two readers score each field beside the text that the authors of the review registered; a third settles. All are Claude Sonnet 5.5. They are not told what wrote the protocol. This is the form used in training, unchanged.
- The registered text is the version in force at the last search of the review. It is a comparison and not the right answer.
- The two runs of a review are averaged. Every review counts the same.

**Always beside it**

1. The mean of the two readers, without the settler.
2. The same score **without the registered text beside it**. The readers reward text that comes near the registered one, so a gain only beside the registered text would say less.
3. Whether the decisions of the protocol **fit together**: ten questions answered yes, partly, no or does not apply, with quotations. The answers are given for each question. A mean over the questions that apply (yes 1, partly 0.5, no 0) is given beside them.
4. Counts of invented facts, contradictions and open points of method. Each contradiction and invented fact counted by the first reading (Claude Sonnet 5.5) is read a second time by Claude Opus 5.5, which is not told the arm. It counts only when both readings agree. The number of the first reading alone is given beside it. No person has checked these entries; a random sample of 20 is kept for a person. Invented facts are given beside the number of facts looked up. The section of STIR-L4 on what planning found is not rated, but its facts are looked up and count; the number without this section is given too. The 22 open points are points that STIR-L4 is told to settle and the plain request is not.

The measures are not added together. The form for 3 and 4 is fixed and pushed to the public repository before any validation protocol is scored. Until then only code that checks whether a run ended properly reads the validation runs.

## 4. Second outcome: the search

Share of the included reports in PubMed that the final search finds; the same among the reports that the review's own search finds; and size, records divided by those of the own search. Size is given for all reviews whose own search gives a usable number, and for those with a sound yardstick (rule in `yardstick_flags.json`, applied unchanged). The limit of 500 records in that rule is applied to the number that size is divided by: the reported one, or else that of the search run again. The aim of the investigator is a size within 1.5 times. It was not met in training and is reported as it falls out.

## 5. Figures

Difference `stirl4` minus `plain` within each review, then the mean over reviews, with a 95% bootstrap interval (100,000 draws of whole reviews, percentiles moved outwards for small numbers, seed 20261223) and the t interval as a check. Reviews better, equal and worse. Scores by field. A two-sided exact sign-flip test for the main outcome in the test set only. All other figures are descriptive.

**Expected precision.** Two runs of one training review on different versions differ by a standard deviation of about 0.34. In validation, the spread between two runs is the root mean square of their differences, by arm. The difference between arms is assumed to have one of 0.4. Then the interval reaches about 0.19 to each side with 20 reviews and 0.15 with 30, and 30 test reviews show a true difference of about 0.2 in 8 of 10 studies. No plain protocol of a real review has been scored, so this is a guess, and it is worked out again from validation.

## 6. Reading the result (test set only)

- **Gain:** the interval lies above zero. **Loss:** it lies below zero.
- **Level:** it includes zero and lies wholly between -0.25 and +0.25, with these two limits themselves excluded. A quarter of a point is three of the 12 fields by one point.
- **Open:** any other interval.

Only a gain supports STIR-L4. A gain is claimed only when both scores, beside the registered text and without it, read as a gain. Otherwise the conclusion gives both readings and claims no gain. The number of reviews with a score of 4 or more is reported for both arms; in training the aim of 4 was not reached.

Validation gets no reading and is not joined with the test set. It shows whether the runs work, and it gives the spread. Nothing in STIR-L4 is changed because of it.

## 7. Runs that fail

- **Technical stop** (process, network, PubMed, usage limit): started again, up to three times, in both arms alike. A run that stops a fourth time has no score, and the other run of the review stands alone. If no run of an arm ends, the review is named and left out in both arms. A run of STIR-L4 whose search builder failed, or whose builder report was refused, is a technical stop. Each such run is named with its arm and with what was done. Plain has no such step.
- **No protocol at the end:** score 1 in all 12 fields, 'no' to all ten questions on fit, and no counts of faults; the number of such runs is given beside the counts. **No usable search:** nothing found, no size. The two are judged separately: a run without a protocol keeps its search, and a run without a search keeps its protocol score.
- **A run with a flag** (quiz failed three times, protocol not certified, protocol after the last exchange) counts. The first two flags exist for STIR-L4 only. The main figure is also given without such runs. A run without a protocol is not such a run and stays in.
- **Invalid, repeated after the cause is removed:** the registered protocol or the published review reached a run, STIR-L4 is named in a plain run, or a model other than those of the study answered. Code finds passages of the registered text; the AI assistant that runs the study reads each one before the rating and writes the decision down. The list is kept for a person to check.
- **A rating that a model refuses:** repeated once. If it is refused again, or has no valid form twice, the review is named and left out of this score in both arms. The other score is not changed. A refused part of the check of fit, or a refused second reading, is treated in the same way.

## 8. Checks of the main result

Each review left out in turn; the median difference; without flagged runs; without reviews whose protocol paper or preprint was public before the model's training cutoff. The list of these reviews is fixed and pushed before the first test run; an empty list means that none was found. For the test set, two people who did not work on STIR-L4 are to rate one run per review and arm without seeing the AI score. Their agreement with the AI score is reported: the share of fields with the same score, the share within one point, the mean difference between the people and the AI, and the difference between the arms by the people's scores. The first two are also given for the two people with each other. They are not yet named.

## 9. What the result can and cannot show

- The team is simulated. It knows only the summary, adds no aim or method of its own, and accepts nearly every proposal with a reason. The result holds for this set-up and not for real teams. It also limits how near any protocol here can come to the registered one, in both arms.
- The raters are the same model that writes.
- The models may know the registrations or the published reviews. Code looks for copied passages; memory cannot be ruled out.
- Step 12 is not tested. The public release 1.0 has no search builder; the version tested is named everywhere.

## 10. Tried and not taken

A second set of agents that writes the methods again before the team sees the protocol (three drafters, a reviewer, an adjudicator) was built on 24 December 2026 at the investigator's request. In stored conversations of ten training reviews its last version changed the readers' mean by +0.03 (95% interval -0.12 to +0.17), and by -0.02 on the five kept to confirm it. The rule written before that test asked for a gain there, so it is not part of the frozen version.

## 11. What is fixed, and when

- This plan, the version, the scripts and the list of the 20 reviews are in the public repository, branch `evaluation`, before the first validation run. The date of the push is the public record.
- After that only faults that stop a run or a script are repaired. Each repair is reported with the checksum of the script before and after, and the runs made with the repaired script are listed for both arms. The scripts that score and analyse the protocols were finished while the validation runs were under way. They are pushed with the form for section 3 before any validation protocol is scored.
- Before the first test run the plan is registered at a registry with a date that the authors cannot change. Changes after validation are listed there.

## 12. Rules added on 24 December 2026, before any validation protocol was scored

The scoring and analysis scripts were finished while the validation runs were under way. Building them showed places where this plan did not say enough. The main outcome, the comparison, the reviews and the limits for the reading are unchanged.

- **Section 3, fit:** the ten questions have a fourth answer, does not apply. They are reported one by one, with a mean beside them.
- **Section 3, counts:** a second model (Claude Opus 5.5) reads each counted contradiction and invented fact, and both must agree. In training the first count of contradictions was right in about half of the cases.
- **Section 3, open points:** the list is made of points that STIR-L4 is told to settle, so this count favours it. This is said beside the figure.
- **Section 4:** what size is divided by when the review's own search cannot be reproduced.
- **Section 5:** how the spread between two runs is worked out.
- **Section 6:** an interval that ends exactly at a limit is open; a gain needs both scores.
- **Section 7:** a run that stops a fourth time; a failed search builder; a run without a protocol; flags; who reads the passages of registered text; a refused rating.
- **Section 8:** when the list of public protocol papers is fixed; which figures of agreement are given.
- **Section 11:** when the scoring scripts were made public.

What was repaired during the runs stands in `validation_log.md`.

## 13. Change after the first validation comparison (sixth version)

**What was known.** The 80 runs of section 2 had ended, both quality scores had been worked out, and the investigator had seen them. The change below was made with these results known; they are reported in full with the study. The check of fit was not finished.

**What the investigator decided.**

- The plain arm, as it was set up, is not a suitable comparison: a simulated review team goes on answering it, which is not how a person asks a language model for a protocol. It is not run again in this form.
- Nothing is deleted. The first comparison is reported as it was planned and run, with its results, and with the fact that the design was changed after they were seen.
- STIR-L4 is not changed. The frozen version stays eval-c20, prompt and search builder.
- Validation goes on with STIR-L4 alone: **one further run of eval-c20 on each of the 20 validation reviews** (run 3), with the same scripts, models, simulated team and date limits as runs 1 and 2.
- The investigator then reviews the AI scores of these protocols.
- How the 30 test reviews are used, and what STIR-L4 is compared with there, is decided afterwards, and is written here before the first test run. Test reviews stay closed until then.

**Rules for run 3, fixed before it starts.**

- Scoring as in section 3: the same 12 fields, cleaning, readers, settler and scale, beside the registered text and without it. Searches as in section 4. Failed runs as in section 7.
- Run 3 is the run that the investigator reviews, whatever its scores are. It replaces neither run 1 nor run 2. The scores of all three runs are reported, and so is the spread between them.
- The reviewer sees the protocol, the registered text and the AI score with its reasons, and keeps or changes the score of each field. The AI score is seen first, so agreement may come out too high; this is said beside the figure. The reviewer is the developer of STIR-L4 and is not blind to it.
- Reported: how many of the 240 field scores were changed, by how much and in which direction; the mean score by the AI and by the reviewer; the share of fields within one point. Fields that were not reviewed are counted as not reviewed.
- This describes STIR-L4. Without a comparison it cannot show that STIR-L4 helps.
