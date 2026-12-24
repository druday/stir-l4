"""Second reviewer's made-up cases for the rule on protected terms (R11-1, --protect-share of step8_v11.py).
No network, no key, no model. Written without the first reviewer's test: own stand-in for PubMed, own made-up reviews.

Each case is one made-up review with two concepts. PubMed is replaced by a small world of records; every record carries
the terms it matches, and every query is answered by set arithmetic, so counts, costs and test records agree with each
other. For each case the real main() runs three times: step8_v10.py, step8_v11.py without the switch, and step8_v11.py
with --protect-share 0.1 (and once with --protect-share 0). What the rule as decided must do is written beside each case.
The builder report of the result with the rule is then written by run_full.builder_report under configuration 15.

Writes only under review2_tmp/ beside this file.  Usage: python3 review2_test.py [-v]   (-v prints part 6 of every report)
"""
import contextlib, hashlib, io, json, os, re, shutil, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); TMP = f"{HERE}/review2_tmp"; os.makedirs(TMP, exist_ok=True)
os.environ["STIRL4_NCBI_KEYFILE"] = os.devnull; os.environ.pop("NCBI_API_KEY", None); os.environ.pop("STIRL4_EXTRA_BLOCK", None)
os.environ["STIRL4_EUTILS_LOCK"] = f"{TMP}/eutils.lock"
sys.path.insert(0, f"{HERE}/scripts")
import eutils, run_stirl4 as R, run_strands as S, similar_articles as SA
assert not eutils.API_KEY, "a key was read; the test must run without one"
import step8_v10 as V10, step8_v11 as V11, run_full as F
VERBOSE = "-v" in sys.argv

# ------------------------------------------------------------------ the stand-in for PubMed
def nrm(t): return re.sub(r"\s+", " ", t.replace('"', "")).strip().lower()

class World:
    def __init__(self): self.recs, self.calls = {}, 0
    def add(self, rid, terms): self.recs[str(rid)] = {nrm(t) for t in terms}
    def atom(self, a):
        a = nrm(a); m = re.fullmatch(r"(\d+)\[uid\]", a)
        if m: return {m.group(1)} & set(self.recs)
        if a == "all[sb]": return set(self.recs)
        return {r for r, s in self.recs.items() if a in s}
    def find(self, q):
        toks, i = [], 0
        while i < len(q):
            ch = q[i]
            if ch.isspace(): i += 1; continue
            if ch in "()": toks.append(ch); i += 1; continue
            m = re.match(r"(AND|OR|NOT)(?=[\s(]|$)", q[i:])
            if m: toks.append(m.group(1)); i += len(m.group(1)); continue
            j, inq = i, False
            while j < len(q) and not (q[j] == "]" and not inq):
                if q[j] == '"': inq = not inq
                j += 1
            if j >= len(q): raise ValueError(f"a term without a field tag: {q[i:i + 50]!r}")
            toks.append(("t", q[i:j + 1])); i = j + 1
        pos = [0]
        def operand():
            t = toks[pos[0]]; pos[0] += 1
            if t == "(":
                v = expr(); assert toks[pos[0]] == ")", "bracket"; pos[0] += 1; return v
            assert isinstance(t, tuple), f"a term was expected, got {t}"
            return self.atom(t[1])
        def expr():   # AND, OR and NOT from left to right
            v = operand()
            while pos[0] < len(toks) and toks[pos[0]] in ("AND", "OR", "NOT"):
                op = toks[pos[0]]; pos[0] += 1; r = operand(); v = v & r if op == "AND" else v | r if op == "OR" else v - r
            return v
        v = expr(); assert pos[0] == len(toks), "something is left over"
        return v

W = [None]
def fake_get(endpoint, params, post=False):
    assert endpoint == "esearch.fcgi", endpoint
    W[0].calls += 1; ids = W[0].find(params["term"]); k = int(params.get("retmax", 0))
    return json.dumps({"esearchresult": {"count": str(len(ids)), "idlist": sorted(ids, key=int)[:k]}})
def no_net(*a, **k): raise RuntimeError("a real request was tried")
eutils._get = S._get = fake_get; SA.similar = lambda ids, size=40: {str(i): [] for i in ids}
import subprocess; eutils.subprocess = SA.subprocess = type("X", (), {"run": staticmethod(no_net)})   # no curl, whatever happens

