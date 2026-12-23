"""The comparison arm: the same model without STIR-L4, in one conversation.

The model gets the protocol summary that the simulated review team gets in the STIR-L4 arm, the same capped PubMed tools
and one instruction (run_stirl4.BASELINE, unchanged since the first runs), and plans the search on its own. The rest is as
in run_full.py: the exact model id, neutral working folders without memory, the release list, the leak checks, and the
companion papers of the review hidden from the tools (docs/companions.json). One run per review; no rule was made for it.

--ask thorough: the same instruction with one paragraph more, which asks the model to miss as few studies as possible and
to test its search. It answers the question whether a better request to the model alone would do as well as STIR-L4. The
paragraph was fixed on 23 December 2026 (UTC), before its first run, and is the same for every review.

Usage: python3 run_baseline.py PMID [--ask plain|thorough] [--label baseline_m55]   (label for thorough: baseline_thorough_m55)
Writes runs/<pmid>/<label>/ with transcript.jsonl, final_plan.txt, pubmed_calls.jsonl and manifest.json.
Exit code: 0 a search string was given, 1 refused, 2 no string or a failed check.
"""
import argparse, datetime, json, os, sys
import run_full as F, run_stirl4 as R, score_run as SR

THOROUGH = ("\n\nThe search should miss as few eligible studies as possible. Before you give the final string, test your terms in PubMed one by one, "
            "look for further terms and MeSH headings in the relevant records you find, and check that the string retrieves relevant studies "
            "that you found in another way. The tools already apply the date limit, so leave it out of the string.")

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("pmid"); ap.add_argument("--ask", choices=("plain", "thorough"), default="plain"); ap.add_argument("--label"); a = ap.parse_args(); pmid = a.pmid
    a.label = a.label or ("baseline_m55" if a.ask == "plain" else "baseline_thorough_m55")
    released = F.require_released([pmid]); label = F.check_label(a.label); cfg = F.load_config(f"{F.HERE}/builder_config.json")   # for one thing only: the PubMed tool of the STIR-L4 assistant, so that both arms have the same tools
    comp = json.load(open(f"{F.PROJECT_EV}/docs/companions.json"))["reviews"].get(pmid)
    if not comp or not comp.get("read"): sys.exit(f"refused: the companion papers of {pmid} were not checked (docs/companions.json)")
    packet = F.packet_checks(pmid)
    try: ids = F.identifiers(pmid)
    except (ValueError, OSError) as e: sys.exit(f"refused: {e}")
    run_dir = f"{R.EV}/runs/{pmid}/{label}"
    if os.path.isdir(run_dir) and os.listdir(run_dir): sys.exit(f"{run_dir} is not empty; move it first")
    cap = R.cap_date(pmid); d = datetime.date.fromisoformat(cap).strftime("%-d %B %Y"); F.use_tool(cfg); hide = list(comp["hide"])
    os.environ[F.BLOCK_ENV] = ",".join(hide); F.extra_block(); iso = F.setup_isolation(False); os.makedirs(run_dir, exist_ok=True); lock = F.take_lock(run_dir)
    spf = f"{run_dir}/system_prompt.txt"; open(spf, "w").write("You are a helpful assistant.")
    meta = {"pmid": pmid, "arm": "baseline", "ask": a.ask, "label": label, "mode": "the same model without STIR-L4: one conversation, one instruction, the capped PubMed tools", "started": R.now(),
            "model": f"{F.MODELS['sonnet']} (Claude Code CLI, subscription)", "cli": R.CLI, "pubmed_tools": R.TOOLSET, "pubmed_cap": cap, "blocked_pmids": [pmid] + hide, "release": released[pmid],
            "surroundings": F.CLEAN, "isolation": iso, "lock_note": lock, "scripts_sha256": {n: R.sha(f"{F.HERE}/{n}") for n in ("run_baseline.py", "run_full.py", "run_stirl4.py", R.TOOLSETS["v3"][0] if R.TOOLSET == "v3" else "capped_pubmed_mcp.py", "eutils.py", "capdate.py")},
            "failed": False, "flags": [], "stopped": "in progress"}
    F.write_manifest(run_dir, meta); msg = R.BASELINE.format(d=d, packet=packet) + (THOROUGH if a.ask == "thorough" else ""); tr = f"{run_dir}/transcript.jsonl"
    R.transcript_add(tr, {"role": "harness", "kind": "instruction", "text": msg, "pubmed_cap": cap})
    agent = R.Agent("baseline", run_dir, spf, R.mcp_config(run_dir, pmid, cap)); out, res = agent.send(msg)
    R.transcript_add(tr, {"role": "baseline", "kind": "reply", "text": out, "usage": res.get("usage"), "num_turns": res.get("num_turns")})
    open(f"{run_dir}/final_plan.txt", "w").write(out); q = SR.last_block(out)
    ctx = F.context_audit(run_dir, None, pmid, label, ids, False, packet=packet); meta["cli_context"] = ctx; aud = F.identifier_audit(run_dir, None, ids, packet); meta["identifier_check"] = aud
    meta["flags"] += ctx["flags"] + (["no_string_in_final_plan"] if not q else []) + (["identifier_from_pubmed"] if aud["also_returned_by_pubmed"] else [])
    meta.update(ended=R.now(), stopped="the model gave its plan", failed=bool(ctx["hits"] or aud["hits"] or not q), pubmed_calls=F.n_lines(f"{run_dir}/pubmed_calls.jsonl")); F.write_manifest(run_dir, meta, agents=(agent,))
    print(pmid, label, "string", bool(q), "| calls", meta["pubmed_calls"], "| models", meta["models"], "| flags", meta["flags"], "| leaks", ctx["hits"], aud["hits"]); return 2 if meta["failed"] else 0

if __name__ == "__main__": sys.exit(main())
