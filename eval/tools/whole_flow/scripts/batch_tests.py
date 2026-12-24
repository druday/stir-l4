"""Counts for the tests of the short list, from stored files only (no model, no PubMed).
Usage: python3 tests_next_batch.py LABEL PMID...   e.g. full_eval-c17_e3 36889791 39724371 40053352 35236664 39379104
The numbers of batch 2 (eval-c17) are the baseline; the short list states the number each test must reach."""
import json, os, re, sys
W = "../../../../live/epoch3"; L = sys.argv[1]; P = sys.argv[2:]
RAT = f"{W}/rating_{L}"
def load(f):
    try: return json.load(open(f))
    except Exception: return None
tot = {}
def add(k, v): tot[k] = tot.get(k, 0) + int(bool(v))
# ---------------------------------------------------------------- eval-c20: what the counts of T1, F1, F4, H1 and L1 need (stored files only, no model, no PubMed)
sys.dont_write_bytecode = True                                        # clean() is imported below: nothing is written beside the harness
W0 = W; W = os.environ.get("BATCH_TESTS_ROOT") or W; RAT = f"{W}/rating_{L}"       # another root only to test what the script does when files are missing
OLD_SCRIPTS = f"{W0}/stirl4_versions/eval-c19/eval/tools/whole_flow/scripts"                        # eval-c19, the kit as cloned
NEW_SCRIPTS = next((d for d in (f"{W0}/stirl4_versions/eval-c20/eval/tools/whole_flow/scripts",    # eval-c20 with the mended clean(): the kit as cloned, once it is there,
                                "work/e28/root/scripts") if os.path.exists(d + "/rate_protocols.py")), "")    # and until then the draft
YARD = "work/e17/yardstick_flags.json"          # the weak yardsticks, as bench.py reads them
def load_from(folder, file, name, attr):
    """One function of a harness script, imported by path under a name of its own (the function is not copied). None, with a line that says why, when it cannot be imported."""
    import importlib.util
    f = f"{folder}/{file}"
    if not os.path.exists(f): print(f"   note: {f if folder else file + ' of eval-c20'} is absent, so {attr}() of it is not run"); return None
    try:
        sys.path.insert(0, folder); spec = importlib.util.spec_from_file_location(name, f); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return getattr(m, attr)
    except Exception as e: print(f"   note: {attr}() of {f} could not be imported ({type(e).__name__}: {e})"); return None
    finally:
        while folder in sys.path: sys.path.remove(folder)
CLEAN_NEW, CLEAN_OLD = load_from(NEW_SCRIPTS, "rate_protocols.py", "rate_protocols_c20", "clean"), load_from(OLD_SCRIPTS, "rate_protocols.py", "rate_protocols_c19", "clean")
NO_DATES = load_from(OLD_SCRIPTS, "date_lines.py", "date_lines_c19", "no_dates")           # the harness's one rule for the date line of a string
WEAK = (load(YARD) or {}).get("weak")                                 # None when the list is absent
vals, words, ORDER = {}, {}, []                                                # for each c20 count: the reviews with a value, and the words that stand in its place in the others
SPECIAL = ("absent", "by hand", "no yardstick", "no term named", "no cleaned text")
def seen(o):
    for k, v in o.items():
        if k.startswith("c20") and k not in ORDER: ORDER.append(k)
        if k.startswith("c20") and isinstance(v, str): words.setdefault(k, []).append(v)
        elif k.startswith("c20"): vals[k] = vals.get(k, 0) + 1
    return o
def show(o):                                                          # the print and the totals of a review, as at the end of the loop below
    for k, v in o.items():
        print(f"   {k}: {round(v, 2) if isinstance(v, float) else v}")
        if isinstance(v, bool): add(k, v)
        elif isinstance(v, int): tot[k] = tot.get(k, 0) + v
        elif isinstance(v, float): tot.setdefault(k, []).append(v)
def rows_of(f):
    try: return [json.loads(l) for l in open(f) if l.strip()]
    except Exception: return None
def left(cleaned):
    """Item numbers or letters left at the start of a line of a cleaned text: the rule of the c19 count above, as a function."""
    body = re.split(r"(?im)^[ \t#*]*references?[ \t*:.]*$", cleaned)[0].split("\n"); inlist = lambda i: 0 <= i < len(body) and re.match(r"[ \t>*#-]*\d{1,2}[.)] ", body[i])
    return sum(1 for i, l in enumerate(body) if re.match(r"[ \t>*#-]*(?:[Ii]tems? \d{1,2}[a-d]?\b|\d{1,2}[a-d]?[.,:]? [A-Z])", l) and not (inlist(i) and (inlist(i - 1) or inlist(i + 1))))
norm = lambda s: " ".join(str(s).split()); when = lambda r: str((r or {}).get("time_utc") or "")[:19]; TERM = lambda t: re.sub(r'[\s"\u201c\u201d]', "", t).lower()
DATE_TERM = re.compile(r"\d{4}/\d{1,2}/\d{1,2}\s*:|\[(?:crdt|dp|edat|pdat|dcom|lr|mhda)\]\s*$", re.I)
def names(text, term):
    """Does a message name a term of a string? By the term's own words, without tag, quotation marks and truncation star, at the start of a word,
    so that depress*[tiab] is named by "depression". A term of under four letters is not looked for."""
    b = " ".join(re.sub(r"\[[^\]]*\]\s*$", "", term.strip()).replace("*", "").strip(' "\u201c\u201d').lower().split())
    return len(b) >= 4 and bool(re.search(r"(?<![a-z0-9])" + r"[\s-]+".join(map(re.escape, re.split(r"[\s-]+", b))), text.lower()))
