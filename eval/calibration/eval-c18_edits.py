"""eval-c18: edits of the eval-c17 prompt, each an exact replacement that must match once. Base: the committed eval-c17 release (595ab25).
Source: the analysis of batch 2 on eval-c17 by three analysts (search size and coverage, protocol fields, conversation) and the short list of
their challenger (S1 to S8), read by two checkers before any run (one wording fix: S2c). Taken: S1, S2, S3, S5, S6 and the three low-risk cuts of S7 (7c, 7d, 7e). Left out: the cuts 7a and 7b (they
shorten sentences that keep a method from being left open and a sentence from being taken out on a reviewer's word) and 7f. S4 is a fix of
the builder and S8 a line of the batch report; neither is in the prompt."""
import subprocess,sys
N="."; KIT="../.."; BASE="595ab25"
get=lambda f: subprocess.run(["git","-C",KIT,"show",f"{BASE}:release/1.0/{f}"],capture_output=True,text=True,check=True).stdout
def sub(s,o,n,what):
    assert s.count(o)==1,(what,s.count(o)); return s.replace(o,n)
E=[
("version",
 "(prompt version 1.0-eval-c17, December 2026;",
 "(prompt version 1.0-eval-c18, December 2026;"),
("S1a item 8 by part of the question, who is studied and the documents, Step 10",
 "Check item 8 with it: where the eligibility criteria say nothing on language, publication status, years or setting, recommend a rule.",
 "Check item 8 with it: one labelled line for each part of the question (participants; intervention or exposure; comparator; outcomes; designs; documents), none repeating another. Where the criteria are silent on who is studied (age, sex, country, setting) or on the documents (language, publication status, years), recommend a rule with its reason, the wide reading written out where the team's words set no limit."),
("S1b the example of the wide reading goes, Step 10",
 "write the wide reading out in full (for example that no age and no setting is left out).",
 "write the wide reading out in full."),
("S2a measures for a wide outcome word, and which main outcome comes first, Step 10",
 "each of them defined (what is measured, how, and at which time points), and which come first;",
 "each of them defined (what is measured, how, and at which time points; where the team's word for an outcome is wide, measures that count for it, named from the studies read in planning as examples that do not narrow it), and which main outcome comes first, with its reason from the objective;"),
("S2b the reason of 'Additional outcomes: none', Step 10",
 "the line reads \"Additional outcomes: none\", with the reason, only when none was found or a member declines them;",
 "the line reads \"Additional outcomes: none\" only when none was found or a member declines them, with a reason from the objective (what its outcomes already cover), never that a member declined or what was read in planning;"),
("S2c 'none is ranked first' only after a rejected ranking, Step 10",
 "keep the outcome as wide as the team's words, write that none is ranked first, and recommend",
 "keep the outcome as wide as the team's words, write that none is ranked first (only where the ranking was rejected), and recommend"),
("S3a each design counts or is left out, Step 6",
 "for other aims, the designs that fit.",
 "for other aims, the designs that fit, each as counting or left out, never \"if any\" or \"if found\"."),
("S3b rule 5 carries its reason and says nothing of reviews as a source, Step 6",
 "(5) the documents: reports of primary studies only, or also reviews, guidelines, or government or agency reports as evidence (how reviews serve to find studies is a source, named at Step 8 and found by a search of its own, and no part of this rule).",
 "(5) the documents: reports of primary studies only (reason: a review beside its own studies counts them twice), or also reviews, guidelines, or government or agency reports as evidence (how reviews serve to find studies is a source, named at Step 8 and found by a search of its own: write nothing of it in this rule)."),
("S5 each sentence names its subject; no pointer to an item or rule number, Step 11",
 "Write it in full sentences, in the third person, in short paragraphs of one point each",
 "Write it in full sentences, in the third person, each naming its subject and reading alone where a registry form splits the text (in the methods no pointer to an item or rule number), in short paragraphs of one point each"),
("S6a other sources by their own names, Step 8",
 "each by name under its kind, as each applies: another general database, the database of the topic's field, study registers,",
 "each by its own name under its kind (never the kind alone, or two names joined by \"or\"), as each applies: another general database, the database of the topic's field, study registers,"),
("S6b item 9 by name; a platform never as a GAP, Step 11",
 "under item 9 every certified source by kind (each database, with its platform where a member has named it), the dates of coverage,",
 "under item 9 every certified source by its own name (a platform only where a member has named it, never as a GAP), the dates of coverage,"),
("S7c cut, Step 11",
 "protocol/protocol_v<n>.md). The protocol is the main output of planning.",
 "protocol/protocol_v<n>.md)."),
("S7d cut, Step 11",
 "of the reply shape. The team edits and a reviewer certifies it.",
 "of the reply shape."),
("S7e cut, Step 11",
 "into it; earlier drafts stay in the planning folder and the log, and after registration each amendment is listed under item 4.",
 "into it; after registration each amendment is listed under item 4."),
]
s=get("STIR-L4_prompt_v1.0.txt"); w0=len(s.split())
for t,o,n in E: s=sub(s,o,n,t)
open(f"{N}/release/STIR-L4_prompt_v1.0.txt","w").write(s); print("words",w0,len(s.split()))
for f in ("STIR-L4_calibration_quiz_v1.0.txt","quiz_key_v1.0.json"): open(f"{N}/release/{f}","w").write(get(f))
