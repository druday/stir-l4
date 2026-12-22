#!/bin/sh
# STIR-L4 Step 8 builder v8, one review: Opus frame -> 7 Sonnet strand readers -> merge v4 -> narrowing elements
# proposed from the protocol (Opus) -> step8_v8.py --rules frozen (code decides on narrowing and pruning; rules in its docstring).
# The frame, readers, merge and proposed elements are those of v6 and v7 (same labels), so the versions can be built from one
# strand run and differ by the Step 8 rules alone.
# Usage: sh pipeline_v8.sh PMID   (writes runs/PMID/strands_v6, strands_v6_merged, optional_v6, ensemble_v8)
set -e
P=$1; H=$(cd "$(dirname "$0")" && pwd); RUNS="$H/../runs/$P"; cd "$H"
[ -s "$RUNS/strands_v6/merge.json" ] || python3 run_strands2.py "$P" --label strands_v6 --merge v4 --no-judges --reader-prompt v6
[ -s "$RUNS/strands_v6/merge_v4_diag.json" ] || cp "$RUNS/strands_v6/merge.json" "$RUNS/strands_v6/merge_v4_diag.json"
[ -s "$RUNS/strands_v6/marginal_v4.json" ] || python3 diag_marginal.py "$P" strands_v6
[ -s "$RUNS/optional_v6/optional.json" ] || python3 run_optional.py "$P" strands_v6 merge_v4_diag.json --label optional_v6
python3 step8_v8.py "$P" strands_v6 optional_v6 ensemble_v8 --rules frozen
echo "$P pipeline v8 done"