def certifies_search(text):
    """A CERTIFY line for the search strategy with a decision and a reason: the harness's reading (run_full.parse_certify), in short."""
    for chunk in re.split(r"(?<![A-Za-z])CERTIFY(?=[\s*_:`])", text)[1:]:
        segs = [s.strip() for s in re.sub(r"^[\s*_:`]+", "", chunk).split("|")]
        if "search strateg" in segs[0].lower() and any(re.match(r"reason\s*:", s, re.I) for s in segs[2:]): return True
    return False
def removed_by_builder(p, D, report):
    """The terms the builder removed, from its result file and from the lines of its report that begin "Removed because":
    each term as written, under its form without spaces and quotation marks."""
    v8 = (load(f"{D}/builder_root/runs/{p}/ensemble_v10/step8_v10.json") or {}).get("v8") or {}; out = {}
    for k in ("v7_pass_removed", "r81_removed"):
        out.update({TERM(x[1]): x[1] for x in v8.get(k) or [] if isinstance(x, (list, tuple)) and len(x) > 1 and isinstance(x[1], str)})
    for l in str(report or "").split("\n"):
        if re.match(r"\s*-?\s*Removed because", l): out.update({TERM(m[1]): m[1].strip() for m in re.finditer(r"(?:[:;]\s*)([^;:]+?) \(concept \d+(?:, [\d,]+ records?)?\)", l)})
    return out
def holds(text, string):
    """Does a text hold a search string in full? As it stands, or without its date line (and without the bracket that then encloses all of it); white space does not count."""
    if not string or not text: return False
    forms = {norm(string)}
    try: b = NO_DATES(string)[0] if NO_DATES else string
    except Exception: b = string
    forms.add(norm(b)); m = re.fullmatch(r"\((.*)\)", norm(b))
    if m and m[1].count("(") == m[1].count(")") and not re.match(r"[^(]*\)", m[1]): forms.add(m[1])
    return any(f in norm(text) for f in forms)
