#!/bin/sh
# STIR-L4 Step 8 builder v9, one review: Opus frame -> 7 Sonnet strand readers -> merge v4 -> narrowing elements
# proposed from the protocol (Opus) -> the packet question (three Sonnet calls: does the packet say that the review will
# include documents other than reports of primary studies?) -> step8_v9.py --rules frozen --fix-errors --no-reviews --near 0.75 --near-limit 0.03 --limit-sure 0.1 (version 8
# with an empty PubMed error object no longer read as an error, with records typed "Review" left out unless the packet
# question says yes, and with terms kept whose own records are at least 0.75 times as rich in near records
# (similar articles of two or more test records) as the string and that add under 3% of the records;
# with a limit accepted only when all test records make us 90% sure that it loses under 10% of the relevant records;
# the same as --rules frozen9, spelled out because run_full.py reads the rules from this line).
# The frame, readers, merge and proposed elements are those of v6 to v8 (same labels and scripts), so the versions can be
# built from one strand run and differ by the Step 8 rules alone.
# Usage: sh pipeline_v9.sh PMID   (writes runs/PMID/strands_v6, strands_v6_merged, optional_v6, documents_v9, ensemble_v9)
set -e
P=$1; H=$(cd "$(dirname "$0")" && pwd); RUNS="$H/../runs/$P"; cd "$H"
[ -s "$RUNS/strands_v6/merge.json" ] || python3 run_strands2.py "$P" --label strands_v6 --merge v4 --no-judges --reader-prompt v6
[ -s "$RUNS/strands_v6/merge_v4_diag.json" ] || cp "$RUNS/strands_v6/merge.json" "$RUNS/strands_v6/merge_v4_diag.json"
[ -s "$RUNS/strands_v6/marginal_v4.json" ] || python3 diag_marginal.py "$P" strands_v6
[ -s "$RUNS/optional_v6/optional.json" ] || python3 run_optional.py "$P" strands_v6 merge_v4_diag.json --label optional_v6
[ -s "$RUNS/documents_v9/documents.json" ] || python3 packet_documents.py "$P" --label documents_v9
python3 step8_v9.py "$P" strands_v6 optional_v6 ensemble_v9 --rules frozen --fix-errors --no-reviews --documents documents_v9 --near 0.75 --near-limit 0.03 --limit-sure 0.1
echo "$P pipeline v9 done"
