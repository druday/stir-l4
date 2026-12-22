"""Replay of the Step 8 builder v8 on the training reviews, from the strand runs that v7 used (code only; no agent).

For each training review this reads runs/<pmid>/ensemble_v7/manifest.json to find the strand run and the elements
label that v7 used, and runs step8_v8.py with the given switches into runs/<pmid>/ensemble_v8_<ARM_NAME>. Nothing is
scored here; score_run.py is run separately, and it scores every folder of a review that holds a final_plan.txt.

Training reviews: the 26 reviews named in TRAIN (groups 1 to 5). For 25 of them the v7 run had finished when rules R8-1
to R8-4 were designed (22 December 2026, 19:00 UTC); 32544153, the last of group 5, was added by hand after it was
scored, and R8-5 was prompted by it. The list is fixed here and is not read from the folders: a review of a later
group that gets a run stays held out. A PMID given with --pmids that is not in the list is refused before anything of
it is opened. step8_v8.py itself has no such list; the held-out reviews are run with it directly, once, at the end.

A review whose arm folder exists is not run again. It is reported as skipped only when the folder is complete and its
manifest shows the switches, the strand and elements runs, and step8_v8.py and its modules as they are at this call;
otherwise it is reported as failed, so that one arm never holds two settings or two versions of the builder. The last
line names the hash of step8_v8.py found in the arm's manifests.

The output of each run is written to a log outside the runs folder while it runs (--log-dir; default a folder
stirl4_replay_v8/<ARM_NAME> under the system's temporary directory) and copied to
runs/<pmid>/ensemble_v8_<ARM_NAME>/replay.log when the run has finished. step8_v8.py makes its folder as its last
step, so a run that failed leaves no folder and can be repeated. Two replays of one arm cannot run at the same time.

Usage: python3 replay_v8.py ARM_NAME [--rules frozen | LIST from r81,r82,r83,r84,r85] [--floor one|ne|2ne] [--r84-limit 0.05]
                            [--evidence devval|dev] [--evidence-share 1.0] [--pmids a,b,c] [--jobs 3]
                            [--log-dir DIR] [--no-sets]
Prints one line per review as it finishes (records, development and validation records found, PubMed calls) and a
last line with the failures.
"""
import argparse, concurrent.futures as cf, fcntl, hashlib, json, os, re, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); EV = os.path.dirname(HERE)
HELD = {"41140449", "41377907", "39993397", "40929171", "42360746"}
TRAIN = ("29183961", "31585960", "32404325", "32437700", "33428616", "33591983", "34233900", "34752479", "34765951",
         "35140066", "35236664", "35697365", "36889791", "37965432", "38596615", "39378035", "39379104", "39513185",
         "39720609", "39724371", "40040862", "40053352", "40212046", "41171824", "41210387",
         "32544153")   # the 26 reviews of training groups 1 to 5 (32544153, the last of group 5, was scored after the list was first fixed)
assert len(set(TRAIN)) == 26 and not set(TRAIN) & HELD
RULES = ("r81", "r82", "r83", "r84", "r85"); FROZEN = ("r82", "r83", "r84", "r85")   # as in step8_v8.py
DEPENDS = ("run_stirl4.py", "run_strands.py", "merge_v4.py", "eutils.py")   # as in step8_v8.py
sha_of = lambda f: hashlib.sha256(open(f, "rb").read()).hexdigest()

def norm_rules(s):
    """The --rules value as step8_v8.py stores it in its manifest."""
    r = sorted({x.strip().lower() for x in s.split(",") if x.strip()})
    return list(FROZEN) if r == ["frozen"] else [] if r == ["none"] else r

def summary(root):
    try:
        r = json.load(open(f"{root}/step8_v8.json")); m = json.load(open(f"{root}/manifest.json"))
        return f"{r['records']} records, dev {r['dev']}, val {r['val']}, {m.get('pubmed_calls')} PubMed calls"
    except (OSError, ValueError, KeyError) as e:
        return f"no summary ({type(e).__name__})"

def differs(root, want):
    """What the manifest of an existing arm folder shows differently from this call ([] when nothing)."""
    try: m = json.load(open(f"{root}/manifest.json"))
    except (OSError, ValueError) as e: return [f"manifest.json unreadable ({type(e).__name__})"]
    return [f"{k}: folder {m.get(k)!r}, this call {v!r}" for k, v in want.items() if m.get(k) != v]

