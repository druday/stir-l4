#!/bin/bash
# One arm of a whole-flow batch of training reviews, all given reviews in parallel.
# Usage: batch.sh C|A|P|T|O WORKCOPY VERSION LABEL PMID...
#   C = the whole conversation, Steps 1 to 11, to the protocol (strings B and C, protocol.md), A = the builder fed with the protocol summary (string A),
#   P = the same model without STIR-L4, asked plainly, T = the same model without STIR-L4, asked to be thorough (LABEL: baseline_m55, baseline_thorough_m55),
#   O = the ordinary request, a conversation with the simulated team, to the protocol (LABEL for example ordinary_m55_r1; protocol.md)
# After C and O, code looks for text of the registered record in the run (leak_registered.py); its line stands at the end of the line of the run.
# Records to hide (companion papers of the same review) are read from docs/companions.json; a review that was not checked there is refused.
K=$1; W=$2; VER=$3; L=$4; shift 4
. "$W/env.sh"
cd "$W/scripts" || exit 1
one() {
  B=$(python3 -c "
import json, sys
r = json.load(open('$STIRL4_PROJECT_EV/docs/companions.json'))['reviews'].get('$1')
print('MISSING' if not r or not r.get('read') else ' '.join(r['hide']))")
  if [ "$B" = MISSING ]; then echo "$1 $L: not started, companion papers were not checked"; return; fi
  X=""; if [ -n "$B" ]; then X="--block-pmid $B"; fi
  case $K in
    C) python3 run_full.py "$1" --version "../stirl4_versions/$VER" --label "$L" $X > "../runs/$1/$L.log" 2>&1;;
    A) python3 run_full.py "$1" --version "../stirl4_versions/$VER" --packet-arm "$L" $X > "../runs/$1/$L.log" 2>&1;;
    P) python3 run_baseline.py "$1" --ask plain --label "$L" > "../runs/$1/$L.log" 2>&1;;      # reads the records to hide itself
    T) python3 run_baseline.py "$1" --ask thorough --label "$L" > "../runs/$1/$L.log" 2>&1;;
    O) python3 run_ordinary.py "$1" --label "$L" > "../runs/$1/$L.log" 2>&1;;
    *) echo "$1 $L: unknown arm $K, nothing started"; return;;
  esac
  rc=$?
  LEAK=""; case $K in C|O) LEAK=" | leak check: $(python3 leak_registered.py "$1" --label "$L" 2>&1 | tail -1 | cut -c1-260)";; esac      # hits are read by a person
  echo "$(date -u +%H:%M) $1 $L: exit $rc | hidden: ${B:-none} | $(tail -1 "../runs/$1/$L.log" | cut -c1-260)$LEAK"
}
for p in "$@"; do one "$p" & done
wait
