"""Score the final PubMed strings of one review's runs: records retrieved (burden) and recall of the
review's included reports indexed in PubMed, both bounded by Create Date at the review's last search date.
A search that PubMed refuses gets no figures but an "error", and the others are scored. Whether its run counts as nothing found is
said in the list of stops (analysis/make_table.py). Other faults of the network or of PubMed stop the script: run it again.
Usage: python3 score_run.py PMID     -> writes ../runs/<pmid>/scores.json"""
import glob, json, os, re, sys, time
from eutils import _get
EV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def last_block(text):
    """The PubMed string: the last fenced code block of the final plan."""
    blocks = re.findall(r"```[a-zA-Z]*\n(.*?)```", text, re.S)
    return blocks[-1].strip() if blocks else None

class Refused(Exception): pass

def esearch(term, cap, retmax=0):
    for i in range(5):  # the same five tries as PM.es in run_strands.py
        r = json.loads(_get("esearch.fcgi", {"db": "pubmed", "term": term, "retmode": "json", "retmax": retmax,
                                             "datetype": "crdt", "mindate": "1800/01/01", "maxdate": cap}, post=True)).get("esearchresult", {})
        if "count" in r: return r
        time.sleep(3 + 5 * i)
    raise Refused(f"PubMed gave no result after 5 tries: {str(r.get('ERROR') or r)[:200]}")

def score(pmid):
    from capdate import cap_raw
    cap = cap_raw(pmid).replace("-", "/")  # the review's last search date (capdate.py)
    pm = json.load(open(f"{EV}/data/extraction/{pmid}/pubmed_matches.json"))
    inc = sorted({r["pmid"] for r in pm["reports"] if r.get("pmid")})
    out = {"review_pmid": pmid, "cap": cap, "n_included_indexed": len(inc), "arms": {}}
    old = json.load(open(f"{EV}/runs/{pmid}/scores.json")) if os.path.exists(f"{EV}/runs/{pmid}/scores.json") else {}
    out["arms"] = old.get("arms", {})
    arms = sorted(os.path.basename(os.path.dirname(f)) for f in glob.glob(f"{EV}/runs/{pmid}/*/final_plan.txt"))
    ex = f"{EV}/runs/{pmid}/executed_pubmed.json"
    if os.path.exists(ex): arms = ["executed"] + arms
    for arm in arms:
        if arm == "executed":
            exj = json.load(open(ex)); q = exj.get("string")
        else:
            f = f"{EV}/runs/{pmid}/{arm}/final_plan.txt"
            if not os.path.exists(f): continue
            q = last_block(open(f).read())
        label = {"label": exj["label"]} if arm == "executed" else {}   # kept without a string too: a review without a reproducible own search stays in the study
        if not q: out["arms"][arm] = {"error": "no PubMed string found", **label}; continue
        q1 = " ".join(q.split())
        try:
            r = esearch(q1, cap)
            hit = esearch(f"({q1}) AND ({' OR '.join(p + '[uid]' for p in inc)})", cap, retmax=len(inc))
        except Refused as e: out["arms"][arm] = {"string": q1, "error": str(e), **label}; continue
        found = set(hit["idlist"])
        out["arms"][arm] = {"string": q1, "n_retrieved": int(r["count"]), "recall_n": len(found),
                            "recall": round(len(found) / len(inc), 3) if inc else None,
                            "missed": [p for p in inc if p not in found],
                            "pubmed_errors": r.get("errorlist"), "pubmed_warnings": r.get("warninglist"),
                            "query_translation": r.get("querytranslation"), **label}
    exe = out["arms"].get("executed")
    if exe and "missed" in exe and exe.get("label") != "not reproducible":
        ref = set(inc) - set(exe["missed"])
        for k, v in out["arms"].items():
            if k != "executed" and "missed" in v and ref:
                got = ref - set(v["missed"])
                v["relative_recall_n"], v["relative_ref_n"] = len(got), len(ref)
                v["relative_recall"] = round(len(got) / len(ref), 3)
    # size benchmark: the review's own MEDLINE yield where it reports one at the cap date, else the translated
    # executed search's count. The target is up to 2 times the benchmark, and the strings above 1.5 are counted as well
    # (analysis plan, third version). It is a target: only the share of the reference reports is a pass mark, and it is
    # judged on all reviews together (analysis/analyse.py), not here
    if os.path.exists(ex):
        exj = json.load(open(ex))
        bench = exj.get("reported_count") or (exe.get("n_retrieved") if exe and exj["label"] != "not reproducible" else None)
        out["size_benchmark"] = bench
        out["size_benchmark_source"] = ("reported by the review" if exj.get("reported_count") else
                                        "translated executed search" if bench else "none (executed search not reproducible)")
        for k, v in out["arms"].items():
            if "n_retrieved" not in v: continue
            v["size_ratio"] = round(v["n_retrieved"] / bench, 2) if bench else None
            v["records_per_found"] = round(v["n_retrieved"] / v["recall_n"], 1) if v.get("recall_n") else None
            v.pop("pass", None)  # the rule of the first version: 90% and no more records than the benchmark
            for name, limit in (("over_2", 2), ("over_1_5", 1.5)):
                v[name] = max(1, v["n_retrieved"]) > limit * bench if bench and k != "executed" else None
    json.dump(out, open(f"{EV}/runs/{pmid}/scores.json", "w"), indent=1)
    for a, v in out["arms"].items():
        print(a, {k: v.get(k) for k in ("n_retrieved", "recall_n", "recall", "relative_recall_n", "relative_ref_n", "pubmed_errors", "label", "error")}, "of", len(inc))

if __name__ == "__main__":
    score(sys.argv[1])
