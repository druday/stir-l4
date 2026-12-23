"""All arms side by side on the same reviews: the model alone (asked plainly, asked to be thorough; score_baseline.py) and strings of STIR-L4 (scores.json). No PubMed query.
Usage: python3 arms_table.py WORKCOPY... [--string LABEL=NAME]... [--detail]
A work copy is a folder with runs/<pmid>/. The comparison arms are counted without date lines (score_baseline.py takes out every one, because the tools apply the study's limit), and once as given.
Size = records divided by the records the review's own search returned (geometric mean; reviews whose own figure is unsound are left out)."""
import glob, json, math, os, sys
a = sys.argv[1:]; detail = "--detail" in a; strings = [a[i + 1].split("=", 1) for i, x in enumerate(a) if x == "--string"]
W = [x for i, x in enumerate(a) if not x.startswith("--") and (i == 0 or a[i - 1] != "--string")]; R = {}
for w in W:
    for f in sorted(glob.glob(f"{w}/runs/*/scores.json")):
        s = json.load(open(f)); p = s["review_pmid"]; d = os.path.dirname(f); rows = {}; bench = s.get("size_benchmark")
        for l, name in (("baseline_m55", "model alone, asked plainly"), ("baseline_thorough_m55", "model alone, asked to be thorough"), ("ordinary_m55_r1", "ordinary request, run 1"), ("ordinary_m55_r2", "ordinary request, run 2")):
            if not os.path.exists(f"{d}/{l}/score_baseline.json"): continue
            b = json.load(open(f"{d}/{l}/score_baseline.json")); ref = set(b["ref"]); bench = None if b["outside"] else b["benchmark"]
            if l == "baseline_m55": rows[name + ", as given"] = (len(set(b["found"]) & ref), len(ref), len(b["found"]), b["included"], b["records"])
            rows[name] = (len(set(b["found_no_dates"]) & ref), len(ref), len(b["found_no_dates"]), b["included"], b["records_no_dates"])
        for l, name in strings:
            x = s["arms"].get(l)
            if x: rows["STIR-L4, " + name] = (x["relative_recall_n"] or 0, x["relative_ref_n"] or 0, x["recall_n"], s["n_included_indexed"], x["n_retrieved"])
        if rows: R[p] = {"rows": rows, "bench": bench, "copy": os.path.basename(os.path.normpath(w))}
names = list(dict.fromkeys(n for r in R.values() for n in r["rows"]))
def table(title, ids):
    full = [n for n in names if all(n in R[p]["rows"] for p in ids)]; print(f"{title}: {len(ids)} reviews" + (f"  (not on all of them: {[n for n in names if n not in full]})" if len(full) < len(names) else ""))
    for n in full:
        z = [R[p]["rows"][n] for p in ids]; g = [x for x in z if x[1]]; sh = [x[0] / x[1] for x in g] or [0]; q = [max(1, R[p]["rows"][n][4]) / R[p]["bench"] for p in ids if R[p]["bench"] and R[p]["rows"][n][1] and R[p]["rows"][n][4] is not None]
        f, t, i, m = sum(x[0] for x in g), sum(x[1] for x in g), sum(x[2] for x in z), sum(x[3] for x in z)
        print(f"  {n:48s} relative recall {f}/{t} = {f / max(1, t):.1%}, mean {sum(sh) / len(sh):.1%}, lowest {min(sh):.0%}, under 80%: {sum(x < .8 for x in sh)} of {len(g)} | included {i}/{m} = {i / m:.1%} | size {math.exp(sum(map(math.log, q)) / len(q)) if q else 0:.2f}x, over 1.5x: {sum(x > 1.5 for x in q)} of {len(q)} | records {sum(x[4] or 0 for x in z)}")
for c in dict.fromkeys(r["copy"] for r in R.values()): table(c, [p for p in R if R[p]["copy"] == c])
if len(W) > 1: table("all", list(R))
if detail:
    for p, r in R.items(): print(p, "benchmark", r["bench"], " | ".join(f"{n.replace('model alone, asked ', '').replace('STIR-L4, ', '')}: {x[0]}/{x[1]}, {x[4]} records" for n, x in r["rows"].items()))