def c20_search(p, D, out):
    """T1 and L1: what the talk on the search did with the builder's string. From scores.json, string_check.json, transcript.jsonl and pubmed_calls.jsonl of the run;
    "absent" where a file or a figure is missing. A run without a protocol is counted here all the same. The lines "use" (could the change apply at all) come first."""
    o = {}
    sc = load(D + "/string_check.json"); S3 = load(f"{W}/runs/{p}/scores.json") or {}; arms = S3.get("arms") or {}
    ce, bu = arms.get(L) or {}, arms.get(L + "_built") or {}; bench = S3.get("size_benchmark"); n = lambda a: a.get("n_retrieved")
    x = lambda a: (f"{n(a)} records" + (f", {n(a) / bench:.2f} times the yardstick" if bench else "") + f", {a.get('recall_n')} of {S3.get('n_included_indexed')} included reports found") if n(a) is not None else "absent"
    o["c20 T1 built string"] = x(bu); o["c20 T1 certified string"] = x(ce)
    o["c20 T1 yardstick (the review's own search)"] = (f"{bench} records, " + ("weak list absent" if WEAK is None else "weak" if p in WEAK else "sound")) if bench else "no yardstick" if arms else "absent"
    both = n(bu) is not None and n(ce) is not None
    o["c20 T1 the talk carries the string from at or under 1.5 times the yardstick to over it"] = "absent" if not both else "no yardstick" if not bench else n(bu) <= 1.5 * bench < n(ce)
    o["c20 T1 the certified string finds fewer included reports than the built string"] = ce["recall_n"] < bu["recall_n"] if "recall_n" in ce and "recall_n" in bu else "absent"
    o["c20 T1 included reports that the built string finds and the certified string does not"] = len(set(ce["missed"]) - set(bu["missed"])) if "missed" in ce and "missed" in bu else "absent"
    ok = bool(sc and sc.get("certified_string")); added = [t for t in sc.get("terms_added") or [] if not DATE_TERM.search(t)] if ok else None; gone = [t for t in sc.get("terms_removed") or [] if not DATE_TERM.search(t)] if ok else None
    short = lambda xs: "absent" if xs is None else ("; ".join(xs[:8]) + (f"; and {len(xs) - 8} more" if len(xs) > 8 else "")) or "none"
    o["c20 T1 terms added in the talk (a date line is not counted)"] = len(added) if ok else "absent"; o["c20 T1 terms removed in the talk (a date line is not counted)"] = len(gone) if ok else "absent"
    o["c20 T1 the terms added"] = short(added); o["c20 T1 the terms removed"] = short(gone)
    # who asked: the team's messages after the builder's report and before the message that certifies the search
    tr = rows_of(D + "/transcript.jsonl"); calls = rows_of(D + "/pubmed_calls.jsonl")
    bi = next((i for i, r in enumerate(tr or []) if r.get("kind") == "builder_report"), None)
    cs = [i for i in range(bi + 1, len(tr)) if tr[i].get("role") == "researcher" and certifies_search(str(tr[i].get("text", "")))] if bi is not None else []
    ci = ([i for i in cs if tr[i].get("phase") == "D"] or cs or [None])[-1]       # the last message that certifies the search (in the phase of the search, where the rows say it)
    U1 = "c20 T1 use: a member named an added term in the talk before the certification (the change could apply; asked, or said yes to an offer: by hand)"
    U2 = "c20 T1 use: a member named an added term that the builder had removed (terms asked back by name; asked, or said yes to an offer: by hand)"
    U3 = "c20 T1 terms of the builder's removed list that a member named in the talk, added or not (a sign: a common word is counted too)"
    K1 = "c20 T1 added terms that a member named"
    K2 = "c20 T1 of these, terms the builder had removed"
    K3 = "c20 T1 named terms for which the log holds the records the term adds with the others in (an audit row, or a search with the term and one without it, after the member's message)"
    K4 = "c20 T1 named terms whose figure of added records stands beside the term in a reply of the assistant before the certification"
    K5 = "c20 T1 a member named terms and the replies show no figure of added records for each (a sign: read the reply by hand)"
    K6 = "c20 T1 PubMed calls of the assistant from the builder's report to the certification of the search"
    K7 = "c20 T1 of these calls, counts of a string (block_audit or pubmed_search)"
    K8 = "c20 T1 of these calls, after the first message of a member that names an added term"
    K9 = "c20 T1 where to read the talk on the search (lines of transcript.jsonl)"
    if tr is None or bi is None:
        for k in (U1, U2, U3, K1, K2, K3, K4, K5, K6, K7, K8, K9): o[k] = "absent"
    else:
        end = ci if ci is not None else len(tr)                  # a certification line may hold the whole string: what stands from CERTIFY on is not read as a request
        talk = [(i, str(tr[i].get("text", "")).split("CERTIFY")[0] if i in cs else str(tr[i].get("text", ""))) for i in range(bi + 1, end) if tr[i].get("role") == "researcher"]
        named = [t for t in added if any(names(m, t) for _, m in talk)] if ok else None
        first = min((i for i, m in talk for t in named or [] if names(m, t)), default=None)
        rem = removed_by_builder(p, D, tr[bi].get("text")); back = [t for t in named if TERM(t) in rem] if ok else None
        t0, t1, ta = when(tr[bi - 1]) if bi else "", when(tr[ci]) if ci is not None else when(tr[-1]), when(tr[first]) if first is not None else None
        o[U1] = bool(named) if ok else "absent"; o[U2] = bool(back) if ok else "absent"; o[U3] = sum(1 for t in rem.values() if any(names(m, t) for _, m in talk)); o[K1] = len(named) if ok else "absent"; o[K2] = len(back) if ok else "absent"
        win = [c for c in calls if t0 < when(c) <= t1] if calls is not None else None; after = [c for c in win if when(c) >= ta] if win is not None and ta else []
        if not named: o[K3] = o[K4] = o[K5] = "no term named" if ok else "absent"
        elif calls is None: o[K3] = o[K4] = o[K5] = "absent"
        else:
            figs = {TERM(t): set() for t in named}; qs = []       # term -> the records it adds when the others are in, as the log allows them to be known
            for c in after:
                r = c.get("result") if isinstance(c.get("result"), dict) else {}; q = TERM(str((c.get("arguments") or {}).get("query") or "")); k = r.get("string_records", r.get("count"))
                if q and isinstance(k, int): qs.append((q, k))
                for b in r.get("blocks") or []:                   # the tool's own audit: the records the whole string loses if the term is removed (first 40 terms only)
                    for row in b.get("terms") or [] if isinstance(b.get("terms"), list) else []:
                        if isinstance(row.get("records_added_to_string"), int) and TERM(str(row.get("term"))) in figs: figs[TERM(str(row.get("term")))].add(row["records_added_to_string"])
            full = [k for q, k in qs if all(TERM(t) in q for t in named)]
            for t in named:                                       # or two counts: a string with all the named terms, and one that lacks only this term of them
                for q, k in qs:
                    if TERM(t) not in q and all(TERM(u) in q for u in named if u != t): figs[TERM(t)] |= {f - k for f in full if f >= k}
            lines = [l for i in range(first + 1, end) if tr[i].get("role") == "stirl4" for l in str(tr[i].get("text", "")).split("\n")]
            fig_in = lambda v, l: bool(re.search(r"(?<!\d)(?<!\d[,.])" + re.sub(r"(?<=\d)(?=(?:\d{3})+$)", ",?", str(v)) + r"(?!\d|[,.]\d)", l))
            has = [t for t in named if figs[TERM(t)]]; shown = [t for t in has if any(names(l, t) and fig_in(v, l) for l in lines for v in figs[TERM(t)])]
            o[K3] = len(has); o[K4] = len(shown); o[K5] = len(shown) < len(named)
        o[K6] = len(win) if win is not None else "absent"; o[K7] = sum(1 for c in win if c.get("tool") in ("block_audit", "pubmed_search")) if win is not None else "absent"
        o[K8] = "absent" if win is None or not ok else len(after) if ta else "no term named"
        o[K9] = f"{bi + 1} (the builder's report) to {ci + 1 if ci is not None else 'the end: no line that certifies the search was found'}" + (f"; an added term is first named by a member at line {first + 1}" if first is not None else "")
    # L1: the harness's own flag, and the same looked at twice more, so that an added date line or a member's shorter wording does not hide a line that held the string
    v = (sc or {}).get("final_string_is_in_the_certify_line")
    o["c20 L1 the certified string stands in full in its certification line (string_check.json)"] = v if isinstance(v, bool) else "absent"
    cert = (sc or {}).get("certified_string"); draft = next((str(tr[i].get("text", "")) for i in range(ci - 1, bi, -1) if tr[i].get("role") == "stirl4" and re.search(r"CERTIFY\W+Search Strateg", str(tr[i].get("text", "")))), None) if ci is not None else None
    o["c20 L1 the same, the date line of the string not counted, in the member's line"] = holds(str(tr[ci].get("text", "")).split("CERTIFY", 1)[-1], cert) if ci is not None and cert else "absent"
    o["c20 L1 the same, in the line as the assistant drafted it"] = holds(draft[re.search(r"CERTIFY\W+Search Strateg", draft).start():], cert) if draft and cert else "absent"
    out.update({k: v for k, v in o.items() if k.startswith("c20 T1 use")}); out.update(o)
    return out
