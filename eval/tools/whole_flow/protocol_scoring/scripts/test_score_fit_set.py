"""Dry test of score_fit_set.py: no model, no network. The answers come from stand_in_checker.py.

  python3 -B test_score_fit_set.py --scripts DIR --runs DIR --label LABEL --work DIR

DIR of --runs holds <pmid>/<label>/ of four training reviews (PMIDS). In the made-up live folder both "arms" are copies of the same run. --work is made anew.
"""
import argparse, csv, glob, json, os, re, shutil, signal, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import score_set as S
ap = argparse.ArgumentParser(); [ap.add_argument(x, required=True) for x in ("--scripts", "--runs", "--label", "--work")]; a = ap.parse_args(); T = f"{os.path.abspath(a.work)}/dry_fit_test"
PMIDS = ["31585960", "33428616", "39993397", "42360746"]; FORM = f"{os.path.dirname(HERE)}/docs/fit_form_v1.json"; bad = []; done = 0
def ok(what, x, more=""):
    global done; done += 1; print(("ok    " if x else "FAULT ") + what + (f"   {more}" if more and not x else ""), flush=True)
    if not x: bad.append(what)
def write(path, obj): os.makedirs(os.path.dirname(path), exist_ok=True); open(path, "w", encoding="utf-8").write(obj if isinstance(obj, str) else json.dumps(obj, ensure_ascii=False))
load = lambda p: json.load(open(p, encoding="utf-8"))

shutil.rmtree(T, ignore_errors=True); live = f"{T}/live"; os.makedirs(f"{live}/scripts")
for n in ("rate_protocols.py", "run_full.py", "run_stirl4.py"): shutil.copyfile(f"{a.scripts}/{n}", f"{live}/scripts/{n}")
write(f"{live}/docs/run_release.json", {"batches": [{"batch": 1, "use": "validation", "reviews": [{"pmid": p, "training_rank": 26 + i, "c2_variant": "ABAC"[i]} for i, p in enumerate(PMIDS)]}]})
names, order = S.names_and_order(PMIDS); key = {}; runs = []
for (p, arm, n), name in names.items():
    label = f"{S.ARMS[arm][1]}{n}"; d = f"{live}/runs/{p}/{label}"; os.makedirs(d)
    for f in ("protocol.md", "transcript.jsonl", "pubmed_calls.jsonl"): shutil.copyfile(f"{a.runs}/{p}/{a.label}/{f}", f"{d}/{f}")
    open(f"{d}/protocol.md", "a").write(f"99. Invented reference {name}.\n"); key[name] = {"pmid": p, "arm": arm, "run": n, "sha256": S.sha(f"{d}/protocol.md")}; runs.append({"pmid": p, "arm": arm, "run": n, "label": label})

def folder(name):
    out = f"{T}/{name}"; [write(f"{out}/{n}.json", x) for n, x in (("key", key), ("set", {"order": order}), ("runs", runs))]; os.makedirs(f"{out}/protocols", exist_ok=True)
    for n, k in key.items(): shutil.copyfile(f"{live}/runs/{k['pmid']}/{S.ARMS[k['arm']][1]}{k['run']}/protocol.md", f"{out}/protocols/{n}.md")
    return out
def call(out, *more, plan=None, answers=None, wait=0, background=False, test=True):
    env = dict(os.environ, FIT_SET_TEST=json.dumps({"log": f"{out}.log", "wait": wait, "plan": plan or {}, "answers": answers or {}}))
    cmd = [sys.executable, "-B", "-c", f"import sys; sys.path.insert(0, {HERE!r}); import score_set as S, score_fit_set as X; S.PAUSE = 0; sys.exit(X.main())", "--live", live, "--out", out] + (["--test-checker", f"{HERE}/stand_in_checker.py"] if test else []) + list(more)
    if background: return subprocess.Popen(cmd, env=env, stdout=open(f"{out}.stdout", "w"), stderr=subprocess.STDOUT)
    p = subprocess.run(cmd, env=env, capture_output=True, text=True); return p.returncode, p.stdout + p.stderr
starts = lambda out: [json.loads(l) for l in open(f"{out}.log")] if os.path.exists(f"{out}.log") else []

