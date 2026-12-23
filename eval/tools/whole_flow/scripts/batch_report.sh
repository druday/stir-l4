#!/bin/bash
# After the runs of a batch: coverage of the three strings, three reviewers per conversation (in parallel), the batch report.
# Usage: batch_report.sh WORKCOPY LABEL BATCHNUMBER PMID...
W=$1; L=$2; N=$3; shift 3
. "$W/env.sh"
cd "$W/scripts" || exit 1
python3 compare_full.py "$@" --label "$L" > "../compare_batch$N.txt" 2>&1 &
for p in "$@"; do python3 run_panel.py "$p" --label "$L" > "../runs/$p/panel_$L.log" 2>&1 & done
wait
sed -n '/Whole-flow coverage/,$p' "../compare_batch$N.txt"
for p in "$@"; do tail -1 "../runs/$p/panel_$L.log" | cut -c1-400; done
python3 run_panel.py --batch "$@" --label "$L" --batch-number "$N" 2>&1
