# eval-c13: the last revision before the freeze

Written on 23 December 2026, after the results of epoch 2 were known and before any test of a change. The rules of `epoch2.md` hold.

## Epoch 2 in figures (version eval-c12, 50 training reviews, one new conversation each)

47 reviews count (three have no usable reference). The certified searches found 2,235 of 2,412 reference reports (92.7%). Four reviews
are under 80%: 33591983 (2 of 16), 34233900 (10 of 14), 31981539 (7 of 10) and 37538540 (0 of 56: the run stopped at the opening quiz
with 15 of 16). **The gate is not met.** Typical size 1.82x (46 reviews); 23 are above 2x and 25 above 1.5x. The searches as built
found 2,121 (87.9%) at 1.45x.

26 of the 50 had an earlier conversation, most on an earlier version: 945 of 1,065 now, 1,010 then. Without the quiz stop and
33591983 it is 943 now and 938 then, of 993.

## How the changes were chosen

Six AI readers went through all 50 runs by question (missed reports, size, change from run to run, the conversation twice, quiz and
scripts). One designer proposed five changes. One sceptic recounted the support and tried to refute each: two were dropped, three
kept with shorter or corrected words. Dropped: a sentence for Step 6 on the aims of the objective (one review with a loss, not five
with the cause), and a stricter test of limits on the second group of test records (two reviews, and the teams had already removed
both limits).

## The three changes and how each is tested

**1. Builder: cheap removed terms come back (R11-1).** The builder removes a term when no test record needs it. In 16 reviews this
removed real names and synonyms, and reference reports were lost with them. New last step before covered terms are left out: N is the
count of the whole search. The removed terms are put back one at a time, cheapest first by stored cost (ties: more reader votes, then
stored order), and the whole search is counted each time. A term that brings no record is not written. A term that would take the
total above 1.2 x N is skipped, and the next one is tried.
One fifth was chosen on these reviews, where more than 30 settings had been looked at.
*Test:* the 49 stored builds, built again with fresh PubMed counts, first with the switch off (the string must be that of version 10).
*Kept only if* recall of the built searches rises in both halves (odd and even places) and by at least 0.5 points over all; at least
one report is gained in reviews 32 to 50; and the typical size of the certified searches with the same terms added is at most 2.1x.
No second setting is tried.

**2. Prompt, Step 8: test a block before saying that none narrows the search.** Cause: 33591983, 31981539 and 34765951 lost 17
reference reports to a block for something that not every eligible study must name. In 33591983 the assistant answered "No" without
a test. Words: `eval-c13_tests/prompt_words_tested.diff`.
*Test:* replays of Step 8 from the stored builder report, two each: 33591983, 31981539 (even places), 42156120, 39513185, 38152414
(odd places). Two more of 33591983 with the old words, for comparison.
*Kept only if* 33591983 ends without the population block in both replays with the new words, and no required block is dropped in
42156120, 39513185 and 38152414. Dropped if one of these three loses a block, or if 31981539 ends above 2.5x without one report more.

**3. Prompt, Step 8, with one new sentence in the builder's report: true words on what the tests show.** (a) No loss is given for the
limit on records labelled "Review", which is not tested (a zero loss was stated in 26 reviews). (b) Losses of limits are counted over
both groups of test records, and the report states them so ("first group" stood unexplained in 47 of 49 reviews; in 40053352 the
report gave a loss of 0 of 58 for a limit that lost 2 of 76 over both groups).
*Test:* read from the replays above, and one replay each of 42161415 and 40040862. (a) is kept if no reply gives a loss for that
limit; (b) if no reply says "first group" and every loss agrees with the report. Each part stands or falls alone.

No second wording is tried for 2 and 3. If nothing passes, eval-c12 is frozen.

## Changes to the study, not to STIR-L4

- **A failed opening quiz (proposal, to be decided by the author before validation).** The run is started once more in a new
  conversation with the same prompt, quiz, key, judge and pass mark. Nothing is carried over. A second failure is a failed review.
  Every first failure is reported, and the main result is also given with first failures counted as nothing found. The rule was
  written after one of 50 training runs had stopped at the quiz. It is a second chance that the ordinary request does not have. It is
  not applied to 37538540. The README will tell users the same.
