"""The second search as a silent arm (candidate rule R10-5, form W4): measured beside the runs, shown to nobody.

For every review one second search is written by second_search.py from the text the builder worked from: string B from the
hand-over of the conversation, string A from the protocol summary. The string with it is made by code: the concept lines, then
"OR (second search)", then the accepted limits, then the NOT lines, so that every limit holds for both searches. It is left out
when it cannot be used, finds nothing new, or would more than double the records and lift them above 2,000. The rule that
decides after batch 10 whether the frozen version gets a second search is in eval-c10.md.

Usage: python3 second_shadow.py run W LABEL ARM_A PMID ...      (W: work copy; LABEL: the whole-flow run; ARM_A: string A, or - for none)
       python3 second_shadow.py table W LABEL ARM_A PMID ...
Writes W/runs/<pmid>/second_shadow/<B|A>/second.json and W/runs/<pmid>/second_shadow/scores.json.
"""
import concurrent.futures as cf, glob, json, math, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
import run_strands as S

def roots(W, label, arm, p): return {k: f"{W}/runs/{p}/{l}/builder_root" for k, l in (("B", label), ("A", arm)) if l != "-" and os.path.isdir(f"{W}/runs/{p}/{l}/builder_root")}

def lines_with(b, second):
    """(the string with the second search, one part per line; the same in brackets)"""
    L, k = b["string"].split("\n"), len(b["final_terms"]); concept, limits = L[:k], L[k:]
    if len(L) < k or any(x.startswith("NOT ") for x in concept): return None, None
    ands, nots = [x for x in limits if x.startswith("AND ")], [x for x in limits if x.startswith("NOT ")]
    if len(ands) + len(nots) != len(limits): return None, None
    s = " ".join(second.split()); return "\n".join(concept + [f"OR ({s})"] + ands + nots), " ".join([f"(({' '.join(concept)}) OR ({s}))"] + ands + nots)

def one(W, label, arm, p, ev):
    d = f"{W}/runs/{p}/second_shadow"; os.makedirs(d, exist_ok=True); out = {}
    sc = json.load(open(f"{W}/runs/{p}/scores.json")); ex = sc["arms"].get("executed") or {}
    inc = sorted({x["pmid"] for x in json.load(open(f"{W}/data/extraction/{p}/pubmed_matches.json"))["reports"] if x.get("pmid")})
    ref = set(inc) - set(ex["missed"]) if "missed" in ex and ex.get("label") != "not reproducible" else set()
    xf = f"{W}/runs/{p}/executed_pubmed.json"; outside = os.path.exists(xf) and json.load(open(xf)).get("size_outside_target")
    hide = json.load(open(f"{ev}/docs/companions.json"))["reviews"].get(p, {}).get("hide", [])
    for k, root in roots(W, label, arm, p).items():
        f = f"{d}/{k}/second.json"; os.makedirs(f"{d}/{k}", exist_ok=True)
        if not os.path.exists(f):
            with open(f"{d}/{k}/second.log", "a") as fh: rc = subprocess.run([sys.executable, "-B", f"{HERE}/second_search.py", p, "--root", root, "--out", f], stdout=fh, stderr=subprocess.STDOUT, env=dict(os.environ, STIRL4_EXTRA_BLOCK=",".join(hide))).returncode
            if rc: print(p, k, "second search failed, see", f"{d}/{k}/second.log"); continue
        z = json.load(open(f)); r = sorted(glob.glob(f"{root}/runs/{p}/ensemble_v*/step8_v*.json"))[-1]; b = json.load(open(r))
        cap = json.load(open(os.path.join(os.path.dirname(r), "manifest.json")))["pubmed_cap"].replace("-", "/"); pm = S.PM(cap, {p} | set(hide))
        def score(q): h = pm.hits(q, inc); return {"records": pm.count(q), "reference": len(h & ref), "included": len(h), "missed": sorted(ref - h)}
        base, w, why = score(b["string"]), None, None
        if not z["usable"]: why = f"no usable second search: {z['why_not']}"
        else:
            q, nested = lines_with(b, z["string"])
            if not q: why = "the string has no form with one part per line"
            else:
                w = score(q); w["same_in_brackets"] = pm.count(nested) == w["records"]; w["string"] = q
                if w["records"] == base["records"]: why = "it finds nothing new"
                elif w["records"] > 2 * base["records"] and w["records"] > 2000: why = "it would more than double the records"
        out[k] = {"built": base, "with_second": w, "left_out": why, "used": base if why else {x: w[x] for x in base}, "second_alone": score(z["string"]) if z["usable"] else None, "second_calls": sum(t["pubmed_calls"] for t in z["tries"])}
    json.dump({"pmid": p, "reference_reports": len(ref), "included_in_pubmed": len(inc), "benchmark": sc.get("size_benchmark"), "size_outside_target": bool(outside), "strings": out}, open(f"{d}/scores.json", "w"), indent=1); return p

def table(W, pmids):
    R = [json.load(open(f"{W}/runs/{p}/second_shadow/scores.json")) for p in pmids if os.path.exists(f"{W}/runs/{p}/second_shadow/scores.json")]
    for k in ("B", "A"):
        X = [r for r in R if k in r["strings"]]
        if not X: continue
        print(f"string {k}: {len(X)} reviews")
        for r in X:
            s = r["strings"][k]; b, w = s["built"], s["with_second"] or {}; n = r["reference_reports"]
            print(f"  {r['pmid']} built {b['reference']}/{n}, {b['records']} records | with the second search {w.get('reference', '-')}/{n}, {w.get('records', '-')} | included {b['included']} -> {w.get('included', '-')} of {r['included_in_pubmed']}" + (f" | LEFT OUT: {s['left_out']}" if s["left_out"] else "") + ("" if not w or w["same_in_brackets"] else " | THE TWO NOTATIONS DIFFER"))
        for name, key in (("built", "built"), ("with the second search", "used")):
            Y = [r for r in X if r["reference_reports"]]; f, n = sum(r["strings"][k][key]["reference"] for r in Y), sum(r["reference_reports"] for r in Y); m = sum(r["strings"][k][key]["reference"] / r["reference_reports"] for r in Y) / len(Y)
            z = [max(1, r["strings"][k][key]["records"]) / r["benchmark"] for r in Y if r["benchmark"] and not r["size_outside_target"]]; t = math.exp(sum(map(math.log, z)) / len(z))
            print(f"  {name:24s} found {f}/{n} = {f/n:.1%}, mean {m:.1%}, included {sum(r['strings'][k][key]['included'] for r in X)}, typical size {t:.2f}x, above 1.5x {sum(x > 1.5 for x in z)} of {len(z)}, records {sum(r['strings'][k][key]['records'] for r in X)}")

if __name__ == "__main__":
    mode, W, label, arm, pmids = sys.argv[1], os.path.abspath(sys.argv[2]), sys.argv[3], sys.argv[4], sys.argv[5:]; ev = os.environ["STIRL4_PROJECT_EV"]
    import run_full as F; F.require_released(pmids)
    if mode == "run":
        with cf.ThreadPoolExecutor(5) as t:
            for p in t.map(lambda p: one(W, label, arm, p, ev), pmids): print(p, "scored", flush=True)
    table(W, pmids)
