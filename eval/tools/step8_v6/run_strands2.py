"""Concept-strand ensemble, version 2: the readers propose, code selects (the "objective approach" to search
building: terms chosen on a development set and checked on a held-out validation set), the judges check sense.

Changes from run_strands.py (v1), from the v1 test:
- Frame v2: every population or condition the objectives name is a concept, read broadly (its defining components
  and the conditions its words cover); v1 dropped populations and the strings grew 15 to 40 times the review's size.
- Merge v2: the union of every reader's terms made blocks of 150+ terms and very large strings. Now the pooled test
  set is split into a development set (2/3) and a validation set (1/3) by a fixed hash of the PMID; for each block,
  terms are chosen greedily on the development set (most new records found per record retrieved) until no term adds
  one, then consensus terms (proposed by at least 4 of 7 readers) are added when they enlarge the block by 10% or
  less. Recall is reported on the validation set, which played no part in the choice.
- Merge v3 (default): terms proposed by at least 70% of readers (the concept's core heading and words) are always
  kept; v2 dropped them when narrower terms covered the development set, and lost studies that use only core terms.
- Judges get a slim evidence pack and a tool budget; frames and reader outputs can be reused from an earlier run.

Usage: python3 run_strands2.py PMID --label strands_v2 [--reuse-from strands_v1] [--frame v2|v1] [--n 7]
"""
import argparse, concurrent.futures as cf, datetime, hashlib, json, math, os, re, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_stirl4 as R
import run_strands as S
from run_multi import REVIEWER_SYS, ADJUDICATOR_SYS

FRAME_V2 = S.FRAME_SYS.replace(
    """- concepts: the FEWEST concepts that every eligible primary study must be about, usually the condition or population
  and the intervention or exposure. Read each broadly: list its synonyms, its MeSH headings and every member or subtype
  (for a drug class: every drug in the class, older ones and comparators included). An outcome is a concept only when
  the exposure is unbounded ("any drug", "any intervention"); then the outcome or condition bounds the search.""",
    """- concepts: the concepts that every eligible primary study must be about: each population or condition the
  objectives name, and each intervention or exposure. Read each broadly: list its synonyms, its MeSH headings and every
  member or subtype (for a drug class: every drug in the class, older ones and comparators included; for a syndrome or
  a risk group: its defining components and the conditions its words cover). Several populations or interventions
  named in different objectives go into ONE concept joined with OR. An outcome is a concept only when the outcome is
  what defines the topic (for example a named measure the review is about) or the exposure is unbounded ("any drug").""")
assert FRAME_V2 != S.FRAME_SYS

READER_V6 = S.READER_SYS.replace("""eligible PRIMARY studies (not reviews or protocols), found by your route and NOT by running your own blocks, with how
each was found.""", """eligible PRIMARY studies (not reviews or protocols), found by your route and NOT by running your own blocks, with how
each was found and its route_type: "citation" if it came from a review's reference list, a citing article or PubMed's
similar articles, "search" if it came from any keyword or MeSH search. Whatever your route, find at least 5 by citation.""").replace(
    '"test_set": [{"pmid": "...", "route": "..."}]', '"test_set": [{"pmid": "...", "route_type": "citation|search", "route": "..."}]')
assert READER_V6.count("route_type") == 2

ANCHORS = False  # set by --merge v3

JUDGE_BUDGET = ("\nWork within about 15 tool calls. The term table and the validation results below were computed by code; "
                "do not recompute them.")

def split(T):
    val = [t for t in T if int(hashlib.sha256(t.encode()).hexdigest(), 16) % 3 == 0]
    return [t for t in T if t not in val], val

