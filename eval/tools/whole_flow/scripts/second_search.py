"""One whole PubMed search that the model writes by itself: the silent test of a candidate rule (R10-5). It is NOT part of the
Step 8 builder v10, and no string of a run holds it: second_shadow.py measures beside the runs what it would add.

Why. The builder takes terms from seven readers and trims them on a set of test records. When there are few test records,
a useful specific name looks needless and is trimmed. A whole search, written by the same model from the same text without
sight of the readers' terms or of the test records, misses other reports than the trimmed one.

How it is asked. One call to one model (claude-sonnet-5-5) with the capped PubMed tools of the STIR-L4 assistant, as a new
conversation in a new empty folder that names nothing (run_full.setup_isolation, isolate_agents). The message is WHOLE
below, the same for every review, with the text the builder works from (run_stirl4.packet_text) and the date of the cap.
Nothing else about the review is given, and nothing about the builder.

How the answer is read, by code. The search is the last code block of the reply, on one line, with plain quotation marks.
It can be used when it holds field tags and no numbered lines, its brackets and quotation marks balance, it has no limit on
date or language, PubMed knows its field tags, and it finds at least one record. If not, the call is made again as a new
conversation, up to two times more; after that the result says "usable": false with the reason. A call that brings no answer at all (the client fails or times out) is not an unusable answer: it
is repeated up to three times, and then the script stops without writing a file.

WHOLE is fixed: its sha256 is written with every answer, and it is not reworded for a review.

The answer is written to <root>/runs/PMID/LABEL/second.json, or to --out FILE; an existing answer is not asked for again.
The logs of the calls stand beside it (second_calls/). Root: the evaluation folder, or --root DIR.

Usage: python3 second_search.py PMID [--label second_v10] [--out FILE] [--root DIR]
"""
import argparse, datetime, glob, itertools, json, os, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_stirl4 as R, run_full as F, run_strands as S, score_run as SR

MODEL, TRIES, FAILURES, TOOL = "claude-sonnet-5-5", 3, 3, "capped_pubmed_mcp_v9.py"
VERSION = "second-search-1"
WHOLE = ("A review team gives you the summary of its systematic review protocol below. Plan the review's search. "
         "You may use the PubMed tools. Today's date is {d}.\n\n{packet}\n\nReply with: (1) the research question; "
         "(2) the eligibility criteria; (3) the final PubMed search string in one code block, without limits on date or "
         "language: the tools already apply the date limit.")
DATES = re.compile(r"\[\s*(dp|pdat|crdt|edat|mhda|epdat|ppdat|lr|la|lang|language|date[^\]]*|publication date|entry date|create date)\s*\]", re.I)

def message(packet, cap): return WHOLE.format(d=datetime.date.fromisoformat(cap).strftime("%-d %B %Y"), packet=packet)

def read_search(text):
    """(the search on one line, None) for a search that can be tried in PubMed, else (what was given, the reason)."""
    q = SR.last_block(text or "")
    if not q: return "", "no code block"
    for a, b in (("\u201c\u201d\u201e\u2033\u00ab\u00bb", '"'), ("\u2018\u2019\u2032", "'"), ("\u00a0", " ")): q = re.sub(f"[{a}]", b, q)
    if re.search(r"(?m)^\s*(#?\d+[.):]?\s|#\d+)|#\d+\s+(AND|OR|NOT)\b", q): return q, "numbered lines"
    q = " ".join(q.split())
    if not re.search(r"\[[A-Za-z][^\]]*\]", q): return q, "no field tags"
    if not F.brackets_balance(q): return q, "brackets or quotation marks do not balance"
    if DATES.search(q): return q, "a limit on date or language"
    return q, None

def in_pubmed(q, pm):
    """(records, None), or (None or 0, the reason why PubMed cannot use the search)."""
    r = pm.es(q); bad = (r.get("errorlist") or {}).get("fieldsnotfound") or []
    if r.get("ERROR") or "count" not in r: return None, f"PubMed error: {str(r.get('ERROR'))[:120]}"
    if bad: return int(r["count"]), f"field tags PubMed does not know: {', '.join(map(str, bad))[:120]}"
    return int(r["count"]), None if int(r["count"]) else "no records"

