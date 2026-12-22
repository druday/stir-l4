#!/bin/sh
# STIR-L4 Step 8 builder v6, one review: Opus frame -> 7 Sonnet strand readers -> merge v4 -> narrowing elements
# proposed from the protocol (Opus) -> step8_v6.py (code decides on narrowing and pruning; rules in its docstring).
# Usage: sh pipeline_v6.sh PMID   (writes runs/PMID/strands_v6, strands_v6_merged, optional_v6, ensemble_v6[_devfloor])
set -e
P=$1; H=$(cd "$(dirname "$0")" && pwd); RUNS="$H/../runs/$P"; cd "$H"
[ -s "$RUNS/strands_v6/merge.json" ] || python3 run_strands2.py "$P" --label strands_v6 --merge v4 --no-judges --reader-prompt v6
cp "$RUNS/strands_v6/merge.json" "$RUNS/strands_v6/merge_v4_diag.json"
[ -s "$RUNS/strands_v6/marginal_v4.json" ] || python3 diag_marginal.py "$P" strands_v6
[ -s "$RUNS/optional_v6/optional.json" ] || python3 run_optional.py "$P" strands_v6 merge_v4_diag.json --label optional_v6
python3 step8_v6.py "$P" strands_v6 optional_v6 ensemble_v6
echo "$P pipeline v6 done"
