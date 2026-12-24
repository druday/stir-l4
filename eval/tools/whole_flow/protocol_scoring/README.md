# Scoring and analysis of the protocols

These scripts score the protocols and searches of the study and compare the two arms. `commands.sh` runs them in order, with the numbers below. They need the study harness, which holds `rate_protocols.py`, and its run folders.

1. **Search scores and leaks** (harness scripts, PubMed). `leak_registered.py` looks for passages of the registered text in the runs. `score_run.py` and `score_baseline.py` run the searches again and count the included reports they find.
2. **`score_set.py`** checks every run, copies the protocols under neutral names and starts `rate_protocols.py`: once beside the registered text and once without it.
3. **`score_fit_set.py`** starts `fit_check.py` for every protocol. Part 1 asks ten questions on whether the decisions fit together, and lists contradictions and open points. Part 2 looks up stated facts in the record of the run. The words for the readers are in `docs/fit_form_v1.json`.
4. **`second_reading.py`** lets another model read each counted contradiction and invented fact again. It also draws 20 entries for a person.
5. **`clean_report.py`** counts, by arm, what the readers were shown and what the sorter placed in no field.
6. **`make_protocol_table.py`** joins everything into one table, one line per run, and stops when something is missing or does not fit. **`analyse_protocols.py`** writes `results.json` and `results.md` by the analysis plan.

`docs/coverage.json` shows, for made-up data, how often the 95% interval holds the true value.

**Two numbers.** Contradictions and invented facts are given twice: as counted by the first reading, and as confirmed by the second. Both readings are by AI models. No person has checked them.

**Tests.** `fit_check.py --selftest` and the files `test_*.py` run without a model. The files `stand_in_*.py` take the place of the model there. `make_faults.py` plants known faults in a protocol, to see whether the form finds them.

**When written.** The scripts were finished after the validation runs had begun and before any validation protocol was scored.
