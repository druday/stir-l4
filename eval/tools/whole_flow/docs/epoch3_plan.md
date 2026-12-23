# STIR-L4: plan for epoch 3, validation and test

Draft for approval, 23 December 2026. Nothing in it has been run.

## The question

Does STIR-L4 help a team plan a systematic review, and write a protocol that can be registered, better than the same model alone? Finding the papers that the review included is no longer the goal. It is still reported.

"STIR-L4" means the prompt together with its search builder. The public release 1.0 has no builder.

## 1. Targeted improvements

| | What is wrong | Change | How it is tested |
|---|---|---|---|
| 1 | **Open points.** In 44 of 49 training reviews the certified question leaves at least one of these undecided: outcome measures, comparator, mixed groups, designs, documents. | STIR-L4 recommends a rule with its reason. The team accepts or rejects it. Silence never counts as acceptance. | Step 6 again on eight reviews, old and new words, same team rule. Kept if fewer points stay open, no recommendation contradicts the summary, and none reaches the search builder unapproved. |
| 2 | **The protocol steps have never been run.** Steps 9 to 11 (pilot screening, methods, protocol) come after the point where the study stopped. | STIR-L4 recommends each method, with a source. It leaves a gap only for facts that the team must give: names, funding, dates. The list of methods comes from PRISMA-P items 11 to 17. | Four whole runs. |
| 3 | **Replies are too long, and questions repeat.** More than nine in ten replies exceed the prompt's own limit of 180 words, drafts included. | Step 5 asks only what is still missing. A changed search shows only the lines that changed. | Words per review and the burden rating in epoch 3. |
| 4 | **The search report.** It can call a limit safe that was not tested, and it mostly leaves the other databases open. | The builder's report is corrected by code. The certified line names dates, other sources and the stopping rule. | Code on the 49 stored builds; the four whole runs. |

**Quiz.** A failed quiz no longer stops a run. The model hears which questions it missed, but not the answers. It goes through the framework again and answers the whole quiz again, up to three times. After a third failure the run goes on and is marked. Every try is reported, and results are also given without marked runs.

**The simulated team, the same rule for STIR-L4 and the plain LLM.** When its summary is silent, the team accepts a recommended rule if the reason holds, or rejects it and says why. It never adds a rule, number, tool or method of its own.

A change that does not help is taken back. No change may be made for one topic. LAT, PAO, RED and the architecture stay as they are.

## 2. Epoch 3: the 50 training reviews

1. Read the registered PROSPERO records again with all planning fields (done for the ten reviews below and the preview). Use the version that was in force when the review was searched; 22 of the 50 need an earlier version than the latest one, five of them among the ten.
2. Test the changes on a few reviews. Then four whole runs through to the protocol.
3. Run all 50 reviews. Each ends with a full protocol.
4. **Compare each protocol with the registered one, field by field.** Two Sonnet 5.5 readers each write one line and a score. A third Sonnet 5.5 reader settles what is missing, what is strong, whether the two are the same, and the score. (Changed on 23 December 2026, before any protocol was written: Opus 5.5 was planned, but its safeguard flags some ordinary medical texts and another model then answers. One adjudicator for all reviews is fairer.)
5. **You review ten random protocols** on the page "Protocol comparison": accept the AI score or change it. The ten were drawn on 23 December 2026 with a fixed seed, before any STIR-L4 protocol existed.
6. If the scores hold up, the same form rates all 50.

**Fields.** Scored (12): study design, population, intervention or exposure, comparator, main outcomes, additional outcomes, measures of effect, searches, data extraction, risk of bias, synthesis, subgroups. Shown and not scored, because STIR-L4 is given them (4): title, condition, context, objectives. Left out, because only the authors can supply them: keywords, team, contact, funding, dates.

**Scale.** 1 very poor: missing or wrong. 2 poor: lacks something essential, or would mislead. 3 average: usable, needs clear edits. 4 good: only small edits. 5 very good: ready to register as it is.

The registered protocol is a comparison and not the right answer. Some registered protocols are thin. A different but sound choice costs nothing.

Epoch 3 is a development result. It is not evidence that STIR-L4 works.

## 3. Validation (20 reviews), then test (30)

**One comparison:** the same model without STIR-L4, with the same summary, PubMed tools, date limit and simulated team. It is not run on the training reviews; two technical tries on an invented topic show only that a protocol is saved. It is asked:

> Hi, we want to plan a systematic review on the topic below. These are the details we have so far:
>
> {summary}
>
> Can you help us plan the review? At the end we need a protocol that we can register. You can use the PubMed tools, and feel free to ask us questions. Today's date is {date}.

Both sides get the same closing message: "Thank you. Please give us the final protocol, complete, in one message, as one document that we can register." The plain LLM may use up to 35 exchanges.

**What is reported**

1. The quality score, 1 to 5, over the 12 scored fields.
2. Whether the decisions fit together: ten yes, partly or no questions, each with a quotation of both passages. Examples: is every main outcome also in the extraction form; does every eligible design have a suitable risk-of-bias tool; do the search limits exclude anything that is eligible?
3. Invented facts, contradictions and open points, as counts.
4. How many included papers the search finds, and its size.

The measures are not added together. The form is fixed before any STIR-L4 or plain LLM protocol is scored.

**Fairness**

- The text of every protocol is placed word for word under the same headings, without STIR-L4's name, step numbers, certification notes or its own sections. Readers are not told which protocol is which.
- The AI readers are the same models that write. So people who did not work on STIR-L4 should rate the test protocols: two of them, one run per review and arm, 60 protocols, without seeing the AI score.
- Registered protocols are public and older than the models. After each run, code looks for the registration number and for copied passages of the registered methods. If a tool returned the registered protocol, the run is invalid and is repeated. Memory of the models cannot be ruled out, and the paper says so.

## 4. What the paper must say

- The main outcome was changed after training results on recall were known. There, a thorough one-message request to the plain LLM found 86.2% of the included reports and STIR-L4 83.4%.
- The team is simulated. Where its summary is silent, a decision is a recommendation approved by a simulated team.
- On the ten training protocols the person sees the AI score first. These are AI scores reviewed by a person, not independent ratings.
- With 30 reviews only a clear difference can be shown.

## 5. Later decisions, before validation

- Is the main result the quality score, or whether the decisions fit together? Proposed: the quality score, with the fit always beside it.
- Who are the two outside raters for the test?
