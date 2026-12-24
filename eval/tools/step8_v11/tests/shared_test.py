"""Test of the two new rules of the Step 8 builder of eval-c19: R11-3 (--cit-all) and R11-4 (--shared) of step8_v11.py.

No network, no model, no key. The real main() of the builder runs on made-up builds, against a made-up PubMed of its own:
every record is a number, a term finds a fixed set of records, and a query is worked out with AND, OR and NOT from left to
right, as PubMed does. So every count the builder gets is a true count of the made-up records, and what the test expects
is worked out here from the same records, not taken from the builder. Built on the machinery of test_offline_fake.py (a
copy in this folder): the stand-in of the similar articles, the way main() is called, and, for three stored builds of
epoch 2, its own stand-in PubMed.

The builder and its modules are read from e26/scripts and e26/ref and never written (run with python3 -B). Temporary files
go to tmp_shared/ and tmp_fake/ beside this file.

Usage: python3 -B shared_test.py [--no-defects] [--no-stored] [-v] [--builder DIR]
  --builder DIR take step8_v11.py from DIR instead of e26/scripts (a trial copy with a fix, or one with a fault put in to
                see that the checks notice it); DIR must also hold copies of the files the builder hashes
  --no-defects  leave out the two checks that show a defect of the present code (D1, D2 of the checker's report)
  --no-stored   leave out the three stored builds (switches off = eval-c18 bytes); the made-up builds still check it
Ends with "checks passed N, failed M" and exit code 1 on a failure.
"""
import contextlib, hashlib, io, json, os, re, shutil, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
SPAD = "work"
SCRIPTS, REF = f"{SPAD}/e26/scripts", f"{SPAD}/e26/ref"
sys.path.insert(0, REF); sys.path.insert(0, SCRIPTS); sys.path.insert(0, HERE)
import test_offline_fake as T          # the copy in this folder: no key, PubMed replaced, tmp_fake/ in this folder
import run_stirl4 as R, run_strands as S, similar_articles as SA, eutils
import step8_v11 as NEW, step8_v11_c18 as OLD
NEWDIR = os.path.abspath(sys.argv[sys.argv.index("--builder") + 1]) if "--builder" in sys.argv else SCRIPTS
if NEWDIR != SCRIPTS:   # a trial copy of the builder; its modules are the ones already loaded from e26/scripts
    import importlib.util
    _spec = importlib.util.spec_from_file_location("step8_v11", f"{NEWDIR}/step8_v11.py"); NEW = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(NEW); sys.modules["step8_v11"] = NEW
    print(f"builder under test: {NEWDIR}/step8_v11.py")
assert T.__file__.startswith(HERE) and NEW.__file__.startswith(NEWDIR) and OLD.__file__.startswith(REF) and R.__file__.startswith(SCRIPTS), "a module came from another folder"
MODS = {"new": NEW, "old": OLD}; ANCHORS = {k: m.text_anchors for k, m in MODS.items()}   # T.run replaces text_anchors of a module; the made-up builds use the real one
WORK = f"{HERE}/tmp_shared"; PMID = "99000001"; VERBOSE = "-v" in sys.argv
BASE = "--rules frozen --fix-errors --no-reviews --documents documents_v9 --test-answer --near 0.75 --near-limit 0.03 --limit-sure 0.1 --spelling --covered".split()
V11 = ["--protect-share", "0.1"]; BOTH = V11 + ["--cit-all", "--shared"]
HUMANS = " NOT (animals[mh] NOT humans[mh])"

class Engine:
    """The made-up PubMed."""
    def __init__(self): self.sets, self.all, self.n, self.asked, self.unknown = {}, set(), 0, [], set()
    @staticmethod
    def key(t): return " ".join(t.split()).lower()
    def add(self, ids, terms):
        self.all |= set(ids)
        for t in terms: self.sets.setdefault(self.key(t), set()).update(ids)
    def new(self, n, terms):
        ids = [str(50000000 + self.n + i) for i in range(n)]; self.n += n; self.add(ids, terms); return ids
    def tokens(self, q):
        out, buf, inq, i = [], "", False, 0
        def flush():
            nonlocal buf
            if buf.strip(): out.append(("t", buf.strip()))
            buf = ""
        while i < len(q):
            ch = q[i]
            if ch == '"': inq = not inq
            elif not inq and ch in "()": flush(); out.append((ch, ch)); i += 1; continue
            elif not inq and (i == 0 or q[i - 1] in " \n\t()"):
                m = re.match(r"(AND|OR|NOT)(?=[\s(]|$)", q[i:])
                if m: flush(); out.append(("o", m.group(1))); i += len(m.group(1)); continue
            buf += ch; i += 1
        flush(); return out
    def term(self, v):
        m = re.fullmatch(r"(\d+)\[uid\]", v)
        if m: return {m.group(1)} & self.all
        k = self.key(v)
        if k == "all[sb]": return set(self.all)
        if k not in self.sets: self.unknown.add(k); return set()
        return set(self.sets[k])
    def find(self, q):
        tk = self.tokens(q); pos = 0
        def operand():
            nonlocal pos
            if pos >= len(tk): raise ValueError("the query ends early: " + q[:300])
            k, v = tk[pos]; pos += 1
            if k == "t": return self.term(v)
            if k != "(": raise ValueError(f"unexpected {v!r} in: " + q[:300])
            s = expr()
            if pos >= len(tk) or tk[pos][0] != ")": raise ValueError("brackets do not balance: " + q[:300])
            pos += 1; return s
        def expr():
            nonlocal pos
            s = operand()
            while pos < len(tk) and tk[pos][0] == "o":
                op = tk[pos][1]; pos += 1; r = operand(); s = s & r if op == "AND" else s | r if op == "OR" else s - r
            return s
        s = expr()
        if pos != len(tk): raise ValueError("brackets do not balance: " + q[:300])
        return s
    def count(self, q): return len(self.find(q))
    def get(self, endpoint, params, post=False):
        assert endpoint == "esearch.fcgi", endpoint
        term, retmax = params["term"], int(params.get("retmax", 0)); self.asked.append(term)
        ids = sorted(self.find(term), key=int)
        return json.dumps({"esearchresult": {"count": str(len(ids)), "idlist": ids[:retmax]}})

