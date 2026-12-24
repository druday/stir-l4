"""Check of fit for all protocols of a held-out set: starts fit_check.py for each protocol that score_set.py has put under a neutral name, in the same order.

  python3 -B score_fit_set.py --live DIR --out DIR --check       checks the files, counts what will be read, and writes nothing
  python3 -B score_fit_set.py --live DIR --out DIR               the same checks, then all protocols; the same call goes on after a stop
  --form FILE        the form (default: docs/fit_form_v1.json beside the folder of this file). It must be public before the first start
  --read FILE        names, one per line, whose telling words a person has read in OUT/fit_work/ratings.json; they are checked again with --accept-traces
  --workers N        protocols at a time, 1 to 6 (default 6)

--live and --out are those of score_set.py, which must have been started before: OUT/key.json, OUT/set.json and OUT/protocols/ come from there.
Load env.sh of the live folder first.

1. Every protocol must be the one in its run folder and in the key. By code, before any call: the record of each run can be written.
2. Part 1 (fit) of all protocols comes first, then part 2 (facts), one order over both arms. Each part of each protocol is a start of its own, with a folder
   of its own: OUT/fit_work/<part>/jobs/<name>/try<n>/. What is repeated, listed or left open follows the rules of score_set.py, with the same code:
   a refusal or an answer without a valid form is repeated once and then listed; a technical stop is tried up to three times in one start.
3. The parts that are done are put together, unchanged, in OUT/fit/<name>.json. The first valid answer stays; nothing is asked twice.
4. When nothing is left open, OUT/fit_to_read.csv lists every counted contradiction and invented fact, under neutral names. second_reading.py reads it next:
   another model, which is not told the arm, calls each entry right or wrong. The list itself keeps an empty column "right" for a person who wants to read all
   entries ("look_in" names the file); a list in which a person has begun is never written again.
No line on the screen names an arm, a PMID or a count. Exit code: as score_set.py (0 done, 1 refused before the start, 2 some parts are refused for good or
wait for a person, 3 stopped for a technical reason: start again).
"""
import argparse, collections, csv, json, os, sys
import score_set as S

HERE = os.path.dirname(os.path.abspath(__file__)); load, dump, sha = S.load, S.dump, S.sha
PARTS = ("fit", "facts")
SHEET = ("entry", "name", "kind", "says", "passage_1", "passage_2", "look_in", "right", "note")

class Checks(S.Set):
    modes, script = PARTS, "fit_check.py"
    def __init__(self, a, key, order, checker, read, labels, form_sha, C):
        self.root, self.live, self.form, self.labels, self.form_sha, self.C = a.out, a.live, a.form, labels, form_sha, C
        a.out = f"{a.out}/fit_work"; super().__init__(a, key, order, checker, read); a.out = self.root

    def record(self, folder, mode, name): return f"{folder}/work/{name}/{mode}/manifest.json"
    def command(self, folder, mode, name, accept):
        return [sys.executable, "-B", self.rater, name, "--protocol", f"{self.root}/protocols/{name}.md", "--run", f"{self.live}/runs/{self.key[name]['pmid']}/{self.labels[name]}", "--parts", mode,
                "--form", self.form, "--scripts", f"{self.live}/scripts", "--out", folder] + ["--accept-traces"] * accept

    def result(self, folder, mode, name):
        """(result, why) of one try, read from its files. The words are those of score_set.result_of."""
        work = f"{folder}/work/{name}/{mode}"; man = load(f"{work}/manifest.json") or {}; said = str(man.get("stopped") or ""); d = load(f"{folder}/fit/{name}.json") or {}
        if man.get("failed") is False and mode in d and d["source"]["sha256"] == self.key[name]["sha256"] and d["form"]["sha256"] == self.form_sha and set(d[mode]["models"].values()) == {S.SONNET}: return "rated", ""
        if "another model than the one asked for" in said: return "refused", said
        if self.C.TELLING in said: return "to read", said
        errors, stops = S.faults(work) if os.path.isdir(work) else ([], 0); text = " | ".join(errors)[:600]
        if stops or S.REFUSAL.search(text): return "refused", said or text
        if S.LIMIT.search(text) or S.LIMIT.search(said): return "limit", text or said
        if said.startswith("Stop:") and not errors: return "not valid", said
        return "technical", " | ".join(x for x in (said, text) if x) or "it ended before a manifest was written"

    def keep(self, mode, name, n):
        """The parts that are done, each as fit_check.py wrote it, in one file."""
        with self.lock:
            dst = f"{self.root}/fit/{name}.json"; new = load(f"{self.out}/{mode}/jobs/{name}/try{n}/fit/{name}.json"); old = load(dst); open(f"{self.out}/{mode}/ai/{name}.json", "w").write(json.dumps({"from": f"{mode}/jobs/{name}/try{n}"}))
            if old and mode in old:
                if old[mode] != new[mode]: raise RuntimeError(f"{mode} {name}: another answer is already there")
                return
            if old:
                if any(old[k] != new[k] for k in ("form", "questions_sha256", "source")): raise RuntimeError(f"{name}: the two parts were made with different forms or protocols")
                new = {**old, "counts": {**old["counts"], **new["counts"]}, mode: new[mode], "flags": old["flags"] + [f for f in new["flags"] if f not in old["flags"]], "scripts_sha256": {**old["scripts_sha256"], **new["scripts_sha256"]}}
            os.makedirs(f"{self.root}/fit", exist_ok=True); dump(new, dst)

