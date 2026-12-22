"""Concept-strand ensemble for Step 8 (an extension of the FAM-SCAN multi-LLM pattern to search building).

1. Frame (judge model): reads the protocol and fixes the search concepts (the fewest every eligible study must be
   about, each read broadly), the screening-only qualifiers and the design rule. One short prompt, no STIR-L4 text.
2. Strand readers (N, reader model, in parallel): each builds every concept block (OR lists of headings and text
   words) and an independent test set, each through a different discovery route ("strand"), and returns JSON.
3. Merge (code, deterministic): per concept, the union of all readers' terms with vote counts; each term counted and
   checked by PubMed; pooled test set (reviews and protocols removed); a term proposed by one reader only, finding no
   test record that the rest of its block misses and adding more than 5% of the block's records is dropped.
4. Reviewer and adjudicator (judge model, with tools): review the merged string and the readers' blocks against the
   protocol and the pooled set; the adjudicator returns the final string.

Usage: python3 run_strands.py PMID --label strands_v1 [--n 7] [--reader-model sonnet] [--judge-model opus]
"""
import argparse, concurrent.futures as cf, datetime, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_stirl4 as R
from eutils import _get

COCHRANE_RCT = ("(randomized controlled trial[pt] OR controlled clinical trial[pt] OR randomized[tiab] OR placebo[tiab] OR "
                "clinical trials as topic[mesh:noexp] OR randomly[tiab] OR trial[ti]) NOT (animals[mh] NOT humans[mh])")

FRAME_SYS = """You are an experienced information specialist framing the search for a systematic review.
From the protocol summary, decide:
- concepts: the FEWEST concepts that every eligible primary study must be about, usually the condition or population
  and the intervention or exposure. Read each broadly: list its synonyms, its MeSH headings and every member or subtype
  (for a drug class: every drug in the class, older ones and comparators included). An outcome is a concept only when
  the exposure is unbounded ("any drug", "any intervention"); then the outcome or condition bounds the search.
- screening_only: every qualifier the criteria name that must NOT become a search block (age, setting, route, dose,
  comparator, outcome measures, "as an adverse effect", conditions under which something is measured, follow-up).
- design: "randomized trials" only if the criteria restrict the design to trials, or the review type (for example a
  pooled comparison of interventions) implies them; otherwise null.
You may use the PubMed tools (mesh_lookup, mesh_expand) to check headings and members. End with one JSON object in a
fenced block: {"concepts": [{"id": "A", "name": "...", "broad_reading": "...", "headings": ["..."], "members": ["..."]}],
"screening_only": ["..."], "design": null or "randomized trials", "design_reason": "..."}"""

STRANDS = [
 "MeSH route: use mesh_lookup and mesh_expand to find every heading, narrower heading and entry term for each concept.",
 "Earlier-reviews route: find at least two earlier systematic reviews on the question (pubmed_search), collect their included primary studies with pubmed_references, and mine their words with term_mine.",
 "Similar-articles route: find two or three clearly eligible primary studies by a precise search, expand them with pubmed_related, keep the eligible ones, and mine their words with term_mine.",
 "Members-and-synonyms route: list every member, generic and brand name, abbreviation, spelling variant (UK and US) and truncation for each concept, and check each by pubmed_search count.",
 "Author-language route: look at how eligible studies phrase each concept in titles and abstracts (pubmed_search samples, pubmed_fetch, term_mine), including older and less common wording.",
 "Sceptic route: look for eligible studies that a plain string would miss (they name only one member, use other wording, or are indexed under a different heading), and make sure your blocks catch them.",
 "General route: do the whole task as you think best.",
]

READER_SYS = """You build one strand of a systematic-review search strategy for PubMed, as one member of a panel of
independent searchers. The concepts are fixed below; do not add or remove concepts. For each concept, write an OR list
of terms: MeSH headings ([mh], or [pa] for a drug class's pharmacological action), and text words ([tiab], with
truncation* where safe, "phrases" in quotes). The search must be more sensitive than the eligibility criteria: include
every synonym, member and subtype; never add the screening-only qualifiers. Also collect a test set: at least 10
eligible PRIMARY studies (not reviews or protocols), found by your route and NOT by running your own blocks, with how
each was found. Check every count with the tools; invent nothing. Be efficient: about 25 tool calls.
End with one JSON object in a fenced block:
{"blocks": {"A": ["term[mh]", "term[tiab]", ...], "B": [...]}, "test_set": [{"pmid": "...", "route": "..."}], "notes": "..."}"""

def last_json(t):
    for b in reversed(re.findall(r"```(?:json)?\s*\n(.*?)```", t, re.S)):
        try: return json.loads(b, strict=False)
        except Exception: continue
    m = re.search(r"\{.*\}", t, re.S)
    return json.loads(m.group(0), strict=False) if m else None

