# Rule on protected terms (--protect-share): changes of 23 December 2026

State: ready for a live test build. Not frozen. Everything below was tested offline only: no PubMed call, no model.
All paths are under work/e18/. The files as they were before this work are in
work/e18/before/, and the differences in
work/e18/final_diffs/.

## 1. The rule as built

A term protected only because it is one of the team's own words, or as the heading of a further part of a concept's name, is
tested for removal like any other term when it brought at least 10% of the joined records. Never tested: the best-matching
heading of each concept, the main word of each concept (in any truncation), and the last term of a block. It goes only if every
test record is still found without it and, for a text word, no test record would then rest on headings alone.

One fact the wording does not show: a main word that nothing protects (not one of the team's own words, and under the bar of
every reader and 90% of the test records) is no protected term. The ordinary pass tests it as version 10 does, and can remove
it. See open point 1.

## 2. Changed files

### work/e18/scripts/step8_v11.py
sha256 920c7415df66b5757523a7d02bfb4795d2944f2f65e87189fa469a657066ecb5
- Decision of the study lead: the main word of every concept, as R8-2 works it out, is never tested, whether or not it meets
  the bar, and neither is the same word under another truncation in its block (`never_tested`). Why: the main word is the route
  to records that have no subject headings yet, which the stored test records cannot show.
- Reviewer's fix 1: `--protect-share` is refused without r82, r84 and r85, before any PubMed call. Why: without r85 a validation
  record could be lost, and without r82 no main word is fixed.
- Reviewer's fix 2: with the rule on, a protected term that is not fixed and was written in two forms has its cost measured
  again (one PubMed count each), as version 10 does for a term that is not protected. Why: its stored cost was measured beside
  its own second form and is 0, so it could never reach the share. The result records these under `v11.costs_measured_again`
  as [concept, term, stored cost, cost measured]. With the switch off the line decides as before.
- Note 1: R10-2 (--spelling) does not add again a term the rule removed, in any written form.
- Note 2: the fixed terms are kept by concept and term (`never_tested` gives {(concept, term): reason}, `pays` takes the
  concept). A heading that is the main heading of one concept is tested where it stands in the block of another.
- Unchanged: the result file is still step8_v10.json, the log and the label still say v10, and without the switch the script
  writes what step8_v10.py writes.

### work/e18/scripts/run_full.py
sha256 bbccf605f1bde22fda2581eefe116067df77fab91b4ee61e3322093e2dd13728
- `protected_lines`: with a key v11 in the result, the sentence "Never removed, because they are the team's own words ..." is
  replaced by three lines written from the builder's record: protected and never tested; protected and not tested (under 10%);
  protected and tested, with those REMOVED, each with the records it added, the sentence that the team can ask for any of them
  to be put back, and those kept and why. Without the key the sentence of version 10 is printed word for word.
  Against the draft: lists are not cut short, a term is looked up in its own concept, the number in brackets is explained, a
  main word under another ending is named as such, the share is printed as written (12.5%, not 12%), and a result that records
  a term as removed and still holds it refuses the report.
- `rule_facts`, the line on the main word of each concept (old line 1114): a main word that is not in the final search is now
  named with the reason on record: removed in part 6, standing in the search in another written form, or not in the final
  search. The same for a main word that was not added because a broader term covered it, when that term is gone. Why: the
  report said only "was already in the block" for main words the pass had removed. I wrote "was removed in part 6", not the
  reviewer's "removed again", for a word that was never added.
- `protect_value` and two checks, as drafted: `load_config` refuses a configuration in which the switch,
  report.thresholds.protect_share and the sentence in report.pruning_rule do not go together; `builder_report` refuses a
  result made with another share than the configuration has.