# ------------------------------------------------------------------ a made-up review on disk
PMID = "99000002"; B_TERMS = [("Adult[mh]", range(1, 8), True), ("adult*[tiab]", range(1, 8), True)]
def build(root, case):
    """case: packet (text that holds the team's own words), name (of concept A), terms [(term, readers, chosen)] of concept A,
    records [(how many, [terms of A])], tests [(split, [terms of A])], same {term: [terms every such record also matches]}."""
    w = World(); n = 0; same = case.get("same") or {}; tests = []
    def put(rid, ts):
        ts = list(ts)
        for t in list(ts): ts += same.get(t, [])
        w.add(rid, ts + [t for t, _, _ in B_TERMS])
    for k, ts in case["records"]:
        for _ in range(k): n += 1; put(n, ts)
    for i, (split, ts) in enumerate(case["tests"], 1): rid = str(9000 + i); put(rid, ts); tests.append((rid, split))
    T = [t for t, _ in tests]; dev = [t for t, s in tests if s == "dev"]; val = [t for t, s in tests if s == "val"]
    concepts = [{"id": "A", "name": case["name"], "terms": case["terms"]}, {"id": "B", "name": "adult patients", "terms": B_TERMS}]
    stats = {}
    for c in concepts:
        rows = []
        for t, who, chosen in c["terms"]:
            s = w.atom(t); row = {"term": t, "votes": len(list(who)), "records": len(s), "dev": sorted(s & set(dev)), "val": sorted(s & set(val))}
            if chosen: row["chosen"] = "made up"
            rows.append(row)
        stats[c["id"]] = {"terms": rows, "block_records": len(set().union(*[w.atom(t) for t, _, ch in c["terms"] if ch]))}
    def joined(dc=None, dt=None):
        s = set(w.recs)
        for c in concepts: s &= set().union(*([w.atom(t) for t, _, ch in c["terms"] if ch and not (c["id"] == dc and t == dt)] or [set()]))
        return s
    J0 = joined(); marg = []
    for c in concepts:
        ch = [t for t, _, x in c["terms"] if x]
        for t in ch:
            if len(ch) > 1: marg.append({"concept": c["id"], "term": t, "delta_records": len(J0) - len(joined(c["id"], t))})
    marg.sort(key=lambda r: -r["delta_records"])
    readers = [{"blocks": {c["id"]: [t for t, who, _ in c["terms"] if i in who] for c in concepts},
                "test_set": [{"pmid": x, "route_type": "citation" if (int(x) + i) % 2 else "search", "route": "made up"} for x in T]} for i in range(1, 8)]
    d = f"{root}/runs/{PMID}"; shutil.rmtree(root, ignore_errors=True)
    for l in ("strands_v6", "optional_v6", "documents_v9"): os.makedirs(f"{d}/{l}")
    os.makedirs(f"{root}/data/extraction/{PMID}"); dump = lambda f, o: json.dump(o, open(f, "w"), indent=1)
    dump(f"{d}/strands_v6/frame.json", {"concepts": [{"id": c["id"], "name": c["name"], "broad_reading": "made up"} for c in concepts], "design": None})
    dump(f"{d}/strands_v6/merge_v4_diag.json", {"pooled_test_set": T, "development": dev, "validation": val, "saturation": {}, "stats": stats, "design_filter": False})
    dump(f"{d}/strands_v6/marginal_v4.json", {"total": len(J0), "terms": marg})
    dump(f"{d}/strands_v6/readers.json", readers)
    for l in ("strands_v6", "optional_v6"): dump(f"{d}/{l}/manifest.json", {"pmid": PMID, "pubmed_cap": "2024-01-01"})
    dump(f"{d}/optional_v6/optional.json", {"elements": []})
    fields = {"Review title": case["packet"], "Review objectives": "To assess " + case["packet"], "Review question": "In " + case["packet"] + "?"}
    dump(f"{root}/data/extraction/{PMID}/input_packet.json", {"pmid": PMID, "source": "made up for a test", "fields": fields})
    R.EV = root
    dump(f"{d}/documents_v9/documents.json", {"pmid": PMID, "decision": "no", "packet_sha256": hashlib.sha256(R.packet_text(PMID)[0].encode()).hexdigest(), "question_sha256": V11.question_sha()})
    return w, len(J0), {(r["concept"], r["term"]): r["delta_records"] for r in marg}, fields