# F1 and F4: the comparator line of item 8, and the raters' notes
ANYC = re.compile(r"\bany(?: other| kind of| type of)? (?:comparator|comparison|control)s?\b|\bany or no(?:ne)?\b|\banything\b[^.;]*|\bwith or without (?:a |any )?(?:comparator|comparison|control)s?\b", re.I)
NONEC = re.compile(r"\bnone\b|\bno (?:(?:intervention|exposure) (?:or|and) )?(?:comparator|comparison|control)s?\b|\b(?:comparator|comparison|control)s? (?:is |are |was |were )?not (?:required|needed|applicable)\b|\bnot applicable\b", re.I)
STOP = set("the and for are was were with that this these those its their not but also only comparator comparators comparison comparisons control controls required needed applies apply counts count study studies".split())
def comparator_line(cut, field):
    """The comparator line of item 8: its labelled line, else the first sentence of item 8 that names a comparator, else the text the raters were shown for the field."""
    i8 = (re.search(r"(?im)^[#*\s>-]*(?:item )?8[ ,.:)].*?(?=^[#*\s>-]*(?:item )?9[ ,.:)])", cut, re.S) or [""])[0]
    for l in i8.split("\n"):
        x = re.sub(r"^[\s>#*+-]*(?:\d{1,2}[.)]\s+)?", "", l).replace("*", "").strip(); lab = x.split(":")[0] if ":" in x[:70] else ""
        if re.search(r"compar|control", lab, re.I): return x, x.split(":", 1)[1].strip(), "item 8, labelled line"
        if re.match(r"(?:the )?comparators? (?:is|are)\b", x, re.I): return x, x, "item 8, labelled line"
    for s in re.split(r"(?<=[.!?])\s+", re.sub(r"[*#]", "", i8)):
        if re.search(r"\bcomparators?\b", s, re.I): return s.strip(), s.strip(), "item 8, the first sentence that names a comparator"
    return (field.strip(), re.sub(r"^[\s>#*+-]*", "", field).replace("*", "").split(":", 1)[-1].strip(), "the text shown to the raters") if field.strip() else ("", "", "")
def no_kind(body):
    """True when the line, beyond saying any or none, defining a word or leaving something out, says nothing: it names no kind of comparator. A rule of thumb; the line is printed beside it."""
    for u in re.split(r"(?<=[.!?;])\s+|,\s+(?:and|but)\s+", body):
        if re.search(r"\bmeans?\b|\bdefined?\b|\bleft out\b|\bleaves? out\b|\bexcluded?\b|\bnot eligible\b", u, re.I): continue
        if len([x for x in re.findall(r"[A-Za-z][A-Za-z-]{2,}", NONEC.sub(" ", ANYC.sub(" ", u))) if x.lower() not in STOP]) >= 2: return False
    return True
KINDS = (r"\b(?:kinds?|types?|forms?)\b[^.]{0,40}\b(?:control|comparator|comparison)|\b(?:control|comparator)s?\b[^.]{0,60}\bnot (?:named|listed|specified|defined|stated)|\bunspecified (?:control|comparator)|\bno (?:explicit |clear )?list of (?:the )?(?:control|comparator)"       # the pattern of the c19 count above
         r"|\b(?:does not|do not|did not|fails to) (?:list|name|specify|state|enumerate)[^.]{0,40}\b(?:control|comparator)")                                                                                                          # and "does not list the comparators"
MEMBERS = r"(?i)not (?:listed|named)|no (?:list|example|named)|are not listed|unspecified"       # the fields analyst's pattern 'members', word for word: work/e27/fields/more.py
SHORT = (r"(?i)\blists? (?:far |many |much |rather )?(?:fewer|less)\b|\b(?:lists?|listing)\b[^.;|]{0,60}\b(?:thin|short|shorter|closed|incomplete|narrow\w*|limited|partial|not exhaustive|not complete|too few)\b"
         r"|\b(?:thin|short|shorter|closed|incomplete|narrower|limited|partial)\b[^.;|]{0,30}\blists?\b|\b(?:lists?|names?) only\b|\bonly (?:lists?|names?)\b"
         r"|\bfewer (?:specific |named )?(?:members|kinds|types|classes|drugs|outcomes|conditions|examples|items)\b|\bomits (?:several|some|many|most|listed|registered)\b")