### work/e18/scripts/compare_full.py
`settings()` gets `protect_share` (reviewer's fix 4). Why: strings A and B must come from the same rules. Consequence: a string
A built without the rule is not scored beside a string B built with it.

### work/e18/scripts/shadow.py
Reviewer's fix 4. A string of version 10 or 11 is rebuilt by step8_v11.py. The comparison strings no_near and no_sure keep
`--protect-share` when the run used it, and a new string no_protect is built without it.

### work/e18/scripts/builder_config.json
Now configuration 14 (builder-config-14), written by
work/e18/patch_config14.py.
- Step 8 stage: step8_v11.py, switches end with `--protect-share 0.1`. pipeline_name and pipeline_script: pipeline_v11.
- report.written_for.script: step8_v11.py. report.thresholds.protect_share: 0.1.
- report.pruning_rule: four sentences added. They follow the draft, corrected by the reviewer's fix 3 and the decision. The
  draft's "The main heading and the main word of each concept are never removed" is not there, because it is not true of the
  code: see open point 1. The text says instead which three kinds of protected term are never tested, and that a main word
  that is not protected is tested like any other term.
- report.rule_sentences.r84: "A protected word that was tested is kept for the same reason, whatever it adds."
- _note, report._note, _shadow_copies_note: name version 11 and say that configuration 14 is not frozen.
- Pins (stage_sha256): pipeline_v11.sh and step8_v11.py in place of pipeline_v10.sh and step8_v10.py, and run_full.py renewed.
- Left for the freeze, as the draft says: step8_result (step8_v10.json), labels.step8 (ensemble_v10), the arm A labels.

### New in work/e18/scripts/
- pipeline_v11.sh: pipeline_v10.sh with the step 8 line of configuration 14 and its comments.
- builder_config_v10.json: configuration 13 as it stood, with only its pin of run_full.py renewed. Not asked for. Why: a result
  built without the rule is refused under configuration 14, so a version 10 build needs its own configuration to be reported or
  resumed, as versions 8 and 9 have.

Not changed: step8_v10.py and pipeline_v10.sh (the same bytes as in work/e17/scripts/).

### Tests and helpers in work/e18/
- patch_config14.py: makes configuration 14 from 13 and refreshes the pins of both configurations. Run it again after any
  change to a pinned file; then only the pins change.
- replay_terms.py: follows the decision and the key by concept; prints the check asked for and the terms whose cost only a
  live build can measure.
- test_offline_fake.py: also runs step8_v11.py with `--protect-share 0`; gives the replay the costs of the stand-in run.
- review_test.py: the reviewer's made-up reviews, brought to the rule after the decision. Its six findings are now checks that
  the fault is gone. Review 5 is new (a main word under the bar). The test as the reviewer ran it is before/review_test.py; it
  stops against the new code, because the two functions it calls changed their form.
- final_report_check.py, final_shadow_check.py, final_live_dry.py: new checks (configuration and report, shadow.py, the live
  command with the stand-in).
- tests/: the five tests of work/e17/tests/, pointed at e18/scripts.
- docs/ and protocol_rating/build.py: copies from e17, which test_rate_protocols.py needs beside the scripts folder.
- tmp_fake/, tmp_final/, tmp_tests/, review_tmp/: working folders of the tests. final_*_out.txt: what the tests printed.

## 3. Removals in the replay, per review

`python3 replay_terms.py 0.10`, 49 stored builds of epoch 2: 9 protected terms removed in 9 reviews; no other removal changes
in any build. Records are those the joined blocks lose without the term.

| Review | Removed | Records | Share | Written again, because the removed term had covered them |
|---|---|---|---|---|
| 35236664 | vaccination[tiab] | 57,388 | 39.9% | |
| 32404325 | "Diabetes Mellitus"[mh] | 2,203 | 11.5% | |
| 38596615 | fluoroquinolone*[tiab] | 109 | 12.8% | |
| 41171824 | seizure*[tiab] | 7,929 | 14.4% | anti-seizure[tiab] |
| 42360746 | "Neoplasms, Cystic, Mucinous, and Serous"[mh] | 2,603 | 29.6% | |
| 39802306 | deliver*[tiab] | 1,326 | 14.6% | delivery[tiab] |
| 42156120 | reproduc*[tiab] | 699 | 12.1% | |
| 41509613 | oxygen[tiab] | 1,034 | 63.0% | thirteen oxygen phrases and oxygen[ti] |
| 40686690 | Autoimmunity[mh] | 2,889 | 12.1% | |

No longer removed: children[tiab] in 40929171 (1,326 records, 28.5%) and Africa*[tiab] in 38152414 (447 records, 12.9%). Both
are now "never tested: main word". 40929171 is as stored in every term. Of the challenger's ten removals nine remain; the
tenth was Africa*[tiab].

Not known offline: six protected terms in five builds were written in two forms and are not fixed. Their stored cost is 0 and a
live build measures it: 39513185 "Extreme Heat"[mh]; 40212046 "Rheumatic Diseases"[mh]; 39378035 Physical Fitness[mh] and
"physical activit*"[tiab]; 31585960 "predictive value"[tiab]; 40652949 "HIV Infections"[mh]. In the stand-in run, on made-up
costs, five of the six were removed (all but Physical Fitness[mh]): the stored test records do not hold them if they reach 10%.

## 4. Tests, as they printed

Run from work/e18/ with STIRL4_NCBI_KEYFILE=/dev/null.

- `python3 test_offline_fake.py` (all 49 stored builds, PubMed replaced by a stand-in): "rule off: step8_v11.py, without the
  switch and with --protect-share 0, writes what step8_v10.py writes in 49 of 49 builds (result file and string byte for byte,
  file list, log with the times left out, manifest without the script hash and the end time)"; "rule on: step8_v11.py ran to
  its end in 49 builds; protected terms that are fixed or brought at least 10%: 193, same outcome in the replay: 193"; exit 0.
- `python3 replay_terms.py --check`: "rule off: the replayed pass gives the stored removals and R8-4 decisions in 49 of 49 builds".
- `python3 replay_terms.py 0.10`: "builds 49; protected terms at or over 10%: never tested 34, tested 15, removed 9 in 9
  reviews; other removals change in 0: none"; "Removed 9; the nine: yes; reviews with other changes: none".
- `python3 replay_terms.py 0.10 --from-final`: the same nine.
- `python3 review_test.py 80` (made-up reviews and 80 random ones, seven sets of switches): "checks passed 72, failed 0;
  findings 0". It holds the made-up cases for fix 1, fix 2 and the two notes, each with "switch off: the same as version 10".
- `python3 final_report_check.py`: "checks passed 30, failed 0" (both configurations accepted, pins, refusals, the report of all
  49 stand-in results).
- `python3 final_shadow_check.py`: "checks passed 12, failed 0". `python3 final_live_dry.py`: "checks passed 7, failed 0".
- Reports of the 49 stored version 10 results, old run_full.py under configuration 13 against the new one under
  builder_config_v10.json (final_report_regression_out.txt): the same text in 46 of 49. The three others differ in one line
  each, the line on main words: hospital*[tiab] (39379104), dying[tiab] (31013279) and psychological*[tiab] (31981539) now
  read "was already in the block, and was removed in part 6".
- tests/check_harness_guard.py and tests/check_harness_guard2.py: exit 0, output the same as the stored output of e17.
- tests/check_harness_test_rules.py: "cases 16 bad 0 | stored hand-overs rebuilt 62 the same 62". tests/test_h_test_rules.py:
  "cases 44 bad 0 | stored hand-overs rebuilt 62 the same 62". The stored outputs say 81: my copies read the hand-overs of
  live/epoch2/runs and live/epoch3/runs only.
- tests/check_fairness_t_rules.py: exit 0, three of its five cases run, each "parsed 1 bad []". The two others read a
  transcript in a review folder outside the two training folders and were not run.
- scripts/test_rate_protocols.py: "54 checks passed".
- `python3 -m py_compile` on step8_v11.py, run_full.py, compare_full.py, shadow.py, replay_terms.py, test_offline_fake.py,
  review_test.py, patch_config14.py, the three final_*.py and the five tests: all compiled. `sh -n pipeline_v11.sh`: ok.

## 5. Live test build of one stored build

Stage step 8 of configuration 14, on a copy of the stored builder root. Nothing stored is overwritten: the copy goes to
e18/builds/, the copied version 10 build is moved aside inside the copy, and the builder refuses a folder that exists.

```
S=work
P=35236664
test ! -e $S/e18/builds/$P && mkdir -p $S/e18/builds \
 && cp -Rp $S/live/epoch2/runs/$P/full_eval-c12_e2/builder_root $S/e18/builds/$P \
 && mv $S/e18/builds/$P/runs/$P/ensemble_v10 $S/e18/builds/$P/runs/$P/ensemble_v10_stored \
 && . $S/live/epoch2/env.sh && cd $S/e18/scripts \
 && python3 -c "import sys, runpy; sys.path.insert(0, '.'); import run_stirl4 as R; R.EV = sys.argv[1]; sys.argv = sys.argv[2:]; runpy.run_path(sys.argv[0], run_name='__main__')" \
    $S/e18/builds/$P step8_v11.py $P strands_v6 optional_v6 ensemble_v10 --rules frozen --fix-errors --no-reviews --documents documents_v9 --near 0.75 --near-limit 0.03 --limit-sure 0.1 --spelling --covered --protect-share 0.1 \
    2>&1 | tee $S/e18/builds/$P/step8_v11_live.log
```

- Result: $S/e18/builds/$P/runs/$P/ensemble_v10/step8_v10.json (key `v11`), final_plan.txt and manifest.json. The stored build
  for comparison: $S/e18/builds/$P/runs/$P/ensemble_v10_stored/.
- The builder report of the live build: `STIRL4_NCBI_KEYFILE=/dev/null python3 $S/e18/final_report_check.py report $S/e18/builds/$P $P`
- What to expect: the lines of the review in $S/e18/final_replay_out.txt, and the builder's log line that begins "R11-1:".
- Environment: $S/live/epoch2/env.sh sets STIRL4_PROJECT_EV and STIRL4_NCBI_KEYFILE (the key file; step 8 needs the second).
- For three stored runs a further record was hidden from the builder. Set it before the command, or R9-2 counts that record
  among the near records: `export STIRL4_EXTRA_BLOCK=31096447` for 33591983; `30219089` for 32437700; `39672580` for 42161415.
  For every other review the variable must be unset.
- The rate lock for PubMed is a file in the system temp folder unless STIRL4_EUTILS_LOCK is set. Leave it unset while another
  batch is running, so that both share the lock (files under live/epoch3 were changing while I worked). Set it to a path in
  e18/builds/ only when nothing else runs and every write must stay in e18.
- The same steps and arguments were run with the stand-in in e18/tmp_final/live_dry/ (final_live_dry.py): the stage ran to its
  end, the copied version 10 build and the stored run did not change, and a second build into the same folder was refused.
- Suggested first builds: 35236664 (the largest removal); 41509613 (oxygen[tiab], thirteen phrases written again); and
  40652949 or 39378035 (cost measured again). 40929171 no longer differs from version 10.

## 6. Open points before the freeze

1. Main words that nothing protects. 32 of the 103 main words in the 49 builds are not protected, and the ordinary pass of
   version 10 removed five of them in four stored builds: hospital*[tiab] (39379104, 38,859 records), dying[tiab] (31013279,
   1,754), psychological*[tiab] and Africa*[tiab] (31981539, 1,790 and 562), randomized[tiab] (42156120, 835, added by R8-2
   and removed again). I left this as in version 10, because the task expects no other change in the replay, and the report
   now says so. The reason given for the decision applies to these words too. If the lead wants every main word kept, it is one
   condition in the pass, and these four strings then differ from version 10.
2. A main word that was not added because a broader term of the block covers it. That broader term is fixed only when it is
   the same word under another truncation (emulat*[tiab] for emulation[tiab] in 42156120, the only case in the 49 builds). A
   broader term of another kind could be removed by the rule; the report then says so.
3. Six terms whose cost only a live build can measure (section 3). Build those five reviews live before the freeze.
4. The report offers to put a word back. The builder has no switch for that. I did not check what the prompt of the run tells
   the assistant to do when a team asks; a search of
   work/e17/release/STIR-L4_prompt_v1.0.txt for "put back" found nothing.
5. String A of a whole-flow batch built without the rule is not scored beside a string B built with it. String A needs a new
   build and a new label at the freeze. Labels, the name of the result file and the arm A labels still say v10.
6. 10% is taken of the stored total of the joined blocks. The terms a removed term had covered are written again and take back
   part of the saving (41509613).
7. A term is protected by its text, as in version 10. Only the list of fixed terms is by concept.
8. The rule was specified on training builds that had been scored. Nothing here is an unbiased test, and nothing was run live.
9. builder_config_v9.json and builder_config_v8.json had pins that did not match their files before this work (run_stirl4.py,
   score_run.py, run_full.py). I did not touch them.

## 7. One slip

A recursive search for a sentence in e18/scripts walked two folders of a review outside the training folders
(scripts/arms/40040862_new_1 and scripts/arms/40040862_old_1) and printed four file names. No content was read. After that I
searched only the top-level files.

## 7. After the second review (same day)

- Fault 1 (a main word that nothing protects): settled as built. Such a word is tested and can be removed exactly as in
  version 10; the new rule removes no main word and protects none that version 10 did not. Reason: version 10's handling was
  measured on all 49 builds, and fixing these words would put back large terms (hospital*[tiab], 38,859 records) for no
  known gain. The two failing checks of review2_test.py (cases 1b and 2b) state this choice; they are expected.
- Fault 2 (main word inside a broader word): applied in `never_tested` of step8_v11.py; the broader chosen term is fixed too.
  The report line and report.pruning_rule say "or a broader word that holds it". review_test.py follows.
- Fault 3 (false "0 records"): applied in `protected_lines` of run_full.py; a never-tested term written in two forms is
  printed as "not measured", with one explaining sentence. final_report_check.py reads the new form.
- Note on the name `r` in rule_facts: renamed to `rr`.
- Pins renewed by patch_config14.py. Files as they were before these edits: before2/.
- Tests after the edits: final_report_check.py 30 passed, 0 failed; review_test.py 80: 72 passed, 0 failed;
  review2_test.py 205 passed, 2 failed (the two of fault 1); test_offline_fake.py: off = version 10 in 49 of 49;
  tests/*.py exit 0; test_rate_protocols.py 54 passed.
- Live test builds: live_build.sh (copies only, into builds/), scored by score_builds.py.

## 8. After the check of eval-c17 (four checkers, 23 December 2026)

- Report, part 6: the never-tested line now says "a broader word that stands in the block in place of a main word that was not added"
  (the old words "a broader word that holds it" were not true of a block that holds both: live build 34752479 tested orthostatic[tiab]).
  report.pruning_rule says the same.
- Report, part 6, after the REMOVED terms: the offer "The team can ask for any of them to be put back" is gone (the prompt says what the
  member decides); the line now says that a term which a removed word had covered is written in the search again and that its count was
  taken while the removed word was still in the search (live build 41509613: oxygen[tiab]).
- Report, limits: the sentence "The builder did not get the rule on documents" is printed only for a recommended rule whose label names
  documents, or for rule 5 when its label names no other point.
- run_full.py reads "this protocol" as the name of the whole protocol (PROTOCOL_NAME), and raises the flag limit_untested_pubmed_error
  when a decision of the result holds an error (PubMed refused the words of a limit in its first test). A PubMed error in the second,
  ordered test of a limit still leaves no decision and no flag, as in version 10: for the freeze.
- Live, a removal can change what the rule on near records decides for later terms (35236664: five headings and cancer*[tiab]); the
  offline replay cannot show this. In 41509613 twelve oxygen phrases and oxygen[ti] stood under oxygen[tiab].
- Not changed: a broader word that stands in place of a main word is never tested, whatever it costs (no stored build has such a case).

## 9. After batch 2 (eval-c18, 24 December 2026)

- step8_v11.py, R11-2 (only with --protect-share, so that the script without the switch stays version 10): a proposed limit whose words
  begin with NOT is no longer tested. The builder joins a limit with AND, and PubMed reads "AND NOT x" as "AND x" (four counts on
  24 December 2026: 858 records; with "AND NOT (review[pt])" 163; with "NOT (review[pt])" 695; with "AND (review[pt])" 163). The test was
  therefore of the opposite limit: in 39379104 (eval-c17) the report said that a limit of no reviews "loses 53 of 53 test records", and
  that figure went to the team and into the protocol. 1 of 18 stored builds of epoch 3 had such a limit (none of the 49 of epoch 2); it was not added in that build either.
  The test is on the first word inside any opening brackets ("(NOT x)" is dropped by PubMed in the same way; a word such as Notch is
  not caught). The decision now reads: not added and not tested, "its words begin with NOT, and the test joins a limit to the search
  with AND, which PubMed does not read as leaving records out, so it would measure the opposite limit"; the report writes "Words
  proposed" before such a limit, not "Words tested" (run_full.py, pinned in both configurations).
  Test: tests/not_limit_test.py adds five made-up limits to a stored element list and shows the decisions with the switch off and on.
  The stage before the builder (run_optional.py) still stores a figure of the opposite limit for such a limit in optional.json; no
  script passes it on. Its join is for the freeze.
  The right join (a space in place of AND) is left for an offline replay: a limit tested rightly could be added beside the fixed limit on
  records labelled Review, which no batch has scored.
- Looked at and not changed, the form of the trial filter: on eleven stored certified strings of ten training reviews the fixed form
  finds 748 included reports with 43,856 records, the completed form 755 with 53,105 (21% more records for 7 more reports), and no
  filter 779. The rule that chooses the form (the completed form when the fixed one loses over 5% of the development records) stays.
- Looked at and not changed: the 10% of the rule on protected terms is taken of the blocks as first joined. In batch 2 that bar was
  higher than the whole final string in three builds, and the rule tested one term in five builds and removed none. Measuring the 10%
  on the final string needs an offline replay first (the stored costs at joining do not predict the test on the final string).
