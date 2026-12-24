"""Rate the protocols of all runs of a held-out set with rate_protocols.py: both arms alike, under neutral names, in one shuffled order.

  python3 -B score_set.py --live DIR --registered DIR --out DIR --check      checks the runs and prints what is missing; writes nothing
  python3 -B score_set.py --live DIR --registered DIR --out DIR              the same checks, then the ratings; the same call goes on after a stop
  --use NAME         the reviews: all that docs/run_release.json of the live folder lists for this use (default validation)
  --stops FILE       the list of stops, kept by hand: the CSV of make_protocol_table.py (review_pmid,arm,run,state,reason). Two states are used here:
                     "given up" (nobody starts the run again) and "hits read" (see 1)
  --read FILE        names, one per line, whose words a person has read; they are rated again with --accept-traces (see 4)
  --commit HASH      the commit of the frozen version of STIR-L4 (default: eval-c20)
  --workers N        ratings at a time, 1 to 6 (default 6)

The live folder is the one the runs were made in: scripts/, docs/ and runs/<pmid>/<label>/. Load its env.sh first.

1. Every planned run is checked by its manifest (check_run): the right review, arm and label, ended, the right version, the right models, no leak,
   and the files are those the manifest lists. leak_registered.py must have looked at the run. When it found passages of the registered record, a
   person reads them first and writes "hits read" into the list of stops (or the run is repeated), because a run that is found invalid after the
   ratings makes the whole folder useless. A run that ended without a protocol counts as "no protocol" and is listed. So does a run in
   the list of stops as given up. Any other run that is not finished stops the start, and nothing is copied or rated.
2. Each protocol is copied to OUT/protocols/<name>.md, without its manifest. The name is a random code. Codes and order come from a fixed seed
   and are the same for the same set. OUT/key.json tells which run a name stands for. No model gets a name, a PMID, a folder or the key.
3. The protocols are rated in one order over both arms, first beside the registered text (OUT/beside), then without it (OUT/alone).
   rate_protocols.py is started unchanged, once for each protocol, with an output folder of its own: OUT/<mode>/jobs/<name>/try<n>/.
   Its rating is copied byte for byte to OUT/<mode>/ai/<name>.json. The first valid rating stays; nothing is rated twice.
4. When no valid rating comes back:
     refused      a safeguard stopped an answer, or another model wrote one: rated once more, then listed
     not valid    an answer had not the form asked for, twice in one conversation: rated once more, then listed
     to read      words are left in a scored field that may tell the arm: a person reads them in OUT/ratings.json and puts the name into --read
     technical    the network, a usage limit or the process: up to three tries in one start, then left open for the next start
5. The check prints the runs that are not ready and those without a protocol. From the first rating on, nothing that is printed names an arm, a PMID or
   a score. The scores stand in the files only, also in the log.txt of each try.

Writes OUT/key.json {name: {pmid, arm, run, sha256}}, OUT/no_protocol.json (runs without a protocol, with the reason), OUT/runs.json (all planned
runs, with their flags), OUT/cleaning.json (what the cleaning takes out of each protocol and which words are left, by code), OUT/set.json
(settings and order) and OUT/ratings.json (each try and how it ended).
Exit code: 0 all rated, 1 refused before the start, 2 some ratings are refused for good or wait for a person, 3 stopped for a technical reason: start again.
"""
import argparse, concurrent.futures, csv, glob, hashlib, json, os, random, re, shutil, signal, subprocess, sys, threading, time

