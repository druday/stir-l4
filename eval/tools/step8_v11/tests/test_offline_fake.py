"""Offline test of step8_v11.py: main() is run on stored builds with PubMed replaced by a stand-in. No network, no key, no model.

What it shows:
1. Rule off. step8_v10.py and step8_v11.py (no --protect-share, and --protect-share 0) get the same stand-in answers and must write the same
   result file, the same string, the same log (times apart) and the same manifest (script hash and end time apart).
2. Rule on (--protect-share 0.1). step8_v11.py must run to its end and write the key v11; its record of the protected
   terms is printed beside the offline replay (replay_terms.py), which holds a copy of the loop of the pass. The replay
   is given the costs and the order of the stand-in run, because the builder measures some costs by a PubMed count (a
   term written in two forms, a word R8-2 added) and the stand-in makes these up. With the rule on that now includes
   protected terms written in two forms: such a term can be tested, and removed, on a made-up cost. These are marked.

The stand-in: a count is a fixed number made from the text of the query (brackets and spaces left out, so that the layout
check passes); a question "which of these test records does the string find" is answered with all of them; the similar
articles are made-up lists. So the numbers mean nothing, and limits are added or not by chance. What is real: the stored
frame, reader terms, test records, costs, elements and packet answer, and the main word of each concept (the stored result
of text_anchors, which would ask PubMed). The test records every string "finds" are therefore those of the stored hits,
without the few a real limit loses.

Usage: python3 test_offline_fake.py [PMID ...]   (default: every stored build of epoch 2). Writes only under tmp_fake/ beside this file.
"""
import contextlib, hashlib, importlib, io, json, os, re, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__))
os.environ["STIRL4_NCBI_KEYFILE"] = os.devnull; os.environ.pop("NCBI_API_KEY", None); os.environ.pop("STIRL4_EXTRA_BLOCK", None)
sys.path.insert(0, f"{HERE}/scripts"); sys.path.insert(0, HERE)
import run_stirl4 as R, run_strands as S, similar_articles as SA, eutils
import replay_terms as RT

def fake_get(endpoint, params, post=False):
    term, retmax = params["term"], int(params.get("retmax", 0)); uids = re.findall(r"(\d+)\[uid\]", term)
    if uids and term.rstrip().endswith("[uid])"): return json.dumps({"esearchresult": {"count": str(len(uids)), "idlist": uids[:retmax]}})
    n = 1 + int(hashlib.sha256(re.sub(r"[\s()]", "", term).encode()).hexdigest(), 16) % 30000
    return json.dumps({"esearchresult": {"count": str(n), "idlist": [str(30000000 + i) for i in range(min(n, retmax, 60))]}})
def fake_similar(ids, size=40): return {str(i): [str(30000000 + (int(i) + 7 * k) % 90) for k in range(25)] for i in ids}
eutils._get = S._get = fake_get; SA.similar = fake_similar

WORK = f"{HERE}/tmp_fake"; SWITCHES = "--rules frozen --fix-errors --no-reviews --documents documents_v9 --near 0.75 --near-limit 0.03 --limit-sure 0.1 --spelling --covered".split()
ADDED_LATER = ("protected_by", "merged_with", "cost_in_merged_string", "in_final_string", "protected", "left_out_as_covered", "cost_in_final_string")   # keys main() adds to an anchor after text_anchors

def root(p, tag):
    """A build root of its own with the stored inputs of step 8 (copies; nothing stored is touched)."""
    r, src = f"{WORK}/{tag}/{p}", f"{RT.E}/runs/{p}/{RT.L}/builder_root"
    shutil.rmtree(r, ignore_errors=True)
    for f in ("strands_v6/frame.json", "strands_v6/readers.json", "strands_v6/merge_v4_diag.json", "strands_v6/marginal_v4.json", "strands_v6/manifest.json",
              "optional_v6/optional.json", "optional_v6/manifest.json", "documents_v9/documents.json"):
        os.makedirs(os.path.dirname(f"{r}/runs/{p}/{f}"), exist_ok=True); shutil.copy(f"{src}/runs/{p}/{f}", f"{r}/runs/{p}/{f}")
    os.makedirs(f"{r}/data/extraction/{p}"); shutil.copy(f"{src}/data/extraction/{p}/input_packet.json", f"{r}/data/extraction/{p}/input_packet.json")
    return r

