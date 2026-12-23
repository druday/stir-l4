"""Scores the comparison arm (the same model without STIR-L4) of some reviews: as given, and without its date lines. One fixed rule for the second figure: a part of the string, joined by AND at
the outermost level, that holds nothing but dates and date tags is taken out (the study's PubMed tool applies the date limit itself; two runs of batch 6 failed on such a line alone).
Usage: python3 score_baseline.py WORKCOPY LABEL PMID...   Writes WORKCOPY/runs/<pmid>/<LABEL>/score_baseline.json"""
import json, os, re, subprocess, sys
W, L, P = os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3:]
TAG = r"\[(dp|pdat|dcr|crdt|cdat|edat|mhda|dcom|lr|ppdat|epdat|date - [a-z]+)\]"
DATE = re.compile(rf"""^\(*\s*(["“”]?\d{{4}}(/\d{{1,2}}(/\d{{1,2}})?)?["“”]?\s*({TAG})?\s*(:|TO)?\s*)+(["“”]?(3000|present)["“”]?\s*({TAG})?)?\s*\)*$""", re.I)
def parts(s):   # the outermost AND parts, with the operator before each
    out, d, q, cur, i = [], 0, False, "", 0
    while i < len(s):
        ch = s[i]
        if ch == '"': q = not q
        elif not q: d += (ch == "(") - (ch == ")")
        m = re.match(r"\s+(AND|NOT|OR)\s+", s[i:]) if not q and d == 0 else None
        if m: out.append(cur); out.append(m.group(1)); cur = ""; i += m.end(); continue
        cur += ch; i += 1
    return out + [cur]
def no_dates(s):
    s = " ".join(s.split()); t = parts(s)
    if len(t) == 1 and s.startswith("(") and s.endswith(")"): t = parts(s[1:-1])
    keep = [t[0]]; gone = []
    for op, x in zip(t[1::2], t[2::2]):
        if op == "AND" and DATE.match(x.strip()) and re.search(TAG, x, re.I): gone.append(x.strip())
        else: keep += [op, x]
    if op_first := (len(t) > 2 and DATE.match(t[0].strip()) and re.search(TAG, t[0], re.I) and t[1] == "AND"): gone.append(t[0].strip()); keep = keep[2:]
    return " ".join(x.strip() for x in keep), gone
def one(p):
    sys.path.insert(0, f"{W}/scripts"); import run_stirl4 as R, run_strands as S, score_run as SR
    d = f"{W}/runs/{p}/{L}"; q = SR.last_block(open(f"{d}/final_plan.txt").read()); man = json.load(open(f"{d}/manifest.json")); pm = S.PM(man["pubmed_cap"].replace("-", "/"), set(man["blocked_pmids"]))
    inc = sorted({r["pmid"] for r in json.load(open(f"{W}/data/extraction/{p}/pubmed_matches.json"))["reports"] if r.get("pmid")}); s2, gone = no_dates(q) if q else (None, []); e = pm.es(q) if q else {}
    s = json.load(open(f"{W}/runs/{p}/scores.json")); ex = (s.get("arms", s).get("executed") or {}); ref = [] if p in ("34752479", "37965432", "38596615") or "missed" not in ex or ex.get("label") == "not reproducible" else sorted(set(inc) - set(ex["missed"]))
    r = {"pmid": p, "string": q, "failed": bool(man.get("failed") or not q), "failure_state": man.get("failure_state"), "flags": man.get("flags"), "pubmed_errors": e.get("errorlist"), "pubmed_warnings": e.get("warninglist"),
         "records": int(e["count"]) if q else None, "found": sorted(pm.hits(q, inc)) if q else [], "date_parts": gone, "included": len(inc), "ref": ref, "benchmark": s.get("size_benchmark"), "outside": s.get("size_outside_target"), "pubmed_calls": man.get("pubmed_calls")}
    r.update(string_no_dates=s2, records_no_dates=pm.count(s2) if gone else r["records"], found_no_dates=sorted(pm.hits(s2, inc)) if gone else r["found"]); json.dump(r, open(f"{d}/score_baseline.json", "w"), indent=1)
    f = lambda k: len(set(r[k]) & set(ref)); print(p, f"ref {f('found')}/{len(ref)} -> {f('found_no_dates')}/{len(ref)} | included {len(r['found'])}/{len(inc)} -> {len(r['found_no_dates'])} | records {r['records']} -> {r['records_no_dates']} | benchmark {r['benchmark']} | dates {gone} | failed {r['failed']} {r['flags']} | PubMed errors {r['pubmed_errors']}", flush=True)
if len(P) == 1: one(P[0])
else:
    from concurrent.futures import ThreadPoolExecutor
    def go(p): x = subprocess.run([sys.executable, "-B", __file__, W, L, p], capture_output=True, text=True); return x.stdout + ("" if x.returncode == 0 else p + " FAILED " + x.stderr[-400:])
    with ThreadPoolExecutor(8) as ex: [print(x.strip(), flush=True) for x in ex.map(go, P)]
