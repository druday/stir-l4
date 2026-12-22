"""Diagnostic: for a merge-v4 string built from cached readers, what each chosen term adds to the FINAL ANDed string.

Code only (no LLM). For every chosen term x: records the final string loses without x (delta_records) and the
development / validation records it loses (delta_dev, delta_val). Writes <run>/marginal_v4.json.
Usage: python3 diag_marginal.py PMID RUN_LABEL
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_stirl4 as R, run_strands as S, merge_v4 as M4

pmid, label = sys.argv[1], sys.argv[2]
d = f"{R.EV}/runs/{pmid}/{label}"
frame = json.load(open(f"{d}/frame.json")); readers = json.load(open(f"{d}/readers.json"))
cap = R.cap_date(pmid); pm = S.PM(cap.replace("-", "/"), {pmid})
log = lambda m: print(f"[{R.now()}] {pmid} {m}", flush=True)
mf = f"{d}/merge_v4_diag.json"
if os.path.exists(mf): m = json.load(open(mf))
else:
    m = M4.merge4(frame, readers, pm, log, S.COCHRANE_RCT if M4.is_design(frame.get("design")) else None)
    json.dump(m, open(mf, "w"), indent=1, default=list)
ids = [c["id"] for c in frame["concepts"]]
chosen = {c: [x for x in m["stats"][c]["terms"] if x.get("chosen")] for c in ids}
design = S.COCHRANE_RCT if m.get("design_filter") else None
bq = lambda xs: "(" + " OR ".join(f"({x['term']})" for x in xs) + ")"
def string(ch): return " AND ".join(bq(ch[c]) for c in ids) + (f" AND {design}" if design else "")
T = m["pooled_test_set"]; dev, val = set(m["development"]), set(m["validation"])
total = pm.count(string(chosen)); H = pm.hits(string(chosen), T)
log(f"final {total} records, dev {len(H & dev)}/{len(dev)}, val {len(H & val)}/{len(val)}")
rows = []
for c in ids:
    for x in chosen[c]:
        if len(chosen[c]) == 1: continue
        ch = dict(chosen); ch[c] = [y for y in chosen[c] if y is not x]
        q = string(ch); n = pm.count(q); h = pm.hits(q, T)
        rows.append({"concept": c, "term": x["term"], "why": x["chosen"], "votes": x["votes"], "records": x["records"],
                     "delta_records": total - n, "delta_dev": len((H - h) & dev), "delta_val": len((H - h) & val)})
rows.sort(key=lambda r: -r["delta_records"])
json.dump({"total": total, "dev_found": len(H & dev), "val_found": len(H & val), "terms": rows}, open(f"{d}/marginal_v4.json", "w"), indent=1)
for r in rows[:25]:
    log(f"  {r['concept']} {r['term'][:50]:50s} +{r['delta_records']:6d} rec, dev {r['delta_dev']}, val {r['delta_val']}, votes {r['votes']}, {r['why'][:30]}")
