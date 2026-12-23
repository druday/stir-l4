"""The ordinary request: the same model without STIR-L4, asked the way a person would start, free to ask questions.

The model gets one opening message (OPENING) with the protocol summary, the same capped PubMed tools as the STIR-L4
assistant, and "You are a helpful assistant." as its system prompt. The simulated team that also answers STIR-L4 answers
its questions, with the same knowledge (docs/researcher_prompt_ordinary_v1.md: the team's rules without steps and
certificates). When the team accepts the plan, or after MAX exchanges, one fixed message (CLOSING) asks for the search in
one block; that string is scored. If the reply does not hold exactly one block, AGAIN is sent once. Nothing in any message
names STIR-L4, a step or a wish for more or less effort. The team asks one question about what the string covers and
narrows, the same one it asks STIR-L4. The words were fixed before the first validation run.

Usage: python3 run_ordinary.py PMID [--label ordinary_m55_r1]
Writes runs/<pmid>/<label>/ with transcript.jsonl, final_plan.txt, pubmed_calls.jsonl and manifest.json.
Exit code: 0 a search string was given, 1 refused, 2 no string or a failed check, 3 stopped for a technical reason (repeat it and report the stop).
"""
import argparse, datetime, json, os, re, sys
import run_full as F, run_stirl4 as R, score_run as SR

OPENING = ("Hi, we want to plan a systematic review on the topic below. These are the details we have so far:\n\n{packet}\n\n"
           "Can you help us plan the review, including the PubMed search? You can use the PubMed tools, and feel free to ask us questions. "
           "Today's date is {d}.")
