"""Score the final PubMed strings of one review's runs: records retrieved (burden) and recall of the
review's included reports indexed in PubMed, both bounded by Create Date at the review's last search date.
Usage: python3 score_run.py PMID     -> writes ../runs/<pmid>/scores.json"""
import glob, json, os, re, sys
from eutils import _get
EV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def last_block(text):
    """The PubMed string: the last fenced code block of the final plan."""
    blocks = re.findall(r"```[a-zA-Z]*\n(.*?)```", text, re.S)
    return blocks[-1].strip() if blocks else None

def esearch(term, cap, retmax=0):
    r = json.loads(_get("esearch.fcgi", {"db": "pubmed", "term": term, "retmode": "json", "retmax": retmax,
                                         "datetype": "crdt", "mindate": "1800/01/01", "maxdate": cap}, post=True))["esearchresult"]
    return r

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
            exj = json.load(open(ex)); q = exj["string"]
        else:
            f = f"{EV}/runs/{pmid}/{arm}/final_plan.txt"
            if not os.path.exists(f): continue
            q = last_block(open(f).read())
        if not q: out["arms"][arm] = {"error": "no PubMed string found"}; continue
        q1 = " ".join(q.split())
        r = esearch(q1, cap)
        hit = esearch(f"({q1}) AND ({' OR '.join(p + '[uid]' for p in inc)})", cap, retmax=len(inc))
        found = set(hit["idlist"])
        out["arms"][arm] = {"string": q1, "n_retrieved": int(r["count"]), "recall_n": len(found),
                            "recall": round(len(found) / len(inc), 3) if inc else None,
                            "missed": [p for p in inc if p not in found],
                            "pubmed_errors": r.get("errorlist"), "pubmed_warnings": r.get("warninglist"),
                            "query_translation": r.get("querytranslation")}
        if arm == "executed": out["arms"][arm]["label"] = exj["label"]
    exe = out["arms"].get("executed")
    if exe and "missed" in exe and exe.get("label") != "not reproducible":
        ref = set(inc) - set(exe["missed"])
        for k, v in out["arms"].items():
            if k != "executed" and "missed" in v and ref:
                got = ref - set(v["missed"])
                v["relative_recall_n"], v["relative_ref_n"] = len(got), len(ref)
                v["relative_recall"] = round(len(got) / len(ref), 3)
    # size benchmark: the review's own MEDLINE yield where it reports one at the cap date, else the translated
    # executed search's count; strings above the benchmark are weak (the user's rule, 2026-12-21)
    if os.path.exists(ex):
        exj = json.load(open(ex))
        bench = exj.get("reported_count") or (exe["n_retrieved"] if exe and exj["label"] != "not reproducible" else None)
        out["size_benchmark"] = bench
        out["size_benchmark_source"] = ("reported by the review" if exj.get("reported_count") else
                                        "translated executed search" if bench else "none (executed search not reproducible)")
        for k, v in out["arms"].items():
            if "n_retrieved" not in v: continue
            v["size_ratio"] = round(v["n_retrieved"] / bench, 2) if bench else None
            v["records_per_found"] = round(v["n_retrieved"] / v["recall_n"], 1) if v.get("recall_n") else None
            rel = v.get("relative_recall")
            v["pass"] = (None if k == "executed" else
                         (rel is not None and rel >= 0.9 and bench is not None and v["n_retrieved"] <= bench) if bench else None)
    json.dump(out, open(f"{EV}/runs/{pmid}/scores.json", "w"), indent=1)
    for a, v in out["arms"].items():
        print(a, {k: v.get(k) for k in ("n_retrieved", "recall_n", "recall", "relative_recall_n", "relative_ref_n", "pubmed_errors", "label")}, "of", len(inc))

if __name__ == "__main__":
    score(sys.argv[1])