ARMS = {"stirl4": ("stirl4_full", "full_eval-c20_r"), "plain": ("ordinary", "plain_m55_r")}      # arm: its name in the manifest, its label without the number of the run
RUNS = 2
COMMIT = "494546bdb151040bba0954977ae531e4c7b4a30b"                                              # eval-c20
SONNET, OPUS = "claude-sonnet-5-5", "claude-opus-5-5"
OPUS_SEATS = ("frame", "optional")                                                               # the two steps of the search builder that use Opus 5.5
RATER_SHA256 = "23dc8cf21ea28747212bd6f9b3189651bda5fd9817e64aa4e7835cd2bdeec432"                # rate_protocols.py as used in training on eval-c20
SEED, SIGNS = 20261223, "BCDFGHJKMNQRTVWXZ2346789"
MODES = ("beside", "alone")
MAX_WORKERS, TECHNICAL_TRIES, PAUSE = 6, 3, 60
PLAIN_ENDS = ("the team accepted the plan", "exchange cap")                                      # how run_ordinary.py says that a conversation came to its end
WITHOUT = ("protocol_missing", "search_certified_before_step8", "stalled_before_step8", "exchange_cap_before_step8", "handover_missing", "step8_not_certified")   # the conversation came to its end, but not to a protocol
FLAGGED = {"not_calibrated": "quiz failed three times", "protocol_cap": "protocol not certified", "protocol_stalled": "protocol not certified", "protocol_certified_without_line": "protocol not certified", "exchange_cap": "protocol after the last exchange"}   # analysis plan, section 7
LIMIT = re.compile(r"(?:usage|session|weekly|hourly|rate) limit|limit reached|hit your limit|out of (?:extra )?usage", re.I)
REFUSAL = re.compile(r"usage policy|safeguard|unable to respond to this request|\bmodel (?:has )?refused\b|\brefused by the model\b", re.I)       # "connection refused" is the network

now = lambda: time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()

def dump(obj, path):
    """Written whole or not at all: a stop in the middle leaves the old file."""
    with open(path + ".tmp", "w", encoding="utf-8") as f: json.dump(obj, f, indent=1, ensure_ascii=False)
    os.replace(path + ".tmp", path)

def load(path):
    try: return json.load(open(path, encoding="utf-8"))
    except (OSError, ValueError): return None


# ---------------------------------------------------------------- the runs

def wrong_models(man, arm):
    """Every model that answered in a seat where the study has another one. A seat without a record is a fault too."""
    out, seats = [], man.get("models") or {}
    need = ("stirl4", "researcher") if arm == "stirl4" else ("baseline", "researcher")
    out += [f"no model on record for {s}" for s in need if not seats.get(s)]
    for seat, ids in seats.items():
        for name, L in (ids.items() if isinstance(ids, dict) else [(seat, ids)]):
            want = OPUS if arm == "stirl4" and seat == "builder" and name in OPUS_SEATS else SONNET
            out += [f"{m} answered as {name}, not {want}" for m in L if m != want]
    return out + [f"{m} was not expected" for m in man.get("models_unexpected") or []]

