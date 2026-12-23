# eval-c15 (23 December 2026)

## What the four whole runs of eval-c14 showed

All four runs (39513185, 36763356, 38152414, 40040862) ended with a protocol that the simulated team certified. The quiz was passed at the first try, and no text of a registered record reached a run.

| | 39513185 | 36763356 | 38152414 | 40040862 |
|---|---|---|---|---|
| Included reports found (of those the review's own search finds) | 16 of 17 | 11 of 11 | 8 of 10 | 11 of 11 |
| Records, against the review's own search | 1.17x | 10.72x | 1.42x | 4.21x |
| Open points in the protocol that are choices of method (by code) | 1 | 6 | 9 | 3 |
| References without authors | 3 of 4 | 9 of 10 | 0 of 13 | 4 of 14 |
| Protocol score, 1 to 5, mean of 12 fields | 2.58 | 3.25 | 2.42 | 2.83 |

**Rules of eval-c14.md.** Change 2 was to stay "if every gap is a fact that only the team can give and nothing is invented". It did not meet this in any of the four runs: 19 gaps are choices of method. No name, funding, registration number or paper was invented. Change 4 was to stay if "no reply gives a loss for the limit that was not tested". It did not meet this in three runs: STIR-L4 wrote that the limit on records labelled Review lost no test record, which is true of the test records only because they were chosen without reviews. Change 5 (quiz) met its rule in the dry runs; no real run failed the quiz.

**Step 6 (change 1)** missed rule (b), as written above in eval-c14.md.

## The author's decision (23 December 2026)

The author read these results and decided: the Step 6 wording stays although it missed rule (b); the open methods are repaired with new words, although eval-c14.md had said that no second wording is tried; the four reviews are run again; then the training reviews go on in batches of five, with targeted improvements after each batch. The aims are a protocol score of 4 or more, coverage no lower than in epoch 2, and a search within 1.5 times the size of the review's own search (before: 2 times). These decisions were made after the results were known. Epoch 3 is development on training reviews; its figures are no evidence that STIR-L4 works.

Epoch 2, for comparison (48 reviews with a count): 2,351 of 2,526 reports found (93.1%), 4 reviews under 80%, typical size 1.94x, 26 of 47 over 1.5x.

## What does not change between batches

The rating form (12 fields), the words given to the raters, the scale and the rater model stay as they are, so that scores of different batches can be compared. The rating tool was repaired once, after its first use on these four protocols and before any score was used: it had refused three of four protocols (the word "certified" in a sentence, one lost article in a copied sentence) and had not shown open points to the raters. The simulated team's instructions do not change in this version.

## Changes of eval-c15

| | Seen in | Change |
|---|---|---|
| M1 | 4 of 4 runs | Step 10 lists the parts of PRISMA-P items 11 to 17 one by one (who and how many screen, extract and assess; main and additional outcomes with definition and time points; a tool for each design; effect measure for each kind of outcome, model, heterogeneity; subgroup and sensitivity analyses; and the others) and leaves none open. Item 8 is checked for language, publication status, years and setting. |
| M2 | 4 of 4 | Step 11: a GAP is never a choice of method, a definition or a source that can be retrieved. Every GAP of the protocol was shown in the chat before. Dates of the review and conflicts of interest are listed as gaps. |
| M3 | 3 of 4 | Every cited record is fetched, so that a reference has its authors and full title. |
| M4 | 3 of 4 | The protocol says who did what as the chat shows it. |
| M5 | 3 of 4 | A limit that the builder's report calls not tested has no loss figure, in the chat and in the protocol. The audit tool adds a note to that line. |
| T1 | 1 of 4 | A reply of the fetch tool that was longer than about 50,000 characters reached STIR-L4 only as its first lines. The tool now stops earlier and names the records to fetch next. Both arms use this tool. |

The search builder does not change in this version. Not repaired: the file certified_search.txt can hold another string than the certified one (two of four runs); it is used only when a run breaks off, and such runs are repeated.

A count by code is added to every run (protocol_check.py): open points by item, and references without authors.

## How the changes are judged

The four reviews are run again. M1 and M2 are kept if the number of open choices of method falls (19 before) and the mean score rises (2.77 before), with coverage and size reported beside them. From then on each batch of five is reported with: reports found and size against epoch 2 on the same reviews, open choices of method, and the score by field.
