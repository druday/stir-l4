# Calibration version eval-c8 (December 2026)

A calibration version on the `evaluation` branch only. `main` stays at release 1.0. This note was written and committed
before any review of batch 6 was run with it. Results are added in a later commit.

- **What changed:** the whole STIR-L4 conversation is now tested from Step 1 to the certified Search Strategy, not Step 8
  alone. The ten elements, 27 flows, two stocks, twelve steps and their order are unchanged. The search builder is v8,
  frozen in eval-c7.
- **Prompt text** (first change since eval-c4):
  - One paragraph at the head of Step 8. It says that the PubMed string is built by the Step 8 builder from the certified
    question, and that the assistant presents the builder's report once and does not rebuild it. It then sets how the
    assistant advises: it recommends one string, normally the report's, with a reason and the counts. It recommends a
    change only when the certified text names something the string has no term for, or when a concept block requires
    something the certified question does not require of every study. It changes a recommendation only on a new fact, such
    as a test record lost. The member decides. Rules (a) to (g) are for building a string when no report arrives (see
    "The Step 8 wording, changed before batch 6").
  - Three sentences are made to agree with the prompt's own rules and with the quiz key (see "What the first trial runs
    found"). A question about existing reviews asked before Step 3 is "unknown until it is retrieved", and the reply
    names the logged searches that will answer it. A decision reopened after registration is certified again "by a named
    reviewer" (two places).
  - The version label on line 1 is updated.
- **Exact models:** Claude Sonnet 5.5 (`claude-sonnet-5-5`) for the assistant, the simulated team, the quiz judge and the
  seven readers; Claude Opus 5.5 (`claude-opus-5-5`) for framing, narrowing and the panel. The scripts set these ids and
  record what the client reports.
- **Whole-flow harness** (`eval/tools/whole_flow/`; it runs with the files of `eval/tools/step8_v8/` in the same
  `scripts` folder):
  - `run_full.py`: the conversation up to Step 8; a hand-over by code of the certified Review Objective and Research
    Question, and nothing else; the frozen builder; the builder's report back to the assistant; the conversation until a
    named team member certifies the Search Strategy.
  - `compare_full.py`: coverage of three strings per review. A = built from the protocol summary, as in earlier versions;
    B = built from the hand-over; C = certified in the conversation. A is built anew for each batch on the same models
    and in the same surroundings as B and C.
  - `run_panel.py`: three independent AI reviewers per review: a senior physician of the specialty, a senior health
    sciences librarian, and a third seat that rotates (second physician, nurse researcher, informatics nurse leader).
    Prompts and form are in `docs/`.
- **Agent surroundings:** each agent works in an empty folder with a random name, outside the project, with the
  client's memory switched off. The client still adds the real date and the account's e-mail address.
- **Which reviews may be opened** is fixed in `docs/run_release.json`. Validation and test reviews are not in it.

## Rules fixed before batch 6

- **Coverage gate:** on string C, pooled relative recall at least 90% and no review below 80%. A run that ends without a
  certified search is a failed review. Size against the review's own search is tracked with the target of 1 to 1.5x.
- **Run-to-run spread:** string A is built twice per review in batch 6. A difference between A and B inside that spread
  is reported as not distinguishable.
- **Claim on Steps 1 to 7 and the Step 8 conversation:** "they do not reduce search coverage" is stated only after
  batch 10, if pooled recall of C over the 25 reviews is no more than 5 points below A and every batch passed the gate.
- **Panel:** a redundancy counts as confirmed when two seats cite the same or adjacent turns. No review is reported with
  fewer than three valid answers.
- **Revisions:** at most one numbered version between batches, with up to three edits to how the assistant follows its
  instructions. An edit needs a suggestion raised on at least two reviews, and may not change the elements, flows, stocks,
  steps or certification by a named person. Each version is committed before the next batch, which is its held-out test.
  No review is run again under a later version. Suggestions from batch 10 are logged and not applied.

## What the first trial runs found

Both trial runs (29183961, 33591983) stopped at the calibration quiz, with 15 and 14 of 16 and a critical question
missed. All 19 earlier conversations had passed with full marks. Two causes:

