"""Build the data for the interactions viewer (interactions_artifact/index.html). No network; safe to re-run.

Writes
- interactions_artifact/data.json: one entry per review folder in ../runs (dialogue runs, baseline, scores, and a
  short list of the Step 8 builder runs that exist), plus the builder versions and their role per group.
- interactions_artifact/flow/<pmid>.json: the whole conversations of one review (runs/<pmid>/full_eval-c*), with every
  tool call, the hand-over to the search builder and the answers of the three reviewers.
- interactions_artifact/builder/<pmid>.json: the full record of the Step 8 builder runs of one review (the input
  packet, the frame, the seven readers with every PubMed call, the code merge, the narrowing elements and the
  code's decisions, pruning, the final string). The page loads it only when that review is opened. Runs that share
  a strands folder or an elements folder store it once.

Home paths, e-mail addresses and keys are removed from every string before it is written, and the written files are
checked for them at the end.
Usage: python3 build_interactions.py"""
import ast, csv, datetime, glob, json, os, re, math
EV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART = f"{EV}/interactions_artifact"
OUT = f"{ART}/data.json"
BDIR = f"{ART}/builder"
FDIR = f"{ART}/flow"     # one file per review with whole conversations: every turn, the hand-over, the panel's answers
MAX_BUILDER_BYTES = 5_000_000
frame = {r["pmid"]: r for r in csv.DictReader(open(f"{EV}/data/frame/frame.csv"))}
elig = {r["pmid"]: r for r in csv.DictReader(open(f"{EV}/data/extraction/eligibility.csv"))}

GROUPS = {1: "33591983 29183961 39513185 39720609 34752479", 2: "40212046 36889791 39724371 40053352 35236664",
          3: "32404325 34765951 35140066 39378035 39379104", 4: "32437700 38596615 41171824 41210387 37965432 34233900",
          5: "40040862 31585960 33428616 32544153 35697365", 6: "41140449 41377907 39993397 40929171 42360746",
          7: "32142510 39374017 35360146 38659976 38449838"}
for _b in (json.load(open(f"{EV}/docs/run_release.json"))["batches"] if os.path.exists(f"{EV}/docs/run_release.json") else []):   # from batch 8 on: the released batches whose conversations all have a certified search
    if isinstance(_b["batch"], int) and _b["batch"] not in GROUPS and all(glob.glob(f"{EV}/runs/{r['pmid']}/full_eval-c*/final_plan.txt") for r in _b["reviews"]): GROUPS[_b["batch"]] = " ".join(r["pmid"] for r in _b["reviews"])
GROUP = {p: g for g, ps in GROUPS.items() for p in ps.split()}
BUILT, HELD = "used to build the rules", "held out; scored once after the rules were frozen"
BUILDER_VERSIONS = [  # label and the role of each group (from the version notes eval-c5.md, eval-c6.md and eval-c7.md)
    {"dir": "ensemble_v5", "label": "Step 8 builder v5", "held_out": [],
     "roles": {"2": "earlier builder; its failures on this group shaped the v6 rules"}},
    {"dir": "ensemble_v6", "label": "Step 8 builder v6 (eval-c5)", "held_out": [3, 4],
     "roles": {"1": BUILT, "2": BUILT, "3": HELD, "4": HELD}},
    {"dir": "ensemble_v7", "label": "Step 8 builder v7 (eval-c6)", "held_out": [4, 5, 6],
     "roles": {"1": BUILT, "2": BUILT, "3": BUILT, "4": HELD, "5": HELD, "6": HELD}},
    {"dir": "ensemble_v8", "label": "Step 8 builder v8 (eval-c7)", "held_out": [6],
     "roles": {"1": BUILT, "2": BUILT, "3": BUILT, "4": BUILT, "5": BUILT, "6": HELD}},
    {"dir": "ensemble_v9", "label": "Step 8 builder v9", "held_out": [],
     "roles": {"1": BUILT, "2": BUILT, "3": BUILT, "4": BUILT, "5": BUILT, "6": BUILT}},
    {"dir": "ensemble_v10", "label": "Step 8 builder v10", "held_out": [],
     "roles": {"1": BUILT, "2": BUILT, "3": BUILT, "4": BUILT, "5": BUILT, "6": BUILT, "7": BUILT}},
]
def scores_shown(pmid):
    """Scores without the arms whose run folder has been set aside (test arms of a builder version)."""
    s = jload(f"{EV}/runs/{pmid}/scores.json")
    if s:
        s["arms"] = {k: v for k, v in s.get("arms", {}).items() if k == "executed" or os.path.isdir(f"{EV}/runs/{pmid}/{k}")}
        for l in ("baseline_m55", "baseline_thorough_m55"):  # the same model without STIR-L4: counted without date lines that repeat the study's own limit, as in the batch tables
            b = jload(f"{EV}/runs/{pmid}/{l}/score_baseline.json")
            if not b: continue
            f, n, ref = set(b["found_no_dates"]), b["records_no_dates"], set(b["ref"])
            s["arms"][l] = {"n_retrieved": n, "recall_n": len(f), "recall": round(len(f) / b["included"], 3), "relative_recall_n": len(f & ref) if ref else None, "relative_ref_n": len(ref) or None,
                            "size_ratio": round(n / b["benchmark"], 2) if b["benchmark"] else None, "records_per_found": round(n / len(f), 1) if f else None, "pubmed_errors": None}
    return s

