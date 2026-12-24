"""eval-c16: edits of the eval-c15 prompt, each an exact replacement that must match once. Base: the committed eval-c15 release."""
import subprocess,sys
N="."; KIT="../.."; BASE="eb3560f"
get=lambda f: subprocess.run(["git","-C",KIT,"show",f"{BASE}:release/1.0/{f}"],capture_output=True,text=True,check=True).stdout
def sub(s,o,n,what):
    assert s.count(o)==1,(what,s.count(o)); return s.replace(o,n)
E=[("version","(prompt version 1.0-eval-c15, December 2026;","(prompt version 1.0-eval-c16, December 2026;"),
("N1 extraction","(11c) who collects the data, how many people independently, and how;",
 "(11c) who collects the data, how many people independently, how the form is piloted, and how missing data are sought from the authors;"),
("N2 additional outcomes","(13) the main outcomes and the additional outcomes, each defined (what is measured, how, and at which time points), and which come first;",
 "(13) the main outcomes and, under a label of their own, the additional outcomes (when the team holds none, the line reads \"Additional outcomes: none\", with the reason), each defined (what is measured, how, and at which time points), and which come first;"),
("N3 risk of bias","(14) the risk-of-bias tool for each eligible design, and how many people assess;",
 "(14) the risk-of-bias tool for each eligible design, how many people assess, and how their disagreements end;"),
("N4 effect measures","(15b) the effect measure for each kind of outcome, the model, and how heterogeneity is examined;",
 "(15b) for each aim and each kind of outcome, the effect measure with its confidence interval, the model, and how heterogeneity is examined;"),
("N5 subgroups","(15c) the subgroup and sensitivity analyses, or that none is planned and why;",
 "(15c) the subgroup analyses, each with its categories or cut-offs and with how a difference between subgroups is tested, and the sensitivity analyses, or that none is planned and why;"),
("N6 criteria","Check item 8 with it: where the eligibility criteria say nothing on language, publication status, years or setting, recommend a rule.",
 "Check item 8 with it: where the eligibility criteria say nothing on language, publication status, years or setting, recommend a rule. See also that each criterion says what is left out as well as what is admitted (for example which designs and which ages), and that each key term of the question has a working definition that a screener can apply; recommend what is missing."),
("N7 reason and source","A method that depends on what the studies will show is recommended as a rule that says when it applies, not left open.",
 "A method that depends on what the studies will show is recommended as a rule that says when it applies, not left open. The reason of a recommendation says why the choice fits this review (its question, its designs and its outcomes), so that a member can judge it; the source supports the reason and does not replace it. When no source can be retrieved or read, keep the recommendation with its reason and write \"no source retrieved\" where the source would stand: a choice is not withdrawn, and a number or a tool is not handed to a member to find, because its source is missing. When a member rejects a recommendation, recommend one other choice for that part, with its reason."),
("N8 plans","What a registry asks beyond these items and only the team knows (the planned start and end dates, conflicts of interest) is a GAP too.",
 "What a registry asks beyond these items and only the team knows (the planned start and end dates, conflicts of interest) is a GAP too. Work that the protocol plans and that nobody has done yet is not a GAP: write it as a plan that says who does it and at which stage of the review (for example the search of each other source with the certified strategy adapted to it, the peer review of the search, the piloting of the forms)."),
]
s=get("STIR-L4_prompt_v1.0.txt"); w0=len(s.split())
for t,o,n in E: s=sub(s,o,n,t)
open(f"{N}/release/STIR-L4_prompt_v1.0.txt","w").write(s); print("words",w0,len(s.split()))
for f in ("STIR-L4_calibration_quiz_v1.0.txt","quiz_key_v1.0.json"): open(f"{N}/release/{f}","w").write(get(f))
