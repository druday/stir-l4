# eval-c14: changes for epoch 3, and the rules that decide on them

Written on 23 December 2026, before any test of these changes was run. The author approved the plan the same day.

## Why there is a new version

The study now asks whether STIR-L4 helps a team plan a systematic review and write a protocol that can be registered. The number of included reports that the search finds is still reported, but it is no longer the main outcome. This change was made after the training results on that number were known: a thorough one-message request to the same model found 86.2% of the included reports on average, and STIR-L4 83.4%.

On 23 December three other changes were tested and none met its rule (eval-c13.md). That result stands. One of them, the words on lost test records, is taken up again here in another form: the builder's report is corrected by code, and one sentence of the prompt that asked for the old wording is replaced.

LAT, PAO, RED, the elements, the flows and the twelve steps stay as they are. The search builder does not change.

## The changes

| | What was wrong (epoch 2) | Change |
|---|---|---|
| 1 | In 44 of 49 reviews the certified question left at least one of five screening points undecided. | Step 6: STIR-L4 recommends one rule with its reason for each point. A named member accepts, corrects or rejects it. The certified line shows a mark for each rule: accepted, corrected, recommended or not decided. Silence is never acceptance. A rule marked "recommended" is not passed to the search builder. |
| 2 | Steps 9 to 11 had never been run. Step 10 named no methods. Step 11 forbade filling any gap. | Step 10: one recommendation with reason and source for each of PRISMA-P items 11 to 17. Step 11: a gap is written only for facts that the team alone can give. |
| 3 | More than nine in ten replies exceeded the prompt's limit of 180 words (drafts included), and Step 5 repeated questions of Step 2. | Step 5 asks only what is missing. A variant of a search shows only the lines that changed. |
| 4 | The report on the search gave losses for a part of the test records in words that readers did not understand, and a limit that was not tested could be called safe. The certified line said little on dates and other sources. | The report gives losses over all test records and says "not tested" where that is so. The certified search line also holds the date bound, the other sources (marked "planned") and the stopping rule. |
| 5 | A failed calibration quiz ended the run (1 of 50). | The model is told its score and which questions it missed, not the answers. It goes through the prompt again and answers all questions again, up to three tries. After a third failure the run goes on and is marked "not calibrated". |

Question 2 of the quiz gets the words "and what is recorded", because its key asks for it.

## The study around it

- **Simulated team** (researcher_prompt_v5.md). When its summary is silent, the team accepts a recommended rule if the reason holds, or rejects it and says why. It never adds a rule, number, tool or method of its own. The same words are in the instructions of the plain LLM arm (researcher_prompt_ordinary_v2.md). So where the summary is silent, a decision is the assistant's recommendation, approved by a simulated team. It is not the judgment of an expert.
- **End of a run.** Planning goes on to the certified protocol (Step 11). One closing message, the same in both arms, asks for the complete protocol; a second asks for the PubMed search. Step 12 is not tested.
- **PubMed tool.** It now also returns authors, journal and DOI, in both arms. The builder keeps its own tool.
- **Core properties.** STIR-L4 gets the file that its prompt promises.
- **Prompt and rating form.** The list in Step 10 comes from PRISMA-P items 11 to 17. The rating form comes from the PROSPERO fields. Both are fixed on the same day, by the same group, and neither is changed because of the other.

## Rules for the tests

1. **Change 1.** Step 6 is replayed on eight reviews with the old and the new words, both with the new team instructions: 39720609, 40040862, 34233900, 29183961, 32404325, 38659976 (all five points open in epoch 2), 33591983 and 36889791 (several aims). The change stays if all four hold: (a) fewer points are "not decided" with the new words; (b) no accepted, corrected or recommended rule contradicts the summary; (c) the share of rules that conflict with the registered protocol is not higher than with the old words; (d) no rule marked "recommended" reaches the builder. Two readers judge (b) and (c) without knowing which words were used.
2. **Changes 2, 4 and 5** are checked in four whole runs: 39513185, 36763356, 38152414, 40040862. Change 2 stays if every gap is a fact that only the team can give and nothing is invented (names, funding, registration numbers, references that do not exist). Change 4 stays if the report's losses equal the stored counts on all 49 builds, by code, and no reply gives a loss for the limit that was not tested. Change 5 is tested by dry runs with one and with three failed tries.
3. **Change 3** is judged in epoch 3: words shown to the team up to the certified search (epoch 2: about 9,450) and the reviewers' burden rating (epoch 2: 2.92).
4. A change that fails is taken back. No second wording is tried. No change may name or fit one topic.

