"""eval-c20: edits of the eval-c19 prompt, each an exact replacement that must match once. Base: the committed eval-c19 release (d354620).
Source: the analysis of batch 4 on eval-c19 by three analysts (search size and coverage, protocol fields, conversation) and the short list of
their challenger. Taken: T1, F1, F4, H1, L1. H1 and L1 are the challenger's words. T1, F1 and F4 were changed after the check of the draft
by four independent checkers (eval-c20.md, "The check before the run"): T1 now asks for the count of each term only where the change brings a tenth
more records or more, says how another meaning is seen (a sample) and which form stands in the certification line; F1 says that the list is not
closed; F4 says that the members are found by retrieval. 109 words more in all. Not taken from the short list: C1, a cut of 21 words in a clause
that no run of the batch used (the saving is small and this batch could not show a harm of the cut). Not taken from the analysts' lists: S1 and V1 as written (merged into T1),
V2, V3 (merged into F1), V4, V5 and F7 (merged into H1), V6 as written (reduced to L1), F2, F3, F5, F6, V7, C2, B1 (reasons in eval-c20.md)."""
import json,subprocess,sys
N="."; KIT="../.."; BASE="d354620"
get=lambda f: subprocess.run(["git","-C",KIT,"show",f"{BASE}:release/1.0/{f}"],capture_output=True,text=True,check=True).stdout
def sub(s,o,n,what):
    assert s.count(o)==1,(what,s.count(o)); return s.replace(o,n)
E=[
("version",
 "(prompt version 1.0-eval-c19, December 2026;",
 "(prompt version 1.0-eval-c20, December 2026;"),
("T1 a term that a member asks back is shown with the records it adds beside the others; a term that brings them through another meaning of its word is tested in a narrower form, Step 8",
 "a change that a member asks for by name is still tested and shown.",
 "a change that a member asks for by name is still tested and shown and, where it brings a tenth more records or more, each term with the records it adds when the others are in; for a term that brings many of them through another meaning of its word, as a sample of them shows, test a heading or specific phrase in its place and recommend that form if the term is added, with that form in the certification line (the member may put the term back)."),
("F1 the kinds of comparator are named also where any comparator or none counts, Step 10",
 "on the kinds of comparator or on the documents",
 "on the kinds of comparator (also where any or none counts: those in the studies read, the list not closed) or on the documents"),
("F4 a key term that is a class is defined also by its usual members, Step 10",
 "how a screener recognises it in a record, within the team's words and no narrower",
 "how a screener recognises it in a record (a class also by its usual members, found by retrieval, the list not closed), within the team's words and no narrower"),
("H1 each lettered part of an item under a heading of its own, Step 11",
 "each item under a markdown heading of its own (\"### Item 9. Information sources\")",
 "each item or lettered part under a markdown heading of its own (\"### Item 11a. Data management\")"),
("L1 the certification line of the search holds the string in full, Step 8",
 "The certification line also holds the date bound of the string,",
 "The certification line holds the string in full as last tested, its date bound,"),
]
s=get("STIR-L4_prompt_v1.0.txt"); w0=len(s.split())
for t,o,n in E: s=sub(s,o,n,t)
open(f"{N}/release/STIR-L4_prompt_v1.0.txt","w").write(s); print("words",w0,len(s.split()))
for f in ("STIR-L4_calibration_quiz_v1.0.txt","quiz_key_v1.0.json"): open(f"{N}/release/{f}","w").write(get(f))
import os
F="work/e27/challenge/merged_words.json"
if os.path.exists(F):
    M={x["id"]:x for x in json.load(open(F))}; mine={t.split()[0]:(o,n) for t,o,n in E if t.split()[0] in M}
    print("the challenger's pairs word for word (the others were changed after the check):", sorted(k for k,(o,n) in mine.items() if M[k]["old_text"]==o and M[k]["new_text"]==n), "| not taken:", sorted(set(M)-set(mine)))
import hashlib; print("sha256", hashlib.sha256(s.encode()).hexdigest()[:16])