def check_run(F, folder, pmid, arm, label, commit):
    """(state, why, manifest). state: "protocol" (to be rated), "no protocol" (the run ended without one) or "open" (to be finished, started again or repeated first)."""
    mf = f"{folder}/manifest.json"
    if not os.path.exists(mf): return "open", "not run: there is no manifest", None
    man = load(mf)
    if not isinstance(man, dict): return "open", "the manifest cannot be read", None
    no = lambda why: ("open", why, man)
    for k, want in (("pmid", pmid), ("arm", ARMS[arm][0]), ("label", label)):
        if man.get(k) != want: return no(f"the manifest names another {k}: {man.get(k)!r}")
    if man.get("dry_run") or man.get("technical_trial"): return no("a dry run or a technical trial")
    if not man.get("ended") or str(man.get("stopped")).startswith("in progress"): return no(f"not ended (the manifest says: {str(man.get('stopped'))[:120]})")
    if arm == "stirl4":
        v = man.get("version_state") or {}
        if man.get("stirl4_commit") != commit or v.get("commit") != commit or v.get("uncommitted_changes") != 0: return no(f"another version: commit {man.get('stirl4_commit')}, {v.get('uncommitted_changes')} files changed")
    leaks = [h.get("what") for k in ("cli_context", "identifier_check") for h in (man.get(k) or {}).get("hits") or []]
    if leaks or man.get("failure_state") in ("identifier_leak", "cli_context_leak", "handover_leak", "builder_report_leak"): return no(f"invalid, to be repeated: a leak ({man.get('failure_state') or 'found by the check'}; {len(leaks)} places)")
    if "names_stirl4" in (man.get("flags") or []): return no("invalid, to be repeated: STIR-L4 is named in a plain run")
    bad = wrong_models(man, arm)
    if bad: return no("invalid, to be repeated: " + "; ".join(bad[:3]))
    listed = {f["path"]: f["sha256"] for f in man.get("files") or []}
    for name in ("transcript.jsonl", "final_plan.txt", "protocol.md"):
        there = os.path.exists(f"{folder}/{name}")
        if there != (name in listed) or there and sha(f"{folder}/{name}") != listed[name]: return no(f"{name} is not the file the manifest lists")
    if "transcript.jsonl" not in listed: return no("the manifest lists no transcript")
    written = "protocol.md" in listed; state = man.get("failure_state")
    if man.get("failed") is False:
        if arm == "stirl4":
            st = F.run_state(folder)
            if not st["finished"] or man["stopped"] != F.PROTOCOL_DONE: return no(f"not finished: {st['why']}")
        elif man["stopped"] not in PLAIN_ENDS: return no(f"not finished: {str(man['stopped'])[:120]}")
        return ("protocol", man["stopped"], man) if written else no("finished, but there is no protocol.md")
    if written and state == "no_string_in_final_plan": return "protocol", "a protocol, but no search string at the end", man      # the protocol is rated; the missing string counts for the search only
    if not written and state in WITHOUT + ("no_string_in_final_plan",): return "no protocol", f"{state}: {str(man.get('stopped'))[:300]}", man
    return no(f"failed for a reason that is not the end of a conversation ({state}: {str(man.get('stopped'))[:200]}); start it again; after three restarts it is given up in the list of stops")

def read_stops(path, planned):
    """({"<pmid>/<label>": reason} of the runs given up, the runs whose passages a person has read) from the list of stops."""
    given, read = {}, set(); f = open(path, newline="", encoding="utf-8-sig") if path else []
    for r in csv.DictReader(f) if path else []:
        arm, n, state = r["arm"].strip(), r["run"].strip(), r["state"].strip(); run = f"{r['review_pmid'].strip()}/{ARMS[arm][1] if arm in ARMS else arm}{n}"
        if run not in planned or not r["reason"].strip(): sys.exit(f"refused: the list of stops names {run} ({state}), which is no planned run, or gives no reason")
        if state not in ("repeated", "invalid", "given up", "no search", "hits read", "fit refused", "facts refused"): sys.exit(f"refused: the list of stops has an unknown state for {run}: '{state}'")
        if state == "given up": given[run] = r["reason"].strip()
        if state == "hits read": read.add(run)
    if path: f.close()
    return given, read

def leak_read(folder, run, read):
    """What still has to be done about passages of the registered record in this run, or None."""
    found = load(f"{folder}/leak_registered.json")
    if not isinstance(found, dict): return "leak_registered.py has not looked at this run"
    n = max(found["hits_to_read"], found["registration_number_hits"])
    return f"{n} passages found by leak_registered.py must be read first: 'hits read' in the list of stops, or repeat the run" if n and run not in read else None

