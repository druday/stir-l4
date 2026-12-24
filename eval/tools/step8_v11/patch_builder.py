"""eval-c19, builder: two rules added to step8_v11.py as switches that are off by default (without them the script writes what it wrote).
R11-3 (--cit-all): the minimum of test records found through citations may be met over all test records when the limit loses none of them.
R11-4 (--shared): a term that satisfies two AND-ed concept blocks is changed in the smallest way, and the change is kept only if it passes the limit test.
Usage: python3 patch_builder.py   (edits scripts/step8_v11.py beside this file, from the copy of e18; refuses when an old text is not found exactly once)"""
import os
S = os.path.dirname(os.path.abspath(__file__)) + "/scripts/"; p = S + "step8_v11.py"; t = open(p).read()
def edit(a, b):
    global t
    assert t.count(a) == 1, (t.count(a), a[:100]); t = t.replace(a, b)
# switches
edit('''    a = ap.parse_args(); pmid, run, el_label, label = a.pmid, a.run, a.elements, a.out''',
'''    ap.add_argument("--cit-all", action="store_true", help="R11-3: a limit that loses no test record may meet the minimum of citation-found records over all test records")
    ap.add_argument("--shared", action="store_true", help="R11-4: a term that satisfies two AND-ed concept blocks is changed in the smallest way when the change passes the limit test")
    a = ap.parse_args(); pmid, run, el_label, label = a.pmid, a.run, a.elements, a.out''')
edit('''    if a.protect_share and not (r82 and r84 and r85): sys.exit(''',
'''    if (a.cit_all or a.shared) and not (a.protect_share and a.limit_sure): sys.exit("--cit-all and --shared are rules of version 11 with --protect-share and --limit-sure: they are refused without them")
    if a.protect_share and not (r82 and r84 and r85): sys.exit(''')