class Case:
    """One made-up build: concepts with their terms, records, test records, proposed limits."""
    def __init__(self, name, concepts, packet="Alphaword and betaword in people", elements=()):
        self.name, self.E, self.concepts, self.packet, self.elements = name, Engine(), concepts, packet, list(elements)   # concepts: [(id, name, [chosen terms], [reader terms not chosen])]
        self.ids = [c[0] for c in concepts]; self.dev, self.val, self.cit, self.near, self.t = [], [], set(), [], 0
    def rec(self, n, *terms): return self.E.new(n, terms)
    def test(self, n, part, cit, *terms):
        """n test records of the development or validation part; cit: how many of them came through citations (the first ones)."""
        ids = [str(91000000 + self.t + i) for i in range(n)]; self.t += n; self.E.add(ids, terms)
        (self.dev if part == "dev" else self.val).extend(ids); self.cit |= set(ids[:n if cit is True else int(cit)]); return ids
    def string(self, blocks, sfx=""): return " AND ".join("(" + " OR ".join(f"({t})" for t in blocks[c]) + ")" for c in self.ids) + sfx
    def chosen(self): return {c[0]: list(c[2]) for c in self.concepts}
    def n(self, blocks, sfx=""): return self.E.count(self.string(blocks, sfx))
    def similar(self, ids, size=40): return {str(i): list(self.near) for i in ids}
    def write(self, root):
        E, ch, p = self.E, self.chosen(), PMID; T_ = self.dev + self.val; n0 = self.n(ch); D, V = set(self.dev), set(self.val)
        def put(f, x):
            os.makedirs(os.path.dirname(f), exist_ok=True); json.dump(x, open(f, "w"), indent=1)
        stats = {}
        for cid, name, terms, other in self.concepts:
            rows = []
            for t in list(terms) + list(other):
                h = E.find(f"({t})"); rows.append({"term": t, "votes": 7, "records": len(h), "dev": sorted(h & D), "val": sorted(h & V), **({"chosen": True} if t in terms else {})})
            stats[cid] = {"terms": rows, "block_records": E.count("(" + " OR ".join(f"({t})" for t in terms) + ")")}
        put(f"{root}/runs/{p}/strands_v6/frame.json", {"concepts": [{"id": c[0], "name": c[1], "broad_reading": "made up"} for c in self.concepts], "screening_only": []})
        put(f"{root}/runs/{p}/strands_v6/merge_v4_diag.json", {"stats": stats, "pooled_test_set": T_, "development": list(self.dev), "validation": list(self.val), "design_filter": False,
                                                           "saturation": {"observed": len(T_), "chao1": len(T_), "share_observed": 1.0}})
        put(f"{root}/runs/{p}/strands_v6/marginal_v4.json", {"total": n0, "terms": [{"concept": c, "term": t, "delta_records": n0 - self.n({**ch, c: [y for y in ch[c] if y != t]})} for c in self.ids for t in ch[c] if len(ch[c]) > 1]})
        put(f"{root}/runs/{p}/strands_v6/readers.json", [{"blocks": {c[0]: list(c[2]) + list(c[3]) for c in self.concepts},
                                                        "test_set": [{"pmid": x, "route_type": "citation" if x in self.cit else "search", "route": "made up"} for x in T_]} for _ in range(7)])
        for l in ("strands_v6", "optional_v6"): put(f"{root}/runs/{p}/{l}/manifest.json", {"pmid": p, "pubmed_cap": "2019-12-31"})
        put(f"{root}/runs/{p}/optional_v6/optional.json", {"elements": self.elements})
        put(f"{root}/data/extraction/{p}/input_packet.json", {"fields": {"Review title": self.packet, "Review objectives": "A made-up objective.", "Review question": "A made-up question."}})
        R.EV = root
        put(f"{root}/runs/{p}/documents_v9/documents.json", {"pmid": p, "packet_sha256": hashlib.sha256(R.packet_text(p)[0].encode()).hexdigest(), "decision": "no", "hand_made": True, "question_sha256": "made up"})

def run(which, case, tag, extra=(), base=BASE):
    """main() of the eval-c19 builder (new) or the eval-c18 builder (old) on a made-up build. Returns what it wrote, or its exit message."""
    mod = MODS[which]; mod.text_anchors = ANCHORS[which]; root = f"{WORK}/{case.name}/{tag}"; shutil.rmtree(root, ignore_errors=True); case.write(root)
    R.EV = root; eutils._get = S._get = case.E.get; SA.similar = case.similar; case.E.asked = []; case.E.unknown = set()
    argv, sys.argv = sys.argv, [mod.__file__, PMID, "strands_v6", "optional_v6", "out", *base, *extra]; buf, err, code, crash = io.StringIO(), io.StringIO(), None, None
    try:
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(err): mod.main()
    except SystemExit as e: code = e.code if e.code is not None else 0
    except Exception as e: crash = f"{type(e).__name__}: {e}"
    finally: sys.argv = argv; eutils._get = S._get = T.fake_get; SA.similar = T.fake_similar
    d = f"{root}/runs/{PMID}/out"; out = {"exit": code, "crash": crash, "folder": os.path.isdir(d), "asked": list(case.E.asked), "log": re.sub(r"\[\d{4}-[^\]]+\]", "[time]", buf.getvalue())}
    if crash and VERBOSE: print("   crash in", case.name, tag, crash)
    if not out["folder"]: return out
    man = json.load(open(f"{d}/manifest.json")); raw = open(f"{d}/step8_v10.json", "rb").read()
    out.update(result=raw, res=json.loads(raw), plan=open(f"{d}/final_plan.txt", "rb").read(), files=sorted(os.listdir(d)), manifest={k: v for k, v in man.items() if k not in ("script_sha256", "ended")})
    return out
WRITTEN = ("result", "plan", "files", "manifest", "log")
same = lambda a, b: a.get("folder") and b.get("folder") and all(a[k] == b[k] for k in WRITTEN)

ok = bad = 0; failed = []
def check(what, cond):
    global ok, bad
    ok += bool(cond); bad += not cond
    if not cond: failed.append(what); print("  FAILED:", what)
    elif VERBOSE: print("  ok:", what)
    return bool(cond)