def check_set(F, live, pmids, commit, given, read):
    """One row for each planned run."""
    rows = []
    for p in pmids:
        for arm, (_, stem) in ARMS.items():
            for n in range(1, RUNS + 1):
                label = f"{stem}{n}"; run = f"{p}/{label}"; state, why, man = check_run(F, f"{live}/runs/{run}", p, arm, label, commit); man = man or {}
                todo = leak_read(f"{live}/runs/{run}", run, read) if state != "open" else None
                if todo: state, why = "open", todo
                elif run in given and state == "open": state, why = "no protocol", f"given up: {given[run]} (the check says: {why})"
                flags = list(man.get("flags") or []); marks = {FLAGGED[f] for f in flags if f in FLAGGED} | ({"protocol not certified"} if arm == "stirl4" and state == "protocol" and man.get("protocol_certified") is not True else set())
                rows.append({"pmid": p, "arm": arm, "run": n, "label": label, "state": state, "why": why, "given_up": run in given and state == "no protocol", "flags": flags, "flagged": sorted(marks),
                             "sha256": sha(f"{live}/runs/{run}/protocol.md") if state == "protocol" else None})
    return rows

def names_and_order(pmids):
    """({(pmid, arm, run): name}, all names in the order of rating). Every planned run gets a code, so a run without a protocol moves no other name."""
    rng = random.Random(f"{SEED} {' '.join(sorted(pmids))}"); runs = [(p, arm, n) for p in sorted(pmids) for arm in ARMS for n in range(1, RUNS + 1)]; codes = []
    while len(codes) < len(runs):
        c = "".join(rng.choice(SIGNS) for _ in range(5))
        if c not in codes: codes.append(c)
    rng.shuffle(runs); names = dict(zip(runs, codes)); order = list(codes); rng.shuffle(order)
    return names, order


# ---------------------------------------------------------------- one rating

def faults(work):
    """What the client reported as errors in the calls of one rating, and how many answers a safeguard stopped."""
    out, stops = [], 0
    for f in sorted(glob.glob(f"{work}/*_events.jsonl")):
        for line in open(f, encoding="utf-8"):
            try: rec = json.loads(line)
            except ValueError: continue
            res = [e for e in rec.get("events", []) if e.get("type") == "result"]
            for e in res: stops += e.get("stop_reason") == "refusal" or bool(e.get("safety_stops"))
            out += [str(e["result"]) for e in res if not e.get("is_error") and len(str(e.get("result") or "")) < 300 and LIMIT.search(str(e.get("result") or ""))]      # a limit that comes back as an ordinary answer
            out += [str(e.get("result") or e.get("subtype")) for e in res if e.get("is_error")] or ([f"no result, return code {rec.get('returncode')}: {rec.get('stderr')}"] if not res or rec.get("returncode") else [])
    return out, stops

def whole(rating):
    """Is this a rating of all 12 fields by two readers and the settler?"""
    try: L = [r["fields"] for r in rating["readers"]] + [rating["settled"]]
    except (KeyError, TypeError): return False
    return len(L) == 3 and all(len(x) == 12 and len({z["id"] for z in x}) == 12 and all(type(z["score"]) is int and 1 <= z["score"] <= 5 for z in x) for x in L) and rating.get("models") == [SONNET] * 3

def result_of(folder, pmid, mode, digest):
    """(result, why) of one try, read from its files: rated, refused, not valid, to read, technical or limit."""
    work = f"{folder}/work/{pmid}"; man = load(f"{work}/manifest.json") or {}; said = str(man.get("stopped") or "")
    if whole(load(f"{folder}/ai/{pmid}.json")) and man.get("mode") == mode and man.get("source_sha256") == digest: return "rated", ""
    if "another model than the one asked for" in said: return "refused", said
    if "words that may tell which arm" in said: return "to read", said
    errors, stops = faults(work) if os.path.isdir(work) else ([], 0); text = " | ".join(errors)[:600]
    if stops or REFUSAL.search(text): return "refused", said or text
    if LIMIT.search(text) or LIMIT.search(said): return "limit", text or said
    if said.startswith("Stop:") and not errors: return "not valid", said
    return "technical", " | ".join(x for x in (said, text) if x) or "it ended before a manifest was written"

class Running(Exception): pass

