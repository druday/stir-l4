# Calibration version eval-c8 (December 2026)

A calibration version on the `evaluation` branch only. `main` stays at release 1.0. This note was written and committed
before any review of batch 6 was run with it. Results are added in a later commit.

- **What changed:** the whole STIR-L4 conversation is now tested from Step 1 to the certified Search Strategy, not Step 8
  alone. The ten elements, 27 flows, two stocks, twelve steps and their order are unchanged. The search builder is v8,
  frozen in eval-c7.
- **Prompt text** (first change since eval-c4): one paragraph at the head of Step 8. It says that the PubMed string is
  built by the Step 8 builder from the certified question, that the assistant presents the builder's report once and does
  not rebuild it, and that rules (a) to (g) apply to any change the team asks for. The version label on line 1 is updated.
- **Whole-flow harness** (`eval/tools/whole_flow/`; it runs with the files of `eval/tools/step8_v8/` in the same
  `scripts` folder):
  - `run_full.py`: the conversation up to Step 8; a hand-over by code of the certified Review Objective and Research
    Question, and nothing else; the frozen builder; the builder's report back to the assistant; the conversation until a
    named team member certifies the Search Strategy.
  - `compare_full.py`: coverage of three strings per review. A = built from the protocol summary, as in earlier versions;
    B = built from the hand-over; C = certified in the conversation.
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

## Checks before the first run

- Two independent code reviews and one independent verification. The verification found that a message refusing to
  certify ("I cannot CERTIFY Search Strategy yet") was read as a certification. Now only a complete line at the start of a
  line counts. All 91 certification lines in past conversations of the two trial reviews are still read.
- A dry-run round without model or PubMed calls: complete runs, the failure states, resumes and refusals.
- Trial runs on 29183961 and 33591983 check that the scripts work. Both reviews helped to build earlier rules, so no
  figure from them is reported as a result.

## Limits

- Runs stop when the Search Strategy is certified. Steps 9 to 12 are not tested yet.
- The research team and the three reviewers are AI models, from the same model family as the assistant.
- One run per review.
- The reviewers rate the record of the session, not the coverage figures, which they are not given.
