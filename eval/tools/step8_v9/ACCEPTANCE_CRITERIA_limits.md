# Criteria for a change of the rule that accepts a limit (written 23 December 2026, 03:08 UTC)

**Why.** In the new build of 40053352 on the 5.5 models a limit on outcome words was accepted. It removed half of the
records and lost 2 of 54 development records (3.7%, allowed are 5%). In the reference set it lost 67 of 333 reports
(20%): the final search finds 261 of 344 reports, and 328 without the limit (12,949 and 23,616 records; the review's own
search has 19,749). The validation half of the test records had given a warning (2 of 16 lost), but the rule does not use
it. The later rules of version 8 already use both halves.

**What I had seen when this was written:** the reference figures of this one build, and for nine of the 12 builds with an
accepted limit (80 builds are stored) how many test records of each half the limit loses. Not seen: what the other 11
accepted limits cost in reference reports.

**The rule to be tested.** A limit is accepted only when, besides the present conditions, we can be 90% sure that it loses
less than one in ten relevant records, judged on all test records that the string finds (one-sided Clopper-Pearson upper
limit under 10%). With no loss this needs at least 22 test records, with one loss 38, with two 52, with three 65, with
four 78. The limit on animal studies keeps its own rule (no loss at all).

A simpler form, the present 5% applied to all test records, is reported beside it.

**It is adopted if all of these hold on the stored builds (training reviews only):**
- L1. It rejects every accepted limit that costs more than 10% of the reference reports which the string finds without it.
- L2. Of the accepted limits that cost 2% or less, it rejects at most one in four.
- L3. Over the 24 new builds, with the rules of version 9, pooled and mean relative recall are not lower, and the typical
  size stays at or below 1.5x.
- L4. It can be said in one sentence and stands in the builder's report.

The first test on reviews that no rule has seen is batch 7. The strings are also built without the rule from the same
readers, so that its effect can be counted.