def lines(o, word): return [l for l in o.get("log", "").split("\n") if word in l]
def cases_of(o): return ((o.get("res") or {}).get("v11_shared") or {}).get("cases") or []
UNTOUCHED = ("merged_records", "narrowed_records", "floor", "held_by_floor", "held_by_floor_written", "duplicate_forms_merged", "test_records_found_by_narrowed_string", "evidence_floor_on", "dropped_no_evidence",
             "decisions", "anchors", "protected", "saturation", "merged_forms", "words_dropped_no_evidence", "test_order")   # what a change of R11-4 must leave as it was
def untouched(a, b):
    """The keys of the result that R11-4 has no business with are the same in two results (b made without --shared)."""
    v8 = lambda r: {k: v for k, v in r["v8"].items() if k not in ("r82_text_anchors", "records_after_v7_pass", "pubmed_calls", "pubmed_calls_total")}
    v9 = lambda r: {k: v for k, v in r["v9"].items() if k in ("fix_errors", "no_reviews", "empty_error_objects", "r93_limits")}
    return [k for k in UNTOUCHED if a.get(k) != b.get(k)] + (["v8"] if v8(a) != v8(b) else []) + (["v9"] if v9(a) != v9(b) else []) + (["v11"] if a.get("v11") != b.get("v11") else [])

# ---------------------------------------------------------------------------------------------------------------------------
# The made-up terms. HA is "under" X in the tree: every record with HA is found by X (searched with its narrower headings),
# and Xn, the heading itself, finds only the records that carry X itself.
HA, WA, HB, WB = '"Alpha Narrow"[mh]', "alphaword[tiab]", '"Beta Type"[mh]', "betaword[tiab]"
X, Xn, N, PR = '"Omega Disorders"[mh]', '"Omega Disorders"[mh:noexp]', '"Nearby Things"[mh]', '"Prunable Thing"[mh]'
F, FS, SM, WC = "fibre[tiab]", "fibres[tiab]", "smallword[tiab]", "gammaword[tiab]"
H1 = {"id": "H1", "kind": "humans", "protocol_quote": "made up: studies in people"}

def heading_case(name, k1=700, e_dev=1, e_val=0, e_cit=True, n_dev=30, n_val=15, dev_cit=24, val_cit=10, bname="beta type outcome", b_terms=(HB, X, WB, N, PR)):
    """Block A holds the narrow heading HA, block B the broad heading X: X finds every record of HA.
    k1: records that pass block B through the narrower headings of X only (what the change removes). N is a heading that R9-2 keeps (its own
    records are the similar articles of the test records), PR a heading that the pruning removes (200 records, and no test record needs it).
    e_dev, e_val: test records that pass block B through the narrower headings only (what the change loses); e_cit: they came through citations."""
    c = Case(name, [("A", "alpha narrow condition", [HA, WA], []), ("B", bname, list(b_terms), [])], elements=[H1]); only_x = list(b_terms) == [X]
    reg = (WA, X, Xn) if only_x else (WA, WB)
    c.rec(k1, HA, X); c.rec(60, HA, X, HB if HB in b_terms else WB if WB in b_terms else Xn); c.rec(120, WA, WB); c.rec(50, WA, X, Xn); c.near = c.rec(10, WA, N)
    c.rec(3000, X, Xn); c.rec(800, WA); c.rec(20, HA, X, WA, WB); c.rec(30, HB, WA, WB); c.rec(40, HB); c.rec(40, N)
    if PR in b_terms: c.rec(200, WA, PR); c.rec(40, PR)
    c.test(e_dev, "dev", e_cit, HA, X); c.test(4, "dev", True, WA, X, Xn); c.test(5, "dev", True, HA, X, WA, HB, *reg); c.test(n_dev - e_dev - 9, "dev", max(0, dev_cit - (e_dev if e_cit else 0) - 9), *reg)
    c.test(e_val, "val", True, HA, X); c.test(2, "val", True, WA, X, Xn); c.test(n_val - e_val - 2, "val", max(0, val_cit - e_val - 2), *reg)
    assert len(c.dev) == n_dev and len(c.val) == n_val and len(c.cit & set(c.dev)) == dev_cit and len(c.cit) == dev_cit + val_cit, (name, len(c.dev), len(c.val), len(c.cit & set(c.dev)), len(c.cit))
    assert E_count(c, f"({HA}) NOT ({X})") == 0 and E_count(c, f"({X}) NOT ({HA})") > 0
    return c
def E_count(c, q): return c.E.count(q)

def same_case(name, need_b=1, main_word=False):
    """The same word F stands in block A and in block B. need_b: test records (development) that block B finds through F only."""
    if main_word:   # F is the main word of block A (it finds most test records of the block), and nothing protects it
        c = Case(name, [("A", "alpha narrow condition", [HA, F, SM], []), ("B", "beta type outcome", [HB, WB, F], [])], packet="Betaword in people")
        c.rec(400, F); c.rec(300, F, WB); c.rec(250, HA, WB); c.rec(50, HA, HB); c.rec(40, HB); c.rec(40, HA)
        c.test(need_b, "dev", True, HA, F); c.test(29, "dev", 23, F, WB); c.test(1, "val", True, F, WB); c.test(10, "val", 7, HA, WB, SM); c.test(3, "val", 0, HA, WB)
    else:
        c = Case(name, [("A", "alpha narrow condition", [HA, WA, F], []), ("B", "beta type outcome", [HB, WB, F, FS], [])])
        c.rec(200, F, WA); c.rec(100, F, WB); c.rec(400, F); c.rec(280, WA, WB); c.rec(15, HA, HB); c.rec(5, WA, FS); c.rec(40, HA); c.rec(40, HB)
        c.test(need_b, "dev", True, WA, F); c.test(1, "dev", True, WA, WB, FS); c.test(5, "dev", True, HA, HB, WA, WB); c.test(30 - need_b - 6, "dev", 24 - need_b - 6, WA, WB)
        c.test(1, "val", True, F, WB); c.test(13, "val", 7, WA, WB)
    assert len(c.dev) == 30 and len(c.val) == 14 and len(c.cit & set(c.dev)) == 24, (name, len(c.dev), len(c.val), len(c.cit & set(c.dev)))
    return c