OPEN = r"(?i)\bsuch as\b|\bincluding\b|\bfor example\b|\be\.g\.|\bnamely\b|\bamong others\b|\band others\b|\bor (?:an)?other\b|\bnot limited to\b|\bfor instance\b"
PIC = ("population", "intervention", "comparator"); PARTS = "1a 1b 3a 3b 5a 5b 5c 11a 11b 11c 15a 15b 15c 15d".split(); PL = r"(?:Item\s+)?(1[ab]|3[ab]|5[abc]|11[abc]|15[abcd])\b"
for p in P:
    D = f"{W}/runs/{p}/{L}"
    if not os.path.exists(D + "/protocol.md"): print("=====", p, "\n   no protocol.md: not counted"); show(seen(c20_search(p, D, {}))); continue
    t = open(D + "/protocol.md").read()
    cut = re.split(r"(?im)^#+\s*what planning found", t)[0]          # the part the raters are shown
    f = (load(f"{RAT}/stirl4/{p}.json") or {}).get("fields", {}); txt = lambda k: (f.get(k) or {}).get("text", "") if isinstance(f.get(k), dict) else ""
    ai = load(f"{RAT}/ai/{p}.json") or {}; S = {x["id"]: x for x in ai.get("settled", [])}; R = ai.get("readers", [])
    pop = txt("population"); des = txt("design"); ctx = txt("context")
    o = {}
    # item 1
    o["population field names age and (country or setting)"] = bool(re.search(r"\b(age|ages|aged|adults?|children)\b", pop, re.I)) and bool(re.search(r"\b(countr\w+|setting\w*)\b", pop, re.I))
    o["settler: population lacks age, sex, country or setting"] = bool(re.search(r"\b(age|ages|aged|sex|gender|countr\w+|setting\w*)\b", S.get("population", {}).get("missing", ""), re.I)) and S.get("population", {}).get("score", 5) < 4
    o["language sentence under Context and not under design"] = bool(re.search(r"\blanguage", ctx, re.I)) and not re.search(r"\blanguage", des, re.I)
    # item 2
    o["protocol says none or neither is ranked first"] = bool(re.search(r"\b(?:none|neither|no (?:\w+ ){0,2}outcomes?)\b[^.\n]{0,40}\b(?:ranked|comes?|placed|put) first\b|\b(?:outcomes? (?:is|are) not|no outcome is|without) rank(?:ed|ing)\b", cut, re.I))
    o["settler: main outcomes lack a first or primary outcome"] = bool(re.search(r"\b(rank\w*|primary|prioriti\w+|first)\b", S.get("main_outcomes", {}).get("missing", ""), re.I))
    m = re.search(r"additional outcomes?\W{1,8}none[^.\n]*\.(?:[^.\n]*\.)?", cut, re.I) or re.search(r"(?:no|not any) additional outcomes?[^.\n]*\.(?:[^.\n]*\.)?", cut, re.I)
    o["'Additional outcomes: none' line"] = bool(m)
    o["its reason names a refusal or what was read"] = bool(m and re.search(r"declin|reject|refus|turned (?:it|them) down|did not want|chose not|decided against|(?:abstracts?|records?|studies|papers?|reports?) (?:read|seen|screened|found)|in planning|pilot", m.group(0), re.I))
    o["'Additional outcomes: none' with no reason at all"] = bool(m and not re.search(r"\b(?:because|since|as the|so that|objective|aim)\b", m.group(0), re.I))
    # item 3
    q = ((load(D + "/handover.json") or {}).get("builder_fields") or {}).get("Review question", "")
    o["rule 4 or protocol with 'if any' / 'if found'"] = bool(re.search(r"\b(?:if|where|when|should)\s+(?:any|found|identified|available|they exist|there are any|one is found|any (?:exist|are found))\b", (re.search(r"\(4\)(.*?)(?=\(5\)|$)", q, re.S) or [""])[0] + " " + des, re.I))
    r5 = (re.search(r"\(5\)(.*?)(?=\(6\)|$)", q, re.S) or ["", ""])[0]
    o["certified rule 5 speaks of reviews as a way to find studies"] = bool(re.search(r"reviews? (?:serve|are|were|will be)[^;.]*\b(?:find|sources?|trace|locate|identify|reference lists?|references)\b|to (?:find|trace|locate|identify) (?:\w+ )?studies|reference lists? of (?:\w+ )?reviews", r5, re.I))
    # item 4
    meth = re.split(r"(?im)^#+\s*methods", cut)[-1]
    o["pointers to an item or rule number in the methods"] = len(re.findall(r"\b(?:items?|rules?)\s+\(?\d+[a-d]?\b|\bsee \(?\d+[a-d]\b", re.sub(r"(?m)^#+.*$", " ", re.sub(r"\*\*\s*(?:Item\s+)?\d+[a-d]?[ ,.][^*\n]{0,80}\*\*", " ", meth, flags=re.I)), re.I))
    o["settler: stray sentence"] = sum(bool(re.search(r"\bstray\b|no subject|without its subject", x.get("missing", "") + " " + x.get("line", ""), re.I)) for x in S.values())
    fl = (load(f"{RAT}/work/{p}/manifest.json") or {}).get("flags") or []
    o["flag item_number_left"] = sum(x.get("flag") == "item_number_left" for x in fl)
    # item 5
    i9 = (re.search(r"(?im)^[#*\s>-]*(?:item )?9[ ,.:)].*?(?=^[#*\s>-]*(?:item )?10[ ,.:)])", cut, re.S) or [""])[0]
    o["item 9 names a source by kind alone or two names with 'or'"] = bool(re.search(r"\b(?:a|an|another|one|other|further|relevant|national|local|regional) (?:[\w-]+ ){0,4}(?:databases?|registers?|registries|repositor(?:y|ies)|servers?|websites?|web sites?)\b(?! of)|\b(?:or|and/or) (?:the )?(?:Scopus|Embase|Web of Science|CINAHL|PsycINFO|MEDLINE|Cochrane|CENTRAL|Google Scholar|LILACS|ERIC|medRxiv|bioRxiv|SSRN|Epistemonikos|ICTRP|ClinicalTrials\.gov|Global Health|AMED|SPORTDiscus|EconLit)\b|such as|for example|e\.g\.", i9, re.I))
    # item 6
    dec = (load(f"{D}/builder_root/runs/{p}/ensemble_v10/step8_v10.json") or {}).get("decisions") or []
    o["limits that 'lose' every test record"] = sum(1 for d in dec if (lambda a: len(a) == 2 and a[0] == a[1] and a[0] != "0")(str(d.get("all_lost") or "x").split("/")))
    els = {e.get("id"): e for e in (load(f"{D}/builder_root/runs/{p}/optional_v6/optional.json") or {}).get("elements") or []}
    neg = [d for d in dec if d.get("kind") != "humans" and re.match(r"[\s(]*NOT\b", str((els.get(d.get("id")) or {}).get("block") or ""), re.I)]
    o["proposed limits that begin with NOT"] = len(neg)
    o["of these, tested all the same (the figure is of the opposite limit)"] = sum(1 for d in neg if "cut" in d)
    try: rep = open(D + "/builder_report.txt").read()
    except Exception: rep = ""
    o["report or protocol gives a limit a loss of N of N test records"] = len(re.findall(r"\b(?:loses|lost|losing) ([1-9]\d*) of (?:the )?\1 test records", rep + "\n" + t, re.I))
    # eval-c19, W1: item headings on a line of their own, nothing called certified in the methods, and when the sources are searched
    NUMH = r"(?:Item )?\d{1,2}[a-d]?[.,:]? "
    o["c19 item 9 found by this script"] = bool(i9.strip())
    o["c19 item headings on a line of their own"] = len(re.findall(rf"(?m)^(?:#{{1,6}} +(?:\*\*)?|\*\*){NUMH}[^*\n]{{1,90}}(?:\*\*)?[ \t]*$", cut))
    o["c19 item headings on a plain line (no # and no **: the cleaning leaves their numbers in)"] = len(re.findall(r"(?m)^Items? \d{1,2}[a-d]?[.,:]? [^*\n.]{1,90}\.?[ \t]*$", cut))
    o["c19 item headings that run into their paragraph"] = len(re.findall(rf"(?m)^\*\*{NUMH}[^*\n]{{1,90}}\*\*[ \t]*\S", cut))
    try: cleaned = open(f"{RAT}/work/{p}/cleaned.md").read()
    except Exception: cleaned = ""
    body = re.split(r"(?im)^[ \t#*]*references?[ \t*:.]*$", cleaned)[0].split("\n"); inlist = lambda i: 0 <= i < len(body) and re.match(r"[ \t>*#-]*\d{1,2}[.)] ", body[i])
    o["c19 item numbers left at the start of a line of the cleaned text"] = sum(1 for i, l in enumerate(body) if re.match(r"[ \t>*#-]*(?:[Ii]tems? \d{1,2}[a-d]?\b|\d{1,2}[a-d]?[.,:]? [A-Z])", l) and not (inlist(i) and (inlist(i - 1) or inlist(i + 1)))) if cleaned else "no cleaned text"
    o["c19 the word certified in the methods"] = len(re.findall(r"\b[Cc]ertif\w+", meth))
    o["c19 flag trace_left"] = sum(x.get("flag") == "trace_left" for x in fl)
    at_start = bool(re.search(r"\b(?:when|as|once) (?:the )?(?:review|screening|work) (?:starts|begins|is started)|\b(?:start|beginning|outset) of the (?:review|screening)\b|\bat (?:the )?(?:review )?(?:start|outset|beginning)\b(?! of (?:each|its|the (?:database|source|record)))|\bbefore (?:the )?screening\b", i9, re.I))
    again = bool(re.search(r"\bbefore (?:the |any |each )?(?:final |main |data |first )?(?:analys[ei]s|synthes[ei]s|meta-analys[ei]s|pooling)\b|\bbefore (?:the )?(?:results|data|studies) are (?:analy[sz]ed|pooled|combined|synthesi[sz]ed)", i9, re.I) and re.search(r"\bagain\b|\bre-?run|\bupdat\w+|\brepeat\w*|\bsecond (?:time|search)\b|\btwice\b|\bonce more\b", i9, re.I))
    o["c19 item 9 says the sources are searched at the start and again before the analysis"] = at_start and again
    o["c19 item 9: searched at the start of the review"] = at_start; o["c19 item 9: searched again before the analysis"] = again
    # W2
    o["c19 protocol holds 'PubMed again'"] = len(re.findall(r"PubMed(?: searched)? again\b", cut))
    # W3 and W4: the settler's notes
    note = lambda k: (S.get(k, {}).get("missing", "") + " " + S.get(k, {}).get("line", ""))
    o["c19 settler: outcomes under a wide word are examples only, undefined or clutter"] = bool(re.search(r"\bexamples?\b|\bundefined\b|not defined|no definitions?\b|\bclutter|\bmuddy|illustrat", note("main_outcomes"), re.I)) and S.get("main_outcomes", {}).get("score", 5) < 4
    o["c19 any rater: outcomes under a wide word are examples only, undefined or clutter"] = any(re.search(r"\bexamples?\b|\bundefined\b|not defined|no definitions?\b|\bclutter|\bmuddy|illustrat", x.get("missing", "") + " " + x.get("line", ""), re.I) for x in [S.get("main_outcomes", {})] + [y for r in R for y in r.get("fields", []) if y.get("id") == "main_outcomes"])
    o["c19 settler: kinds of comparator or control not named (field under 4)"] = bool(re.search(r"\b(?:kinds?|types?|forms?)\b[^.]{0,40}\b(?:control|comparator|comparison)|\b(?:control|comparator)s?\b[^.]{0,60}\bnot (?:named|listed|specified|defined|stated)|\bunspecified (?:control|comparator)|\bno (?:explicit |clear )?list of (?:the )?(?:control|comparator)", note("comparator"), re.I)) and S.get("comparator", {}).get("score", 5) < 4
    # the two builder rules
    res8 = load(f"{D}/builder_root/runs/{p}/ensemble_v10/step8_v10.json") or {}; shared = (res8.get("v11_shared") or {}).get("cases")
    o["c19 limits added because no test record is lost and enough of all test records came through citations"] = sum(1 for d in dec if d.get("by") == "R11-3")
    o["c19 limits that lose no test record and are refused by the citation minimum alone"] = sum(1 for d in dec if d.get("kind") != "humans" and d.get("added") is False and isinstance(d.get("cut"), (int, float)) and d["cut"] >= 0.3 and str(d.get("all_lost") or "x").split("/")[0] == "0" and d.get("by") != "R9-3")
    o["c19 terms that satisfy two concepts: cases seen"] = len(shared) if shared is not None else "the build was made without the rule"
    o["c19 terms that satisfy two concepts: changes made"] = sum(1 for k in shared or [] if k.get("changed"))
    ft = res8.get("final_terms") or {}; nk = lambda x: x.replace('"', "").lower().strip(); ids = list(ft)
    o["c19 the built search still holds the same term in two concepts"] = sum(1 for i, a in enumerate(ids) for b in ids[i + 1:] for x in ft[a] if nk(x) in {nk(y) for y in ft[b]})
    # eval-c20. For T1, F1 and F4 the line "use" comes first: whether the change could apply in this run at all.
    c20_search(p, D, o)
    # F1: the kinds of comparator are named also where any comparator or none counts
    r2 = (re.search(r"\(2\)(.*?)(?=\(3\)|$)", q, re.S) or ["", ""])[1]; q2 = " ".join(c.split(":", 1)[-1] if re.match(r"\s*[^:;]{0,60}:", c) else c for c in r2.split(";") if re.search(r"compar|control", c, re.I))
    whole, cbody, src = comparator_line(cut, txt("comparator"))
    o["c20 F1 use: rule 2 of the certified question, or the comparator line, says any comparator or none (the change could apply)"] = bool(ANYC.search(q2) or NONEC.search(q2) or ANYC.search(cbody) or NONEC.search(cbody)) if q2 or whole else "absent"
    o["c20 F1 comparator line of item 8"] = f'"{whole[:160]}" ({src})' if whole else "absent"
    o["c20 F1 the comparator line says any or none and names no kind"] = bool(ANYC.search(cbody) or NONEC.search(cbody)) and no_kind(cbody) if whole else "absent"
    o["c20 F1 of these, lines that say only that none is required or applies (whether the studies have comparators: by hand)"] = bool(NONEC.search(cbody)) and not ANYC.search(cbody) and no_kind(cbody) if whole else "absent"
    allnotes = lambda k: [(x.get("missing") or "") + " " + (x.get("line") or "") for x in [S.get(k, {})] + [y for r in R for y in r.get("fields", []) if y.get("id") == k]]
    o["c20 F1 settler: kinds of comparator or control not named (field under 4), the c19 count"] = o["c19 settler: kinds of comparator or control not named (field under 4)"] if ai else "absent"
    o["c20 F1 any rater: kinds of comparator or control not named, and the settled field is under 4"] = (any(re.search(KINDS, x, re.I) for x in allnotes("comparator")) and S.get("comparator", {}).get("score", 5) < 4) if ai else "absent"
    o["c20 F1 any rater: kinds of comparator or control not named, whatever the score"] = any(re.search(KINDS, x, re.I) for x in allnotes("comparator")) if ai else "absent"
    # F4: a key term that is a class is defined also by its usual members
    o["c20 F4 use: the question has a key term that is a class"] = "by hand"
    o["c20 F4 settler: members, kinds or types not listed or named, fields of 3 (population, intervention, comparator)"] = sum(bool(re.search(MEMBERS, note(k))) for k in PIC) if ai else "absent"
    o["c20 F4 any rater: members, kinds or types not listed or named, fields of 3"] = sum(any(re.search(MEMBERS, x) for x in allnotes(k)) for k in PIC) if ai else "absent"
    o["c20 F4 any rater: a list is short, closed, incomplete or narrower, fields of 3 (read the note by hand)"] = sum(any(re.search(SHORT, x) for x in allnotes(k)) for k in PIC) if ai else "absent"
    o["c20 F4 any rater: a list is short, closed, incomplete or narrower, fields of 12 (read the note by hand)"] = sum(any(re.search(SHORT, x) for x in allnotes(k)) for k in S) if ai else "absent"
    o["c20 F4 a sign only: fields of 3 whose text gives members or examples (such as, including, for example, or other)"] = sum(bool(re.search(OPEN, txt(k))) for k in PIC) if f else "absent"
    # H1: each lettered part of an item under a heading of its own
    hd = re.findall(rf"(?m)^ {{0,3}}#{{1,6}}\s+\**{PL}", cut); rn = re.findall(rf"(?m)^[ \t]*(?:[-*+>]\s+)?\*\*{PL}[^*\n]*\*\*[ \t:]*\S", cut)
    bl = re.findall(rf"(?m)^[ \t]*\*\*{PL}[^*\n]*\*\*:?[ \t]*$", cut); pl = re.findall(rf"(?m)^[ \t]*(?:[-+>]\s+)?{PL}[.,:)]?[ \t]+\S", cut)
    o["c20 H1 lettered parts under a heading of their own (### Item 11a.), of the 14 of PRISMA-P"] = len(set(hd))
    o["c20 H1 lettered parts as a bold label that runs into its paragraph"] = len(rn); o["c20 H1 lettered parts as a wholly bold line"] = len(bl); o["c20 H1 lettered parts as a plain label at the start of a line"] = len(pl)
    o["c20 H1 every lettered part that is written stands under a heading of its own"] = bool(hd) and not (rn or bl or pl)
    o["c20 H1 all 14 lettered parts of PRISMA-P stand under a heading of their own"] = len(set(hd)) == len(PARTS)
    o["c20 H1 lettered parts of PRISMA-P with no heading of their own"] = " ".join(x for x in PARTS if x not in hd) or "none"
    c_old, c_new = CLEAN_OLD(t)[0] if CLEAN_OLD else None, CLEAN_NEW(t)[0] if CLEAN_NEW else None
    o["c20 H1 the stored cleaned text is that of"] = "no cleaned text" if not cleaned else "the eval-c19 cleaning" if cleaned == c_old else "the eval-c20 cleaning" if cleaned == c_new else "neither cleaning run now"
    o["c20 H1 item numbers or letters left at the start of a line, eval-c19 cleaning run now"] = left(c_old) if c_old is not None else "absent"
    o["c20 H1 item numbers or letters left at the start of a line, eval-c20 cleaning run now"] = left(c_new) if c_new is not None else "absent"
    o["c20 H1 lines that the eval-c20 cleaning changes against the eval-c19 cleaning"] = "absent" if c_old is None or c_new is None else sum(a != b for a, b in zip(c_old.split("\n"), c_new.split("\n"))) + abs(len(c_old.split("\n")) - len(c_new.split("\n")))
    seen(o)
    # item 8
    a = [(x["score"], [r["fields"][i]["score"] for r in R]) for i, x in enumerate(ai.get("settled", []))]
    if a: o["settled mean"] = sum(s for s, _ in a) / len(a); o["readers' mean"] = sum(sum(r) / len(r) for _, r in a) / len(a)
    else: o["rating"] = "no rating file: the means and the counts from the settler's notes leave this review out"
    o["fields where the settler is outside both readers"] = sum(1 for s, r in a if s < min(r) or s > max(r))
    print("=====", p)
    for k, v in o.items():
        print(f"   {k}: {round(v, 2) if isinstance(v, float) else v}")
        if isinstance(v, bool): add(k, v)
        elif isinstance(v, int): tot[k] = tot.get(k, 0) + v
        elif isinstance(v, float): tot.setdefault(k, []).append(v)
