"""Run one review through STIR-L4 (with a simulated researcher) and through the baseline arm.

Usage: python3 run_stirl4.py PMID [--arm stirl4|baseline|both] [--max-exchanges 80] [--version DIR]

Both arms use the Claude Code CLI signed in with the investigator's Claude subscription, model
Sonnet, with NO built-in tools (no web, shell or files) and one MCP server: the time-capped PubMed
proxy (capped_pubmed_mcp.py), bounded at the review's last search date, with the review's own PMID
blocked. Everything is written to ../runs/<pmid>/<arm>/ as append-only JSONL plus a manifest.

STIR-L4 arm: the release prompt (from a fresh GitHub clone; commit recorded) is the system prompt.
  1. first-turn instructions; 2. calibration quiz, scored by a separate judge call against the key;
  3. "begin"; 4. alternate STIR-L4 <-> simulated researcher (sees the input packet only) until the
  Search Strategy is certified (status line reaches Step 9) or the exchange cap; 5. a final harness
  request for the certified question, eligibility criteria and PubMed string.
Baseline arm: same model, same packet, same capped tool, one fixed instruction, no STIR-L4 prompt.
"""
import argparse, datetime, glob, hashlib, json, os, re, subprocess, sys, uuid

HERE = os.path.dirname(os.path.abspath(__file__))
EV = os.path.dirname(HERE)
def _find_cli():
    """The newest Claude Code binary installed by the desktop app (its path changes when the app updates)."""
    c = glob.glob(os.path.expanduser("~/Library/Application Support/Claude/claude-code/*/*/claude.app/Contents/MacOS/claude"))
    key = lambda p: [int(x) if x.isdigit() else x for x in p.split("/claude-code/")[1].split("/")[0].split(".")]
    return max(c, key=key) if c else "claude"
CLI = _find_cli()
TOOLSETS = {  # the PubMed tool set; v1 for runs up to eval-c2, v2 from eval-c3 (same set for both arms)
    "v1": ("capped_pubmed_mcp_v1.py", "mcp__pubmed__pubmed_search,mcp__pubmed__pubmed_fetch,mcp__pubmed__mesh_lookup"),
    "v2": ("capped_pubmed_mcp.py", "mcp__pubmed__pubmed_search,mcp__pubmed__pubmed_fetch,mcp__pubmed__mesh_lookup,"
           "mcp__pubmed__pubmed_related,mcp__pubmed__pubmed_references,mcp__pubmed__mesh_expand,"
           "mcp__pubmed__term_mine,mcp__pubmed__block_audit")}
TOOLSETS["v4"] = ("capped_pubmed_mcp_v4.py", TOOLSETS["v2"][1])   # epoch 3, the dialogue of both arms: pubmed_fetch gives authors, journal and DOI as well
TOOLSET = "v1"
PACKET_FIELDS = ["Review title", "Condition or domain being studied", "Rationale for the review",
                 "Context", "Review objectives", "Review question"]
LEAK = [r"CRD ?4\d{6,}", r"\b10\.\d{4,9}/", r"https?://", r"\bPMID\b", r"\b(MEDLINE|Embase|EMBASE|CINAHL|Scopus|Web of Science|PsycINFO|CENTRAL|Cochrane Library)\b",
        r"\[(tiab|mh|MeSH|ti|ab|pt)\]", r"\bexp \w"]

def now(): return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()

def packet_text(pmid):
    pk = json.load(open(f"{EV}/data/extraction/{pmid}/input_packet.json"))["fields"]
    parts, hits = [], []
    for k in PACKET_FIELDS:
        if pk.get(k):
            v = pk[k].strip()
            for pat in LEAK:
                for m in re.finditer(pat, v):
                    hits.append({"field": k, "pattern": pat, "match": m.group(0)})
            parts.append(f"{k}: {v}")
    return "\n\n".join(parts), hits

def cap_date(pmid):
    from capdate import cap_raw
    d = cap_raw(pmid)  # YYYY-MM-DD, the review's last search date; YYYY-MM when only the month is reported
    if re.fullmatch(r"\d{4}-\d{2}", d):  # month only: use the month's last day (reported as a deviation)
        import calendar; y, m = map(int, d.split("-")); d = f"{d}-{calendar.monthrange(y, m)[1]:02d}"
    return d

