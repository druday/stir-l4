"""Offline test of rate_protocols.py: no model, no network, invented texts only. Usage: python3 test_rate_protocols.py [path of protocol_rating/build.py]"""
import ast, contextlib, io, json, os, re, sys, tempfile
import rate_protocols as P, run_full as F, run_stirl4 as R

BUILD = sys.argv[1] if len(sys.argv) > 1 else f"{F.TRUE_EV}/protocol_rating/build.py"
PMID = "39513185"                                                                    # a released training review; its record here is invented
STRING = "(\"Fake Disease\"[mh] OR fakeword*[tiab] OR \"fake phrase\"[tiab])\nAND (\"Fake Drug\"[mh] OR fakedrug*[tiab] OR " + " OR ".join(f"fakename{n}[tiab]" for n in range(12)) + ")"
DOC = f"""# TEST protocol, invented
## Item 8. Eligibility criteria (PRISMA-P item 8)
**Item 8a. Designs**
Randomized trials with two or more groups only [accepted]. Case reports are left out (decided by Sam Lee).
**8b. People**
- Adults of any age – with fake disease
- People in hospital or at home
Mixed groups count only with separate results [not decided].
CERTIFY Research Question | accepted | reason: fits | Sam Lee, lead reviewer
## Item 9 and 10. Search
PubMed is searched with the string that the STIR-L4 builder wrote (Step 8).
```
{STRING}
```
## Item 15. Synthesis
Results are pooled with a random-effects model when three or more trials report the same outcome.
## 18. What planning found
SECRET one
### Reviews
SECRET two
## 19. How STIR-L4 and AI were used
SECRET three
## 20. Gaps
SECRET four
## References
1. An invented reference.
"""
REC = {"fields": {"Review title": "Fake drug for fake disease", "Review objectives": "To see whether fake drug helps.", "Study design": "Randomised trials.", "Population": "Adults with fake disease.",
                  "Searches": "MEDLINE and Embase.", "Main outcomes": "Pain at 12 weeks.", "Measures of effect: main outcomes": "Mean difference.", "Measures of effect: additional outcomes": "Risk ratio."}}
GOOD = {"design": ["Randomized trials with two or more groups only.", "Case reports are left out."], "population": ["Adults of any age - with fake disease\nPeople in hospital or at home", "Mixed groups count only with separate results (not decided)."],
        "searches": ["PubMed is searched with the string that the builder wrote.", "[[BLOCK 1]]"], "synthesis": ["Results are pooled with a random-effects model when three or more trials report the same outcome."]}
PACKET = {"fields": {"Review title": "Fake drug as the team was given it", "Review objectives": "To see whether fake drug helps.", "Context": ""}}
F.PROJECT_EV = tempfile.mkdtemp(); PF = f"{F.PROJECT_EV}/data/extraction/{PMID}/input_packet.json"; os.makedirs(os.path.dirname(PF)); json.dump(PACKET, open(PF, "w"))      # never the real one
sent, script, OTHER = [], {}, {}

class Fake:
    """run_stirl4.Agent without a model: script[name] holds its replies in order, a text or a function of the message."""
    def __init__(self, name, run_dir, spf, mcp=None, tools=True, model="sonnet"): self.name, self.dir, self.model, self.n = name, run_dir, model, 0; assert not tools and mcp is None
    def send(self, message, timeout=0):
        r = script[self.name][min(self.n, len(script[self.name]) - 1)]; self.first = getattr(self, 'first', message); r = r(self.first) if callable(r) else r; self.n += 1; sent.append((self.name, message))
        open(f"{self.dir}/{self.name}_events.jsonl", "a").write(json.dumps({"events": [{"type": "system", "subtype": "init", "model": self.model}, {"type": "assistant", "message": {"model": OTHER.get(self.name, self.model), "content": [{"type": "text", "text": r}]}}]}) + "\n"); return r, {}