- The run stops if the command-line tool lists a tool that asks another model.
- Date lines are left out when code decides whether a certified search differs from the built one.

## Results (23 December 2026): no change passed, eval-c12 stays as it is

**1. Cheap removed terms come back: dropped.** With the switch off, all 49 searches were word for word those of version 10. With it on:

| 46 reviews that count here (without the quiz stop) | built | built, with the terms | certified | certified, with the terms |
|---|---|---|---|---|
| Reports found, of 2,356 | 2,121 (90.0%) | 2,146 (91.1%) | 2,235 (94.9%) | 2,261 (96.0%) |
| Typical size | 1.45x | 1.64x | 1.82x | **2.106x** |
| Reviews under 80% | 4 | 4 | 3 | 3 |

| Criterion | Result | Met |
|---|---|---|
| Recall of built searches rises in both halves | odd places 86.7% to 87.5%, even places 93.1% to 94.4% | yes |
| It rises by at least 0.5 points over all | 1.06 points | yes |
| At least one report gained in reviews 32 to 50 | 7 gained | yes |
| Typical size of certified searches at most 2.1x | 2.106x | **no** |

The first scoring gave 2.23x. A fault was then found: in 42156120 the certified search has one bracket around both concepts, and the
script had joined the terms to the whole search. The repair changed this one review (75,682 records before, 5,942 after). The verdict
is the same before and after it.

The margin is very small and hangs on one review. In 36889791 the team had taken out limits, so terms that were cheap in the built search
were not cheap in the certified one (50,504 to 170,653 records); without it the figure is 2.01x. With the reviews' own searches all run
again by us, a secondary way of counting, it is 2.06x. The limit and the way of counting were set before the test, so they stay.
33591983 and 31981539 gained nothing and 34233900 went from 10 to 11 of 14, so no review was lifted over 80%.

**2. Test a block before saying that none narrows the search: dropped.** 33591983 kept the population block in both replays with the new words and in both with the old ones (2 of 16 each time). The assistant
judged the block by the certified words, which name both conditions, and called it required; in one of the two replays it did so without
running a test. No concept block was lost in the three control reviews, and 31981539 stayed at 7 of 10 (0.5x).

**3. True words on what the tests show: both parts dropped.** Two judges read the 12 replays with the new words alone, and a third checked them.
(a) Six replies give a loss for the "Review" limit. All six give the past figure from the report (7 of 1,725 reports in earlier reviews)
and say that the limit was not tested here. None gives a loss on the review's own test records. The rule made no exception for a past
figure, and the verdict turns on that. In epoch 2 five of these seven reviews had stated a zero loss; the two replays with the old words,
both of 33591983, did not. (b) Three replies still say "first group"; all seven conversations of epoch 2 had. Every loss of a limit
that the report numbers agrees with the report. This compares replays that start at Step 8 with whole conversations.

One replay grew: in 40040862 the team had the filter for randomized trials taken out, and the search went from 330 to 2,007 records (5.9x
the review's own search; 410 records and 1.2x in epoch 2, with a somewhat different search), with 11 of 11 reports both times. The assistant had said that the
filter goes beyond the certified words and left the choice open, where it had recommended a filter in epoch 2. One replay cannot show
whether the new words caused this. They are dropped in any case.

**The version to freeze is therefore eval-c12, unchanged.** Known limits that stay in it: a concept that one aim leaves open can become a
condition for all studies (33591983); removed terms that no test record shows can cost reports; the assistant sometimes states a zero loss for
the "Review" limit, which is not tested; and "first group" is not explained to the team.

The scripts, the words and the results per review are in `eval-c13_tests`; the conversations of the replays are kept with the study's
work files.

**Changed in the study's tools only.** (1) A run stops when the command-line tool lists a tool with "advisor" in its name, which asks another
model. It was listed in all 50 runs of epoch 2 (no use was recorded, see `epoch2.md`) and is switched off since. Tried on stored runs: four of
epoch 2 stop, four later runs of the ordinary request do not. (2) Date lines no longer count as a change of the search (one of 49 runs,
31585960, is now counted as unchanged).