P1 = {"id": "P1", "kind": "population", "protocol_quote": "made up: adults", "block": "adultish[tiab]"}
O1 = {"id": "O1", "kind": "outcome", "protocol_quote": "made up: an outcome", "block": "outcomeish[tiab]"}
def limit_case(name, n_dev=15, n_val=8, dev_cit=13, val_cit=8, lost_val=0, wide=False, no_b=False):
    """A population limit P1 that every test record passes (but lost_val validation records), and an outcome limit O1 that loses 3 development records.
    wide: the limit keeps most records (a cut under 30%). no_b: block B finds no test record, so the joined blocks find none."""
    c = Case(name, [("A", "alpha narrow condition", [HA, WA], []), ("B", "beta type outcome", [HB, WB], [])], elements=[O1, P1, H1])
    P, O = P1["block"], O1["block"]
    c.rec(600, WA, WB, *([P] if wide else [])); c.rec(90, WA, WB, P); c.rec(60, WA, WB, P, O); c.rec(250, WA, WB, O, *([P] if wide else [])); c.rec(40, HA); c.rec(40, HB); c.rec(20, HA, HB, WA, WB)
    b = () if no_b else (WB,)
    c.test(3, "dev", True, WA, P, *b); c.test(n_dev - 3, "dev", dev_cit - 3, WA, P, O, *b)
    c.test(lost_val, "val", True, WA, O, *b); c.test(n_val - lost_val, "val", val_cit - lost_val, WA, P, O, *b)
    assert len(c.dev) == n_dev and len(c.val) == n_val and len(c.cit & set(c.dev)) == dev_cit and len(c.cit) == dev_cit + val_cit
    return c
def dec(o, i): return next((d for d in (o.get("res") or {}).get("decisions", []) if d["id"] == i), {})

# ---------------------------------------------------------------------------------------------------------------------------
print("1. R11-4, a heading with its narrower headings: adopted")
c = heading_case("heading_adopted"); off = run("new", c, "off", V11); cit = run("new", c, "cit", V11 + ["--cit-all"]); on = run("new", c, "on", BOTH); r = on.get("res") or {}; k = (cases_of(on) or [{}])[0]
before = {"A": [HA, WA], "B": [HB, X, WB, N]}; after = {"A": [HA, WA], "B": [HB, Xn, WB, N]}; nb, na = c.n(before, HUMANS), c.n(after, HUMANS)
check("the builder ran to its end with both switches", on["folder"] and not on["crash"])
check("the pruning removed a heading first, so the search the rule starts from is smaller than the joined blocks", on["folder"] and [z[1] for z in r["v8"]["v7_pass_removed"]] == [PR] and nb == r["merged_records"] - 200 and nb < r["narrowed_records"])
check("one case, of the kind 'heading with its narrower headings', for X in block B, with the narrow heading of block A named", len(cases_of(on)) == 1 and k.get("kind") == "heading with its narrower headings" and (k.get("concept"), k.get("term"), k.get("new_term")) == ("B", X, Xn) and k.get("others") == [["A", HA]])
check("the case is recorded as changed, without a note and without 'by'", k.get("changed") is True and k.get("note") is None and "by" not in k)
check(f"its figures are those of the made-up records ({nb} -> {na} records, cut {1 - na / nb:.3f}; losses 1/30, 1/24, 1/45, 1/34)", (k.get("records_before"), k.get("records_after"), k.get("records_alone"), k.get("cut")) == (nb, na, na, round(1 - na / nb, 3))
      and (k.get("dev_lost"), k.get("citation_dev_lost"), k.get("all_lost"), k.get("citation_all_lost")) == ("1/30", "1/24", "1/45", "1/34") and k.get("upper90") == round(NEW.upper(1, 45), 4) and k["upper90"] < 0.1)
check("records_before and records_after of v11_shared", (r.get("v11_shared") or {}).get("records_before") == nb and (r.get("v11_shared") or {}).get("records_after") == na and set(r.get("v11_shared") or {}) == {"cases", "records_before", "records_after"})
check("the string holds X[mh:noexp] and not X[mh]", Xn in r.get("string", "") and X not in r.get("string", "") and r.get("final_terms") == after)
check("R10-2 did not bring X[mh] back, and R10-3 left the new term in", X not in json.dumps((r.get("v10") or {}).get("r102_other_forms")) and Xn not in json.dumps((r.get("v10") or {}).get("r103_covered_terms")))
check("the final count and the test records found are those of the changed string", r.get("records") == c.E.count(r.get("string", "x[tiab]")) and (r.get("dev"), r.get("val")) == ("29/30", "15/15"))
check("layout: one part per line, same records", ((r.get("v9") or {}).get("layout") or {}).get("one_part_per_line") is True)
check("the log has the line of the case and the closing line", len(lines(on, f'R11-4 heading with its narrower headings: {X} (B) searched without its narrower headings: {nb} -> {na} records, test records lost 1/45 -> CHANGED')) == 1
      and len(lines(on, "R11-4: 1 possible changes for terms that satisfy two blocks, 1 made")) == 1)
check("keys: v11_shared in the result, cit_all inside v11, shared and cit_all in the manifest", "v11_shared" in r and (r.get("v11") or {}).get("cit_all") is True and on["manifest"].get("shared") is True and on["manifest"].get("cit_all") is True)
check("a term kept by R9-2 was looked up after the change (the test records of the new term are known to the builder)", len(((r.get("v9") or {}).get("r92_near_terms_kept") or {}).get("terms") or []) == 1
      and ((r.get("v9") or {}).get("r92_near_terms_kept") or {}).get("needed_in_the_final_string") == [] and any(q.startswith(f"(({Xn})) AND (") for q in on["asked"]))
