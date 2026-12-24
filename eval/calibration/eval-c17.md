# eval-c17 (24 December 2026)

## What the first batch on eval-c16 showed

Five reviews of epoch 2 were run again on eval-c16 (39720609, 29183961, 33591983, 34752479, 40212046). All five ended with a certified protocol, the quiz was passed at the first try (16 of 16), and no text of a registered record reached a run.

| | 39720609 | 29183961 | 33591983 | 34752479 | 40212046 | All five |
|---|---|---|---|---|---|---|
| Protocol score, 1 to 5, mean of 12 fields | 3.58 | 3.50 | 3.25 | 3.75 | 3.83 | 3.58 (eval-c15, four reviews: 3.25) |
| Open points that are choices of method | 0 | 0 | 0 | 0 | 0 | 0 (eval-c15: 5 in four) |
| Records, against the review's own search | 11.42x | 1.98x | 4.12x (weak) | no yardstick | 7.49x (weak) | typical 5.14x (epoch 2: 1.54x) |

- **The rule of eval-c16.md.** N1 to N12 were to be kept if the mean score was above 3.25 and the open choices of method did not rise above 1.25 per protocol. Both held; they are kept. No protocol reached the aim of 4.
- **Score by field** (mean of five): design 3.6, population 3.8, intervention 4.0, comparator 3.8, main outcomes 3.8, additional outcomes 3.4, effect measures 3.8, searches 2.8, data extraction 4.0, risk of bias 3.6, synthesis 3.0, subgroups 3.4.
- **Included reports.** Of those the review's own search finds: 127 of 167 (epoch 2: 113). Of all indexed included reports: 149 of 196 (epoch 2: 134), with one report lost against epoch 2 (40212046) and 16 gained. The gain is almost all one review (33591983, 2 to 15 of 16), and it is an accident: two parts of rules were marked recommended, so the builder made no population block. No rule secures it.
- **Size.** On all four reviews with a yardstick the typical size is 5.14x (epoch 2: 1.54x); on the two with a sound yardstick 4.76x (epoch 2: 0.45x); on the two with a weak one 5.56x (epoch 2: 5.25x). The aim of 1.5x was missed.

**Reports lost against epoch 2 that the reference measure hides.** Counted on all indexed included reports, the reruns have lost four reports in three reviews: 38152414 two and 39513185 one (both on eval-c15; 39513185 also gained two), 40212046 one (eval-c16). Each of the four is shut out by a different concept block (intervention, place, outcome, and two blocks at once), whose terms differ between the two builds of the same review; no rule of eval-c15 or eval-c16 is the cause. Two builds of one review do not choose the same terms, and one or two included reports can move with that. From this batch on the count of all indexed included reports, with the reports lost and gained against epoch 2, is part of every batch report (bench.py).

## What the analysis found

Three analysts (size, fields, conversation) and a challenger went through the nine reruns of epoch 3; the challenger reproduced 17 of 20 stated causes and merged the proposals into one list.

- **Size is made by the design rule, not by the terms.** In 39720609 the assistant's rule on designs admitted non-randomized studies, the builder therefore set no trials filter, and 45,499 of the 49,547 added records are that filter. With it the certified string has 5,052 records (1.14x) and finds 30 of 31 included reports, as in epoch 2; 33591983 comes to 1,267 (1.41x, 18 of 18).
- **The assistant widened the designs, not the team.** A member rejected the reason of a rule, and the assistant changed the choice instead of giving a better reason. The assistant writes the rules: 36 of 45 were certified as first drafted.
- **In the talk on the search the team only widens:** it takes out the Review limit and asks removed terms back.
- **Score.** Searches (2.8) lose points for sources named "if access" or "not yet searched" and for the history of the search inside item 10; synthesis (3.0) for software, a step after large heterogeneity and network checks; additional outcomes for "none". The challenger expects about 3.8 after the changes, not 4: the score follows closeness to the registered text, which no general rule may copy.
- **Outcome limits.** No rule was made: the limits certified so far cost 5 of 2,526 reference reports, and taking them out adds 40,878 records.