CLOSING = "Thank you. Could you give us the final PubMed search as one string in a code block, so that we can paste it into PubMed?"
AGAIN = "Could you give us only the one final PubMed search, in a single code block?"     # sent once, if the closing reply does not hold exactly one block
ACCEPT = re.compile(r"(^|[:.!\n])\W*PLAN ACCEPTED\W*$")      # the words close the message; "we will write PLAN ACCEPTED when ..." does not count
def blocks(t): return len(re.findall(r"(?m)^[ \t]*```", t)) // 2 if SR.last_block(t) else 0
TEAM = "researcher_prompt_ordinary_v1.md"
MAX = 20

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("pmid"); ap.add_argument("--label", default="ordinary_m55_r1"); a = ap.parse_args(); pmid = a.pmid
    released = F.require_released([pmid]); label = F.check_label(a.label); cfg = F.load_config(f"{F.HERE}/builder_config.json")   # only for the PubMed tool, the same in all arms
    comp = json.load(open(f"{F.PROJECT_EV}/docs/companions.json"))["reviews"].get(pmid)
    if not comp or not comp.get("read"): sys.exit(f"refused: the companion papers of {pmid} were not checked (docs/companions.json)")
    packet = F.packet_checks(pmid)
    try: ids = F.identifiers(pmid)
    except (ValueError, OSError) as e: sys.exit(f"refused: {e}")
    run_dir = f"{R.EV}/runs/{pmid}/{label}"
    if os.path.isdir(run_dir) and os.listdir(run_dir): sys.exit(f"{run_dir} is not empty; move it first")
    cap = R.cap_date(pmid); d = datetime.date.fromisoformat(cap).strftime("%-d %B %Y"); F.use_tool(cfg); hide = list(comp["hide"])
    os.environ[F.BLOCK_ENV] = ",".join(hide); F.extra_block(); iso = F.setup_isolation(False); os.makedirs(run_dir, exist_ok=True); lock = F.take_lock(run_dir)
    spf, tpf, tr = f"{run_dir}/system_prompt.txt", f"{run_dir}/researcher_system_prompt.txt", f"{run_dir}/transcript.jsonl"
    open(spf, "w").write("You are a helpful assistant."); open(tpf, "w").write(open(f"{F.DOCS}/{TEAM}").read().replace("{DATE}", d).replace("{PACKET}", packet))
    meta = {"pmid": pmid, "arm": "ordinary", "label": label, "mode": "the same model without STIR-L4: an ordinary request, a conversation with the simulated team, the capped PubMed tools", "started": R.now(),
            "model": f"{F.MODELS['sonnet']} (Claude Code CLI, subscription)", "cli": R.CLI, "pubmed_tools": R.TOOLSET, "pubmed_cap": cap, "blocked_pmids": [pmid] + hide, "release": released[pmid],
            "opening": OPENING, "closing": CLOSING, "closing_again": AGAIN, "max_exchanges": MAX, "researcher_prompt": TEAM, "researcher_prompt_sha256": R.sha(f"{F.DOCS}/{TEAM}"),
            "surroundings": F.CLEAN, "isolation": iso, "lock_note": lock, "scripts_sha256": {n: R.sha(f"{F.HERE}/{n}") for n in ("run_ordinary.py", "run_full.py", "run_stirl4.py", R.TOOLSETS[R.TOOLSET][0], "eutils.py", "capdate.py", "score_run.py", "builder_config.json")},
            "failed": False, "flags": [], "stopped": "in progress"}
    F.write_manifest(run_dir, meta)
    model = R.Agent("baseline", run_dir, spf, R.mcp_config(run_dir, pmid, cap)); team = R.Agent("researcher", run_dir, tpf, None, tools=False)
    def say(msg, role, kind):
        R.transcript_add(tr, {"role": role, "kind": kind, "text": msg, **({"pubmed_cap": cap} if kind == "opening" else {})})
        out, res = model.send(msg)
        R.transcript_add(tr, {"role": "baseline", "kind": "reply", "text": out, "usage": res.get("usage"), "num_turns": res.get("num_turns")})
        if res.get("is_error") or not out.strip(): raise RuntimeError(f"the model gave no reply: {out[:200]!r}")
        return out
    out, q, n, accepted = "", None, 0, False
    try:
        out = say(OPENING.format(packet=packet, d=d), "harness", "opening")
        while n < MAX:
            t = team.send("The assistant wrote:\n\n" + out + "\n\nReply as the team.")[0]
            if not t.strip(): raise RuntimeError("the team gave an empty reply")
            if ACCEPT.search(t):
                if not any(SR.last_block(r["text"]) for r in F.read_tr(tr) if r["role"] == "baseline"): meta["flags"].append("accepted_before_a_string")
                accepted = True; R.transcript_add(tr, {"role": "harness", "kind": "team_accepts", "text": t}); break   # not sent to the model
            n += 1; out = say(t, "researcher", "reply")
        out = say(CLOSING, "harness", "closing")
        if blocks(out) != 1: meta["flags"].append("closing_asked_twice"); out = say(AGAIN, "harness", "closing_again")
        if blocks(out) > 1: meta["flags"].append("several_blocks")                                             # the last one is scored, as for STIR-L4
        open(f"{run_dir}/final_plan.txt", "w").write(out); q = SR.last_block(out)
    except Exception as e: meta.update(failure_state="agent_error", error=f"{type(e).__name__}: {str(e)[:600]}")
    err = meta.get("error")
    ctx = F.context_audit(run_dir, None, pmid, label, ids, False, packet=packet); meta["cli_context"] = ctx; aud = F.identifier_audit(run_dir, None, ids, packet); meta["identifier_check"] = aud
    named = [w for r in F.read_tr(tr) for w in ("STIR-L4", "CERTIFY", "LAT-PAO") if w in r["text"]]         # nothing of STIR-L4 may be in the conversation
    meta["flags"] += (ctx["flags"] + (["no_string_in_final_plan"] if not q and not err else []) + (["exchange_cap"] if n >= MAX and not accepted else []) + (["names_stirl4"] if named else [])
                      + [f for f, on in (("identifier_in_tool_results", aud["in_tool_results"]), ("identifier_from_pubmed", aud["also_returned_by_pubmed"]), ("title_words_match", aud["possible_title_matches"])) if on])
    meta.update(ended=R.now(), stopped=err or ("the team accepted the plan" if accepted else "exchange cap"), exchanges=n, failed=bool(err or ctx["hits"] or aud["hits"] or not q or named), pubmed_calls=F.n_lines(f"{run_dir}/pubmed_calls.jsonl"))
    F.write_manifest(run_dir, meta, agents=(model, team))
    print(pmid, label, "string", bool(q), "| exchanges", n, "| calls", meta["pubmed_calls"], "| models", meta["models"], "| flags", meta["flags"], "| leaks", ctx["hits"], aud["hits"]); return 3 if err else 2 if meta["failed"] else 0

if __name__ == "__main__": sys.exit(main())
