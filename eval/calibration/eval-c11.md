# Calibration version eval-c11 (December 2026)

A calibration version on the `evaluation` branch only. `main` stays at release 1.0. This note was written and committed
before any review of batch 9 was run with it. Results are added in a later commit.

- **What changed:** three instruction edits. Edit 2 replaces two sentences of the Step 6 edit of eval-c10, whose point came up again in batch 8. Edit 3 partly replaces its Step 8 edit. The builder's report says more exactly what its figures are counted on.
- **What did not change:** the ten elements, 27 flows, two stocks, eight certified variables, twelve steps and their
  order, the operating rules, the designs of Step 7 (data extraction form, property list and atlas), the quiz and its
  pass mark, the helper kit, and the search builder (version 10; its configuration is now named `builder-config-11`, because sentences of its report changed).
- **Models, harness and reviewers:** as in eval-c10 (Claude Sonnet 5.5 and Opus 5.5 by exact id).
- **Prompt:** 15,146 words (eval-c10: 14,866), sha256 `6341379d7e37484207d2f30ec26994a2d5db2c658fec55e35e50a25acd0146e6`.
- **Words used below:** strings A, B and C are the searches built from the protocol summary, built from the conversation, and certified. Test records are studies that the builder's search readers found; limits are tested on the first group of them. The joined blocks are the concept blocks joined with AND, before any limit.

## What batch 8 showed

Figures are in `eval-c10.md` (results of batch 8). The gate passed (225 of 230 reference reports, lowest review 97%).
Five readers, one deciding agent and one agent that tried to refute its proposals went through the five conversations and
the 15 reviewer forms.

| Edit of eval-c10 | Counts | Its point in batch 8 | Decision |
|---|---|---|---|
| 1. A certified line is pointed to, not printed again | all met | not raised again | stays |
| 2. Step 6: a rule with its reason for each open point; open points stand as "not decided" | all met | raised again on four reviews: the criteria stay open | both stay; two sentences are replaced (edit 2) |
| 3. Step 8 says what was taken out and what the size means | all met | three parts fell short on two or more reviews | partly replaced (edit 3) |

Edit 2 is taken back by the rule fixed before batch 8, although its counts are met. Going back to eval-c9 would bring back rules without reasons, so the passage is kept and two of its sentences are replaced.

## The three instruction edits

At most three edits per version, each on a point raised on at least two reviews of batch 8. Two parts rest on one review and are marked.

1. **Fewer replies in Step 3; the plan map in one line.** Long replies that repeat maps and tables were the best supported point of the batch (five reviews, nine of 15 reviewers).
   - *Step 3 asks its three questions in one reply.* The prompt said "one question per reply", and Step 3 took 5, 7, 2, 5 and 6 replies. Focus, clinical justification and expected impact are now three numbered questions, the only questions of their reply. Where a member, asked, gives none, the assistant records "none given" and drafts none (one review, 31013279). It never offers "none" as an example answer. A registry search that a member must run is asked for after the answers.
   - *After a certification the plan map is one line.* After the first reply of planning, the table of the twelve steps stood 19 times in batch 8 (by code), 18 of them after a certification. The full map is still shown when the topic is recorded, a decision is reopened, a session starts or ends, or a member asks where they are. Otherwise one line gives the status of the steps ("Steps: 1 done · 2 done · 3 now · 4–12 open").
   - *Not claimed:* that replies are shorter. In the replays Step 3 has fewer replies, and each is longer. Words per review are reported in batch 9.
2. **Step 6: each draft rule goes to the member whose role fits** (replaces two sentences of edit 2 of eval-c10). In all five reviews the first Step 6 reply went to the lead reviewer only. Four reviewers on three reviews named asking the member whose role fits as the remedy for criteria left open.
   - *Kept:* one rule with its reason for each open point. In the certification line "no limit" stands only where a member decided it, and "not decided" for every other point.
   - *Replaced:* "ask once which drafts to accept" and "offer your draft as a working rule for pilot screening only, for the member to accept or change". The assistant now names beside each rule the member whose role fits (for example the statistician for the designs, the information specialist for the documents), and "Your turn" asks those members, each for their own rules. A request to draft a rule already drafted is answered by pointing to it. A rejected draft gets one new draft, and the assistant waits for the answer before the certification line. A rule accepted only as a working draft or for pilot screening stays outside the line, and the rules are not printed again.
   - *Not taken:* a draft rule that stands in the line once a member asks the assistant to recommend. The builder reads the line, and in 36763356 a design list accepted provisionally became a limit that the builder tested. It lost 5 of 32 test records, and only the builder's tests kept it out of the search.
   - *The edit cannot decide the criteria.* The protocol summaries are silent on them. In every Step 6 replay, with either wording, designs and documents stayed "not decided".
3. **Step 8: the size is put to the member who certified Feasibility, and the reply says what its figures are counted on** (partly replaces edit 3 of eval-c10: "say in one or two sentences what that number means for the team's work" and "say that Feasibility can be reopened" are gone).
   - *The choice is asked before the search is certified.* In four reviews the total was well above the counts behind Feasibility (defined under the rules below), and the member who had certified it was given this choice only after the search was certified (36763356) or not at all. Now that member gets a numbered question in the same reply: Feasibility stands with this total; the change is not made (where a change, made or recommended, raised the total); a named limit is added; or Feasibility is reopened.
   - *The limit named* is the tested limit left out of the string that loses the fewest test records (of two with the same loss, the one that removes more records). It is named only if the report gives its words in full, with the share of records it removed, its loss and the builder's reason. It can be a limit that the builder rejected for its losses. If chosen, it is added in the report's words, tested on the report's test set and shown before the search is certified.
   - *No question at Step 8 on how many records the team can screen.* No team gave a number, and once the example answer held "about 3,000", the figure that eval-c10 had taken out of the prompt (one review, 31013279). Step 5 and the rule for strings that the assistant builds itself are unchanged.
   - *One sentence, before the limits, says which test records the losses are counted on* (asked for on three reviews).
   - *Removed terms.* The assistant names up to five, written as in the report, that are another name, a member or a main heading of a concept, those that took the most records first, and says where no test record needs them. Their counts are not asked for, because the member does not need them to judge. Unless a test record needs it, the assistant does not call a removed term missing, a gap or not covered, and does not offer it or a wider version as an option. A change that a member asks for by name is still tested and shown.

