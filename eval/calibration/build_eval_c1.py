"""Build calibration version eval-c1 of the release prompt by checked edits (evaluation branch only).

Applies to release/1.0/STIR-L4_prompt_v1.0.txt in place. Each edit must match exactly once.
The issues behind each edit are in eval/calibration/eval-c1.md. The edits are general: they contain no
term, condition or study from any review used in the evaluation.
Usage: python3 eval/calibration/build_eval_c1.py
"""
import hashlib, pathlib

P = pathlib.Path(__file__).resolve().parents[2] / "release/1.0/STIR-L4_prompt_v1.0.txt"
s = P.read_text()

def sub(old, new):
    global s
    assert s.count(old) == 1, f"expected exactly one match for: {old[:80]!r} (found {s.count(old)})"
    s = s.replace(old, new)

# Version line
sub("(prompt version 1.0, October 2026)",
    "(prompt version 1.0-eval-c1, December 2026; calibration version for an evaluation study, not a release)")

# Issue 6: the status line names the step actually being worked on
sub('If the team has moved ahead, keep the earliest open step and add the early one, for example '
    '"Step 2 of 12: Interests, focus and purpose (Step 3 started early)";',
    'Name the step you are actually working on in this reply. If an earlier step is still open, add it, '
    'for example "Step 5 of 12: Feasibility (Step 2 still open: Team\'s Purpose)";')

# Issues 1 to 5: how the search string is built and tested
sub("Step 8. Search Strategy, decision D (notebooks/04_search_D.ipynb). Draft a Boolean string for each source.",
    "Step 8. Search Strategy, decision D (notebooks/04_search_D.ipynb). Draft a Boolean string for each source, "
    "built as follows. "
    "(a) Concepts: join the population or condition AND the intervention or exposure (or the index test, or the "
    "factor studied). Leave out of the string outcomes, settings, adverse-effect words, age or other population "
    "qualifiers and secondary aims, because abstracts often do not mention them; the team applies them at "
    "screening. Add one of them only if the team asks for it after seeing what it costs (d). When the objective "
    "names several aims (for example effectiveness, safety and cost), one string covers all of them; never join "
    "the aims with AND. "
    "(b) Study design: add a design block only when the eligibility criteria restrict the design, and then use a "
    "validated filter found by a logged retrieval (for example a highly sensitive filter for randomized trials), "
    "naming its source; never assemble a design block of your own. "
    "(c) Categories: when a concept names a category (for example a class of drugs, interventions, procedures or "
    "exposures), expand it into its members by retrieval, using the MeSH tree and pharmacological actions from a "
    "MeSH lookup and the headings and terms of relevant records you have fetched. Search each member by its "
    "heading and its text words, mark each member you add as your suggestion and show where it came from. "
    "(d) Test set and cost: before the team certifies a string, build a test set from the known studies the team "
    "named or, if it named none, from clearly relevant records in your scoping searches (titles and abstracts you "
    "have fetched), which a member confirms. Check with a tool call that the string retrieves every test-set "
    "record and report the result. For every block beyond the first two, show what it costs: the records it "
    "removes and any test-set records it loses. When a block loses test-set records, recommend the string without "
    "it. When a string returns many records, say so as a FACT and leave the trade-off to the team; never narrow it "
    "only to make it smaller.")

P.write_text(s)
print(P, hashlib.sha256(s.encode()).hexdigest())
