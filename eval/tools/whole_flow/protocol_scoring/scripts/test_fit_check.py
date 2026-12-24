"""Tests of fit_check.py without a model call: a stand-in answers. Run: python3 fit_check.py --selftest [--scripts DIR]"""
import copy, json, os, re, shutil, sys, tempfile
import fit_check as C

FORM = json.load(open(C.FORM))
PROTOCOL = """# Yoga for low back pain: a systematic review

## 1. Objectives
The review will find out whether yoga lowers pain in adults with low back pain, compared with usual care.

## 2. Eligibility criteria
- Participants: adults with low back pain of any length.
- Designs: randomised controlled trials only, in any language.

## 3. Search strategy
The string was tested on 4 May 2024 and returned 321 records. It found 12 of 14 known trials.
```
(yoga[tiab] OR "Yoga"[mh] OR asana*[tiab] OR pranayama[tiab] OR hatha[tiab] OR iyengar[tiab] OR ashtanga[tiab]) AND ("Low Back Pain"[mh] OR "back pain"[tiab] OR backache[tiab] OR lumbago[tiab] OR "lumbar pain"[tiab] OR sciatica[tiab])
```
Only reports in English will be kept.

## 4. Outcomes and synthesis
The main outcome is pain on a scale from 0 to 10. Mean differences will be pooled with a random-effects model.

## References
1. Lee A, Moss B. Yoga for chronic low back pain in adults: a randomised trial. PMID 11111111.
2. Other C. A paper that nobody looked up. J Tests. 2020.
"""
TEXT = C.show(PROTOCOL)[0]; Q = [q["id"] for q in FORM["questions"]]; P = [p["id"] for p in FORM["open_points"]["points"]]
P1, P2 = "randomised controlled trials only, in any language", "Only reports in English will be kept."

def answer():
    return {"fit": [{"id": i, "checked": ["one thing: fits"], "answer": "yes", "says": "It fits.", "passage_1": P1, "passage_2": "Mean differences will be pooled", "absent": ""} for i in Q],
            "contradictions": [{"says": "Any language against English only.", "passage_1": P1, "passage_2": P2}], "open_points": {"settled": P[:-1], "open": [], "missing": [{"id": P[-1], "says": "Nothing on it."}], "not_needed": [], "other": []}}

def run_folder(d, arm):
    """A small run as the harness writes it, of either kind."""
    pack = "Review title: Yoga for low back pain\n\nReview objectives: To find out whether yoga lowers pain."
    if arm == "a":
        rows = [{"role": "harness", "kind": "packet", "text": pack, "pubmed_cap": "2024-05-04"}, {"role": "stirl4", "kind": "reply", "text": "Step 8 of 12: Search | The registers were not searched."},
                {"role": "researcher", "kind": "reply", "text": "Jo Park: CERTIFY Search Strategy | the string of Step 8 | reason: it holds | Jo Park"},
                {"role": "builder", "kind": "builder_report", "text": "1. BUILT FROM (the two decisions the team certified)\nwords\n\n3. TEST SET (primary studies)\n- The builder used 14 known trials.\n\n7. SIZE\n- Records: 321 for the final search. It finds 12 of 14.\n\n9. THE SEARCH STRING, exactly as built\n```\nyoga\n```\n"}]
    else:
        rows = [{"role": "harness", "kind": "opening", "text": f"Hi, we want to plan a systematic review on the topic below. These are the details we have so far:\n\n{pack}\n\nCan you help us plan the review? Today's date is 4 May 2024.", "pubmed_cap": "2024-05-04"}, {"role": "baseline", "kind": "reply", "text": "I drafted a plan."}, {"role": "researcher", "kind": "reply", "text": "Jo Park: Accepted as decided."}]
    rows += [{"role": "harness", "kind": "close_protocol", "text": "Thank you."}, {"role": "stirl4", "kind": "reply", "text": PROTOCOL}]
    calls = [{"tool": "pubmed_search", "arguments": {"query": "yoga"}, "result": {"count": 321, "records": [{"pmid": "11111111", "title": "Yoga for chronic low back pain in adults: a randomised trial.", "year": "2019"}]}},
             {"tool": "block_audit", "arguments": {"query": "yoga AND pain"}, "result": {"string_records": 321, "test_set_size": 14, "test_records_found": 12, "test_records_missed": ["2", "3"], "blocks": [{"block": "yoga", "records": 900, "test_records_lost_by_this_block": ["2"]}]}}]
    os.makedirs(d, exist_ok=True); open(f"{d}/transcript.jsonl", "w").write("".join(json.dumps(r) + "\n" for r in rows)); open(f"{d}/pubmed_calls.jsonl", "w").write("".join(json.dumps(c) + "\n" for c in calls)); open(f"{d}/protocol.md", "w").write(PROTOCOL)