# 1. before any call
A = folder("a"); code, said = call(A, "--check"); ok("a complete set passes the check, which says how much it read and writes nothing", code == 0 and re.search(r"16 of 16 protocols can be checked: [1-9]\d+ sentences, [1-9]\d+ words", said) and "; 0 runs without" in said and not os.path.exists(f"{A}/fit_work"), said)
f = f"{A}/protocols/{order[0]}.md"; old = open(f).read(); write(f, old + "x"); code, said = call(A); ok("refused: another protocol than the one of the key", code == 1 and f"{order[0]}: the protocol is not the one" in said and not os.path.exists(f"{A}/fit_work"), said); write(f, old)
k = key[order[1]]; f = f"{live}/runs/{k['pmid']}/{S.ARMS[k['arm']][1]}{k['run']}/transcript.jsonl"; os.rename(f, f"{T}/away"); code, said = call(A); ok("refused: a run without its transcript", code == 1 and f"{order[1]}: the record of the run cannot be written" in said, said); os.rename(f"{T}/away", f)
os.rename(f"{A}/set.json", f"{T}/away"); code, said = call(A); ok("refused: score_set.py was not started before", code == 1 and "Start score_set.py first" in said, said); os.rename(f"{T}/away", f"{A}/set.json")

# 2. a whole set, with every kind of failure
crd = [n for n in order if key[n]["pmid"] == "39993397"]; word = next(n for n in order if n not in crd); r = [n for n in order if n != word]
d = f"{live}/runs/{key[word]['pmid']}/{S.ARMS[key[word]['arm']][1]}{key[word]['run']}/protocol.md"; keep = open(d).read(); open(d, "a").write("The plan follows Step 7 of the guide.\n"); shutil.copyfile(d, f"{A}/protocols/{word}.md"); key[word]["sha256"] = S.sha(d); write(f"{A}/key.json", key)
answers = {n: {"fit": [["yes", "partly", "no"][(i + j) % 3] for j in range(10)], "contra": i % 4, "open": i % 5, "facts": (i + 1) % 4} for i, n in enumerate(order)}
plan = {f"fit/{r[0]}": ["other_model"], f"fit/{r[1]}": ["refusal_text", "other_model"], f"facts/{r[2]}": ["not_valid"], f"facts/{r[3]}": ["not_valid", "not_valid"], f"fit/{r[4]}": ["technical", "technical"]}
code, said = call(A, plan=plan, answers=answers); book = load(f"{A}/fit_work/ratings.json"); res = lambda m, n: [t["result"] for t in book[m][n]["tries"]]
ok("the set runs to the end; what stays refused or waits gives exit code 2", code == 2, said); ok("one refusal is repeated and then answered", res("fit", r[0]) == ["refused", "rated"], res("fit", r[0])); ok("two refusals are listed", res("fit", r[1]) == ["refused"] * 2 and r[1] in said)
ok("one answer without a valid form is repeated, two are listed", res("facts", r[2]) == ["not valid", "rated"] and res("facts", r[3]) == ["not valid"] * 2); ok("a refused connection is a technical stop and no refusal", res("fit", r[4]) == ["technical", "technical", "rated"], res("fit", r[4]))
ok("telling words wait for a person, and no reader has seen them", res("fit", word) == res("facts", word) == ["to read"] and not glob.glob(f"{A}/fit_work/*/jobs/{word}/try1/work/*/*/*_events.jsonl") and not os.path.exists(f"{A}/fit_to_read.csv"), res("fit", word))
write(f"{T}/read.txt", word + "\n"); code, said2 = call(A, "--read", f"{T}/read.txt", plan=plan, answers=answers); book = load(f"{A}/fit_work/ratings.json"); ok("after a person has read them, this protocol is checked", code == 2 and res("fit", word) == res("facts", word) == ["to read", "rated"], said2)
got = {n: load(f"{A}/fit/{n}.json") for n in order}; ok("a refused part is missing in the file, the other part is there", "fit" not in got[r[1]] and "facts" in got[r[1]] and "facts" not in got[r[3]] and "fit" in got[r[3]])
right = lambda n: ("fit" not in got[n] or [z["answer"] for z in got[n]["fit"]["settled"]["fit"]] == answers[n]["fit"] and (got[n]["counts"]["contradictions"], got[n]["counts"]["open_points"]) == (answers[n]["contra"], answers[n]["open"])) and ("facts" not in got[n] or got[n]["counts"]["invented_facts"] == answers[n]["facts"])
ok("every file holds the settled answers and counts that were planted for this name", all(right(n) for n in order), [n for n in order if not right(n)]); ok("every file is about the protocol of the key", all(got[n]["source"]["sha256"] == key[n]["sha256"] and got[n]["name"] == n for n in order))
ok("each part is the one that fit_check.py wrote", all(got[n][m] == load(f"{A}/fit_work/{book[m][n]['from']}/fit/{n}.json")[m] for m in ("fit", "facts") for n in order if m in got[n]))
rows = list(csv.DictReader(open(f"{A}/fit_to_read.csv", newline=""))); want = sum(got[n]["counts"].get(k, 0) for n in order for k in ("contradictions", "invented_facts")); ok(f"the list for a person has all {want} counted entries, each with its passages and the file to look in", want > 20 and len(rows) == want == len({x["entry"] for x in rows}) and all(x["says"] and x["passage_1"] and not x["right"] and os.path.exists(f"{A}/{x['look_in']}") for x in rows), len(rows))
rows[0]["right"] = "yes"
with open(f"{A}/fit_to_read.csv", "w", newline="") as f: w = csv.DictWriter(f, rows[0]); w.writeheader(); w.writerows(rows)
n0 = len(starts(A)); keep2 = open(f"{A}/fit_to_read.csv").read(); code, said3 = call(A, "--read", f"{T}/read.txt", plan=plan, answers=answers); ok("a start on a finished set asks nothing and leaves a list in which a person has begun", code == 2 and len(starts(A)) == n0 and open(f"{A}/fit_to_read.csv").read() == keep2 and "stays as it is" in said3, said3)
other = f"{T}/form2.json"; write(other, open(FORM).read() + "\n"); code, s4 = call(A, "--form", other); ok("refused: another form than at the first start", code == 1 and "another form" in s4, s4); code, s5 = call(A, test=False); ok("refused: a test folder is not taken for a real one", code == 1 and "another form or for other protocols" in s5, s5)

