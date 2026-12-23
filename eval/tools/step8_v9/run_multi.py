"""Multi-LLM Step 8 test, after the FAM-SCAN multi-LLM configuration (parallel readers, a reviewer, an adjudicator).

Readers: N parallel STIR-L4 instances (same prompt, same hand-over, separate calls, no shared state), each building
the Step 8 search strategy alone with the capped PubMed tools. No simulated team: each reader records its own
recommendation wherever the team would decide. Reviewer: an observer that derives the expected concept set from
the protocol summary, audits every reader string against it with the tools, and lists issues; it does not choose.
Adjudicator: picks the reader string closest to the protocol, applies reviewer issues only when the protocol and a
tool result support the repair, checks the result with the tools, and returns the final string.

Usage: python3 run_multi.py PMID --version DIR --label multi_eval-c4 [--n 7] [--reader-model sonnet] [--judge-model opus]
"""
import argparse, concurrent.futures as cf, datetime, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_stirl4 as R

READER_MSG = ("[Evaluation harness, not a team member] This session continues an earlier planning session. Steps 1 to 7 "
    "are complete; the protocol summary and the decisions certified are below. Today's date is {d}. In this test no "
    "team member is present: carry out Step 8 (Search Strategy) on your own, now, in this one reply. Wherever Step 8 "
    "asks the team to decide or confirm, record your own recommendation as a DRAFT and go on. Use the PubMed tools for "
    "every count, test set and audit. End your reply with: the test set (PMIDs and how each was found), the block "
    "audit, and the final PubMed search string in one fenced code block.\n\nPROTOCOL SUMMARY GIVEN BY THE TEAM:\n"
    "{packet}\n\nCERTIFIED IN STEPS 1 TO 7:\n{prior}")

REVIEWER_SYS = """You are a silent supervising reviewer: an experienced information specialist who builds and peer-reviews
systematic-review search strategies (PRESS). You are an observer only. Do not select a final string and do not rewrite one.
You have capped PubMed tools; every count you report must come from a tool call.
REVIEW WORKFLOW
1. First derive the expected concept set directly from the protocol summary: the concepts that eligibility requires,
   each read broadly (synonyms, MeSH headings and their entry terms, every member of any named class, older members and
   comparators included), and the qualifiers that belong to screening rather than to the search.
2. Pool the readers' test sets into one reference set. Drop reviews, protocols and records that fail the protocol's
   concepts; add primary studies you find from earlier reviews' reference lists or similar articles, so that every arm,
   population and class member the objectives name is covered. Report how each record was found.
3. Then review reader 1, reader 2, ... in turn against the expected concept set and the pooled set. Run block_audit on
   each reader's string against the pooled set.
ISSUE TYPES
missing_concept_synonym | missing_class_member | unrequired_block (narrows more than the protocol) | qualifier_as_block |
role_or_context_words_as_block | circular_test_set | design_filter_error | syntax_or_field_tag_error |
size_risk (records far above what the concepts need) | untested_term | cross_reader_inconsistency
Report only real findings, each with the reader, the block or term, the evidence (tool counts, test records lost) and the
repair the evidence supports. End with one JSON object in a fenced block:
{"expected_concepts": [...], "pooled_test_set": [{"pmid": "...", "source": "..."}],
 "readers": [{"reader": 1, "records": n, "test_found": n, "test_total": n, "issues": [{"type": "...", "block": "...", "evidence": "...", "repair": "..."}]}]}"""

ADJUDICATOR_SYS = """You are the final search-strategy adjudicator: an experienced information specialist.
You have capped PubMed tools; every count must come from a tool call.
ADJUDICATION WORKFLOW
1. Derive the expected concept set directly from the protocol summary.
2. Choose the reader string closest to the protocol as the base: the one that keeps the most pooled test-set records
   with no unrequired block, at a reasonable size.
3. Apply the reviewer's findings issue by issue, only when the protocol and a tool result support the repair. Use the
   reviewer's issues as an audit checklist, not as independent evidence. You may take terms, members and blocks from
   other readers.
4. Self-audit: run block_audit of your final string against the pooled test set. A block that loses a test record is
   widened with the terms that record uses, or removed if another block still bounds the string. Never AND a qualifier,
   a measurement condition or a role word. Keep every member of a named class.
5. Size: if the final string is far larger than the concepts need, tighten first with a validated design filter that
   the protocol's design allows, then by pruning off-concept terms, and report what each step loses.
RULES
- The search is meant to be more sensitive than the eligibility criteria, which are applied at screening.
- Restrict nothing the protocol leaves unspecified, except by a validated design filter when the review type implies a design.
- Do not invent records or counts.
End with: the base reader and why; each change with its evidence; the final block audit; and the final PubMed search
string in one fenced code block, last in your reply."""

