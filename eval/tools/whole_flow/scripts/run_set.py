"""Run a held-out set of reviews: both arms, two runs each, several at a time, on the frozen version. It starts runs and reads only how they ended.

  python3 run_set.py --use validation --version eval-c20 [--runs 1 2] [--at-a-time 8] [--gap 20] [PMID ...]

Arms: C = STIR-L4 to the protocol (run_full.py, label full_<version>_r1, _r2), O = the plain request (run_ordinary.py, label plain_m55_r1, _r2). Order: first runs of
every review in both arms, then second runs. Each run goes through batch.sh, so the companion papers and the leak check are handled as in training.
A technical stop (exit 3, or exit 1 or 2 with failure_state agent_error or no manifest) is started again, up to three times; the stopped run is moved to
runs_stopped/<pmid>/<label>_try<N> and stays there. When a run stops within five minutes, the next try waits ten minutes. Any other failed run is left as it is, for a person.
Writes set_log.jsonl (one line per try) and prints one line per try. A run whose folder exists and has ended is not run again. No protocol text is printed or read.
"""
import argparse, concurrent.futures as cf, json, os, shutil, subprocess, sys, threading, time
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); LOCK = threading.Lock(); LAST = [0.0]; TRIES = 4
now = lambda: time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
def state(p, label):
    f = f"{W}/runs/{p}/{label}/manifest.json"
    try: m = json.load(open(f))
    except (OSError, ValueError): return None
    return {k: m.get(k) for k in ("stopped", "failed", "failure_state", "flags", "protocol_certified", "models")}
def say(x):
    with LOCK:
        open(f"{W}/set_log.jsonl", "a").write(json.dumps(x) + "\n"); print(json.dumps(x)[:420], flush=True)
def one(job, version, gap):
    p, arm, label = job; s = state(p, label)
    if s and s["stopped"] and s["stopped"] != "in progress" and s["failure_state"] != "agent_error": say({"t": now(), "pmid": p, "label": label, "skipped": "has ended before"}); return
    for n in range(1, TRIES + 1):
        d = f"{W}/runs/{p}/{label}"
        if os.path.isdir(d):
            to = f"{W}/runs_stopped/{p}/{label}_try{n - 1}_{int(time.time())}"; os.makedirs(os.path.dirname(to), exist_ok=True); shutil.move(d, to)
        with LOCK:
            wait = LAST[0] + gap - time.time(); LAST[0] = max(time.time(), LAST[0] + gap)
        if wait > 0: time.sleep(wait)
        a = time.time(); r = subprocess.run(["bash", f"{W}/scripts/batch.sh", arm, W, version, label, p], capture_output=True, text=True); mins = (time.time() - a) / 60
        line = (r.stdout.strip().split("\n") or [""])[-1]; code = line.split(": exit ")[1].split()[0] if ": exit " in line else "?"; s = state(p, label)
        technical = code == "3" or s is None or s["failure_state"] == "agent_error" or s["stopped"] in (None, "in progress")
        say({"t": now(), "pmid": p, "label": label, "try": n, "exit": code, "minutes": round(mins, 1), "technical_stop": technical, **(s or {}), "leak_check": line.split("| leak check:")[1].strip()[:200] if "| leak check:" in line else None})
        if not technical: return
        if mins < 5 and n < TRIES: time.sleep(600)
    say({"t": now(), "pmid": p, "label": label, "given_up": True})
if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("pmids", nargs="*"); ap.add_argument("--use", required=True); ap.add_argument("--version", required=True); ap.add_argument("--runs", type=int, nargs="+", default=[1, 2])
    ap.add_argument("--at-a-time", type=int, default=8); ap.add_argument("--gap", type=float, default=20); ap.add_argument("--list", action="store_true"); a = ap.parse_args()
    rel = [x["pmid"] for b in json.load(open(f"{W}/docs/run_release.json"))["batches"] if b["use"] == a.use for x in b["reviews"]]
    bad = [p for p in a.pmids if p not in rel]
    if not rel or bad: sys.exit(f"refused: not released for {a.use}: {bad or 'no review'}")
    jobs = [(p, arm, lab) for r in a.runs for p in (a.pmids or rel) for arm, lab in (("C", f"full_{a.version}_r{r}"), ("O", f"plain_m55_r{r}"))]
    print(len(jobs), "runs", flush=True)
    if a.list: [print(*j) for j in jobs]; sys.exit()
    with cf.ThreadPoolExecutor(a.at_a_time) as ex: list(ex.map(lambda j: one(j, a.version, a.gap), jobs))
    print("all ended", now(), flush=True)
