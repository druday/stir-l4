# eval-c13: the last revision before the freeze

Written on 23 December 2026, after the results of epoch 2 were known and before any test of a change. The rules of `epoch2.md` hold.

## Epoch 2 in figures (version eval-c12, 50 training reviews, one new conversation each)

47 reviews count (three have no usable reference). The certified searches found 2,235 of 2,412 reference reports (92.7%). Four reviews
are under 80%: 33591983 (2 of 16), 34233900 (10 of 14), 31981539 (7 of 10) and 37538540 (0 of 56: the run stopped at the opening quiz
with 15 of 16). **The gate is not met.** Typical size 1.82x (46 reviews); 23 are above 2x and 25 above 1.5x. The searches as built
found 2,121 (87.9%) at 1.44x.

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
a test. Words: see the build script.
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