class PM:
    def __init__(self, cap, block): self.bound = {"datetype": "crdt", "mindate": "1800/01/01", "maxdate": cap}; self.block = block
    def es(self, term, retmax=0):
        p = {"db": "pubmed", "term": term, "retmode": "json", "retmax": retmax, **self.bound}
        for i in range(5):
            r = json.loads(_get("esearch.fcgi", p, post=True)).get("esearchresult", {})
            if "count" in r: return r
            import time; time.sleep(3 + 5 * i)
        raise RuntimeError(f"PubMed gave no result after 5 tries: {term[:200]}")
    def count(self, q): return int(self.es(q)["count"])
    def hits(self, q, T):
        if not T: return set()
        r = self.es(f"({q}) AND ({' OR '.join(t + '[uid]' for t in T)})", len(T)); return set(r.get("idlist", []))
    def primary(self, ids):
        if not ids: return []
        r = json.loads(_get("esummary.fcgi", {"db": "pubmed", "id": ",".join(ids), "retmode": "json"}, post=True))["result"]
        bad = re.compile(r"review|meta-analysis|systematic|guideline|editorial|comment|letter", re.I)
        inside = set(self.es(" OR ".join(i + "[uid]" for i in ids), len(ids)).get("idlist", []))
        return [i for i in ids if i in r and i in inside and i not in self.block
                and not any(bad.search(pt) for pt in r[i].get("pubtype", []))
                and not re.search(r"protocol|systematic review|meta-analys", r[i].get("title", ""), re.I)]

def norm(t): return re.sub(r"\s+", " ", t.strip()).lower()

