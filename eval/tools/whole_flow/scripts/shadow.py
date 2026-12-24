"""Comparison strings of a batch, built from the same readers as the string that was used (no model call). Only the builder's last step is repeated
with a switch off, in a copy, so the runs stay as they are. The strings are scored in the same way as the run's own string.
Usage: python3 shadow.py run WORKCOPY LABEL PMID...  |  python3 shadow.py table WORKCOPY LABEL PMID...
LABEL is a run folder that holds builder_root: the builder fed with the protocol summary, or a whole conversation (its string B).
Strings: used = as built; no_limit = as built, without its last line on reviews; no_near = without the rule that keeps terms whose
own records resemble the test records; no_sure = without the rule that a limit needs enough test records to show that it loses under
one in ten (each of the last two only when the run used that rule); v9 = version 9, that is without the two rules of version 10 on how the
search is written (only for a string built by version 10); v8 = version 8 (all switches off, with the error correction);
no_protect = without the rule on protected terms (--protect-share of step8_v11.py; only when the run used that rule). A string of version 10
or 11 is rebuilt by step8_v11.py, which without --protect-share is version 10; no_near and no_sure keep the rule on protected terms when the run used it.
no_cit_all and no_shared = without one of the two rules of eval-c19 (--cit-all, --shared; only when the run used them). no_near keeps both; no_sure and
no_protect are built without them, because step8_v11.py takes the two switches only with --limit-sure and --protect-share."""
import contextlib, glob, importlib, io, json, math, os, re, shutil, subprocess, sys
mode, W, LABEL, pmids = sys.argv[1], os.path.abspath(sys.argv[2]), sys.argv[3], sys.argv[4:]
OUT = f"{W}/shadow_{LABEL}"; os.makedirs(OUT, exist_ok=True)
LIMIT = re.compile(r"\s*NOT\s+(?:\(\s*review\[pt:noexp\]\s*\)|review\[pt:noexp\])\s*$", re.I)

def one(p):
    sys.path.insert(0, f"{W}/scripts"); import run_stirl4 as R, run_strands as S
    src = f"{W}/runs/{p}/{LABEL}/builder_root"; root = f"{OUT}/{p}"
    if not os.path.exists(root): shutil.copytree(src, root)
    R.EV = root; run = f"{root}/runs/{p}"; st = [os.path.basename(d) for d in glob.glob(f"{run}/strands*") if os.path.exists(f"{d}/merge_v4_diag.json")]; el = [os.path.basename(d) for d in glob.glob(f"{run}/optional*")]
    assert len(st) == len(el) == 1, (st, el)
    V = "v10" if os.path.exists(f"{run}/ensemble_v10/step8_v10.json") else "v9"; X = importlib.import_module("step8_v11" if V == "v10" else f"step8_{V}")   # the builder that made the string; step8_v11.py writes step8_v10.json and is version 10 without --protect-share
    used = json.load(open(f"{run}/ensemble_{V}/step8_{V}.json")); cap = json.load(open(f"{run}/ensemble_{V}/manifest.json"))["pubmed_cap"].replace("-", "/")
    strings = {"used": used["string"], "no_limit": LIMIT.sub("", used["string"])}
    v9 = used["v9"]; docs = ["--no-reviews", "--documents", "documents_v9"] if v9["no_reviews"] else []; r92, r93 = v9.get("r92_near_terms_kept"), v9.get("r93_limits")
    near = ["--near", str(r92["share"])] + (["--near-limit", str(r92["limit"])] if r92["limit"] else []) if r92 else []; sure = ["--limit-sure", str(r93["largest_loss"])] if r93 else []
    v10 = used.get("v10") or {}; text = (["--spelling"] if v10.get("spelling") else []) + (["--covered"] if v10.get("covered") else [])
    ps = ["--protect-share", str(used["v11"]["protect_share"])] if used.get("v11") else []   # the rule on protected terms, when the string was built with it
    c19 = (["--cit-all"] if (used.get("v11") or {}).get("cit_all") else []) + (["--shared"] if isinstance(used.get("v11_shared"), dict) else [])   # the two rules of eval-c19, when the string was built with them; step8_v11.py takes them only with --limit-sure and --protect-share, so no_sure and no_protect are built without them
    for arm, sw in ([("no_near", docs + sure + text + ps + c19)] if near else []) + ([("no_sure", docs + near + text + ps)] if sure else []) + ([("no_protect", docs + near + sure + text)] if ps else []) + [(f"no_{x[2:].replace('-', '_')}", docs + near + sure + text + ps + [y for y in c19 if y != x]) for x in c19] + ([("v9", docs + near + sure)] if text else []) + [("v8", [])]:
        if not os.path.exists(f"{run}/x_{arm}/step8_{V}.json"):
            sys.argv = [f"{X.__name__}.py", p, st[0], el[0], f"x_{arm}", "--rules", "frozen", "--fix-errors"] + sw; buf = io.StringIO()
            with contextlib.redirect_stdout(buf): X.main()
        strings[arm] = json.load(open(f"{run}/x_{arm}/step8_{V}.json"))["string"]
    inc = sorted({r["pmid"] for r in json.load(open(f"{W}/data/extraction/{p}/pubmed_matches.json"))["reports"] if r.get("pmid")})
    man = json.load(open(f"{W}/runs/{p}/{LABEL}/manifest.json")); hide = set(man.get("blocked_pmids") or [p]); pm = S.PM(cap, hide)
    res = {a: {"string": q, "n": pm.count(q), "found": sorted(pm.hits(q, inc))} for a, q in strings.items()}
    assert res["used"]["n"] == used["records"], ("the string used gives another number now", res["used"]["n"], used["records"])
    json.dump({"pmid": p, "cap": cap, "limit_applied": strings["used"] != strings["no_limit"], "strings": res}, open(f"{OUT}/{p}.json", "w"), indent=1); print(p, {a: (r["n"], len(r["found"])) for a, r in res.items()}, flush=True)

