# Calibration version eval-c8 (December 2026)

A calibration version on the `evaluation` branch only. `main` stays at release 1.0. This note was written and committed
before any review of batch 6 was run with it. Results are added in a later commit.

- **What changed:** the whole STIR-L4 conversation is now tested from Step 1 to the certified Search Strategy, not Step 8
  alone. The ten elements, 27 flows, two stocks, twelve steps and their order are unchanged. The search builder is v8,
  frozen in eval-c7.
- **Prompt text** (first change since eval-c4):
  - One paragraph at the head of Step 8. It says that the PubMed string is built by the Step 8 builder from the certified
    question, that the assistant presents the builder's report once and does not rebuild it, and that rules (a) to (g)
    apply to any change the team asks for.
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

## Checks before the first run

- Two independent code reviews and one independent verification. The verification found that a message refusing to
  certify ("I cannot CERTIFY Search Strategy yet") was read as a certification. Now only a complete certification at the
  start of a line or after a finished sentence counts. All 91 certification lines in past conversations of the two trial
  reviews are still read. A second independent check of the fixes found five smaller gaps, which were closed.
- A dry-run round without model or PubMed calls: complete runs, the failure states, resumes and refusals.
- Trial runs on 29183961 and 33591983 check that the scripts work. Both reviews helped to build earlier rules, so no
  figure from them is reported as a result.

## Limits

- Runs stop when the Search Strategy is certified. Steps 9 to 12 are not tested yet.
- The research team and the three reviewers are AI models, from the same model family as the assistant.
- In batch 6, coverage cannot be compared directly with the eval-c7 results on the same reviews, because the models
  differ.
- One run per review.
- The reviewers rate the record of the session, not the coverage figures, which they are not given.
