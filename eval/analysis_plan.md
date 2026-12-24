# Statistical analysis plan for the STIR-L4 evaluation

Fifth version, 24 December 2026, written after the freeze and before the first validation run.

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
3. Whether the decisions of the protocol **fit together**: ten questions answered yes, partly or no, with quotations.
4. Counts of invented facts, contradictions and open points of method.

The measures are not added together. The form for 3 and 4 is fixed and pushed to the public repository before any validation protocol is scored. Until then only code that checks whether a run ended properly reads the validation runs.

## 4. Second outcome: the search

Share of the included reports in PubMed that the final search finds; the same among the reports that the review's own search finds; and size, records divided by those of the own search. Size is given for all reviews and for those with a sound yardstick (rule in `yardstick_flags.json`, applied unchanged). The aim of the investigator is a size within 1.5 times. It was not met in training and is reported as it falls out.

## 5. Figures

Difference `stirl4` minus `plain` within each review, then the mean over reviews, with a 95% bootstrap interval (100,000 draws of whole reviews, percentiles moved outwards for small numbers, seed 20261223) and the t interval as a check. Reviews better, equal and worse. Scores by field. A two-sided exact sign-flip test for the main outcome in the test set only. All other figures are descriptive.

**Expected precision.** Two runs of one training review on different versions differ by a standard deviation of about 0.34. The difference between arms is assumed to have one of 0.4. Then the interval reaches about 0.19 to each side with 20 reviews and 0.15 with 30, and 30 test reviews show a true difference of about 0.2 in 8 of 10 studies. No plain protocol of a real review has been scored, so this is a guess, and it is worked out again from validation.

## 6. Reading the result (test set only)

- **Gain:** the interval lies above zero. **Loss:** it lies below zero.
- **Level:** it includes zero and lies wholly between -0.25 and +0.25. A quarter of a point is three of the 12 fields by one point.
- **Open:** any other interval.

Only a gain supports STIR-L4. When the score without the registered text gives another reading, the conclusion says so and does not claim a gain. The number of reviews with a score of 4 or more is reported for both arms; in training the aim of 4 was not reached.

Validation gets no reading and is not joined with the test set. It shows whether the runs work, and it gives the spread. Nothing in STIR-L4 is changed because of it.

## 7. Runs that fail

- **Technical stop** (process, network, PubMed, usage limit): started again, up to three times, in both arms alike.
- **No protocol at the end:** score 1 in all 12 fields. **No usable search:** nothing found, no size.
- **A run with a flag** (quiz failed three times, protocol not certified, protocol after the last exchange) counts. The main figure is also given without such runs.
- **Invalid, repeated after the cause is removed:** the registered protocol or the published review reached a run, STIR-L4 is named in a plain run, or a model other than those of the study answered.
- **A rating that a model refuses:** repeated once. If it is refused again, the field is named and left out in both arms.

## 8. Checks of the main result

Each review left out in turn; the median difference; without flagged runs; without reviews whose protocol paper or preprint was public before the model's training cutoff. For the test set, two people who did not work on STIR-L4 are to rate one run per review and arm without seeing the AI score. Their agreement with the AI score is reported. They are not yet named.

## 9. What the result can and cannot show

- The team is simulated. It knows only the summary, adds no aim or method of its own, and accepts nearly every proposal with a reason. The result holds for this set-up and not for real teams. It also limits how near any protocol here can come to the registered one, in both arms.
- The raters are the same model that writes.
- The models may know the registrations or the published reviews. Code looks for copied passages; memory cannot be ruled out.
- Step 12 is not tested. The public release 1.0 has no search builder; the version tested is named everywhere.

## 10. Tried and not taken

A second set of agents that writes the methods again before the team sees the protocol (three drafters, a reviewer, an adjudicator) was built on 24 December 2026 at the investigator's request. In stored conversations of ten training reviews its last version changed the readers' mean by +0.03 (95% interval -0.12 to +0.17), and by -0.02 on the five kept to confirm it. The rule written before that test asked for a gain there, so it is not part of the frozen version.

## 11. What is fixed, and when

- This plan, the version, the scripts and the list of the 20 reviews are in the public repository, branch `evaluation`, before the first validation run. The date of the push is the public record.
- After that only faults that stop a run or a script are repaired. Each repair is reported.
- Before the first test run the plan is registered at a registry with a date that the authors cannot change. Changes after validation are listed there.