class Set:
    """The ratings of one set. What was done stands on the disk, so a new start reads it from there. score_fit_set.py uses it too, with other modes and another script."""
    modes, script = MODES, "rate_protocols.py"
    def __init__(self, a, key, order, rater, read):
        self.out, self.registered, self.key, self.order, self.rater, self.read, self.workers = a.out, a.registered, key, order, rater, read, a.workers
        self.lock, self.halt, self.why, self.running = threading.Lock(), threading.Event(), "", {}
        self.book = load(f"{self.out}/ratings.json") or {m: {} for m in self.modes}

    def result(self, folder, mode, name): return result_of(folder, self.key[name]["pmid"], mode, self.key[name]["sha256"])
    def record(self, folder, mode, name): return f"{folder}/work/{self.key[name]['pmid']}/manifest.json"
    def command(self, folder, mode, name, accept):
        return [sys.executable, "-B", self.rater, self.key[name]["pmid"], "--protocol", f"{self.out}/protocols/{name}.md", "--registered", self.registered, "--out", folder] + ["--alone"] * (mode == "alone") + ["--accept-traces"] * accept

    def tries(self, mode, name):
        """The earlier tries of a rating, in order, each with its result. A try that was cut off is read again, in case its rating had been written."""
        job = f"{self.out}/{mode}/jobs/{name}"; out = []
        for n in range(1, len(glob.glob(f"{job}/try*")) + 1):
            f = f"{job}/try{n}"; t = load(f"{f}/try.json") or {}
            if not t.get("result"):
                pid = t.get("pid"); alive = subprocess.run(["ps", "-p", str(pid), "-o", "command="], capture_output=True, text=True).stdout if pid else ""
                if f in alive: raise Running(f"a rating of an earlier start still runs (process {pid}); wait for it or stop it")
                r, why = self.result(f, mode, name); t.update(result="rated" if r == "rated" else "cut off", why="" if r == "rated" else "the start was stopped"); dump(t, f"{f}/try.json")
            out.append(t)
        return out

    def keep(self, mode, name, n):
        """The rating, byte for byte, under its neutral name. One that is there already is never replaced."""
        src = f"{self.out}/{mode}/jobs/{name}/try{n}/ai/{self.key[name]['pmid']}.json"; dst = f"{self.out}/{mode}/ai/{name}.json"
        if os.path.exists(dst):
            if sha(dst) != sha(src): raise RuntimeError(f"{mode} {name}: another rating is already there")
            return
        shutil.copyfile(src, dst + ".tmp"); os.replace(dst + ".tmp", dst)

    def start(self, mode, name, n):
        """One start of the script that rates."""
        f = f"{self.out}/{mode}/jobs/{name}/try{n}"; os.makedirs(f); accept = name in self.read
        t = {"try": n, "started": now(), "words_accepted": accept, "result": None}
        with open(f"{f}/log.txt", "w") as log:
            with self.lock:
                if self.halt.is_set(): shutil.rmtree(f); return None
                p = subprocess.Popen(self.command(f, mode, name, accept), stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, cwd=os.path.dirname(self.rater), start_new_session=True); self.running[p.pid] = p
            t["pid"] = p.pid; dump(t, f"{f}/try.json"); code = p.wait()
        with self.lock: self.running.pop(p.pid, None)
        if self.halt.is_set() and code < 0: r, why = "cut off", "the start was stopped"
        else: r, why = self.result(f, mode, name)
        if code == 1 and r == "technical" and not os.path.exists(self.record(f, mode, name)): r, why = "setup", open(f"{f}/log.txt").read()[-600:]      # the script refused to start
        t.update(ended=now(), exit_code=code, result=r, why=why); dump(t, f"{f}/try.json"); return t

    def rate(self, mode, name):
        """Rate one protocol until there is a result that stands: rated, refused, not valid, to read, or open for the next start."""
        technical = 0
        while True:
            L = self.tries(mode, name); good = [t["try"] for t in L if t["result"] == "rated"]; bad = [t for t in L if t["result"] in ("refused", "not valid")]; waits = [t for t in L if t["result"] == "to read"]
            if good: self.keep(mode, name, good[0]); return self.note(mode, name, "rated", L)
            if len(bad) >= 2: return self.note(mode, name, bad[-1]["result"], L)
            if waits and name not in self.read: return self.note(mode, name, "to read", L)
            if waits and waits[-1].get("words_accepted"): return self.note(mode, name, "not valid", L)          # cannot happen with the script of training; no endless loop if it does
            if self.halt.is_set() or technical >= TECHNICAL_TRIES: return self.note(mode, name, "open", L)
            t = self.start(mode, name, len(L) + 1)
            if t is None or t["result"] == "cut off": continue
            if t["result"] in ("limit", "setup"): self.stop("a usage limit was reached" if t["result"] == "limit" else f"{self.script} did not start: {t['why'].strip()}")
            elif t["result"] == "technical":
                technical += 1
                if technical < TECHNICAL_TRIES: self.halt.wait(PAUSE * technical)

    def note(self, mode, name, result, L):
        with self.lock:
            self.book[mode][name] = {"result": result, "tries": [{k: t.get(k) for k in ("try", "started", "ended", "result", "why", "words_accepted")} for t in L], "from": next((f"{mode}/jobs/{name}/try{t['try']}" for t in L if t["result"] == "rated"), None)}
            dump(self.book, f"{self.out}/ratings.json")
        return result

    def stop(self, why):
        if not self.halt.is_set(): self.why = why; self.halt.set()

    def end_children(self):
        """Stop every rating that runs, with the calls it has started."""
        for pid in list(self.running):
            try: os.killpg(pid, signal.SIGTERM)
            except (ProcessLookupError, PermissionError): pass

    def run(self):
        """All ratings, mode after mode. Returns {mode: {name: result}}."""
        out = {}
        for mode in self.modes:
            os.makedirs(f"{self.out}/{mode}/ai", exist_ok=True); out[mode] = res = {}; total = len(self.order); there = sum(os.path.exists(f"{self.out}/{mode}/ai/{n}.json") for n in self.order)
            print(f"[{now()}] {mode}: {total} protocols, {there} rated before this start", flush=True)
            with concurrent.futures.ThreadPoolExecutor(self.workers) as ex:
                jobs = {ex.submit(self.rate, mode, n): n for n in self.order}
                for j in concurrent.futures.as_completed(jobs):
                    try: res[jobs[j]] = j.result()
                    except Exception as e: self.stop(f"{type(e).__name__}: {e}"); res[jobs[j]] = "open"
                    if not self.halt.is_set(): print(f"[{now()}] {mode} {len(res)} of {total}: {jobs[j]} {res[jobs[j]]}", flush=True)
            if self.halt.is_set(): break
        return out

    def go(self):
        """Everything from the state on the disk to the last line on the screen. Returns the exit code."""
        try: [self.tries(m, n) for m in self.modes for n in self.order]                           # what an earlier start left behind
        except Running as e: sys.exit(f"refused: {e}")
        def end(sig, frame): self.stop("stopped from outside"); self.end_children()
        for x in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP): signal.signal(x, end)
        res = self.run(); left_open = False; for_good = False
        for mode in self.modes:
            L = res.get(mode, {}); by = lambda *w: sorted(n for n, x in L.items() if x in w); rated = len(by("rated")); left_open |= rated + len(by("refused", "not valid", "to read")) < len(self.order); for_good |= bool(by("refused", "not valid", "to read"))
            print(f"{mode}: {rated} of {len(self.order)} rated")
            for w, say in (("refused", "refused twice, no rating"), ("not valid", "no valid answer twice, no rating"), ("to read", "a person reads the words in ratings.json, then --read")):
                if by(w): print(f"  {say}: {', '.join(by(w))}")
        if left_open: print(f"NOT COMPLETE: {self.why or 'calls failed three times'}. Start the same command again; nothing is rated twice", flush=True); return 3
        return 2 if for_good else 0