def merge2(frame, readers, pm, log, n_readers):
    ids = [c["id"] for c in frame["concepts"]]
    T = pm.primary(sorted({str(x["pmid"]).strip() for r in readers for x in r.get("test_set", [])
                           if re.fullmatch(r"\d+", str(x.get("pmid", "")).strip())}))
    dev, val = split(T)
    log(f"pooled test set {len(T)} primary records: development {len(dev)}, validation {len(val)}")
    out = {"pooled_test_set": T, "development": dev, "validation": val, "blocks": {}, "stats": {}}
    need = max(2, math.ceil(n_readers * 4 / 7))
    for cid in ids:
        votes = {}
        for r in readers:
            for t in {S.norm(x): x for x in r.get("blocks", {}).get(cid, []) if isinstance(x, str) and x.strip()}.values():
                votes.setdefault(S.norm(t), [t.strip(), 0]); votes[S.norm(t)][1] += 1
        rows = []
        for k, (t, v) in votes.items():
            r = pm.es(t); w = r.get("warninglist", {}) or {}
            if r.get("errorlist") or w.get("phrasesignored") or w.get("quotedphrasesnotfound"):
                rows.append({"term": t, "votes": v, "dropped": "PubMed error or warning"}); continue
            n = int(r["count"])
            if n == 0: rows.append({"term": t, "votes": v, "records": 0, "dropped": "no records"}); continue
            h = pm.hits(t, T)
            rows.append({"term": t, "votes": v, "records": n, "dev": sorted(h & set(dev)), "val": sorted(h & set(val))})
        live = [x for x in rows if "dropped" not in x]
        chosen, covered = [], set()
        if ANCHORS:  # merge v3: the concept's core terms (proposed by at least 70% of readers) are always kept
            for x in live:
                if x["votes"] >= math.ceil(0.7 * n_readers):
                    chosen.append(x); covered |= set(x["dev"]); x["chosen"] = f"core term ({x['votes']} of {n_readers})"
        while True:  # greedy: most new development records per record retrieved
            best = max((x for x in live if x not in chosen and set(x["dev"]) - covered),
                       key=lambda x: (len(set(x["dev"]) - covered) / x["records"], x["votes"]), default=None)
            if not best: break
            chosen.append(best); covered |= set(best["dev"]); best["chosen"] = "greedy (development set)"
        bq = lambda xs: " OR ".join(x["term"] for x in xs)
        size = pm.count(bq(chosen)) if chosen else 0
        for x in sorted((x for x in live if x not in chosen and x["votes"] >= need), key=lambda x: x["records"]):
            n2 = pm.count(bq(chosen + [x]))
            if n2 <= size * 1.10: x["chosen"] = f"consensus ({x['votes']} of {n_readers}), adds {n2 - size}"; chosen.append(x); size = n2
            else: x["not_chosen"] = f"consensus term would enlarge the block by {n2 - size} records"
        block = "(" + bq(chosen) + ")"
        bh = pm.hits(block, T)
        out["blocks"][cid] = block
        out["stats"][cid] = {"terms": rows, "block_records": size, "dev_found": len(bh & set(dev)), "val_found": len(bh & set(val)),
                             "val_missed": sorted(set(val) - bh)}
        log(f"concept {cid}: {len(chosen)} of {len(rows)} terms, {size} records, dev {len(bh & set(dev))}/{len(dev)}, val {len(bh & set(val))}/{len(val)}")
    q = " AND ".join(out["blocks"][c] for c in ids)
    h = pm.hits(q, T)
    out.update(string=q, records=pm.count(q), dev_found=len(h & set(dev)), val_found=len(h & set(val)))
    if frame.get("design"):
        qd = f"({q}) AND {S.COCHRANE_RCT}"; hd = pm.hits(qd, T)
        out.update(string_with_design=qd, records_with_design=pm.count(qd), dev_found_with_design=len(hd & set(dev)),
                   val_found_with_design=len(hd & set(val)))
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pmid"); ap.add_argument("--label", required=True); ap.add_argument("--n", type=int, default=7)
    ap.add_argument("--reuse-from"); ap.add_argument("--frame", default="v2"); ap.add_argument("--merge", default="v3")
    ap.add_argument("--no-judges", action="store_true"); ap.add_argument("--reader-prompt", default="v1"); ap.add_argument("--reader-model", default="sonnet"); ap.add_argument("--judge-model", default="opus")
    a = ap.parse_args(); R.TOOLSET = "v2"; pmid = a.pmid
    global ANCHORS; ANCHORS = a.merge == "v3"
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
    meta = {"pmid": pmid, "mode": "concept-strand ensemble v2, Step 8", "label": a.label, "n_readers": a.n, "frame": a.frame, "merge": a.merge,
            "reused_from": a.reuse_from, "reader_model": a.reader_model, "judge_model": a.judge_model, "started": R.now(),
            "pubmed_cap": cap, "blocked_pmids": [pmid], "script_sha256": R.sha(os.path.abspath(__file__))}
    def agent(name, sysmsg, d_=root, model=a.judge_model):
        f = f"{d_}/{name}_system_prompt.txt"; open(f, "w").write(sysmsg)
        return R.Agent(name, d_, f, R.mcp_config(d_, pmid, cap), model=model)
    src = f"{R.EV}/runs/{pmid}/{a.reuse_from}" if a.reuse_from else None
    if src and os.path.abspath(src) != os.path.abspath(root) and os.path.exists(f"{src}/frame.json"):
        shutil.copy(f"{src}/frame.json", f"{root}/frame.json"); frame = json.load(open(f"{root}/frame.json")); log(f"frame reused from {a.reuse_from}")
    else:
        fout, _ = agent("frame", FRAME_V2 if a.frame == "v2" else S.FRAME_SYS).send(ctx + "\n\nFrame the search now.", timeout=3600)
        open(f"{root}/frame.txt", "w").write(fout); frame = S.last_json(fout); json.dump(frame, open(f"{root}/frame.json", "w"), indent=1)
    log(f"frame: {[c['name'] for c in frame['concepts']]} design={frame.get('design')}")
    concepts = json.dumps(frame, indent=1)
    def reader(i):
        if src and os.path.exists(f"{src}/reader{i}/reader.txt"):
            return S.last_json(open(f"{src}/reader{i}/reader.txt").read())
        d_ = f"{root}/reader{i}"; os.makedirs(d_, exist_ok=True)
        out, _ = agent(f"reader{i}", READER_V6 if a.reader_prompt == "v6" else S.READER_SYS, d_, a.reader_model).send(
            ctx + f"\n\nFIXED CONCEPTS AND RULES:\n{concepts}\n\nYOUR ROUTE: {S.STRANDS[(i - 1) % len(S.STRANDS)]}\n\nBuild your strand now.", timeout=3600)
        open(f"{d_}/reader.txt", "w").write(out); log(f"reader {i} done")
        return S.last_json(out)
    def safe(i):
        try: return reader(i)
        except Exception as e: log(f"reader {i} failed: {str(e)[:200]}"); return None
    with cf.ThreadPoolExecutor(a.n) as ex: readers = [r for r in ex.map(safe, range(1, a.n + 1)) if r]
    json.dump(readers, open(f"{root}/readers.json", "w"), indent=1)
    pm = S.PM(cap.replace("-", "/"), {pmid})
    if a.merge == "v4":
        import merge_v4 as M4
        m = M4.merge4(frame, readers, pm, log, S.COCHRANE_RCT if M4.is_design(frame.get("design")) else None)
    else:
        m = merge2(frame, readers, pm, log, len(readers))
    json.dump(m, open(f"{root}/merge.json", "w"), indent=1, default=list)
    md = f"{R.EV}/runs/{pmid}/{a.label}_merged"; os.makedirs(md, exist_ok=True)
    open(f"{md}/final_plan.txt", "w").write("Code merge of the strand readers (development/validation selection)\n```\n" + (m.get("string_with_design") or m["string"]) + "\n```\n")
    R.manifest(md, {"pmid": pmid, "mode": "concept-strand merge v2 (code only)", "label": a.label + "_merged", "ended": R.now()})
    log(f"merged: {m['records']} records (with design {m.get('records_with_design')}), dev {m['dev_found']}/{len(m['development'])}, val {m['val_found']}/{len(m['validation'])}")
    if a.no_judges:
        meta.update(ended=R.now(), readers_ok=len(readers), judges=False); R.manifest(root, meta); log("done (no judges)"); return
    table = {c: [{k: x.get(k) for k in ("term", "votes", "records", "chosen", "not_chosen", "dropped")} | {"dev": len(x.get("dev", [])), "val": len(x.get("val", []))}
                 for x in sorted(s["terms"], key=lambda x: (not x.get("chosen"), -(x.get("votes") or 0)))[:80]] for c, s in m["stats"].items()}
    hide = ("stats", "validation", "pooled_test_set") if a.merge == "v4" else ("stats",)  # v4: the judges never see the validation records
    slim = {k: v for k, v in m.items() if k not in hide} | {"block_results": {c: {k: v for k, v in s.items() if k not in ("terms", "val_missed")} for c, s in m["stats"].items()}, "term_table_top80": table}
    evidence = ctx + f"\n\nFRAME:\n{concepts}\n\nMERGED CANDIDATE (reader 0), WITH THE TERM TABLE AND VALIDATION RESULTS:\n{json.dumps(slim, indent=1)}"
    rout, _ = agent("reviewer", REVIEWER_SYS + JUDGE_BUDGET).send(evidence + "\n\nReview the merged candidate (reader 0) now.", timeout=3600)
    open(f"{root}/reviewer.txt", "w").write(rout); log("reviewer done")
    aout, _ = agent("adjudicator", ADJUDICATOR_SYS + JUDGE_BUDGET).send(
        evidence + "\n\nREVIEWER FINDINGS:\n" + rout + "\n\nThe merged candidate is the base. Adjudicate now.", timeout=3600)
    open(f"{root}/final_plan.txt", "w").write(aout)
    meta.update(ended=R.now(), readers_ok=len(readers)); R.manifest(root, meta); log("adjudicated")

if __name__ == "__main__":
    main()