def jload(path, default=None):
    try:
        with open(path) as f: return json.load(f)
    except (OSError, ValueError): return default

def read(path, default=""):
    try:
        with open(path) as f: return f.read()
    except OSError: return default

HOME = os.path.expanduser("~")
USER = os.path.basename(HOME)
_PATH = re.compile(r"/Users/[^/\s\"'\\]+")
_MAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
_KEY = re.compile(r"(?i)(api[_-]?key[\"']?\s*[=:]\s*[\"']?)[A-Za-z0-9_\-]{8,}")
_CLI_FILE = re.compile(r"(?:~|/Users/[^/\s\"'\\]+)/\.claude/[^\s\"'\\]+")  # a file the CLI saved under the home folder
_DASHED = re.compile(r"-Users-[A-Za-z0-9_.\-]+")  # a home path written with dashes (the CLI's project folder name)
LEAKS = re.compile(r"/Users/|/Library/|CloudStorage|OneDrive|\.claude|-Users-")
def scrub(o):
    """Remove home paths (plain or written with dashes), e-mail addresses and keys from every string in a JSON-like object."""
    if isinstance(o, str):
        if "/" in o or "@" in o or USER in o or "key" in o.lower() or "-Users-" in o:
            o = _DASHED.sub("[local path]", _CLI_FILE.sub("[local file]", o))
            o = _PATH.sub("~", o.replace(HOME, "~"))
            o = re.sub(r"~/Library/[^\"'\\\n]*", "[local path]", o)
            if USER and len(USER) > 3: o = o.replace(USER, "user")
            o = _KEY.sub(r"\1[removed]", _MAIL.sub("[e-mail removed]", o))
        return o
    if isinstance(o, list): return [scrub(x) for x in o]
    if isinstance(o, dict): return {k: scrub(v) for k, v in o.items()}
    return o

def clip(s, n=4000):
    s = s if isinstance(s, str) else json.dumps(s, ensure_ascii=False)
    return s if len(s) <= n else s[:n] + f"\n… ({len(s) - n} more characters in the run record)"

def tool_calls(events):
    """Tool calls and results inside one CLI turn, in order."""
    calls, by_id = [], {}
    for e in events:
        if e.get("type") == "assistant":
            for b in e["message"].get("content", []):
                if b.get("type") == "tool_use":
                    c = {"tool": b["name"].replace("mcp__pubmed__", ""), "input": b.get("input"), "result": ""}
                    by_id[b["id"]] = c; calls.append(c)
        elif e.get("type") == "user":
            for b in (e.get("message", {}).get("content") or []):
                if isinstance(b, dict) and b.get("type") == "tool_result" and b.get("tool_use_id") in by_id:
                    cont = b.get("content")
                    txt = "".join(x.get("text", "") for x in cont) if isinstance(cont, list) else str(cont)
                    by_id[b["tool_use_id"]]["result"] = clip(txt, 3000)
    return calls

VLABEL = {"stirl4": "v1.0 (GitHub main 82b8a0e)", "stirl4_eval-c1": "eval-c1 (5c5818b)", "stirl4_eval-c2": "eval-c2 (b527245)", "stirl4_eval-c3": "eval-c3 (8446b99, PubMed tools 2.0)", "stirl4_eval-c3.1": "eval-c3.1 (06e3f9a, PubMed tools 2.1)", "stirl4_eval-c3.2": "eval-c3.2 (2340e73, PubMed tools 2.2)", "stirl4_eval-c4": "eval-c4 (1b5447f)", "fast_eval-c3.2": "eval-c3.2, fast Step 8 test", "fast_eval-c4": "eval-c4 (1b5447f), fast Step 8 test"}