def run(name, p, tag, extra=()):
    mod = importlib.import_module(name); r = root(p, tag); R.EV = r
    stored = json.load(open(f"{RT.base(p)}/ensemble_v10/step8_v10.json"))["v8"]["r82_text_anchors"] or []
    mod.text_anchors = lambda frame, m, readers, pm: [{k: v for k, v in x.items() if k not in ADDED_LATER} for x in stored]
    argv, sys.argv = sys.argv, [f"{HERE}/scripts/{name}.py", p, "strands_v6", "optional_v6", "out", *SWITCHES, *extra]; buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf): mod.main()
    finally: sys.argv = argv
    d = f"{r}/runs/{p}/out"; man = json.load(open(f"{d}/manifest.json"))
    return {"result": open(f"{d}/step8_v10.json", "rb").read(), "plan": open(f"{d}/final_plan.txt", "rb").read(), "files": sorted(os.listdir(d)),
            "manifest": {k: v for k, v in man.items() if k not in ("script_sha256", "ended")}, "log": re.sub(r"\[\d{4}-[^\]]+\]", "[time]", buf.getvalue())}

if __name__ == "__main__":
    pmids = sys.argv[1:] or [p for p in RT.ORDER if os.path.isdir(RT.base(p))]; same = agree = terms = made_up = 0; bad = []; removed = []
    for p in pmids:
        a, b = run("step8_v10", p, "v10"), run("step8_v11", p, "v11_off"); z = run("step8_v11", p, "v11_zero", ["--protect-share", "0"]); ok = a == b == z; same += ok   # without the switch, and with --protect-share 0
        if not ok: bad.append(p); print(f"{p}  RULE OFF DIFFERS in: {[k for k in a if a[k] != b[k]]} (no switch), {[k for k in a if a[k] != z[k]]} (--protect-share 0)")
        c = run("step8_v11", p, "v11_on", ["--protect-share", "0.1"]); res = json.loads(c["result"]); v11 = res["v11"]
        run("step8_v11", p, "v15_on", ["--protect-share", "0.1", "--cit-all", "--shared"])   # the switches of configuration 15 (eval-c19): final_report_check.py reports these results
        st = RT.load(p); made = {(z[0], z[1]) for z in v11["costs_measured_again"]}; made_up += len(made)
        if made != set(st["two_forms"]): bad.append(p); print(f"{p}  costs measured again: {sorted(made)}, expected {st['two_forms']}")
        cur, events, own, open_ = RT.the_pass(st, 0.1, {(cc, t): k for cc, t, k in res["test_order"]}, [(cc, t) for cc, t, k in res["test_order"]])
        rem, r84 = {(e[1], e[2]) for e in events if e[0] == "removed"}, {(e[1], e[2]) for e in events if e[0] == "kept by R8-4"}
        for cc, t, k, what in v11["terms"]:
            if what == "not tested: under the share": continue
            mine = ("never tested: " + st["fixed"][(cc, t)] if (cc, t) in st["fixed"] else "removed" if (cc, t) in rem else "kept: headings alone" if (cc, t) in r84 else
                    "kept: a test record needs it" if [cc, t, k] in own else "never tested: the last term of its block")
            terms += 1; agree += mine == what
            print(f"{p}  {cc} {t:46s} {k:>7}  step8_v11.py: {what:32s} replay: {mine}" + ("" if mine == what else "   <-- differ") + ("   (cost made up by the stand-in)" if (cc, t) in made else ""))
            if what == "removed": removed.append(f"{p} {t}" + (" (made-up cost)" if (cc, t) in made else ""))
        gone = [z[1] for z in v11["terms"] if z[3] == "removed"]; again = [t for t in gone if any(t in v for v in res["final_terms"].values())]
        if [t for t in gone if [t] != [e[1] for e in res["v8"]["v7_pass_removed"] if e[1] == t]] or again: print(f"{p}  removed terms not in v7_pass_removed, or in the final terms again: {gone} {again}")
        if set(json.loads(a["result"])) | {"v11"} != set(res) or c["manifest"].get("protect_share") != 0.1 or "protect_share" in b["manifest"]: bad.append(p); print(f"{p}  keys of the result or the manifest are not as expected")
    print(f"rule off: step8_v11.py, without the switch and with --protect-share 0, writes what step8_v10.py writes in {same} of {len(pmids)} builds (result file and string byte for byte, file list, log with the times left out, manifest without the script hash and the end time)")
    print(f"rule on: step8_v11.py ran to its end in {len(pmids)} builds; protected terms that are fixed or brought at least 10%: {terms}, same outcome in the replay: {agree}")
    print(f"rule on: protected terms removed in the stand-in runs: {len(removed)}: " + "; ".join(removed))
    print(f"rule on: protected terms written in two forms whose cost was measured again (made up here): {made_up}")
    sys.exit(bool(bad or same != len(pmids) or agree != terms))
