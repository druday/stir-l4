"""Scores the comparison arm (the same model without STIR-L4) of some reviews: as given, and without its date lines. One fixed rule for the second figure: a part of the string, joined by AND at
the outermost level or in a bracket, that holds nothing but dates is taken out (date_lines.py; the study's PubMed tool applies the date limit itself; two runs of batch 6 failed on such a line alone).
If the rule cannot take a date out, the string without it is written by hand into runs/<pmid>/<LABEL>/string_no_dates.txt. That string is scored, and marked dates_by_hand.
Usage: python3 score_baseline.py WORKCOPY LABEL PMID...   Writes WORKCOPY/runs/<pmid>/<LABEL>/score_baseline.json"""
import json, os, subprocess, sys
W, L, P = os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3:]
from date_lines import no_dates
def one(p):
    sys.path.insert(0, f"{W}/scripts"); import run_stirl4 as R, run_strands as S, score_run as SR
    d = f"{W}/runs/{p}/{L}"; q = SR.last_block(open(f"{d}/final_plan.txt").read()); man = json.load(open(f"{d}/manifest.json")); pm = S.PM(man["pubmed_cap"].replace("-", "/"), set(man["blocked_pmids"]))
    inc = sorted({r["pmid"] for r in json.load(open(f"{W}/data/extraction/{p}/pubmed_matches.json"))["reports"] if r.get("pmid")}); s2, gone = no_dates(q) if q else (None, []); e = pm.es(q) if q else {}
    hand = f"{d}/string_no_dates.txt"; by_hand = bool(q) and os.path.exists(hand)
    if by_hand: s2, gone = " ".join(open(hand).read().split()), ["taken out by hand"]
    s = json.load(open(f"{W}/runs/{p}/scores.json")); ex = (s.get("arms", s).get("executed") or {}); ref = [] if p in ("34752479", "37965432", "38596615") or "missed" not in ex or ex.get("label") == "not reproducible" else sorted(set(inc) - set(ex["missed"]))
    r = {"pmid": p, "string": q, "failed": bool(man.get("failed") or not q), "failure_state": man.get("failure_state"), "flags": man.get("flags"), "pubmed_errors": e.get("errorlist"), "pubmed_warnings": e.get("warninglist"),
         "records": int(e["count"]) if q else None, "found": sorted(pm.hits(q, inc)) if q else [], "date_parts": gone, "included": len(inc), "ref": ref, "benchmark": s.get("size_benchmark"), "outside": s.get("size_outside_target"), "pubmed_calls": man.get("pubmed_calls")}
    r.update(string_no_dates=s2, dates_by_hand=by_hand, records_no_dates=pm.count(s2) if gone else r["records"], found_no_dates=sorted(pm.hits(s2, inc)) if gone else r["found"]); json.dump(r, open(f"{d}/score_baseline.json", "w"), indent=1)
    f = lambda k: len(set(r[k]) & set(ref)); print(p, f"ref {f('found')}/{len(ref)} -> {f('found_no_dates')}/{len(ref)} | included {len(r['found'])}/{len(inc)} -> {len(r['found_no_dates'])} | records {r['records']} -> {r['records_no_dates']} | benchmark {r['benchmark']} | dates {gone} | failed {r['failed']} {r['flags']} | PubMed errors {r['pubmed_errors']}", flush=True)
if len(P) == 1: one(P[0])
else:
    from concurrent.futures import ThreadPoolExecutor
    def go(p): x = subprocess.run([sys.executable, "-B", __file__, W, L, p], capture_output=True, text=True); return x.stdout + ("" if x.returncode == 0 else p + " FAILED " + x.stderr[-400:])
    with ThreadPoolExecutor(8) as ex: [print(x.strip(), flush=True) for x in ex.map(go, P)]
