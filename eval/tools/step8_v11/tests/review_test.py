"""Reviewer's tests of step8_v11.py (R11-1, --protect-share). No network, no key, no model.

Three parts:
1. The three new functions (same_word, never_tested, pays) called with small hand-made inputs.
2. The real main() of step8_v10.py and step8_v11.py on made-up reviews. PubMed is replaced by a stand-in that holds a
   made-up set of records for every term and answers every query by set arithmetic, so counts, test records and costs
   agree with each other (unlike a hash). Each made-up review is built to hit one clause of the rule, and the outcome the
   rule's own words give is written down beside it.
3. Random made-up reviews: with the switch off step8_v11.py must write what step8_v10.py writes, under several sets of
   switches; with the switch on, what it removed must obey the rule (checked by a pass written again from the rule's words).

Changed after the review (23 December 2026), with step8_v11.py: the fixed terms are kept by concept and term, the main word of every
concept is fixed whether or not it meets the bar (decision of the study lead), and what the review found is now checked as fixed:
the refusal without r82, r84 and r85, the cost of a protected term written in two forms, R10-2 and the key by concept. Review 5 is new.
The test as the reviewer ran it is before/review_test.py.

Writes only under review_tmp/ beside this file. Usage: python3 review_test.py [number of random reviews, default 40]
"""
import contextlib, hashlib, io, json, os, random, re, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__))
os.environ["STIRL4_NCBI_KEYFILE"] = os.devnull; os.environ.pop("NCBI_API_KEY", None); os.environ.pop("STIRL4_EXTRA_BLOCK", None)
TMP = f"{HERE}/review_tmp"; os.makedirs(TMP, exist_ok=True); os.environ["STIRL4_EUTILS_LOCK"] = f"{TMP}/eutils.lock"
sys.path.insert(0, f"{HERE}/scripts")
import run_stirl4 as R, run_strands as S, similar_articles as SA, eutils
import step8_v10 as V10, step8_v11 as V11

# ---------------------------------------------------------------- the stand-in for PubMed
def norm(a): return re.sub(r"\s+", " ", a.replace('"', "").strip()).lower()

class World:
    """Every term is a set of record ids. unknown: what a term without a set finds ('empty', or 'hash': a fixed made-up share of the records)."""
    def __init__(self, sets, ids, unknown="empty"): self.sets, self.all, self.unknown, self.calls, self.memo = {norm(k): set(v) for k, v in sets.items()}, set(ids), unknown, 0, {}
    def atom(self, a):
        a = norm(a); m = re.fullmatch(r"(\d+)\[uid\]", a)
        if m: return {m.group(1)} & self.all
        if a == "all[sb]": return set(self.all)
        if a in self.sets: return self.sets[a]
        if self.unknown == "empty": return set()
        if a not in self.memo:
            p = int(hashlib.sha256(a.encode()).hexdigest(), 16) % 60
            self.memo[a] = {r for r in self.all if int(hashlib.sha256(f"{a}|{r}".encode()).hexdigest(), 16) % 100 < p}
        return self.memo[a]
    def find(self, q):
        toks, i, n = [], 0, len(q)
        while i < n:
            ch = q[i]
            if ch.isspace(): i += 1; continue
            if ch in "()": toks.append(ch); i += 1; continue
            m = re.match(r"(AND|OR|NOT)(?=[\s(]|$)", q[i:])
            if m: toks.append(m.group(1)); i += len(m.group(1)); continue
            j, inq = i, False
            while j < n:
                if q[j] == '"': inq = not inq
                elif q[j] == "]" and not inq: j += 1; break
                j += 1
            else: raise ValueError(f"no field tag: {q[i:i + 60]!r}")
            toks.append(("atom", q[i:j])); i = j
        pos = 0
        def operand():
            nonlocal pos
            t = toks[pos]; pos += 1
            if t == "(":
                v = expr()
                if toks[pos] != ")": raise ValueError("bracket")
                pos += 1; return v
            if not isinstance(t, tuple): raise ValueError(f"operand expected, got {t}")
            return self.atom(t[1])
        def expr():   # AND, OR and NOT from left to right, as PubMed reads them
            nonlocal pos
            v = operand()
            while pos < len(toks) and toks[pos] in ("AND", "OR", "NOT"):
                op = toks[pos]; pos += 1; r = operand(); v = v & r if op == "AND" else v | r if op == "OR" else v - r
            return v
        v = expr()
        if pos != len(toks): raise ValueError("left over")
        return v

WORLD = [None]; NEAR = [None]
def fake_get(endpoint, params, post=False):
    assert endpoint == "esearch.fcgi", endpoint
    W = WORLD[0]; W.calls += 1; ids = W.find(params["term"]); k = int(params.get("retmax", 0))
    return json.dumps({"esearchresult": {"count": str(len(ids)), "idlist": sorted(ids, key=int)[:k]}})
def fake_similar(ids, size=40): return {str(i): list((NEAR[0] or {}).get(str(i), [])) for i in ids}
eutils._get = S._get = fake_get; SA.similar = fake_similar