FROZEN = "--rules frozen --fix-errors --no-reviews --documents documents_v9 --near 0.75 --near-limit 0.03 --limit-sure 0.1 --spelling --covered".split()
def run(mod, case, tag, extra=(), switches=FROZEN):
    root = f"{TMP}/{case['id']}/{tag}"; w, total, stored, fields = build(root, case); W[0] = w; R.EV = root
    argv, sys.argv = sys.argv, [f"{HERE}/scripts/{mod.__name__}.py", PMID, "strands_v6", "optional_v6", "ensemble_v10", *switches, *extra]; buf = io.StringIO(); stop = None
    try:
        with contextlib.redirect_stdout(buf): mod.main()
    except SystemExit as e: stop = str(e.code)
    finally: sys.argv = argv
    d = f"{root}/runs/{PMID}/ensemble_v10"; out = {"stop": stop, "calls": w.calls, "root": root, "total": total, "stored": stored, "fields": fields, "log": re.sub(r"\[\d{4}-[^\]]+\]", "[time]", buf.getvalue())}
    if stop is None:
        man = json.load(open(f"{d}/manifest.json"))
        out.update(raw=open(f"{d}/step8_v10.json", "rb").read(), plan=open(f"{d}/final_plan.txt", "rb").read(), files=sorted(os.listdir(d)),
                   manifest={k: v for k, v in man.items() if k not in ("script_sha256", "ended")}, res=json.load(open(f"{d}/step8_v10.json")))
    return out

OK = [0, 0]; FOUND = []
def check(name, good, detail=""):
    OK[not good] += 1; print(f"    {'ok  ' if good else 'FAIL'} {name}" + ("" if good or not detail else f"\n           {detail}"))
    if not good: FOUND.append(name)
    return good
CFG14, CFG10 = F.load_config(f"{HERE}/scripts/builder_config.json"), F.load_config(f"{HERE}/scripts/builder_config_v10.json")
def report(cfg, r):
    ho = {"builder_fields": r["fields"], "recommended_not_passed": []}
    try: return F.builder_report(cfg, F.builder_paths(cfg, r["root"], PMID), ho, "2024-01-01", 7)
    except F.Stop as e: return "REFUSED: " + " | ".join(map(str, e.args))
def part6(rep):
    L = rep.split("\n")
    return L[L.index("6. TERMS ADDED, KEPT AND REMOVED"):L.index("7. SIZE")] if "6. TERMS ADDED, KEPT AND REMOVED" in L else L

HEAD = '"Influenza Vaccines"[mh]'; P, Q = "immuniz*[tiab]", "inoculat*[tiab]"; r = lambda *x: set(x)
def tests12(first, second, third):   # 12 test records: three, three and six; alternately development and validation
    return [("dev" if i % 2 else "val", ts) for i, ts in enumerate([first] * 3 + [second] * 3 + [third] * 6)]

