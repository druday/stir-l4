"""Pass check for a calibration group (rule in calibration/pass_rule.md).

Usage: python3 group_gate.py LABEL PMID [PMID ...]   e.g. python3 group_gate.py fast_eval-c4 33591983 29183961
Reads runs/<pmid>/scores.json (score_run.py must have been run). Prints one row per review and the verdict.
"""
import json, os, sys
EV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
label, pmids = sys.argv[1], sys.argv[2:]
rows, n, d, rec, bench, ok = [], 0, 0, 0, 0, True
rec_t = bench_t = 0  # size target: without reviews marked size_outside_target
for p in pmids:
    s = json.load(open(f"{EV}/runs/{p}/scores.json")); v = s["arms"].get(label)
    ex = json.load(open(f"{EV}/runs/{p}/executed_pubmed.json"))
    if not v: rows.append((p, "not run")); ok = False; continue
    b = s.get("size_benchmark")
    if ex["label"] == "not reproducible" or not v.get("relative_ref_n"):
        rows.append((p, f"reported only (executed search not reproducible): {v['recall_n']} of {s['n_included_indexed']} absolute, {v['n_retrieved']} records")); continue
    rr = v["relative_recall_n"] / v["relative_ref_n"]
    n += v["relative_recall_n"]; d += v["relative_ref_n"]; rec += v["n_retrieved"]; bench += b
    out = bool(ex.get("size_outside_target"))
    if not out: rec_t += v["n_retrieved"]; bench_t += b
    flag = "" if rr >= 0.80 else "  <80%"
    if rr < 0.80: ok = False
    rows.append((p, f"{v['relative_recall_n']}/{v['relative_ref_n']} ({rr:.0%}){flag}; {v['n_retrieved']} records vs {b} ({v['n_retrieved']/b:.2f}x)" + ("  [size outside target]" if out else "")))
for r in rows: print(*r)
pooled = n / d if d else 0
size = rec_t / bench_t if bench_t else 0
ok = ok and pooled >= 0.90  # recall is the gate; size is a tracked target (pass_rule.md, update 2026-12-22)
print(f"POOLED relative recall {n}/{d} ({pooled:.0%}); records {rec_t} vs benchmark {bench_t} ({size:.2f}x, target 1 to 1.5x) -> recall gate {'PASS' if ok else 'FAIL'}")
