"""Dry test of score_set.py: no model, no network. The live folder is made up from protocols of training runs, the ratings come from stand_in_rater.py.

  python3 -B test_score_set.py --scripts DIR --runs DIR --label LABEL --work DIR

DIR of --runs holds <pmid>/<label>/ of four training reviews (PMIDS). In the made-up folder both "arms" are copies of the same protocol. Each copy
ends with a reference that holds a number of its own, so that the test can see which run a neutral name stands for. --work is made anew each time.
"""
import argparse, glob, hashlib, json, os, re, shutil, signal, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import score_set as S
ap = argparse.ArgumentParser(); [ap.add_argument(x, required=True) for x in ("--scripts", "--runs", "--label", "--work")]; a = ap.parse_args(); W = os.path.abspath(a.work); T = f"{W}/dry_test"; SCRIPTS = os.path.abspath(a.scripts)
PMIDS = ["31585960", "33428616", "39993397", "42360746"]; LABELS = [f"{stem}{n}" for _, stem in S.ARMS.values() for n in (1, 2)]; bad = []; done = 0
def ok(what, x, more=""):
    global done; done += 1; print(("ok    " if x else "FAULT ") + what + (f"   {more}" if more and not x else ""), flush=True)
    if not x: bad.append(what)
def write(path, obj): os.makedirs(os.path.dirname(path), exist_ok=True); open(path, "w", encoding="utf-8").write(obj if isinstance(obj, str) else json.dumps(obj, ensure_ascii=False))
read = lambda p: open(p, encoding="utf-8").read()

def made_up_run(live, pmid, label, number):
    """A run folder with the training protocol, a transcript and a manifest of the arm's form."""
    d = f"{live}/runs/{pmid}/{label}"; os.makedirs(d); src = f"{a.runs}/{pmid}/{a.label}"; man = json.load(open(f"{src}/manifest.json"))
    write(f"{d}/protocol.md", read(f"{src}/protocol.md").rstrip() + f"\n99. Invented reference {number}.\n"); write(f"{d}/transcript.jsonl", '{"made up": true}\n'); write(f"{d}/final_plan.txt", "```\nmade up\n```\n")
    if label.startswith("plain"):
        man = {"pmid": pmid, "arm": "ordinary", "technical_trial": False, "failed": False, "flags": [], "stopped": "the team accepted the plan", "ended": man["ended"], "models": {"baseline": [S.SONNET], "researcher": [S.SONNET]}, "models_unexpected": [], "cli_context": {"hits": []}, "identifier_check": {"hits": []}}
    write(f"{d}/leak_registered.json", {"hits_to_read": 0, "registration_number_hits": 0}); man["label"] = label; man["files"] = [{"path": n, "sha256": S.sha(f"{d}/{n}")} for n in ("protocol.md", "transcript.jsonl", "final_plan.txt")]; write(f"{d}/manifest.json", man)

def change(live, run, **new):
    f = f"{live}/runs/{run}/manifest.json"; m = json.load(open(f)); old = json.dumps(m); m.update(new); write(f, m); return lambda: write(f, old)

def make_live():
    live = f"{T}/live"
    for n in ("rate_protocols.py", "run_full.py", "run_stirl4.py"): os.makedirs(f"{live}/scripts", exist_ok=True); shutil.copyfile(f"{SCRIPTS}/{n}", f"{live}/scripts/{n}")
    cycle = "ABACABABAC"; write(f"{live}/docs/run_release.json", {"batches": [{"batch": 1, "use": "validation", "reviews": [{"pmid": p, "training_rank": 26 + i, "c2_variant": cycle[i]} for i, p in enumerate(PMIDS)]}, {"batch": 2, "use": "something else", "reviews": [{"pmid": "1", "training_rank": 30, "c2_variant": "A"}]}]})
    for i, p in enumerate(PMIDS):
        for j, l in enumerate(LABELS): made_up_run(live, p, l, 7000 + 10 * i + j)
        write(f"{T}/project/data/extraction/{p}/input_packet.json", {"fields": {"Review title": f"Made-up title {i}", "Condition or domain being studied": "made up", "Review objectives": "To test a script."}})
        write(f"{T}/registered/{p}.json", {"fields": {"Study design": "Made-up designs.", "Population": "Made-up people.", "Searches": "Made-up sources."}})
    return live