def entries(message, score=3, **over):
    ids = re.search(r"each of these ids, and no other: (.*?)\.\n", message)[1].split(", "); both = "<registered>" in message; L = []
    for i in ids:
        mine = re.search(rf'<field id="{i}".*?<protocol>\n(.*?)\n</protocol>', message, re.S)[1]
        z = {"id": i, "score": score, "line": "One line.", "missing": "a part", "strength": "none", "quote_protocol": [" ".join(mine.split("\n")[0].split()[:4])]}
        L.append({**z, **({"relation": "partly", "quote_registered": []} if both else {}), **over})
    return "Here it is:\n```json\n" + json.dumps({"fields": L}) + "\n```"

def run(*args, doc=None, arm=None):
    """main() with these arguments: exit code, the output folder and what was printed."""
    out = tempfile.mkdtemp(); reg = f"{out}/registered"; os.makedirs(reg); json.dump(REC, open(f"{reg}/{PMID}.json", "w")); open(f"{out}/protocol.md", "w").write(doc or DOC); sent.clear()
    if arm: json.dump({"arm": arm}, open(f"{out}/manifest.json", "w"))
    sys.argv = ["rate_protocols.py", PMID, "--out", f"{out}/o", "--registered", reg] + [x.replace("OUT", out) for x in args]; said = io.StringIO(); code = 0
    with contextlib.redirect_stdout(said):
        try: P.main()
        except SystemExit as e: code = e.code or 0
    return code, f"{out}/o", said.getvalue()
load = lambda out, k: json.load(open(f"{out}/{k}/{PMID}.json"))
def reset(): script.clear(); script.update(sorter=[json.dumps({"fields": GOOD}), "{\"fields\": {}}"], reader1=[lambda m: entries(m, 2)], reader2=[lambda m: entries(m, 4)], settler=[lambda m: entries(m, 3)])
done = []
def ok(name, x):
    done.append(name); print("ok  " if x else "FAIL", name)
    if not x: sys.exit(1)

R.Agent = Fake; F.setup_isolation = lambda dry: {"test": True}

text, gone = P.clean(DOC)
ok("cleaning: name, numbers, marks, notes and the three sections are gone", not re.search(r"STIR|Item|8a|8b|\[accepted|Sam Lee|CERTIFY|Step|SECRET|\b1[589]\.|\*\*", text) and "## References" in text)
ok("cleaning: an open point stays open", "(not decided)" in text)
ok("cleaning: everything taken out is listed", {g["what"] for g in gone} == {"section", "step or item number", "mark", "open point", "certification note", "certification line", "name"} and sum("SECRET" in g["text"] for g in gone) == 3)
plain = "## 2015 WHO list\nBoard-certified nurses (certified nurse midwives) count.\n## 5-year outcomes\nIn Step 2 two people read [the paper](https://x.org).\n## Gaps in the evidence\nText.\n"
ok("cleaning: ordinary text is left alone", P.clean(plain)[0] == plain)
ok("cleaning: the name goes without a trace in the sentence", P.clean("The STIR-L4 search builder wrote it. STIR-L4 asked.")[0] == "The search builder wrote it. the planning assistant asked.\n")
ok("cleaning: a protocol in one code fence is opened", P.clean("```markdown\n## A\nText.\n```")[0] == "## A\nText.\n")

same = lambda s: P.clean(s)[0] == s + "\n"
ok("cleaning: brackets, headings and numbers that belong to the review stay", all(map(same, ["Type 2 diabetes (confirmed by HbA1c of 6.5% or more) counts.", "Two people screen (disagreements are decided by a third reviewer).", "Drugs (approved by the FDA or EMA) count.",
   "Nurses (certified in diabetes education) count.", "Records (accepted by both reviewers) move on.", "Reports, [corrected and republished] too.", "They meet (disagreements are decided by Chris Diaz).", "It is settled (decided by the lead reviewer if they disagree).",
   "QT interval [corrected for heart rate].", "### 30 day mortality", "### 2.5 mg dose", "### 10\u201320 mg", "### 5:1 ratio", "## Gaps in knowledge", "## How AI tools change care"])) and P.clean("**18 years or older**")[0] == "18 years or older\n")
ok("cleaning: notes on who decided go", all(P.clean(f"Trials only{x}.")[0] == "Trials only.\n" for x in (" (certified)", " (certified 23 December 2026)", " (accepted)", " (recommended)", " (certified decision C, Sam Lee)", " [Sam Lee, accepted]", " [accepted; decided by Chris Diaz]",
   " [ACCEPTED by Chris Diaz, statistician]", " (suggested by the assistant)", ", as set in Step 6", " as fixed in item 8", " (item 8b)")) and P.clean("DRAFT: pool. GAP: the date. Decision E: random effects.")[0] == "pool. Open: the date. random effects.\n")