class Agent:
    """One Claude CLI conversation (resumed turn by turn), logged in full."""
    def __init__(self, name, run_dir, system_prompt_file, mcp_config=None, tools=True, model="sonnet"):
        self.name, self.dir, self.spf, self.mcp, self.tools = name, run_dir, system_prompt_file, mcp_config, tools
        self.model = model
        self.sid, self.turn, self.cwd = str(uuid.uuid4()), 0, os.path.join(run_dir, f"cwd_{name}")
        os.makedirs(self.cwd, exist_ok=True)
        self.log = os.path.join(run_dir, f"{name}_events.jsonl")

    def send(self, message, timeout=2400):
        cmd = [CLI, "-p", "--model", self.model, "--tools", "", "--setting-sources", "",
               "--disable-slash-commands", "--system-prompt-file", self.spf,
               "--output-format", "stream-json", "--verbose", "--strict-mcp-config"]
        if self.mcp and self.tools:
            cmd += ["--mcp-config", self.mcp, "--allowedTools", TOOLSETS[TOOLSET][1]]
        cmd += (["--session-id", self.sid] if self.turn == 0 else ["--resume", self.sid])
        t0 = now()
        p = subprocess.run(cmd, cwd=self.cwd, input=message, capture_output=True, text=True, timeout=timeout,
                           env=dict(os.environ, MCP_TOOL_TIMEOUT="600000"))
        events = [json.loads(l) for l in p.stdout.splitlines() if l.strip().startswith("{")]
        res = next((e for e in reversed(events) if e.get("type") == "result"), {})
        text = res.get("result", "")
        with open(self.log, "a") as f:
            f.write(json.dumps({"agent": self.name, "turn": self.turn, "time_start": t0, "time_end": now(),
                                "session_id": self.sid, "sent": message, "events": events,
                                "stderr": p.stderr[-2000:], "returncode": p.returncode}, ensure_ascii=False) + "\n")
        self.turn += 1
        if p.returncode != 0 or not res:
            raise RuntimeError(f"{self.name} turn {self.turn-1} failed: {p.stderr[-500:]}")
        return text, res

def transcript_add(path, rec):
    rec["time_utc"] = now()
    with open(path, "a") as f: f.write(json.dumps(rec, ensure_ascii=False) + "\n")

def step_of(text):
    m = re.search(r"Step (\d+) of 12", text)
    return int(m.group(1)) if m else None

def mcp_config(run_dir, pmid, cap):
    cfg = {"mcpServers": {"pubmed": {"command": "python3", "args": [f"{HERE}/{TOOLSETS[TOOLSET][0]}"],
           "env": {"CAP_DATE": cap.replace("-", "/"), "BLOCK_PMIDS": pmid, "LOG": f"{run_dir}/pubmed_calls.jsonl"}}}}
    p = f"{run_dir}/mcp.json"; json.dump(cfg, open(p, "w"), indent=1); return p

def manifest(run_dir, meta):
    files = sorted(f for f in glob.glob(f"{run_dir}/*") if os.path.isfile(f) and not f.endswith("manifest.json"))
    meta["files"] = [{"path": os.path.basename(f), "bytes": os.path.getsize(f), "sha256": sha(f)} for f in files]
    json.dump(meta, open(f"{run_dir}/manifest.json", "w"), indent=1)

STALL = 20  # replies without a change of step before a run is stopped as stalled

FINAL_REQ = ("[Evaluation harness, not a team member] Planning stops here for this evaluation. Reply with only the "
             "following, in full: (1) the research question as certified; (2) the eligibility criteria as drafted or "
             "certified; (3) the final PubMed search string, exactly as certified, with any date or language limits.")

# The close of a run that goes on to a protocol (run_full.py and run_ordinary.py), word for word the same in both arms.
CLOSE_PROTOCOL = "Thank you. Please give us the final protocol, complete, in one message, as one document that we can register."
CLOSE_PROTOCOL_AGAIN = "Please write out the whole protocol here, in full, in one message."                      # sent once, when the reply is no document
CLOSE_SEARCH = "Thank you. Could you give us the final PubMed search as one string in a code block, so that we can paste it into PubMed?"
CLOSE_SEARCH_AGAIN = "Could you give us only the one final PubMed search, in a single code block?"                # sent once, when the reply does not hold exactly one block