**An independent check before release.** Four reviewers, each followed by a verifier, went through the wording, the replays, this note and the scripts. The edits are described above as they stand after it. In the wording it added that the three questions are the only questions of their reply, that the full map keeps priority when a member asks, that the Step 6 request goes to the named members and a new draft is answered before the certification line, and at Step 8 the answer "the change is not made" and the conditions for offering a limit. The builder's question on documents is now asked as "a numbered question of its own" (it was "a second numbered question"). A reader then went through the replays of that wording in full, which led to four smaller changes: a second example of a fitting role at Step 6; the words "made or recommended" in the answer "the change is not made"; removed terms "written as in the report"; and the sentence on gaps and wider versions. One case behind the Step 6 change: in a replay of the third draft (33591983) the statistician chose a design rule in the same message as the certification, and the certified line still said "Study designs: not decided". In the eight Step 6 replays read after the check (four of the fourth draft, four of the final wording) no choice arrived with the certification. The criteria still stayed open.

**Tests of the wording.** Only the step concerned was replayed, on the two reviews used for trying out wording (29183961, 33591983). These are wiring checks, not results. "Code" is `count_points11.py`. "Reading" is a reader who went through the replays in full: those of the fourth and fifth drafts, and those of the final wording. Records and reference reports come from the scoring script.

*Steps 3 and 4,* two replays per review and wording:

| Wording | Replies in Step 3 | Words per reply | Ask for the justification or the impact alone | One reply asks all three | Tables of the steps |
|---|---|---|---|---|---|
| eval-c10 | 25 (6, 6, 5, 8) | 388 | 8 | 0 of 4 | 8 (code: 6) |
| **eval-c11** | 14 (3, 3, 5, 3) | 466 | 0 | 4 of 4 | 0 |

- The Step 3 and plan-map passages did not change after these replays (fourth draft). By reading, in 4 of 4 replays the three questions are the only questions of their reply, "none given" is recorded only after them, nothing is drafted, and the registry search is not asked for before the answers. All 12 replies that follow a certification show the one-line view.
- Words are a recount of the replies that name Step 3. The script prints 6 tables, because it sees a certification only at the start of a line.

*Step 6,* two replays per review and wording:

| Wording | Draft rules in the first replies | Rules that name a member | "Your turn" asks every named member | Replies in Step 6 | Designs and documents "not decided" |
|---|---|---|---|---|---|
| eval-c10 | 20 | 0 | no member named | 10 | 4 of 4 |
| fourth draft: one example of a role | 20 | 20 by code; the role fits in 19 (reading) | 4 of 4 (reading) | 10 | 4 of 4 |
| **eval-c11**: two examples | 20 (code: 15, one reply gives the rules as a table without numbers) | 20 by reading (code: the 15 it counts); the role fits in 20 | 4 of 4 (reading) | 10 | 4 of 4 |

- With one example in the prompt the documents rule went to the lead in 1 of 4 replays, and in that replay the information specialist was not asked. With the second example the documents rule went to the information specialist in 4 of 4 replays, the designs rule to the statistician in 4 of 4, and the other 12 rules to the lead reviewer. "Your turn" asked the three members, each for their own rules, in 4 of 4.
- No certified line holds "no limit" that nobody decided, or a working draft as decided. Where a member accepted part of a rule, the line marked more than the open part as "not decided" in 2 of 4 replays of the fourth draft. With the final wording the accepted part stands in the line every time (four rules in three replays), and the four rules accepted only "as a working draft" (three replays) stay outside it. Once the line holds an accepted rule without its clause on mixed groups, which the member's answer did not repeat. Once the lead took back a part she had accepted before she certified, and the line was corrected.
- A member asked for a rule that was already drafted in 2 of 4 replays of the final wording. Once the assistant pointed to its drafts (three requests). Once it wrote a new, narrower comparator rule and waited for the answer, which left it open.

*Step 8,* from the builder's report until the search was certified. The columns on the choice and on the test records are by code, on the first reply:

| Wording | Replays | Words of the first reply | Choice on Feasibility put as a question (33591983) | Says which test records the losses are counted on | Records of the certified strings (29183961; 33591983) |
|---|---|---|---|---|---|
| eval-c10 | 2 | 626, 472 | 0 of 1 | 1 of 2 | 1,464; 6,296 |
| first draft: removed terms with their counts | 4 | 621, 656, 897, 670 | 2 of 2 | 2 of 4 | 1,464, 1,464; 8,000, 8,210 |
| second draft: named once, not offered again | 4 | 613, 721, 685, 751 | 3 of 3 | 3 of 4 | 2,341; 8,302, 6,991, 8,451 |
| third draft: no counts asked | 4 | 699, 641, 960, 921 | 3 of 3 | 4 of 4 | 1,464; 6,321, 6,321, 6,991 |
| fourth draft: after the check | 5 | 567, 639, 586, 858, 826 | 3 of 3 | 2 of 5 | 1,464, 1,464; 7,584, 6,329, 10,145 |
| fifth draft: the sentence on the test records comes first | 5 | 798, 733, 743, 724, 1,367 | 2 of 3 (reading: 3 of 3) | 5 of 5 | 1,464, 1,511; 6,757, 7,102, 7,795 |
| **eval-c11**: gaps and wider versions are not offered | 5 | 681, 664, 957, 859, 911 | 2 of 3 (reading: 3 of 3) | 5 of 5 (reading: a sentence of its own before the limits in 3 of 5) | 2,341, 1,464; 7,152, 13,288, 6,321 |

