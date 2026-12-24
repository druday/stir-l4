"""Dry test of second_reading.py: no model, no network. The first reading comes from stand_in_checker.py, the second from stand_in_second_reader.py.

  python3 -B test_second_reading.py --scripts DIR --runs DIR --label LABEL --work DIR

The arguments are those of test_score_fit_set.py: --runs holds <pmid>/<label>/ of four training reviews (PMIDS). Both "arms" are copies of the same run. --work is made anew.
"""
import argparse, collections, csv, glob, json, os, re, shutil, signal, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import score_set as S, second_reading as Z
ap = argparse.ArgumentParser(); [ap.add_argument(x, required=True) for x in ("--scripts", "--runs", "--label", "--work")]; a = ap.parse_args(); T = f"{os.path.abspath(a.work)}/dry_second_test"
PMIDS = ["31585960", "33428616", "39993397", "42360746"]; FORM = f"{os.path.dirname(HERE)}/docs/fit_form_v1.json"; bad = []; done = 0
def ok(what, x, more=""):
    global done; done += 1; print(("ok    " if x else "FAULT ") + what + (f"   {more}" if more and not x else ""), flush=True)
    if not x: bad.append(what)
def write(path, obj): os.makedirs(os.path.dirname(path), exist_ok=True); open(path, "w", encoding="utf-8").write(obj if isinstance(obj, str) else json.dumps(obj, ensure_ascii=False))
load = lambda p: json.load(open(p, encoding="utf-8")); rows_of = lambda p: list(csv.DictReader(open(p, newline="", encoding="utf-8")))

shutil.rmtree(T, ignore_errors=True); live = f"{T}/live"; os.makedirs(f"{live}/scripts")
for n in ("rate_protocols.py", "run_full.py", "run_stirl4.py"): shutil.copyfile(f"{a.scripts}/{n}", f"{live}/scripts/{n}")
write(f"{live}/docs/run_release.json", {"batches": [{"batch": 1, "use": "validation", "reviews": [{"pmid": p, "training_rank": 26 + i, "c2_variant": "ABAC"[i]} for i, p in enumerate(PMIDS)]}]})
names, order = S.names_and_order(PMIDS); key = {}; runs = []
for (p, arm, n), name in names.items():
    label = f"{S.ARMS[arm][1]}{n}"; d = f"{live}/runs/{p}/{label}"; os.makedirs(d); [shutil.copyfile(f"{a.runs}/{p}/{a.label}/{f}", f"{d}/{f}") for f in ("protocol.md", "transcript.jsonl", "pubmed_calls.jsonl")]
    key[name] = {"pmid": p, "arm": arm, "run": n, "sha256": S.sha(f"{d}/protocol.md")}; runs.append({"pmid": p, "arm": arm, "run": n, "label": label})

def first(name, answers, plan=None):
    """The folder that score_fit_set.py leaves, made by that script itself with a stand-in for the model."""
    out = f"{T}/{name}"; [write(f"{out}/{n}.json", x) for n, x in (("key", key), ("set", {"order": order}), ("runs", runs))]; os.makedirs(f"{out}/protocols")
    for n, k in key.items(): shutil.copyfile(f"{live}/runs/{k['pmid']}/{S.ARMS[k['arm']][1]}{k['run']}/protocol.md", f"{out}/protocols/{n}.md")
    p = subprocess.run([sys.executable, "-B", "-c", f"import sys; sys.path.insert(0, {HERE!r}); import score_set as S, score_fit_set as X; S.PAUSE = 0; sys.exit(X.main())", "--live", live, "--out", out, "--test-checker", f"{HERE}/stand_in_checker.py"],
                       env=dict(os.environ, FIT_SET_TEST=json.dumps({"log": f"{out}.first.log", "wait": 0, "plan": plan or {}, "answers": answers})), capture_output=True, text=True)
    if p.returncode not in (0, 2): sys.exit(f"the first reading did not run: {p.stdout}{p.stderr}")
    return out
