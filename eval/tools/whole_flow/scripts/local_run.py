"""Run on the local disk, keep the results in the evaluation folder.

On 22 December 2026 four trial runs stopped because reads and writes in the OneDrive folder timed out while it was
syncing (errno 60; exit code 120 when a log could not be flushed). Live runs therefore work in a copy on the local disk.

  python3 local_run.py prepare WORK --version eval-c8 PMID ...   copy scripts, docs, the version clone and the inputs of
                                                                these reviews to WORK (WORK must lie outside the project)
  python3 local_run.py collect WORK PMID ...                    copy new and changed files of runs/<pmid> and
                                                                calibration/ back, check every copy by sha256
Nothing is deleted. collect never replaces a file here that changed after prepare; it lists it and exits with 1.
Set for the runs: STIRL4_PROJECT_EV (this folder, for the memory and project checks of run_full.py) and
STIRL4_NCBI_KEYFILE (the key file is read where it is and is not copied); 'prepare' writes both to WORK/env.sh.
"""
import argparse, hashlib, json, os, shutil, subprocess, sys, time
EV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TIMEOUTS = (60, 35, 11)

def patient(f, *a):
    """Repeat a file operation that the synced folder let time out."""
    for i in range(8):
        try: return f(*a)
        except OSError as e:
            if e.errno not in TIMEOUTS or i == 7: raise
            time.sleep(5 * (i + 1))

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()

def copy(a, b):
    os.makedirs(os.path.dirname(b), exist_ok=True); shutil.copyfile(a, b)
    if sha(a) != sha(b): raise RuntimeError(f"copy differs: {b}")

def files(root):
    for d, _, names in os.walk(root):
        for n in names:
            p = os.path.join(d, n)
            if not os.path.islink(p): yield os.path.relpath(p, root)

def prepare(work, version, pmids):
    if os.path.commonpath([os.path.realpath(work), os.path.realpath(os.path.dirname(os.path.dirname(EV)))]) == os.path.realpath(os.path.dirname(os.path.dirname(EV))):
        sys.exit("WORK must lie outside the project folder")
    if os.path.exists(work): sys.exit(f"{work} exists; choose a new folder")
    base = {}
    todo = [f"scripts/{n}" for n in sorted(os.listdir(f"{EV}/scripts")) if n.endswith((".py", ".sh", ".json"))]
    todo += [f"docs/{n}" for n in files(f"{EV}/docs")] + ["data/frame/frame.csv"]
    for p in pmids:
        todo += [f"data/extraction/{p}/{n}" for n in files(f"{EV}/data/extraction/{p}")]
        todo += [f"runs/{p}/{n}" for n in sorted(os.listdir(f"{EV}/runs/{p}")) if os.path.isfile(f"{EV}/runs/{p}/{n}")]
        os.makedirs(f"{work}/runs/{p}")
    for rel in todo: patient(copy, f"{EV}/{rel}", f"{work}/{rel}"); base[rel] = sha(f"{work}/{rel}")
    v = f"{work}/stirl4_versions/{version}"; os.makedirs(os.path.dirname(v))
    subprocess.run(["git", "clone", "--quiet", "--no-hardlinks", f"{EV}/stirl4_versions/{version}", v], check=True)
    head = lambda d: subprocess.run(["git", "-C", d, "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    if head(v) != head(f"{EV}/stirl4_versions/{version}"): sys.exit("the version clone has another commit")
    json.dump({"prepared": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "from": EV, "version": version, "commit": head(v), "pmids": pmids,
               "sha256": base}, open(f"{work}/local_run.json", "w"), indent=1)
    key = os.path.abspath(f"{EV}/../../BIOS/.env")
    with open(f"{work}/env.sh", "w") as f:
        f.write(f"export STIRL4_PROJECT_EV='{EV}'\nexport STIRL4_NCBI_KEYFILE='{key}'\n")
    print(f"prepared {work}: {len(todo)} files, version {version} at {head(v)[:7]}")

def collect(work, pmids):
    base = json.load(open(f"{work}/local_run.json"))["sha256"]; done, kept, same = [], [], 0
    roots = [f"runs/{p}" for p in pmids] + (["calibration"] if os.path.isdir(f"{work}/calibration") else [])
    for root in roots:
        for n in sorted(files(f"{work}/{root}")):
            rel = f"{root}/{n}"; a, b = f"{work}/{rel}", f"{EV}/{rel}"; h = sha(a)
            if os.path.exists(b):
                old = patient(sha, b)
                if old == h: same += 1; continue
                if old != base.get(rel): kept.append(rel); continue
            patient(copy, a, b); done.append(rel)
    print(f"copied back {len(done)} files, {same} already the same")
    for k in kept: print("NOT replaced, it changed here after prepare:", k)
    return 1 if kept else 0

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("what", choices=("prepare", "collect")); ap.add_argument("work"); ap.add_argument("pmids", nargs="+")
    ap.add_argument("--version"); a = ap.parse_args(); a.work = os.path.abspath(a.work)
    if a.what == "prepare":
        if not a.version: sys.exit("--version is needed")
        prepare(a.work, a.version, a.pmids)
    else: sys.exit(collect(a.work, a.pmids))