CASES = [
 {"id": "1a_main_word_own_word_30pct", "packet": "influenza vaccination for adult patients", "name": "influenza vaccines",
  "what": "main word under the bar (5 of 7 readers, 6 of 12 test records), one of the team's own words, 30% of the records, no test record needs it: MUST STAY",
  "terms": [(HEAD, range(1, 8), True), ("vaccination[tiab]", range(1, 6), True), (P, r(1, 2, 3), True), (Q, r(4, 5, 6), True)],
  "records": [(300, ["vaccination[tiab]"]), (100, [P]), (100, [Q]), (400, [HEAD]), (88, [P, Q])],
  "tests": tests12(["vaccination[tiab]", P], ["vaccination[tiab]", Q], [HEAD, P]),
  "expect": {"vaccination[tiab]": ("in", "never tested: main word")}, "main": "vaccination[tiab]", "bar": False},
 {"id": "1b_main_word_not_own_word_30pct", "packet": "seasonal flu shots for adult patients", "name": "influenza vaccines",
  "what": "the same main word, but no word of the team and under the bar, so nothing protects it; 30% of the records, no test record needs it: MUST STAY by the decision as worded",
  "terms": [(HEAD, range(1, 8), True), ("vaccination[tiab]", range(1, 6), True), (P, r(1, 2, 3), True), (Q, r(4, 5, 6), True)],
  "records": [(300, ["vaccination[tiab]"]), (100, [P]), (100, [Q]), (400, [HEAD]), (88, [P, Q])],
  "tests": tests12(["vaccination[tiab]", P], ["vaccination[tiab]", Q], [HEAD, P]),
  "expect": {"vaccination[tiab]": ("in", None)}, "main": "vaccination[tiab]", "bar": False},
 {"id": "2a_other_truncation_own_word_30pct", "packet": "influenza vaccination for adult patients", "name": "influenza vaccines",
  "what": "vaccin*[tiab] beside the main word vaccination[tiab]: the same word under another truncation, protected as the team's word, 30%, no test record needs it: MUST STAY",
  "terms": [(HEAD, range(1, 8), True), ("vaccination[tiab]", range(1, 6), True), ("vaccin*[tiab]", r(6, 7), True), (P, r(1, 2, 3), True), (Q, r(4, 5, 6), True)],
  "same": {"vaccination[tiab]": ["vaccin*[tiab]"]},
  "records": [(300, ["vaccin*[tiab]"]), (50, ["vaccination[tiab]"]), (100, [P]), (100, [Q]), (350, [HEAD]), (88, [P, Q])],
  "tests": tests12(["vaccination[tiab]", P], ["vaccination[tiab]", Q], [HEAD, P]),
  "expect": {"vaccin*[tiab]": ("in", "never tested: main word in another truncation")}, "main": "vaccination[tiab]", "bar": False},
 {"id": "2b_other_truncation_not_own_word_30pct", "packet": "seasonal flu shots for adult patients", "name": "influenza vaccines",
  "what": "the same, but neither form is a word of the team: vaccin*[tiab] is the main word's other truncation, 30%, no test record needs it: MUST STAY by the decision as worded",
  "terms": [(HEAD, range(1, 8), True), ("vaccination[tiab]", range(1, 6), True), ("vaccin*[tiab]", r(6, 7), True), (P, r(1, 2, 3), True), (Q, r(4, 5, 6), True)],
  "same": {"vaccination[tiab]": ["vaccin*[tiab]"]},
  "records": [(300, ["vaccin*[tiab]"]), (50, ["vaccination[tiab]"]), (100, [P]), (100, [Q]), (350, [HEAD]), (88, [P, Q])],
  "tests": tests12(["vaccination[tiab]", P], ["vaccination[tiab]", Q], [HEAD, P]),
  "expect": {"vaccin*[tiab]": ("in", None)}, "main": "vaccination[tiab]", "bar": False},
 {"id": "3_own_word_exactly_10pct", "packet": "influenza vaccination or immunisation for adult patients", "name": "influenza vaccines",
  "what": "immunisation[tiab], the team's own word, added exactly 100 of 1,000 records (10%), no test record needs it: MUST GO",
  "terms": [(HEAD, range(1, 8), True), ("vaccination[tiab]", range(1, 6), True), ("immunisation[tiab]", r(6, 7), True), (Q, r(4, 5, 6), True)],
  "records": [(100, ["immunisation[tiab]"]), (300, ["vaccination[tiab]"]), (100, [Q]), (400, [HEAD]), (88, ["vaccination[tiab]", Q])],
  "tests": tests12(["vaccination[tiab]", "immunisation[tiab]"], ["vaccination[tiab]", Q], [HEAD, "vaccination[tiab]"]),
  "expect": {"immunisation[tiab]": ("out", "removed"), "vaccination[tiab]": ("in", "never tested: main word")}, "cost": {"immunisation[tiab]": 100}, "main": "vaccination[tiab]"},
 {"id": "3b_own_word_just_under_10pct", "packet": "influenza vaccination or immunisation for adult patients", "name": "influenza vaccines",
  "what": "the same word with 99 of 1,000 records (9.9%): NOT TESTED, stays",
  "terms": [(HEAD, range(1, 8), True), ("vaccination[tiab]", range(1, 6), True), ("immunisation[tiab]", r(6, 7), True), (Q, r(4, 5, 6), True)],
  "records": [(99, ["immunisation[tiab]"]), (300, ["vaccination[tiab]"]), (100, [Q]), (401, [HEAD]), (88, ["vaccination[tiab]", Q])],
  "tests": tests12(["vaccination[tiab]", "immunisation[tiab]"], ["vaccination[tiab]", Q], [HEAD, "vaccination[tiab]"]),
  "expect": {"immunisation[tiab]": ("in", "not tested: under the share")}, "cost": {"immunisation[tiab]": 99}},
 {"id": "4_validation_record_needs_it", "packet": "influenza vaccination or immunisation for adult patients", "name": "influenza vaccines",
  "what": "immunisation[tiab], the team's own word, 15%, and one VALIDATION record is found by no other term of the concept: MUST STAY",
  "terms": [(HEAD, range(1, 8), True), ("vaccination[tiab]", range(1, 6), True), ("immunisation[tiab]", r(6, 7), True), (Q, r(4, 5, 6), True)],
  "records": [(150, ["immunisation[tiab]"]), (300, ["vaccination[tiab]"]), (100, [Q]), (349, [HEAD]), (88, ["vaccination[tiab]", Q])],
  "tests": tests12(["vaccination[tiab]", "immunisation[tiab]"], ["vaccination[tiab]", Q], [HEAD, "vaccination[tiab]"]) + [("val", ["immunisation[tiab]"])],
  "expect": {"immunisation[tiab]": ("in", "kept: a test record needs it")}, "cost": {"immunisation[tiab]": 151}},
 {"id": "5_headings_alone", "packet": "influenza vaccination or immunisation for adult patients", "name": "influenza vaccines",
  "what": "immunisation[tiab], the team's own word, 15%; one test record is found by it and by a heading, by no other text word: MUST STAY",
  "terms": [(HEAD, range(1, 8), True), ("vaccination[tiab]", range(1, 6), True), ("immunisation[tiab]", r(6, 7), True), (Q, r(4, 5, 6), True)],
  "records": [(150, ["immunisation[tiab]"]), (300, ["vaccination[tiab]"]), (100, [Q]), (349, [HEAD]), (88, ["vaccination[tiab]", Q])],
  "tests": tests12(["vaccination[tiab]", "immunisation[tiab]"], ["vaccination[tiab]", Q], [HEAD, "vaccination[tiab]"]) + [("dev", ["immunisation[tiab]", HEAD])],
  "expect": {"immunisation[tiab]": ("in", "kept: headings alone")}, "cost": {"immunisation[tiab]": 150}},
 {"id": "6_two_forms_true_cost_39pct", "packet": "influenza vaccination and the cold chain for adult patients", "name": "influenza vaccines",
  "what": '"cold chain"[tiab] and cold chain[tiab], the team\'s own words, written in two forms: stored cost 0 each, true cost 390 of 1,000; no test record needs it: MUST BE MEASURED, TESTED and GO',
  "terms": [(HEAD, range(1, 8), True), ("vaccination[tiab]", range(1, 6), True), ('"cold chain"[tiab]', r(6), True), ("cold chain[tiab]", r(7), True), (Q, r(4, 5, 6), True)],
  "records": [(390, ["cold chain[tiab]"]), (200, ["vaccination[tiab]"]), (100, [Q]), (210, [HEAD]), (88, ["vaccination[tiab]", Q])],
  "tests": tests12(["vaccination[tiab]", "cold chain[tiab]"], ["vaccination[tiab]", Q], [HEAD, "vaccination[tiab]"]),
  "expect": {'"cold chain"[tiab]': ("out", "removed"), "cold chain[tiab]": ("out", None)}, "cost": {'"cold chain"[tiab]': 390}, "again": [["A", '"cold chain"[tiab]', 0, 390]]},
 {"id": "7_spelling_rule_singular", "packet": "influenza vaccination or immunization for adult patients", "name": "influenza vaccines",
  "what": "vaccination[tiab], the team's own word, 15%, removed by the rule; vaccinations[tiab] stays (5 records, under the floor). R10-2 would add the singular again: MUST NOT COME BACK",
  "terms": [(HEAD, range(1, 8), True), (P, range(1, 6), True), ("vaccination[tiab]", r(6, 7), True), ("vaccinations[tiab]", r(6), True), (Q, r(4, 5, 6), True)],
  "records": [(150, ["vaccination[tiab]"]), (5, ["vaccinations[tiab]"]), (20, ["vaccination[tiab]", "vaccinations[tiab]"]), (300, [P]), (100, [Q]), (325, [HEAD]), (88, [P, Q])],
  "tests": tests12([P, "vaccination[tiab]"], [P, Q], [HEAD, P]),
  "expect": {"vaccination[tiab]": ("out", "removed"), "vaccinations[tiab]": ("in", None), P: ("in", "never tested: main word")}, "cost": {"vaccination[tiab]": 150}, "main": P},
 {"id": "7b_spelling_rule_other_written_form", "packet": "influenza vaccination and the cold-chain for adult patients", "name": "influenza vaccines",
  "what": 'cold-chain[tiab], the team\'s own word, 15%, removed by the rule; "cold chains"[tiab] stays; a reader had also proposed "cold chain"[tiab], which PubMed reads as the removed term: MUST NOT COME BACK in that form',
  "terms": [(HEAD, range(1, 8), True), ("vaccination[tiab]", range(1, 6), True), ("cold-chain[tiab]", r(6, 7), True), ('"cold chains"[tiab]', r(6), True), ('"cold chain"[tiab]', r(5), False), (Q, r(4, 5, 6), True)],
  "same": {"cold-chain[tiab]": ["cold chain[tiab]"]},
  "records": [(150, ["cold-chain[tiab]"]), (5, ["cold chains[tiab]"]), (300, ["vaccination[tiab]"]), (100, [Q]), (345, [HEAD]), (88, ["vaccination[tiab]", Q])],
  "tests": tests12(["vaccination[tiab]", "cold-chain[tiab]"], ["vaccination[tiab]", Q], [HEAD, "vaccination[tiab]"]),
  "expect": {"cold-chain[tiab]": ("out", "removed"), '"cold chain"[tiab]': ("out", None), '"cold chains"[tiab]': ("in", None)}, "cost": {"cold-chain[tiab]": 150}},
 {"id": "8_last_term_of_its_block", "packet": "influenza vaccination for adult patients", "name": "influenza vaccines",
  "what": "vaccination[tiab], the team's own word, 30%, no main word in the concept (2 of 7 readers); the only other term, a heading that nothing protects, is tested first and goes: the word is THE LAST TERM and MUST STAY",
  "terms": [("Immunization[mh]", range(1, 8), True), ("vaccination[tiab]", r(1, 2), True)],
  "records": [(500, ["Immunization[mh]"]), (300, ["vaccination[tiab]"]), (188, ["Immunization[mh]", "vaccination[tiab]"])],
  "tests": [("dev" if i % 2 else "val", ts) for i, ts in enumerate([["Immunization[mh]", "vaccination[tiab]"]] * 6 + [["vaccination[tiab]"]] * 6)],
  "expect": {"vaccination[tiab]": ("in", "never tested: the last term of its block"), "Immunization[mh]": ("out", None)}, "cost": {"vaccination[tiab]": 306}, "main": None},
 {"id": "9_heading_of_a_further_part", "packet": "diabetes and obesity in adult patients", "name": "diabetes mellitus or obesity",
  "what": 'two protected headings, one for each part of the name. "Diabetes Mellitus"[mh] matches best (first part): never tested at 20%. Obesity[mh], 31%, no test record needs it: MUST GO. obes*[tiab], the team\'s word, 6%: not tested',
  "terms": [('"Diabetes Mellitus"[mh]', range(1, 8), True), ("Obesity[mh]", range(1, 8), True), ("diabet*[tiab]", range(1, 6), True), ("obes*[tiab]", r(1, 2, 3), True)],
  "records": [(310, ["Obesity[mh]"]), (200, ['"Diabetes Mellitus"[mh]']), (300, ["diabet*[tiab]"]), (60, ["obes*[tiab]"]), (118, ["diabet*[tiab]", '"Diabetes Mellitus"[mh]'])],
  "tests": [("dev" if i % 2 else "val", ts) for i, ts in enumerate([["diabet*[tiab]", '"Diabetes Mellitus"[mh]']] * 6 + [["diabet*[tiab]", "Obesity[mh]"]] * 6)],
  "expect": {"Obesity[mh]": ("out", "removed"), '"Diabetes Mellitus"[mh]': ("in", "never tested: main heading"), "obes*[tiab]": ("in", "not tested: under the share"), "diabet*[tiab]": ("in", "never tested: main word")},
  "cost": {"Obesity[mh]": 310}, "main": "diabet*[tiab]"},
 {"id": "11_main_word_inside_a_broader_term", "packet": "hearing loss in adult patients", "name": "hearing loss",
  "what": 'the main word "hearing loss"[tiab] (3 readers, 2 more through the broader hearing[tiab]) was not added, because hearing[tiab] covers it. hearing[tiab], the team\'s own word, 47%, no test record needs it. If it goes, the search holds the main word in no form: by the reason of the decision it MUST STAY',
  "terms": [('"Hearing Loss"[mh]', range(1, 8), True), ("hearing[tiab]", r(6, 7), True), ('"hearing loss"[tiab]', r(1, 2, 3), False), ("deaf*[tiab]", r(1, 2, 3, 4), True)],
  "same": {"hearing loss[tiab]": ["hearing[tiab]"]},
  "records": [(250, ["hearing loss[tiab]"]), (150, ["hearing[tiab]"]), (120, ["deaf*[tiab]"]), (300, ['"Hearing Loss"[mh]']), (18, ['"Hearing Loss"[mh]', "deaf*[tiab]"])],
  "tests": [("dev" if i % 2 else "val", ts) for i, ts in enumerate([["hearing loss[tiab]", "deaf*[tiab]"]] * 4 + [['"Hearing Loss"[mh]', "deaf*[tiab]"]] * 8)],
  "expect": {"hearing[tiab]": ("in", None)}, "main": '"hearing loss"[tiab]', "inside": "hearing[tiab]"},
]

