"""Build calibration version eval-c2 from eval-c1 by checked edits (evaluation branch only).

Applies to release/1.0/STIR-L4_prompt_v1.0.txt in place, which must be at eval-c1. Each edit must match exactly
once. The issues behind each edit are in eval/calibration/eval-c2.md. The edits are general: they contain no
term, condition or study from any review used in the evaluation.
Usage: python3 eval/calibration/build_eval_c2.py
"""
import hashlib, pathlib

P = pathlib.Path(__file__).resolve().parents[2] / "release/1.0/STIR-L4_prompt_v1.0.txt"
s = P.read_text()

def sub(old, new):
    global s
    assert s.count(old) == 1, f"expected exactly one match for: {old[:80]!r} (found {s.count(old)})"
    s = s.replace(old, new)

sub("(prompt version 1.0-eval-c1, December 2026; calibration version for an evaluation study, not a release)",
    "(prompt version 1.0-eval-c2, December 2026; calibration version for an evaluation study, not a release)")

# Issue 1: as many concept blocks as the protocol requires
sub("(a) Concepts: join the population or condition AND the intervention or exposure (or the index test, or the "
    "factor studied). Leave out of the string outcomes, settings, adverse-effect words, age or other population "
    "qualifiers and secondary aims, because abstracts often do not mention them; the team applies them at "
    "screening. Add one of them only if the team asks for it after seeing what it costs (d). ",
    "(a) Concepts: start from the population or condition AND the intervention or exposure (or the index test, or "
    "the factor studied). Add a further block when the eligibility criteria require it: an outcome block when the "
    "eligible outcome is specific and is usually named in abstracts (for example a named measurement), and a "
    "design block under (b). Leave to screening the outcomes that are broad or rarely named in abstracts, settings, "
    "adverse-effect words, age or other population qualifiers and secondary aims. Each block holds one concept "
    "only: never put the intervention, the comparator or the outcome inside the population block. When the "
    "comparison is between two interventions, put both in one intervention block. ")

sub("(b) Study design: add a design block only when the eligibility criteria restrict the design, and then use a "
    "validated filter found by a logged retrieval",
    "(b) Study design: add a design block whenever the eligibility criteria restrict the design (for example to "
    "randomized trials), and then use a validated filter found by a logged retrieval")

# Issues 2 to 4: precision, screening burden and logic checks
sub("For every block beyond the first two, show what it costs: the records it "
    "removes and any test-set records it loses. When a block loses test-set records, recommend the string without "
    "it. When a string returns many records, say so as a FACT and leave the trade-off to the team; never narrow it "
    "only to make it smaller.",
    "For every block beyond the first two, show what it costs: the records it "
    "removes and any test-set records it loses. When a block loses test-set records, recommend the string without "
    "it. "
    "(e) Precision: for each text word or heading in a block, check with a tool call how many records it adds to "
    "the string and whether it retrieves any test-set record. Drop, or replace with a more specific phrase, a term "
    "that adds many records and finds no test-set record, and mark it as your suggestion with its count. Prefer a "
    "specific phrase to a short truncated stem that matches unrelated words. "
    "(f) Screening burden: before the team certifies a string, report as FACTS the number of records it returns "
    "and the number of records per test-set record found, and ask the team how many records it can screen. If the "
    "team gives no limit and the string returns more than about 3,000 records, propose a tighter version that "
    "keeps every test-set record (by (e), a further required block, or the validated design filter) and show both. "
    "The team chooses. "
    "(g) Logic: before certifying, check that brackets balance, that each block holds one concept, and that the "
    "string the team certifies is the one you ran; report the check.")

P.write_text(s)
print(P, hashlib.sha256(s.encode()).hexdigest())
