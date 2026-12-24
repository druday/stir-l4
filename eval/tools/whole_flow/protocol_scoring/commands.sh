#!/bin/bash
# Scoring and analysis of the validation runs, step by step. One step at a time; read what it says before the next one:
#   bash commands.sh 1        search scores, and the look for registered text (PubMed, no model)
#   bash commands.sh 2        quality score: check without any call, then the ratings
#   bash commands.sh 3        fit, contradictions, open points and invented facts (only after the form and the scripts are public)
#   bash commands.sh 4        second reading of the counted contradictions and invented facts, by another model
#   bash commands.sh 5        what the cleaning took out and what is left, by arm (only when steps 2 to 4 are done)
#   bash commands.sh 6        table and analysis (no model, no PubMed)
# Words after the number go to the script of the step, for example  bash commands.sh 2 --read names.txt  or  bash commands.sh 6 --repair SHA=REASON
#
# Exit codes of steps 2 to 4: 0 done. 1 refused before the start, nothing was asked. 2 done, but some answers are refused for good (go on) or wait for a
# person (then --read, see score_set.py). 3 stopped for a technical reason or a usage limit: the same line again; nothing is asked twice.
#
# THE LIST OF STOPS ($STOPS) is kept by hand from the first run on. Header: review_pmid,arm,run,state,reason  (arm: stirl4 or plain; run: 1 or 2)
#   repeated     one line for each restart after a technical stop      invalid     one line for each run that was not valid and was run again
#   given up     stopped a fourth time (needs three lines 'repeated')  no search   a run whose search PubMed refuses
#   hits read    what leak_registered.py found in this run has been read, and it is no leak
# Step 6 compares it with set_log.jsonl and the folder runs_stopped. A run whose record says builder_failed or builder_report_refused is a technical stop:
# name it with its arm in the report, with what was done.
# The folder of the runs is given first:  export LIVE=/folder/of/the/runs   (it holds env.sh, scripts/, docs/run_release.json, runs/ and set_log.jsonl)
[ -n "$LIVE" ] || { echo "export LIVE=/folder/of/the/runs first"; exit 1; }
TOOLS=${TOOLS:-$(cd "$(dirname "$0")" && pwd)}; X=$TOOLS/scripts; FORM=$TOOLS/docs/fit_form_v1.json
OUT=${OUT:-${LIVE}_rating}; STOPS=${STOPS:-${LIVE}_stops.csv}      # beside the folder of the runs
. "$LIVE/env.sh" || exit 1; EV="$STIRL4_PROJECT_EV"
[ -f "$STOPS" ] || echo "review_pmid,arm,run,state,reason" > "$STOPS"
P=$(python3 -B -c 'import json,sys; print(*[r["pmid"] for b in json.load(open(sys.argv[1]))["batches"] if b["use"]=="validation" for r in b["reviews"]])' "$LIVE/docs/run_release.json") || exit 1
L="full_eval-c20_r1 full_eval-c20_r2 plain_m55_r1 plain_m55_r2"
step=$1; shift

case "$step" in
1)  cd "$LIVE/scripts" || exit 1
    for l in $L; do for p in $P; do python3 -B leak_registered.py $p --label $l || echo "NOT READ $p $l"; done; done
    for p in $P; do python3 -B score_run.py $p > /dev/null || echo "NOT SCORED $p"; done
    for l in $L; do python3 -B score_baseline.py "$LIVE" $l $P; done
    echo "Next: read every run with 'to read' above 0 (its leak_registered.json) and write 'hits read' into $STOPS, or the run is invalid and is repeated."
    ;;
2)  python3 -B $X/score_set.py --live "$LIVE" --registered "$EV/protocol_rating/registered" --out "$OUT" --stops "$STOPS" --check "$@" &&
    python3 -B $X/score_set.py --live "$LIVE" --registered "$EV/protocol_rating/registered" --out "$OUT" --stops "$STOPS" ${TEST_RATER:+--test-rater "$TEST_RATER"} "$@"
    ;;
3)  python3 -B $X/score_fit_set.py --live "$LIVE" --out "$OUT" --form "$FORM" --check "$@" &&
    python3 -B $X/score_fit_set.py --live "$LIVE" --out "$OUT" --form "$FORM" ${TEST_CHECKER:+--test-checker "$TEST_CHECKER"} "$@"
    ;;
4)  python3 -B $X/second_reading.py --live "$LIVE" --out "$OUT" --form "$FORM" --check "$@" &&
    python3 -B $X/second_reading.py --live "$LIVE" --out "$OUT" --form "$FORM" ${TEST_READER:+--test-reader "$TEST_READER"} "$@"
    # OUT/for_a_person holds 20 entries for a person who may read them later. Give a copy of that folder only: the files beside it name the arm.
    ;;
5)  python3 -B $X/clean_report.py --scripts "$LIVE/scripts" --set "$OUT" --out "$OUT/shown.json"
    ;;
6)  for f in table.csv results/results.json results/results.md; do [ ! -f "$OUT/$f" ] || mv "$OUT/$f" "$OUT/$f.old"; done    # when this step is refused, nothing older stands under these names
    python3 -B $X/make_protocol_table.py --set validation --release "$LIVE/docs/run_release.json" --sets "$EV/docs/set_description_reviews.csv" --runs "$LIVE/runs" --rating "$OUT" \
        --label stirl4:1=full_eval-c20_r1 --label stirl4:2=full_eval-c20_r2 --label plain:1=plain_m55_r1 --label plain:2=plain_m55_r2 \
        --stops "$STOPS" --log "$LIVE/set_log.jsonl" --form "$FORM" --read-counts "$OUT/fit_second_reading.csv" --out "$OUT/table.csv" "$@" &&
    python3 -B $X/analyse_protocols.py "$OUT/table.csv" --set validation --stops "$STOPS" --out "$OUT/results"
    ;;
*)  echo "give a step from 1 to 6"; exit 1;;
esac
code=$?; echo "step $step: exit code $code"; exit $code

# HOW LONG, with 80 protocols and six calls at a time (figures of the builders' tests, not measured on validation):
#   step 2  160 ratings x about 5.2 calls = about 830 calls, about 25 minutes
#   step 3  80 x (about 3.05 + 2.4) = about 440 calls, about 25 minutes
#   step 4  at most 160 calls (one for each protocol and kind that has a counted entry), a few minutes: 20 calls took 43 seconds
#   step 1  no model call; the time of the PubMed searches was not measured