if mode == "one": one(pmids[0])
elif mode == "run":
    ps = [subprocess.Popen([sys.executable, __file__, "one", W, LABEL, p], stdout=open(f"{OUT}/{p}.log", "w"), stderr=subprocess.STDOUT) for p in pmids]
    for p, x in zip(pmids, ps): x.wait(); print(p, "exit", x.returncode, open(f"{OUT}/{p}.log").read().strip()[-300:], flush=True)
if mode in ("run", "table"):
    D = {p: json.load(open(f"{OUT}/{p}.json")) for p in pmids if os.path.exists(f"{OUT}/{p}.json")}; ref, bench = {}, {}
    for p in D:
        s = json.load(open(f"{W}/runs/{p}/scores.json")); ex = s["arms"].get("executed") or {}; inc = {r["pmid"] for r in json.load(open(f"{W}/data/extraction/{p}/pubmed_matches.json"))["reports"] if r.get("pmid")}
        ref[p] = inc - set(ex["missed"]) if "missed" in ex and ex.get("label") != "not reproducible" else set()
        exf = f"{W}/runs/{p}/executed_pubmed.json"; out = os.path.exists(exf) and json.load(open(exf)).get("size_outside_target"); bench[p] = None if out else s.get("size_benchmark")
    ARMS = [a for a in ("used", "no_limit", "no_near", "no_sure", "no_protect", "no_cit_all", "no_shared", "v9", "v8") if all(a in d["strings"] for d in D.values())]
    print(f"{'review':10s} {'ref':>4s} " + " ".join(f"{a:>20s}" for a in ARMS))
    for p, d in D.items(): print(f"{p:10s} {len(ref[p]):4d} " + " ".join(f"{len(set(d['strings'][a]['found']) & ref[p]):4d} {d['strings'][a]['n']:7d} " + (f"{d['strings'][a]['n'] / bench[p]:5.2f}x " if bench[p] else "   -    ") for a in ARMS))
    for a in ARMS:
        g = [p for p in D if ref[p]]; f = sum(len(set(D[p]["strings"][a]["found"]) & ref[p]) for p in g); n = sum(len(ref[p]) for p in g); q = [D[p]["strings"][a]["n"] / bench[p] for p in D if bench[p]]
        print(f"{a:10s} found {f}/{n}" + (f" = {f / n:.1%}, lowest {min(len(set(D[p]['strings'][a]['found']) & ref[p]) / len(ref[p]) for p in g):.0%}" if n else "") + (f" | size typical {math.exp(sum(map(math.log, q)) / len(q)):.2f}x, above 1.5x: {sum(x > 1.5 for x in q)} of {len(q)}" if q else ""))