# ---------------------------------------------------------------- the set

def cleaning(P, texts):
    """By code, before any rating: what the cleaning takes out of each protocol, and the words left that may tell the arm. Only words in a scored field stop a rating."""
    out = {}
    for name, text in texts.items():
        t, gone = P.clean(text); kinds = {}
        for g in gone: kinds[g["what"]] = kinds.get(g["what"], 0) + 1
        out[name] = {"words_before": len(text.split()), "words_after": len(t.split()), "removed": kinds, "sections_removed": [g["text"].split("\n")[0] for g in gone if g["what"] == "section"],
                     "words_left": [t[max(0, m.start() - 60):m.end() + 60].replace("\n", " / ") for m in P.TRACE.finditer(t)],
                     "own_headings_left": [l.strip() for l in t.split("\n") if (P.HEAD.match(l) or P.BOLD.match(l)) and re.search(r"(?i)what planning found|\bused\b.*\bAI\b|\bAI\b.*\bused\b", l)]}      # the cleaning does not know a heading such as "12 What planning found"
    return out

def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0]); add = ap.add_argument
    add("--live", required=True); add("--registered", required=True); add("--out", required=True); add("--use", default="validation"); add("--stops"); add("--read"); add("--commit", default=COMMIT); add("--workers", type=int, default=MAX_WORKERS); add("--check", action="store_true")
    add("--test-rater", help="only for the test: another script in the place of rate_protocols.py; the output folder is marked as a test")
    a = ap.parse_args(); a.live, a.registered, a.out = map(os.path.abspath, (a.live, a.registered, a.out)); scripts = f"{a.live}/scripts"
    if not 1 <= a.workers <= MAX_WORKERS: sys.exit(f"--workers: 1 to {MAX_WORKERS}")
    if sha(f"{scripts}/rate_protocols.py") != RATER_SHA256: sys.exit("refused: rate_protocols.py in the live folder is not the script used in training")
    sys.path.insert(0, scripts); import run_full as F, rate_protocols as P
    if not os.path.samefile(F.HERE, scripts) or (P.SORTER, P.READER, P.SETTLER) != (SONNET,) * 3: sys.exit("refused: the scripts of another folder were loaded, or they name another model")
    pmids = sorted(p for p, r in F.load_release().items() if r["use"] == a.use)
    if not pmids: sys.exit(f"refused: docs/run_release.json lists no review for the use {a.use!r}")
    given, leaks_read = read_stops(a.stops, {f"{p}/{stem}{n}" for p in pmids for _, stem in ARMS.values() for n in range(1, RUNS + 1)})

    rows = check_set(F, a.live, pmids, a.commit, given, leaks_read); count = lambda s: sum(r["state"] == s for r in rows); wait = [r for r in rows if r["state"] == "open"]; none = [r for r in rows if r["state"] == "no protocol"]
    ended_all_the_same = [r for r in rows if f"{r['pmid']}/{r['label']}" in given and not r["given_up"]]
    print(f"{len(pmids)} reviews, {len(rows)} planned runs: {count('protocol')} with a protocol, {len(none)} that count as no protocol ({sum(r['given_up'] for r in none)} given up), {len(wait)} not ready")
    for r in none: print(f"  no protocol  {r['pmid']}/{r['label']}: {r['why']}")
    for r in wait: print(f"  not ready    {r['pmid']}/{r['label']}: {r['why']}")
    for r in ended_all_the_same: print(f"  given up, but it {'ended with a protocol' if r['state'] == 'protocol' else 'ended without a protocol and needs no entry'}: {r['pmid']}/{r['label']}")
    missing = [p for p in pmids if not os.path.exists(f"{a.registered}/{p}.json")]; packets = [p for p in pmids if not os.path.exists(f"{F.PROJECT_EV}/data/extraction/{p}/input_packet.json")]
    if missing: print(f"  no registered protocol for: {', '.join(missing)}")
    if packets: print(f"  no summary (input_packet.json) for: {', '.join(packets)}. Load env.sh of the live folder first")
    if wait or missing or packets or ended_all_the_same: sys.exit("refused: nothing was copied or rated")
    if not count("protocol"): sys.exit("refused: no protocol to rate")
    if a.check: print("ready to be rated"); return 0

    names, order = names_and_order(pmids); os.makedirs(a.out, exist_ok=True); F.take_lock(a.out)
    named = {names[r["pmid"], r["arm"], r["run"]]: r for r in rows if r["state"] == "protocol"}; order = [n for n in order if n in named]
    key = {n: {k: named[n][k] for k in ("pmid", "arm", "run", "sha256")} for n in sorted(named)}; rater = os.path.abspath(a.test_rater) if a.test_rater else f"{scripts}/rate_protocols.py"
    settings = {"use": a.use, "reviews": pmids, "commit": a.commit, "seed": SEED, "order": order, "modes": list(MODES), "models": {"sorter": P.SORTER, "readers": P.READER, "settler": P.SETTLER}, "test": bool(a.test_rater),
                "scripts_sha256": {"score_set.py": sha(os.path.abspath(__file__)), **{n: sha(f"{scripts}/{n}") for n in ("rate_protocols.py", "run_full.py", "run_stirl4.py")}}}
    old_key, old = load(f"{a.out}/key.json"), load(f"{a.out}/set.json")
    if old_key is None and [f for f in os.listdir(a.out) if f not in ("run.lock", "set.json", "set.json.tmp", "key.json.tmp")]: sys.exit("refused: the output folder holds files but no key.json; choose an empty one")
    if old_key is not None and (old_key != key or old is None or any(old[k] != settings[k] for k in ("order", "test", "commit"))): sys.exit("refused: the output folder belongs to other runs or settings (key.json, set.json); choose another one")
    dump({**settings, "first_start": (old or {}).get("first_start") or now(), "starts": (old or {}).get("starts", 0) + 1, "scripts_changed_since_the_first_start": bool(old) and ((old.get("scripts_changed_since_the_first_start") or old["scripts_sha256"] != settings["scripts_sha256"]))}, f"{a.out}/set.json"); dump(key, f"{a.out}/key.json")
    os.makedirs(f"{a.out}/protocols", exist_ok=True); texts = {}
    for n, r in named.items():
        src, dst = f"{a.live}/runs/{r['pmid']}/{r['label']}/protocol.md", f"{a.out}/protocols/{n}.md"
        if not os.path.exists(dst): shutil.copyfile(src, dst + ".tmp"); os.replace(dst + ".tmp", dst)
        if sha(dst) != r["sha256"]: sys.exit(f"refused: {n}.md is not the protocol of the run")
        texts[n] = open(dst, encoding="utf-8").read()
    read = {l.strip() for l in open(a.read) if l.strip()} if a.read else set()
    if read - set(order): sys.exit(f"refused: --read names what is not in the set: {', '.join(sorted(read - set(order)))}")
    left = cleaning(P, texts); dump(left, f"{a.out}/cleaning.json"); dump([{k: r[k] for k in ("pmid", "arm", "run", "label", "given_up", "why")} for r in none], f"{a.out}/no_protocol.json"); dump(rows, f"{a.out}/runs.json")
    print(f"{len(order)} protocols copied under neutral names; in {sum(bool(x['words_left']) for x in left.values())} of them words are left that may tell the arm, and in {sum(bool(x['own_headings_left']) for x in left.values())} a heading that one arm is told to write (cleaning.json)" + ("; TEST, no real rating" if a.test_rater else ""), flush=True)

    return Set(a, key, order, rater, read).go()

if __name__ == "__main__": sys.exit(main())
