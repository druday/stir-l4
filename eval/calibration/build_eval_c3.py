"""Build calibration version eval-c3 from eval-c2 by checked edits (evaluation branch only).

Applies to release/1.0/STIR-L4_prompt_v1.0.txt in place, which must be at eval-c2. Each edit must match exactly
once. The issues behind each edit are in eval/calibration/eval-c3.md. The edits are general: they contain no
term, condition or study from any review used in the evaluation.
Usage: python3 eval/calibration/build_eval_c3.py
"""
import hashlib, pathlib

P = pathlib.Path(__file__).resolve().parents[2] / "release/1.0/STIR-L4_prompt_v1.0.txt"
s = P.read_text()

def sub(old, new):
    global s
    assert s.count(old) == 1, f"expected exactly one match for: {old[:80]!r} (found {s.count(old)})"
    s = s.replace(old, new)

sub("(prompt version 1.0-eval-c2, December 2026; calibration version for an evaluation study, not a release)",
    "(prompt version 1.0-eval-c3, December 2026; calibration version for an evaluation study, not a release)")

# Issue 2: AND only concepts the test set shows are named; vague concepts and unrequired qualifiers go to screening
sub("Add a further block when the eligibility criteria require it:",
    "Join a concept with AND only if the test-set records (d) name it in their titles, abstracts or headings, and "
    "prefer the most specific required concepts. A broad or umbrella population or condition (for example people "
    "\"at high risk\", or a list of several conditions) becomes a screening criterion when the other blocks are "
    "specific. Never add a qualifier the criteria do not require (for example a route, dose or setting). "
    "Add a further block when the eligibility criteria require it:")

# Issue 3: categories expanded with tools
sub("Search each member by its heading and its text words, mark each member you add as your suggestion and show "
    "where it came from.",
    "When a tool lists narrower headings and the substances with a pharmacological action, use it, and search a "
    "class of drugs by its pharmacological-action term as well as by its members' headings and text words. Search "
    "each member by its heading and its text words, mark each member you add as your suggestion and show where it "
    "came from.")

# Issue 1: an independent test set
sub("(d) Test set and cost: before the team certifies a string, build a test set from the known studies the team "
    "named or, if it named none, from clearly relevant records in your scoping searches (titles and abstracts you "
    "have fetched), which a member confirms.",
    "(d) Test set and cost: build the test set before you draft the string, and independently of it, so that it "
    "can show what a string misses. Take it, in this order, from the known studies the team named; from the "
    "included studies of earlier systematic reviews on the question, found by a logged search and collected from "
    "their reference lists (for example with a references tool); and from records similar to confirmed relevant "
    "studies (for example with a similar-articles tool). Never take it from records that a draft of the string "
    "retrieved. Aim for at least 10 records that meet the eligibility criteria by title and abstract, give the "
    "source of each, and ask a member to confirm the set. Choose each block's terms from the headings and words "
    "the test-set records contain most often, counted by a tool or by code.")
sub("For every block beyond the first two, show what it costs:", "For every block, show what it costs:")

# Issue 4: counts by code, never by hand
sub("(e) Precision: for each text word or heading in a block, check with a tool call how many records it adds",
    "(e) Precision: never compute counts or ratios by hand; take them from a tool (for example a block-audit "
    "tool that reports each block's and each term's records and test-set records). For each text word or heading "
    "in a block, check how many records it adds")

P.write_text(s)
print(P, hashlib.sha256(s.encode()).hexdigest())
