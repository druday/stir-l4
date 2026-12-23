"""The packet question of the Step 8 builder v9 (rule R9-1): does the packet say that the review will include documents
other than reports of primary studies?

R9-1 leaves out the records that PubMed types as "Review". That is wrong for a review that includes such documents, so
step8_v9.py adds the limit only when the answer here is "no". A wrong "no" costs studies and a wrong "yes" costs only
size, so one "yes" is enough.

How it is asked. Three independent calls to one model without tools (run_stirl4.Agent, claude-sonnet-5-5). Each call is
a new conversation in a new empty folder outside the project, whose path names nothing (run_full.setup_isolation and
isolate_agents; the CLI's memory is off). The system prompt is QUESTION below, the same for every review, and the only
message is the packet text (run_stirl4.packet_text). Nothing else about the review is given.

How an answer is read, by code. It must be one JSON object with "answer" yes or no. A "yes" must bring a quote, and the
quote must stand in the packet text (compared without regard to case, line breaks and the kind of quotation marks and
dashes). An answer that breaks this is unusable: the call is made again as a new conversation, up to three times more,
and then counts as "yes". A call that brings no answer at all (the client fails or times out) is not an unusable answer:
it is repeated up to three times, and then the script stops without writing a file, so that a fault of the client never
decides the rule. Decision: "yes" when at least one of the three calls counts as "yes", else "no".

QUESTION is fixed: its sha256 is written with every answer, and it is not reworded to make a review pass. It was written
before any call was made and without opening a packet.

The packet is read under run_stirl4.EV, so the script also works in a builder_root folder: through run_full.py, which
sets run_stirl4.EV before it starts a builder script, or with --root DIR. The answer is written to
<root>/runs/PMID/LABEL/documents.json, or to --out FILE. An existing answer is not asked for again and not overwritten.
The logs of the calls stand beside it (documents_calls/, or <FILE without .json>_calls/), with call1.json to call3.json:
what each call has brought so far. When the script stopped before all three were answered, a second start takes the
answered calls from there and asks only the rest; an unusable answer of the first start counts as one of the tries.

Usage: python3 packet_documents.py PMID [--label documents_v9] [--out FILE] [--root DIR]
"""
import argparse, glob, itertools, json, os, re, sys, time, unicodedata
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_stirl4 as R, run_full as F

MODEL, N_CALLS, RETRIES = "claude-sonnet-5-5", 3, 3
VERSION = "packet-documents-1"
QUESTION = """You are given the summary of the protocol of a systematic review. Answer one question about it, from the text of the summary alone.

QUESTION
Does the summary say that the review will include documents other than reports of primary studies?

WHAT THE WORDS MEAN
- A report of a primary study presents data, observations or results that its authors collected, measured or analysed themselves. The design does not matter (trials, observational studies, qualitative studies, case reports, modelling or economic studies). The form of publication does not matter either (journal article, thesis, preprint, conference abstract, trial register entry, unpublished report of a study).
- Other documents are, for example: existing reviews of any kind (narrative reviews, systematic reviews, meta-analyses), guidelines, consensus statements, policy papers, reports by governments, agencies or other organisations, opinion papers, editorials, books.

ANSWER "yes" if the summary says, in any words, that documents of this other kind are eligible, will be included, or are among the documents from which the review will take its evidence. It is enough that they are one kind among several, or that they are eligible under a condition.

ANSWER "no" if the summary does not say this. None of the following makes the answer "yes" on its own:
- the reference lists of reviews, guidelines or reports will be searched to find studies;
- existing reviews, guidelines or reports are mentioned as background, as a reason for the review, as something the review will be compared with, or as something it will inform;
- such documents are excluded;
- "grey literature", "unpublished studies" or "all study designs" is mentioned, without saying that documents other than reports of studies are eligible;
- databases, registers or websites to be searched are named.

Do not use anything you know about the topic or about the published review, and do not reason from what reviews of this kind usually do.

REPLY with one JSON object and nothing else:
{"answer": "yes" or "no", "quote": "..."}
For "yes", the quote is the passage that says so, copied from the summary word for word, as short as possible, with no words left out in the middle. For "no", the quote is an empty string."""