# ---------------------------------------------------------------- a made-up review on disk
PMID = "99000001"
def make(root, spec):
    """spec: concepts [{id, name, terms: [(term, readers who proposed it, chosen)]}], groups [(n, {concept: [terms]})] (records that are
    no test records), tests [(id, 'dev'|'val', {concept: [terms]})], packet (the three fields), optional: design, elements, extra (sets of further terms)."""
    ids = [c["id"] for c in spec["concepts"]]; sets, n = {}, 0; allids = []
    def put(rid, terms):
        allids.append(rid)
        for ts in terms.values():
            for t in ts: sets.setdefault(norm(t), set()).add(rid)
    for k, terms in spec["groups"]:
        for _ in range(k): n += 1; put(str(n), terms)
    for rid, _, terms in spec["tests"]: put(rid, terms)
    allids += [r for r in spec.get("_recs", []) if r not in set(allids)]
    for t, v in (spec.get("extra") or {}).items(): sets.setdefault(norm(t), set()).update(v)
    W = World(sets, allids, spec.get("unknown", "empty")); W.memo = spec.setdefault("_memo", {}); T = [x[0] for x in spec["tests"]]; dev = [x[0] for x in spec["tests"] if x[1] == "dev"]; val = [x[0] for x in spec["tests"] if x[1] == "val"]
    design = f" AND {S.COCHRANE_RCT}" if spec.get("design") else ""
    stats = {}
    for c in spec["concepts"]:
        rows = []
        for t, who, chosen in c["terms"]:
            s = W.atom(t); row = {"term": t, "votes": len(who), "records": len(s), "dev": sorted(s & set(dev)), "val": sorted(s & set(val)), "member": True, "warnings": None}
            if chosen: row["chosen"] = f"core term ({len(who)} of 7 readers)"
            rows.append(row)
        stats[c["id"]] = {"terms": rows, "block_records": len(set().union(*[W.atom(t) for t, _, ch in c["terms"] if ch]))}
    block = lambda c, drop=None: set().union(*[W.atom(x["term"]) for x in stats[c]["terms"] if x.get("chosen") and x["term"] != drop] or [set()])
    def joined(dc=None, dt=None):
        s = set(W.all)
        for c in ids: s &= block(c, dt if c == dc else None)
        return s & W.find("all[sb]" + design) if design else s
    J0 = joined(); rows = []
    for c in ids:
        ch = [x for x in stats[c]["terms"] if x.get("chosen")]
        for x in ch:
            if len(ch) == 1: continue
            j = joined(c, x["term"]); rows.append({"concept": c, "term": x["term"], "why": x["chosen"], "votes": x["votes"], "records": x["records"], "delta_records": len(J0) - len(j),
                                                    "delta_dev": len((J0 - j) & set(dev)), "delta_val": len((J0 - j) & set(val))})
    rows.sort(key=lambda r: -r["delta_records"])
    readers = [{"blocks": {c["id"]: [t for t, who, _ in c["terms"] if i in who] for c in spec["concepts"]},
                "test_set": [{"pmid": x, "route_type": "citation" if (int(x) + i) % 3 else "search", "route": "made up"} for x in T if (int(x) * 7 + i) % 5 != 0]} for i in range(1, 8)]
    d = f"{root}/runs/{PMID}"; shutil.rmtree(root, ignore_errors=True)
    for l in ("strands_v6", "optional_v6", "documents_v9"): os.makedirs(f"{d}/{l}")
    os.makedirs(f"{root}/data/extraction/{PMID}")
    W_ = lambda f, o: json.dump(o, open(f, "w"), indent=1)
    W_(f"{d}/strands_v6/frame.json", {"concepts": [{"id": c["id"], "name": c["name"]} for c in spec["concepts"]], "design": "RCT" if spec.get("design") else None})
    W_(f"{d}/strands_v6/merge_v4_diag.json", {"pooled_test_set": T, "development": dev, "validation": val, "saturation": {}, "stats": stats, "design_filter": bool(spec.get("design"))})
    W_(f"{d}/strands_v6/marginal_v4.json", {"total": len(J0), "dev_found": len(J0 & set(dev)), "val_found": len(J0 & set(val)), "terms": rows})
    W_(f"{d}/strands_v6/readers.json", readers); W_(f"{d}/strands_v6/manifest.json", {"pmid": PMID, "pubmed_cap": "2024-01-01"})
    W_(f"{d}/optional_v6/optional.json", {"elements": spec.get("elements") or []}); W_(f"{d}/optional_v6/manifest.json", {"pmid": PMID, "pubmed_cap": "2024-01-01"})
    W_(f"{root}/data/extraction/{PMID}/input_packet.json", {"pmid": PMID, "source": "made up for a test", "fields": spec["packet"]})
    R.EV = root
    W_(f"{d}/documents_v9/documents.json", {"pmid": PMID, "decision": "no", "packet_sha256": hashlib.sha256(R.packet_text(PMID)[0].encode()).hexdigest(), "question_sha256": V11.question_sha()})
    return W

FROZEN = "--rules frozen --fix-errors --no-reviews --documents documents_v9 --near 0.75 --near-limit 0.03 --limit-sure 0.1 --spelling --covered".split()
def run(mod, spec, tag, switches, near=None):
    """main() of one builder on a fresh copy of the made-up review. Returns what it wrote; 'exit' when it refused."""
    root = f"{TMP}/{tag}"; WORLD[0] = make(root, spec); NEAR[0] = near; R.EV = root
    argv, sys.argv = sys.argv, [f"{HERE}/scripts/{mod.__name__}.py", PMID, "strands_v6", "optional_v6", "out", *switches]; buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf): mod.main()
    except SystemExit as e: return {"exit": str(e.code)}
    except Exception as e: return {"exit": "ERROR " + repr(e)[:300]}
    finally: sys.argv = argv
    d = f"{root}/runs/{PMID}/out"; man = json.load(open(f"{d}/manifest.json"))
    return {"result": open(f"{d}/step8_v10.json", "rb").read(), "plan": open(f"{d}/final_plan.txt", "rb").read(), "files": sorted(os.listdir(d)),
            "manifest": {k: v for k, v in man.items() if k not in ("script_sha256", "ended")}, "log": re.sub(r"\[\d{4}-[^\]]+\]", "[time]", buf.getvalue()), "calls": WORLD[0].calls}
same = lambda a, b: all(a.get(k) == b.get(k) for k in ("result", "plan", "files", "manifest", "log", "exit"))

OK = [0, 0]; NOTES = []
def check(name, got, want):
    good = got == want; OK[not good] += 1
    print(f"  {'ok  ' if good else 'FAIL'} {name}" + ("" if good else f"\n         got  {got}\n         want {want}"))
    return good
def finding(text): NOTES.append(text); print(f"  FOUND {text}")