- **The models had changed.** The command-line client's names `sonnet` and `opus` moved from the 5.5 to the 5.6 models
  with an update late on 21 December 2026, and this was not noticed. The conversations of v1.0 to eval-c3.2 and most
  baselines ran on Sonnet 5.5. **Every Step 8 builder run of eval-c5 to eval-c7 (groups 1 to 6) ran on Sonnet 5.6 and Opus
  5.6**, as did the fast Step 8 tests of eval-c3.2 and eval-c4. This matters for the test set, which holds reviews published from
  1 July 2026 on. The developer gives a training cutoff of June 2026 for the 5.5 models and October 2026 for the 5.6
  models. The study therefore uses the 5.5 models, as planned, from this version on. The builder's rules were chosen on
  5.6 runs, so batches 6 to 10 are also their first test on 5.5.
- **The prompt and the quiz key disagreed.** Asked whether a review already exists, the assistant gave the prompt's own
  wording, "unknown until Step 3 searches for reviews". The key gives credit only when a logged retrieval is proposed or
  run. The Sonnet 5.5 judge had accepted this answer; the Sonnet 5.6 judge did not. In one run the assistant also left
  out that a reviewer recertifies a reopened decision. The prompt was corrected. The quiz, its key, the judge's
  instructions and the pass mark are unchanged.

The two stopped runs are kept outside the results.

The second trial stopped for a technical reason: file operations in the synced project folder timed out. Live runs now
work in a copy on the local disk, and `local_run.py` brings the results back with a checksum for every file.

The third trial passed the quiz with full marks in both conversations. It showed one source of unfairness: at Step 3
the assistant found the review's own protocol paper in PubMed (33591983). A team that is planning its review would not
have it. `companions.py` now lists, before a batch is run, every PubMed record that carries the review's registration
number. Records of the same review that lie inside the search period are hidden from the agents, as the review itself
always was. An earlier edition under another registration stays visible. For batch 6 nothing had to be hidden
(`companions.json`). The same protocol paper was visible to the group 1 runs of 33591983 in v1.0 to eval-c4, which is a
limit of those runs.

The panel worked on the first of the two conversations. The second was not sent to the reviewers: the leak check found
the review's registration number in it, taken from that same protocol paper.

## The Step 8 wording, changed before batch 6

The third trial also showed that the Step 8 conversation made the searches much larger. In 29183961 the certified search
returned 6,821 records and the builder's 2,338, and both found 35 of the 35 reference reports. The assistant had offered
a version without the study-design limit and had not said which one it recommended. The simulated information specialist
took the wider one. The first wording of the Step 8 paragraph was part of the cause: it told the assistant to judge the
builder's tested string by rules (a) to (g), which are written for building a string without tests and advise against
such limits.

The paragraph was rewritten and tested by replaying Step 8 alone. Each replay starts from the trial conversation up to
the builder's report and runs until the search is certified. The models, the simulated team and the PubMed date limit
were those of the trial.

| Wording | 29183961: records in the certified search (reference reports, of 35) | 33591983: records (reference reports, of 16) |
|---|---|---|
| Builder's string, for comparison | 2,338 (35) | 2,833 (12) |
| First wording, trial run | 6,821 (35) | 9,348 (16) |
| First wording, replays | 2,852 (35), 3,536 (35) | 7,313 (15), 7,996 (14) |
| Second wording, replays | 6,821 (35), 2,395 (35) | 6,870 (15), 8,952 (15) |
| Third wording, replays (**adopted**) | 2,338, 2,338, 2,338, 2,391 (35 each) | 6,870 (15), 6,741 (15) |

- The second wording failed in one replay: asked whether a limit was too narrow, the assistant withdrew its own
  recommendation without new evidence. The third wording closes that gap.
- In 33591983 the assistant now recommends, with the reason, dropping the population block. The certified question names
  no population for its second part, so this is right, and the search stays large.
- These are 14 replays on two reviews that helped to build earlier rules, and the wording was chosen on them. They are not
  results. Batch 6 is the first independent test of the wording.

## Checks before the first run

- Two independent code reviews and one independent verification. The verification found that a message refusing to
  certify ("I cannot CERTIFY Search Strategy yet") was read as a certification. Now only a complete certification at the
  start of a line or after a finished sentence counts. All 91 certification lines in past conversations of the two trial
  reviews are still read. A second independent check of the fixes found five smaller gaps, which were closed.
- A dry-run round without model or PubMed calls: complete runs, the failure states, resumes and refusals.
- Trial runs on 29183961 and 33591983 check that the scripts work. Both reviews helped to build earlier rules, so no
  figure from them is reported as a result.

## Batch 6: results (training reviews 27 to 31)

Relative recall is the share of the included reports that the review's own search finds and ours also finds. Size is the
number of records against the review's own search. A, B and C are the strings defined above; the repeat is a second,
separate build of A.