def plain(s):
    """Text for the comparison of a quote with the packet: case, spaces and the kind of quotation marks and dashes do not count."""
    s = unicodedata.normalize("NFKC", s)
    for a, b in (("\u2018\u2019\u201a\u2032`", "'"), ("\u201c\u201d\u201e\u2033\u00ab\u00bb", '"'), ("\u2010\u2011\u2012\u2013\u2014\u2212", "-")): s = re.sub(f"[{a}]", b, s)
    return " ".join(s.lower().split())

def quote_stands(quote, packet):
    q = plain(quote).strip(" \"'.\u2026")
    return bool(re.search(r"\w", q)) and q in plain(packet)

def read_answer(text, packet):
    """(answer, quote, None) for a usable answer, else (None, quote, the reason)."""
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip())
    try: o = json.loads(t, strict=False)
    except ValueError:
        m = re.search(r"\{.*\}", t, re.S)
        try: o = json.loads(m.group(0), strict=False) if m else None
        except ValueError: o = None
    if not isinstance(o, dict): return None, "", "no JSON object"
    ans, quote = str(o.get("answer", "")).strip().lower(), o.get("quote") or ""
    if not isinstance(quote, str): return None, str(quote), "the quote is not a text"
    if ans not in ("yes", "no"): return None, quote, "the answer is not yes or no"
    if ans == "yes" and not quote_stands(quote, packet): return None, quote, "yes, but the quote does not stand in the packet"
    return ans, quote, None

def write_json(obj, path):
    with open(path + ".tmp", "w") as f: json.dump(obj, f, indent=1, ensure_ascii=False)
    os.replace(path + ".tmp", path)

def ask(k, pmid, packet, d, spf, log, pause=20):
    """One of the three independent calls, with its repeats. call<k>.json keeps what it has brought, for a second start."""
    f = f"{d}/call{k}.json"; what = {"call": k, "question_sha256": F.sha_text(QUESTION), "packet_sha256": F.sha_text(packet), "model_asked": MODEL}
    old = json.load(open(f)) if os.path.exists(f) else dict(what, tries=[], client_failures=0, result=None)
    if any(old.get(x) != v for x, v in what.items()): sys.exit(f"{f} belongs to another question, packet or model; move {d} first")
    if old["result"]: log(f"call {k}: answered in an earlier start ({old['result']['answer']}), not asked again"); return old["result"]
    tries, failures, before = old["tries"], old["client_failures"], old["client_failures"]
    def keep(result=None): write_json(dict(what, tries=tries, client_failures=failures, result=result), f); return result
    if tries or failures: log(f"call {k}: goes on from an earlier start ({len(tries)} unusable answers, {failures} failures of the client)")
    while len(tries) <= RETRIES:
        n = next(i for i in itertools.count(1) if not glob.glob(f"{glob.escape(d)}/documents{k}_{i}_*"))   # a name that no try has used
        name = f"documents{k}_{n}"
        ag = R.Agent(name, d, spf, None, tools=False, model=MODEL)
        if os.listdir(ag.cwd) or pmid in ag.cwd: sys.exit(f"the working folder {ag.cwd} is not empty or holds the PMID; nothing was asked")
        try:
            text, res = ag.send(packet, timeout=600)
            if res.get("is_error"): raise RuntimeError(f"the client reported an error: {text[:200]}")
        except Exception as e:   # no answer came back: not an unusable answer
            failures += 1; keep(); log(f"call {k}: the client gave no answer ({type(e).__name__}: {str(e)[:200]})")
            if failures - before > RETRIES: sys.exit(f"call {k} failed {failures - before} times in the client; no answer file was written, and what was answered is kept for the next start")
            time.sleep(pause * (failures - before)); continue
        ans, quote, why = read_answer(text, packet)
        ctx = F.cli_context(d, name, pmid, None, None)   # what the CLI itself recorded as added to the conversation
        if ctx["hits"]: sys.exit(f"call {k}: the CLI gave the agent {'; '.join(ctx['hits'])}; no answer file was written")
        tries.append({"name": name, "answer": ans, "quote": quote, "usable": why is None, "why_not": why, "reply": text[:4000], "session_id": ag.sid,
                      "cwd": ag.cwd, "models_reported": F.model_ids(f"{d}/{name}_events.jsonl"), "cli_context_verified": ctx["verified"]})
        log(f"call {k}, try {len(tries)}: {ans or 'unusable (' + why + ')'}" + (f", quote: {quote[:160]!r}" if ans == "yes" else ""))
        if why is None: return keep({"call": k, "answer": ans, "quote": quote if ans == "yes" else "", "by": "answer", "client_failures": failures, "tries": tries})
        keep()
    return keep({"call": k, "answer": "yes", "quote": "", "by": f"{len(tries)} unusable answers, counted as yes", "client_failures": failures, "tries": tries})