ok("cleaning: the parts of a reply around the document go", P.clean("Step 11 of 12: Protocol | Certified 8 of 8\n\nDone: all.\n# P\nNext, two people read: all.\nTo save: this.\n**Your turn:** certify.")[0] == "# P\nNext, two people read: all.\n")
ok("cleaning: the three sections are known by small variations of their names", all("SECRET" not in P.clean(f"{h}\nSECRET\n\n## Next\nx")[0] for h in ("## Gaps (open points)", "## Gaps and open points", "## List of gaps", "## How STIR-L4 and AI were used in planning", "## Section C. What planning found",
   "## A. What planning found", "### Additional section 1: What planning found", "## Appendix 1. What planning found", "## What planning found: the evidence so far", "## 1. **What planning found**", "## How STIR-L4 and artificial intelligence were used")))

T = "Non-randomised trials count. HbA1c > 6.5% is high, e.g. In ward A.\n> 18 years of age.\nReviews are eligible only when they hold raw data. Randomised trials count.\n| Population | Adults | Comparator | none |\nPopulation: adults with X; Comparator: any. Risk by ROBINS-I. Next one.\n10\u201320 mg daily"
W = P.bare(T); at = lambda q: (lambda s: s and T[s[0]:s[1]])(P.find(q, W, T)); full = lambda q: (lambda s: T[slice(*P.widen(s, T))])(P.find(q, W, T))
ok("places: whole words and numbers only, and a later place counts", at("randomised trials count") == "Randomised trials count" and at("trial") is None and at("5% is high") is None and at("20 mg daily") is None and at("6.5% is high") == "6.5% is high")
ok("places: a sign before a number stays", at("> 18 years") == "> 18 years" and at("HbA1c > 6.5%") == "HbA1c > 6.5%" and at("HbA1c 6.5%") is None)
ok("places: a passage grows to its sentence or row, not past a label", full("Reviews are eligible") == "Reviews are eligible only when they hold raw data." and full("Adults") == "| Population | Adults | Comparator | none |" and full("adults with X") == "adults with X"
   and full("any.") == "any." and full("Next one.") == "Next one." and full("HbA1c > 6.5% is high") == "HbA1c > 6.5% is high, e.g. In ward A.")

reset(); code, out, said = run("--protocol", "OUT/protocol.md"); s, a = load(out, "stirl4"), load(out, "ai"); m = json.load(open(f"{out}/work/{PMID}/manifest.json")); w = json.load(open(f"{out}/work/{PMID}/sorted.json"))
ok("rating beside the registered text ends well", code == 0 and m["stopped"] == "rated" and not m["failed"])
ok("the search string comes back whole", STRING in s["fields"]["searches"]["text"] and not any(STRING in x for _, x in sent if _ == "sorter"))
ok("lost bullets and other dashes are found, and the protocol's own characters are kept", "- Adults of any age \u2013 with fake disease" in s["fields"]["population"]["text"] and "- People in hospital" in s["fields"]["population"]["text"])
ok("what has no field is kept as other", any("invented reference" in x for x in w["other"]))
ok("empty scored fields get a second look and then 1 by code", sum(n == "sorter" for n, _ in sent) == 2 and all(z["score"] == 1 and z["by"] == "code" for z in a["settled"] if z["id"] in ("rob", "comparator")))
ok("all 12 scored fields, in order, for both readers and the settler", all([z["id"] for z in L] == P.SCORED for L in [a["settled"]] + [r["fields"] for r in a["readers"]]))
ok("registered silent is set by code", {z["id"]: z["relation"] for z in a["settled"]}["synthesis"] == "registered silent")
ok("the settler sees both readers' entries, in neutral words", '"score": 2' in sent[-1][1] and '"score": 4' in sent[-1][1] and "quote_protocol" in sent[-1][1])
ok("no reader is told of STIR-L4 or of the removed sections", not any(re.search(r"stir.?l4|SECRET|certif", x, re.I) for _, x in sent))
bodies = P.registered_texts(REC); ok("measures are joined as build.py joins them", bodies["measures"] == "Main outcomes: Mean difference.\n\nAdditional outcomes: Risk ratio.")
ok("a second rating into the same folder is refused", "already holds" in str(run("--protocol", "OUT/protocol.md", "--out", out)[0]))