# R11-3
edit('''    n0 = pm.count(string(chosen, "")); all0 = pm.hits(string(chosen, ""), T); d0 = all0 & dev; c0 = d0 & cit
''', '''    n0 = pm.count(string(chosen, "")); all0 = pm.hits(string(chosen, ""), T); d0 = all0 & dev; c0 = d0 & cit
    ca0 = all0 & cit   # R11-3: the citation-found records among all test records the joined blocks find
''')
edit('''        rec = {"id": e["id"], "kind": e["kind"], "cut": round(cut, 3), "dev_lost": f"{lost}/{len(d0)}", "citation_dev_lost": f"{cl}/{len(c0)}"}
''', '''        via = bool(a.cit_all) and e["kind"] != "humans" and not ok and cut >= MIN_CUT and len(ca0) >= MIN_CIT and not all0 - h   # R11-3: no test record lost, and enough citation-found records among all of them
        ok = ok or via
        rec = {"id": e["id"], "kind": e["kind"], "cut": round(cut, 3), "dev_lost": f"{lost}/{len(d0)}", "citation_dev_lost": f"{cl}/{len(c0)}"}
        if a.cit_all and e["kind"] != "humans": rec["citation_all_lost"] = f"{len(ca0 - h)}/{len(ca0)}"
''')
edit('''            if ok and top >= a.limit_sure: ok = False; rec["by"] = "R9-3"
''', '''            if ok and top >= a.limit_sure: ok = False; rec["by"] = "R9-3"
        if via and ok: rec["by"] = "R11-3"
''')
# R11-4
edit('''    # Version 10: how the string is written. The size that counts is that of the final string, with the limit on reviews.
''', '''    # R11-4 (--shared): one term that satisfies two AND-ed concept blocks. For the records it finds, the second block asks nothing.
    # Two cases are looked for among the blocks as they stand after pruning: the same term in two blocks, and a subject heading
    # searched with its narrower headings (X[mh]) that finds every record of a heading of another block. The smallest change is
    # tried: the heading without its narrower headings (X[mh:noexp]), or the shared term taken out of one of the two blocks. It
    # is kept only if it passes the test of a limit as trial() has it, on the same test records, a loss counted together with
    # that of the limits already added. A protected term, a term that is never tested and the last term of a block stay.
    r114 = None
    if a.shared:
        pm.phase = "R11-4 shared terms"; r114 = {"cases": [], "records_before": None, "records_after": None}
        EXPL = re.compile(r'\\s*("?[^"\\[\\]()]+?"?)\\s*\\[(mh|mesh|mesh terms)\\]\\s*$', re.I)
        stays = lambda c, t: "the term is protected" if t in prot else f"it is never tested ({fixed11[(c, t)]})" if (c, t) in fixed11 else "it is the last term of its block" if len(cur[c]) == 1 else None
        cases = []   # one per change that could be made
        for i, ci in enumerate(ids):
            for cj in ids[i + 1:]:
                for t in [x for x in cur[ci] if nk(x) in {nk(y) for y in cur[cj]}]:
                    u = next(y for y in cur[cj] if nk(y) == nk(t)); g = f"same:{ci}:{cj}:{nk(t)}"
                    cases += [{"kind": "same term", "group": g, "concept": ci, "term": t, "others": [[cj, u]], "change": "taken out of this block", "new_term": None},
                              {"kind": "same term", "group": g, "concept": cj, "term": u, "others": [[ci, t]], "change": "taken out of this block", "new_term": None}]
        for cj in ids:
            for t2 in cur[cj]:
                mm = EXPL.match(t2)
                if not mm: continue
                inside = [[ci, t1] for ci in ids if ci != cj for t1 in cur[ci] if HEAD.search(t1) and nk(t1) != nk(t2) and pm.count(f"({t1}) NOT ({t2})") == 0 and pm.count(f"({t1}) NOT ({mm.group(1)}[mh:noexp])") > 0]   # t2 finds every record of t1, and not every one without its narrower headings: only then does the change touch what the two blocks share
                if inside: cases.append({"kind": "heading with its narrower headings", "group": f"heading:{cj}:{nk(t2)}", "concept": cj, "term": t2, "others": inside,
                                       "change": "searched without its narrower headings", "new_term": f"{mm.group(1)}[mh:noexp]"})
        def changed(cu, k):
            c, t, new = k["concept"], k["term"], k["new_term"]
            return {**cu, c: [new if y == t else y for y in cu[c] if y != t or (new and new not in cu[c])]}
        N114 = pm.count(string(cur, sfx)) if cases else None; r114["records_before"] = N114; todo = []
        for k in cases:
            k["note"] = stays(k["concept"], k["term"])
            if k["note"]: k["changed"] = False; continue
            k["records_alone"] = pm.count(string(changed(cur, k), sfx)); todo.append(k)
        done = set()
        for k in sorted(todo, key=lambda k: k["records_alone"]):   # as the limits: the change that removes most records first
            there = [o for o in k["others"] if o[1] in cur[o[0]]]   # the terms of other blocks that made this a case and still stand
            if k["group"] in done or not there or k["term"] not in cur[k["concept"]] or len(cur[k["concept"]]) == 1:
                k["changed"] = False; k["note"] = "not tested: an earlier change settled this case" if k["group"] in done or not there else "not tested: after an earlier change the term is gone or is the last of its block"; continue
            tr = changed(cur, k); q = string(tr, sfx); n = pm.count(q); h = pm.hits(q, T); cut = 1 - n / N114 if N114 else 0
            lost, cl, gone_all = len(d0 - h), len(c0 - h), len(all0 - h); top = upper(gone_all, len(all0))
            ok = cut >= MIN_CUT and lost <= MAX_LOSS * len(d0) and ((len(c0) >= MIN_CIT and cl <= max(1, int(MAX_LOSS * len(c0)))) or (bool(a.cit_all) and len(ca0) >= MIN_CIT and not gone_all))
            k.update(cut=round(cut, 3), records_before=N114, records_after=n, dev_lost=f"{lost}/{len(d0)}", citation_dev_lost=f"{cl}/{len(c0)}", all_lost=f"{gone_all}/{len(all0)}", upper90=round(top, 4))
            if a.cit_all: k["citation_all_lost"] = f"{len(ca0 - h)}/{len(ca0)}"
            if ok and top >= a.limit_sure: ok = False; k["by"] = "R9-3"
            k["changed"] = ok; log(f"R11-4 {k['kind']}: {k['term']} ({k['concept']}) {k['change']}: {N114} -> {n} records, test records lost {gone_all}/{len(all0)} -> {'CHANGED' if ok else 'not changed'}")
            if ok:
                if k["new_term"] and k["new_term"] in tr[k["concept"]] and k["new_term"] not in hitsof[k["concept"]]: hitsof[k["concept"]][k["new_term"]] = pm.hits(f"({k['new_term']})", T) & (dev | val)
                if "n" in st92: st92["n"] -= N114 - n   # the running count of R9-2 follows the change
                cur, N114 = tr, n; done.add(k["group"]); gone11.add((k["concept"], k["term"]))   # as a term R11-1 removed: version 10 does not add it again as another form of a word that stayed
        r114["cases"] = [{x: y for x, y in k.items() if x != "group"} for k in cases]; r114["records_after"] = N114
        log(f"R11-4: {len(cases)} possible changes for terms that satisfy two blocks, {sum(bool(k.get('changed')) for k in cases)} made")
    # Version 10: how the string is written. The size that counts is that of the final string, with the limit on reviews.
''')
edit('''**({"v11": v11} if a.protect_share else {})}''', '''**({"v11": v11} if a.protect_share else {}), **({"v11_shared": r114} if a.shared else {})}''')
edit('''    if a.protect_share: meta["protect_share"] = a.protect_share   # R11-1; no key when the rule is off, as in version 10
''', '''    if a.protect_share: meta["protect_share"] = a.protect_share   # R11-1; no key when the rule is off, as in version 10
    if a.cit_all: meta["cit_all"] = True    # R11-3; no key when the rule is off
    if a.shared: meta["shared"] = True      # R11-4; no key when the rule is off
''')
# the docstring names the two rules
edit('''"""Step 8 builder v11: version 10 plus one rule on protected terms, behind a switch.
''', '''"""Step 8 builder v11: version 10 plus one rule on protected terms, behind a switch; and, with eval-c19, two further rules behind
switches of their own, --cit-all (R11-3) and --shared (R11-4). Both are refused without --protect-share and --limit-sure. They
are described at the two switches and in the comment above the block "R11-4". Without them the script is what it was.
''')
open(p, "w").write(t); import hashlib; print("step8_v11.py patched; sha256", hashlib.sha256(t.encode()).hexdigest()[:16], "lines", t.count("\n"))