# 3. nothing names the arm
ARM = re.compile(r"stirl4_full|full_eval|eval-c\d|plain_m55|STIR|\bstirl4\b", re.I); sent = [json.loads(l)["sent"] for f in glob.glob(f"{A}/fit_work/*/jobs/*/try*/work/*/*/*_events.jsonl") for l in open(f)]
ok(f"no arm, label, neutral name or folder in {len(sent)} messages", len(sent) > 80 and not [1 for x in sent if ARM.search(x) or T in x or any(n in x.replace(f"Invented reference {n}", "") for n in order)]); lines = [l for t in (said, said2) for l in t.split("\n")]; ok(f"no arm, PMID or count in {len(lines)} lines on the screen", len(lines) > 30 and not [l for l in lines if ARM.search(l) or re.search(r"contradictions=|fit_score|invented", l.replace("fit_to_read", "")) or any(p in l for p in PMIDS)])
write(d, keep); key[word]["sha256"] = S.sha(d)

# 4. a stop and a new start
B = folder("b"); p = call(B, wait=1, background=True); t0 = time.time()
while len(glob.glob(f"{B}/fit/*.json")) < 3 and time.time() - t0 < 60: time.sleep(0.1)
p.send_signal(signal.SIGTERM); code = p.wait(60); first = {f: load(f) for f in glob.glob(f"{B}/fit/*.json")}; ok(f"stopped after {len(first)} protocols with exit code 3", code == 3 and 3 <= len(first) < 16, open(f"{B}.stdout").read())
q = call(B, wait=3, background=True); t0 = time.time()
while not subprocess.run(["pgrep", "-f", f"{B}/.*/try"], capture_output=True, text=True).stdout.strip() and time.time() - t0 < 60: time.sleep(0.1)
time.sleep(1); os.kill(q.pid, signal.SIGKILL); q.wait(); code, s6 = call(B); ok("killed hard: a new start is refused while a check of the old one runs", code == 1 and "still runs" in s6, s6); time.sleep(6); code, s7 = call(B); ok("the next start finishes the set", code == 0 and len(glob.glob(f"{B}/fit/*.json")) == 16, s7)
bk = load(f"{B}/fit_work/ratings.json"); ok("each part of each protocol was answered once, and the first answers are untouched", all(sum(t["result"] == "rated" for t in bk[m][n]["tries"]) == 1 for m in ("fit", "facts") for n in order) and all(load(f)["fit"] == x["fit"] for f, x in first.items()))
ev = sorted((x[1], 1 if x[0] == "start" else -1) for x in starts(A)); top = now = 0
for _, z in ev: now += z; top = max(top, now)
ok(f"never more than six at a time (most seen: {top})", 2 <= top <= 6)
C = folder("c"); code, s8 = call(C, "--workers", "1", plan={f"fit/{order[1]}": ["limit"]}); ok("a usage limit stops the set at once, exit code 3", code == 3 and "usage limit" in s8 and len(starts(C)) == 4, s8); code, s9 = call(C); ok("and the next start goes on from there; without faults the list for a person is there and empty", code == 0 and len(list(csv.DictReader(open(f"{C}/fit_to_read.csv")))) == 0, s9)
print(f"\n{done} checks, {len(bad)} faults" + (": " + "; ".join(bad) if bad else "")); sys.exit(bool(bad))