check("what R11-4 has no business with is as in the build without --shared: " + str(untouched(r, cit["res"])), on["folder"] and cit["folder"] and untouched(r, cit["res"]) == [])
check("without --shared the string keeps X[mh] and the result has no v11_shared", off["folder"] and off["res"]["final_terms"] == before and "v11_shared" not in off["res"] and "shared" not in off["manifest"] and "cit_all" not in off["manifest"] and "cit_all" not in off["res"]["v11"])
sh = run("new", c, "shared_only", V11 + ["--shared"]); k2 = (cases_of(sh) or [{}])[0]
check("--shared without --cit-all: the same change (20 citation-found development records are there), and no citation_all_lost", k2.get("changed") is True and "citation_all_lost" not in k2 and "cit_all" not in sh["res"]["v11"] and "cit_all" not in sh["manifest"] and sh["manifest"].get("shared") is True)
alarm = lines(on, "R9-2: the running count of the string is")
print(f"   not a check, see the report: after the change the log holds {len(alarm)} line(s) 'R9-2: the running count of the string is ..., PubMed counts ...'" + (f" ({alarm[0].split('] ', 1)[-1]}); records_by_subtraction {r['v9']['r92_near_terms_kept'].get('records_by_subtraction')}, records_after_trimming {r['v10'].get('records_after_trimming')}" if alarm else ""))
calls = (r.get("v8") or {}).get("pubmed_calls", {}).get("R11-4 shared terms"); print(f"   PubMed requests in the phase 'R11-4 shared terms' of this build: {calls} (of {(r.get('v8') or {}).get('pubmed_calls_total')} in all; {off['res']['v8']['pubmed_calls_total']} without the switches)")

print("2. R11-4, the same heading case: refused for its loss, by R9-3, and for a cut under 30%")
c = heading_case("heading_loss", e_dev=3); on = run("new", c, "on", BOTH); k = (cases_of(on) or [{}])[0]
check("3 of 30 development records lost: not changed, the string keeps X[mh]", k.get("changed") is False and k.get("dev_lost") == "3/30" and k.get("note") is None and "by" not in k and on["res"]["final_terms"]["B"] == [HB, X, WB, N] and Xn not in on["res"]["string"])
check("the log says 'not changed'", len(lines(on, "test records lost 3/45 -> not changed")) == 1 and len(lines(on, "R11-4: 1 possible changes for terms that satisfy two blocks, 0 made")) == 1)
cit = run("new", c, "cit", V11 + ["--cit-all"])
check("a case that was not changed leaves the result as without --shared, apart from its own record: " + str(untouched(on["res"], cit["res"])), untouched(on["res"], cit["res"]) == [] and on["res"]["string"] == cit["res"]["string"] and on["res"]["records"] == cit["res"]["records"])
c = heading_case("heading_devloss", e_dev=3, e_cit=False, n_dev=40, n_val=30); on = run("new", c, "on", BOTH); k = (cases_of(on) or [{}])[0]
check("3 of 40 development records lost, none of them citation-found, and the bound R9-3 would allow it (3 of 70): not changed, for the loss in the development part alone",
      k.get("changed") is False and (k.get("dev_lost"), k.get("citation_dev_lost"), k.get("all_lost")) == ("3/40", "0/24", "3/70") and k.get("upper90", 1) < 0.1 and "by" not in k and Xn not in on["res"]["string"])
c = heading_case("heading_r93", e_dev=0, e_val=2); on = run("new", c, "on", BOTH); k = (cases_of(on) or [{}])[0]
check("2 validation records lost of 45: every clause on the development part passes, and R9-3 refuses (by = R9-3)", k.get("changed") is False and k.get("by") == "R9-3" and k.get("dev_lost") == "0/30" and k.get("all_lost") == "2/45" and k.get("upper90") == round(NEW.upper(2, 45), 4) and k["upper90"] >= 0.1 and Xn not in on["res"]["string"])
c = heading_case("heading_small_cut", k1=60); on = run("new", c, "on", BOTH); k = (cases_of(on) or [{}])[0]
check("a cut under 30%: not changed", k.get("changed") is False and isinstance(k.get("cut"), float) and 0 < k["cut"] < 0.3 and k.get("all_lost") == "1/45" and X in on["res"]["final_terms"]["B"] and Xn not in on["res"]["string"])

print("3. R11-4, the citation clause with and without --cit-all")
c = heading_case("heading_citall", e_dev=0, n_dev=18, n_val=12, dev_cit=12, val_cit=10); sh = run("new", c, "shared_only", V11 + ["--shared"]); on = run("new", c, "on", BOTH); k1_, k2 = (cases_of(sh) or [{}])[0], (cases_of(on) or [{}])[0]
check("12 citation-found development records, none lost: not changed without --cit-all", k1_.get("changed") is False and k1_.get("citation_dev_lost") == "0/12" and k1_.get("all_lost") == "0/30" and "by" not in k1_)
check("the same with --cit-all: 22 citation-found records among all 30, none lost: changed", k2.get("changed") is True and k2.get("citation_all_lost") == "0/22" and Xn in on["res"]["string"])
c = heading_case("heading_citall_few", e_dev=0, n_dev=18, n_val=12, dev_cit=12, val_cit=7); on = run("new", c, "on", BOTH); k = (cases_of(on) or [{}])[0]
check("with 19 citation-found records among all test records: not changed", k.get("changed") is False and k.get("citation_all_lost") == "0/19")
c = heading_case("heading_citall_loss", e_dev=0, e_val=1, n_dev=18, n_val=12, dev_cit=12, val_cit=10); on = run("new", c, "on", BOTH); k = (cases_of(on) or [{}])[0]
check("with one test record lost: not changed", k.get("changed") is False and k.get("all_lost") == "1/30" and k.get("citation_all_lost") == "1/22" and "by" not in k)
c = heading_case("heading_citall_loss_big", e_dev=0, e_val=1, n_dev=18, n_val=24, dev_cit=12, val_cit=12); on = run("new", c, "on", BOTH); k = (cases_of(on) or [{}])[0]
check("with one of 42 test records lost (a validation record; the bound R9-3 would allow it): not changed, and not by R9-3", k.get("changed") is False and k.get("dev_lost") == "0/18" and k.get("all_lost") == "1/42" and k.get("citation_all_lost") == "1/24" and k.get("upper90", 1) < 0.1 and "by" not in k)

