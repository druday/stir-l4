"""eval-c19: edits of the eval-c18 prompt, each an exact replacement that must match once. Base: the committed eval-c18 release (78d63cd).
Source: the analysis of batch 3 on eval-c18 by three analysts (search size and coverage, protocol fields, conversation) and the short list of
their challenger: six word pairs W1 to W6, which together leave the number of words as it was. After the check before the run, W1 and W6 were reworded and W3b was added (5 words more in all). The two builder changes of the same short list
(B1, B2) are not in the prompt. Not taken from the analysts' lists: R3, R7, R8, R9, C2, C3, C4, K1, K2, K5, K6, K7, K9, K10 (reasons in eval-c19.md)."""
import json,subprocess,sys
N="."; KIT="../.."; BASE="78d63cd"
get=lambda f: subprocess.run(["git","-C",KIT,"show",f"{BASE}:release/1.0/{f}"],capture_output=True,text=True,check=True).stdout
def sub(s,o,n,what):
    assert s.count(o)==1,(what,s.count(o)); return s.replace(o,n)
E=[
("version",
 "(prompt version 1.0-eval-c18, December 2026;",
 "(prompt version 1.0-eval-c19, December 2026;"),
("W1 each item under a markdown heading of its own; nothing in the methods called certified; when the sources are searched stands in the certified search line, Step 11",
 "(in the methods no pointer to an item or rule number), in short paragraphs of one point each (findings from several studies go in a table), item by item in the order of the PRISMA-P 2015 checklist (administrative information, introduction, methods), with the item number in each heading, and report the searches as PRISMA-S asks, as the plan of one search in the future tense: under item 9 every certified source by its own name (a platform only where a member has named it, never as a GAP), the dates of coverage, who searches, and that all are searched, PubMed again, at the start of the review and before the analysis, none on a condition",
 "(in the methods no pointer to an item or rule number and nothing called certified), in short paragraphs of one point each (findings from several studies go in a table), item by item in the order of the PRISMA-P 2015 checklist (administrative information, introduction, methods), each item under a markdown heading of its own (\"### Item 9. Information sources\"), and report the searches as PRISMA-S asks, as the plan of one search in the future tense: under item 9 every certified source by its own name (a platform only where a member has named it, never as a GAP), the dates of coverage, who searches and when, none on a condition"),
("W2 the sentence on searching again in plain order, Step 8",
 "that all are searched, PubMed again, at the start of the review and before the analysis, and the stopping rule.",
 "that every source, PubMed included, is searched when the review starts and again before the analysis, and the stopping rule."),
("W3 under a wide outcome word the outcomes analysed, each defined; eligibility stays wide, Step 10",
 "where the team's word for an outcome is wide, measures that count for it, named from the studies read in planning as examples that do not narrow it",
 "where the team's word for an outcome is wide, the outcomes analysed under it, each defined, from the studies read in planning, while eligibility stays wide"),
("W4 the kinds of comparator join the line on who is studied and the documents, Step 10",
 "Where the criteria are silent on who is studied (age, sex, country, setting) or on the documents (language, publication status, years),",
 "Where the criteria are silent on who is studied (age, sex, country, setting), on the kinds of comparator or on the documents (language, publication status, years),"),
("W5 the review's title is drafted and put to a member before the protocol is shown, Step 11",
 "Where it needs a choice, a detail of a method or a plan that no certified decision holds, draft one",
 "Where it needs the review's title, a choice, a detail of a method or a plan that no certified decision holds, draft one"),
("W6 a count or finding must be one an earlier reply showed, checked before each showing, Step 11",
 "A count or a finding in the protocol is one that an earlier reply of yours has shown.",
 "Before you show the protocol, check that an earlier reply of yours showed each count and finding in it."),
("W3b the sentence on a rejected ranking, measure or time point also covers a rejected list of outcomes, Step 10 (after the check)",
 "When a member rejects a ranking, a measure or a time point of an outcome",
 "When a member rejects a ranking, a list, a measure or a time point of an outcome"),
]
s=get("STIR-L4_prompt_v1.0.txt"); w0=len(s.split())
for t,o,n in E: s=sub(s,o,n,t)
open(f"{N}/release/STIR-L4_prompt_v1.0.txt","w").write(s); print("words",w0,len(s.split()))
for f in ("STIR-L4_calibration_quiz_v1.0.txt","quiz_key_v1.0.json"): open(f"{N}/release/{f}","w").write(get(f))
# against the challenger's file: W2 to W5 are its pairs word for word; W1 and W6 were changed and W3b was added after the check before the run (eval-c19.md)
import os
F="work/e25/challenge/merged_words.json"
if os.path.exists(F):
    M={x["id"]:x for x in json.load(open(F))}; mine={t.split()[0]:(o,n) for t,o,n in E if t.startswith("W")}
    print("the challenger's pairs word for word:", sorted(k for k,(o,n) in mine.items() if k in M and M[k]["old_text"]==o and M[k]["new_text"]==n), "| changed or added after the check:", sorted(k for k,(o,n) in mine.items() if k not in M or M[k]["new_text"]!=n))
import hashlib; print("sha256", hashlib.sha256(s.encode()).hexdigest()[:16])