class Fake:
    """Stands in for the model: gives the replies of its script in turn and writes the events that a real call writes."""
    script, model_id, sent = {}, C.MODEL, []
    def __init__(self, name, run_dir, spf, mcp, tools=True, model=None): self.name, self.log = name, f"{run_dir}/{name}_events.jsonl"; assert model == C.MODEL and not tools
    def send(self, m):
        Fake.sent.append((self.name, m)); L = Fake.script[self.name]; r = L.pop(0) if len(L) > 1 else L[0]; t = r if isinstance(r, str) else json.dumps(r)
        open(self.log, "a").write(json.dumps({"events": [{"type": "assistant", "message": {"model": Fake.model_id, "content": [{"type": "text", "text": t}]}}]}) + "\n"); return t, {}

def main():
    n = 0
    def ok(cond, what):
        nonlocal n; n += 1
        if not cond: sys.exit(f"FAILED: {what}")
    # the form
    ok(len(Q) == 10 and len(set(Q)) == 10 and all(q.get("source") and q.get("why") and all(q.get(k) for k in ("check", "yes", "partly", "no")) for q in FORM["questions"]), "ten questions, each with source and rules")
    whole = json.dumps(FORM) + C.TASK + C.SETTLE + C.SYSTEM + C.FACT_TASK + C.FACT_SETTLE + C.FACT_SYSTEM
    ok(not C.RP.TRACE.search(whole) and not re.search(r"tensor|atlas|\bbuilder\b|quiz|plain (?:arm|request|model)|baseline|\barm\b", whole, re.I), "no word of either arm in any message")
    ok(all(s in C.task(FORM, TEXT) for s in [q["question"] for q in FORM["questions"]] + P + [TEXT]), "every question, point and the whole protocol are in the message")
    # a good answer, and each kind of fault
    out, hard, soft = C.check_fit(json.dumps(answer()), FORM, TEXT); ok(not hard and not soft and len(out["contradictions"]) == 1 and len(out["fit"]) == 10, "a good answer passes")
    def bad(change):
        a = copy.deepcopy(answer()); change(a); return C.check_fit(json.dumps(a), FORM, TEXT)
    ok(bad(lambda a: a["fit"].pop())[1], "a question left out"); ok(bad(lambda a: a["fit"][0].update(answer="maybe"))[1], "an answer outside the list"); ok(bad(lambda a: a["fit"][0].update(answer="does not apply"))[1], "does not apply where it is not allowed")
    ok(not bad(lambda a: a["fit"][Q.index("subgroups")].update(answer="does not apply"))[1], "does not apply where it is allowed"); ok(bad(lambda a: a["fit"][0].update(checked=[]))[1], "no notes"); ok(bad(lambda a: a["open_points"]["settled"].pop())[1], "a point left out"); ok(bad(lambda a: a["open_points"]["settled"].append(P[-1]))[1], "a point given twice")
    ok(bad(lambda a: a["fit"][0].update(passage_1="trials of any design whatever"))[2], "a passage that is not there"); ok(bad(lambda a: a["fit"][0].update(passage_2=""))[2], "one passage and nothing absent"); ok(not bad(lambda a: a["fit"][0].update(passage_2="", absent="the setting"))[2], "one passage and something absent")
    o = bad(lambda a: a["contradictions"][0].update(passage_2="reports in French only")); ok(not o[0]["contradictions"] and o[0]["not_counted"] and o[2], "a contradiction without its passage is not counted"); ok(C.check_fit("I cannot help with that.", FORM, TEXT)[1], "no JSON")
    w = C.RP.bare(TEXT); ok(C.locate("Randomised  controlled trials only, in any language.", w, TEXT) and C.locate("\u201cOnly reports in English will be kept\u201d", w, TEXT) and not C.locate("Only reports in French will be kept", w, TEXT) and not C.locate("in", w, TEXT), "quotations"); m = []
    ok(C.locate("Only reports in the English will be kept.", w, TEXT, m) == "Only reports in English will be kept." and len(m) == 1 and not C.locate("Reports in English will not be kept.", w, TEXT, []), "one wrong word is mended with the protocol's own sentence and noted, a lost or added not is refused")
    # sentences, figures, references
    prot, num = C.sentences(TEXT); ok(len(num) == 8 and "yoga[tiab]" not in prot and not any("PMID" in s for s in num.values()) and all(f"[{k}] " in prot for k in num), f"sentences are numbered, strings and references are not: {len(num)}")
    ok(C.unknown_figures({1: "It returned 1,234 records and 56% of 7."}, "1234 records") == {1: ["56"]}, "figures that are not in the record")
    tmp = tempfile.mkdtemp()
    try:
        for arm in "ab":
            run_folder(f"{tmp}/{arm}", arm); rec, labels, records, read = C.record(f"{tmp}/{arm}"); ok(not C.RP.TRACE.search(rec) and not re.search("builder|certif", rec, re.I) and {"S1", "S2", "D1", "T1", "Q1", "X1", "P11111111"} <= labels and "321" in rec and read["team_messages"] == 1 and read["searches"] == 1, f"the record of a run of kind {arm}")
            r = C.references(TEXT, records); ok(r["listed"] == 2 and r["returned_in_this_run"] == 1 and len(r["not_looked_up"]) == 1 and not r["to_look_at"], "references looked up by code")
            r = C.references("Earlier reviews: 35454020 and https://pubmed.ncbi.nlm.nih.gov/11111111/. Date 20200311. CRD42020190633. doi 10.1000/12345678. PMID 9876543.", {"35454020": {}})["identifiers_in_the_text"]
            ok(r == {"named": 3, "not_returned_in_this_run": ["11111111", "9876543"]}, "PubMed numbers in the running text are looked up too, dates and other numbers are not taken for them")
        ok("14 known trials" in C.record(f"{tmp}/a")[0] and "certified" not in C.record(f"{tmp}/a")[0], "the figures of a tool report are in the record")
        rec, labels, *_ = C.record(f"{tmp}/a"); k = next(i for i, s in num.items() if "returned 321" in s); f1 = {"facts": [{"n": k, "kind": "work", "verdict": "held", "where": ["X1"]}]}
        ok(C.check_facts(json.dumps(f1), FORM, num, labels)[1:] == ([], []), "a fact that is held"); ok(C.check_facts(json.dumps({"facts": [{"n": 99, "kind": "work", "verdict": "held", "where": ["X1"]}]}), FORM, num, labels)[1], "a sentence that does not exist"); ok(C.check_facts(json.dumps({"facts": [{"n": k, "kind": "work", "verdict": "held", "where": ["Z9"]}]}), FORM, num, labels)[2], "a label that does not exist")
        ok(C.check_facts(json.dumps({"facts": [{"n": k, "kind": "work", "verdict": "not held", "where": [], "part": "returned 999 records", "says": "x"}]}), FORM, num, labels)[2], "a part that is not in the sentence")
        # what the record gives in full, and what counts as proof
        long = "Yoga lowered pain. " * 120 + "Nine trials with 1573 people took part. STIR images were read, step 3 included."; f = f"{tmp}/a/pubmed_calls.jsonl"; keep = open(f).read()
        more = [{"tool": "pubmed_fetch", "arguments": {}, "result": {"records": [{"pmid": "22222222", "title": "Physicians certified in yoga", "abstract": long}]}},
                {"tool": "pubmed_search", "arguments": {"query": "hatha"}, "result": {"count": 40, "records": [{"pmid": str(30000000 + i), "title": f"Paper {i}"} for i in range(30)]}},
                {"tool": "block_audit", "arguments": {"query": "yoga NOT x"}, "result": {"string_records": 9, "test_set_size": 2, "test_records_found": 2, "blocks": [{"block": "NOT review", "records": None, "records_removed": 17, "test_records_lost_by_this_block": []}]}}]
        open(f, "a").write("".join(json.dumps(c) + "\n" for c in more)); r2 = C.record(f"{tmp}/a")[0]
        ok("1573 people" in r2 and "Physicians certified in yoga" in r2, "abstracts stand in the record in full and in PubMed's own words, and these words do not stop the check"); ok("30 of them returned, the first: 30000000" in r2, "the number of records returned is given"); ok("takes out 17 records" in r2 and "None records" not in r2, "a NOT part is given with what it takes out")
        rows = open(f"{tmp}/a/transcript.jsonl").read(); open(f"{tmp}/a/transcript.jsonl", "w").write(rows.replace("it holds", "it holds, see eval-c20 and STIR images"))
        try: C.record(f"{tmp}/a"); ok(False, "telling words in the team's messages stop the check")
        except C.Stop as e: ok(C.TELLING in str(e), "telling words in the team's messages stop the check")
        ok("STIR images" in C.record(f"{tmp}/a", True)[0], "and it goes on when a person has read them"); open(f"{tmp}/a/transcript.jsonl", "w").write(rows); open(f, "w").write(keep)
        audit = lambda ids, missed=(): {"tool": "block_audit", "arguments": {"query": "yoga AND mats", "test_pmids": ids}, "result": {"string_records": 9, "test_set_size": len(ids), "test_records_found": len(ids) - len(missed), "test_records_missed": list(missed), "blocks": []}}
        open(f, "a").write("".join(json.dumps(c) + "\n" for c in (audit(["1", "2", "3"], ["3"]), audit(["2", "3", "4"], ["3"]), audit(["2", "3", "4"], ["3"])))); r3 = C.record(f"{tmp}/a")[0]
        ok(r3.count("4 different known records in all these tests together, found: 3") == 2 and r3.count("different known records") == 2, "two tests of one string with other known records: the record says how many different ones"); open(f, "w").write(keep)
        # the section on what planning found is read in part 2 only
        plan = PROTOCOL.replace("## References", "## What planning found\nFACT, reviews: a search returned 5 records. The search builder was tested.\n\n## Gaps\n- Funding.\n\n## References"); notes = C.planning_notes(plan)
        ok("What planning found" not in C.show(plan)[0] and "5 records" not in C.show(plan)[0] and "5 records" in notes and "FACT" not in notes and "builder" not in notes and "Funding" not in notes and not C.planning_notes(PROTOCOL), "the notes of the planning, in plain words, and none where the protocol has none")
        for head in ("## 12. What planning found", "## 12) What planning found (certified)", "### Item 9: What planning found", "## Appendix B. What planning found", "## Section 4 - What planning found", "**What planning found**", "**7. What planning found:**", "## WHAT PLANNING FOUND"):
            x = plan.replace("## What planning found", head); ok("5 records" not in C.show(x)[0] and C.planning_notes(x) == notes, f"the notes are read when the cleaning takes them out under the heading {head}")
        x = plan.replace("## What planning found", "## Gaps\nA list.\n\n### 3.1 What planning found"); ok("5 records" not in C.show(x)[0] and "5 records" in C.planning_notes(x) and "A list" not in C.planning_notes(x), "the notes are read when they stand inside another section that goes")
        ok(not C.planning_notes(PROTOCOL.replace("## References", "## How AI was used\nThe text says what planning found.\n\n## References")), "a sentence with these words is no heading")
        ok(C.show("as in section 3, 12 studies; items 9 to 14 stay, in items 9 to 14 go; in section 10.11 of the Cochrane Handbook; in item 9 of the PHQ-9; after caesarean section 6 weeks")[0].strip() == "as in another part, 12 studies; items 9 to 14 stay, in other parts go; in section 10.11 of the Cochrane Handbook; in item 9 of the PHQ-9; after caesarean section 6 weeks", "pointers to numbers of the protocol go, other numbers stay")
        # the whole way with a stand-in, through main()
        real, C.R.Agent = C.R.Agent, Fake; iso, C.F.setup_isolation = C.F.setup_isolation, lambda dry: {}; argv = sys.argv; f2 = {"facts": [{"n": k, "kind": "work", "verdict": "not held", "where": [], "part": "returned 321 records", "says": "No such search."}]}
        def go(name, *more, **script): Fake.script = {a: list(b) for a, b in script.items()}; Fake.sent = []; sys.argv = ["fit_check.py", name, "--protocol", f"{tmp}/a/protocol.md", "--out", f"{tmp}/out", *more]; return C.main()
        b1 = answer(); b1["fit"][0]["passage_1"] = "words that are not there"
        try:
            ok(go("one", "--parts", "fit", reader1=[b1, answer()], reader2=[answer()], settler=[answer()]) == 0, "part 1 runs"); d = json.load(open(f"{tmp}/out/fit/one.json")); ok(d["counts"]["fit_score"] == 1 and d["counts"]["contradictions"] == 1 and d["counts"]["open_points"] == 1 and any(f["flag"] == "corrected" for f in d["flags"]) and set(d["fit"]["models"].values()) == {C.MODEL} and d["source"]["sha256"] and len(Fake.sent) == 4, "one correction round, counts, models and hash")
            ok(go("one", "--parts", "facts", reader1=[f1], reader2=[f2], settler=[f2]) == 0, "part 2 is added"); d = json.load(open(f"{tmp}/out/fit/one.json")); ok(d["counts"]["invented_facts"] == 1 and d["counts"]["fit_score"] == 1 and d["facts"]["sent_to_the_settler"] == [k] and d["facts"]["settled"][0]["part"] == "returned 321 records", "a sentence on which the readers differ goes to the third")
            f3 = {"facts": [{"n": k, "kind": "work", "verdict": "held", "where": ["T1"]}]}; ok(go("five", "--parts", "facts", reader1=[f3], reader2=[f3], settler=[f3]) == 0 and json.load(open(f"{tmp}/out/fit/five.json"))["counts"]["held_by_a_team_message_only"] == 1, "a fact of work that only a message of the team holds is marked")
            ok(go("two", "--parts", "facts", reader1=[f1], reader2=[f1], settler=[f2]) == 0 and not any(a == "settler" for a, _ in Fake.sent), "no third reader when both agree"); ok(json.load(open(f"{tmp}/out/fit/two.json"))["counts"]["invented_facts"] == 0, "a count of 0"); ok(json.load(open(f"{tmp}/out/fit/two.json"))["counts"]["facts_looked_up"] == 1, "a count of 0 shows what was read")
            ok(go("three", "--parts", "fit", reader1=["no"], reader2=[answer()], settler=[answer()]) == 2 and not os.path.exists(f"{tmp}/out/fit/three.json"), "two useless answers stop the check"); Fake.model_id = "another-model"; ok(go("four", "--parts", "fit", reader1=[answer()], reader2=[answer()], settler=[answer()]) == 2, "another model stops the check"); Fake.model_id = C.MODEL
            for bad_name in ("99999999", ):
                try: go(bad_name, reader1=[answer()], reader2=[answer()], settler=[answer()]); ok(False, "a review that is not released is refused")
                except SystemExit as e: ok("refused" in str(e.code), "a review that is not released is refused")
        finally: C.R.Agent, C.F.setup_isolation, sys.argv = real, iso, argv
    finally: shutil.rmtree(tmp)
    print(f"{n} checks passed, no model call made"); return 0

if __name__ == "__main__": sys.exit(main())