def main():
    ap = argparse.ArgumentParser(description="Ask three times whether the packet says that the review will include documents other than reports of primary studies.")
    ap.add_argument("pmid"); ap.add_argument("--label", default="documents_v9"); ap.add_argument("--out"); ap.add_argument("--root")
    a = ap.parse_args(); pmid = a.pmid
    F.check_pmids([pmid]); F.check_label(a.label)
    if a.root: R.EV = os.path.abspath(a.root)
    out = os.path.abspath(a.out) if a.out else f"{R.EV}/runs/{pmid}/{a.label}/documents.json"
    if os.path.exists(out): sys.exit(f"{out} exists; the question is not asked again")
    packet, hits = R.packet_text(pmid)
    if hits: sys.exit(f"leakage check found {hits}")
    if not packet.strip(): sys.exit("the packet is empty")
    iso = {"agent_cwd_root": os.environ.get(F.CWD_ROOT_ENV), "set_by": "run_full.py"} if getattr(R.Agent, "_isolated", False) else F.setup_isolation(False)
    d = os.path.splitext(out)[0] + "_calls"; os.makedirs(d, exist_ok=True); spf = f"{d}/question.txt"
    with open(spf, "w") as f: f.write(QUESTION)
    log = lambda s: print(f"[{R.now()}] {pmid} {s}", flush=True); started = R.now()
    log(f"packet question {VERSION}, sha256 {F.sha_text(QUESTION)[:12]}, {N_CALLS} calls to {MODEL}")
    calls = [ask(k, pmid, packet, d, spf, log, pause=0 if F.DRY["on"] else 20) for k in range(1, N_CALLS + 1)]
    decision = "yes" if any(c["answer"] == "yes" for c in calls) else "no"
    models = sorted({m for c in calls for t in c["tries"] for m in t["models_reported"]})
    res = {"pmid": pmid, "decision": decision, "decided_by": "answers" if decision == "no" or any(c["answer"] == "yes" and c["by"] == "answer" for c in calls) else "unusable answers only",
           "meaning": "yes: the packet says that the review will include documents other than reports of primary studies, and R9-1 is not applied; no: R9-1 is applied",
           "answers": [{k: c[k] for k in ("call", "answer", "quote", "by")} for c in calls], "question_version": VERSION, "question_sha256": F.sha_text(QUESTION),
           "packet_sha256": F.sha_text(packet), "model_asked": MODEL, "models_reported": models, "models_unexpected": [m for m in models if m != ("dry-run-" if F.DRY["on"] else "") + MODEL],
           "calls": calls, "isolation": iso, "cli": R.CLI, "started": started, "ended": R.now(), "script_sha256": R.sha(os.path.abspath(__file__))}
    write_json(res, out)
    log(f"decision {decision} ({', '.join(c['answer'] for c in calls)}); models {models}" + (f"; UNEXPECTED MODELS {res['models_unexpected']}" if res["models_unexpected"] else ""))

if __name__ == "__main__":
    main()