def one(p, a, label, logdir, sha, deps):
    root = f"{EV}/runs/{p}/{label}"
    man = json.load(open(f"{EV}/runs/{p}/ensemble_v7/manifest.json")); lf = f"{logdir}/{p}.log"
    want = {"strands": man["strands"], "elements": man["elements"], "rules": norm_rules(a.rules), "floor": a.floor, "r84_limit": a.r84_limit,
            "evidence": a.evidence, "evidence_share": a.evidence_share, "sets_allowed": not a.no_sets, "script_sha256": sha, "depends_sha256": deps}
    if os.path.exists(root):   # never run again; skipped only when it is complete and was built as this call would build it
        gone = [f for f in ("final_plan.txt", "step8_v8.json", "manifest.json") if not os.path.exists(f"{root}/{f}")]
        if gone: return p, "failed", None, f"{root} exists but has no {', '.join(gone)}; remove the folder and run again"
        bad = differs(root, want)
        if bad: return p, "failed", None, f"{root} was built differently ({'; '.join(bad)}); use another arm name or remove the folder"
        return p, "skipped", sha, "already run: " + summary(root)
    cmd = [sys.executable, f"{HERE}/step8_v8.py", p, man["strands"], man["elements"], label, f"--rules={a.rules}", f"--floor={a.floor}",
           f"--r84-limit={a.r84_limit}", f"--evidence={a.evidence}", f"--evidence-share={a.evidence_share}"] + (["--no-sets"] if a.no_sets else [])
    with open(lf, "w") as f:
        f.write(" ".join(cmd[1:]) + "\n"); f.flush()
        rc = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT, cwd=HERE).returncode
    if rc == 0 and os.path.exists(f"{root}/final_plan.txt") and os.path.exists(f"{root}/manifest.json"):
        try: shutil.copyfile(lf, f"{root}/replay.log")
        except OSError: pass   # OneDrive can time out a write; the log stays in the log folder
        got = json.load(open(f"{root}/manifest.json")).get("script_sha256")   # differs when step8_v8.py was edited during the replay
        bad = differs(root, {k: v for k, v in want.items() if k != "script_sha256"})
        if bad: return p, "failed", got, f"the run does not show the switches of this call ({'; '.join(bad)})"
        return p, "done", got, summary(root)
    last = [x for x in open(lf, errors="replace").read().splitlines() if x.strip()]
    return p, "failed", None, f"exit {rc}: {last[-1][:300] if last else 'no output'} (log {lf})"

def main():
    ap = argparse.ArgumentParser(description="Replay step8_v8.py on the training reviews (no scoring).")
    ap.add_argument("arm"); ap.add_argument("--rules", default=""); ap.add_argument("--floor", default="ne", choices=["one", "ne", "2ne"])
    ap.add_argument("--r84-limit", type=float, default=0.05); ap.add_argument("--evidence", default="devval", choices=["devval", "dev"])
    ap.add_argument("--evidence-share", type=float, default=1.0)
    ap.add_argument("--pmids", default=""); ap.add_argument("--jobs", type=int, default=3); ap.add_argument("--log-dir", default="")
    ap.add_argument("--no-sets", action="store_true")
    a = ap.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.\-]*", a.arm): sys.exit("ARM_NAME: letters, digits, '_', '.' and '-' only")
    if [r for r in norm_rules(a.rules) if r not in RULES]: sys.exit(f"unknown --rules {a.rules!r}: use frozen or none alone, or a list from {', '.join(RULES)}")
    if not 0 < a.evidence_share <= 1: sys.exit("--evidence-share must be above 0 and at most 1")
    want = list(dict.fromkeys(p.strip() for p in a.pmids.split(",") if p.strip())) or list(TRAIN)   # each review once
    bad = [p for p in want if p not in TRAIN]
    if bad: sys.exit(f"not training reviews (held out; this script does not run them): {', '.join(bad)}")
    label = f"ensemble_v8_{a.arm}"; tmp = os.path.join(tempfile.gettempdir(), "stirl4_replay_v8"); logdir = a.log_dir or os.path.join(tmp, a.arm)
    os.makedirs(logdir, exist_ok=True); os.makedirs(tmp, exist_ok=True)
    lock = open(os.path.join(tmp, f"{a.arm}.lock"), "w")
    try: fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError: sys.exit(f"another replay of arm {a.arm} is running; wait for it to finish")
    sha = sha_of(f"{HERE}/step8_v8.py"); deps = {x: sha_of(f"{HERE}/{x}") for x in DEPENDS}
    print(f"arm {label}: rules {norm_rules(a.rules) or 'none (v7)'}, floor {a.floor}, R8-4 limit {a.r84_limit}, evidence {a.evidence}"
          + (f" (share {a.evidence_share})" if a.evidence_share < 1 else "") + f"; step8_v8.py {sha[:12]}; "
          f"{len(want)} reviews, {max(1, a.jobs)} at a time; logs in {logdir}", flush=True)
    res, shas = {}, set()
    def safe(p):
        try: return one(p, a, label, logdir, sha, deps)
        except Exception as e: return p, "failed", None, f"{type(e).__name__}: {e}"
    with cf.ThreadPoolExecutor(max(1, a.jobs)) as ex:
        for fu in cf.as_completed([ex.submit(safe, p) for p in want]):
            p, state, got, note = fu.result(); res[p] = state; print(f"{p} {state}: {note}", flush=True)
            if got: shas.add(got)
    failed = sorted(p for p, s in res.items() if s == "failed")
    print(f"finished {label}: {sum(s == 'done' for s in res.values())} run, {sum(s == 'skipped' for s in res.values())} skipped, "
          f"{len(failed)} failed" + (": " + ", ".join(failed) if failed else "") + f"; step8_v8.py in the manifests: {', '.join(sorted(x[:12] for x in shas)) or 'none'}", flush=True)
    if len(shas) > 1: print(f"WARNING: {label} holds runs of {len(shas)} versions of step8_v8.py (it was edited during the replay); the arm is not usable as it is", flush=True)
    sys.exit(1 if failed or len(shas) > 1 else 0)

if __name__ == "__main__":
    main()