def call(out, *more, plan=None, wait=0, background=False, rater=True, log=None):
    env = dict(os.environ, STIRL4_PROJECT_EV=f"{T}/project", SCORE_SET_TEST=json.dumps({"scripts": f"{live}/scripts", "log": log or f"{out}.log", "wait": wait, "plan": plan or {}}))
    cmd = [sys.executable, "-B", "-c", f"import sys; sys.path.insert(0, {HERE!r}); import score_set as S; S.PAUSE = 0; sys.exit(S.main())", "--live", live, "--registered", f"{T}/registered", "--out", out] + (["--test-rater", f"{HERE}/stand_in_rater.py"] if rater else []) + list(more)
    if background: return subprocess.Popen(cmd, env=env, stdout=open(f"{out}.stdout", "w"), stderr=subprocess.STDOUT)
    p = subprocess.run(cmd, env=env, capture_output=True, text=True); return p.returncode, p.stdout + p.stderr

def sent(folder):
    """Every prompt of one rating: (agent, turn, system prompt, message)."""
    return [(r["agent"], r["turn"], r["system"], r["sent"]) for f in sorted(glob.glob(f"{folder}/work/*/*_events.jsonl")) for r in map(json.loads, open(f))]

shutil.rmtree(T, ignore_errors=True); os.makedirs(T); live = make_live(); n_runs = len(PMIDS) * 4

# 1. the check of the runs
code, said = call(f"{T}/o0", "--check"); ok("a complete set passes the check", code == 0 and f"{n_runs} with a protocol" in said, said); ok("the check writes nothing", not os.path.exists(f"{T}/o0"))
gone = f"{live}/runs/{PMIDS[1]}/{LABELS[3]}"; os.rename(gone, f"{T}/away"); code, said = call(f"{T}/o0"); ok("a missing run stops the start, and it is named", code == 1 and f"not ready    {PMIDS[1]}/{LABELS[3]}: not run" in said and not os.path.exists(f"{T}/o0"), said); os.rename(f"{T}/away", gone)
S1, P1 = f"{PMIDS[0]}/{LABELS[0]}", f"{PMIDS[0]}/{LABELS[2]}"
for what, run, new, word in (("a run that goes on", S1, {"ended": None, "stopped": "in progress: protocol"}, "not ended"), ("a plain run that goes on", P1, {"ended": None, "stopped": "in progress"}, "not ended"), ("another version", S1, {"stirl4_commit": "0" * 40}, "another version"),
        ("files changed in the version", S1, {"version_state": {"commit": S.COMMIT, "uncommitted_changes": 1}}, "another version"), ("another model", P1, {"models": {"baseline": ["claude-opus-4-8", S.SONNET], "researcher": [S.SONNET]}}, "invalid, to be repeated: claude-opus-4-8"),
        ("Opus 5.5 in the dialogue", P1, {"models": {"baseline": [S.OPUS], "researcher": [S.SONNET]}}, "invalid"), ("no model on record", P1, {"models": {}}, "no model on record"), ("a leak", P1, {"failed": True, "identifier_check": {"hits": [{"what": "DOI", "where": "x"}]}}, "a leak"),
        ("STIR-L4 named in a plain run", P1, {"failed": True, "flags": ["names_stirl4"]}, "is named in a plain run"), ("a technical stop", P1, {"failed": True, "failure_state": "agent_error", "stopped": "RuntimeError: x"}, "start it again"), ("a builder that failed", S1, {"failed": True, "failure_state": "builder_failed", "stopped": "x"}, "start it again"),
        ("another protocol than the one listed", S1, {"files": [{"path": n, "sha256": "0"} for n in ("protocol.md", "transcript.jsonl", "final_plan.txt")]}, "is not the file"), ("the manifest of another run", P1, {"label": "plain_m55_r9"}, "names another label"), ("a technical trial", P1, {"technical_trial": True}, "technical trial"),
        ("an unknown end", P1, {"stopped": "something"}, "not finished")):
    back = change(live, run, **new); code, said = call(f"{T}/o0"); back(); ok(f"refused: {what}", code == 1 and re.search(word, said) and not os.path.exists(f"{T}/o0"), said)