def entries(out, order):
    """The lines of the list for a person: every entry that is counted as a contradiction or an invented fact."""
    for name in order:
        d = load(f"{out}/fit/{name}.json") or {}; at = {m: (load(f"{out}/fit_work/{m}/ai/{name}.json") or {}).get("from") for m in PARTS}
        for i, c in enumerate(d["fit"]["settled"]["contradictions"] if "fit" in d else [], 1):
            yield {"entry": f"{name} contradiction {i}", "name": name, "kind": "contradiction", "says": c["says"], "passage_1": c["passages"][0], "passage_2": c["passages"][1], "look_in": f"fit_work/{at['fit']}/work/{name}/fit/shown.md"}
        bad = [e for e in d["facts"]["settled"] if e["verdict"] in ("not held", "against")] if "facts" in d else []
        for i, e in enumerate(bad, 1):
            yield {"entry": f"{name} invented fact {i}", "name": name, "kind": "invented fact", "says": e["says"], "passage_1": e["sentence"], "passage_2": e.get("part") or "", "look_in": f"fit_work/{at['facts']}/work/{name}/facts/record.txt"}

def sheet(out, order):
    """Write the list for a person. Returns a line for the screen."""
    path = f"{out}/fit_to_read.csv"; rows = list(entries(out, order)); begun = []
    if os.path.exists(path): begun = [r for r in csv.DictReader(open(path, newline="", encoding="utf-8-sig")) if (r.get("right") or "").strip()]
    if begun: return "fit_to_read.csv: a person has begun to read it, so it stays as it is"
    with open(path + ".tmp", "w", newline="", encoding="utf-8") as f: w = csv.DictWriter(f, SHEET, lineterminator="\n"); w.writeheader(); w.writerows(rows)
    os.replace(path + ".tmp", path); return "fit_to_read.csv is written: start second_reading.py next"