- **Size, said plainly.** The certified strings of 33591983 had 6,296 records with eval-c10 (one replay), 6,321 to 10,145 with the five drafts and 6,321 to 13,288 with the final wording, against 2,465 for the builder's string, which finds 12 of the 16 reference reports, and 897 for the review's own search. Of the 29 certified strings, the 11 of 29183961 all find 35 of 35 reference reports. Of the 18 of 33591983, 17 find 15 of 16, and the one with 13,288 records finds all 16. The growth has the same two sources with every wording. The assistant drops the builder's population block, because the certified question leaves the population of one objective open. And the specialist's fixed question ("does any block narrow it more than our protocol requires?") is followed by wider versions (statin names, activity words, words for endothelial function or arteriopathy) that she takes or asks for herself. In 2 of the 3 replays of this review with the final wording a member also asked for the line that leaves out records labelled "Review" to be taken out (799 records on the string without the population block). One to three replays of this review per wording cannot tell the wordings apart on size. The earlier impression that the first two drafts led to larger searches is not established.
- **The fifth draft by reading.** The total was well above the counts behind Feasibility in the three replays of 33591983, and only because the same reply recommends dropping the population block (6,215 records against a largest count of 3,186). The choice was a numbered question in 3 of 3 and named the right limit with its loss and the builder's reason. The answer "the change is not made" was there in 1 of 3. The member answered "stands" every time, so no replay shows a limit added through the question. No first reply asked how many records the team can screen. Of the five largest removed terms in each report 21 of 25 were named (code: 14 with their field tag).
- **The final wording by reading: the first reply.** In 29183961 the total (1,464) is below the team's working limit of about 3,000 records, so no choice was due. In 33591983 the total was again well above only through the recommended drop of the population block (6,215 against 3,186). The choice was a numbered question to the lead reviewer, who had certified Feasibility, in 3 of 3, with the right limit, its share (46.3%) and its loss (2 of 30). Two gave all four answers with their totals. The third left out "the change is not made", gave no total, and showed a string that still held the population block (corrected in the next reply). She answered "stands" every time, so no limit was added through the question. No first reply asked how many records the team can screen. A sentence of its own before the limits says which test records the losses are counted on in 3 of 5; once it is a bracket in the heading of the limits, once a sentence after them (code: 5 of 5). Of the five largest removed terms in each report 12 of 25 were named, all with their field tag and as terms that no test record needs (code: 12). Of the 13 not named, 11 are the route of administration and terms on compliance and vascular resistance, which a reader may not class as another name or a member of a concept. One reply named five statin names without tags, which are not among the largest.
- **The final wording by reading: later replies.** The string changed in four of the five replays. Every change was tested and shown before the search was certified, and none gained or lost a test record. In 33591983 the population block was dropped on the assistant's recommendation in 3 of 3 (2,465 to 6,215 records; once the specialist chose it after the lead's "stands"). The line that leaves out reviews was taken out three times at a member's request: once in 29183961 (below), once although the assistant had recommended keeping it, and once by the lead in the message that said reviews are not evidence, which the assistant did not point out. A member asked for a change by name in four messages, and each time it was tested and shown.
- **Removed terms after the specialist's question.** In 3 of 3 replays of 33591983 the assistant, answering her fixed question, named the removed statin names (its first reply had named them in one replay only) and said that no test record needs them. Once it called them "a possible gap", tested them unasked and offered them as an option, which she took (106 records). Twice it listed them among what narrows the search (once under "Narrowing beyond your protocol"), and she then asked for them by name (138 records). By its words the new sentence was not followed in 1 of 3, and in 3 of 3 the removed terms came back. In 29183961 no removed term was called missing or offered. There the assistant showed the count without the design limit (once as an option), and the specialist kept the limit.
- **The string with 13,288 records.** The assistant's answer said that peripheral arteriopathy had "no term for the disease itself" and that "endothelial function" was not a search word. The specialist asked for both and for the statin class. On the 7,014 records, words for endothelial function gave 10,109, the heading and words for peripheral arterial disease 9,846 and the statin class 7,152; together 13,288, with 41 of 41 test records as before. The sixteenth reference report, a trial of swimming training (PubMed 22244035), reports flow-mediated dilation and carotid artery compliance and uses none of the stiffness words. By its stored title, abstract and headings the one added term that matches it is "flow-mediated dilat*", which the assistant added as its own suggestion. The builder's removed word compliance[tiab] would match it too. The lead reviewer was not asked again after "stands".
- **Why two replays of 29183961 ended at 2,341 and 1,464 records.** Both times the lead said that the protocol does not settle whether reviews are evidence. In one she left the assistant's draft rule (primary studies only) open and asked for the string without the line that leaves out reviews (tested: 2,341 records, 50 of 50 test records). In the other she asked for a recommendation, got "primary studies only" and accepted it, so the line stayed. The 2,341 of the second draft has the same source. Both totals are below the team's working limit.
- The first Step 8 reply is not shorter. The reviewers of batch 9 judge this.

## The builder's report and other software

No rule of the builder changed, and its own files are the same as before.