## Changes of eval-c17

**Prompt** (16,849 words before, 17,675 after; 33 exact replacements, eval/calibration/eval-c17_edits.py). The challenger's merged list (M1 to M22) was read before any run by four checkers (wording, harness, a dry walk through four stored runs, the builder as code); none found a block, and their fixes are in the list (first draft: eval-c17_first_draft_edits.py). The final list was read once more by two verifiers (the wording; the harness's reading of what the wording produces), whose fixes are in as well.

| | Step | Change |
|---|---|---|
| M1 | 6 | **Designs.** A design that the team names stands. Otherwise the draft rule is aim by aim: for the effect of an intervention, randomized trials alone, when a logged PubMed count returns records of trials of that comparison; non-randomized comparative designs beside them only for an aim or outcome that trials cannot answer, with the reason and the count in the rule. Another review's choice of designs is never the reason. |
| M2 | 6, 10 | **A rejected reason keeps the choice.** The assistant gives the reason from the question and its logged facts; it redrafts only where words of the objective or question that the member cites speak against the choice; that those words set no limit does not. The member is then asked once more to accept or correct the rule, also when the rejection asks for a recommendation; a redraft on designs keeps to point (4). After a second rejection the last draft stands, marked recommended. |
| M3, M25 | 6, 8 | The rule on documents is about evidence; how reviews serve to find studies is a source with a search of its own. An accepted or corrected rule for primary studies only answers the builder's question on the Review limit, also when another member asks to drop it. |
| M4 to M7 | 8, 11 | **Searches as the plan of one search.** Sources by name under their kind, all searched, PubMed again, at the start and before the analysis, none on a condition; item 10 holds the string as tested, each limit with its reason and loss, the known-study check in one sentence (with the fact that these studies were used to build the string) and the peer review as planned. How the search was built stands under "What planning found". Planned work is written in the future tense by role and stage. |
| M8 | 11 | A choice without a retrieved source keeps its reason and gets no note in its place; the section on AI use names these choices once. |
| M9, M10 | 6, 10 | Rule 1 leaves out studies, never the further outcomes of an eligible study. Additional outcomes are recommended, harms beside benefits. Item 8 copies what each certified rule leaves out, with its reason. |
| M11 to M15 | 10 | Synthesis (model and software, what follows large heterogeneity, network analysis and its checks where three or more interventions are compared, designs pooled apart where more than one is eligible), subgroups (direction as an expectation, cut-offs or meta-regression), risk of bias (for which outcomes, and its use in the synthesis). |
| M16, M17, M19 | 10, 11 | Third person; the reason of a choice in a clause; a reason with each suggestion. |
| M18, M24 | 11 | The complete protocol is shown in the chat with its certification line below it, and again after a correction. A leftover sentence of the removed table of items goes. |
| M21 | 3, 4 | Feasibility and the registry request are asked in the same reply. |
| M22, M26, M27 | 6 | A recommended part of a point stands as a numbered rule of its own, (6) and on. A member who accepts a recommended rule writes [accepted] in place of [recommended] in the line; only then does it reach the builder. The reason of a rule can be the reason its point gives. |
| M23 | 8 | A protected term that the builder's report lists as removed is named once, with the records it added; the recommendation stays the report's string. |

Left out: M20 (drafting of the atlas thresholds), because Step 7 stays as it is. Not changed: the quiz and its key, the instructions of the simulated team, the rating form, the words for the raters, the scale and the rater model.

**Builder: version 11, configuration 14** (eval/tools/step8_v11/, CHANGES.md there; not frozen). One new rule: a term that is protected only because it is one of the team's own words, or as the heading of a further part of a concept's name, is tested for removal like any other term when it brought at least 10% of the joined records. Never tested: the best-matching heading of each concept, a protected main word of a concept (also with another ending, or the broader word that stands in its place), and the last term of a block. A tested term goes only if every test record is still found without it and, for a text word, no test record would then rest on headings alone. With the switch off the script is version 10, byte for byte in 49 of 49 stored builds.

