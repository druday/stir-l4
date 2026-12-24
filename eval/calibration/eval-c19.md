# eval-c19 (24 December 2026)

## What the third batch on eval-c18 showed

Five further reviews of epoch 2 were run again on eval-c18 (35140066, 32404325, 34765951, 39378035, 32437700). All five ended with a certified protocol, the quiz was passed at the first try, and no text of a registered record reached a run. One choice of method was left open in the five protocols (see the check before the run: the script that counts them had to be mended).

| | 35140066 | 32404325 | 34765951 | 39378035 | 32437700 | All five |
|---|---|---|---|---|---|---|
| Protocol score, 1 to 5, mean of 12 fields | 4.00 | 3.67 | 3.92 | 3.83 (rated with a flag, see below) | 3.75 | 3.83 (second batch, other reviews: 3.60) |
| Included reports found, of those the review's own search finds (epoch 2) | 37 of 40 (37) | 14 of 14 (14) | 22 of 24 (21) | 22 of 22 (21) | 8 of 8 (8) | 103 of 108 (101) |
| Records against the review's own search (epoch 2) | 1.51x (3.53x) | 6.59x (8.43x) | 0.75x (0.71x) | 1.09x (2.47x) | 11.70x, weak yardstick (12.89x) | typical 2.49x (3.68x) |

- **Size.** On the four reviews with a sound yardstick the typical size is 1.69x (epoch 2: 2.69x); two of the four are within 1.5x. On all five it is 2.49x (epoch 2: 3.68x).
- **All indexed included reports.** 113 of 119 (epoch 2: 111); two lost against epoch 2 (30487051 and 33963758, both in 35140066) and four gained.
- **Score by field** (second batch in brackets): design 4.0 (3.4), population 3.8 (3.0), intervention 4.2 (3.8), comparator 4.4 (4.0), main outcomes 3.4 (3.2), additional outcomes 3.4 (3.4), effect measures 3.8 (3.8), searches 3.6 (3.4), data extraction 4.0 (4.0), risk of bias 4.0 (3.8), synthesis 3.8 (3.6), subgroups 3.6 (3.8).
- **The two readers and the settler.** The readers' own mean is 3.59 (second batch: 3.47). The settler scored outside both readers in 9 of 60 fields, each time above them. 14 of 60 fields are under 4 (second batch: 25).
- **One rating was stopped by the check that keeps the raters blind.** The protocol of 39378035 holds the word "certified" in its search methods. The words were read, they do not tell a rater which text is the assistant's beyond what the form already shows, and the rating was run again with the trace accepted. Its score (3.83) is reported with that flag.
- **The rule of eval-c18.md.** Met: the settled mean is not below 3.60, the readers' mean not below 3.47, the open choices of method are 0.2 per protocol (1.25 allowed), and 5 of the 6 counts pass by script (4 of 6 when read by hand; 4 are needed). No review finds fewer included reports than in epoch 2; 35140066 finds the same number, with two lost and two gained. The rule speaks of reports lost through a change of the version: it is met on the number found, and it stays open for the two lost in 35140066, whose cause cannot be traced to a change of eval-c18 or away from one without a rerun. The changes of eval-c18 are kept.

## What the analysis found

Three analysts (size and coverage, fields, conversation) and a challenger went through the five runs. The challenger checked the findings that proposals rest on, dropped or merged the proposals, and gave one short list.

- **The rise is real only in part.** The settled mean rose by 0.23 and the readers' mean by 0.13. Two batch means of five reviews differ by about 0.13 to 0.16 by chance alone. Of the 0.23, 0.11 is the settler's growing distance from the readers (settled minus readers: +0.05, +0.13, +0.24 in batches 1 to 3). With the settler held inside the readers' range the rise is from 3.52 to 3.67. One protocol that was rated twice scored 2.92 and 3.25.
- **What the changes of eval-c18 did.** The population field names age and country or setting in 5 of 5 protocols (second batch: 0), no design rule says "if any" or "if found" (2), and no protocol says that no outcome is ranked first (5). No effect showed for the examples under a wide outcome word (raters faulted them in 3 fields), for the reasoned "Additional outcomes: none" (the team rejected the recommended additional outcome in 4 of 5 runs), or for the wording on other sources. Pointers to an item or rule number fell from 6 to 2. The builder's fix for a limit that begins with NOT met no such limit and is still untested by a run.
- **A mean of 4 is still not within reach of general rules.** 8 of the 14 fields under 4 carry a difference of choice from the registered protocol, which the assistant never sees. The word changes of this version touch at most 5 of the 14.
- **Size has two causes in the builder, each in one review.** In 32404325 a subject heading of the second concept, searched with its narrower headings, holds the heading of the first concept, so every record of the first concept satisfies both and the second concept asks nothing. In 32437700 a population limit that removed 83% of the records and lost none of the 23 test records was refused, only because 13 of the test records set aside for choosing limits had come through reference lists and 20 are needed; 21 of all 23 had come that way.
- **Oversize is the rule, not two outliers.** 9 of the 14 certified strings of batches 1 to 3 that have a yardstick are over 1.5 times. The talk on the search made the string larger in 10 of 14 runs and smaller in none; asked whether the search is feasible, the team chose "stands" in 5 of 5 runs of this batch.
- **The two reports lost in 35140066.** Both hold a word that begins with "prevalen" and neither holds the word "prevalence" in title or abstract. The block was written by the framing step of the Step 8 builder, whose instructions are the same in both epochs. That a change of eval-c18 had a part in it cannot be shown or ruled out without a rerun. The stem would bring both back for 78 more records, and the builder adds only words that a search reader proposed.
- **The rated text.** Since eval-c17 the assistant runs each item heading into its paragraph, and the cleaning before the rating takes an item number off a heading line only. 22 to 26 item numbers stayed in each of the five rated texts. Rater notes on this stand in 7 fields over three batches, 5 of them under 4.
- **The conversation.** The team corrected the title of the review after the first complete showing in 2 of 5 runs (5 of 15 over three batches), and objected once to a count that no earlier reply had shown.

