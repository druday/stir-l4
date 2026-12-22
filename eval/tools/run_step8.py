"""Fast calibration test of Step 8 (Search Strategy) only.

STIR-L4 starts at Step 8 from a fixed hand-over: the packet and the question and criteria the team certified in an
earlier full run (calibration/handover/<pmid>.json). The calibration quiz and Steps 1 to 7 are skipped. The
simulated researcher sees the packet only. The run stops when the researcher certifies the search strategy.
Full end-to-end runs are still used for validation and test.

Usage: python3 run_step8.py PMID --version DIR --label fast_eval-c4 [--researcher researcher_prompt_v3.md]
"""
import argparse, datetime, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_stirl4 as R

HANDOVER = ("[Evaluation harness, not a team member] This session continues an earlier planning session with the "
            "same team. Steps 1 to 7 are complete. The team's protocol summary and the decisions the team certified "
            "are recorded below; treat them as already logged and certified, and do not repeat those steps. "
            "Today's date for this planning session is {d}. Begin Step 8 (Search Strategy) with the team now.\n\n"
            "PROTOCOL SUMMARY GIVEN BY THE TEAM:\n{packet}\n\nCERTIFIED IN STEPS 1 TO 7:\n{prior}")
STALL, MAX_EX = 12, 30

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pmid"); ap.add_argument("--version", required=True); ap.add_argument("--label", required=True)
    ap.add_argument("--researcher", default="researcher_prompt_v3.md"); ap.add_argument("--max-exchanges", type=int, default=MAX_EX)
    a = ap.parse_args()
    R.TOOLSET = "v2"
    version = os.path.abspath(a.version); pmid = a.pmid
    run_dir = f"{R.EV}/runs/{pmid}/{a.label}"; os.makedirs(run_dir, exist_ok=True)
    if os.path.exists(f"{run_dir}/transcript.jsonl"): sys.exit(f"{run_dir} already has a run; move it first")
    prompt_f = f"{version}/release/1.0/STIR-L4_prompt_v1.0.txt"
    packet, hits = R.packet_text(pmid)
    if hits: sys.exit(f"leakage check found {hits}")
    cap = R.cap_date(pmid); d = datetime.date.fromisoformat(cap).strftime("%-d %B %Y")
    ho = json.load(open(f"{R.EV}/calibration/handover/{pmid}.json"))
    rp_f = f"{run_dir}/researcher_system_prompt.txt"
    open(rp_f, "w").write(open(f"{R.EV}/docs/{a.researcher}").read().replace("{PACKET}", packet))
    commit = R.subprocess.run(["git", "-C", version, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    meta = {"pmid": pmid, "arm": "stirl4", "mode": "fast Step 8 test", "label": a.label, "researcher_prompt": a.researcher,
            "pubmed_tools": "v2", "started": R.now(), "stirl4_commit": commit, "prompt_sha256": R.sha(prompt_f),
            "model": "sonnet (Claude Code CLI, subscription)", "pubmed_cap": cap, "blocked_pmids": [pmid],
            "handover_source_run": ho["source_run"], "max_exchanges": a.max_exchanges}
    tr = f"{run_dir}/transcript.jsonl"
    stir = R.Agent("stirl4", run_dir, prompt_f, R.mcp_config(run_dir, pmid, cap))
    researcher = R.Agent("researcher", run_dir, rp_f, None, tools=False)
    def to_stir(msg, role, kind):
        R.transcript_add(tr, {"role": role, "kind": kind, "text": msg})
        out, res = stir.send(msg)
        R.transcript_add(tr, {"role": "stirl4", "kind": "reply", "text": out, "step": R.step_of(out),
                              "usage": res.get("usage"), "num_turns": res.get("num_turns")})
        print(f"[{R.now()}] {pmid} STIR-L4 turn {stir.turn-1} step={R.step_of(out)}", flush=True)
        return out
    out = to_stir(HANDOVER.format(d=d, packet=packet, prior=ho["steps_1_to_7"]), "harness", "handover")
    steps = []
    for i in range(a.max_exchanges):
        rmsg, _ = researcher.send("The planning assistant wrote:\n\n" + out + "\n\nReply as the team.")
        out = to_stir(rmsg, "researcher", "reply")
        steps.append(R.step_of(out))
        if re.search(r"CERTIFY\s+Search Strategy", rmsg, re.I): meta["stopped"] = "Search Strategy certified by the researcher"; break
        if steps[-1] and steps[-1] >= 9: meta["stopped"] = "Step 9 reached"; break
        if len(steps) >= STALL and len(set(steps[-STALL:])) == 1 and steps[-1] != 8:
            meta["stopped"] = f"stalled: no step change in {STALL} replies"; break
    else:
        meta["stopped"] = f"exchange cap {a.max_exchanges} reached"
    final = to_stir(R.FINAL_REQ, "harness", "final_request")
    open(f"{run_dir}/final_plan.txt", "w").write(final)
    meta.update(ended=R.now(), stirl4_turns=stir.turn, researcher_turns=researcher.turn)
    R.manifest(run_dir, meta)
    print(pmid, "done:", meta["stopped"], flush=True)

if __name__ == "__main__":
    main()