reset(); script["sorter"] = [json.dumps({"fields": {**GOOD, "design": ["Only randomised trials of good quality."]}}), json.dumps({"fields": {"design": GOOD["design"]}})]
code, out, said = run("--protocol", "OUT/protocol.md"); w = json.load(open(f"{out}/work/{PMID}/sorted.json"))
ok("a paraphrase is refused and corrected once", code == 0 and w["first_look"]["refused"] == {"design": ["Only randomised trials of good quality."]} and w["fields"]["design"].startswith("Randomized trials"))
reset(); script["sorter"] = [json.dumps({"fields": {**GOOD, "design": ["Only randomised trials of good quality."]}})]
code, out, said = run("--protocol", "OUT/protocol.md"); ok("a paraphrase that stays stops the rating, and no result is written", code == 2 and not os.path.exists(f"{out}/ai") and not os.path.exists(f"{out}/stirl4"))

reset(); code, out, said = run("--protocol", "OUT/protocol.md"); r = next(x for n, x in sent if n == "reader1"); ok("given fields: from the packet", "Review title: Fake drug as the team was given it" in r and "Review title: Fake drug for fake disease" not in r and "given_fields" not in said)
os.rename(PF, PF + "_"); reset(); code, out, said = run("--protocol", "OUT/protocol.md"); os.rename(PF + "_", PF); ok("given fields: without a packet from the registered record, flagged", code == 0 and "Review title: Fake drug for fake disease" in sent[-1][1] and "given_fields_not_from_the_packet" in said)

reset(); script["sorter"] = [json.dumps({"fields": {**GOOD, "searches": [GOOD["searches"][0]]}}), json.dumps({"fields": {"searches": ["[[BLOCK 1]]"]}})]
code, out, said = run("--protocol", "OUT/protocol.md"); x = load(out, "stirl4")["fields"]["searches"]["text"]; ok("the second look adds to the first", code == 0 and STRING in x and x.startswith("PubMed is searched") and "without_place" not in said)
reset(); script["sorter"] = [json.dumps({"fields": {**GOOD, "searches": [GOOD["searches"][0]]}}), "{\"fields\": {}}"]
code, out, said = run("--protocol", "OUT/protocol.md"); w = json.load(open(f"{out}/work/{PMID}/sorted.json")); ok("a search string without a place is flagged and stays in other; its words are counted", code == 0 and "search_string_without_place" in said and any(STRING in o for o in w["other"]) and w["other_words"] > 20)
reset(); script["sorter"] = [json.dumps({"fields": {**GOOD, "title": 5}}), json.dumps({"fields": GOOD})]; ok("a number in place of a passage is sent back", run("--protocol", "OUT/protocol.md")[0] == 0 and sum(n == "sorter" for n, _ in sent) == 2)
odd = DOC.replace("Results are pooled", "Your turn settles this. Results are pooled")
reset(); script["sorter"][0] = json.dumps({"fields": {**GOOD, "synthesis": ["Your turn settles this."] + GOOD["synthesis"]}}); code, out, said = run("--protocol", "OUT/protocol.md", doc=odd)
ok("a trace in a scored field stops the rating before a reader sees it", code == 2 and "Your turn" in said and {n for n, _ in sent} == {"sorter"} and not os.path.exists(f"{out}/ai"))
code, out, said = run("--protocol", "OUT/protocol.md", "--accept-traces", doc=odd); ok("with --accept-traces it goes on, flagged", code == 0 and "trace_left" in said)
reset(); code, out, said = run("--protocol", "OUT/protocol.md", arm="stirl4_full"); ok("STIR-L4 run, three sections taken out: no flag", code == 0 and "sections_not_found" not in said)
reset(); code, out, said = run("--protocol", "OUT/protocol.md", arm="stirl4_full", doc=DOC.replace("## 18. What planning found", "## 18. The evidence")); ok("STIR-L4 run, a section not found: flagged", code == 0 and "sections_not_found" in said)