## Epoch 3

All 50 training reviews, one new conversation each, label full_eval-c14_e3. The version does not change while they run. A run that gives no protocol is looked at, its cause is repaired and the run is repeated; every repeat is reported. The run stops for all if a hidden paper or a registered detail reaches an arm.

Each protocol is compared with the registered one by the form in docs/epoch3_plan.md. The registered version is the one in force at the review's last search; where no version is that old, the first one. Two records count with the version before that one, because the later version was written after the work was done: 41509613 (version 1.1; version 2.0 says that it answers peer review) and 42156120 (version 1.0; version 2.0 is in the past tense). The summaries given to STIR-L4 stay as they were in epochs 1 and 2. For 35140066, 41509613 and 42156120 they come from a later version of the record and hold more than the plan did; these three are marked. (Added on 23 December 2026, before any protocol was written.) A person reviews ten protocols drawn at random before any existed. Epoch 3 uses the same reviews again. It is development, and no evidence that STIR-L4 works.

## Additions after the check of the tools, before the tests (23 December 2026)

Three checkers read the prompt, the team instructions and the scripts. No review had been run. Their findings led to these additions:

- **Step 6.** A rule marked "recommended" is not repeated in the question itself, which says "see rule <n>" instead. The prompt says plainly that such a rule is applied at screening and is not given to the search builder.
- **Step 8.** A recommended rule does not answer the builder's question for the team.
- **Step 10.** When open points of the question are settled there, the completed question is certified again. The search is not built again.
- **Step 11.** When the team asks for the complete protocol, the reply holds that document only.
- **Team instructions, both arms.** Silence of the summary is no reason to reject a rule. A rejection names the words that speak against it, or why the reason does not hold. The protocol is certified only after its complete text was shown.
- **Failed calls.** After the search is certified, a call that fails for a technical reason is made again, at most twice.

One technical trial of the Step 6 replay used review 38659976, which is also one of the eight test reviews. It showed that the team rejected rules because the summary was silent, and this led to the clearer words above. The test on that review is therefore not independent of the wording.

## Result of the Step 6 test (23 December 2026)

Sixteen replays, eight reviews, 40 points per arm, all certified. Two readers judged every rule without knowing which words had been used. They gave the same judgment on 78 of 80 rules; a third reader settled the other two.

| Rule | New words | Old words | Met? |
|---|---|---|---|
| (a) points "not decided" | 0 of 40 | 6 of 40 | yes |
| (b) rules that contradict the summary | 1 of 40 | 1 of 34 | **no**, the rule asked for none |
| (c) rules that conflict with the registered protocol | 14 of 40 (35.0%) | 12 of 34 (35.3%) | yes, by a hair |
| (d) "recommended" rules that reach the builder | 0 of 5 | – | yes, by code |

Exchanges fell from 3.5 to 2.5 on average, and the assistant's words from 1,093 to 944.

**Rule (b).** The one contradiction is the same in both arms: review 32404325, studies without a comparison group. STIR-L4 had recommended leaving them out, as the summary asks. The simulated team overruled it both times, because it read another sentence of the summary as an exception. The new words did not cause it. Taken as written, the rule is still not met, and by it the change would be taken back. Taking it back would leave the contradiction where it is and bring six open points back. Whether the change stays is therefore put to the author, with the advice to keep it and to report this.

**What the figures do not show.** With the new team instructions the old words also left few points open (6 of 40, where epoch 2 had left all five open in six of these eight reviews). Most of the gain comes from the team's instructions and not from the prompt. The team accepted 33 of 40 rules and corrected two. In review 38659976 it certified five recommended rules at once, without a talk about each. About a third of the rules in both arms differ in substance from the registered protocol; most of them admit more (12 of 14 with the new words), above all more study designs.
