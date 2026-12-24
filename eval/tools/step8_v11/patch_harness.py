"""eval-c19, harness and builder record: the report of the two new builder rules, and their tie to the configuration.
1. step8_v11.py: with --cit-all the result says so (key cit_all inside v11), so that a report can be refused for a result made with other switches.
2. run_full.py: the words of a limit judged over all test records (R11-3); the lines of part 6 on a term that satisfies two concepts (R11-4);
   load_config ties --cit-all and --shared to their sentences; builder_report refuses a result made with other switches.
Usage: python3 patch_harness.py   (after patch_builder.py; edits scripts/ beside this file; refuses when an old text is not found exactly once)"""
import os
S = os.path.dirname(os.path.abspath(__file__)) + "/scripts/"
def patch(name, edits):
    t = open(S + name).read()
    for a, b in edits:
        assert t.count(a) == 1, (name, t.count(a), a[:100]); t = t.replace(a, b)
    open(S + name, "w").write(t); print(name, "patched")
patch("step8_v11.py", [
('''        gone11 = {k for k, w in did.items() if w == "removed"}
''', '''        gone11 = {k for k, w in did.items() if w == "removed"}
        if a.cit_all: v11["cit_all"] = True   # R11-3; no key when the rule is off
''')])
patch("run_full.py", [
# the two switches and their sentences go together
('''WRITTEN = {"--spelling": ("spelling", "other_forms"), "--covered": ("covered", "covered_terms")}''',
 '''CIT_ALL_WORDS = "a limit that loses no test record at all also passes this test when at least {min_citation} of all test records came that way"   # report.narrowing_rule with --cit-all (step8_v11.py, eval-c19)
WRITTEN = {"--spelling": ("spelling", "other_forms"), "--covered": ("covered", "covered_terms")}'''),
('''    if nt and re.search(r"\\{[^{}]*\\}", nt): sys.exit(f"{path}: report.near_terms holds a place to fill in; it is printed as it stands")
''', '''    if nt and re.search(r"\\{[^{}]*\\}", nt): sys.exit(f"{path}: report.near_terms holds a place to fill in; it is printed as it stands")
    if (CIT_ALL_WORDS in cfg["report"]["narrowing_rule"]) != ("--cit-all" in step8_switches(cfg)): sys.exit(f"{path}: the switch --cit-all of the step 8 stage and the sentence on it in report.narrowing_rule ('{CIT_ALL_WORDS}') go together, and one of them is missing; the builder report could not describe the limits")
    sh = cfg["report"].get("shared_terms")
    if bool(sh) != ("--shared" in step8_switches(cfg)): sys.exit(f"{path}: report.shared_terms and the switch --shared of the step 8 stage go together, and one of them is missing; the builder report could not describe the string")
    if sh and re.search(r"\\{[^{}]*\\}", sh): sys.exit(f"{path}: report.shared_terms holds a place to fill in; it is printed as it stands")
'''),
# the words of a decision
('''    if d.get("added"):
        return (f"ADDED: it is a limit to human studies, and, {PART}, it loses none that the search still finds" if d.get("by") == "R7"
                else "ADDED: it passes every test it has to pass")
''', '''    wide = _frac(d.get("citation_all_lost"))   # eval-c19: the records that came through reference lists among ALL test records, written only when the rule on them is on
    if d.get("added"):
        return (f"ADDED: it is a limit to human studies, and, {PART}, it loses none that the search still finds" if d.get("by") == "R7"
                else f"ADDED: it passes every test it has to pass. Test 3 was met over all test records: the limit loses none of them, and {wide[1]} of them came through reference lists" if d.get("by") == "R11-3" and wide[1] is not None
                else "ADDED: it passes every test it has to pass")
'''),
('''        if cn < th["min_citation"]: part.append(f"only {cn} came through reference lists, and at least {th['min_citation']} are needed to judge a limit")
''', '''        none_lost = wide[1] is not None and _frac(d.get("all_lost"))[0] == 0   # then test 3 may be met over all test records
        if cn < th["min_citation"] and none_lost and wide[1] >= th["min_citation"]: pass
        elif cn < th["min_citation"] and none_lost: part.append(f"only {cn} came through reference lists, and only {wide[1]} of all test records, and at least {th['min_citation']} are needed to judge a limit")
        elif cn < th["min_citation"]: part.append(f"only {cn} came through reference lists, and at least {th['min_citation']} are needed to judge a limit")
'''),
# part 6: a term that satisfies two concepts
('''OWN_V10 = "- Never removed,''', '''def shared_lines(cfg, res, num, th):
    """eval-c19, part 6: a term that satisfies two concepts at once (--shared of step8_v11.py), from the builder's own record
    (key v11_shared of the result). The sentence that states the rule comes from the configuration; code writes each case, the
    change that was tried, what it removed and lost, and whether it was made, in the words of a limit. A result made with
    another setting of the switch than the configuration has refuses the report."""
    on, rec = "--shared" in step8_switches(cfg), res.get("v11_shared")
    if bool(isinstance(rec, dict)) != on: raise Stop("builder_report_refused", f"the step 8 result was made {'with' if isinstance(rec, dict) else 'without'} --shared, and the step 8 stage of the builder configuration has it switched {'on' if on else 'off'}; no report was written")
    if not on: return []
    final, out = res.get("final_terms") or {}, []
    for k in sorted(rec.get("cases") or [], key=lambda k: bool(k.get("note"))):   # the cases that were tested come first: a case can be settled by a change that another line tells
        c, t, new = k["concept"], k["term"], k.get("new_term"); others = "; ".join(f"{u} ({num.get(o, o)})" for o, u in k.get("others") or [])
        if k.get("changed") and (t in final.get(c, []) or (new and new not in final.get(c, []))):
            raise Stop("builder_report_refused", f"the step 8 result records {t} as changed by the rule on terms that satisfy two concepts, and its final terms do not show the change; no report was written")
        tried = "The change would be" if k.get("note") else "Tried"   # a case with a note was not tried
        head = (f"{t} ({num.get(c, c)}), searched with its narrower headings, also finds every record of {others}. {tried}: the heading without its narrower headings, {new}." if new
                else f"{t} ({num.get(c, c)}) also stands in {num.get((k.get('others') or [[c]])[0][0], 'another concept')}. {tried}: the term taken out of {num.get(c, c)}.")
        if k.get("note"): out.append(f"- {head} NOT CHANGED and not tested: {str(k['note']).replace('not tested: ', '')}."); continue
        (g, n), cut = _frac(k.get("all_lost")), k.get("cut")
        meas = f" {'This removed' if k.get('changed') else 'When it was tested, this removed'} {cut:.1%} of the records ({k.get('records_before')} to {k.get('records_after')}). With it the search loses {g} of the {n} test records that the joined blocks find, a loss counted together with that of the limits of part 5."
        cn = _frac(k.get("citation_dev_lost"))[1]; via = bool(k.get("changed")) and cn is not None and cn < th["min_citation"] and _frac(k.get("citation_all_lost"))[1] is not None   # a change that was made with too few of these records in the part for choosing limits met test 3 over all test records; the builder writes no "by" for it
        why = decision_words({**k, "kind": "terms", "added": bool(k.get("changed")), **({"by": "R11-3"} if via else {})}, th)
        why = why.replace("would justify a limit", "would justify a change").replace("to judge a limit", "to judge a change").replace("the limit loses none", "the change loses none")   # the words of a limit, said of a change
        out.append(f"- {head}{meas} " + (why.replace("ADDED", "CHANGED", 1) if k.get("changed") else why.replace("NOT ADDED", "NOT CHANGED", 1)) + "."
                   + (f" With {t} as it was, the search would find {k.get('records_before')} records at this point, not {k.get('records_after')}. The terms of {num.get(c, c)} listed above as removed were tested before this change and were not tested again after it." if k.get("changed") else ""))
    return ["- " + cfg["report"]["shared_terms"] + f" Here: {len(out)} case{'' if len(out) == 1 else 's'}" + ("." if not out else ":")] + out

OWN_V10 = "- Never removed,'''),
('''          f"- Written in two forms and merged into one: {res.get('duplicate_forms_merged', 0)} terms.",
          *protected_lines(res, own, num)]''', '''          f"- Written in two forms and merged into one: {res.get('duplicate_forms_merged', 0)} terms.",
          *protected_lines(res, own, num), *shared_lines(cfg, res, num, th)]'''),
('''    lim = review_limit(cfg, bp, res)
    ids = [c["id"] for c in frame["concepts"]]; q = res["string"]; L = []''', '''    if bool((res.get("v11") or {}).get("cit_all")) != ("--cit-all" in step8_switches(cfg)):
        raise Stop("builder_report_refused", f"the step 8 result was made {'with' if (res.get('v11') or {}).get('cit_all') else 'without'} --cit-all, and the step 8 stage of the builder configuration has it switched {'on' if '--cit-all' in step8_switches(cfg) else 'off'}; no report was written")
    lim = review_limit(cfg, bp, res)
    ids = [c["id"] for c in frame["concepts"]]; q = res["string"]; L = []'''),
])

# part 7: where a term that satisfies two concepts was changed, the line on the records says so (after the check of eval-c19)
patch("run_full.py", [
 ('''(", after the terms in part 6 were removed" if lim and (rm or nd) else "")''',
  '''((", after the terms in part 6 were removed" if rm or nd else ", after part 6") + (" and a term that satisfies two concepts was changed" if any(k.get("changed") for k in (res.get("v11_shared") or {}).get("cases") or []) else "") if lim and (rm or nd or any(k.get("changed") for k in (res.get("v11_shared") or {}).get("cases") or [])) else "")'''),
])