# ---------------------------------------------------------------- part 1: the functions
def part1():
    print("PART 1. The new functions, called with hand-made inputs")
    sw = V11.same_word
    for a, b, want in [("influenza[tiab]", "influenza*[tiab]", True), ("vaccin*[tiab]", "vaccination[tiab]", True), ("vaccination[tiab]", "vaccine[tiab]", False),
                       ('"heart failure"[tiab]', '"heart fail*"[tiab]', True), ("influenza[ti]", "influenza*[tiab]", True), ("Influenza[mh]", "influenza[tiab]", False),
                       ('"type 1 diabetes"[tiab]', '"type 2 diabetes"[tiab]', False), ("anti-seizure[tiab]", '"anti seizure*"[tiab]', True), ('"Influenza"[tiab]', "influenza[tiab]", True),
                       ("diabetes[tiab]", '"gestational diabetes"[tiab]', False)]:
        check(f"same_word({a}, {b})", sw(a, b), want)
    for a, b in [("child*[tiab]", "childbirth[tiab]"), ("arth*[tiab]", "arthroplasty[tiab]")]:
        if sw(a, b): print(f"  note same_word({a}, {b}) is True: a word that only begins with the letters of a truncated main word counts too. Harmless: the main word already finds its records, so it adds none and never reaches the share")
    nt = V11.never_tested
    check("never_tested: the heading with the best match of a concept, not the heading of every alternative",
          nt({"A": [["alt one", "H1[mh]", 0.5], ["alt two", "H2[mh]", 1.0]]}, [], {}), {("A", "H2[mh]"): "main heading"})
    check("never_tested: among equal matches the first alternative", nt({"A": [["a", "H1[mh]", 1.0], ["b", "H2[mh]", 1.0]]}, [], {}), {("A", "H1[mh]"): "main heading"})
    check("never_tested: an alternative without a heading is passed over", nt({"A": [["a", None, 0], ["b", "H2[mh]", 0.2]], "B": [["c", None, 0]]}, [], {}), {("A", "H2[mh]"): "main heading"})
    a8 = [{"concept": "A", "term": "influenza[tiab]", "meets_protection_bar": True}, {"concept": "B", "term": "vaccin*[tiab]", "meets_protection_bar": False}, {"concept": "C", "term": None}]
    bl = {"A": ["influenza[tiab]", "influenza*[tiab]", "flu[tiab]"], "B": ["vaccin*[tiab]", "vaccination[tiab]", "influenza*[ti]"]}
    check("never_tested: the main word of every concept, whether or not it meets the bar, and its other truncation in the same block (decision of the study lead)",
          nt({}, a8, bl), {("A", "influenza[tiab]"): "main word", ("A", "influenza*[tiab]"): "main word in another truncation", ("B", "vaccin*[tiab]"): "main word", ("B", "vaccination[tiab]"): "main word in another truncation"})
    got = nt({"A": [["vaccines", "Vaccines[mh]", 1.0]], "B": [["infection", "Infections[mh]", 1.0]]}, [], {"A": ["Vaccines[mh]"], "B": ["Infections[mh]", "Vaccines[mh]"]})
    check("never_tested: by concept and term: the main heading of concept A is not fixed where it stands in the block of concept B", got, {("A", "Vaccines[mh]"): "main heading", ("B", "Infections[mh]"): "main heading"})
    pays = V11.pays
    check("pays: off (share 0) is never true", [pays("A", "t", 10**9, 1, 0.0, {}), pays("A", "t", 5, 0, 0, {})], [False, False])
    check("pays: a fixed term is never tested in its concept, and is tested in another", [pays("A", "t", 900, 1000, 0.1, {("A", "t"): "main heading"}), pays("B", "t", 900, 1000, 0.1, {("A", "t"): "main heading"})], [False, True])
    check("pays: 99 of 1000 at 0.1 is not tested, 100 of 1000 is", [pays("A", "t", 99, 1000, 0.1, {}), pays("A", "t", 100, 1000, 0.1, {})], [False, True])
    edge = [n for n in range(10, 100001, 10) if not pays("A", "t", n // 10, n, 0.1, {})]
    check("pays: a term that brought exactly 10% is tested, for every total from 10 to 100,000 that divides by ten (no slip of floating point)", len(edge), 0)

# ---------------------------------------------------------------- part 2: made-up reviews, one clause each
VAC, VACW, VACS, VACN, IMM, JAB = "Vaccines[mh]", "vaccine[tiab]", "vaccine*[tiab]", "vaccination[tiab]", "immunization[tiab]", "jab[tiab]"
IH, TRH, ICW, ISW, TRW = '"Immunocompromised Host"[mh]', "Transplantation[mh]", "immunocompromised[tiab]", "immunosuppressed[tiab]", "transplant*[tiab]"
ALL7 = list(range(1, 8))
def review1(plural=False):
    """Two concepts. Every protected term is given a clause of the rule (see WANT1)."""
    AX, BX = [VAC, VACW, VACS], [IH, ICW]; T = [str(900000 + i) for i in range(1, 21)]
    A = [(VAC, ALL7, True), (VACW, ALL7, True), (VACS, ALL7, True), (VACN, [1, 2, 3, 4, 5, 6], True), (IMM, [1, 2, 3, 4], True), (JAB, [1], True)] + ([("vaccinations[tiab]", [1, 2, 3], True)] if plural else [])
    B = [(IH, ALL7, True), (TRH, ALL7, True), (ICW, ALL7, True), (ISW, [1, 2, 3, 4, 5], True), (TRW, [1, 2, 3, 4, 5], True)]
    groups = [(400, {"A": [VACN], "B": BX}), (340, {"A": [VACS], "B": BX}), (340, {"A": [VAC], "B": BX}), (300, {"A": [IMM], "B": BX}), (30, {"A": [JAB], "B": BX}), (150, {"A": [VACW, VACS], "B": BX}),
              (340, {"A": AX, "B": [TRH]}), (340, {"A": AX, "B": [TRW]}), (340, {"A": AX, "B": [ISW]}), (340, {"A": AX, "B": [IH]}), (340, {"A": AX, "B": [ICW]})]
    if plural: groups.append((100, {"A": [VACN, "vaccinations[tiab]"], "B": BX}))
    tests = []
    for i, t in enumerate(T, 1):
        a = [VACW, VACS] + ([VAC] if i <= 15 else []) + ([VACN] if i <= 6 else []) + ([IMM] if i <= 2 else []) + (["vaccinations[tiab]"] if plural and i <= 3 else [])
        b = [ISW, IH] if i == 19 else [TRW] if i == 20 else [ICW] + ([IH] if i <= 8 else []) + ([TRH] if i <= 4 else []) + ([ISW] if i == 1 else []) + ([TRW] if i == 2 else [])
        tests.append((t, "dev" if i <= 13 or i == 19 else "val", {"A": a, "B": b}))
    return {"concepts": [{"id": "A", "name": "Vaccines", "terms": A}, {"id": "B", "name": "Immunocompromised host / transplantation", "terms": B}], "groups": groups, "tests": tests,
            "packet": {"Review title": "Vaccination and vaccines (the jab) in immunosuppressed transplant recipients", "Review objectives": "To summarise the evidence.", "Review question": "Population: transplant recipients."}}
WANT1 = {("A", VACN): "removed",                                        # the team's own word, 400 of 3,280 records, no test record needs it
         ("A", VACS): "never tested: main word in another truncation",  # the team's own word, 340 records; the main word is vaccine[tiab]
         ("A", VAC): "never tested: main heading",
         ("A", VACW): "never tested: main word",
         ("A", JAB): "not tested: under the share",                     # the team's own word, 30 records
         ("B", IH): "never tested: main heading",                       # the heading of the first alternative of the name
         ("B", TRH): "removed",                                         # the heading of the second alternative, 340 records, no test record needs it
         ("B", ICW): "never tested: main word",
         ("B", ISW): "kept: headings alone",                            # without it, test record 900019 is found in B only through "Immunocompromised Host"[mh]
         ("B", TRW): "kept: a test record needs it"}                    # only it finds test record 900020 (a validation record)

def review2(readers_elderly=(1, 2, 3, 4, 5)):
    """A protected word written in two forms (merged by R5), and a protected word that becomes the last term of its block."""
    T = [str(900000 + i) for i in range(1, 13)]; AX, CX, Q = [VAC, VACW], ["Aged[mh]", "elderly[tiab]"], '"vaccination"[tiab]'
    A = [(VAC, ALL7, True), (VACW, [1, 2, 3, 4, 5], True), (VACN, [1, 2, 3, 4], True), (Q, [5, 6, 7], True)]; C = [("Aged[mh]", ALL7, True), ("elderly[tiab]", list(readers_elderly), True)]
    groups = [(900, {"A": [VACN, Q], "C": CX}), (300, {"A": [VAC], "C": CX}), (200, {"A": [VACW], "C": CX}), (500, {"A": AX, "C": ["Aged[mh]"]}), (400, {"A": AX, "C": ["elderly[tiab]"]})]
    tests = [(t, "dev" if i <= 8 else "val", {"A": AX + ([VACN, Q] if i <= 4 else []), "C": ["elderly[tiab]"] + (["Aged[mh]"] if i <= 6 else [])}) for i, t in enumerate(T, 1)]
    return {"concepts": [{"id": "A", "name": "Vaccines", "terms": A}, {"id": "C", "name": "Older adults", "terms": C}], "groups": groups, "tests": tests,
            "packet": {"Review title": "Vaccination of elderly people", "Review objectives": "To summarise the evidence.", "Review question": "Population: elderly people."}}

def review5():
    """The decision on the main word. Concept A: immunization[tiab] is the main word (6 of 7 readers, 12 of 20 test records, so under the bar), one of the
    team's own words, 400 of 2,050 records, and no test record needs it. jab[tiab] is one of the team's own words, 500 records, no test record.
    Concept B: elderly[tiab] is the main word (5 of 7 readers, 10 of 20 test records), no word of the team, 300 records: nothing protects it."""
    T = [str(900000 + i) for i in range(1, 21)]; SHOT, AGED, ELD = "shot[tiab]", "Aged[mh]", "elderly[tiab]"
    A = [(VAC, ALL7, True), (IMM, [1, 2, 3, 4, 5, 6], True), (JAB, [1], True), (SHOT, [1, 2, 3], True)]; B = [(AGED, ALL7, True), (ELD, [1, 2, 3, 4, 5], True)]
    groups = [(400, {"A": [IMM], "B": [AGED]}), (500, {"A": [JAB], "B": [AGED]}), (800, {"A": [VAC], "B": [AGED]}), (30, {"A": [SHOT], "B": [AGED]}), (300, {"A": [VAC], "B": [ELD]})]
    tests = [(t, "dev" if i % 3 else "val", {"A": [SHOT] + ([VAC] if i <= 16 else []) + ([IMM] if i <= 12 else []), "B": [AGED] + ([ELD] if i <= 10 else [])}) for i, t in enumerate(T, 1)]
    return {"concepts": [{"id": "A", "name": "Vaccines", "terms": A}, {"id": "B", "name": "Aged", "terms": B}], "groups": groups, "tests": tests,
            "packet": {"Review title": "Immunization and the jab in older people", "Review objectives": "To summarise the evidence.", "Review question": "Population: older people."}}

def review4():
    """The main heading of concept A also stands in the block of concept B, where it is no heading of B's name."""
    T = [str(900000 + i) for i in range(1, 13)]; INF, INW = "Infections[mh]", "infection*[tiab]"
    A = [(VAC, ALL7, True), (VACW, ALL7, True)]; B = [(INF, ALL7, True), (VAC, [1, 2], True), (INW, ALL7, True)]
    groups = [(300, {"A": [VAC], "B": [INF, INW]}), (500, {"A": [VAC, VACW], "B": []}), (400, {"A": [VACW], "B": [INF, INW]}), (200, {"A": [VACW], "B": [INF]}), (200, {"A": [VACW], "B": [INW]})]
    tests = [(t, "dev" if i <= 8 else "val", {"A": [VACW] + ([VAC] if i <= 3 else []), "B": [INF, INW]}) for i, t in enumerate(T, 1)]
    return {"concepts": [{"id": "A", "name": "Vaccines", "terms": A}, {"id": "B", "name": "Infection", "terms": B}], "groups": groups, "tests": tests,
            "packet": {"Review title": "Shots and infection", "Review objectives": "To summarise the evidence.", "Review question": "Population: adults."}}

def v11_of(r): return {(c, t): (k, w) for c, t, k, w in json.loads(r["result"])["v11"]["terms"]}
def part2():
    print("\nPART 2. Made-up reviews, the real main(), PubMed as a set of made-up records")
    ON = ["--protect-share", "0.1"]
    print(" Review 1 (frozen switches): one protected term for every clause of the rule")
    s = review1(); a, b, z = run(V10, s, "r1_v10", FROZEN), run(V11, s, "r1_off", FROZEN), run(V11, s, "r1_zero", FROZEN + ["--protect-share", "0"])
    check("switch off: step8_v11.py writes what step8_v10.py writes (result file, string, files, log, manifest)", same(a, b), True)
    check("--protect-share 0 given: the same again", same(a, z), True)
    c = run(V11, s, "r1_on", FROZEN + ON); res, r10 = json.loads(c["result"]), json.loads(a["result"]); got = v11_of(c)
    print(f"   joined blocks {r10['merged_records']} records; version 10 final {r10['records']}, with the rule {res['records']}; test records found {res['dev']} dev, {res['val']} val (version 10: {r10['dev']}, {r10['val']})")
    for k, w in WANT1.items(): check(f"{k[0]} {k[1]} ({got.get(k, ('?',))[0]} records): {w}", got.get(k, (None, None))[1], w)
    check("no protected term is recorded that the rule's table does not hold", sorted(set(got) - set(WANT1)), [])
    check("the two removed terms are in v8.v7_pass_removed and not in the final terms", [[t in [e[1] for e in res["v8"]["v7_pass_removed"]], any(t in v for v in res["final_terms"].values())] for t in (VACN, TRH)], [[True, False]] * 2)
    check("the word kept for headings alone is in v8.r84_words_kept, with a cost over the 5% limit", [[w["term"], w["cost"] > w["limit_records"]] for w in res["v8"]["r84_words_kept"]], [[ISW, True]])
    check("every test record found before is found after (dev, val)", [res["dev"], res["val"]], [r10["dev"], r10["val"]])
    check("keys of the result: those of version 10 and v11", sorted(set(res) - set(r10)), ["v11"])
    check("manifest: protect_share only with the switch on", [c["manifest"].get("protect_share"), "protect_share" in b["manifest"]], [0.1, False])

    print(" Review 1, R9-2 with no cost limit (--near-limit 0), and the records only vaccination[tiab] brings are rich in near records")
    near = {"900001": [str(i) for i in range(1, 51)], "900002": [str(i) for i in range(1, 51)]}; sw = [x for x in FROZEN if x not in ("--near-limit", "0.03")]
    a, b = run(V10, s, "r1n_v10", sw, near), run(V11, s, "r1n_off", sw, near); c = run(V11, s, "r1n_on", sw + ON, near)
    check("switch off: the same as version 10", same(a, b), True)
    check("the near-records exception does not hold the protected word: vaccination[tiab] is removed", v11_of(c).get(("A", VACN), (0, ""))[1], "removed")
    check("R9-2 was at work in this run (near records in the string)", json.loads(c["result"])["v9"]["r92_near_terms_kept"]["near_records_in_the_string"], 50)

    print(" Review 1 without r85, without r82, without r84: the switch must be refused (reviewer's fix 1)")
    for name, rules in (("r85", "r82,r83,r84"), ("r82", "r83,r84,r85"), ("r84", "r82,r83,r85")):
        sw = ["--rules", rules] + FROZEN[2:]; a, b, c = run(V10, s, "r1x_v10", sw), run(V11, s, "r1x_off", sw), run(V11, s, "r1x_on", sw + ON)
        check(f"without {name}: --protect-share is refused, before any PubMed call", ["refused without r82, r84 and r85" in c.get("exit", ""), c.get("calls")], [True, None])
        check(f"without {name}, switch off: the same as version 10", same(a, b) and "exit" not in a, True)

    print(" Review 2: a protected word in two forms (reviewer's fix 2), and the main word of a concept that is under the bar")
    s = review2(); a, b = run(V10, s, "r2_v10", FROZEN), run(V11, s, "r2_off", FROZEN); c = run(V11, s, "r2_on", FROZEN + ON); res, r10 = json.loads(c["result"]), json.loads(a["result"]); got = v11_of(c)
    check("switch off: the same as version 10", same(a, b), True)
    alone = len(WORLD[0].atom(VACN) - WORLD[0].atom(VAC) - WORLD[0].atom(VACW))
    check(f"vaccination[tiab], written in two forms and merged by R5: its cost is measured again (stored 0, alone it brings {alone} of {res['merged_records']} joined records), and it is tested and removed",
          [got.get(("A", VACN)), res["v11"]["costs_measured_again"]], [(900, "removed"), [["A", VACN, 0, 900]]])
    check("one PubMed request more than version 10 up to the pass (the count of R5), and the switch off measures nothing again", [res["v8"]["pubmed_calls"]["R5 forms"] - r10["v8"]["pubmed_calls"].get("R5 forms", 0), json.loads(b["result"])["merged_forms"] == r10["merged_forms"]], [1, True])
    anc = {x["concept"]: x for x in res["v8"]["r82_text_anchors"]}
    check("elderly[tiab] (400 records, one of the team's own words) is the main word of its concept and under the bar: never tested", [anc["C"]["term"], anc["C"]["meets_protection_bar"], got.get(("C", "elderly[tiab]"), (0, ""))[1]], ["elderly[tiab]", False, "never tested: main word"])
    s = review2(readers_elderly=(1, 2, 3)); a, b = run(V10, s, "r2b_v10", FROZEN), run(V11, s, "r2b_off", FROZEN); c = run(V11, s, "r2b_on", FROZEN + ON); res = json.loads(c["result"]); got = v11_of(c)
    check("review 2 with elderly[tiab] proposed by 3 readers only (no main word in its concept), switch off: the same as version 10", same(a, b), True)
    check("elderly[tiab]: Aged[mh] goes first, so it is the last term of its block", [next(x["term"] for x in res["v8"]["r82_text_anchors"] if x["concept"] == "C"), got.get(("C", "elderly[tiab]"), (0, ""))[1]], [None, "never tested: the last term of its block"])

    print(" Review 3: review 1 with vaccinations[tiab] in the block as well, and \"vaccination\"[tiab] proposed by three readers (reviewer's note on R10-2)")
    s = review1(plural=True); s["concepts"][0]["terms"].append(('"vaccination"[tiab]', [5, 6, 7], False))
    a, b = run(V10, s, "r3_v10", FROZEN), run(V11, s, "r3_off", FROZEN); c = run(V11, s, "r3_on", FROZEN + ON); res, r10 = json.loads(c["result"]), json.loads(a["result"])
    check("switch off: the same as version 10", same(a, b), True)
    forms = lambda r: sorted(z[1] for z in (r["v10"]["r102_other_forms"] or {}).get("terms") or [])
    asread = lambda t: t.replace('"', "").lower()
    check("vaccination[tiab] is removed by the rule and R10-2 does not add it again, in either written form; vaccinations[tiab] stays",
          [v11_of(c)[("A", VACN)][1], [t for t in res["final_terms"]["A"] if asread(t) == VACN], "vaccinations[tiab]" in res["final_terms"]["A"], [t for t in forms(res) if asread(t) == VACN]], ["removed", [], True, []])
    print(f"   final search: version 10 {r10['records']} records, with the rule {res['records']}; other forms added by R10-2: version 10 {forms(r10)}, with the rule {forms(res)}")

    print(" Review 4: the main heading of concept A stands in the block of concept B too (reviewer's note on the key)")
    s = review4(); a, b = run(V10, s, "r4_v10", FROZEN), run(V11, s, "r4_off", FROZEN); c = run(V11, s, "r4_on", FROZEN + ON); res = json.loads(c["result"]); got = v11_of(c)
    check("switch off: the same as version 10", same(a, b), True)
    check(f"Vaccines[mh] is fixed in concept A and tested in concept B, where it brought {got.get(('B', VAC), (0,))[0]} of {res['merged_records']} records and no test record needs it: removed there only",
          [got.get(("A", VAC), (0, ""))[1], got.get(("B", VAC), (0, ""))[1], VAC in res["final_terms"]["A"], VAC in res["final_terms"]["B"]], ["never tested: main heading", "removed", True, False])
    check("every test record found before is found after (dev, val)", [res["dev"], res["val"]], [json.loads(a["result"])["dev"], json.loads(a["result"])["val"]])

    print(" Review 5: the decision on the main word")
    s = review5(); a, b = run(V10, s, "r5_v10", FROZEN), run(V11, s, "r5_off", FROZEN); c = run(V11, s, "r5_on", FROZEN + ON); res, r10 = json.loads(c["result"]), json.loads(a["result"]); got = v11_of(c)
    check("switch off: the same as version 10", same(a, b), True)
    anc = {x["concept"]: x for x in res["v8"]["r82_text_anchors"]}
    check("the main words: immunization[tiab] (one of the team's own words) and elderly[tiab] (not protected), both under the bar",
          [[anc[k]["term"], anc[k]["meets_protection_bar"], anc[k]["protected"]] for k in "AB"], [[IMM, False, True], ["elderly[tiab]", False, False]])
    print(f"   joined blocks {res['merged_records']} records; immunization[tiab] brought {got[('A', IMM)][0]}, jab[tiab] {got[('A', JAB)][0]}")
    check("immunization[tiab], main word under the bar, at least 10%, needed by no test record: never tested, and in the final search", [got[("A", IMM)][1], IMM in res["final_terms"]["A"]], ["never tested: main word", True])
    check("jab[tiab], one of the team's own words, at least 10%, no test record: removed", [got[("A", JAB)][1], JAB in res["final_terms"]["A"]], ["removed", False])
    check("elderly[tiab], a main word that nothing protects: the pass removes it as version 10 does, and it is no protected term in the record",
          [["B", "elderly[tiab]"] in [z[:2] for z in r10["v8"]["v7_pass_removed"]], ["B", "elderly[tiab]"] in [z[:2] for z in res["v8"]["v7_pass_removed"]], ("B", "elderly[tiab]") in got, anc["B"]["in_final_string"]], [True, True, False, False])
    check("every test record found before is found after (dev, val)", [res["dev"], res["val"]], [r10["dev"], r10["val"]])
    sys.path.insert(0, f"{HERE}/scripts"); import run_full as F
    num = {"A": "concept 1", "B": "concept 2"}
    print("   the report on the main words: " + F.rule_facts("r82", res["v8"], num))
    check("the report names the removed main word as removed", "concept 2: elderly[tiab] was already in the block, and was removed in part 6" in F.rule_facts("r82", res["v8"], num), True)
    for x in F.protected_lines(res, [], num): print("   " + x)

# ---------------------------------------------------------------- part 3: random made-up reviews
def random_spec(rng):
    nc = rng.choice([2, 2, 3, 3, 4]); words = rng.sample(["cardio", "renal", "hepat", "neuro", "pulmon", "gastr", "derma", "onco", "immun", "endocr", "ortho", "pediat", "geriat", "psych", "nephro", "hemat"], 2 * nc)
    nrec, ntest = rng.choice([1500, 3000]), rng.choice([10, 25, 45, 70]); recs = [str(i) for i in range(1, nrec + 1)]; T = [str(900000 + i) for i in range(1, ntest + 1)]
    concepts, extra, picked = [], {}, []
    for k in range(nc):
        w1, w2 = words[2 * k], words[2 * k + 1]; two = rng.random() < 0.5; name = f"{w1}logy / {w2}logy" if two else f"{w1}logy"
        pool = [f"{w1.capitalize()}logy[mh]", f'"{w1.capitalize()}logy Diseases"[mh]', f"{w1}logy[tiab]", f"{w1}log*[tiab]", f'"{w1}logy"[tiab]', f"{w1}logies[tiab]", f'"{w1}logy care"[tiab]', f"{w1}logy[ti]", f"{w1}logy[tw]",
                f"{w2.capitalize()}logy[mh]", f"{w2}logy[tiab]", f"{w2}logic*[tiab]", f'"{w2}logy unit"[tiab]', f"x{w1}ase[tiab]", f"x{w2}ine[tiab]", f"X{w1}ase[nm]", f'"{w2} centre"[tiab]', f'"{w2} center"[tiab]', f"Z{w2}[mh]"]
        terms = rng.sample(pool, rng.randint(4, len(pool))); rows = []
        for t in terms:
            who = [i for i in range(1, 8) if rng.random() < rng.choice([0.2, 0.5, 0.9, 1.0])] or [rng.randint(1, 7)]; rows.append([t, who, (len(who) >= 4 and rng.random() < 0.8) or rng.random() < 0.3])   # now and then the merge leaves out a word most readers proposed, so that R8-2 adds it
            if norm(t) not in extra:
                p, q = rng.choice([0.002, 0.01, 0.03, 0.08, 0.2, 0.4]), rng.choice([0.0, 0.2, 0.6, 0.9, 1.0])
                extra[norm(t)] = {r for r in recs if rng.random() < p} | {r for r in T if rng.random() < q}
        if not any(r[2] for r in rows): rows[0][2] = True
        concepts.append({"id": "ABCD"[k], "name": name, "terms": [tuple(r) for r in rows]}); picked += [t for t, _, _ in rows]
    pw = [re.sub(r"\[[^\]]+\]$", "", t).strip('"').rstrip("*") for t in picked if rng.random() < 0.45]
    extra["adult[mh]"] = {r for r in recs if rng.random() < 0.5} | set(T); extra["review[pt:noexp]"] = {r for r in recs if rng.random() < 0.05}
    els = [{"id": "P1", "kind": "population", "block": "(adult[mh])", "protocol_quote": "adults"}] * (rng.random() < 0.5) + [{"id": "H1", "kind": "humans"}] * (rng.random() < 0.3) + [{"id": "O1", "kind": "outcome", "block": f"({picked[0]} OR adult[mh])"}] * (rng.random() < 0.3)
    return {"concepts": concepts, "groups": [], "tests": [(t, "dev" if i % 3 else "val", {}) for i, t in enumerate(T)], "extra": extra,
            "packet": {"Review title": " ".join(pw), "Review objectives": "made up", "Review question": "made up"}, "design": rng.random() < 0.25, "elements": els, "unknown": "hash", "_recs": recs, "_T": T}
def rule_again(res, m, W, share):
    """The v7 pass written again from the words of the rule (frozen rules, no --near): which terms go, which words stay for headings alone."""
    ids = list(res["final_terms"]); hits = {c: {x["term"]: set(x.get("dev", [])) | set(x.get("val", [])) for x in m["stats"][c]["terms"]} for c in ids}
    order = [(c, t) for c, t, _ in res["test_order"]]; cost = {(c, t): k for c, t, k in res["test_order"]}; prot = set(res["protected"]); total = res["_total"]
    fixed = {}
    for c0, lst in res["anchors"].items():   # the heading that matches the name of the concept best, fixed in that concept
        best = None
        for i, (alt, t, sc) in enumerate(lst):
            if t and (best is None or sc > best[0]): best = (sc, t)
        if best: fixed[(c0, best[1])] = 1
    blocks = {c: [t for cc, t in order if cc == c] + [y for z in res["merged_forms"] if z[0] == c for y in z[2]] for c in ids}
    for x in res["v8"]["r82_text_anchors"] or []:   # the main word of the concept, whether or not it meets the bar, in any truncation
        if x.get("term"):
            for t in blocks[x["concept"]] + [x["term"]]:
                if t == x["term"] or V11.same_word(t, x["term"]): fixed[(x["concept"], t)] = 1
            if x.get("inside_chosen_term"): fixed[(x["concept"], x["inside_chosen_term"])] = 1   # second review, fault 2: the broader chosen term that holds a main word which was not added
    sfx = "".join(V11.HUMANS if d["kind"] == "humans" else f" AND {res['_blocks'][d['id']]}" for d in res["decisions"] if d.get("added"))
    f83 = res["v8"].get("r83_trial_filter") or {}; design = f" AND {f83['filter']}" if f83.get("filter") else ""
    T = set(m["pooled_test_set"]); S_ = W.find(f"all[sb]{design}{sfx}") & T if (design or sfx) else set(T)
    def found(cu):
        s = set(S_)
        for c in ids: s &= set().union(*[hits[c][t] for t in cu[c]])
        return s
    noev = {tuple(z) for z in res["words_dropped_no_evidence"]}
    cur = {c: [t for cc, t in order if cc == c and (c, t) not in noev] for c in ids}; keep = found(cur); gone, held = [], []; head = lambda t: bool(V11.HEAD.search(t))
    for c, t in order:
        if t not in cur[c] or len(cur[c]) == 1: continue                                   # the last term of a block is never tested
        if t in prot and (not share or (c, t) in fixed or cost[(c, t)] < share * total): continue   # protected: tested only when it pays its way and is not fixed
        if not head(t) and cost[(c, t)] < 0.01 * total: continue                           # a text word under the floor is not tested
        rest = {**cur, c: [y for y in cur[c] if y != t]}
        if not keep <= found(rest): continue                                               # a test record needs it
        if not head(t) and (t in prot or cost[(c, t)] < res["v8"]["r84_limit"] * res["narrowed_records"]):
            text = set().union(*[hits[c][y] for y in rest[c] if not head(y)] or [set()]); heads = set().union(*[hits[c][y] for y in rest[c] if head(y)] or [set()])
            if (hits[c][t] - text) & heads: held.append((c, t)); continue                   # a test record would rest on headings alone
        cur = rest; gone.append((c, t))
    return gone, held, fixed

def part3(n):
    print(f"\nPART 3. {n} random made-up reviews")
    SETS = [("frozen", FROZEN), ("frozen10", ["--rules", "frozen10"]), ("R8-1 passes", "--rules r81,r82,r83,r84 --fix-errors --spelling --covered".split()), ("version 7", []),
            ("near without limit", "--rules frozen --near 0.75 --covered".split()), ("R8-1, half the evidence", "--rules r81,r84,r85 --no-sets --evidence-share 0.5 --limit-sure 0.1".split()),
            ("no near", "--rules frozen --fix-errors --limit-sure 0.1 --spelling --covered".split())]
    off = {k: [0, 0] for k, _ in SETS}; cov = {}; on_runs = on_same = 0; bad = []; tested = removed = kept84 = never = 0; changed = again = 0
    for i in range(n):
        rng = random.Random(1000 + i); spec = random_spec(rng)
        near = {t: [str(rng.randint(1, len(spec["_recs"]))) for _ in range(30)] for t in spec["_T"]}
        for name, sw in SETS:
            a, b = run(V10, spec, "f_v10", sw, near), run(V11, spec, "f_off", sw, near); ok = same(a, b); off[name][0] += ok; off[name][1] += 1
            if not ok: bad.append((i, name, [k for k in ("result", "plan", "files", "manifest", "log", "exit") if a.get(k) != b.get(k)]))
            if "exit" in a: cov["refused or failed (the same in both)"] = cov.get("refused or failed (the same in both)", 0) + 1; continue
            x = json.loads(a["result"]); v8, v9 = x["v8"], x["v9"]   # what these runs went through
            for k, hit in [("a limit added", any(z.get("added") for z in x["decisions"])), ("trial filter", bool((v8.get("r83_trial_filter") or {}).get("form_used"))), ("duplicate forms merged", x["duplicate_forms_merged"] > 0),
                           ("R6 dropped a word", x["dropped_no_evidence"] > 0), ("R8-2 added a word", any(z.get("added") for z in v8.get("r82_text_anchors") or [])), ("R8-4 kept a word", bool(v8.get("r84_words_kept"))),
                           ("R9-2 kept a term", bool((v9.get("r92_near_terms_kept") or {}).get("terms"))), ("R8-1 removed a term", bool(v8.get("r81_removed"))), ("v7 pass removed a term", bool(v8["v7_pass_removed"])),
                           ("R10-2 added a form", bool(((x.get("v10") or {}).get("r102_other_forms") or {}).get("terms"))), ("R10-3 left a term out", bool(((x.get("v10") or {}).get("r103_covered_terms") or {}).get("terms"))),
                           ("review limit applied", bool((v9.get("r91_reviews_left_out") or {}).get("applied"))), ("a block with one term", any(k == 1 for k in x["terms"].values()))]: cov[k] = cov.get(k, 0) + bool(hit)
        sw = SETS[6][1]; a = run(V10, spec, "f_v10", sw, near); c = run(V11, spec, "f_on", sw + ["--protect-share", "0.1"], near)
        if "exit" in c or "exit" in a: bad.append((i, "rule on: refused", c.get("exit"))); continue
        res = json.loads(c["result"]); W = WORLD[0]; root = f"{TMP}/f_on/runs/{PMID}/strands_v6"; m = json.load(open(f"{root}/merge_v4_diag.json"))
        res["_total"] = json.load(open(f"{root}/marginal_v4.json"))["total"]; res["_blocks"] = {e["id"]: e.get("block") for e in spec["elements"]}; res["_blocks"]["OBS"] = V11.D_OBS
        gone, held, fixed = rule_again(res, m, W, 0.1); on_runs += 1
        got_gone = [(e[0], e[1]) for e in res["v8"]["v7_pass_removed"]]; got_held = [(w["concept"], w["term"]) for w in res["v8"]["r84_words_kept"] if "v7 pass" in w["kept_in"]]
        ok = gone == got_gone and sorted(held) == sorted(got_held)
        for cc, t, k, what in res["v11"]["terms"]:
            want = ("never" if (cc, t) in fixed else "under" if k < 0.1 * res["_total"] else "removed" if (cc, t) in gone else "headings" if (cc, t) in held else "needs or last")
            have = "never" if what.startswith("never tested: main") else "under" if what.startswith("not tested") else "removed" if what == "removed" else "headings" if what == "kept: headings alone" else "needs or last"
            ok &= want == have; never += have == "never"; removed += have == "removed"; kept84 += have == "headings"; tested += have in ("removed", "headings") or what == "kept: a test record needs it"
        p10, p11 = json.loads(a["result"]), res; changed += p10["string"] != p11["string"]
        ok &= [int(p11[k].split("/")[0]) >= p11["v8"]["v7_pass_test_records_protected"][k] for k in ("dev", "val")] == [True, True]
        asread = lambda c, t: (c, re.sub(r"[-\s]+", " ", t.replace('"', "").lower()).strip())   # as PubMed reads it
        ok &= not {asread(cc, t) for cc, t, k, what in res["v11"]["terms"] if what == "removed"} & {asread(cc, t) for cc in res["final_terms"] for t in res["final_terms"][cc]}; again += len(res["v11"]["costs_measured_again"])
        on_same += ok
        if not ok: bad.append((i, "rule on: differs from the pass written again", {"builder": got_gone, "again": gone, "held": [got_held, held]}))
    for name, _ in SETS: check(f"switch off, {name}: the same as version 10 in {off[name][0]} of {off[name][1]}", off[name][0], off[name][1])
    check(f"switch on (frozen rules, no --near): removals, words kept for headings alone and the record v11 are those of the pass written again, no kept test record is lost, and no removed protected term is in the final search in any written form, in {on_same} of {on_runs}", on_same, on_runs)
    print(f"   in these {on_runs} runs: protected terms tested {tested}, removed {removed}, kept for headings alone {kept84}; fixed terms recorded {never}; costs of protected terms in two forms measured again {again}; the string changed against version 10 in {changed}")
    print("   what the runs with the switch off went through (runs of " + str(sum(v[1] for v in off.values())) + "): " + "; ".join(f"{k} {v}" for k, v in sorted(cov.items())))
    for x in bad[:8]: print("   ", x)

if __name__ == "__main__":
    part1(); part2(); part3(int(sys.argv[1]) if len(sys.argv) > 1 else 40)
    print(f"\nchecks passed {OK[0]}, failed {OK[1]}; findings {len(NOTES)}")
    for x in NOTES: print(" - " + x)
    shutil.rmtree(TMP, ignore_errors=True)