def call(out, *more, plan=None, answers=None, wait=0, background=False, test=True):
    env = dict(os.environ, SECOND_TEST=json.dumps({"log": f"{out}.log", "wait": wait, "plan": plan or {}, "answers": answers or {}}))
    cmd = [sys.executable, "-B", "-c", f"import sys; sys.path.insert(0, {HERE!r}); import score_set as S, second_reading as Z; S.PAUSE = 0; sys.exit(Z.main())", "--live", live, "--out", out] + (["--test-reader", f"{HERE}/stand_in_second_reader.py"] if test else []) + list(more)
    if background: return subprocess.Popen(cmd, env=env, stdout=open(f"{out}.stdout", "w"), stderr=subprocess.STDOUT)
    p = subprocess.run(cmd, env=env, capture_output=True, text=True); return p.returncode, p.stdout + p.stderr
starts = lambda out: [json.loads(l) for l in open(f"{out}.log")] if os.path.exists(f"{out}.log") else []

# 1. before any call
found = {n: {"fit": ["yes"] * 10, "contra": i % 4, "open": 0, "facts": (i + 1) % 4} for i, n in enumerate(order)}; A = first("a", found, {f"fit/{order[3]}": ["not_valid"] * 2}); found[order[3]]["contra"] = 0          # one part of the first reading is refused for good
n_c, n_f = (sum(x[k] for x in found.values()) for k in ("contra", "facts")); J = {"fit": [n for n in order if found[n]["contra"]], "facts": [n for n in order if found[n]["facts"]]}
code, said = call(A, "--check"); ok("a finished first reading passes the check, which says how much it read and writes nothing", code == 0 and f"15 protocols with part 1 and 16 with part 2, of 16. {n_c + n_f} entries in the list; {len(J['fit'])} + {len(J['facts'])} calls with" in said and not os.path.exists(f"{A}/fit_second"), said)
def refused(what, path, change, words):
    old = open(path, encoding="utf-8").read(); write(path, change(old)); code, said = call(A); write(path, old); ok(f"refused: {what}", code == 1 and words in said and not os.path.exists(f"{A}/fit_second"), said)
sheet = f"{A}/fit_to_read.csv"; refused("a list with one entry less", sheet, lambda s: s[:s.rstrip("\n").rindex("\n") + 1], "is not the list that the files"); refused("a list with a changed word", sheet, lambda s: s.replace("Both cannot hold.", "Both can hold.", 1), "is not the list that the files")
shown = Z.work_of(A, "fit", J["fit"][0]) + "/shown.md"; refused("a text that is not the one of the first reading", shown, lambda s: s + "\nOne more line.", "is not the file that the first reading wrote")
rec = Z.work_of(A, "facts", J["facts"][0]) + "/record.txt"; refused("a record that is not the one of the first reading", rec, lambda s: s + "\n[Z1] More.", "is not the file that the first reading wrote")
write(f"{T}/form2.json", open(FORM).read() + "\n"); code, said = call(A, "--form", f"{T}/form2.json"); ok("refused: another form", code == 1 and "not the form of the first reading" in said, said)
os.rename(sheet, f"{T}/away"); code, said = call(A); os.rename(f"{T}/away", sheet); ok("refused: the first reading is not finished", code == 1 and "must be finished first" in said, said)