code, said = call(f"{T}/o0", rater=True, *("--use", "test")); ok("refused: a use without reviews", code == 1 and "lists no review" in said, said)
f = f"{live}/scripts/rate_protocols.py"; old = read(f); write(f, old + "\n"); code, said = call(f"{T}/o0"); write(f, old); ok("refused: another rate_protocols.py than in training", code == 1 and "not the script used in training" in said, said)
def stops(name, *lines):
    """A list of stops: (run, state, reason)."""
    arm = {f"{stem}{n}": f"{k},{n}" for k, (_, stem) in S.ARMS.items() for n in (1, 2)}; write(f"{T}/{name}", "review_pmid,arm,run,state,reason\n" + "".join(f"{r.split('/')[0]},{arm.get(r.split('/')[1], 'other,1')},{state},{why}\n" for r, state, why in lines)); return ("--stops", f"{T}/{name}")
code, said = call(f"{T}/o0", *stops("given_wrong.csv", (f"{PMIDS[0]}/nothing", "given up", "x"))); ok("refused: a line in the list of stops that fits no planned run", code == 1 and "no planned run" in said, said)
code, said = call(f"{T}/o0", *stops("given_unknown.csv", (f"{PMIDS[0]}/{LABELS[0]}", "givenup", "x"))); ok("refused: a state in the list of stops that nobody knows", code == 1 and "unknown state" in said and not os.path.exists(f"{T}/o0"), said)
L1 = f"{live}/runs/{S1}/leak_registered.json"; old = read(L1); write(L1, {"hits_to_read": 3, "registration_number_hits": 0}); code, said = call(f"{T}/o0"); ok("refused: passages of the registered record that nobody has read", code == 1 and "3 passages found by leak_registered.py must be read first" in said and not os.path.exists(f"{T}/o0"), said)
code, said = call(f"{T}/o0", "--check", *stops("read.csv", (S1, "hits read", "no leak"))); ok("and it goes on when the list of stops says that they were read", code == 0, said); os.remove(L1); code, said = call(f"{T}/o0"); ok("refused: a run that leak_registered.py has not looked at", code == 1 and "has not looked at this run" in said, said); write(L1, old)
code, said = call(f"{T}/o0", *stops("given_done.csv", (S1, "given up", "x"))); ok("refused: a run given up although it has a protocol", code == 1 and "ended with a protocol" in said, said)