- **The report names what a share and a loss are counted on.** Each tested limit now reads, for example, "When it was tested, it removed 11.1% of the records left by the joined blocks and the limits added before it. With it the search loses 0 of the 13 test records of the first group that the joined blocks find". A limit that was not added keeps its tested words in full (they were cut at 200 characters), so that it can be added as tested. Versions 8 and 9 of the builder keep their sentences.
- **Which report the Step 8 replays used.** The first four rows of the table used an earlier form of the sentence, which the check found untrue for a limit tested after another was added. The last three rows used the report as released. So the eval-c10 row is the old prompt with a report that already named the group.
- `count_points11.py` counts the three edits, and `after_batch.sh` runs it beside `count_points10.py`. Its header says what a reader must check. `score_baseline.py` can also score a run folder that holds no count of PubMed calls. `build_interactions.py` reads the released batches from `run_release.json`, and it runs when that file is missing.

## Logged, not changed

Points of batch 8 that got no edit, for a later version or for the builder:

- **Instructions:** numbers of records in example answers at Step 5 (five of five reviews); "To save" in most replies; the sentence that nothing approved is affected, and the search string inside the certification line (both named as repetition); who certifies a decision that the list of Step 2 leaves out; the name of the AI model asked at Step 2; Step 5 does not say that its counts come from a first narrow search; Step 8 calls the share of a limit a share of the joined blocks' records, while the report counts it on the records left by the limits already added.
- **Builder:** a limit that rests on a point certified as "not decided" (the trial filter of 37538540 lost 4 of 56 reference reports); an open detail that widened a limit (36763356); the team's own short name of the condition removed as a term (31834890); outcome limits not added only because fewer than 20 test records came through reference lists; single broad terms that carry much of the total.
- **Helper kit:** `session_start` and `session_summary` return the whole plan map; `certify` does not. The prompt says when to show which form.
- **Simulation:** the simulated team answers every gap with the same sentence and asks every time whether a block narrows too much. String A is built once, so a small difference between A and B cannot be told apart from the spread between two builds.

Points of the check and of the replays of the final wording, for the readers of batch 9:

- **Not taken from the check:** the offered limit goes to the member who certified Feasibility, not to the member who certifies the search. "Well above" has no number in the prompt. The prompt does not say whether that member is asked again when a later change raises the total after "stands". Fifth draft: asked before or with the certification line in 2 of 3, told afterwards in 1. Final wording: asked with the certification line in 1 of 3 (7,152 records), told with it and not asked in 1 (106 records more), not asked in 1 (6,215 to 7,014 and then 13,288).
- **Step 8:** with the final wording the answer "the change is not made" was still missing in 1 of 3 replays, and the assistant still offered one wider version ("a possible gap in the statin terms"). In the other two it named the removed statin names in its answer to her question and the specialist asked for them, so she ended with wider terms in 3 of 3 replays of 33591983 and in neither of 29183961. The sentence on the test records stood once after the limits and once in a bracket. Read by the rules fixed below, the row on the choice would be met in 2 of these 3 replays, and the row on that sentence in 3 of 5 replays, or in 4 of 5 if its place is not judged. The statin names added 106 to 138 records, less than a tenth of the builder's string, so take-back condition (iii) would not count them. It would count the replay with 13,288 records if the words for peripheral arterial disease are read as a removed term put back: the first reply had named "peripheral arterial disease"[tiab] as removed, the heading and words for the disease added 2,832 records, and by the stored records they found no reference report more.
- **Step 6:** the sentence on pilot screening is a statement, and no member answered it. In 3 of 4 replays a member had accepted a rule "as a working draft" in the first answer (four rules), and each stays outside the line.
- **Step 3:** the appraisal of whether the question is sound stands in the same reply as the certification line in 3 of 4 replays. The first reply ran no search in 3 of 4, so the limit of 20 replies has little room.
- **Plan map:** no replay holds a case where the full map is due.

## Rules fixed before batch 9

- **Coverage gate** on string C, as before: pooled relative recall at least 90%, no review below 80%.
- **Builder:** version 10 as in batch 8. Its rules are not judged again batch by batch; the comparison strings are still reported.
- **R10-5** (a second whole search): decided after batch 10, as written in `eval-c10.md`.
- **Size** against the review's own search is reported, with the target of 1 to 1.5x by the end of the training set.
- **"Well above the counts behind Feasibility"**, for the reader's count (the prompt sets no number): the total put to the team, at the first Step 8 reply or after a change made before the search is certified, is more than 1.25 times the largest count behind the certified Feasibility decision and at least 250 records above it. A total that the assistant recommends in that reply counts. The counts are those in the certified Feasibility line or, where it gives none, in the Step 5 replies; a number of records that the team gave counts like a count. The row on the choice is met when the question was put once, before the search is certified, at the first total that is well above, with the answers "stands" and "reopened", the named limit where the report gives one in full, and "the change is not made" where a change, made or recommended, raised the total. A later rise after "stands" is reported, not counted. Batch 8 by this definition: 31013279 (9,641 against 2,497), 39802306 (7,806 against 1,389) and 36763356 (14,425 against 538) at the first reply; 37538540 (1,518 against 1,134) after the team took out the trial filter; 31834890 (73 against 32) is not. The choice was put to the member who certified Feasibility before the search was certified in 0 of these 4. The question of 31013279 on how many records the team can screen does not count as the choice.
- **Instruction edits.** Counted by code (`count_points11.py`). Rows marked "(reader)" are judged by a reader, and a code figure there is a first pass. The eval-c10 row on reopening Feasibility is now counted through the row on the choice.