def run_reader(i, pmid, run_root, prompt_f, msg, cap, model):
    d = f"{run_root}_reader{i}"; os.makedirs(d, exist_ok=True)
    a = R.Agent(f"reader{i}", d, prompt_f, R.mcp_config(d, pmid, cap), model=model)
    out, res = a.send(msg)
    open(f"{d}/final_plan.txt", "w").write(out)
    R.manifest(d, {"pmid": pmid, "arm": "stirl4", "mode": "multi-LLM reader", "reader": i, "model": model, "ended": R.now()})
    print(f"[{R.now()}] {pmid} reader {i} done", flush=True)
    return out

def last_block(t):
    b = re.findall(r"```(?:\w+)?\n(.*?)```", t, re.S)
    return b[-1].strip() if b else ""

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pmid"); ap.add_argument("--version", required=True); ap.add_argument("--label", required=True)
    ap.add_argument("--n", type=int, default=7); ap.add_argument("--reader-model", default="sonnet")
    ap.add_argument("--judge-model", default="opus")
    a = ap.parse_args(); R.TOOLSET = "v2"; pmid = a.pmid
    version = os.path.abspath(a.version); prompt_f = f"{version}/release/1.0/STIR-L4_prompt_v1.0.txt"
    root = f"{R.EV}/runs/{pmid}/{a.label}"
    if os.path.exists(f"{root}/final_plan.txt"): sys.exit(f"{root} already has a run")
    os.makedirs(root, exist_ok=True)
    packet, hits = R.packet_text(pmid)
    if hits: sys.exit(f"leakage check found {hits}")
    cap = R.cap_date(pmid); d = datetime.date.fromisoformat(cap).strftime("%-d %B %Y")
    ho = json.load(open(f"{R.EV}/calibration/handover/{pmid}.json"))
    msg = READER_MSG.format(d=d, packet=packet, prior=ho["steps_1_to_7"])
    meta = {"pmid": pmid, "mode": "multi-LLM Step 8 test (FAM-SCAN pattern)", "label": a.label, "n_readers": a.n,
            "reader_model": a.reader_model, "judge_model": a.judge_model, "started": R.now(), "pubmed_cap": cap,
            "stirl4_commit": R.subprocess.run(["git", "-C", version, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip(),
            "prompt_sha256": R.sha(prompt_f), "handover_source": ho["source_run"], "blocked_pmids": [pmid]}
    with cf.ThreadPoolExecutor(a.n) as ex:
        futs = {ex.submit(run_reader, i, pmid, root, prompt_f, msg, cap, a.reader_model): i for i in range(1, a.n + 1)}
        readers = {}
        for f in cf.as_completed(futs):
            try: readers[futs[f]] = f.result()
            except Exception as e: print(pmid, "reader", futs[f], "failed:", e, flush=True)
    pack = "\n\n".join(f"===== READER {i} =====\n{readers[i]}" for i in sorted(readers))
    ctx = f"PROTOCOL SUMMARY:\n{packet}\n\nCERTIFIED IN STEPS 1 TO 7:\n{ho['steps_1_to_7']}\n\nToday's date: {d}.\n\n"
    for name, txt in [("reviewer_system_prompt.txt", REVIEWER_SYS), ("adjudicator_system_prompt.txt", ADJUDICATOR_SYS)]:
        open(f"{root}/{name}", "w").write(txt)
    rev = R.Agent("reviewer", root, f"{root}/reviewer_system_prompt.txt", R.mcp_config(root, pmid, cap), model=a.judge_model)
    rout, _ = rev.send(ctx + f"The {len(readers)} reader outputs follow.\n\n" + pack + "\n\nReview them now.")
    open(f"{root}/reviewer.txt", "w").write(rout); print(f"[{R.now()}] {pmid} reviewer done", flush=True)
    adj = R.Agent("adjudicator", root, f"{root}/adjudicator_system_prompt.txt", R.mcp_config(root, pmid, cap), model=a.judge_model)
    aout, _ = adj.send(ctx + "READER OUTPUTS:\n\n" + pack + "\n\nREVIEWER FINDINGS:\n\n" + rout + "\n\nAdjudicate now.")
    open(f"{root}/final_plan.txt", "w").write(aout)
    meta.update(ended=R.now(), readers_ok=sorted(readers))
    R.manifest(root, meta); print(pmid, "adjudicated:", last_block(aout)[:200].replace("\n", " "), flush=True)

if __name__ == "__main__":
    main()