# 2. a set with a run without a protocol, one given up and one without a search string
none, up, nostring = f"{PMIDS[1]}/{LABELS[2]}", f"{PMIDS[2]}/{LABELS[1]}", f"{PMIDS[3]}/{LABELS[3]}"
os.remove(f"{live}/runs/{none}/protocol.md"); m = json.load(open(f"{live}/runs/{none}/manifest.json")); change(live, none, failed=True, failure_state="protocol_missing", files=[x for x in m["files"] if x["path"] != "protocol.md"])
change(live, up, failed=True, failure_state="agent_error", stopped="RuntimeError: the network"); change(live, nostring, failed=True, failure_state="no_string_in_final_plan", stopped="no string"); change(live, S1, protocol_certified=False, flags=["protocol_cap"])
G = stops("given.csv", *[(up, "repeated", "network")] * 3, (up, "given up", "three technical stops")); names, order = S.names_and_order(PMIDS); by = {f"{p}/{S.ARMS[arm][1]}{n}": c for (p, arm, n), c in names.items()}; rated = [c for c in order if c not in (by[none], by[up])]
ok("the same set gives the same names and order", S.names_and_order(PMIDS[::-1]) == (names, order)); ok("names do not tell the arm: no letter of the code is kept for one arm, and the arms are mixed in the order", len(set(order)) == n_runs and len({tuple(arm for (p, arm, n), c in names.items() if c == x) for x in order[:6]}) == 2)
word_run = f"{PMIDS[2]}/{LABELS[0]}"; r = [c for c in rated if c != by[word_run]]           # the protocol of this review holds a registration number of another review in its background
plan = {f"beside/{r[0]}": ["other_model"], f"beside/{r[1]}": ["other_model", "refusal_text"], f"beside/{r[2]}": ["not_valid"], f"beside/{by[word_run]}": ["words", "words"], f"alone/{r[3]}": ["technical", "technical"], f"alone/{r[4]}": ["not_valid", "not_valid"]}
A = f"{T}/set"; code, said = call(A, *G, plan=plan); ok("the set runs to the end; what stays refused gives exit code 2", code == 2, said)
key = json.load(open(f"{A}/key.json")); numbers = {f"{p}/{l}": 7000 + 10 * i + j for i, p in enumerate(PMIDS) for j, l in enumerate(LABELS)}
right = [n for n, k in key.items() if set(k) == {"pmid", "arm", "run", "sha256"} and f"Invented reference {numbers[k['pmid'] + '/' + S.ARMS[k['arm']][1] + str(k['run'])]}." in read(f"{A}/protocols/{n}.md") and S.sha(f"{A}/protocols/{n}.md") == k["sha256"] == S.sha(f"{live}/runs/{k['pmid']}/{S.ARMS[k['arm']][1]}{k['run']}/protocol.md")]
ok(f"the key is right for each of the {len(key)} names", len(right) == len(key) == n_runs - 2, len(right))
np_ = json.load(open(f"{A}/no_protocol.json")); ok("runs without a protocol are listed with the reason, the one given up is marked", {(f"{x['pmid']}/{x['label']}", x["given_up"]) for x in np_} == {(none, False), (up, True)}, np_)
rows = {f"{x['pmid']}/{x['label']}": x for x in json.load(open(f"{A}/runs.json"))}; ok("a protocol without a search string is rated; a run with a flag of the plan is marked", rows[nostring]["state"] == "protocol" and by[nostring] in key and rows[S1]["flagged"] == ["protocol not certified"])
have = {m: {os.path.basename(f)[:-5] for f in glob.glob(f"{A}/{m}/ai/*.json")} for m in S.MODES}; book = json.load(open(f"{A}/ratings.json")); res = lambda m, n: [t["result"] for t in book[m][n]["tries"]]
ok("one refusal is repeated and then rated", res("beside", r[0]) == ["refused", "rated"] and r[0] in have["beside"], book["beside"][r[0]]); ok("two refusals (another model, a text of refusal) are listed, no rating is made", res("beside", r[1]) == ["refused", "refused"] and r[1] not in have["beside"] and r[1] in said, book["beside"][r[1]])
ok("one answer that is not valid is repeated, two are listed", res("beside", r[2]) == ["not valid", "rated"] and res("alone", r[4]) == ["not valid"] * 2 and r[4] not in have["alone"]); ok("technical stops do not count as refusals", res("alone", r[3]) == ["technical", "technical", "rated"], book["alone"][r[3]])
ok("words that may tell the arm wait for a person", res("beside", by[word_run]) == ["to read"] and by[word_run] not in have["beside"] and "a person reads" in said); ok("every other protocol is rated in both modes", have["beside"] == set(rated) - {r[1], by[word_run]} and have["alone"] == set(rated) - {r[4]})
ok("each rating is the file that rate_protocols.py wrote, byte for byte", all(S.sha(f"{A}/{m}/ai/{n}.json") == S.sha(f"{A}/{book[m][n]['from']}/ai/{key[n]['pmid']}.json") and json.load(open(f"{A}/{m}/ai/{n}.json"))["mode"] == m for m in S.MODES for n in have[m]))
before = {f: (S.sha(f), os.stat(f).st_mtime_ns) for f in glob.glob(f"{A}/*/ai/*.json")}; starts = lambda log: [json.loads(l) for l in open(log)] if os.path.exists(log) else []; n0 = len(starts(f"{A}.log"))
write(f"{T}/read.txt", by[word_run] + "\n"); code, said2 = call(A, *G, "--read", f"{T}/read.txt", plan=plan); book = json.load(open(f"{A}/ratings.json"))
ok("after a person has read the words, only this protocol is rated again", code == 2 and res("beside", by[word_run]) == ["to read", "rated"] and len(starts(f"{A}.log")) - n0 == 2, said2); ok("no earlier rating was touched", all((S.sha(f), os.stat(f).st_mtime_ns) == x for f, x in before.items()))
fake = change(live, nostring, models_unexpected=[]); p = f"{live}/runs/{nostring}/protocol.md"; keep = read(p); write(p, keep + "x"); m = json.load(open(f"{live}/runs/{nostring}/manifest.json")); undo = change(live, nostring, files=[{**x, "sha256": S.sha(p)} if x["path"] == "protocol.md" else x for x in m["files"]])
code, s3 = call(A, *G); ok("a protocol that changed after the start is refused", code == 1 and "belongs to other runs" in s3, s3); write(p, keep); undo()