def arm(pmid, name):
    d = f"{EV}/runs/{pmid}/{name}"
    if not os.path.exists(f"{d}/transcript.jsonl"): return None
    tr = [json.loads(l) for l in open(f"{d}/transcript.jsonl")]
    agent = "stirl4" if name.startswith("stirl4") else "baseline"
    ev = [json.loads(l) for l in open(f"{d}/{agent}_events.jsonl")] if os.path.exists(f"{d}/{agent}_events.jsonl") else []
    turns, k = [], 0
    for r in tr:
        t = {"role": r["role"], "kind": r.get("kind"), "text": r.get("text", ""), "time": r.get("time_utc")}
        if r["role"] in ("stirl4", "baseline"):
            t["step"] = r.get("step"); t["tools"] = tool_calls(ev[k]["events"]) if k < len(ev) else []; k += 1
        if r.get("kind") == "quiz_score": t["score"] = r["score"]
        turns.append(t)
    man = jload(f"{d}/manifest.json") or {"status": "running"}
    for r in tr:  # while a run is in progress there is no manifest yet: take what the transcript holds
        if r.get("pubmed_cap"): man.setdefault("pubmed_cap", r["pubmed_cap"])
        if r.get("kind") == "quiz_score":
            man.setdefault("quiz", {"total": r["score"]["total"], "critical_full": r["score"].get("critical_full")})
    if name.startswith("stirl4") and "stirl4_commit" not in man:
        vdir = "eval-c" + name.split("eval-c")[1] if "eval-c" in name else "gh-82b8a0e"
        man["stirl4_commit"] = os.popen(f"git -C {EV}/stirl4_versions/{vdir} rev-parse HEAD").read().strip()
        man.setdefault("model", "Claude Sonnet 5.5 (Claude Code CLI, subscription)")
    final = read(f"{d}/final_plan.txt")
    n_pub = sum(1 for _ in open(f"{d}/pubmed_calls.jsonl")) if os.path.exists(f"{d}/pubmed_calls.jsonl") else 0
    return {"turns": turns, "manifest": {k2: v for k2, v in man.items() if k2 not in ("files", "cli")}, "final": final, "n_pubmed_calls": n_pub,
            "files": man.get("files", [])}

# ---------------------------------------------------------------- Step 8 builder runs

def last_json(t):
    """The last fenced JSON object in an agent's answer (same rule as run_strands.last_json)."""
    for b in reversed(re.findall(r"```(?:json)?\s*\n(.*?)```", t, re.S)):
        try: return json.loads(b, strict=False)
        except ValueError: continue
    return None

def fenced(t):
    """The last fenced block of a final_plan.txt (the string itself)."""
    m = re.findall(r"```[a-z]*\s*\n(.*?)```", t, re.S)
    return m[-1].strip() if m else ""

def strand_routes():
    """The seven discovery routes, read (not imported) from run_strands.py; used when a reader's own record lacks it."""
    try:
        for node in ast.parse(read(f"{EV}/scripts/run_strands.py")).body:
            if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "STRANDS" for t in node.targets):
                return ast.literal_eval(node.value)
    except (SyntaxError, ValueError): pass
    return []
ROUTES = strand_routes()

def script_consts(script):
    """Upper-case constants assigned from literals at the top level of a script (read, not imported)."""
    out = {}
    try: body = ast.parse(read(f"{EV}/scripts/{script}")).body
    except SyntaxError: return out
    for node in body:
        if not isinstance(node, ast.Assign) or len(node.targets) != 1: continue
        t = node.targets[0]
        try: v = ast.literal_eval(node.value)
        except (ValueError, SyntaxError): continue
        if isinstance(t, ast.Name) and t.id.isupper(): out[t.id] = v
        elif isinstance(t, ast.Tuple) and isinstance(v, tuple) and len(t.elts) == len(v):
            out.update({e.id: x for e, x in zip(t.elts, v) if isinstance(e, ast.Name) and e.id.isupper()})
    return out
RULE_KEYS = {"MIN_CUT": "min_cut", "MAX_LOSS": "max_dev_loss", "MIN_CIT": "min_citation_records", "FLOOR": "floor",
             "LONG": "long_string", "MIN_EVID": "min_evidence"}
def step8_rules(version):
    """The thresholds of a step8_<version>.py builder and its fixed observational-design block."""
    c = script_consts(f"step8_{version}.py")
    return {v: c[k] for k, v in RULE_KEYS.items() if k in c}, ({"OBS": c["D_OBS"]} if isinstance(c.get("D_OBS"), str) else {})

def reader_route(d, i):
    """The route the reader was given: in the message sent to it (first record of its events file)."""
    try:
        with open(f"{d}/reader{i}_events.jsonl") as f: sent = json.loads(f.readline()).get("sent", "")
        m = re.search(r"YOUR ROUTE:\s*(.*?)\n\s*\nBuild your strand now", sent, re.S)
        if m: return m.group(1).strip()
    except (OSError, ValueError): pass
    return ROUTES[(i - 1) % len(ROUTES)] if ROUTES else ""

UNITS = (("count", {"pubmed_search": "records", "mesh_lookup": "headings"}), ("string_records", "records"), ("n_records", "records mined"),
         ("n_related_inside_bound_listed", "related records"), ("n_inside_bound", "references"), ("pubmed_count_mh", "records under the heading"))
def call_count(tool, res):
    if not isinstance(res, dict): return None, None
    for k, unit in UNITS:
        if isinstance(res.get(k), int): return res[k], (unit.get(tool, "results") if isinstance(unit, dict) else unit)
    if isinstance(res.get("records"), list): return len(res["records"]), "records"
    return None, None

def pubmed_calls(path, n_clip):
    """Every call in a pubmed_calls.jsonl: tool, input, a count where the result has one, and the result clipped."""
    out = []
    if not os.path.exists(path): return out
    for line in open(path):
        try: c = json.loads(line)
        except ValueError: continue
        args = c.get("arguments")
        if len(json.dumps(args, ensure_ascii=False)) > 1200: args = clip(args, 1200)
        res = c.get("result")
        n, unit = call_count(c.get("tool"), res)
        item = {"tool": c.get("tool"), "input": args, "time": c.get("time_utc"),
                "result": clip(res if res is not None else "", n_clip)}
        if n is not None: item["count"], item["unit"] = n, unit
        if "error" in c: item["error"] = clip(str(c["error"]), 400)
        out.append(item)
    return out