def main():
    ap = argparse.ArgumentParser(description="Ask the model once for a whole PubMed search of its own, for the silent test of candidate rule R10-5.")
    ap.add_argument("pmid"); ap.add_argument("--label", default="second_v10"); ap.add_argument("--out"); ap.add_argument("--root")
    a = ap.parse_args(); pmid = a.pmid
    F.require_released([pmid]); F.check_label(a.label)
    if a.root: R.EV = os.path.abspath(a.root)
    out = os.path.abspath(a.out) if a.out else f"{R.EV}/runs/{pmid}/{a.label}/second.json"
    if os.path.exists(out): sys.exit(f"{out} exists; the search is not asked for again")
    packet, hits = R.packet_text(pmid)
    if hits: sys.exit(f"leakage check found {hits}")
    if not packet.strip(): sys.exit("the packet is empty")
    iso = {"agent_cwd_root": os.environ.get(F.CWD_ROOT_ENV), "set_by": "run_full.py"} if getattr(R.Agent, "_isolated", False) else F.setup_isolation(False)
    F.extra_block(); F.use_tool({"assistant_pubmed_tool": TOOL}); cap = R.cap_date(pmid); pm = S.PM(cap.replace("-", "/"), {pmid}); msg = message(packet, cap)
    d = os.path.splitext(out)[0] + "_calls"; os.makedirs(d, exist_ok=True); spf = f"{d}/system_prompt.txt"
    with open(spf, "w") as f: f.write("You are a helpful assistant.")
    log = lambda s: print(f"[{R.now()}] {pmid} {s}", flush=True); started = R.now(); keep = f"{d}/tries.json"
    what = {"instruction_sha256": F.sha_text(WHOLE), "packet_sha256": F.sha_text(packet), "model_asked": MODEL, "pubmed_cap": cap}
    old = json.load(open(keep)) if os.path.exists(keep) else dict(what, tries=[], client_failures=0)
    if any(old.get(k) != v for k, v in what.items()): sys.exit(f"{keep} belongs to another instruction, packet or model; move {d} first")
    tries, failures, before = old["tries"], old["client_failures"], old["client_failures"]
    log(f"second search {VERSION}, sha256 {F.sha_text(WHOLE)[:12]}, one call to {MODEL}" + (f"; {len(tries)} unusable answers of an earlier start count" if tries else ""))
    while len(tries) < TRIES and not (tries and tries[-1]["usable"]):
        n = next(i for i in itertools.count(1) if not glob.glob(f"{glob.escape(d)}/second_{i}_*")); name = f"second_{n}"
        run = f"{d}/{name}"; os.makedirs(run, exist_ok=True); ag = R.Agent(name, d, spf, R.mcp_config(run, pmid, cap), model=MODEL)
        if os.listdir(ag.cwd) or pmid in ag.cwd: sys.exit(f"the working folder {ag.cwd} is not empty or holds the PMID; nothing was asked")
        try:
            text, res = ag.send(msg, timeout=1500)
            if res.get("is_error"): raise RuntimeError(f"the client reported an error: {text[:200]}")
        except Exception as e:   # no answer came back: not an unusable answer
            failures += 1; F.jdump(dict(what, tries=tries, client_failures=failures), keep); log(f"the client gave no answer ({type(e).__name__}: {str(e)[:200]})")
            if failures - before > FAILURES: sys.exit(f"the call failed {failures - before} times in the client; no answer file was written")
            time.sleep(0 if F.DRY["on"] else 20 * (failures - before)); continue
        q, why = read_search(text); records = None
        if why is None: records, why = in_pubmed(q, pm)
        ctx = F.cli_context(d, name, pmid, None, None)   # what the CLI itself recorded as added to the conversation
        if ctx["hits"]: sys.exit(f"the CLI gave the agent {'; '.join(ctx['hits'])}; no answer file was written")
        tries.append({"name": name, "usable": why is None, "why_not": why, "string": q, "records": records, "reply": text[:12000], "session_id": ag.sid, "cwd": ag.cwd, "num_turns": res.get("num_turns"),
                      "pubmed_calls": F.n_lines(f"{run}/pubmed_calls.jsonl"), "models_reported": F.model_ids(f"{d}/{name}_events.jsonl"), "cli_context_verified": ctx["verified"]})
        F.jdump(dict(what, tries=tries, client_failures=failures), keep); log(f"try {len(tries)}: " + (f"{records} records, {len(q)} characters" if why is None else f"cannot be used ({why})"))
    last = tries[-1]; models = sorted({m for t in tries for m in t["models_reported"]})
    res = {"pmid": pmid, "usable": last["usable"], "string": last["string"] if last["usable"] else None, "records": last["records"] if last["usable"] else None, "why_not": last["why_not"],
           "tries": tries, "client_failures": failures, "instruction_version": VERSION, **what, "pubmed_tool": TOOL, "models_reported": models,
           "models_unexpected": [m for m in models if m != ("dry-run-" if F.DRY["on"] else "") + MODEL], "blocked_pmids": [pmid] + [p for p in os.environ.get(F.BLOCK_ENV, "").split(",") if p],
           "isolation": iso, "cli": R.CLI, "started": started, "ended": R.now(), "script_sha256": R.sha(os.path.abspath(__file__))}
    F.jdump(res, out + ".tmp"); os.replace(out + ".tmp", out)
    log(f"{'usable' if last['usable'] else 'no usable search: ' + str(last['why_not'])}; models {models}" + (f"; UNEXPECTED MODELS {res['models_unexpected']}" if res["models_unexpected"] else ""))

if __name__ == "__main__":
    main()