# 3. nothing names the arm
ARM = re.compile(r"stirl4_full|full_eval|eval-c\d|plain_m55|plain_m|\bordinary\b|_r[12]\b|STIR|\bstirl4\b", re.I); prompts = [x for m in S.MODES for f in glob.glob(f"{A}/{m}/jobs/*/try*") for x in sent(f)]
ok(f"no arm, label or name in any of the {len(prompts)} prompts read", len(prompts) > 100 and not [1 for x in prompts if ARM.search(x[2] + x[3])]); ok("no name of the set, PMID of the review or folder in a prompt", not [1 for x in prompts if any(n in x[2] + x[3] for n in key) or T in x[2] + x[3]] and not [1 for m in S.MODES for n, k in key.items() for f in glob.glob(f"{A}/{m}/jobs/{n}/try*") for x in sent(f) if k["pmid"] in x[2] + x[3]])
allowed = lambda p: re.sub(r"/try\d+/stirl4(?=/|$)", "", p.split(A, 1)[1]); files = [os.path.join(d, x) for d, D, L in os.walk(A) for x in D + L]; ok(f"no arm in any of {len(files)} file and folder names (rate_protocols.py names one folder stirl4 for every protocol of either arm)", not [f for f in files if ARM.search(allowed(f))], [f for f in files if ARM.search(allowed(f))][:3])
lines = [l for t in (said, said2) for l in t.split("\n") if l.startswith("[")]; ok(f"no arm, PMID or score in {len(lines)} lines of progress", len(lines) > 25 and not [l for l in lines if ARM.search(l) or re.search(r"mean|score|\d\.\d", l) or any(p in l for p in PMIDS)]); args = [json.dumps(x[3]) for x in starts(f"{A}.log")]; ok("no arm in the command line of a rating", len(args) > 50 and not [x for x in args if ARM.search(x.replace(HERE, "").replace(T, ""))])
inside = [f for f in files if os.path.isfile(f) and os.path.basename(f) not in ("key.json", "runs.json", "no_protocol.json", "set.json", "run.lock") and "/protocols/" not in f]; hits = [f for f in inside if re.search(r"stirl4_full|full_eval|plain_m55|\bordinary\b", read(f))]; ok(f"no label of an arm inside {len(inside)} files other than the key and the lists of runs", not hits, hits[:3])

# 4. the prompts are those of rate_protocols.py as it was started in training
same = n = pairs = 0; expected = sum(book[m][x]["result"] == "rated" and not book[m][x]["tries"][-1]["words_accepted"] for m in S.MODES for x in key)
for name, k in key.items():
    run = f"{live}/runs/{k['pmid']}/{S.ARMS[k['arm']][1]}{k['run']}/protocol.md"
    for m in S.MODES:
        if book[m][name]["result"] != "rated" or book[m][name]["tries"][-1]["words_accepted"]: continue
        out = f"{T}/direct/{m}_{name}"; env = dict(os.environ, STIRL4_PROJECT_EV=f"{T}/project", SCORE_SET_TEST=json.dumps({"scripts": f"{live}/scripts", "log": f"{T}/direct.log"}))
        subprocess.run([sys.executable, "-B", f"{HERE}/stand_in_rater.py", k["pmid"], "--protocol", run, "--registered", f"{T}/registered", "--out", out] + ["--alone"] * (m == "alone"), env=env, capture_output=True, check=True); x, y = sent(out), sent(f"{A}/{book[m][name]['from']}"); n += len(x); pairs += 1; same += sum(p == q for p, q in zip(x, y)) if len(x) == len(y) else 0
ok(f"{same} of {n} prompts, from {pairs} of {expected} ratings, are byte for byte those of a direct start on the run folder", same == n >= 4 * expected and pairs == expected > 20)