def reader_source(pmid, label, base=None):
    """The folder that holds reader1..7 for a strands run: the run itself, or the earlier run it reused them from."""
    seen = set(); base = base or f"{EV}/runs/{pmid}"
    while label and label not in seen:
        seen.add(label); d = f"{base}/{label}"
        if os.path.exists(f"{d}/reader1/reader.txt"): return label
        label = (jload(f"{d}/manifest.json") or {}).get("reused_from")
    return None

PACKET_FIELDS = script_consts("run_stirl4.py").get("PACKET_FIELDS") or []
def packet_text(pmid, events):
    """The input packet: as it stands in the message sent to the framing step or a reader, else rebuilt from the
    stored packet in the order run_stirl4.packet_text uses."""
    for path in events:
        try:
            with open(path) as f: sent = json.loads(f.readline()).get("sent", "")
            m = re.search(r"PROTOCOL SUMMARY GIVEN BY THE TEAM:\n(.*?)\n\nToday's date:", sent, re.S)
            if m: return m.group(1), "the message sent to the agent"
        except (OSError, ValueError): pass
    pk = (jload(f"{EV}/data/extraction/{pmid}/input_packet.json") or {}).get("fields") or {}
    txt = "\n\n".join(f"{k}: {pk[k].strip()}" for k in PACKET_FIELDS if pk.get(k))
    return txt, "the stored input packet" if txt else None

def strands_pack(pmid, label, n_clip, base=None):
    base = base or f"{EV}/runs/{pmid}"; d = f"{base}/{label}"
    fr = jload(f"{d}/frame.json") or {}
    man = jload(f"{d}/manifest.json") or {}
    src = reader_source(pmid, label, base); sd = f"{base}/{src}" if src else None
    parsed = jload(f"{d}/readers.json") or []
    n_readers = max(man.get("n_readers") or 0, len(parsed), len(glob.glob(f"{sd}/reader[0-9]*")) if sd else 0)
    readers = []
    for i in range(1, n_readers + 1):
        rd = f"{sd}/reader{i}" if sd else None
        answer = read(f"{rd}/reader.txt") if rd else ""
        # readers.json drops a reader whose answer did not parse, so its index is the reader number only when all are there
        p = (parsed[i - 1] if len(parsed) == n_readers else last_json(answer)) or {}
        calls = pubmed_calls(f"{rd}/pubmed_calls.jsonl", n_clip) if rd else []
        readers.append({"n": i, "route": reader_route(rd, i) if rd else (ROUTES[(i - 1) % len(ROUTES)] if ROUTES else ""),
                        "parsed": bool(p), "terms": {c: len(v) for c, v in (p.get("blocks") or {}).items()},
                        "test_set": [{k: t.get(k) for k in ("pmid", "route_type", "route") if t.get(k) is not None}
                                     for t in (p.get("test_set") or []) if isinstance(t, dict)],
                        "notes": p.get("notes") or "", "answer": clip(answer, 20000), "n_calls": len(calls), "calls": calls})
    m = jload(f"{d}/merge_v4_diag.json") or jload(f"{d}/merge.json") or {}
    cost = {(t.get("concept"), t.get("term")): t for t in (jload(f"{d}/marginal_v4.json") or {}).get("terms", [])}
    concepts = []
    for c in fr.get("concepts", []):
        s = (m.get("stats") or {}).get(c.get("id")) or {}
        chosen = [t for t in s.get("terms", []) if t.get("chosen")]
        concepts.append({"id": c.get("id"), "name": c.get("name"), "proposed": len(s.get("terms", [])), "chosen": len(chosen),
                         "block_records": s.get("block_records"), "dev_found": s.get("dev_found"), "val_found": s.get("val_found"),
                         "terms": [{"term": t["term"], "votes": t.get("votes"), "records": t.get("records"),
                                    "dev": len(t.get("dev") or []), "val": len(t.get("val") or []), "why": t.get("chosen"),
                                    "cost": cost.get((c.get("id"), t["term"]), {}).get("delta_records")} for t in chosen]})
    merge = {"test_set": len(m.get("pooled_test_set") or []), "development": len(m.get("development") or []),
             "validation": len(m.get("validation") or []), "saturation": m.get("saturation"), "records": m.get("records"),
             "dev_found": m.get("dev_found"), "val_found": m.get("val_found"), "design_filter": m.get("design_filter"),
             "length": len(m.get("string") or ""), "concepts": concepts} if m else None
    packet, packet_from = packet_text(pmid, [f"{d}/frame_events.jsonl"] + ([f"{sd}/reader1/reader1_events.jsonl"] if sd else []))
    return {"dir": label, "readers_from": src, "pubmed_cap": man.get("pubmed_cap"), "packet": packet, "packet_from": packet_from,
            "models": {"frame": man.get("judge_model"), "readers": man.get("reader_model")},
            "frame": {"concepts": [{k: c.get(k) for k in ("id", "name", "broad_reading", "headings", "members")} for c in fr.get("concepts", [])],
                      "design": fr.get("design"), "design_reason": fr.get("design_reason"), "screening_only": fr.get("screening_only")},
            "readers": readers, "merge": merge}