print("4. R11-4, terms that stay: protected, the last term of a block, never tested")
c = heading_case("heading_protected", bname="omega disorders outcome", b_terms=(X, WB, N)); on = run("new", c, "on", BOTH); k = (cases_of(on) or [{}])[0]
check("X is the heading that matches the name of its concept: the case is recorded with the note 'the term is protected', nothing is tested, the string keeps X[mh]",
      len(cases_of(on)) == 1 and k.get("changed") is False and k.get("note") == "the term is protected" and "cut" not in k and "records_alone" not in k and X in on["res"]["protected"] and on["res"]["final_terms"]["B"] == [X, WB, N] and Xn not in on["res"]["string"])
c = heading_case("heading_last", b_terms=(X,)); on = run("new", c, "on", BOTH); k = (cases_of(on) or [{}])[0]
check("X is the only term of its block: note 'it is the last term of its block', the string keeps X[mh]", len(cases_of(on)) == 1 and k.get("changed") is False and k.get("note") == "it is the last term of its block" and "cut" not in k and on["res"]["final_terms"]["B"] == [X])
c = same_case("same_main_word", main_word=True); on = run("new", c, "on", BOTH); ks = {x.get("concept"): x for x in cases_of(on)}
check("F is the main word of block A and nothing protects it: in A it is left alone with the note 'it is never tested (main word)'", len(cases_of(on)) == 2 and ks.get("A", {}).get("changed") is False and ks.get("A", {}).get("note") == "it is never tested (main word)"
      and "cut" not in ks.get("A", {}) and F not in on["res"]["protected"] and F in on["res"]["final_terms"]["A"])
check("and in block B, where it is no main word, it is tested and taken out", ks.get("B", {}).get("changed") is True and ks.get("B", {}).get("all_lost") == "1/44" and F not in on["res"]["final_terms"]["B"])

print("5. R11-4, the same term in two blocks")
c = same_case("same_term"); cit = run("new", c, "cit", V11 + ["--cit-all"]); on = run("new", c, "on", BOTH); r = on.get("res") or {}; ks = {x.get("concept"): x for x in cases_of(on)}
blocks = c.chosen(); nA, nB, n0 = c.n({**blocks, "A": [HA, WA]}), c.n({**blocks, "B": [HB, WB, FS]}), c.n(blocks)
check("two cases, one for each block, each naming the other block", len(cases_of(on)) == 2 and all(x.get("kind") == "same term" and x.get("new_term") is None for x in cases_of(on)) and ks.get("A", {}).get("others") == [["B", F]] and ks.get("B", {}).get("others") == [["A", F]])
check(f"both removals were counted ({nA} records without F in A, {nB} without F in B), and the one that removes most was tried first", (ks.get("A", {}).get("records_alone"), ks.get("B", {}).get("records_alone")) == (nA, nB) and nB < nA)
check("only one removal was made: F is taken out of block B and stays in block A", ks.get("B", {}).get("changed") is True and ks.get("A", {}).get("changed") is False and r.get("final_terms") == {"A": [HA, WA, F], "B": [HB, WB, FS]})
check("the other case carries the note 'not tested: an earlier change settled this case' and no figures", ks.get("A", {}).get("note") == "not tested: an earlier change settled this case" and "cut" not in ks.get("A", {}))
check("the figures of the removal", (ks.get("B", {}).get("records_before"), ks.get("B", {}).get("records_after"), ks.get("B", {}).get("cut"), ks.get("B", {}).get("dev_lost"), ks.get("B", {}).get("all_lost")) == (n0, nB, round(1 - nB / n0, 3), "1/30", "1/44"))
check("R10-2 did not add F to block B again beside its plural, which stays", F not in r.get("final_terms", {}).get("B", [F]) and FS in r.get("final_terms", {}).get("B", []) and not [z for z in ((r.get("v10") or {}).get("r102_other_forms") or {}).get("terms", []) if z[1] == F])
check("the log line of the removal", len(lines(on, f"R11-4 same term: {F} (B) taken out of this block: {n0} -> {nB} records, test records lost 1/44 -> CHANGED")) == 1 and len(lines(on, "R11-4: 2 possible changes for terms that satisfy two blocks, 1 made")) == 1)
check("what R11-4 has no business with is as in the build without --shared: " + str(untouched(r, cit["res"])), untouched(r, cit["res"]) == [])
c = same_case("same_term_second", need_b=3); on = run("new", c, "on", BOTH); ks = {x.get("concept"): x for x in cases_of(on)}
check("when the first removal fails the test (3 of 30 development records lost), the second is tried, and made when it passes", ks.get("B", {}).get("changed") is False and ks.get("B", {}).get("dev_lost") == "3/30" and ks.get("B", {}).get("note") is None
      and ks.get("A", {}).get("changed") is True and ks.get("A", {}).get("all_lost") == "1/44" and on["res"]["final_terms"] == {"A": [HA, WA], "B": [HB, WB, F, FS]})

print("5b. R11-4, two changes in one build: the second is counted on the search left by the first, and its loss includes that of the first")
c = Case("two_changes", [("A", "alpha narrow condition", [HA, WA, F], []), ("B", "beta type outcome", [HB, X, WB, F], [])], elements=[H1])
c.rec(700, HA, X); c.rec(60, HA, X, HB); c.rec(120, WA, WB); c.rec(50, WA, X, Xn); c.rec(3000, X, Xn); c.rec(800, WA); c.rec(20, HA, X, WA, WB); c.rec(30, HB, WA, WB); c.rec(40, HB); c.rec(900, F); c.rec(100, F, WA)
c.test(1, "dev", True, HA, X); c.test(1, "dev", True, WA, F); c.test(4, "dev", True, WA, X, Xn); c.test(38, "dev", True, WA, WB); c.test(1, "val", True, F, WB); c.test(2, "val", True, WA, X, Xn); c.test(19, "val", 10, WA, WB)
on = run("new", c, "on", BOTH); r = on.get("res") or {}; kk = {(x.get("kind"), x.get("concept")): x for x in cases_of(on)}; b0 = c.chosen()
n_0, n_1, n_2 = c.n(b0, HUMANS), c.n({**b0, "B": [HB, X, WB]}, HUMANS), c.n({"A": [HA, WA, F], "B": [HB, Xn, WB]}, HUMANS); s, hd = kk.get(("same term", "B"), {}), kk.get(("heading with its narrower headings", "B"), {})
check("three cases: the word in A, the word in B, the heading in B", len(cases_of(on)) == 3 and ("same term", "A") in kk)
check(f"the removal that takes most records was made first, on the search as it stood ({n_0} -> {n_1})", s.get("changed") is True and (s.get("records_before"), s.get("records_after"), s.get("cut"), s.get("all_lost")) == (n_0, n_1, round(1 - n_1 / n_0, 3), "1/66"))
check(f"the heading was then tested on the search left by it ({n_1} -> {n_2}), and its loss is counted with the first one (2/44, 2/66)", hd.get("changed") is True and (hd.get("records_before"), hd.get("records_after"), hd.get("cut")) == (n_1, n_2, round(1 - n_2 / n_1, 3))
      and (hd.get("dev_lost"), hd.get("citation_dev_lost"), hd.get("all_lost")) == ("2/44", "2/44", "2/66") and hd.get("upper90") == round(NEW.upper(2, 66), 4))