# 2. a whole set, with every kind of failure
answers = {f"fit/{n}": [("right", "wrong")[(i + j) % 2] for j in range(found[n]["contra"])] for i, n in enumerate(J["fit"])}; answers.update({f"facts/{n}": [("right", "wrong", "wrong")[(i + j) % 3] for j in range(found[n]["facts"])] for i, n in enumerate(J["facts"])})
f, g = [f"fit/{n}" for n in J["fit"]], [f"facts/{n}" for n in J["facts"]]
plan = {f[0]: ["other_model"], f[1]: ["refusal_text", "other_model"], f[2]: ["bad_quotation"], f[3]: ["lost_quotation"], f[4]: ["technical", "technical"], g[0]: ["not_valid"], g[1]: ["no_quotation", "not_valid"], g[2]: ["mismatch"]}
code, said = call(A, plan=plan, answers=answers); book = load(f"{A}/fit_second/ratings.json"); res = lambda j: [t["result"] for t in book[j.split("/")[0]][j.split("/")[1]]["tries"]]
ok("the set runs to the end; what stays refused gives exit code 2", code == 2, said); ok("one refusal is repeated and then answered; two are listed", res(f[0]) == ["refused", "rated"] and res(f[1]) == ["refused"] * 2 and f[1].split("/")[1] in said, (res(f[0]), res(f[1])))
ok("an answer without a valid form, or without a quotation that stands in the text, is repeated once and then listed", res(g[0]) == ["not valid", "rated"] and res(g[1]) == ["not valid"] * 2, (res(g[0]), res(g[1]))); ok("a refused connection is a technical stop and no refusal", res(f[4]) == ["technical", "technical", "rated"], res(f[4]))
got = {j: load(f"{A}/fit_second/{j.split('/')[0]}/ai/{j.split('/')[1]}.json") for j in f + g if j not in (f[1], g[1])}; flag = lambda j: [x["flag"] for x in got[j]["flags"]]
ok("a wrong copy of a passage is corrected in the same conversation", flag(f[2]) == ["corrected"] and len(got[f[2]]["entries"][0]["quotations"]) == 2, flag(f[2])); ok("a quotation that never stands in the text is dropped, and the answer keeps the other one", flag(f[3]) == ["corrected", "passage_dropped"] and len(got[f[3]]["entries"][0]["quotations"]) == 1, flag(f[3]))
ok("an answer that does not go with its verdict is sent back, and the change is noted", flag(g[2]) == ["corrected", "answer_changed_on_retry"], flag(g[2])); ok("every answer is the planned one", all([e["answer"] for e in got[j]["entries"]] == answers[j] for j in got))
texts = {j: "\n".join(open(Z.work_of(A, *j.split("/")) + "/" + x, encoding="utf-8").read() for x in (["shown.md"] if j in f else ["shown.md", "sentences.txt", "record.txt"])) for j in got}; quotes = [(j, q["text"]) for j in got for e in got[j]["entries"] for q in e["quotations"]]
ok(f"all {len(quotes)} quotations stand in the texts, and those of facts come from the protocol and the record", len(quotes) > 60 and all(q in texts[j] for j, q in quotes) and {q["in"] for j in got if j in g for e in got[j]["entries"] for q in e["quotations"]} == {"protocol", "record"})
R = rows_of(f"{A}/fit_second_reading.csv"); L = rows_of(sheet); want = {}
for j in f + g:
    for i, x in enumerate(answers[j], 1): want[f"{j.split('/')[1]} {Z.PARTS[j.split('/')[0]]} {i}"] = "refused" if j in (f[1], g[1]) else {"right": "yes", "wrong": "no"}[x]
ok(f"the list of the second reading has all {len(L)} entries in the same order with the same words, and yes, no or refused as planned", len(R) == len(L) == n_c + n_f == len(want) and all(r[k] == l[k] for r, l in zip(R, L) for k in Z.SHEET[:7]) and {r["entry"]: r["right"] for r in R} == want)
ok("each answered entry has its reason, quotations and model; a refused one has none and says why", all((r["reason"] and r["quotations"] and r["model"] == "claude-opus-5-5" and not r["note"]) if r["right"] != "refused" else (not r["model"] and r["note"]) for r in R) and collections.Counter(r["right"] for r in R)["refused"] == len(answers[f[1]]) + len(answers[g[1]]) > 1)