def one(case):
    print(f"\nCASE {case['id']}\n  {case['what']}")
    a, b, z, c = run(V10, case, "v10"), run(V11, case, "v11_off"), run(V11, case, "v11_zero", ["--protect-share", "0"]), run(V11, case, "v11_on", ["--protect-share", "0.1", "--cit-all", "--shared"])
    if any(x["stop"] for x in (a, b, z, c)): check("all four runs reach their end", False, str([x["stop"] for x in (a, b, z, c)])); return
    keys = ("raw", "plan", "files", "manifest", "log")
    check("rule off: step8_v11.py without the switch and with --protect-share 0 writes what step8_v10.py writes (result, string, files, manifest, log)",
          all(a[k] == b[k] == z[k] for k in keys), str([k for k in keys if not a[k] == b[k] == z[k]]))
    res, old = c["res"], a["res"]; v11 = res["v11"]; lab = {(cc, t): what for cc, t, k, what in v11["terms"]}; kost = {(cc, t): k for cc, t, k, what in v11["terms"]}
    anchor = next(x for x in res["v8"]["r82_text_anchors"] if x["concept"] == "A")
    if "main" in case: check(f"the made-up review is as meant: the main word of concept 1 is {case['main']}" + ("" if case.get("bar") is None else f", {'at' if case['bar'] else 'under'} the bar") + (f", not added because {case['inside']} covers it" if case.get("inside") else ""),
                             anchor.get("term") == case["main"] and (case.get("bar") is None or anchor.get("meets_protection_bar") == case["bar"]) and anchor.get("inside_chosen_term") == case.get("inside"), str(anchor))
    check(f"the joined blocks hold {c['total']} records; the share makes {v11['records_needed']}", v11["records_needed"] == round(0.1 * c["total"], 1))
    for t, k in (case.get("cost") or {}).items(): check(f"{t} is recorded with {k} records ({100 * k / c['total']:.1f}%)", kost.get(("A", t)) == k, f"recorded {kost.get(('A', t))}")
    if "again" in case: check(f"the cost of the two-form term was measured again: {case['again']}", v11["costs_measured_again"] == case["again"], str(v11["costs_measured_again"]))
    for t, (where, what) in case["expect"].items():
        inn = t in res["final_terms"]["A"]
        check(f"{t}: {'in' if where == 'in' else 'not in'} the final search" + (f", recorded as '{what}'" if what else ""), inn == (where == "in") and (what is None or lab.get(("A", t)) == what),
              f"in the final search: {inn}; recorded as: {lab.get(('A', t))}; final terms of concept 1: {res['final_terms']['A']}; removed by the pass: {res['v8']['v7_pass_removed']}; other forms added: {(res['v10']['r102_other_forms'] or {}).get('terms')}")
    check("the search with the rule finds the test records the version 10 search finds", (res["dev"], res["val"]) == (old["dev"], old["val"]), f"{res['dev']} {res['val']} against {old['dev']} {old['val']}")
    gone = [(cc, t, k) for cc, t, k, what in v11["terms"] if what == "removed"]
    check("no term recorded as removed stands in the final terms, and every one is in the list of the pass", all(t not in res["final_terms"][cc] and [cc, t, k] in res["v8"]["v7_pass_removed"] for cc, t, k in gone))
    rep = report(CFG14, c); six = part6(rep); mine = [x for x in six if x.startswith("- Protected and")]
    if not check("configuration 15 writes a report of the result with the rule", not rep.startswith("REFUSED") and len(mine) == 3, rep[:300]): return
    ids = list(res["final_terms"]); name = lambda cc, t, k: f"{t} (concept {ids.index(cc) + 1}, {k} record{'' if k == 1 else 's'})"
    check("report: every removed protected term is named under REMOVED with the records it added, and the offer to put it back stands there (and only there)",
          all(name(*g) in mine[2].split(" Kept, because")[0] for g in gone) and ("They are also in the list of removed terms at the top of this part." in mine[2]) == bool(gone))
    place = {"never tested": mine[0], "not tested": mine[1], "kept: a test record": mine[2].split("Kept, because a test record needs them:")[1].split("Kept, because without")[0], "kept: headings alone": mine[2].split("found only through a subject heading:")[1]}
    wrong = [(t, what) for cc, t, k, what in v11["terms"] if what != "removed" and t in res["final_terms"][cc] and not any(what.startswith(s) and name(cc, t, k) in txt for s, txt in place.items())]
    check("report: every other protected term that is written stands in the line that says what was done with it", not wrong, str(wrong))
    check("report: the old sentence 'Never removed, because they are the team's own words' is gone", not any("Never removed" in x for x in six))
    why = report(CFG10, c); check("the configuration of version 10 refuses this result", why.startswith("REFUSED") and "--protect-share 0.1" in why, why[:200])
    why = report(CFG14, a); check("configuration 15 refuses the version 10 result of the same review", why.startswith("REFUSED") and "--protect-share off" in why, why[:200])
    r10 = report(CFG10, a); check("the configuration of version 10 reports the version 10 result, with the old sentence", any(x.startswith(F.OWN_V10) for x in part6(r10)), r10[:200])
    case["_six"], case["_res"], case["_old"] = six, res, old
    print("    final terms of concept 1, version 10:  " + "; ".join(old["final_terms"]["A"]))
    print("    final terms of concept 1, with the rule: " + "; ".join(res["final_terms"]["A"]))
    print("    the record of the rule: " + "; ".join(f"{t} ({k}) {what}" for cc, t, k, what in v11["terms"] if cc == "A"))
    r82 = next((x for x in six if x.startswith("- " + CFG14["report"]["rule_sentences"]["r82"][:25])), "")
    print("    report, line on main words: " + r82.split("Here:")[-1].strip())
    if VERBOSE or case["id"].startswith(("1b", "6", "11")): print("    ---- part 6 of the report ----\n" + "\n".join("    | " + x for x in six))