def elements_pack(pmid, label, base=None):
    d = f"{base or f'{EV}/runs/{pmid}'}/{label}"
    o = jload(f"{d}/optional.json") or {}
    man = jload(f"{d}/manifest.json") or {}
    return {"dir": label, "model": man.get("model"), "measured_on": man.get("base"), "rule": o.get("rule"),
            "elements": [{k: e.get(k) for k in ("id", "kind", "protocol_quote", "block")} for e in o.get("elements", [])]}

def builder_run(pmid, bdir):
    """One builder run: which folders it used, the code's decisions, what pruning did, and the final string."""
    d = f"{EV}/runs/{pmid}/{bdir}"
    if not os.path.isdir(d): return None
    man = jload(f"{d}/manifest.json") or {}
    final = fenced(read(f"{d}/final_plan.txt"))
    if bdir == "ensemble_v5":  # v5 wrote no manifest: pipeline_v5.sh fixes the folders, and pruning is in the strands folder
        strands, elements = "strands_v5", "optional_v5"
        pr = jload(f"{EV}/runs/{pmid}/{strands}/prune_headings_v5.json") or {}
        op = jload(f"{EV}/runs/{pmid}/{elements}/optional.json") or {}
        step = {"merged_records": op.get("base_records"), "narrowed_records": pr.get("start_records"), "records": pr.get("records"),
                "dev": pr.get("dev"), "val": pr.get("val"), "length": len(pr.get("string") or final) or None,
                "protected": pr.get("protected"), "dropped": pr.get("dropped"), "n_dropped": pr.get("n_dropped"),
                "decisions": [{"id": e.get("id"), "kind": e.get("kind"), "cut": e.get("cut"), "dev_lost": e.get("dev_lost"),
                               "val_lost": e.get("val_lost"), "records": e.get("records"), "added": bool(e.get("added")),
                               "note": e.get("added") or e.get("why_not")} for e in op.get("elements", [])]}
        final = final or pr.get("string") or ""
        rules, fixed = op.get("rule") or {}, {}
    else:
        strands, elements = man.get("strands"), man.get("elements")
        step = jload(f"{d}/step8_{bdir.split('_')[-1]}.json") or {}
        final = final or step.get("string") or ""
        step = {k: v for k, v in step.items() if k != "string"}
        rules, fixed = step8_rules(bdir.split("_")[-1])
    if not final and not step: return None
    return {"dir": bdir, "label": next(v["label"] for v in BUILDER_VERSIONS if v["dir"] == bdir), "mode": man.get("mode"),
            "ended": man.get("ended"), "strands": strands, "elements": elements, "rules": rules, "fixed_blocks": fixed, "step8": step,
            "final": {"string": final, "records": step.get("records"), "dev": step.get("dev"), "val": step.get("val"),
                      "length": step.get("length") or len(final)}}

# ---------------------------------------------------------------- whole conversations (run_full.py, from batch 6 on)

ARM_A = [("ensemble_v8_m55", "String A, Sonnet 5.5 and Opus 5.5"), ("ensemble_v8_m55_rep", "String A, repeat build"),
         ("ensemble_v9_m55", "String A, builder v9, Sonnet 5.5 and Opus 5.5"), ("ensemble_v9_m55_rep", "String A, builder v9, repeat build"),
         ("ensemble_v10_m55", "String A, builder v10, Sonnet 5.5 and Opus 5.5"), ("ensemble_v10_m55_rep", "String A, builder v10, repeat build")]
def flow_version(pmid, bdir, src):
    """Of one build of a whole-flow batch: the builder version (from the name of its result file) and the names of its
    strands and elements folders (from the manifest of the run; without one, those of v8)."""
    names = " ".join(sorted(os.path.basename(f) for f in glob.glob(f"{EV}/runs/{pmid}/{bdir}/step8_v*.json")))
    v = re.findall(r"step8_(v\d+)[.]json", names)
    L = ((jload(f"{EV}/runs/{pmid}/{src}/manifest.json") or {}).get("builder") or {}).get("labels") or {}
    return v[0] if v else "v8", L.get("strands") or "strands_v6", L.get("elements") or "optional_v6"
def flow_labels(pmid):
    return sorted(os.path.basename(d) for d in glob.glob(f"{EV}/runs/{pmid}/full_eval-c*")
                  if os.path.isdir(d) and not d.endswith("_built") and os.path.exists(f"{d}/transcript.jsonl"))