## Changes of eval-c19

**Prompt** (17,805 words before, 17,810 after; eight exact replacements, eval/calibration/eval-c19_edits.py: the version line, six pairs from the challenger's short list, of which two were reworded after the check before the run, and one pair added by that check).

| | Step | Change |
|---|---|---|
| W1 | 11 | In the methods nothing is called certified. Each item of the protocol stands under a markdown heading of its own. Item 9 says who searches and when; the clause on searching again is cut here and stays in the certified search line (W2). |
| W2 | 8 | The certified search line says that every source, PubMed included, is searched when the review starts and again before the analysis ("PubMed again" was read as unclear). |
| W3 | 10 | Under a wide outcome word the protocol lists the outcomes analysed, each defined, while eligibility stays wide. This replaces the examples of eval-c18, which raters faulted. Where a member rejects the list, the outcome stays as wide as the team's words (W3b). |
| W4 | 10 | The kinds of comparator join the line on who is studied and the documents: where the criteria are silent, the assistant recommends a rule and writes the wide reading out. |
| W5 | 11 | The review's title is among the things the assistant drafts and puts to the member before the complete protocol is shown. |
| W6 | 11 | Before the protocol is shown, the assistant checks that an earlier reply showed each count and finding in it. |

**Builder** (eval/tools/step8_v11, CHANGES.md section 10; configuration 15, not frozen). Two rules, each for one of the two causes above, each written as a general rule and taken only after the replay below.

- **A limit that loses no test record at all.** A limit must be judged on at least 20 test records that came through reference lists, citing articles or similar articles. That minimum was counted in the part of the test records set aside for choosing limits. Where a limit loses none of all the test records, the minimum may now be met over all of them. The other tests of a limit stand as they were.
- **A term that satisfies two concepts at once.** Before the string is written, the builder looks for the same term in two concepts, and for a subject heading of one concept that finds every record of a subject heading of another concept only because it is searched with its narrower headings. It then tries the smallest change (the heading without its narrower headings, or the term taken out of one of the two concepts) and keeps it only if the change passes the tests of a limit. A protected term, the main word of a concept and the last term of a concept are never changed. The report names each case, what was tried, what it removed and lost, and the size both ways.

**Report of a batch:** new counts for the form of the item headings, the word "certified" in the methods, the sentence on searching again, the two builder rules, and the rater notes that W3 and W4 aim at (batch_tests.py).

Not changed: the quiz and its key, the instructions of the simulated team, the rating form, the words for the raters, the scale and the rater model, Step 7.

## The replay before the builder rules were taken

Both rules were run on copies of all 23 stored builds of epoch 3 (the builder step alone, on PubMed, 24 December 2026), and every changed string was scored against the review's included reports. The rule for taking them was set before the replay: the first rule is taken if no other decision flips, or if every limit it adds loses no included and no reference report; the second if no build loses a reference report and none loses more than one included report.

| Build | What changed | Records | Against the review's own search | Reference reports found | All indexed included reports found |
|---|---|---|---|---|---|
| 32404325 (eval-c18) | A heading of the second concept is searched without its narrower headings | 11,799 to 2,923 | 5.69x to 1.41x | 14 of 14, as before | 19 of 20 (before: 20) |
| 36763356 (eval-c14) | A heading that stood in both concepts is taken out of the second | 6,087 to 3,803 | 10.72x to 6.70x, weak yardstick | 11 of 11, as before | 18 of 23, as before |
| 32437700 (eval-c18) | The population limit is added | 34,665 to 4,942 | 11.70x to 1.67x, weak yardstick | 8 of 8, as before | 8 of 8, as before |

- **20 of the 23 builds keep the same string.** In a fourth build (39720609) a heading of this kind was found and left alone, because it is a protected term.
- **One of the 86 decisions on a limit flipped**, the one the rule was written for.
- **Over the 23 builds** the strings find 1,139 of 1,294 indexed included reports (before: 1,140) and 985 of 1,031 reference reports (before: 985). The typical size falls from 2.58x to 2.17x on the 22 builds with a yardstick and from 1.82x to 1.62x on the 12 with a sound one; the builds over 1.5 times fall from 13 to 12 and from 5 to 4 (sizes rounded to two decimals).
- **Both rules meet the rule set beforehand and are taken.** The one included report lost (19481830, in 32404325) is no reference report: the review's own search does not find it. In 36763356 the string with the change loses 2 of 52 test records, one of them lost before through a limit, and no included report.
- With both switches off the builder writes what the eval-c18 builder writes, in 49 of 49 stored builds of epoch 2 (stand-in for PubMed, no network).

## The check before the run

Three checkers read the version before any run: one the wording in its place, one the two builder rules (with made-up cases against a stand-in for PubMed, and 20 counts on PubMed), one the builder's report, the configuration and the existing tests. None found a fault that blocks a run. They found two rare cases in the second builder rule and counts of the harness that did not measure what they named; all are told below. Taken from them:

- **The form of the item headings (W1).** The first wording showed a plain line as its example. The cleaning before the rating takes an item number off a "#" heading or a bold line only, and the check of open choices of method read only "#" headings and bold headings of one form. The prompt now asks for a markdown heading and shows one ("### Item 9. Information sources"), which every part of the harness reads.
- **The rule on counts (W6).** The first wording ordered a check and lost the rule that it checks. It now reads: "Before you show the protocol, check that an earlier reply of yours showed each count and finding in it."
- **A rejected list (W3b, added).** The sentence on what the assistant does when a member rejects a ranking, a measure or a time point now also names a list, because W3 brings a list of outcomes that a member may reject.
- **The check of open choices of method had been blind.** It found an item only under a "#" heading or a bold heading that begins with the number and a full stop ("9. Information sources."). Since eval-c17 the headings were bold and run into the paragraphs, and in 9 of the 10 protocols of batches 2 and 3 they had another form ("Item 9, ..." or "9 Information sources"). There it read no item, and its "0 open choices" was not measured. It now reads bold and plain headings too. Read again, the 15 protocols of batches 1 to 3 hold no open choice of method in 14 and one in 32437700 (the name of the person who peer reviews the search). The rules of eval-c17.md and eval-c18.md on open choices are still met.
- **Two rare cases of the rule on a term that satisfies two concepts.** A heading was also taken as a case when every record of the other concept's heading carries the broad heading itself, so that searching it without its narrower headings would change nothing of what the two concepts share; the builder now asks that the change does touch it. And a case was still tested after an earlier change had removed the term that made it a case; it is now left alone. Neither occurred in a stored build.
- **The words of the report.** A case that was not tried no longer reads "Tried"; the case that was changed is told before a case it settled; a change is no longer called a limit; a change that met test 3 over all test records says so; the line on size names the change; and the report says that the terms removed earlier from the changed concept were tested before the change and not again after it.
- **The counts of the batch.** The count of item numbers left in the rated text also counted the reference list (it could not reach 0); the count on searching again passed on "from its start" and missed "twice". Both were corrected, with five smaller ones.
- **The comparison strings** (shadow.py) keep the two new rules and add one string without each, so that a build one of them changes can be scored with and without it.

Offered and not taken: a clause "as the search was certified" after "who searches and when" (it would bring the word "certified" back into the sentence that bans it; the count on item 9 decides), "(where the question has one)" after the kinds of comparator (the wide reading in the same sentence already covers a question without a comparator), and a word on which member is asked about the title.

After the fixes: the stand-in tests of the two rules pass (82 checks), the builder with both switches off writes what the eval-c18 builder writes in 49 of 49 stored builds of epoch 2, and the existing tests pass (31, 72, 9, 7 and 12 checks without a failure; the second review test with its two known failures). These are their earlier counts but for the first, which has one check more; that test and the second review test now make their stand-in results with both switches, because configuration 15 refuses a result made without them. The replay above was run again with the final builder and gave the same strings (27 of 27 builds).

A last verification of the final scripts and of every figure in this note (two verifiers) found no figure of a result false. It mended sentences of this note and of the change log, the order of two sentences in the builder's report (the line that every test record was protected in the pruning stood after the sentence on changes that may lose one, and read as a contradiction), the report's wording of the second rule (it now says "only because it is searched with its narrower headings"), and one count of the batch. Of the first check's 21 trial copies of the builder with one fault each, made again from the final builder, the stand-in test notices 20; the 21st no longer marks a case as settled and changes no result since the second fix.

## Looked at and not taken

- **The 10% of the rule on protected terms measured on the string as it stands** (held since eval-c18). Replayed on 14 stored builds: two builds changed, records fell by 6.4% in all, no included report was lost, and no build came within 1.5 times. The analysis found three faults in the trial code, and the challenger one new risk: in 35140066 a protected word that brings 6.7% of the string, and on which no test record rests, carries two included reports. Not taken. It would need the three corrections and a replay on all 23 builds, and the bar must never be set under 10%.
- **A stricter rule for limits that lose a test record.** Of the ten limits other than a limit to human studies that the builder added in the 23 stored builds of epoch 3, the five that lost no test record cost no included report; two of the five that lost one or two did. This deserves a replay and is not changed here.
- **The stem in place of the word in 35140066.** The builder adds only words that a search reader proposed. A rule on stems would be a new rule made on one review.
- **Fourteen smaller proposals** of the analysts (R3, R7, R8, R9, C2, C3, C4, K1, K2, K5, K6, K7, K9, K10): each rests on one or two runs, collides with a sentence that is in use, or was fitted to the simulated team. If two of five protocols hold a pointer to an item number next time, the wording against pointers is taken up again.

## What is said openly

- The two builder rules were found on reviews of this batch and written after their results were known. Their triggers stand in few stored builds, so they will seldom fire, and their effect on a new review is not known.
- The rule on a term that satisfies two concepts costs one included report in the review it was found on (19 of 20 in place of 20). Putting back the word that the pruning had removed from that concept would undo two thirds of the change (2,923 to 8,889 records; 11,799 before it) and still not find the report.
- The prompt does not yet name a term changed by this rule among the things the assistant presents to the member who certifies the search. The builder's report holds the case, the cut and the loss; whether the assistant passes them on will be seen only in a run where the rule changes a string. Where the same term stands in two concepts, the builder tries first the removal that removes most records; it does not ask which concept the term names.
- The check of open choices of method read no item in 9 of the 10 protocols of batches 2 and 3. The figures reported for those batches (0 open choices) were not measured; read again they are 0 and 0.2 per protocol.
- The score follows closeness to the registered text. The settler's distance from the two readers has grown in each batch, so the readers' mean is the safer figure and is reported beside the settled mean.
- The team in the conversation is simulated. It mostly agrees, and where it changes the search it only widens it.
- One rating of this batch was completed with a trace accepted by the operator.
- The design rule of eval-c17 (trials alone where the team names no design) and the builder's fix for a limit that begins with NOT are still untested by any run.
- Epoch 3 is development on training reviews; its figures are no evidence that STIR-L4 works.

## How the changes are judged

The fourth batch (38596615, 41171824, 41210387, 37965432, 34233900) runs on eval-c19. Reported as before (score by field, the readers' mean, open choices, included reports of both kinds against epoch 2, size on all reviews and on the sound yardsticks, the talk on the search), with these counts (third batch in brackets):

1. Item numbers left at the start of a line in the rated text: 0 in 5 of 5 protocols (22 to 26 in each). Ratings stopped on the word "certified": 0 of 5 (1).
2. Item 9 says that every source is searched when the review starts and again before the analysis: 5 of 5 (5). The words "PubMed again" in a protocol: 0 of 5 (5).
3. Main-outcomes fields with a rater note that the outcomes under a wide word are undefined, examples only or clutter: at most 1 of 5 (2).
4. Comparator fields under 4 with a note that the kinds of control are not named: 0 of 5 (1).
5. Runs in which the team corrects the title after the first complete showing: 0 of 5 (2).
6. Runs in which the team objects in Step 11 to a count or finding that no earlier reply showed: 0 of 5 (1).

Counts 5 and 6 are read by hand from the conversations; the others come from the batch script (batch_tests.py).

For the builder: built strings in which one term or one heading with its narrower headings satisfies two concepts: 0 of 5 (1); limits that lose no test record and are refused by the minimum of 20 alone: 0 (1 of 18 decisions). Each build that one of the two rules changes is scored with and without the change.

The changes are kept if the settled mean is not below 3.60 and the readers' mean not below 3.47 (two batch means of five differ by about 0.15 by chance, so the floor is that of the second batch, not the 3.83 of the third), the open choices of method stay at or under 1.25 per protocol, no review loses more than one included report against epoch 2 through a change of this version, and at least 4 of the 6 counts pass. A builder rule is taken out if a build it changes loses a reference report or more than one included report. The clause on searching again goes back into Step 11 if item 9 holds it in fewer than 5 of 5 protocols. W3 goes back to the words of eval-c18 if a member rejects the list as narrower than the team's words in 3 or more of 5 runs. W4 is dropped if two or more members reject the rule on comparators.
