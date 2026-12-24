# eval-c16 (24 December 2026)

## What the four runs of eval-c15 showed

The four reviews of eval-c14 were run again on eval-c15. All four ended with a protocol that the simulated team certified, the quiz was passed at the first try, and no text of a registered record reached a run (one hit of the check was a phrase in a PubMed record, first said by the tool).

| | 39513185 | 36763356 | 38152414 | 40040862 | All four |
|---|---|---|---|---|---|
| Included reports found (of those the review's own search finds) | 16 of 17 | 11 of 11 | 9 of 10 | 11 of 11 | 47 of 49 (eval-c14: 46; epoch 2: 47) |
| Records, against the review's own search | 0.81x | 16.13x | 4.15x | 1.62x | |
| Open points that are choices of method (by code) | 2 | 0 | 2 | 1 | 5 (eval-c14: 19) |
| References without authors | 0 of 12 | 0 of 13 | 0 of 13 | 0 of 13 | 0 (eval-c14: 16 of 41) |
| Protocol score, 1 to 5, mean of 12 fields | 2.83 | 3.33 | 3.25 | 3.58 | 3.25 (eval-c14: 2.77) |

**The rule of eval-c15.md.** M1 and M2 were to be kept if the number of open choices of method fell and the mean score rose. Both happened, so they are kept. No protocol reached the aim of 4.

Score by field, eval-c14 then eval-c15 (mean of four): design 3.5, 3.25; population 3.0, 3.5; intervention 3.0, 3.0; comparator 3.5, 4.0; main outcomes 2.75, 3.5; additional outcomes 1.75, 2.0; effect measures 1.75, 3.0; searches 3.0, 3.0; data extraction 3.25, 3.5; risk of bias 3.0, 3.75; synthesis 2.75, 3.25; subgroups 2.0, 3.25.

**What still costs score.** Two protocols wrote nothing under additional outcomes. Effect measures came without confidence intervals or not for every aim. Subgroups had no categories and no test. Piloting of the form, contact with authors and the end of disagreements in the risk-of-bias assessment were missing. Criteria lacked explicit exclusions and working definitions. The other databases and the peer review of the search were written as open points, although they are plans. In two runs STIR-L4 gave a method without a reason ("my suggestion, no source was retrieved"); the team rejected it, as its instructions say, and STIR-L4 then wrote "not decided" or handed a number to a member.

**The prompt and the rating form are no longer independent.** From eval-c15 on, the prompt is improved with the scores on this form in view. A higher score in later batches therefore shows in part that the prompt asks for what the form counts. The form, the words given to the raters, the scale and the rater model do not change.

## Changes of eval-c16

Prompt (Steps 10 and 11 only; 16,010 words before, 16,849 after). A first draft of eight edits was read by three challengers (consistency with the rest of the prompt, the team's reaction, the evidence in the four runs) before any run, and the rewritten list was read once more by two readers (contradictions and loops; a dry walk through two stored runs), who asked for one more change; the list below is the result. The first draft and their findings are kept with the run files.

| | Seen in | Change |
|---|---|---|
| N1 | 2 of 4 | 11c also says how the form is piloted and how missing data are sought from the authors. |
| N2 | 2 of 4 | 13 gives the additional outcomes under a label of their own. STIR-L4 recommends as additional the outcomes within the question that the objective does not name; "Additional outcomes: none" only when there is none or a member declines them. |
| N3 | 2 of 4 | 14 also says how disagreements between assessors end. |
| N4 | 3 of 4 | 15b gives the effect measure with its confidence interval for each aim and each kind of outcome, and how the data are handled before they are combined. |
| N5 | 3 of 4 | 15c gives each subgroup its reason, its categories or cut-offs and the test for a difference. |
| N6 | 4 of 4 | With item 8: each criterion says what is left out (taken over from the accepted rules of the question, which had been lost on the way to the protocol in three runs), and each key term has a working definition within the team's words. The question is not reopened and the search is not rebuilt for this. |
| N7 | 2 of 4 | A rule states its own condition; nothing is left for a member to set, find or judge later. The reason of a recommendation says why the choice fits this review; the source supports it. Without a source the recommendation stays as the AI's suggestion, marked "no source retrieved", and nothing is said from memory about guidance. After a rejection: the reason is given, or the part is redrafted in the member's words, or one other choice is recommended, once; then the exchange ends. |
| N8 | 4 of 4 | Step 11: planned work that nobody has done yet (the search of each other source, the peer review of the search, the piloting of the form) is written as a plan by role and stage, not as a GAP. |
| N9 | 3 of 4 | Step 10: the line to certify holds every part of the table in full, so that the protocol adds no method that a member has not accepted. |
| N10 | 4 of 4 | Step 11: for a search that was run, the date and the full string; a source not yet searched is named and written as planned. |
| N11 | 1 of 4 | Step 11: a source that could not be retrieved is not a GAP and is not passed to a member to find. |
| N12 | 3 of 4 | Step 11: a choice, a detail or a plan that no certified decision holds is put to the member who certified that part before the complete protocol is shown. A sentence that a reviewer calls "not certified" is not taken out; that member is asked to judge it. (In three runs the lead reviewer refused such sentences and STIR-L4 removed them, with their reasons and sources.) |

Code:

| | Change |
|---|---|
| H1 | run_full.py, read_rules(): the words "of rule 1" inside a rule were read as the start of a new rule, so that a rule marked [recommended] whose text ends this way would have reached the builder. No stored run was affected (143 certified questions read again: the text given to the builder is the same in all; one false flag goes). |
| H2 | rate_protocols.py: the label "GAP" inside a sentence ("(GAP, Jo Park)") stopped the rating of one protocol as a word that tells the arm. It is now read as "open", like "GAP:" at the start of a line. The form and the words for the raters are unchanged. |

Not changed: the search builder, the PubMed tool, the instructions of the simulated team, the quiz.

## Size of the search: what the analysis of epoch 2 found

Three analysts and a challenger went through the 26 reviews of epoch 2 that are over 1.5 times the size of the review's own search (38 to 40 PubMed counts each, no model run).

- The builder's own string is at 1.54x (typical); the certified string is at 1.94x. The difference is made in the conversation: the team takes limits out, or declines them, because its protocol applies those criteria at screening.
- 17 of the 47 yardsticks are weak (the review's own search has under 500 records, finds under 60% of its own included reports, or its reported and re-run counts differ more than twofold). On the 30 sound ones the certified search is at 1.22x, with 12 over 1.5x.
- One builder rule survived the challenge: a word that is protected only because it is one of the team's own words is tested for removal when it brings at least 10% of the records. Replayed on the stored builds it changes ten reviews and loses 0 of 258 included reports; the typical size falls from 1.94x to about 1.72x.
- Rules that let more limits pass did not survive: the team declined exactly these limits, and the limits that pass the four tests today already cost included reports (outcome limits 103 of 686, design and population limits 7 of 160) while losing about 1% of the test records.

**The author's decision (24 December 2026).** Size is reported twice from now on: on all reviews and on the reviews with a sound yardstick. A yardstick is weak when the review's own search is outside the gate, has under 500 records, finds under 60% of its own indexed included reports, or when its reported and re-run counts differ more than twofold (18 of the 48 training reviews with a ratio; docs/yardstick_flags.json). The rule was set on the figures of epoch 2, after they were known. It is applied unchanged to every arm and every epoch, and to the validation and test reviews only after the version is frozen. The figure on all reviews is never dropped.

The term rule is built and tested offline while the first batch runs; it enters with the next version if the offline test holds. The outcome limits are examined in the same way, for coverage.

## How the changes are judged

The first batch of five (39720609, 29183961, 33591983, 34752479, 40212046) runs on eval-c16. Reported for each: included reports found and size against epoch 2 on the same review, open choices of method by code, and the score by field. N1 to N12 are kept if the mean score of the batch is above 3.25 and the open choices of method per protocol do not rise above 1.25; a field that N1 to N6 name and that still scores under 3 in three of the five is looked at again. Epoch 3 is development on training reviews; its figures are no evidence that STIR-L4 works.