def flow_builders(pmid):
    """The builder runs of the whole-flow batches. Their work files are under <folder>/builder_root."""
    out = [(d, t, d) for d, t in ARM_A] + [(f"{l}_built", f"String B, from the conversation ({l[5:]})", l) for l in flow_labels(pmid)]
    runs, packs = [], {"strands": {}, "elements": {}}
    for bdir, text, src in out:
        d, base = f"{EV}/runs/{pmid}/{bdir}", f"{EV}/runs/{pmid}/{src}/builder_root/runs/{pmid}"
        final = fenced(read(f"{d}/final_plan.txt"))
        if not final: continue
        ver, strands, elements = flow_version(pmid, bdir, src)
        step = {k: v for k, v in (jload(f"{d}/step8_{ver}.json") or {}).items() if k != "string"}
        rules, fixed = step8_rules(ver); sk, ek = f"{src}/{strands}", f"{src}/{elements}"
        packs["strands"][sk], packs["elements"][ek] = base, base
        man = jload(f"{d}/manifest.json") or {}
        runs.append({"dir": bdir, "label": text, "mode": man.get("mode"), "ended": man.get("ended"), "strands": sk, "elements": ek, "rules": rules,
                     "fixed_blocks": fixed, "step8": step, "final": {"string": final, "records": step.get("records"), "dev": step.get("dev"),
                     "val": step.get("val"), "length": step.get("length") or len(final)}})
    return runs, packs

SEAT = {"C1": "Senior physician of the specialty", "L": "Senior health sciences librarian"}
SEAT_C2 = {"A": "Second physician of the specialty", "B": "Nurse researcher in the specialty", "C": "Informatics nurse leader"}
FLOW_KEYS = ("started", "ended", "stopped", "failed", "failure_state", "flags", "quiz", "pubmed_cap", "exchanges_to_seam", "step8_exchanges", "stirl4_commit",
             "researcher_prompt", "models_set", "string_check", "certified_by", "protocol_certified", "protocol_exchanges", "protocol")
def flow_summary(pmid, label):
    """What the review list needs: how the run ended, coverage of strings A, B and C (counts only) and the panel's medians."""
    d = f"{EV}/runs/{pmid}/{label}"; man = jload(f"{d}/manifest.json") or {}
    rel = man.get("release") or {}
    out = {"dir": label, "label": label[5:], "batch": rel.get("batch"), "rank": rel.get("training_rank"), "trial": rel.get("use") == "wiring check only",
           **{k: man.get(k) for k in FLOW_KEYS}}
    c = ((jload(f"{EV}/runs/{pmid}/compare.json") or {}).get("by_label") or {}).get(label)
    if c:
        out["coverage"] = {k: {x: v.get(x) for x in ("scored", "why", "found_n", "reference_n", "records", "size_ratio")} for k, v in c["arms"].items()}
        out.update(in_gate=c.get("in_gate"), size_benchmark=c.get("size_benchmark"))
    p = jload(f"{d}/panel_v1/panel_review.json")
    if p: out["panel"] = {"variant": p["variant"], "domain": p["domain"], "would_use": p["would_use"], "redundancies_confirmed": p["redundancies_confirmed"],
                          "medians": {q: v["median"] for q, v in p["items"].items()}, "split": [q for q, v in p["items"].items() if v["split"]]}
    return out

def flow_run(pmid, label):
    d = f"{EV}/runs/{pmid}/{label}"; tr = [json.loads(l) for l in open(f"{d}/transcript.jsonl")]
    ev = [json.loads(l) for l in open(f"{d}/stirl4_events.jsonl")] if os.path.exists(f"{d}/stirl4_events.jsonl") else []
    turns, k = [], 0
    for r in tr:
        t = {"role": r["role"], "kind": r.get("kind"), "phase": r.get("phase"), "text": r.get("text", ""), "time": r.get("time_utc")}
        if r["role"] == "stirl4": t["step"] = r.get("step"); t["tools"] = tool_calls(ev[k]["events"]) if k < len(ev) else []; k += 1
        if r.get("kind") == "quiz_score": t["score"] = r["score"]
        turns.append(t)
    man = jload(f"{d}/manifest.json") or {}; p = jload(f"{d}/panel_v1/panel_review.json")
    if p: p["seats"] = {"C1": SEAT["C1"], "C2": SEAT_C2.get(p["variant"], ""), "L": SEAT["L"]}
    return {"dir": label, "turns": turns, "final": read(f"{d}/final_plan.txt"), "string_check": jload(f"{d}/string_check.json"), "panel": p,
            "files": [f for f in man.get("files", []) if not f["path"].startswith("cwd_")]}

def write_flow(pmid):
    labels = flow_labels(pmid)
    if not labels: return [], 0
    s = json.dumps(scrub({"pmid": pmid, "runs": [flow_run(pmid, l) for l in labels]}), ensure_ascii=False)
    with open(f"{FDIR}/{pmid}.json", "w") as f: f.write(s)
    return [flow_summary(pmid, l) for l in labels], len(s.encode())

def panel_batches():
    """The grouped suggestions of each batch, from calibration/panel/batch_<n>.json."""
    out = []
    for f in sorted(glob.glob(f"{EV}/calibration/panel/batch_*.json")):
        b = jload(f) or {}
        if "wiring check only" in (b.get("use") or []): continue
        out.append({k: b.get(k) for k in ("batch", "label", "groups", "cells", "cells_within_one_point", "share_within_one_point")})
    return out