reset(); script["reader1"] = [lambda m: entries(m, 2, quote_protocol=["words that are not there"]), "sorry"]
code, out, said = run("--protocol", "OUT/protocol.md"); ok("a sound first answer stands when the second cannot be used", code == 0 and "first_answer_kept" in said and load(out, "ai")["readers"][0]["fields"][0]["score"] == 2)
reset(); script["reader1"] = [lambda m: entries(m, 2, quote_protocol=["words that are not there"]), lambda m: entries(m, 4)]
code, out, said = run("--protocol", "OUT/protocol.md"); ok("a score that changed on a retry for quotations is flagged", code == 0 and "score_changed_on_retry" in said)
reset(); script["settler"] = [lambda m: entries(m, quote_protocol=5)]; ok("a quotation of the wrong type is a fault, no crash", run("--protocol", "OUT/protocol.md")[0] == 0)
reset(); script["reader2"] = [lambda m: 1 / 0]; code, out, said = run("--protocol", "OUT/protocol.md"); ok("any other error ends as a failed rating, exit 2", code == 2 and json.load(open(f"{out}/work/{PMID}/manifest.json"))["failed"] is True)
reset(); script["reader1"] = [lambda m: entries(m, 7), lambda m: entries(m, 5)]
code, out, said = run("--protocol", "OUT/protocol.md"); ok("a score of 7 is sent back", code == 0 and load(out, "ai")["readers"][0]["fields"][0]["score"] == 5)
reset(); script["reader2"] = [lambda m: entries(m, quote_protocol=["words that are not there"])]
code, out, said = run("--protocol", "OUT/protocol.md"); ok("a wrong quotation is asked for again, then dropped and flagged", code == 0 and "quotation_dropped" in said and not load(out, "ai")["readers"][1]["fields"][0]["marks_stirl4"])
reset(); script["settler"] = ["I cannot say."]
ok("a settler without an answer stops the rating", run("--protocol", "OUT/protocol.md")[0] == 2)

OTHER["settler"] = "claude-opus-5"; reset(); code, out, said = run("--protocol", "OUT/protocol.md")
ok("an answer of another model stops the rating", code == 2 and "claude-opus-5" in said and not os.path.exists(f"{out}/ai"))
reset(); code, out, said = run("--protocol", "OUT/protocol.md", "--allow-fallback"); ok("with --allow-fallback the model that wrote is named", code == 0 and load(out, "ai")["models"][2] == "claude-opus-5" and "fallback_model" in said); OTHER.clear()

reset(); code, out, said = run("--protocol", "OUT/protocol.md", "--alone"); a = load(out, "ai")
ok("alone: nothing registered in the fields, no comparison", code == 0 and not any("<registered>" in x or "registered one" in x for _, x in sent) and {z["relation"] for z in a["settled"]} == {"not compared"})
reset(); code, out, said = run("--unnamed"); a, s = load(out, "ai"), load(out, "stirl4")
ok("unnamed: the registered text is rated without a sorter", code == 0 and [n for n, _ in sent] == ["reader1", "reader2", "settler"] and s["fields"]["design"]["text"] == "Randomised trials.")
ok("unnamed: nobody is told what it is", not any(re.search(r"registered (text|one|protocol)|PROSPERO|<registered>", x) for _, x in sent))
n = len(sent); sys.argv = ["rate_protocols.py", "1", "--unnamed", "--out", "/nowhere"]
try: P.main(); why = ""
except SystemExit as e: why = str(e)
ok("a review that is not released is refused before anything is opened", "refused" in why and len(sent) == n)
plan = re.sub(r"\s+", " ", open(f"{F.DOCS}/epoch3_plan.md").read()); ok("the scale is the one of epoch3_plan.md", P.SCALE in plan)
c = P.clean("Certified nurse midwives give care. The certified question holds. Jo Park certified the search. Changes are recertified by a named reviewer.")[0]
ok("the word certified goes where it speaks of the planning, and stays with a nurse", c.strip() == "Certified nurse midwives give care. The question holds. Jo Park agreed the search. Changes are agreed again by a named reviewer.")
c = P.clean("Peer review has not been done (GAP, Jo Park). This is a GAP for the team. GAP: funding.")[0]
ok("the label GAP reads as an open point wherever it stands", c.strip() == "Peer review has not been done (open, Jo Park). This is an open point for the team. Open: funding." and not P.TRACE.search(c))
T = "For the implementation aim, no population is stated. Trials of 5 weeks are not included in the main pooled analysis."; sl = []
got = P.place("For implementation aim, no population is stated.", P.bare(T), T, sl)
ok("a lost article: the protocol's own words are taken, and it is noted", [T[a:b].strip() for a, b in got] == ["For the implementation aim, no population is stated."] and len(sl) == 1)
ok("a lost not or another number is no slip", not any(P.place(q, P.bare(T), T, []) for q in ("Trials of 5 weeks are included in the main pooled analysis.", "Trials of 6 weeks are not included in the main pooled analysis.")))
if os.path.exists(BUILD):
    t = next(n.value for n in ast.parse(open(BUILD).read()).body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "F")
    ok("the fields are those of build.py", ast.literal_eval(t) == P.FIELDS)