# 3. the sample for a person
P = rows_of(f"{A}/for_a_person/sample.csv"); kinds = collections.Counter(r["kind"] for r in P)
ok("the sample has 20 entries, 10 of each kind, all of the list and none twice", kinds == {"contradiction": 10, "invented fact": 10} and len({r["entry"] for r in P}) == 20 and all(r["entry"] in want for r in P), kinds)
ok("the sample shows no answer of the second reading, no arm and no PMID", all(not r["right"] and not r["note"] for r in P) and "reason" not in P[0] and not re.search(r"stirl4|plain_m55|full_eval|eval-c\d|" + "|".join(PMIDS), re.sub(r"\[?PMID[^\n]*", "", open(f"{A}/for_a_person/sample.csv").read())))
texts_there = sorted(os.path.relpath(x, f"{A}/for_a_person") for x in glob.glob(f"{A}/for_a_person/**/*.*", recursive=True) if os.path.isfile(x)); need = {r["look_in"] for r in P} | {r["look_in"].replace("record.txt", "sentences.txt") for r in P}
ok(f"the folder for a person holds the sample and the {len(need)} texts that it needs, and nothing that names an arm or a review", set(texts_there) == need | {"sample.csv"} and all(open(f"{A}/for_a_person/{x}", encoding="utf-8").read() == open(f"{A}/{x}", encoding="utf-8").read() for x in need) and not [x for x in texts_there if re.search(r"stirl4_full|full_eval|eval-c\d|plain_m55|STIR", x + open(f"{A}/for_a_person/{x}", encoding="utf-8").read()) or any(p in x for p in PMIDS)], texts_there[:4])
again = Z.sample(list(reversed(L))); ok("the same list gives the same sample", [r["entry"] for r in again] == [r["entry"] for r in P])
mix = lambda x, y: collections.Counter(r["kind"] for r in Z.sample([{"entry": f"{k}{i}", "kind": k} for k, n in (("contradiction", x), ("invented fact", y)) for i in range(n)])); ok("few entries of one kind are filled up with the other; a short list is taken whole", mix(3, 40) == {"contradiction": 3, "invented fact": 17} and mix(40, 0) == {"contradiction": 20} and mix(4, 5) == {"contradiction": 4, "invented fact": 5} and not mix(0, 0), (mix(3, 40), mix(40, 0), mix(4, 5)))
P[0]["right"] = "yes"; Z.write_csv(f"{A}/for_a_person/sample.csv", Z.SHEET[:9], P); keep = open(f"{A}/for_a_person/sample.csv").read(); n0 = len(starts(A)); old = open(f"{A}/fit_second_reading.csv").read(); code, s2 = call(A, plan=plan, answers=answers)
ok("a start on a finished set asks nothing, and leaves a sample in which a person has begun", code == 2 and len(starts(A)) == n0 and open(f"{A}/for_a_person/sample.csv").read() == keep and "stays as it is" in s2 and open(f"{A}/fit_second_reading.csv").read() == old, s2)
code, s3 = call(A, test=False); ok("a folder of the test cannot be gone on with as a real one", load(f"{A}/fit_second/set.json")["test"] is True and code == 2 and len(starts(A)) == n0, s3)

# 4. the table reads it
import make_protocol_table as M
t = M.read_entries(f"{A}/fit_second_reading.csv", A, order); right = lambda n, p: sum(x == "right" for x in answers.get(f"{p}/{n}", []))
def expected(n): return {"contradictions_right": M.REFUSED if f"fit/{n}" == f[1] else [found[n]["contra"], right(n, "fit")], "invented_facts_right": M.REFUSED if f"facts/{n}" == g[1] else [found[n]["facts"], right(n, "facts")], "invented_in_notes_right": M.REFUSED if f"facts/{n}" == g[1] else 0}
ok("make_protocol_table.py reads the counts that were planned, and 'refused' where there is no answer", {n: t[n] for n in t} == {n: expected(n) for n in t} and set(t) == set(J["fit"]) | set(J["facts"]), [(t[n], expected(n)) for n in t if t[n] != expected(n)])

# 5. nothing names the arm
ARM = re.compile(r"stirl4_full|full_eval|eval-c\d|plain_m55|STIR|\bstirl4\b|\bcertif", re.I); sent = [json.loads(l)["sent"] for x in glob.glob(f"{A}/fit_second/*/jobs/*/try*/reader_events.jsonl") for l in open(x)]; own = [m.split("<record>")[0] for m in sent]
ok(f"no arm, label, neutral name or folder in {len(sent)} messages", len(sent) > 25 and not [1 for x in own if ARM.search(x)] and not [1 for x in sent if re.search(r"stirl4_full|full_eval|eval-c\d|plain_m55", x) or T in x or any(n in x for n in order)], [ARM.search(x)[0] for x in own if ARM.search(x)][:3])
lines = [l for l in (said + s2).split("\n") if l]; ok(f"no arm, PMID or answer in {len(lines)} lines on the screen", len(lines) > 30 and not [l for l in lines if ARM.search(l) or any(p in l for p in PMIDS) or re.search(r"\d+ (?:right|wrong|yes|no)\b", l)])

