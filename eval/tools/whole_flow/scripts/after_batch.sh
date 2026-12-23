#!/bin/bash
# Waits for the runs of a batch and then does everything that code and the reviewers can do, independent parts at the same time.
# Usage: after_batch.sh WORKCOPY LABEL_C LABEL_A BATCHNUMBER PMID...      (the scripts are those of WORKCOPY/scripts)
# Results: WORKCOPY/after/  report.txt (coverage, reviewers, batch report), counts.txt, counts10.txt, counts11.txt, counts12.txt, shadow_A.txt, shadow_C.txt, second.txt, baseline.txt, trace_<pmid>.txt, arms.txt, summary.txt
W=$1; C=$2; A=$3; N=$4; shift 4
. "$W/env.sh"; cd "$W/scripts" || exit 1
O="$W/after"; mkdir -p "$O"; : > "$O/summary.txt"
say() { echo "$(date -u +%H:%M:%S) $1" >> "$O/summary.txt"; }
while pgrep -f "batch.sh [CAPTO] $W " > /dev/null; do sleep 10; done
say "runs ended"
for p in "$@"; do
  for l in "$C" "$A" baseline_m55 baseline_thorough_m55; do if [ ! -s "../runs/$p/$l/final_plan.txt" ]; then say "NO STRING: $p $l"; fi; done
  if grep -q "Steps 9 to 11 to the protocol" "../runs/$p/$C/manifest.json" 2> /dev/null && [ ! -s "../runs/$p/$C/protocol.md" ]; then say "NO PROTOCOL: $p $C"; fi
done
bash batch_report.sh "$W" "$C" "$N" "$@" > "$O/report.txt" 2>&1 &
python3 count_points.py "$W/runs" "$C" "$@" > "$O/counts.txt" 2>&1; say "counts exit $?"
python3 count_points10.py "$W/runs" "$C" "$@" > "$O/counts10.txt" 2>&1; say "counts of the edits of eval-c10 exit $?"
python3 count_points11.py "$W/runs" "$C" "$@" > "$O/counts11.txt" 2>&1; say "counts of the edits of eval-c11 exit $?"
python3 count_points12.py "$W/runs" "$C" "$@" > "$O/counts12.txt" 2>&1; say "counts of the edits of eval-c12 exit $?"
(python3 shadow.py run "$W" "$A" "$@" > "$O/shadow_A.txt" 2>&1; say "shadow A exit $?") &
(python3 shadow.py run "$W" "$C" "$@" > "$O/shadow_C.txt" 2>&1; say "shadow C exit $?") &
wait
say "report, reviewers and shadow strings done"
(python3 second_shadow.py run "$W" "$C" "$A" "$@" > "$O/second.txt" 2>&1; say "second search exit $?") &      # needs the scores that the report wrote
for l in baseline_m55 baseline_thorough_m55; do python3 score_baseline.py "$W" $l "$@" >> "$O/baseline.txt" 2>&1 & done
for p in "$@"; do python3 trace_missed.py "$W" "$p" "$C" "$A" > "$O/trace_$p.txt" 2>&1 & done
wait
python3 arms_table.py "$W" --string "$C=certified string" --string "$A=builder on the protocol summary" --detail > "$O/arms.txt" 2>&1; say "arms table exit $?"
for l in A C; do if [ $l = A ]; then x=$A; else x=$C; fi; python3 shadow.py table "$W" "$x" "$@" > "$O/shadow_${l}_table.txt" 2>&1; done
say "all done"; cat "$O/summary.txt" "$O/report.txt" "$O/counts.txt" "$O/counts10.txt" "$O/counts11.txt" "$O/counts12.txt" "$O/arms.txt" "$O/shadow_A_table.txt" "$O/shadow_C_table.txt" "$O/second.txt" | cut -c1-600
