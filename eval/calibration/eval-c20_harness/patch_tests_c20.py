"""eval-c20: checks for the two harness mends, added at the end of test_rate_protocols.py (invented texts only)."""
import sys
S = sys.argv[1]; f = f"{S}/test_rate_protocols.py"; t = open(f).read()
a = 'print(len(done), "checks passed")'
assert t.count(a) == 1
new = r'''# eval-c20: the number of an item or part on a label that runs into its paragraph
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
'''
open(f, "w").write(t.replace(a, new + a)); print("tests added")