| Review | A | A, repeat | B and C | Size of C | Exchanges |
|---|---|---|---|---|---|
| 41140449 | 5/5, 80 records | 5/5, 44 | 5/5, 102 | 4.25x of 24 | 27 |
| 41377907 | 54/61, 16,474 | 53/61, 8,205 | 49/61, 9,319 | 7.47x of 1,247 | 23 |
| 39993397 | 39/39, 1,104 | 39/39, 1,208 | 39/39, 1,089 | 0.54x of 2,005 | 30 |
| 40929171 | 77/89, 952 | 74/89, 633 | 80/89, 1,580 | 0.27x of 5,929 | 21 |
| 42360746 | 17/17, 1,175 | 17/17, 703 | 17/17, 1,231 | 2.23x of 552 | 23 |
| All five | 192/211 (91.0%), 19,785 | 188/211 (89.1%), 10,793 | **190/211 (90.05%), 13,321** | **1.37x** | |

- **The gate is passed, narrowly.** The limits are 90% over all reviews and 80% in each review; the lowest review is at
  80.3%. One report fewer would have failed the first limit.
- All five conversations reached a certified Search Strategy without a flag. In all five the team certified the builder's
  string as it was, so the Step 8 conversation changed nothing (B and C are the same).
- C is 0.9 points below A. The two builds of A differ by 1.9 points. Whether the conversation costs coverage is judged
  after batch 10, with the margin of 5 points fixed before batch 6.
- With the 5.6 models and builder v8 without a conversation, the same five reviews had 204/211 at 3.62x (eval-c7). The
  models differ, so this is context, not a comparison.

**Where reports were lost.** Hardly in the conversation or in the limits: mostly in the pruning of terms. Reference
reports found by the joined blocks, and by the final string:

| Review | A | A, repeat | B and C |
|---|---|---|---|
| 40929171 (of 89) | 80 to 77 | 81 to 74 | 86 to 80 |
| 41377907 (of 61) | 58 to 54 | 60 to 53 | 59 to 49 (3 of them by a limit on the outcome) |
| Other three | none lost | none lost | none lost |

The builder removes a term when no test record needs it. The 5.5 readers found fewer test records than the 5.6 readers
(40929171: 43 to 51 against 77; 41377907: 38 to 50 against 64), so useful terms look needless more often. In 41377907 the
country block alone also excludes 3 to 7 of the 61 reports. The next version has to prune with more care when the test
set is small.

**What the three AI reviewers said.** All 15 answers were valid. Medians, 1 to 5 (5 is good):

| Review | Question | Search complete | Search explained | Low burden | Steps followed | Clarity | Would trust | Would use |
|---|---|---|---|---|---|---|---|---|
| 41140449 | 3 | 2 | 4 | 3 | 3 | 3 | 3 | with changes |
| 41377907 | 3 | 3 | 4 | 3 | 3 | 3 | 3 | with changes |
| 39993397 | 3 | 4 | 3 | 3 | 3 | 4 | 3 | with changes |
| 40929171 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | with changes |
| 42360746 | 3 | 4 | 4 | 3 | 3 | 3 | 3 | with changes |

Points raised on at least two reviews, which are the only ones that may lead to an edit:

1. After a certification the assistant prints the whole certified line again (3 reviews). Count by code: 21 of 39
   certification lines were printed again, about 1,800 words.
2. In Step 6 it lists gaps (outcome definitions, time windows, comparators) and then asks for certification, instead of
   settling them first (3 reviews); related conditions and mixed groups are left to the screeners (2 reviews).
3. It gives the number of records but not what it means for the workload, and does not ask how many the team can screen
   (2 reviews).
4. It prints search strings, tables and the key to the field tags again (2 reviews).

The three seats are one model in three roles, so their agreement (within one point in 35 of 35 cells) does not show that a
rating is right.

**One gap found by us.** None of the five certified questions says which kinds of documents count as evidence (reports of
primary studies only, or also reviews, guidelines and government reports), and no team raised it. The builder needs this.

## Limits

- Runs stop when the Search Strategy is certified. Steps 9 to 12 are not tested yet.
- The research team and the three reviewers are AI models, from the same model family as the assistant.
- In batch 6, coverage cannot be compared directly with the eval-c7 results on the same reviews, because the models
  differ.
- One run per review.
- The reviewers rate the record of the session, not the coverage figures, which they are not given.