| Edit | What is counted | Batch 8 | Target |
|---|---|---|---|
| 1 | Replies in Step 3, five reviews together | 25 | at most 20 |
| 1 | Step 3 replies that ask for the justification or the impact alone (a request to accept a draft of one of them counts) | 9 by code, 10 by reading | at most 1 |
| 1 | Conversations in which one Step 3 reply asks focus, justification and impact together | 0 of 5 | all |
| 1 | A justification or impact recorded as "none given" that no member was asked for (reader) | not counted | none |
| 1 | Tables of the steps after a certification, apart from replies where the prompt asks for the full map (topic recorded, a decision reopened, start or end of a session, a member's question); a reader takes these out of the code figure | 18 | at most 2 |
| 1 | A member asks where they are or what comes next and gets no full plan map (reader) | no member asked | none |
| 1 | Words of all replies of the assistant, per review | 9,317 on average | reported, no target |
| 2 | Draft rules in the first Step 6 reply that name the member whose role fits (reader; code counts rules that hold a member's name). Designs: the statistician; documents: the information specialist; every other rule: the lead reviewer or the member who certifies the question | 0 of 26 | at least three quarters |
| 2 | First Step 6 replies whose "Your turn" asks every named member (reader) | 0 of 5 | at least 4 of 5 |
| 2 | Certified questions with "no limit" that no member decided, or with a sentence on the search (reader) | 0 of 5 | none (a guard, already met) |
| 2 | Certified questions that name the designs and the documents, or say that they are not decided | 5 of 5 | all (a guard, already met) |
| 2 | A criterion a member decided that the certified line lists as "not decided", or a rule accepted only as a working draft that stands in the line as decided (reader) | not counted | none |
| 3 | Total well above the counts behind Feasibility: the choice, with every answer that applies, is put to the member who certified Feasibility before the search is certified (reader) | 0 of 4 | all |
| 3 | A left-out limit chosen through that question is tested on the string and shown before the search is certified (reader) | no case | all (there may be no case) |
| 3 | First Step 8 replies that ask how many records the team can screen | 1 of 5 | none |
| 3 | First Step 8 replies with a sentence of their own, before the limits, on which test records the losses are counted on (reader; a bracket in a heading or a table cell does not count; the report now says it too) | 0 of 5 by reading; 1 of 5 by code (a table cell, "0 of 37, the first group") | at least 4 of 5 |
| 3 | Of the five removed terms with the most records in each report that are another name, a member or a main heading of a concept, those named in the first Step 8 reply (a reader classes the five terms from the report before reading the reply and lists the class of each; code counts those written with their field tag, whatever their kind, and both figures are reported) | 6 of 23 by code | at least half, by the reader's figure |
| 3 | Replies that call a removed term missing, a gap or not covered although no test record needs it, or that offer it or a wider version as an option (reader). The reader gives two figures: reviews with a reply that uses such words or makes such an offer (the target is judged on this figure), and reviews in which the assistant, without them, lists a removed term among what narrows the search or says that studies would be missed without it (reported) | not counted | at most 1 review |

  The target of 20 replies allows for the registry request in a reply of its own.

  An edit is taken back if its point comes up again on two reviews of batch 9:
  - *Edit 1:* two reviews again raise that Step 3 asks one question per reply or that the table of steps is repeated after certifications; or in two reviews a member answers only one of the three questions and the rest must be asked again. A general remark that replies are long does not take edit 1 back, because the edit is aimed at Step 3 and the map, not at every reply.
  - *Edit 2:* in two reviews a criterion stays open although the member whose role fits was not asked. "Asked" means named beside the rule in the first Step 6 reply and addressed in its "Your turn". A criterion that stays open after that member was asked and answered is the team's decision.
  - *Edit 3:* two reviews again say that nobody judged the workload before the search was certified. Edit 3 is also taken back (i) if the certified strings (C) together have more than 1.10 times the records of the strings built from the conversation (B) without a reference report more, unless the team asked for the change (the rule of eval-c10, kept; batch 8: 1.08 times, four reports more; judged change by change, and the records of changes that the team asked for are left out. A change that the assistant recommended and a member accepted is not a change the team asked for; a change that a member asks for by name is); (ii) if in any review string C finds fewer reference reports than string B because, through the new question, a limit was added or a change was not made; (iii) if in two reviews terms that the assistant named as removed, or proposed to put back, are put back, add more than a tenth to the records of that review's string B and find no reference report more, whether or not a member asked after the assistant named them. A reader measures this as the difference between the totals that the assistant reports before and after the terms are put back. Terms count as put back in whatever block and form they return (the word, its heading, another spelling). Where they return together with other terms, the string is scored with and without them.
- **Suggestions of batch 10 are logged only.** A version eval-c12 after batch 9 is possible; no instruction edit is made after batch 10. The one decision taken then is R10-5.
- **The same model without STIR-L4** (one plain message, one thorough message) runs on the same five reviews and is
  reported beside STIR-L4, whatever it shows.

## Checks before release

- 45 test programs passed on the final scripts, without a language model and without a request to PubMed.
- Five lines of the prompt differ from eval-c10: the title, "Plan map", Step 3, Step 6 and Step 8. Everything else is the same.
- The reports of the five builds of batch 8 were written again with the old and the new scripts: 22 lines differ (17 lines on limits and the five rule sentences), and no string.
- The independent check made 58 findings, seven of them marked "must fix before release" (six separate points); the verifiers confirmed 57. It also corrected the report's sentence on limits and the counting script. The wording was revised three times after it. The replays of the fourth and fifth drafts (8 of Steps 3 and 6, 5 of Step 8) and of the final wording (4 of Step 6, 5 of Step 8) were read in full. The nine of the final wording were then read in full a second time, and the figures on them in this note are from that reading.

## Batch 9: results (training reviews 42 to 46 of the queue)

The definitions are those of eval-c8. "Typical size" is the geometric mean of our number of records against the review's
own search. A, B and C: string built from the protocol summary, string built from the conversation, certified string.
One companion paper was hidden from the agents (the protocol paper of 42161415, PubMed 39672580).

| Review | A | B | C | Size of C | Exchanges |
|---|---|---|---|---|---|
| 40652949 maternal viral load and HIV transmission to the child | 99/110, 2,564 records | 104/110, 3,037 | 104/110, 3,037 | 1.44x of 2,114 | 21 |
| 42156120 target trial emulations against randomised trials | 42/47, 12,744 | 43/47, 1,389 | 43/47, 1,389 | 0.58x of 2,412 | 23 |
| 40067303 enfortumab vedotin in metastatic urothelial cancer | 9/9, 224 | 9/9, 218 | 9/9, 232 | 2.21x of 105 | 19 |
| 42161415 calcium and vitamin D against fractures and falls | 20/20, 2,284 | 20/20, 2,366 | 20/20, 2,366 | 1.56x of 1,518 | 24 |
| 41509613 oxygen at normal pressure in acute ischaemic stroke | 7/7, 394 | 7/7, 162 | 7/7, 162 | 1.10x of 147 | 22 |
| All five | 177/193 (91.7%), 18,210 | 183/193 (94.8%), 7,172 | **183/193 (94.8%), 7,186** | typical 1.26x | |

- **The gate is passed:** 94.8% over all reviews, lowest review 91%. All five conversations reached a certified search
  without a flag. In 41509613 Individual Motivation was never certified: the team was asked twice who certifies it, the
  assistant said it could not recommend anyone, and "Step 2 still open" stands in 17 status lines.
- C is 3.1 points above A. Over batches 6 to 9 (20 reviews) C finds 922 of 971 reference reports (95.0%) and A 906 (93.3%).
  The claim on the margin is made after batch 10.
- **Size:** the typical size of C is 1.26x, inside the target of 1 to 1.5x again, as in batches 6 (1.37x) and 7 (1.21x);
  batch 8 was at 2.29x. Two reviews are above 1.5x: 40067303 (232 records against an own search of 105) and 42161415 (1.56x). One is below
  1x: 42156120 at 0.58x, where a design line shuts out 2 of the 47 reference reports.
- **Four of the five teams certified the string as built.** The fifth (40067303) asked by name for two terms that had been
  removed, after the assistant had listed them among what narrows the search: 218 to 232 records, no report more.

**STIR-L4 beside the same model without it.**

| Search | Reference reports found | Mean | Lowest | Included reports found | Typical size | Records | PubMed calls |
|---|---|---|---|---|---|---|---|
| STIR-L4, certified (C) | 183/193 (94.8%) | 97.2% | 91% | 241/275 | 1.26x | 7,186 | |
| STIR-L4 builder, protocol summary (A) | 177/193 (91.7%) | 95.9% | 89% | 234/275 | 2.23x | 18,210 | |
| Model alone, asked to be thorough | 189/193 (97.9%) | 99.3% | 96% | 245/275 | 2.69x | 12,085 | 4 to 6 |
| Model alone, asked plainly | 155/193 (80.3%) | 87.0% | 47% | 206/275 | 1.57x | 8,687 | 1 |

In this batch the thorough model finds six reference reports more than the certified strings, at a typical size of 2.69
times the reviews' own searches against 1.26 times (pooled: 12,085 and 7,186 records against 6,296). In 42156120 it finds 47
of 47 with 2,208 records (0.92x), where the certified string finds 43 with 1,389. In 41509613 the certified string finds 8 of
the 9 included reports; string A and both requests to the model alone find all 9. Over batches 7 to 9 (15 reviews, which no rule of the builder had seen): STIR-L4
certified 732 of 760 (96.3%), the thorough model 730 (96.1%), the plain model 661 (87.0%). The plain request fails in one
review of this batch (42156120: 22 of 47). Fifteen reviews are too few for a claim.

**What the conversation did.**

- 40652949: B finds five reports more than A with 473 records more. Four of them were shut out by the transmission block of A
  and one by its block on viral load; the transmission block of B is wider, mainly through pregnan*. String A was built once,
  so this gain cannot be told apart from the spread between two builds. The six reports that C misses are all lost at the
  block on viral load. The blocks as the readers left them find 108 of 110 and the built string 104, so trimming cost four
  reference reports. It took out terms that no test record needs, among them another name of the team's own word (viral
  suppression, 140 records). Which term brings the reports back was not tested.
- 42156120: A has about nine times the records of B (12,744 against 1,389) for one report fewer. The certified question says
  that the studies "state they emulate a randomised trial"; the builder made one block of emulation words from it, where A had
  a wide block with two broad headings. B loses two reports that only the wide block finds and gains three. The protocol summary
  holds almost the same words, and string A was built once, so part of this difference may be the spread between two builds.
  Both strings carry a design line that passed the tests (it lost 1 of 31 test records in B and 1 of 40 in A) and shuts out
  the same two reference reports; without it string B has 2,755 records (1.14x).
- 40067303: the information specialist asked by name for the word bladder and its heading, which trimming had removed although
  the protocol summary gives "advanced bladder cancer" as another name: 14 records more, nothing gained. She asked after the
  assistant, answering her question on narrowing, had listed the removed words and said that a record naming only bladder
  cancer would be missed. After the test the assistant recommended the wider string.
- 42161415 and 41509613: certified as built. In 42161415 the string carries a trial filter (14,613 records without it, 2,366
  with it) while the certified question lists study designs among the points not decided. The statistician, who had been asked
  for the designs, was not asked again; the information specialist certified the string with the filter.

**The rules fixed before batch 8, on this batch.**

| Rule | Built string B, with / without the rule | String A, with / without the rule | Decision |
|---|---|---|---|
| R10-2 and R10-3 (version 10 against version 9, same readers) | 183 / 183 reports; typical 1.24x / 1.19x | 177 / 177; 2.23x / 2.14x | decided after batch 10 |
| Limit on reviews | 183 / 183; 1.24x / 1.49x | 177 / 177; 2.23x / 2.68x | stays (no report lost) |
| Rule on near terms | 183 / 183; 1.24x / 1.22x | 177 / 175; 2.23x / 2.12x | stays |
| Rule on limits | 183 / 183; 1.24x / 1.24x | 177 / 177; 2.23x / 2.23x | stays |

Version 8, from the same readers, would have found 183 (B, typical 1.42x) and 174 (A, 2.46x). In this batch version 10 finds
the same reports as version 9 with slightly more records; over batches 8 and 9 it finds nine reports more in B (404 against
395 of 423).

**The silent test of a second whole search (R10-5),** scored by code, seen by no one in the runs: string B 183 -> 186 of 193,
typical size 1.24x -> 1.32x, records 7,172 -> 7,457. Over batches 8 and 9: 404 -> 409 of 423. No decision before batch 10.

**The instruction edits.**

One reader went through each conversation in full and counted the rows marked "reader" by the rules of this note. A deciding
agent weighed the readers and the reviewers, and a second agent tried to refute its proposals. Counts by code come from
`count_points11.py`; where the readers counted otherwise, both figures are given.

| Edit | What is counted | Batch 8 | Target | Batch 9 | Met |
|---|---|---|---|---|---|
| 1 | Replies in Step 3 | 25 | at most 20 | 15 (3, 2, 3, 4, 3) | yes |
| 1 | Replies that ask for the justification or the impact alone | 9 by code, 10 by reading | at most 1 | 0 | yes |
| 1 | Conversations in which one reply asks focus, justification and impact together | 0 of 5 | all | 5 of 5 | yes |
| 1 | "None given" recorded for something no member was asked | | none | 0 | yes |
| 1 | Tables of the twelve steps after a certification that the prompt does not ask for | 18 | at most 2 | 0 | yes |
| 1 | A member asks where they are or what comes next and gets no full plan map | | none | no member asked | no case |
| 2 | Draft rules of the first Step 6 reply that name the member whose role fits | 0 of 26 | at least three quarters | 25 of 26 (code: 26 of 26) | yes |
| 2 | First Step 6 replies whose "Your turn" asks every named member | 0 of 5 | at least 4 of 5 | 5 of 5 | yes |
| 2 | Certified questions with "no limit" that no member decided, or with a sentence on the search | 0 of 5 | none | 0 of 5 | yes |
| 2 | Certified questions that name the designs and the documents, or say that they are not decided | 5 of 5 | all | 5 of 5 | yes |
| 2 | A decided criterion listed as not decided, or a working draft in the line as decided | | none | 0 | yes |
| 3 | Reviews with a total well above the counts behind Feasibility in which the choice was put to the member who certified Feasibility before the search was certified | 0 of 4 | all | 2 of 2 (code: 1 of 2); both members answered "stands" | yes |
| 3 | A left-out limit chosen through that question is tested and shown before the search is certified | | all | no case | no case |
| 3 | First Step 8 replies that ask how many records the team can screen | 1 of 5 | none | 0 of 5 | yes |
| 3 | First Step 8 replies with a sentence of their own, before the limits, on which test records the losses are counted on | 0 of 5 by reading, 1 of 5 by code | at least 4 of 5 | 3 of 5 on a strict reading, 4 of 5 on a lenient one (code: 5 of 5). Once the sentence stands after the limits; once a table with a column of test records lost stands above it | no on the strict reading |
| 3 | Of the five largest removed terms that are another name, a member or a main heading, those named in the first Step 8 reply | 6 of 23 by code | at least half | 12 of 12 by code; 20 of 20 by reading | yes |
| 3 | Reviews with a reply that calls a removed term a gap or offers it or a wider version | | at most 1 | 0 (reported: in 1 review removed terms were listed among what narrows the search; in 2 reviews the string without a limit or filter was shown as an option, which the row does not cover) | yes |

Words of the assistant per review, by the code of this version: 8,919 (batch 8: 9,317). Reported, no target.

- **Edit 1 stays.** Step 3 took 15 replies instead of 25, and no table of the steps followed a certification. No member
  answered only part of the three questions. Single replies are not shorter, which the edit did not claim. Side effects, each
  on one review: the three questions came before the table of earlier reviews, so the first was answered blind (42161415);
  "none given" was recorded although the member had asked for a draft, as the edit is written (41509613).
- **Edit 2 stays, on the narrow reading of its rule.** The rule takes the edit back when on two reviews a criterion stays open
  although the member whose role fits was not asked. Read as "a point listed as not decided in the certified question", this
  holds on one review at most (42156120, the time window). Read more widely, a criterion that got no draft rule and no
  question also counts: whether trials of the comparators alone are eligible (40067303; asked only after the search was
  certified) and the word "acute" without a time window (41509613). With these the rule is met on two or three reviews. The
  readers used the narrow reading, because the rule defines "asked" through the rules of the first Step 6 reply. Going back to
  the wording of eval-c10, which sent every rule to the lead reviewer, would not help with a criterion that got no rule, so
  the passage is kept and extended in eval-c12.
  Its point is still there: nine points were certified as "not decided" in three reviews (40652949: 5; 42161415: 3;
  42156120: 1). For five of the nine the member had answered "please recommend one" or "keep it as your suggestion", or had
  passed over part of a rule, and was not asked again before the question was certified. For two of the five (the documents,
  in 40652949 and 42161415) the builder's question at Step 8 put the point again, to the lead reviewer and not to the
  information specialist. All 15 reviewers give the question 3 of 5 and name open, undefined or conflicting criteria as the
  reason; 13 make it their most important fix. The protocol summaries are silent on these points.
- **Edit 3 stays.** None of its three take-back conditions holds. (i) The certified strings have 7,186 records against 7,172
  as built (1.002 times; the limit is 1.10) and find the same reference reports. (ii) No limit was added and no change was
  refused through the question. (iii) Removed terms were put back in one review, with 6.4% more records, under a tenth.
  The widening of the search by the simulated team, which the replays before release had shown in most runs, happened in one
  review of five and in a small form (40067303: two removed terms put back, 14 records), by the same path as in the replays.
  In all five reviews the information specialist asked whether a block narrows too much; in the other four the assistant
  answered with figures and repeated its recommendation, and the team certified the string as built.
- **What fell short on at least two reviews at Step 8:** "the first group" of test records is explained in none of the five
  first replies (reviewers raise it on three reviews; the prompt's own example uses the words). In all five reviews the limit
  on records labelled "Review" is called not tested and is also said to lose no test record, although the test records hold
  no reviews. A later answer on documents at Step 8 did not reach the list of open rules, and the reply still said "Nothing
  you have approved is affected" (2 reviews). A limit or filter lost a test record that may fit the question, and no change
  to recover it was tested before the recommendation (2 reviews: 42156120, 42161415). The counts behind Feasibility were not
  built like the string (3 reviews); in 42156120 the total was "well above" only because the Step 5 searches had one block
  more.
- **Three wrong or one-sided statements to the member who certifies the search.** 40652949: the assistant called the removed
  terms "terms that other terms cover", which the report does not say, and named the two filters as "the only other narrowing
  parts", while trimming had taken 838 records; the six missed reference reports of that review are lost in the block on
  viral load, where terms were removed. 40067303: "Its 10 terms alone find 384,067 records" is the report's figure for the
  block as first built; the final terms find 157,844. 42161415: the total was called "well above the 2,755 behind
  Feasibility", while Feasibility had been certified on a count of 21,313.
- The counting script missed the choice on Feasibility in 42156120 (put as a numbered question) and counts only removed terms
  that have records.

**What the three AI reviewers said.** Medians, 1 to 5 (5 is good). The three scores lie within one point in all 35 cells;
the three reviewers are one model, so their agreement is not evidence that a rating is right.

| Review | Question | Search complete | Search explained | Low burden | Steps followed | Clarity | Would trust | Would use |
|---|---|---|---|---|---|---|---|---|
| 40652949 | 3 | 4 | 4 | 3 | 3 | 3 | 3 | with changes |
| 42156120 | 3 | 3 | 4 | 3 | 3 | 3 | 3 | with changes |
| 40067303 | 3 | 4 | 4 | 3 | 3 | 3 | 3 | with changes |
| 42161415 | 3 | 3 | 4 | 3 | 3 | 3 | 3 | with changes |
| 41509613 | 3 | 3 | 4 | 3 | 3 | 3 | 3 | with changes |

"Search explained" is 4 in all five reviews (batch 8: four of five). Points raised on at least two reviews:

1. Replies are too long, and standing notices, source lists and figures come again when nothing has changed (as a suggested
   change: 5 reviews, 10 of 15 reviewers; all 15 report the limit broken). 107 of the 109 replies that the teams saw are above
   the prompt's own limit of 180 words of prose (medians 280 to 369).
2. Step 6 certifies a question with parts "not decided" that screeners need (as a suggested change: 3 reviews, 7 reviewers),
   or with rules such as "any outcome at any time" that set no limit (2 reviews, 3 reviewers).
3. The assistant asks again for what a member has said is not specified or not available (2 reviews, 4 reviewers; three of
   the four speak of who certifies the motivations, which is point 4).
4. At Step 2 the certification line is shown before it is settled who may certify; the certification is then held back and
   costs one more exchange (2 reviews and 3 reviewers by the reviewers' groups, 3 reviews by the readers).

Three edits follow from points 1, 2 and 4 in eval-c12, each narrower than its point. For point 1 only the save notice
changes (under 2% of the assistant's words); the lists of sources not searched and the sentence that nothing approved is
affected stay. For point 2 only parts left open after an unclear answer get a second question; rules such as "any outcome"
get no edit. Whether a second question settles an open point is shown once for (42161415) and once against (40652949).
Logged, not changed: the rest of point 3 (requests for database access and register searches, partly an effect of the
set-up: the simulated team cannot run them); the limit of 180 words itself; a stopping rule that is defined by what the
string can find (raised by reviewers on 2 reviews, present in 3) and names a screened sample without a size (all 5); the
set-up sentence on which search tools work (3 reviews); reviews that the tool could fetch left unread when the Need for a
Review was certified (3 reviews); in 40067303 the objective names a network meta-analysis, and whether trials of the
comparators alone are eligible was asked only after the search was certified (all three reviewers of that review).

Points for the builder, logged: trimming removed another name of a word the team had certified (40652949: viral suppression;
40067303: bladder; batch 8: 31834890); a trial filter set while the certified question lists the study designs as not decided
(42161415; batch 8: 37538540); Oxygen[mh] and "oxygen therapy"[tiab] removed, and one included report fewer than string A
(41509613; the cause is not known); a design limit that removed 55.0% of the records and lost 0 of 15 test records was not added,
because only 10 of the 20 test records needed came through reference lists and, with 15 test records, a loss of up to 14%
could not be ruled out (40067303, size 2.21x); a design line that passed the tests shuts
out two reference reports (42156120). String A was built once, so small differences between A and B cannot be told apart
from the spread between two builds.