def builder_file(pmid, n_clip=1500):
    runs = [b for b in (builder_run(pmid, v["dir"]) for v in BUILDER_VERSIONS) if b]
    fr, fp = flow_builders(pmid)
    if not runs and not fr: return None
    out = {"pmid": pmid, "built": datetime.date.today().isoformat(),
           "clipped": f"Each PubMed result is clipped to {n_clip:,} characters and each reader's final answer to 20,000; the run files hold them in full.",
           "strands": {s: strands_pack(pmid, s, n_clip) for s in sorted({b["strands"] for b in runs if b["strands"]})},
           "elements": {e: elements_pack(pmid, e) for e in sorted({b["elements"] for b in runs if b["elements"]})},
           "builders": runs + fr}
    for k, base in fp["strands"].items(): out["strands"][k] = strands_pack(pmid, os.path.basename(k), n_clip, base)
    for k, base in fp["elements"].items(): out["elements"][k] = elements_pack(pmid, os.path.basename(k), base)
    return scrub(out)

def write_builder(pmid):
    """Write builder/<pmid>.json, clipping PubMed results harder if the file would pass the size limit."""
    for n_clip in (1500, 800, 400, 150):
        out = builder_file(pmid, n_clip)
        if out is None: return None, 0
        s = json.dumps(out, ensure_ascii=False)
        if len(s.encode()) <= MAX_BUILDER_BYTES or n_clip == 150: break
    if n_clip < 1500: out["clipped"] = "Clipped harder than usual to keep this file small. " + out["clipped"]; s = json.dumps(out, ensure_ascii=False)
    with open(f"{BDIR}/{pmid}.json", "w") as f: f.write(s)
    short = [{"label": b["label"], "dir": b["dir"], "records": b["final"]["records"], "dev": b["final"]["dev"], "val": b["final"]["val"],
              "length": b["final"]["length"], "strands": b["strands"], "elements": b["elements"]} for b in out["builders"]]
    return short, len(s.encode())

# ---------------------------------------------------------------- build

def excluded(pmid):
    """Why a review was left out of the groups, and what has happened since.
    registration_issue.json: still excluded. registration_issue_resolved.json: the fault was repaired after the groups
    were scored; the review stays marked as excluded until it has a run of its own."""
    d = f"{EV}/data/extraction/{pmid}"
    x, done = jload(f"{d}/registration_issue.json"), None
    if not x:
        x = jload(f"{d}/registration_issue_resolved.json")
        if not x: return None, None
        note = (x.get("resolved") or "").strip()
        when = re.match(r"\d{4}-\d{2}-\d{2}", note)
        last = re.split(r"(?<=[.;])\s+", note)[-1] if note else ""
        done = " ".join(p for p in (f"Resolved on {when.group(0)}." if when else "Resolved since.", last) if p)
    effect = (x.get("effect") or "").split(". ")[0].rstrip(".")
    return " ".join(p for p in (x.get("issue"), effect + "." if effect else "") if p), done

os.makedirs(BDIR, exist_ok=True); os.makedirs(FDIR, exist_ok=True)
reviews, sizes, fsizes = [], {}, {}
for pmid in sorted({os.path.basename(p) for p in glob.glob(f"{EV}/runs/*") if os.path.isdir(p)}, key=lambda p: int(elig.get(p, {}).get("position") or 999)):
    if pmid not in GROUP: continue   # only reviews that STIR-L4 has been run on (runs/ also holds the prepared searches of later sets)
    f = frame.get(pmid, {}); ex = jload(f"{EV}/data/extraction/{pmid}/ai_extraction.json") or {}
    search = ex.get("search") or {}
    wh = (jload(f"{EV}/data/extraction/{pmid}/withheld.json") or {}).get("fields") or {}
    why, resolved = excluded(pmid)
    builders, size = (None, 0) if why and not resolved else write_builder(pmid)
    if size: sizes[pmid] = size
    flows, fsize = write_flow(pmid)
    if fsize: fsizes[pmid] = fsize
    versions = []
    for n in sorted((os.path.basename(d) for d in glob.glob(f"{EV}/runs/{pmid}/stirl4*")), key=lambda n: (n != "stirl4", n)):
        a = arm(pmid, n)
        if a: versions.append({"label": VLABEL.get(n, n), "dir": n, **a})
    if resolved and (builders or versions or GROUP.get(pmid)): why = resolved = None  # re-entered and run: an ordinary review again
    reviews.append({"pmid": pmid, "position": elig.get(pmid, {}).get("position"), "set": "Training",
        "group": GROUP.get(pmid), "excluded": why, "excluded_resolved": resolved,
        "title": f.get("title", ""), "journal": f.get("journal", ""), "year": (f.get("earliest_date") or "")[:4],
        "doi": f.get("doi", ""), "pmcid": f.get("pmcid", ""), "crd": f.get("crd_ids", "").split(";")[0],
        "n_reports": elig.get(pmid, {}).get("n_reports"), "n_indexed": elig.get(pmid, {}).get("n_indexed"),
        "executed": {"interface": search.get("medline_interface"), "strategy": search.get("medline_strategy_verbatim", ""),
                     "databases": search.get("databases_searched")},
        "withheld": wh, "baseline": arm(pmid, "baseline"), "versions": versions, "builders": builders or [], "flows": flows,
        "executed_pubmed": jload(f"{EV}/runs/{pmid}/executed_pubmed.json"),
        "scores": scores_shown(pmid)})