# eval-c20: the c20 totals stand together and in the order of their lines (a count with words in place of a value in the first review would otherwise come last). The other totals keep their place.
keys = list(tot); i20 = next((i for i, k in enumerate(keys) if k.startswith("c20")), len(keys))
tot = {k: tot[k] for k in keys[:i20] + [k for k in ORDER if k in tot] + [k for k in keys[i20:] if not k.startswith("c20")]}
print("===== all", len(P), "| with a protocol:", sum(os.path.exists(f"{W}/runs/{p}/{L}/protocol.md") for p in P))
for k, v in tot.items(): print(f"   {k}: {v if not isinstance(v, list) else round(sum(v) / len(v), 2)}")
# eval-c20: a total above counts the reviews with a value only. Where a review has words in place of a value (absent, by hand, no yardstick, no term named), it is said here.
print("===== c20 counts with words in place of a value in some reviews")
for k, ws in words.items():
    sp = [w for w in ws if w in SPECIAL]
    if sp: print(f"   {k}: {vals.get(k, 0)} with a value | " + ", ".join(f"{w}: {sp.count(w)}" for w in sorted(set(sp))))
print("===== c20 T1: how a member's asking is told. An added term (string_check.json) counts as named when its own words stand in a message of the team after the builder's report and before the last message that certifies the search (a certification line itself is not read). It counts as asked back when the builder's result file or the 'Removed because' lines of its report hold it. Whether the member asked or said yes to an offer of the assistant, and whether a reply gives a figure made in another way than an audit row or two counts, is read by hand at the lines named.")
print("===== c20 H1: the eval-c20 cleaning was imported from", NEW_SCRIPTS or "nowhere: absent", "| the eval-c19 cleaning from", OLD_SCRIPTS)
