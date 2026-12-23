"""All arms side by side on the same reviews: the model alone (an ordinary request, asked to be thorough, asked plainly; score_baseline.py) and strings of STIR-L4 (scores.json). No PubMed query.
Usage: python3 arms_table.py WORKCOPY... [--set training] [--string LABEL=NAME]... [--detail]
A work copy is a folder with runs/<pmid>/ and docs/. Only the reviews of the set that docs/run_release.json releases are opened; the set is training unless --set names another. Every arm is counted without date lines (score_baseline.py takes out every one, because the tools apply the study's limit), and the plain request once as given.
A string of STIR-L4 without a score_baseline.json is counted as it is; analysis/make_table.py refuses one with a date line.
A run that failed counts as nothing found, even if its files hold a search, and has no records and no size. Runs that failed only because no whole protocol came
(protocol_missing) are named at the end, for both arms, with the note whether they hold a search; the count does not change. Two runs of the ordinary request are also shown as their mean (records: geometric mean).
Size = records divided by the records the review's own search returned (geometric mean; reviews whose own figure is unsound are left out). The target is up to 2x.
This is a quick look. The figures of the study come from analysis/make_table.py and analyse.py."""
import csv, json, math, os, sys
a = sys.argv[1:]; detail = "--detail" in a; strings = [a[i + 1].split("=", 1) for i, x in enumerate(a) if x == "--string"]
NOPROT = []; W = [x for i, x in enumerate(a) if not x.startswith("--") and (i == 0 or a[i - 1] not in ("--string", "--set"))]; R = {}
SET = a[a.index("--set") + 1].lower() if "--set" in a else "training"
ALONE = (("ordinary_m55_r1", "ordinary request, run 1"), ("ordinary_m55_r2", "ordinary request, run 2"), ("baseline_thorough_m55", "model alone, asked to be thorough"), ("baseline_m55", "model alone, asked plainly"))
def read(path): return json.load(open(path)) if os.path.exists(path) else None
def mean(x, y):   # the two runs of a review; a failed one has no records
    r = [max(1, z[4]) for z in (x, y) if z[4] is not None]; return ((x[0] + y[0]) / 2, x[1], (x[2] + y[2]) / 2, x[3], math.prod(r) ** (1 / len(r)) if r else None)
def released(w):   # the reviews that may be opened
    members = {r["pmid"] for r in csv.DictReader(open(f"{w}/docs/set_description_reviews.csv", newline="", encoding="utf-8-sig")) if r["set"].strip().lower() == SET}
    return sorted(members & {r["pmid"] for b in read(f"{w}/docs/run_release.json")["batches"] for r in b["reviews"]})
for w in W:
    for f in (x for x in (f"{w}/runs/{p}/scores.json" for p in released(w)) if os.path.exists(x)):
        s = json.load(open(f)); p = s["review_pmid"]; d = os.path.dirname(f); rows = {}; own = s["arms"].get("executed") or {}; inc = s["n_included_indexed"]
        ref_n = own.get("recall_n") or 0 if own.get("label") != "not reproducible" else 0
        outside = (read(f"{d}/executed_pubmed.json") or {}).get("size_outside_target") or "recall_n" not in own or own.get("label") == "not reproducible"
        def count(b, k):   # k: "" as given, "_no_dates" without date lines
            return (0, len(b["ref"]), 0, b["included"], None) if b.get("failed") else (len(set(b["found" + k]) & set(b["ref"])), len(b["ref"]), len(b["found" + k]), b["included"], b["records" + k])
        for l in [x[0] for x in ALONE] + [x[0] for x in strings]:
            if (read(f"{d}/{l}/manifest.json") or {}).get("failure_state") == "protocol_missing": NOPROT.append(f"{p} {l} ({'holds a search' if os.path.exists(f'{d}/{l}/final_plan.txt') else 'no search'})")
        for l, name in ALONE:
            b = read(f"{d}/{l}/score_baseline.json")
            if not b: continue
            outside = outside or b["outside"]
            if l == "baseline_m55": rows[name + ", as given"] = count(b, "")
            rows[name] = count(b, "_no_dates")
        one, two = (rows.get(ALONE[i][1]) for i in (0, 1))
        if one and two: rows["ordinary request, mean of two runs"] = mean(one, two)
        for l, name in strings:
            x, b, m = s["arms"].get(l), read(f"{d}/{l}/score_baseline.json"), read(f"{d}/{l}/manifest.json") or {}
            if m.get("failed"): rows["STIR-L4, " + name] = (0, ref_n, 0, inc, None)
            elif b: rows["STIR-L4, " + name] = count(b, "_no_dates")
            elif x and "n_retrieved" in x: rows["STIR-L4, " + name] = (x.get("relative_recall_n") or 0, x.get("relative_ref_n") or 0, x["recall_n"], inc, x["n_retrieved"])
        if rows: R[p] = {"rows": rows, "bench": None if outside else s.get("size_benchmark"), "copy": os.path.basename(os.path.normpath(w))}
names = list(dict.fromkeys(n for r in R.values() for n in r["rows"]))
def table(title, ids):
    full = [n for n in names if all(n in R[p]["rows"] for p in ids)]; print(f"{title}: {len(ids)} reviews" + (f"  (not on all of them: {[n for n in names if n not in full]})" if len(full) < len(names) else ""))
    for n in full:
        z = [R[p]["rows"][n] for p in ids]; g = [x for x in z if x[1]]; sh = [x[0] / x[1] for x in g] or [0]; q = [max(1, R[p]["rows"][n][4]) / R[p]["bench"] for p in ids if R[p]["bench"] and R[p]["rows"][n][4] is not None]
        f, t, i, m = sum(x[0] for x in g), sum(x[1] for x in g), sum(x[2] for x in z), sum(x[3] for x in z); over = lambda k: sum(x > k + 1e-9 for x in q)
        print(f"  {n:48s} relative recall {f:g}/{t} = {f / max(1, t):.1%}, mean {sum(sh) / len(sh):.1%}, lowest {min(sh):.0%}, under 80%: {sum(x < .8 for x in sh)} of {len(g)} | included {i:g}/{m} = {i / m:.1%} | size {math.exp(sum(map(math.log, q)) / len(q)) if q else 0:.2f}x, over 2x: {over(2)} of {len(q)}, over 1.5x: {over(1.5)} of {len(q)} | records {sum(x[4] or 0 for x in z):.0f} | failed {sum(x[4] is None for x in z)}")
for c in dict.fromkeys(r["copy"] for r in R.values()): table(c, [p for p in R if R[p]["copy"] == c])
if len(W) > 1: table("all", list(R))
if NOPROT: print(f"no whole protocol, counted above as nothing found: {len(NOPROT)} runs: " + "; ".join(NOPROT))
if detail:
    for p, r in R.items(): print(p, "benchmark", r["bench"], " | ".join(f"{n.replace('model alone, asked ', '').replace('STIR-L4, ', '')}: {x[0]:g}/{x[1]}, {'no' if x[4] is None else round(x[4])} records" for n, x in r["rows"].items()))