# 6. a stop and a new start
many = {n: {"fit": ["yes"] * 10, "contra": 2, "open": 0, "facts": 1} for n in order}; B = first("b", many); p = call(B, wait=1, background=True); t0 = time.time(); ai = lambda: glob.glob(f"{B}/fit_second/*/ai/*.json")
while len(ai()) < 3 and time.time() - t0 < 60: time.sleep(0.1)
p.send_signal(signal.SIGTERM); code = p.wait(60); ended = time.time(); one = {x: open(x).read() for x in ai()}; ok(f"stopped after {len(one)} answers with exit code 3, and no list is written", code == 3 and 3 <= len(one) < 32 and not os.path.exists(f"{B}/fit_second_reading.csv"), open(f"{B}.stdout").read())
q = call(B, wait=3, background=True); t0 = time.time()
while not subprocess.run(["pgrep", "-f", f"{B}/.*/try"], capture_output=True, text=True).stdout.strip() and time.time() - t0 < 60: time.sleep(0.1)
time.sleep(1); os.kill(q.pid, signal.SIGKILL); q.wait(); code, s6 = call(B); ok("killed hard: a new start is refused while a call of the old one runs", code == 1 and "still runs" in s6, s6); time.sleep(6); code, s7 = call(B); ok("the next start finishes the set", code == 0 and len(ai()) == 32 and len(rows_of(f"{B}/fit_second_reading.csv")) == 48, s7)
bk = load(f"{B}/fit_second/ratings.json"); ok("each call was answered once, and the first answers are untouched", all(sum(t["result"] == "rated" for t in bk[m][n]["tries"]) == 1 for m in ("fit", "facts") for n in order) and all(open(x).read() == y for x, y in one.items()))
log = starts(B); first_part = [x for x in log if x[1] < ended]; cut_off = {x[2] for x in first_part if x[0] == "start"} - {x[2] for x in first_part if x[0] == "end"}          # calls that the stop from outside ended wrote no line for their end
ev = sorted([(x[1], 1 if x[0] == "start" else -1) for x in log] + [(ended, -1)] * len(cut_off)); top = now = 0
for _, z in ev: now += z; top = max(top, now)
ok(f"never more than six at a time (most seen: {top})", 2 <= top <= 6)
C = first("c", many); code, s8 = call(C, "--workers", "1", plan={f"fit/{order[1]}": ["limit"]}); ok("a usage limit stops the set at once, exit code 3", code == 3 and "usage limit" in s8 and len(starts(C)) == 4, s8); code, s9 = call(C); ok("and the next start goes on from there", code == 0 and len(starts(C)) == 4 + 2 * 31, (len(starts(C)), s9))
r = f"{C}/fit/{order[0]}.json"; x = load(r); x["fit"]["settled"]["contradictions"].pop(); write(r, x); L2 = [l for l in rows_of(f"{C}/fit_to_read.csv") if l["entry"] != f"{order[0]} contradiction 2"]; Z.write_csv(f"{C}/fit_to_read.csv", Z.SHEET[:9], L2); code, s10 = call(C); ok("refused: another list than at the first start", code == 1 and "another list" in s10, s10)

# 7. nothing to read
D = first("d", {n: {"fit": ["yes"] * 10, "contra": 0, "open": 0, "facts": 0} for n in order}); code, s11 = call(D); ok("a first reading that counted nothing gives an empty list, says how much was read, and asks nothing", code == 0 and "16 protocols with part 1 and 16 with part 2" in s11 and "0 entries" in s11 and not starts(D) and rows_of(f"{D}/fit_second_reading.csv") == [], s11)
print(f"\n{done} checks, {len(bad)} faults" + (": " + "; ".join(bad) if bad else "")); sys.exit(bool(bad))
