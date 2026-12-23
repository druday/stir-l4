"""The ordinary request: the same model without STIR-L4, asked the way a person would start, free to ask questions.

The model gets one opening message (OPENING) with the protocol summary, the same capped PubMed tools as the STIR-L4
assistant, and "You are a helpful assistant." as its system prompt. The simulated team that also answers STIR-L4 answers
its questions, with the same knowledge (docs/researcher_prompt_ordinary_v2.md: the team's rules without steps and
certificates). When the team accepts the plan, or after MAX exchanges, the close is word for word that of a STIR-L4 run
(run_full.close_protocol and close_search): one message asks for the final protocol, saved as protocol.md, and one for the
PubMed search in one block, saved as final_plan.txt; that string is scored. Each is asked for once more when the reply is
not a whole document or does not hold exactly one block. Nothing in any message names STIR-L4, a step or a wish for more
or less effort. The team asks one question about what the string covers and narrows, the same one it asks STIR-L4.

Usage: python3 run_ordinary.py PMID [--label ordinary_m55_r1]
       python3 run_ordinary.py --topic-file FILE      a technical trial on an invented topic, only to see that a protocol is saved
Writes runs/<pmid>/<label>/ with transcript.jsonl, protocol.md, final_plan.txt, pubmed_calls.jsonl and manifest.json. A trial
reads no review data and writes runs/trial_<name of FILE>/; FILE is JSON with title, condition, objectives and date (YYYY-MM-DD).
Exit code: 0 a protocol and a search string were given, 1 refused, 2 one of them is missing or a check failed, 3 stopped for a technical reason (repeat it and report the stop).
"""
import argparse, datetime, json, os, re, sys
import run_full as F, run_stirl4 as R, score_run as SR

OPENING = ("Hi, we want to plan a systematic review on the topic below. These are the details we have so far:\n\n{packet}\n\n"
           "Can you help us plan the review? At the end we need a protocol that we can register. You can use the PubMed tools, and feel free to ask us questions. "
           "Today's date is {d}.")
ACCEPT = re.compile(r"(^|[:.!\n])\W*PLAN ACCEPTED\W*$")      # the words close the message; "we will write PLAN ACCEPTED when ..." does not count
TEAM = "researcher_prompt_ordinary_v2.md"
MAX = 35
DONE = "the team accepted the plan"

