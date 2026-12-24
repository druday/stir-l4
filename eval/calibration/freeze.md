# Freeze of 24 December 2026

The version tested in validation and in the test set is **eval-c20** (commit 494546b, tag `eval-c20`): the prompt of `release/1.0`, unchanged since that tag (sha256 791007414ecc7fe9...), with the search builder in configuration 15. The investigator agreed to the freeze and to the start of validation on 24 December 2026, after 34 of the 50 training reviews of the third pass had been run. Ten of them ran on this version.

**Where it stood on those ten training reviews (development figures, no evidence that STIR-L4 works).** Quality score beside the registered protocol 3.73 of 5 after the settler and 3.60 as the mean of the two readers; 4 of the 10 reviews at 4 or more; 41 of 120 fields under 4. The aim of the investigator, a score of 4 or more, was not reached.

**From here on** nothing in the prompt, the search builder or the simulated team changes. Only faults that stop a run or a script are repaired, and each repair is reported. `eval/analysis_plan.md` says what is compared and how it is read. It was pushed before the first validation run.

## Tried and not taken: a protocol builder

At the investigator's request a second set of agents was built on 24 December 2026. Before the team sees the first whole protocol, three agents (Claude Sonnet 5.5) each write its methods parts again, a reviewer and an adjudicator (both Claude Opus 5.5) decide what is kept, and the assistant puts the new choices to the team.

It was tried on stored conversations of ten training reviews, with the same protocol rated with and without the new parts. No live run was made.

| | Reviews | Readers' mean, change |
|---|---|---|
| First rules (leave nothing open): 28 to 58 listed choices per review that no team had made, five times the text | 5 | +0.25 |
| Revised rules (the parts state what the team decided; at most 15 new choices; at most twice the length), same five reviews | 5 | +0.07 |
| Revised rules, five other reviews, kept to confirm | 5 | -0.02 |
| Revised rules, all ten | 10 | +0.03 (95% interval -0.12 to +0.17) |

The rule written before the confirming test asked for a gain on those five reviews. There was none. The gain of the first rules came with content that no team had decided.

What the readers still missed was mostly for the team alone to decide (other outcomes, subgroups, participants) or belonged to the search. The simulated team knows only the summary of the review and adds no aim or method of its own. So part of the distance to 4 is set by the study and holds for both arms.