check("the final blocks hold both changes, and v11_shared its first and last count", r.get("final_terms") == {"A": [HA, WA, F], "B": [HB, Xn, WB]} and (r.get("v11_shared") or {}).get("records_before") == n_0 and (r.get("v11_shared") or {}).get("records_after") == n_2
      and r.get("records") == c.E.count(r.get("string", "x[tiab]")) and (r.get("dev"), r.get("val")) == ("42/44", "22/22"))

print("6. R11-3, a limit judged over all test records")
c = limit_case("limit_all"); v11 = run("new", c, "v11", V11); on = run("new", c, "on", BOTH); p, o, h = dec(on, "P1"), dec(on, "O1"), dec(on, "H1"); ch = c.chosen(); n0 = c.n(ch); nP = c.n(ch, " AND adultish[tiab]")
check("without --cit-all the limit is refused (13 citation-found development records), and the decision has no citation_all_lost", dec(v11, "P1").get("added") is False and "by" not in dec(v11, "P1") and "citation_all_lost" not in dec(v11, "P1") and dec(v11, "P1").get("all_lost") == "0/23")
check("with --cit-all it is added, by = R11-3, with 0/21 among all test records", p.get("added") is True and p.get("by") == "R11-3" and (p.get("dev_lost"), p.get("citation_dev_lost"), p.get("citation_all_lost"), p.get("all_lost")) == ("0/15", "0/13", "0/21", "0/23") and p.get("upper90") == round(NEW.upper(0, 23), 4) and p.get("cut") == round(1 - nP / n0, 3))
check("the limit is in the string", "adultish[tiab]" in on["res"]["string"] and "adultish[tiab]" not in v11["res"]["string"] and on["res"]["narrowed_records"] == nP)
check("a limit added this way changes the search the later limits are tested on: the cut of O1 is counted on the records left by P1", o.get("added") is False and o.get("cut") == round(1 - c.n(ch, " AND adultish[tiab] AND outcomeish[tiab]") / nP, 3) and dec(v11, "O1").get("cut") == round(1 - c.n(ch, " AND outcomeish[tiab]") / n0, 3) and o.get("dev_lost") == "3/15")
check("a limit that fails another clause is not added by the new clause (O1 loses 3 of 15 development records)", o.get("added") is False and o.get("by") in (None, "R9-3") and o.get("citation_all_lost") == "3/21")
check("the limit to human studies is not touched by the rule: no citation_all_lost, by = R7", "citation_all_lost" not in h and h.get("by") == "R7" and h.get("added") is True and set(h) == set(dec(v11, "H1")) and dec(v11, "H1").get("by") == "R7")
check("no term satisfies two blocks here: v11_shared holds no case", on["res"]["v11_shared"] == {"cases": [], "records_before": None, "records_after": None} and len(lines(on, "R11-4: 0 possible changes")) == 1)
check("R9-3 still lists only its own refusals", on["res"]["v9"]["r93_limits"]["refused_by_this_rule"] == [d["id"] for d in on["res"]["decisions"] if d.get("by") == "R9-3"] and "P1" not in on["res"]["v9"]["r93_limits"]["refused_by_this_rule"])
c = limit_case("limit_few", val_cit=6); p = dec(run("new", c, "on", BOTH), "P1")
check("with 19 citation-found records among all test records it is not added", p.get("added") is False and "by" not in p and p.get("citation_all_lost") == "0/19" and p.get("all_lost") == "0/23")
c = limit_case("limit_loss", lost_val=1); p = dec(run("new", c, "on", BOTH), "P1")
check("a limit that loses one test record (of the validation part) is not added", p.get("added") is False and p.get("by") != "R11-3" and p.get("dev_lost") == "0/15" and p.get("all_lost") == "1/23" and p.get("citation_all_lost") == "1/21")
c = limit_case("limit_loss_big", n_dev=15, n_val=25, dev_cit=13, val_cit=10, lost_val=1); p = dec(run("new", c, "on", BOTH), "P1")
check("nor is it added when the bound R9-3 would allow the loss (1 of 40, a validation record): the new clause asks that none is lost", p.get("added") is False and "by" not in p and p.get("dev_lost") == "0/15" and p.get("all_lost") == "1/40" and p.get("upper90", 1) < 0.1 and p.get("citation_all_lost") == "1/23")
c = limit_case("limit_r93", n_dev=14, n_val=7, dev_cit=14, val_cit=7); p = dec(run("new", c, "on", BOTH), "P1")
check("the bound R9-3 comes after it: 21 test records, none lost, is not enough to be 90% sure, by = R9-3", p.get("added") is False and p.get("by") == "R9-3" and p.get("citation_all_lost") == "0/21" and p.get("upper90") == round(NEW.upper(0, 21), 4) and p["upper90"] >= 0.1)
c = limit_case("limit_small_cut", wide=True); p = dec(run("new", c, "on", BOTH), "P1")
check("a limit with a cut under 30% is not added", p.get("added") is False and "by" not in p and isinstance(p.get("cut"), float) and p["cut"] < 0.3 and p.get("citation_all_lost") == "0/21")
c = limit_case("limit_no_test_records", no_b=True); on = run("new", c, "on", BOTH); p = dec(on, "P1")
check("when the joined blocks find no test record the builder runs to its end and the limit is not added", on["folder"] and not on["crash"] and p.get("added") is False and p.get("all_lost") == "0/0" and p.get("citation_all_lost") == "0/0")