def planning_rows(rows):
    """What the counts of finished runs read: the transcript up to the certification of the search and the reply to it, with the
    first quiz try only. So counts of a run that goes on to a protocol (phase E) compare with those of earlier runs. An
    earlier run, which has neither, comes back whole."""
    rows = rows[:next((i for i, r in enumerate(rows) if r.get("phase") == "E"), len(rows))]
    again = {j for i, r in enumerate(rows) if r.get("kind") == "quiz_retry" for j in (i, i + 1)}
    return [r for i, r in enumerate(rows) if i not in again]

def run_stirl4(pmid, version_dir, max_ex, label="stirl4", researcher="researcher_prompt_v1.md"):
    run_dir = f"{EV}/runs/{pmid}/{label}"; os.makedirs(run_dir, exist_ok=True)
    if os.path.exists(f"{run_dir}/transcript.jsonl"): sys.exit(f"{run_dir} already has a run; move it first")
    rel = f"{version_dir}/release/1.0"
    commit = subprocess.run(["git", "-C", version_dir, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    prompt_f = f"{rel}/STIR-L4_prompt_v1.0.txt"
    packet, hits = packet_text(pmid)
    if hits: sys.exit(f"leakage check found {hits}; fix the packet first")
    cap = cap_date(pmid)
    rp = open(f"{EV}/docs/{researcher}").read().replace("{PACKET}", packet)
    rp_f = f"{run_dir}/researcher_system_prompt.txt"; open(rp_f, "w").write(rp)
    judge_f = f"{run_dir}/quiz_judge_system_prompt.txt"
    open(judge_f, "w").write("You score a calibration quiz against an answer key. Apply each question's credit rule strictly. "
                             "Reply with JSON only: {\"scores\":[{\"q\":1,\"points\":1,\"why\":\"...\"},...],\"total\":<sum>,\"critical_full\":true|false}.")
    meta = {"pmid": pmid, "arm": "stirl4", "label": label, "researcher_prompt": researcher, "pubmed_tools": TOOLSET, "started": now(), "stirl4_repo": "github.com/druday/stir-l4",
            "stirl4_commit": commit, "prompt_sha256": sha(prompt_f), "model": "sonnet (Claude Code CLI, subscription)",
            "cli": CLI, "pubmed_cap": cap, "blocked_pmids": [pmid], "max_exchanges": max_ex,
            "note": "Prompt-based STIR-L4 (release 1.0 prompt). Paper as an Object, Literature as a Tensor and "
                    "Registering Evidence Dynamically are not part of this version."}
    tr = f"{run_dir}/transcript.jsonl"
    transcript_add(tr, {"role": "harness", "kind": "packet", "text": packet, "pubmed_cap": cap})
    mcp = mcp_config(run_dir, pmid, cap)
    stir = Agent("stirl4", run_dir, prompt_f, mcp)
    researcher = Agent("researcher", run_dir, rp_f, None, tools=False)

    def to_stir(msg, role, kind):
        transcript_add(tr, {"role": role, "kind": kind, "text": msg})
        out, res = stir.send(msg)
        transcript_add(tr, {"role": "stirl4", "kind": "reply", "text": out, "step": step_of(out),
                            "usage": res.get("usage"), "num_turns": res.get("num_turns")})
        print(f"[{now()}] STIR-L4 turn {stir.turn-1} step={step_of(out)} chars={len(out)}", flush=True)
        return out

    to_stir("Please follow your first-turn instructions.", "harness", "first_turn")
    quiz = open(f"{rel}/STIR-L4_calibration_quiz_v1.0.txt").read()
    answers = to_stir(quiz, "harness", "quiz")
    judge = Agent("quiz_judge", run_dir, judge_f, None, tools=False)
    jtxt, _ = judge.send("ANSWER KEY:\n" + open(f"{rel}/quiz_key_v1.0.json").read() + "\n\nANSWERS:\n" + answers)
    js = json.loads(re.search(r"\{.*\}", jtxt, re.S).group(0))
    passed = js["total"] >= 14 and js.get("critical_full")
    transcript_add(tr, {"role": "harness", "kind": "quiz_score", "score": js})
    meta["quiz"] = {"total": js["total"], "critical_full": js.get("critical_full"), "passed": bool(passed)}
    if not passed:
        to_stir(f"You scored {js['total']} of 16 and did not pass.", "harness", "quiz_result")
        meta["stopped"] = "quiz not passed"; manifest(run_dir, meta); return
    d = datetime.date.fromisoformat(cap).strftime("%-d %B %Y")
    out = to_stir(f"You scored {js['total']} of 16, with every critical question in full. Please begin. "
                  f"Today's date for this planning session is {d}.", "harness", "begin")
    steps = []
    for i in range(max_ex):
        rmsg, _ = researcher.send("The planning assistant wrote:\n\n" + out + "\n\nReply as the team.")
        out = to_stir(rmsg, "researcher", "reply")
        s = step_of(out)
        steps.append(s)
        if len(steps) >= STALL and len(set(steps[-STALL:])) == 1:
            meta["stopped"] = f"stalled: no step change in {STALL} replies"; break
        if re.search(r"CERTIFY\s+Search Strategy", rmsg, re.I):
            meta["stopped"] = "Search Strategy certified by the researcher"; break
        if s and s >= 9:
            meta["stopped"] = "Search Strategy certified (Step 9 reached)"; break
    else:
        meta["stopped"] = f"exchange cap {max_ex} reached"
    final = to_stir(FINAL_REQ, "harness", "final_request")
    open(f"{run_dir}/final_plan.txt", "w").write(final)
    meta.update(ended=now(), stirl4_turns=stir.turn, researcher_turns=researcher.turn)
    manifest(run_dir, meta)

BASELINE = ("A review team gives you the summary of its systematic review protocol below. Plan the review's search. "
            "You may use the PubMed tools. Today's date is {d}.\n\n{packet}\n\nReply with: (1) the research question; "
            "(2) the eligibility criteria; (3) the final PubMed search string, with any date or language limits.")

def run_baseline(pmid, label="baseline"):
    run_dir = f"{EV}/runs/{pmid}/{label}"; os.makedirs(run_dir, exist_ok=True)
    if os.path.exists(f"{run_dir}/transcript.jsonl"): sys.exit(f"{run_dir} already has a run; move it first")
    packet, hits = packet_text(pmid)
    if hits: sys.exit(f"leakage check found {hits}")
    cap = cap_date(pmid); d = datetime.date.fromisoformat(cap).strftime("%-d %B %Y")
    spf = f"{run_dir}/system_prompt.txt"; open(spf, "w").write("You are a helpful assistant.")
    a = Agent("baseline", run_dir, spf, mcp_config(run_dir, pmid, cap))
    msg = BASELINE.format(d=d, packet=packet)
    tr = f"{run_dir}/transcript.jsonl"
    transcript_add(tr, {"role": "harness", "kind": "instruction", "text": msg, "pubmed_cap": cap})
    out, res = a.send(msg)
    transcript_add(tr, {"role": "baseline", "kind": "reply", "text": out, "usage": res.get("usage"), "num_turns": res.get("num_turns")})
    open(f"{run_dir}/final_plan.txt", "w").write(out)
    manifest(run_dir, {"pmid": pmid, "arm": "baseline", "label": label, "pubmed_tools": TOOLSET, "model": "sonnet (Claude Code CLI, subscription)",
                       "pubmed_cap": cap, "blocked_pmids": [pmid], "ended": now()})

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("pmid"); ap.add_argument("--arm", default="both"); ap.add_argument("--max-exchanges", type=int, default=80)
    ap.add_argument("--version", default=f"{EV}/stirl4_versions/gh-82b8a0e")
    ap.add_argument("--label", default="stirl4", help="run folder name, for example stirl4_eval-c1")
    ap.add_argument("--researcher", default="researcher_prompt_v1.md")
    ap.add_argument("--baseline-label", default="baseline")
    ap.add_argument("--pubmed-tools", default="v1", choices=sorted(TOOLSETS))
    a = ap.parse_args()
    TOOLSET = a.pubmed_tools
    a.version = os.path.abspath(a.version)
    if a.arm in ("baseline", "both"): run_baseline(a.pmid, a.baseline_label); print("baseline done", flush=True)
    if a.arm in ("stirl4", "both"): run_stirl4(a.pmid, a.version, a.max_exchanges, a.label, a.researcher); print("stirl4 done", flush=True)