if __name__ == "__main__":
    print("A. pays() at the bar, for every total up to 2,000,000 that has a whole 10%")
    bad = [t for t in range(10, 2000001, 10) if not V11.pays("A", "x", t // 10, t, 0.1, {})]; low = [t for t in range(10, 2000001, 10) if V11.pays("A", "x", t // 10 - 1, t, 0.1, {})]
    check("a term with exactly 10% of the records is tested, one record under is not", not bad and not low, f"{bad[:5]} {low[:5]}")
    check("with the rule off (share 0) no protected term is tested, whatever it costs", not any(V11.pays("A", "x", k, 100, 0, {}) for k in (0, 50, 100)))
    print("\nB. The made-up reviews")
    for case in CASES: one(case)
    print("\nC. The switch is refused when a part of the rule is switched off, before any request to PubMed")
    for rules in ("r82,r83,r84", "r83,r84,r85", "r82,r83,r85", "none"):
        x = run(V11, CASES[0], "refusal", ["--protect-share", "0.1"], ["--rules", rules] + FROZEN[2:])
        check(f"--rules {rules} with --protect-share 0.1: refused, {x['calls']} requests", bool(x["stop"]) and "refused" in x["stop"] and x["calls"] == 0, str(x["stop"]))
    for v in ("0.005", "1.5", "-0.1", "nan"):
        x = run(V11, CASES[0], "refusal", ["--protect-share", v]); check(f"--protect-share {v}: refused, {x['calls']} requests", bool(x["stop"]) and x["calls"] == 0, str(x["stop"]))
    print(f"\nchecks passed {OK[0]}, failed {OK[1]}")
    for f in FOUND: print("  FAILED: " + f)
    sys.exit(bool(OK[1]))