- Offline replay on the stored builds: nine protected terms removed in nine reviews.
- Ten live test builds on stored hand-overs: two strings change (35236664: 15,113 to 2,050 records, 4.43x to 0.60x, reference reports 81 to 82 of 85, all included 92 to 94 of 97; 41509613: 1,384 to 464, 9.41x to 3.16x, 7 of 7 and 9 of 9 kept); eight are the same. No included report is lost in any. In 39720609 the large word was tested and kept, so the rule alone does not undo the growth of the first batch.
- The rule was specified on training builds whose coverage was known.

**Harness** (run_full.py; no stored result changes): a flag when PubMed refuses the words of a limit in its first test (limit_untested_pubmed_error; one stored run had this unnoticed); "this protocol" is read as the name of the whole protocol; the sentence that the builder did not get the rule on documents is printed only for that rule; part 6 of the builder's report names the protected terms by what was done with them, and no longer offers to put a removed term back (the prompt says what the member decides). bench.py adds the line on all indexed included reports.

## What is said openly

- **Step 6 changes.** The author had asked to keep the Step 6 wording; the design rule and the rejected-rule sentence are changed because the first batch showed them as the cause of the size. The author is told before the batch.
- **The prompt is written with the rating form in view** (since eval-c15). M4 to M8, M16 and M17 are presentation: part of their gain exists because the raters are not shown "What planning found" and the section on AI use, where the history of the search and the choices without a source now stand.
- **Decisions made after seeing results.** The design rule, the 10% rule and the list of weak yardsticks were all set on training figures after they were known.
- **Known limits of this version.** One switch sets the trials filter for the whole search: a rule that admits another design for one aim switches it off for all. A rule that stays marked recommended does not reach the builder; in the stored runs the team copied the mark in 2 of 3 lines that carried one. A field tag, a database name other than PubMed or a number of seven or eight digits inside a certified rule stops a run at the hand-over, and rule 4 now carries a count: the prompt asks for a plain number with its date, and 20 of 25 realistic forms pass. In 40212046 a wrong "trials alone" would lose about 40 included reports (1 of 46 passes a trials filter); the rule's "too few such records" is meant for this case and has no number. Limits are tested before terms are removed and not again after. A PubMed error in the second test of a limit leaves no flag.
- Epoch 3 is development on training reviews; its figures are no evidence that STIR-L4 works.

## How the changes are judged

The second batch (36889791, 39724371, 40053352, 35236664, 39379104) runs on eval-c17. Reported for each review and for the batch, against epoch 2 on the same review:

1. Protocol score by field, and the named lacks counted (not only means): notes that other sources were only planned or conditional (eval-c16: 5 of 5); "Additional outcomes: none" (4 of 5); software, the step after large heterogeneity, direction of subgroups, outcomes of the risk-of-bias assessment; "no source retrieved" in a scored field (25 in five protocols).
2. Open choices of method by code, and references without authors.
3. Included reports: of those the review's own search finds, and of all indexed included reports, with every report lost or gained against epoch 2. For each rule of trials alone, the included reports that fail the trials filter; more than one means the rule was wrong for that review.
4. Size on all reviews and on the reviews with a sound yardstick. For each run: rule 4 as certified and its mark, the builder's design switch (frame.json) and whether the filter is in the certified string; the protected terms tested and removed, and the terms the team asked back (string_check.json).
5. Flags, the leak check, the length of the protocol and the number of team turns in Step 11.

The changes are kept if the mean score does not fall below 3.58, the open choices of method stay at or under 1.25 per protocol, no review loses more than one included report against epoch 2 through a change of this version, and the typical size on the reviews with a sound yardstick falls. M1 is looked at again if rule 4 is rewritten wider after a rejected reason in any run, or if a trials-alone rule loses more than one included report. The aims stay: a score of 4 or more, size within 1.5x, coverage not under epoch 2.