# 5. a stop and a new start
B = f"{T}/stopped"; p = call(B, *G, wait=1.5, background=True); t0 = time.time()
while len(glob.glob(f"{B}/beside/ai/*.json")) < 3 and time.time() - t0 < 60: time.sleep(0.1)
p.send_signal(signal.SIGTERM); code = p.wait(60); first = {f: (S.sha(f), os.stat(f).st_mtime_ns) for f in glob.glob(f"{B}/*/ai/*.json")}; time.sleep(0.5)
ok(f"stopped after {len(first)} ratings with exit code 3", code == 3 and 3 <= len(first) < len(rated), read(f"{B}.stdout")); ok("no rating runs on after the stop", not subprocess.run(["pgrep", "-f", f"{B}/"], capture_output=True, text=True).stdout.strip())
q = call(B, *G, wait=4, background=True); t0 = time.time()
while not subprocess.run(["pgrep", "-f", f"{B}/.*/try"], capture_output=True, text=True).stdout.strip() and time.time() - t0 < 60: time.sleep(0.1)
time.sleep(1); os.kill(q.pid, signal.SIGKILL); q.wait(); code, s4 = call(B, *G); ok("killed hard: a new start is refused while a rating of the old one runs", code == 1 and "of an earlier start still runs" in s4, s4); time.sleep(8); code, s5 = call(B, *G); ok("the next start finishes the set", code == 0, s5)
bk = json.load(open(f"{B}/ratings.json")); ok("nothing was rated twice, and the first ratings are untouched", all(sum(t["result"] == "rated" for t in bk[m][n]["tries"]) == 1 for m in S.MODES for n in rated) and all((S.sha(f), os.stat(f).st_mtime_ns) == x for f, x in first.items()), [t["result"] for m in S.MODES for n in rated for t in bk[m][n]["tries"]])
n1 = len(starts(f"{B}.log")); code, s6 = call(B, *G); ok("a start on a finished set rates nothing", code == 0 and len(starts(f"{B}.log")) == n1, s6)
ev = sorted((x[1], 1 if x[0] == "start" else -1) for x in starts(f"{A}.log")); top = now = 0
for _, d in ev: now += d; top = max(top, now)
ok(f"never more than six ratings at a time (most seen: {top})", 2 <= top <= 6)
C = f"{T}/limit"; code, s7 = call(C, *G, "--workers", "1", plan={f"beside/{rated[1]}": ["limit"]}); ok("a usage limit stops the set at once, exit code 3", code == 3 and "usage limit" in s7 and len(starts(f"{C}.log")) == 4, s7); code, s8 = call(C, *G); ok("and the next start goes on from there", code == 0 and json.load(open(f"{C}/ratings.json"))["beside"][rated[1]]["tries"][-1]["try"] == 2, s8)
write(f"{T}/no_start.py", "import sys; sys.exit('this script refuses to start')"); D = f"{T}/setup"; code, s10 = call(D, *G, "--test-rater", f"{T}/no_start.py"); ok("a rater that refuses to start stops the set at once and says why", code == 3 and "this script refuses to start" in s10 and not glob.glob(f"{D}/*/ai/*.json"), s10)
code, s9 = call(C, *G, rater=False); ok("a test folder is not taken for a real one", code == 1 and "other runs or settings" in s9, s9)

# 6. what a failed call is taken for: made-up answers of the client, because no stored call shows a real one
def taken(text, error=True, code=1):
    w = f"{T}/said/work/1"; shutil.rmtree(f"{T}/said", ignore_errors=True); os.makedirs(w); write(f"{w}/manifest.json", {"stopped": "RuntimeError: reader1 turn 0 failed: " if code else "Stop: the answer cannot be used, twice"})
    write(f"{w}/reader1_events.jsonl", json.dumps({"returncode": code, "stderr": "", "events": [{"type": "result", "is_error": error, "result": text}]}) + "\n"); return S.result_of(f"{T}/said", "1", "beside", "x")[0]
for want, text, more in (("technical", "API Error: Connection refused", {}), ("technical", "The proxy server refused the connection", {}), ("technical", "connect ECONNREFUSED", {}), ("refused", "API Error: Claude is unable to respond to this request, which appears to violate our Usage Policy", {}), ("refused", "The safeguards of the model stopped this message", {}),
        ("limit", "You've hit your limit \u00b7 resets 8pm", {}), ("limit", "You've hit your limit \u00b7 resets 8pm", {"error": False, "code": 0}), ("limit", "You've reached your weekly limit", {"error": False, "code": 0}), ("not valid", "Here is my view, without the form.", {"error": False, "code": 0}), ("not valid", "A long answer on search limits. " * 20 + "The usage limit is named here.", {"error": False, "code": 0})):
    got = taken(text, **more); ok(f"taken for {want}: {text[:50]}", got == want, got)
sys.path.insert(0, SCRIPTS); import rate_protocols as P; cut = S.cleaning(P, {n: f"# A plan\n\n## {h}\nA search gave 5 records.\n\n## Methods\nWords.\n" for n, h in (("a", "What planning found"), ("b", "12. What planning found"), ("c", "12 What planning found"), ("d", "Data"))})
ok("a heading that the cleaning knows is listed as taken out, one that it does not know as left", [(len(cut[n]["sections_removed"]), len(cut[n]["own_headings_left"])) for n in "abcd"] == [(1, 0), (1, 0), (0, 1), (0, 0)], cut)
print(f"\n{done} checks, {len(bad)} faults" + (": " + "; ".join(bad) if bad else "")); sys.exit(bool(bad))
