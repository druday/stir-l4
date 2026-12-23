# Epoch 2: the whole training set once more, on version eval-c12

Decided by the author on 23 December 2026, after the results of batch 10 were known. Written and committed before the first run
of epoch 2.

**Order of work.** (1) Epoch 2 on all 50 training reviews. (2) One more revision, if epoch 2 shows that it is needed. (3) That
version is frozen. (4) Validation on 20 reviews. (5) Test on 30 reviews. Until (3) no file of a validation or test review is opened.

**Why.** Version eval-c12 has met four training reviews. The others were run with earlier versions, and the first 26 never had a
whole conversation that was scored. Epoch 2 shows one version on all 50.

**What epoch 2 cannot show.** Every one of these reviews has been used to make STIR-L4. The figures are development results and no
evidence for new reviews. A gain after another revision on the same reviews can be mere fit; only validation can tell.

## What is run

- One fresh whole conversation per review with eval-c12 (commit dd23d4e, prompt sha256 81121475d3df...), same simulated team, same
  builder version 10, same models (claude-sonnet-5-5, claude-opus-5-5), same date limits and hidden companion papers. No result of
  an earlier run is given to it. Label `full_eval-c12_e2`.
- No run without STIR-L4 and no build from the protocol summary alone.
- Three AI reviewers rate every conversation, as before.
- A run that stops for a technical reason is repeated, and the stop is reported. A run that ends without a certified search is a
  failed review.

## What is reported, whatever it shows

- Reference and included reports found, size against the review's own search (typical size = geometric mean), reviews under 80%, reviews
  above 1.5x, failed runs: for all 50, and apart for reviews 1 to 31 (which shaped the rules of the builder) and 32 to 50.
- For the 24 reviews of batches 6 to 10, beside the first run. The four reviews of batch 10 were run twice on the same version and show
  how much two runs differ.
- The gate as before: pooled relative recall at least 90%, no review below 80%.

**Change of the size target, 23 December 2026, 18:30 UTC, by the author.** The target for the size of a search is now up to 2 times the
review's own search (before: 1 to 1.5 times), because records can be screened with the help of AI. The change was made during epoch 2,
when 20 of the 50 reviews were scored and 18 of them counted: typical size 2.10x, 10 of 18 above 1.5x. It was made before any
validation run and holds for epoch 2, validation and test. It is a target and no pass mark, as before. The number of reviews above
1.5x is still reported beside the number above 2x, so that a reader can apply the earlier target.

## Rules for the revision (eval-c13)

- Readers go through all 50 conversations and all traces of missed reports. A change needs the same cause in at least five reviews, or in
  three if it costs reference reports or doubles the records. It must be general: no word of it may name or fit one topic.
- The architecture stays: elements, flows, stocks, variables, the twelve steps, the designs of Step 7.
- At most five changes in all, to the prompt or to the rules of the builder. Shorter is better than longer.
- Guard against fit. The reviews are split by training rank into odd and even places. A change to the builder's rules is tested by code
  on the stored builds of epoch 2 and is kept only if, in each half on its own, it loses no more than 0.5 points of pooled relative
  recall and improves recall or typical size in at least one half. A change to the prompt is tested on replays of at least four
  conversations, from both halves, and is kept only if the replays show the intended behaviour and no new harm.
- If no change passes, eval-c12 is frozen as it is.

## Validation and test: the comparison with an ordinary request

Fixed on 23 December 2026, before any validation run. The exact words are in `eval/tools/whole_flow/scripts/run_ordinary.py` and
`eval/tools/whole_flow/docs/researcher_prompt_ordinary_v1.md`. This section was amended on the same day, after eight trial conversations
on four training reviews (nothing was scored) and a check by three independent AI reviewers. The opening request was not changed. The
rules of the simulated team were: in the first trials it had skipped the model's questions and turned down its offers to test the
search, which held the ordinary request back. In the later trials it answered them.

- **New arm, "ordinary request".** The same model without STIR-L4. A person says that they want to plan a systematic review on this topic
  and gives the same registered details that the simulated team has. The model is told that it may ask questions. The same simulated
  team answers, with the same knowledge and the same rules for judging a search; the instructions on steps and certificates are left
  out. No word on STIR-L4, on steps, on being thorough or quick. Same PubMed tools, date limit and hidden papers.
- In both arms the team asks one question about the search: whether the string covers every part of the objectives and condition, and
  whether any block narrows it more than the protocol requires. Many people would not ask this, so the arm may be stronger than an
  everyday request. The number of reviews in which the string changed after the question is reported.
- If the model offers to test or improve its search, the team says yes once.
- The conversation ends when the team accepts the plan, or after 20 exchanges. A fixed message then asks for the final search as one
  string, and once more if the reply does not hold exactly one code block. That string is scored, also after 20 exchanges; the number of
  such runs is reported.
- A run that stops for a technical reason, or in which a model other than the study's was used, is repeated, and the stop is reported.
  This holds for every arm. A run that gives no string is a failed review: no report found, no size.
- The main figure of every arm, STIR-L4 included, is the final string without its date lines (score_baseline.py), because the tools
  apply the date limit. The figure for the string as given is reported beside it.
- It is the main comparison, by the author's decision of 23 December 2026. The earlier plan named the thorough request.
- **The thorough request stays as a second comparison and is reported beside it.** On the training reviews it found as many reports as
  STIR-L4. Leaving it out after that was seen would hide an unfavourable result. The one-message plain request is no longer run.
- Two independent runs per review and arm, in validation and in test. The mean of the two is the result of a review; the difference
  between them is reported.
- The command-line tool listed a tool that can ask a newer model ("advisor") in the runs up to and including epoch 2. No record checked
  shows its use. It is switched off for all arms from validation on.
- In validation only faults of the software may be repaired, and every repair is reported. The test is run once, on the version that
  validation used, with such repairs.