print("7. The switches are refused without --protect-share and --limit-sure")
c = limit_case("refused"); no_ls = [x for i, x in enumerate(BASE) if x != "--limit-sure" and BASE[i - 1] != "--limit-sure"]
for tag, base, extra in (("cit_all_alone", BASE, ["--cit-all"]), ("shared_alone", BASE, ["--shared"]), ("cit_all_no_limit_sure", no_ls, V11 + ["--cit-all"]), ("shared_no_limit_sure", no_ls, V11 + ["--shared"]), ("both_share_0", BASE, ["--protect-share", "0", "--cit-all", "--shared"])):
    o = run("new", c, tag, extra, base)
    check(f"{tag}: the builder stops with the message on version 11, before any PubMed request, and writes nothing", "--cit-all and --shared are rules of version 11" in str(o["exit"]) and not o["folder"] and o["asked"] == [])
o = run("new", c, "frozen10", ["--rules", "frozen10", "--documents", "documents_v9", "--test-answer", *BOTH], [])
check("with --rules frozen10 --protect-share 0.1 the two switches are accepted (frozen10 sets --limit-sure)", o["folder"] and o["manifest"].get("shared") is True and o["manifest"].get("limit_sure") == 0.1)

print("8. Switches off: what the eval-c18 builder writes, byte for byte")
n = 0
for name, c in (("heading_adopted", heading_case("heading_adopted")), ("same_term", same_case("same_term")), ("same_main_word", same_case("same_main_word", main_word=True)), ("limit_all", limit_case("limit_all")), ("heading_last", heading_case("heading_last", b_terms=(X,)))):
    a, b = run("old", c, "c18", V11), run("new", c, "c19_off", V11); n += same(a, b)
    check(f"{name}: the same result file, string, file list, manifest and log (script hash and times apart)", same(a, b))
    a, b = run("old", c, "c18_v10", []), run("new", c, "c19_v10", []); check(f"{name}: the same without --protect-share (version 10)", same(a, b))
if "--no-stored" not in sys.argv:
    import replay_terms as RT
    for p in [p for p in RT.ORDER if os.path.isdir(RT.base(p))][:3]:
        a = T.run("step8_v11_c18", p, "c18", V11); b = T.run("step8_v11", p, "c19_off", V11)
        check("a stored build of epoch 2 with the stand-in of test_offline_fake.py: the same bytes", a == b)
        try: z = T.run("step8_v11", p, "c19_on", BOTH); check("the same build with both switches runs to its end and writes v11_shared", "v11_shared" in json.loads(z["result"]) and z["manifest"].get("shared") is True)
        except Exception as e: check(f"the same build with both switches runs to its end ({type(e).__name__}: {e})", False)

if "--no-defects" not in sys.argv:
    print("9. Two checks that show a defect of the present code (D1 and D2 of the report; each passes once the defect is mended)")
    # D1. A rare heading of block A (RT) whose records all carry X itself, as a check tag is carried: X finds every record of RT, but so does X without
    # its narrower headings. Searching X without them takes nothing from what the two blocks share; here it removes two thirds of the search for another reason.
    RT_ = '"Rare Thing"[mh]'
    c = Case("defect_d1", [("A", "alpha narrow condition", [HA, RT_, WA], []), ("B", "beta type outcome", [HB, X, WB], [])], elements=[H1])
    c.rec(36, RT_, X, Xn); c.rec(700, WA, X); c.rec(120, WA, WB); c.rec(50, WA, X, Xn); c.rec(3000, X, Xn); c.rec(40, HA); c.rec(40, HB); c.rec(30, HA, HB, WA, WB)
    c.test(1, "dev", True, RT_, X, Xn, WB); c.test(4, "dev", True, WA, X, Xn); c.test(25, "dev", 19, WA, WB); c.test(15, "val", 10, WA, WB)
    on = run("new", c, "on", BOTH); k = (cases_of(on) or [{}])[0]
    print(f"   present code: {len(cases_of(on))} case(s); {k.get('term')} -> {k.get('new_term')}, others {k.get('others')}, changed {k.get('changed')}, cut {k.get('cut')}; ({RT_}) NOT ({Xn}) finds {c.E.count(f'({RT_}) NOT ({Xn})')} records")
    check("DEFECT D1: a heading whose records all carry the broad heading itself is no case of 'narrower headings' (the change would not touch what the two blocks share)", on["folder"] and len(cases_of(on)) == 0 and X in on["res"]["final_terms"]["B"])
    # D2. The same word in three blocks. Each removal passes the test of a limit; the cases are tried in the order A, B, C, and the word leaves every block.
    c = Case("defect_d2", [("A", "alpha narrow condition", [WA, F], []), ("B", "beta type outcome", [WB, F], []), ("C", "gamma setting", [WC, F], [])], packet="Alphaword, betaword and gammaword in people")
    c.rec(1000, WA, WB, WC); c.rec(2000, WA, WB, F); c.rec(4000, WA, F); c.rec(9000, F); c.rec(10000, WB, F); c.rec(15000, WC, F)
    c.test(1, "val", True, F, WB, WC); c.test(1, "val", True, WA, F, WC); c.test(1, "dev", True, WA, WB, F); c.test(47, "dev", 30, WA, WB, WC); c.test(22, "val", 10, WA, WB, WC)
    on = run("new", c, "on", BOTH); ft = (on.get("res") or {}).get("final_terms") or {}
    print(f"   present code: F stands in {[x for x in ft if F in ft[x]]} of the final blocks; changes made {[(x['concept'], x.get('all_lost')) for x in cases_of(on) if x.get('changed')]}")
    check("DEFECT D2: a word that stood in three blocks still stands in one of them at the end", on["folder"] and sum(F in v for v in ft.values()) >= 1)

print(f"checks passed {ok}, failed {bad}")
sys.exit(1 if bad else 0)