for stale in set(glob.glob(f"{BDIR}/*.json")) - {f"{BDIR}/{p}.json" for p in sizes}: os.remove(stale)
for stale in set(glob.glob(f"{FDIR}/*.json")) - {f"{FDIR}/{p}.json" for p in fsizes}: os.remove(stale)
def arm_tables():
    """Per whole-flow batch, all arms on the same reviews: strings of STIR-L4 (scores.json) and the same model without it (score_baseline.json, date lines that repeat the study's limit left out)."""
    out = []
    for b in (jload(f"{EV}/docs/run_release.json") or {}).get("batches", []):
        if not isinstance(b["batch"], int): continue
        ids = [r["pmid"] for r in b["reviews"]]; S = {p: jload(f"{EV}/runs/{p}/scores.json") or {} for p in ids}; B = {l: {p: jload(f"{EV}/runs/{p}/{l}/score_baseline.json") for p in ids} for l in ("baseline_m55", "baseline_thorough_m55")}
        def strings(pre, post=""):
            r = {}
            for p in ids:
                k = [a for a in S[p].get("arms", {}) if re.fullmatch(pre + r"[\w.-]*" + post, a) and not a.endswith(("_built", "_rep"))]; x = S[p]["arms"][k[0]] if k else None
                r[p] = (x["relative_recall_n"] or 0, x["relative_ref_n"] or 0, x["recall_n"], S[p]["n_included_indexed"], x["n_retrieved"]) if x else None
            return r
        alone = lambda l: {p: (len(set(x["found_no_dates"]) & set(x["ref"])), len(x["ref"]), len(x["found_no_dates"]), x["included"], x["records_no_dates"]) if (x := B[l][p]) else None for p in ids}
        bench = {p: None if (B["baseline_m55"][p] or {}).get("outside") else S[p].get("size_benchmark") for p in ids}; rows = []
        for name, R in (("STIR-L4, search certified in the conversation", strings("full_eval-c")), ("STIR-L4 search builder, from the protocol summary", strings("ensemble_v", "_m55")), ("Same model without STIR-L4, asked to be thorough", alone("baseline_thorough_m55")), ("Same model without STIR-L4, asked plainly", alone("baseline_m55"))):
            if any(R[p] is None for p in ids): continue
            g = [p for p in ids if R[p][1]]; sh = [R[p][0] / R[p][1] for p in g]; q = [max(1, R[p][4]) / bench[p] for p in g if bench[p]]
            rows.append({"arm": name, "found": sum(R[p][0] for p in g), "reference": sum(R[p][1] for p in g), "mean": sum(sh) / len(sh), "lowest": min(sh), "included_found": sum(R[p][2] for p in ids), "included": sum(R[p][3] for p in ids), "size": math.exp(sum(map(math.log, q)) / len(q)) if q else None, "over": sum(x > 1.5 for x in q), "sized": len(q), "records": sum(R[p][4] for p in ids)})
        if rows: out.append({"batch": b["batch"], "reviews": len(ids), "rows": rows})
    return out
with_results = [v for v in BUILDER_VERSIONS if any(glob.glob(f"{EV}/runs/{p}/{v['dir']}*/final_plan.txt") or glob.glob(f"{EV}/runs/{p}/*/builder_root/runs/{p}/{v['dir']}/final_plan.txt") for p in GROUP)]   # a builder without any result, alone or in a whole-flow run, is not listed
json.dump(scrub({"built": datetime.date.today().isoformat(), "builder_versions": with_results, "panel_batches": panel_batches(), "arm_tables": arm_tables(), "reviews": reviews}), open(OUT, "w"), ensure_ascii=False)
print("data.json", len(reviews), "reviews,", os.path.getsize(OUT), "bytes")
for p, n in sizes.items(): print(f"builder/{p}.json {n:>9,} bytes" + ("  OVER THE LIMIT" if n > MAX_BUILDER_BYTES else ""))
for p, n in fsizes.items(): print(f"flow/{p}.json {n:>9,} bytes")
print(f"builder/ {len(sizes)} files, {sum(sizes.values()):,} bytes in all; largest {max(sizes.values(), default=0):,}")
hits = {os.path.relpath(p, ART): n for p in [OUT] + sorted(glob.glob(f"{BDIR}/*.json") + glob.glob(f"{FDIR}/*.json"))
        for n in [len(LEAKS.findall(read(p))) + len(_MAIL.findall(read(p)))] if n}
print("check for home paths and e-mail addresses in the written files:", hits or "none found")