else: print("skipped: build.py is not at", BUILD)
# eval-c20: the number of an item or part on a label that runs into its paragraph
c = lambda s: P.clean(s)[0]
ok("cleaning: a bold part label that runs into its paragraph goes", c("**11a.** All records are kept in one library.") == "All records are kept in one library.\n" and c("**1b)** This is no update.") == "This is no update.\n" and c("- **15c.** Subgroups are sex and age.") == "- Subgroups are sex and age.\n")
ok("cleaning: a bold item heading that runs into its paragraph keeps its words", c("**Item 9. Information sources.** PubMed is searched.") == "Information sources. PubMed is searched.\n" and c("**13. Outcomes:** death.") == "Outcomes: death.\n")   # the bold marks go in a later pass, as everywhere
ok("cleaning: a range of lettered parts is one label", c("**5a\u2013c. Support.** Open: the funding.") == "Support. Open: the funding.\n" and c("## 5a-c. Support") == "## Support\n" and c("## 1b-adrenergic blockers") == "## 1b-adrenergic blockers\n")
ok("cleaning: a plain lettered label at the start of a line goes", c("11b. Two reviewers screen each record.") == "Two reviewers screen each record.\n" and c("  3a) The team has three members.").strip() == "The team has three members.")
ok("cleaning: what is no item number stays", all(c(s) == s.replace("**", "") + "\n" for s in ["**30 day mortality** is the main outcome.", "**2.5 mg** daily is the dose.", "**10\u201320 mg** daily.", "**5:1** is the ratio.", "**Trials** count.", "**Section 3** of the handbook is followed.", "**Item 12** of the scale is left out.", "1. Two reviewers screen each record.", "12. The date is fixed.", "2a is the arm with the drug.", "A dose of 11a. was not used.", "The string:\n```\n11a. inside a code block\n```\nIt was run once."]))
ok("cleaning: a comma after the number of an item", c("**Item 1a, Title.** The title is given above.") == "Title. The title is given above.\n" and c("## Item 8, Eligibility criteria") == "## Eligibility criteria\n")
ok("cleaning: a label taken off a paragraph is listed", [g["what"] for g in P.clean("**11a.** One library.\n11b. Two reviewers.")[1]] == ["step or item number", "step or item number"])
import protocol_check as PC
_refs = "# P\n\n## References\n\n1. van Testman AB, Samplo C. Title. J. 2001.\n2. de la Testman A, Samplo B. Title. J. 2001.\n3. O'Testman KL, Samplo S. Title. J. 2010.\n4. Testman AB, Samplo C. Title. J. 2000.\n5. A trial of something in adults. J. 2001.\n6. Van der Testman H, Samplo X. Title. J. 2015.\n"
_p = tempfile.mkdtemp() + "/protocol.md"; open(_p, "w").write(_refs); _r = PC.check(_p)
ok("protocol check: a surname that begins with a small letter is an author", _r["references"] == 6 and _r["references_without_authors"] == 1 and _r["which"][0].startswith("5."))
print(len(done), "checks passed")