def merge(frame, readers, pm, log):
    ids = [c["id"] for c in frame["concepts"]]
    T = pm.primary(sorted({str(x["pmid"]).strip() for r in readers for x in r.get("test_set", []) if re.fullmatch(r"\d+", str(x.get("pmid", "")).strip())}))
    log(f"pooled test set: {len(T)} primary records")
    blocks, stats = {}, {}
    for cid in ids:
        votes = {}
        for r in readers:
            for t in {norm(x): x for x in r.get("blocks", {}).get(cid, []) if isinstance(x, str) and x.strip()}.values():
                votes.setdefault(norm(t), [t.strip(), 0]); votes[norm(t)][1] += 1
        rows = []
        for k, (t, v) in votes.items():
            r = pm.es(t)
            if r.get("errorlist") or r.get("warninglist", {}).get("phrasesignored") or (r.get("warninglist", {}).get("quotedphrasesnotfound")):
                rows.append({"term": t, "votes": v, "dropped": "PubMed error or warning", "pubmed": r.get("errorlist") or r.get("warninglist")}); continue
            rows.append({"term": t, "votes": v, "records": int(r["count"]), "test_hits": sorted(pm.hits(t, T))})
        live = [x for x in rows if "dropped" not in x and x["records"] > 0]
        block_n = pm.count(" OR ".join(f"({x['term']})" for x in live)) if live else 0
        for x in live:
            others = set().union(*[set(y["test_hits"]) for y in live if y is not x and "dropped" not in y])
            x["unique_test_hits"] = len(set(x["test_hits"]) - others)
            if x["votes"] == 1 and x["unique_test_hits"] == 0 and x["records"] > 0.05 * block_n:
                x["dropped"] = "one vote, no unique test record, more than 5% of the block's records"
        keep = [x["term"] for x in live if "dropped" not in x]
        blocks[cid] = "(" + " OR ".join(keep) + ")"
        stats[cid] = {"terms": rows, "block_records": pm.count(blocks[cid]), "block_test_hits": len(pm.hits(blocks[cid], T))}
        log(f"concept {cid}: {len(keep)} terms kept of {len(rows)}, {stats[cid]['block_records']} records, {stats[cid]['block_test_hits']}/{len(T)} test")
    q = " AND ".join(blocks[c] for c in ids)
    out = {"pooled_test_set": T, "blocks": blocks, "stats": stats, "string": q, "records": pm.count(q), "test_hits": len(pm.hits(q, T))}
    if frame.get("design"):
        qd = f"({q}) AND {COCHRANE_RCT}"
        out.update(string_with_design=qd, records_with_design=pm.count(qd), test_hits_with_design=len(pm.hits(qd, T)))
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pmid"); ap.add_argument("--label", required=True); ap.add_argument("--n", type=int, default=7)
    ap.add_argument("--reader-model", default="sonnet"); ap.add_argument("--judge-model", default="opus")
    a = ap.parse_args(); R.TOOLSET = "v2"; pmid = a.pmid
    root = f"{R.EV}/runs/{pmid}/{a.label}"
    if os.path.exists(f"{root}/final_plan.txt"): sys.exit(f"{root} already has a run")
    os.makedirs(root, exist_ok=True)
    packet, hits = R.packet_text(pmid)
    if hits: sys.exit(f"leakage check found {hits}")
    cap = R.cap_date(pmid); d = datetime.date.fromisoformat(cap).strftime("%-d %B %Y")
    logf = open(f"{root}/log.txt", "a")
    def log(m):
        s = f"[{R.now()}] {pmid} {m}"; print(s, flush=True)
        for _ in range(3):  # OneDrive can time out a write; the line is also on stdout
            try: logf.write(s + "\n"); logf.flush(); break
            except OSError: import time; time.sleep(5)
    ctx = f"PROTOCOL SUMMARY GIVEN BY THE TEAM:\n{packet}\n\nToday's date: {d}."
    meta = {"pmid": pmid, "mode": "concept-strand ensemble, Step 8", "label": a.label, "n_readers": a.n,
            "reader_model": a.reader_model, "judge_model": a.judge_model, "started": R.now(), "pubmed_cap": cap,
            "blocked_pmids": [pmid], "script_sha256": R.sha(os.path.abspath(__file__))}
    def agent(name, sysmsg, model, d_=root):
        f = f"{d_}/{name}_system_prompt.txt"; open(f, "w").write(sysmsg)
        return R.Agent(name, d_, f, R.mcp_config(d_, pmid, cap), model=model)
    fout, _ = agent("frame", FRAME_SYS, a.judge_model).send(ctx + "\n\nFrame the search now.")
    open(f"{root}/frame.txt", "w").write(fout); frame = last_json(fout); json.dump(frame, open(f"{root}/frame.json", "w"), indent=1)
    log(f"frame: {[c['name'] for c in frame['concepts']]} design={frame.get('design')}")
    concepts = json.dumps(frame, indent=1)
    def reader(i):
        d_ = f"{root}/reader{i}"; os.makedirs(d_, exist_ok=True)
        out, _ = agent(f"reader{i}", READER_SYS, a.reader_model, d_).send(
            ctx + f"\n\nFIXED CONCEPTS AND RULES:\n{concepts}\n\nYOUR ROUTE: {STRANDS[(i - 1) % len(STRANDS)]}\n\nBuild your strand now.")
        open(f"{d_}/reader.txt", "w").write(out); log(f"reader {i} done")
        return last_json(out)
    with cf.ThreadPoolExecutor(a.n) as ex:
        def safe(i):
            try: return i, reader(i)
            except Exception as e: log(f"reader {i} failed: {e}"); return i, None
        res = list(ex.map(safe, range(1, a.n + 1)))
    readers = [r for _, r in res if r]
    json.dump(readers, open(f"{root}/readers.json", "w"), indent=1)
    pm = PM(cap.replace("-", "/"), {pmid})
    m = merge(frame, readers, pm, log); json.dump(m, open(f"{root}/merge.json", "w"), indent=1)
    md = f"{R.EV}/runs/{pmid}/{a.label}_merged"; os.makedirs(md, exist_ok=True)
    open(f"{md}/final_plan.txt", "w").write("Deterministic merge of the strand readers\n```\n" + (m.get("string_with_design") or m["string"]) + "\n```\n")
    R.manifest(md, {"pmid": pmid, "mode": "concept-strand merge (code only)", "label": a.label + "_merged", "ended": R.now()})
    log(f"merged: {m['records']} records, {m['test_hits']}/{len(m['pooled_test_set'])} test; with design {m.get('records_with_design')}")
    slim = {k: v for k, v in m.items() if k != "stats"}
    slim["term_table"] = {c: [{k: x.get(k) for k in ("term", "votes", "records", "unique_test_hits", "dropped")} for x in s["terms"]] for c, s in m["stats"].items()}
    evidence = (ctx + f"\n\nFRAME:\n{concepts}\n\nMERGED CANDIDATE AND TERM TABLE (computed by code):\n{json.dumps(slim, indent=1)}"
                f"\n\nREADER STRANDS:\n{json.dumps(readers, indent=1)[:60000]}")
    from run_multi import REVIEWER_SYS, ADJUDICATOR_SYS
    rout, _ = agent("reviewer", REVIEWER_SYS, a.judge_model).send(evidence + "\n\nReview the merged candidate (call it reader 0) and the strands now.")
    open(f"{root}/reviewer.txt", "w").write(rout); log("reviewer done")
    aout, _ = agent("adjudicator", ADJUDICATOR_SYS, a.judge_model).send(
        evidence + "\n\nREVIEWER FINDINGS:\n" + rout + "\n\nThe merged candidate is the default base. Adjudicate now.")
    open(f"{root}/final_plan.txt", "w").write(aout)
    meta.update(ended=R.now(), readers_ok=len(readers)); R.manifest(root, meta); log("adjudicated")

if __name__ == "__main__":
    main()
