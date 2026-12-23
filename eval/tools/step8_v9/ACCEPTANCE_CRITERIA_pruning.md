# Criteria for a change of the term-pruning rule (written 23 December 2026, 01:36 UTC)

Written before any new rule was scored on record sets, and before any of the 24 new builds existed.

**Why.** In batch 6 most lost reports were lost when terms were pruned. The readers on the 5.5 models find fewer test
records, so a useful term more often looks needless.

**Data (training reviews only).**
- D1: 19 builds on the 5.5 models, 7 reviews (group 6 and the two trial reviews). Used to explore and to choose.
- D3: the 31 stored builds on the 5.6 models (groups 1 to 6). Used to see what a rule costs when evidence is good.
- D2: 24 new builds on the 5.5 models, one per review (groups 1 to 5 without the two trial reviews; 21 have a reference
  set). Not scored with any new rule before one rule is chosen from D1 and D3. D2 confirms or rejects that one rule.
- Batch 7 is the first test on reviews that no rule has seen.

**Choice on D1 and D3.** Among the rules that keep the typical size at or below 1.5x on both sets, take the one with the
highest mean relative recall over the reviews of D1. Of rules within half a point, take the simplest.

**Confirmation on D2, chosen rule against v8, from the same builds.** All of:
- K1. Pooled and mean relative recall are not lower than v8, and at least one of them is higher by 0.5 points or more. If
  v8 already finds 98% or more on D2, no change is made for recall.
- K2. No review loses more than one reference report against v8.
- K3. The typical size stays at or below 1.5x, with the limit on reviews (R9-1) if that limit is used.
- K4. At most two more reviews than with v8 are larger than 1.5x.
- K5. The rule can be said in one sentence, uses no word or number that belongs to one review, and is stated in the
  builder's report.

If the rule fails, pruning stays as in v8 and the note says so.

## Clarifications, written 23 December 2026, 02:13 UTC

At this moment the record sets of 17 of 19 builds of D1 and of about 25 of 31 builds of D3 exist. Neighbour lists exist for
13 builds of D3. No new rule has been scored on any D2 build. What I had seen: the table of the listed rules on 17 builds of
D1 and on 14 builds of D3 (without the rules that need neighbour lists), and all rules on 4 builds of D3.

1. **Size in the choice is measured with the limit on reviews (R9-1),** as in K3, because version 9 has that limit.
2. **One family of rules was added to the candidates after seeing D1:** a term stays when the records that only it finds
   are at least A times as rich in "near" records as the whole search is, and it adds under X of the records. A record is
   near when PubMed lists it among the similar articles of at least two test records. A is 0.25, 0.5, 0.75 or 1; X is 3%,
   5%, 10% or no limit. D1 and D3 may be used for exploring, so this is allowed; D2 decides on the one rule chosen.
3. "Highest mean relative recall over the reviews of D1" is read as the mean over the builds of D1, as in the tables.
4. If two rules are within half a point, the simplest is the one with the fewest parts (votes, cost limit, near records);
   among equals, the one with the smaller typical size on D3.

5. (Written 02:33 UTC, before any D2 build was scored.) The confirmation runs the real builder code with the
   chosen rule on every D2 build, not the simulator on downloaded record sets. This needs about 200 queries per build
   instead of thousands. On the six builds where both were run, the two gave the same strings.
   For the one build of D3 whose record set is too large to download (39379104), the choice uses the real code as well.

6. (Written 02:48 UTC, before any D2 build was scored.) **The choice.** By the table of choose.py: the highest
   mean recall on D1 among rules within the size limit on both sets is 95.54% (near >= 0.75, cost under 10%). Six rules
   lie within half a point; all have two parts. The one with the smallest typical size on D3 is near >= 0.75 with a cost
   under 3% (D1: mean 95.23%, size 1.25x; D3: mean 98.10%, size 1.42x). The one-part rule near >= 1 without a cost
   limit fails the size limit on D3 (1.51x). This rule, and no other, goes to D2.
