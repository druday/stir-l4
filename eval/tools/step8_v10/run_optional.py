"""Optional narrowing, tested on evidence (concept-strand ensemble, step after the merge).

The frame fixes the concepts every eligible study must be about. Whether to AND a further element that the protocol
names (an outcome or measure block, an extra population or setting, a study-design filter, a humans-only limit) is
the decision that sets the size of a search. Here one judge agent proposes such elements, each quoted from the
protocol, and code decides: an element is added only if, ANDed onto the current string, it removes at least
MIN_CUT of the records and loses at most MAX_LOSS of the development records the string finds. Elements are tried
best cut first and re-measured on the combined string. The validation records play no part and are reported.

Usage: python3 run_optional.py PMID RUN_LABEL BASE_JSON [--label optional_v1]
  BASE_JSON: a file in runs/PMID/RUN_LABEL holding {"string": ...} (e.g. prune_core.json)
"""
import argparse, datetime, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_stirl4 as R, run_strands as S

MIN_CUT, MAX_LOSS = 0.30, 0.05
HUMANS = "NOT (animals[mh] NOT humans[mh])"

OPT_SYS = """You are an information specialist checking one decision in a search strategy for a systematic review.
The concepts below are fixed and their blocks are already built. Your task: list the OPTIONAL narrowing elements that
the protocol summary itself names, so that code can test, on the records, whether ANDing each one keeps the eligible
studies while removing irrelevant records.

Kinds of element (propose only those the protocol supports, at most four):
- outcome: the protocol names the outcomes, responses or measures the review is about. Build ONE broad OR block of
  that outcome family: its MeSH headings and the text words authors use, including the named measures.
- population: the protocol names a population, setting or risk group that is not already a fixed concept. ONE broad
  OR block, the group's defining components included.
- design: the protocol names the study designs ("randomised", "experimental", "trials", "cohort"). ONE OR block of
  design terms that covers every design the protocol allows (for experimental studies in people: trials, crossover,
  placebo, randomised, controlled, experimental and laboratory study words).
- humans: the protocol's participants are people. Give exactly: NOT (animals[mh] NOT humans[mh])

For each element quote the protocol words that name it. Never narrow beyond the protocol: no element for something
the protocol does not name. Use the PubMed tools to check that terms exist and are spelled as PubMed indexes them
(about 10 tool calls in all). End with one JSON object in a ```json fence:
{"elements": [{"id": "O1", "kind": "outcome|population|design|humans", "protocol_quote": "...", "block": "(... OR ...)"}]}"""

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("pmid"); ap.add_argument("run"); ap.add_argument("base")
    ap.add_argument("--label", default="optional_v1"); ap.add_argument("--model", default="opus")
    a = ap.parse_args(); R.TOOLSET = "v2"; pmid = a.pmid
    rd = f"{R.EV}/runs/{pmid}/{a.run}"; root = f"{R.EV}/runs/{pmid}/{a.label}"
    if os.path.exists(f"{root}/final_plan.txt"): sys.exit(f"{root} already has a run")
    os.makedirs(root, exist_ok=True)
    base = json.load(open(f"{rd}/{a.base}"))["string"]; frame = json.load(open(f"{rd}/frame.json"))
    m = json.load(open(f"{rd}/merge_v4_diag.json")); T = m["pooled_test_set"]; dev, val = set(m["development"]), set(m["validation"])
    packet, hits = R.packet_text(pmid)
    if hits: sys.exit(f"leakage check found {hits}")
    cap = R.cap_date(pmid); d = datetime.date.fromisoformat(cap).strftime("%-d %B %Y")
    log = lambda s: print(f"[{R.now()}] {pmid} {s}", flush=True)
    f = f"{root}/optional_system_prompt.txt"; open(f, "w").write(OPT_SYS)
    ag = R.Agent("optional", root, f, R.mcp_config(root, pmid, cap), model=a.model)
    msg = (f"PROTOCOL SUMMARY GIVEN BY THE TEAM:\n{packet}\n\nToday's date: {d}.\n\nFIXED CONCEPTS:\n"
           + json.dumps([{k: c.get(k) for k in ("id", "name", "broad_reading")} for c in frame["concepts"]], indent=1)
           + f"\n\nCURRENT STRING (do not change it):\n{base}\n\nList the optional elements now.")
    out, _ = ag.send(msg, timeout=3600); open(f"{root}/optional.txt", "w").write(out)
    els = (S.last_json(out) or {}).get("elements", [])
    pm = S.PM(cap.replace("-", "/"), {pmid})
    def measure(q): return pm.count(q), pm.hits(q, T)
    n0, h0 = measure(base); d0 = h0 & dev
    log(f"base {n0} records, dev {len(d0)}/{len(dev)}, val {len(h0 & val)}/{len(val)}; {len(els)} elements")
    def attach(q, e): return f"{q} {HUMANS}" if e["kind"] == "humans" else f"({q}) AND {e['block']}"
    trials = []
    for e in els:
        r = pm.es(attach(base, e)) if e.get("block") else {"errorlist": "no block"}
        if r.get("errorlist"): e["result"] = f"PubMed error {r.get('errorlist')}"; continue
        n, h = measure(attach(base, e)); e.update(records=n, cut=round(1 - n / n0, 3) if n0 else 0, dev_lost=len(d0 - h), val_lost=len((h0 - h) & val))
        trials.append(e); log(f"  {e['id']} {e['kind']}: {n0} -> {n} ({e['cut']:.0%} cut), dev lost {e['dev_lost']}, val lost {e['val_lost']}")
    q, nq, hq = base, n0, h0
    for e in sorted(trials, key=lambda e: -e["cut"]):
        q2 = attach(q, e); n2, h2 = measure(q2)
        lost = len(d0 - h2) / max(1, len(d0)); cut = 1 - n2 / nq if nq else 0
        if cut >= MIN_CUT and lost <= MAX_LOSS: q, nq, hq = q2, n2, h2; e["added"] = f"cut {cut:.0%}, dev loss {lost:.0%}"
        else: e["added"] = None; e["why_not"] = f"cut {cut:.0%}, dev loss {lost:.0%}"
    res = {"base_records": n0, "records": nq, "dev": f"{len(hq & dev)}/{len(dev)}", "val": f"{len(hq & val)}/{len(val)}",
           "elements": els, "rule": {"min_cut": MIN_CUT, "max_dev_loss": MAX_LOSS}, "string": q}
    json.dump(res, open(f"{root}/optional.json", "w"), indent=1)
    open(f"{root}/final_plan.txt", "w").write("Merge + core-protected pruning + optional narrowing tested on evidence\n```\n" + q + "\n```\n")
    R.manifest(root, {"pmid": pmid, "mode": "optional narrowing v1", "label": a.label, "base": f"{a.run}/{a.base}", "model": a.model,
                      "pubmed_cap": cap, "ended": R.now(), "script_sha256": R.sha(os.path.abspath(__file__))})
    log(f"final {nq} records, dev {res['dev']}, val {res['val']}; added {[e['id'] for e in els if e.get('added')]}")

if __name__ == "__main__":
    main()