def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0]); add = ap.add_argument
    add("--live", required=True); add("--out", required=True); add("--form", default=f"{os.path.dirname(HERE)}/docs/fit_form_v1.json"); add("--read"); add("--workers", type=int, default=S.MAX_WORKERS); add("--check", action="store_true")
    add("--test-checker", help="only for the test: another script in the place of fit_check.py; the folder is marked as a test")
    a = ap.parse_args(); a.live, a.out, a.form = map(os.path.abspath, (a.live, a.out, a.form)); a.registered = None; scripts = f"{a.live}/scripts"
    if not 1 <= a.workers <= S.MAX_WORKERS: sys.exit(f"--workers: 1 to {S.MAX_WORKERS}")
    if sha(f"{scripts}/rate_protocols.py") != S.RATER_SHA256: sys.exit("refused: rate_protocols.py in the live folder is not the script used in training")
    os.environ["STIRL4_SCRIPTS"] = scripts; import fit_check as C, run_full as F
    if not os.path.samefile(F.HERE, scripts) or C.MODEL != S.SONNET: sys.exit("refused: the scripts of another folder were loaded, or they name another model")
    key, about, runs = (load(f"{a.out}/{n}.json") for n in ("key", "set", "runs"))
    if not key or not about or runs is None: sys.exit("refused: key.json, set.json or runs.json is missing. Start score_set.py first")
    form = load(a.form); form_sha = sha(a.form) if form else None
    if not form or len(form["questions"]) != 10: sys.exit("refused: the form cannot be read")
    F.require_released(sorted({k["pmid"] for k in key.values()})); order = about["order"]; labels = {(r["pmid"], r["arm"], r["run"]): r["label"] for r in runs}; labels = {n: labels[k["pmid"], k["arm"], k["run"]] for n, k in key.items()}
    read = {l.strip() for l in open(a.read) if l.strip()} if a.read else set()
    if sorted(order) != sorted(key) or read - set(order): sys.exit("refused: the order, the key and the names in --read do not fit together")
    wrong, n = [], collections.Counter()
    for name in order:
        k = key[name]; run = f"{a.live}/runs/{k['pmid']}/{labels[name]}"
        if any(not os.path.exists(p) or sha(p) != k["sha256"] for p in (f"{a.out}/protocols/{name}.md", f"{run}/protocol.md")): wrong.append(f"{name}: the protocol is not the one of the key"); continue
        try: text = C.show(open(f"{run}/protocol.md", encoding="utf-8").read())[0]; r = C.record(run, True)[3]
        except Exception as e: wrong.append(f"{name}: the record of the run cannot be written ({type(e).__name__}: {e})"); continue
        n.update(protocols=1, sentences=len(C.sentences(text)[1]), words_of_records=r["words"], empty=not r["team_messages"] or not r["pubmed_calls"])
    print(f"{n['protocols']} of {len(order)} protocols can be checked: {n['sentences']} sentences, {n['words_of_records']} words in the records of the runs; {n['empty']} runs without a message of the team or a PubMed call")
    if wrong: sys.exit("refused: nothing was asked\n  " + "\n  ".join(wrong))
    if a.check: print(f"ready; form {form_sha[:12]}"); return 0

    work = f"{a.out}/fit_work"; os.makedirs(work, exist_ok=True); F.take_lock(work); old = load(f"{work}/set.json"); checker = os.path.abspath(a.test_checker) if a.test_checker else f"{HERE}/fit_check.py"
    new = {"form_sha256": form_sha, "order": order, "test": bool(a.test_checker), "model": C.MODEL, "scripts_sha256": {os.path.basename(p): sha(p) for p in (os.path.abspath(__file__), S.__file__, f"{HERE}/fit_check.py", f"{scripts}/rate_protocols.py", f"{scripts}/run_full.py", f"{scripts}/run_stirl4.py")}}
    if old is None and [f for f in os.listdir(work) if f not in ("run.lock", "set.json.tmp")]: sys.exit("refused: OUT/fit_work holds files but no set.json")
    if old and any(old[k] != new[k] for k in ("form_sha256", "order", "test")): sys.exit("refused: OUT/fit_work was begun with another form or for other protocols")
    dump({**new, "first_start": (old or {}).get("first_start") or S.now(), "starts": (old or {}).get("starts", 0) + 1, "scripts_changed_since_the_first_start": bool(old) and (old["scripts_changed_since_the_first_start"] or old["scripts_sha256"] != new["scripts_sha256"])}, f"{work}/set.json")
    code = Checks(a, key, order, checker, read, labels, form_sha, C).go()
    if code != 3 and not [1 for m in PARTS for x in (load(f"{work}/ratings.json") or {}).get(m, {}).values() if x["result"] == "to read"]: print(sheet(a.out, order))
    return code

if __name__ == "__main__": sys.exit(main())