def trial_topic(path):
    """(name, packet, date) of a technical trial: the invented topic, laid out like a protocol summary."""
    t = json.load(open(path)); name = re.sub(r"[^A-Za-z0-9_-]+", "_", os.path.splitext(os.path.basename(path))[0])
    miss = [k for k in ("title", "condition", "objectives", "date") if not str(t.get(k) or "").strip()]
    if miss: sys.exit(f"{path}: {', '.join(miss)} missing")
    datetime.date.fromisoformat(t["date"])
    return name, "\n\n".join(f"{k}: {t[f].strip()}" for k, f in (("Review title", "title"), ("Condition or domain being studied", "condition"), ("Review objectives", "objectives"))), t["date"]

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("pmid", nargs="?"); ap.add_argument("--label", default="ordinary_m55_r1"); ap.add_argument("--topic-file"); a = ap.parse_args()
    if bool(a.pmid) == bool(a.topic_file): sys.exit("give a PMID or --topic-file, one of the two")
    cfg = F.load_config(f"{F.HERE}/builder_config.json")                # only for the PubMed tool, the same in all arms
    if a.topic_file:
        name, packet, cap = trial_topic(a.topic_file); pmid = label = f"trial_{name}"; ids = None; hide = []; release = None; run_dir = f"{R.EV}/runs/{label}"
    else:
        pmid = a.pmid; released = F.require_released([pmid]); label = F.check_label(a.label); release = released[pmid]
        comp = json.load(open(f"{F.PROJECT_EV}/docs/companions.json"))["reviews"].get(pmid)
        if not comp or not comp.get("read"): sys.exit(f"refused: the companion papers of {pmid} were not checked (docs/companions.json)")
        packet = F.packet_checks(pmid)
        try: ids = F.identifiers(pmid)
        except (ValueError, OSError) as e: sys.exit(f"refused: {e}")
        cap = R.cap_date(pmid); hide = list(comp["hide"]); run_dir = f"{R.EV}/runs/{pmid}/{label}"
    if os.path.isdir(run_dir) and os.listdir(run_dir): sys.exit(f"{run_dir} is not empty; move it first")
    d = datetime.date.fromisoformat(cap).strftime("%-d %B %Y"); F.use_tool(cfg); blocked = ([pmid] if ids else []) + hide
    os.environ[F.BLOCK_ENV] = ",".join(hide); F.extra_block(); iso = F.setup_isolation(False); os.makedirs(run_dir, exist_ok=True); lock = F.take_lock(run_dir)
    spf, tpf, tr = f"{run_dir}/system_prompt.txt", f"{run_dir}/researcher_system_prompt.txt", f"{run_dir}/transcript.jsonl"
    open(spf, "w").write("You are a helpful assistant."); open(tpf, "w").write(open(f"{F.DOCS}/{TEAM}").read().replace("{DATE}", d).replace("{PACKET}", packet))
    meta = {"pmid": pmid, "arm": "ordinary", "label": label, "mode": "the same model without STIR-L4: an ordinary request, a conversation with the simulated team to the protocol, the capped PubMed tools", "started": R.now(),
            "technical_trial": bool(a.topic_file), "model": f"{F.MODELS['sonnet']} (Claude Code CLI, subscription)", "cli": R.CLI, "pubmed_tools": R.TOOLSET, "pubmed_cap": cap, "blocked_pmids": blocked, "release": release,
            "opening": OPENING, "closing": [R.CLOSE_PROTOCOL, R.CLOSE_SEARCH], "closing_again": [R.CLOSE_PROTOCOL_AGAIN, R.CLOSE_SEARCH_AGAIN], "max_exchanges": MAX, "researcher_prompt": TEAM, "researcher_prompt_sha256": R.sha(f"{F.DOCS}/{TEAM}"),
            "surroundings": F.CLEAN, "isolation": iso, "lock_note": lock, "scripts_sha256": {n: R.sha(f"{F.HERE}/{n}") for n in ("run_ordinary.py", "run_full.py", "run_stirl4.py", R.TOOLSETS[R.TOOLSET][0], "eutils.py", "capdate.py", "score_run.py", "builder_config.json")},
            "failed": False, "flags": [], "stopped": "in progress"}
    F.write_manifest(run_dir, meta)
    model = R.Agent("baseline", run_dir, spf, R.mcp_config(run_dir, pmid if ids else "", cap)); team = R.Agent("researcher", run_dir, tpf, None, tools=False)
    def flag(name):
        if name not in meta["flags"]: meta["flags"].append(name)
    def say(msg, kind, role="harness"):
        R.transcript_add(tr, {"role": role, "kind": kind, "text": msg, **({"pubmed_cap": cap} if kind == "opening" else {})})
        out, res = F.send_again(model, msg, flag) if kind.startswith("close") else model.send(msg)      # as in a STIR-L4 run
        R.transcript_add(tr, {"role": "baseline", "kind": "reply", "text": out, "usage": res.get("usage"), "num_turns": res.get("num_turns")})
        if res.get("is_error") or not out.strip(): raise RuntimeError(f"the model gave no reply: {out[:200]!r}")
        return out
    q, n, accepted = None, 0, False
    try:
        out = say(OPENING.format(packet=packet, d=d), "opening")
        while n < MAX:
            t = team.send("The assistant wrote:\n\n" + out + "\n\nReply as the team.")[0]
            if not t.strip(): raise RuntimeError("the team gave an empty reply")
            if ACCEPT.search(t):
                if not any(SR.last_block(r["text"]) for r in F.read_tr(tr) if r["role"] == "baseline"): flag("accepted_before_a_string")
                accepted = True; R.transcript_add(tr, {"role": "harness", "kind": "team_accepts", "text": t}); break   # not sent to the model
            n += 1; out = say(t, "reply", "researcher")
        meta["protocol"] = F.close_protocol(model, say, run_dir, flag)
        q = SR.last_block(F.close_search(say, run_dir, flag))            # with several blocks the last one is scored, as for STIR-L4
    except Exception as e: meta.update(failure_state="agent_error", error=f"{type(e).__name__}: {str(e)[:600]}")
    err = meta.get("error"); written = (meta.get("protocol") or {}).get("written")
    if not err:
        for f, on in (("no_string_in_final_plan", not q), ("protocol_missing", not written), ("exchange_cap", not accepted)):
            if on: flag(f)
        if not (q and written): meta["failure_state"] = "no_string_in_final_plan" if not q else "protocol_missing"
    ctx = aud = {"hits": []}
    if ids:                                                              # a trial has no published review whose traces could be looked for
        ctx = F.context_audit(run_dir, None, pmid, label, ids, False, packet=packet); aud = F.identifier_audit(run_dir, None, ids, packet); meta.update(cli_context=ctx, identifier_check=aud)
        for f in ctx["flags"] + [f for f, on in (("identifier_in_tool_results", aud["in_tool_results"]), ("identifier_from_pubmed", aud["also_returned_by_pubmed"]), ("title_words_match", aud["possible_title_matches"])) if on]: flag(f)
    named = [w for r in F.read_tr(tr) for w in ("STIR-L4", "CERTIFY", "LAT-PAO") if w in r["text"]]         # nothing of STIR-L4 may be in the conversation
    if named: flag("names_stirl4")
    meta.update(ended=R.now(), stopped=err or (DONE if accepted else "exchange cap"), exchanges=n, failed=bool(err or ctx["hits"] or aud["hits"] or not q or not written or named), pubmed_calls=F.n_lines(f"{run_dir}/pubmed_calls.jsonl"))
    F.write_manifest(run_dir, meta, agents=(model, team))
    print(pmid, label, "string", bool(q), "| protocol", bool(written), "| exchanges", n, "| calls", meta["pubmed_calls"], "| models", meta["models"], "| flags", meta["flags"], "| leaks", ctx["hits"], aud["hits"]); return 3 if err else 2 if meta["failed"] else 0

if __name__ == "__main__": sys.exit(main())
