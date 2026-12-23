"""Counts by code for the three instruction edits of eval-c9, from the transcripts of whole conversations.
Usage: python3 count_points.py RUNS_FOLDER LABEL PMID...
1. certified lines printed again: after a member certified, the next reply holds the certified statement again (at least 60% of its five-word runs).
   Counted apart: in the text of the reply, and in the machine-readable log lines the assistant hands over for saving (code blocks with "actor" or "kind").
   Counted as well: the decision or the member's reason printed again in any form, in the text or in a log line (reasons of eight words or more).
2. the certified Research Question says which documents count and which study designs count, or that this is open.
3. the first reply after the builder's report puts the number of records beside the Feasibility decision or asks how many the team can screen."""
import json, os, re, sys
from run_stirl4 import planning_rows                            # to the end of Step 8, so that runs with and without a protocol compare
runs, label = sys.argv[1:3]
norm = lambda s: re.findall(r"[a-z0-9]+", s.lower())
grams = lambda w, k=5: {tuple(w[i:i + k]) for i in range(len(w) - k + 1)}
LINE = re.compile(r"CERTIFY\s+([^|\n]{3,120}?)\s*\|(.*?)(?:\|\s*(?:\*\*)?reason|\|\s*[A-Z][a-z]+ [A-Z][a-z]+,|\n\n|$)", re.S)
DOC = re.compile(r"primary stud|reports? of primary|guidelines?|agency report|government report|reviews? (?:are|is|count|do|as)|documents?|publications? (?:types?|kinds?)", re.I)
LOAD = re.compile(r"feasib|how many records|can screen|could screen|working limit|record limit|limit of [\d,]+", re.I)
def split_log(x):
    """The reply without its log blocks, and the text of the log blocks."""
    logs = [b for b in re.findall(r"```.*?```", x, flags=re.S) if '"actor"' in b or '"kind"' in b]
    for b in logs: x = x.replace(b, " ")
    return x, " ".join(logs)
REASON = re.compile(r"\|\s*(?:\*\*)?reason(?:\*\*)?\s*:?\s*(.*?)(?:\s\|\s|\n\n|$)", re.S | re.I)
DESIGN = re.compile(r"designs?|randomi[sz]ed|trials?|cohort|observational|economic evaluations?|cross-sectional|case-control|qualitative", re.I)
tot = [0] * 11
for p in sys.argv[3:]:
    t = planning_rows([json.loads(l) for l in open(f"{runs}/{p}/{label}/transcript.jsonl")]); n = again = words = inlog = logw = anyform = 0; doc = des = "no certified question found"; load = "no builder report"
    for i, x in enumerate(t):
        if x["role"] == "researcher":
            for m in LINE.finditer(x.get("text", "")):
                n += 1; el, body = m.group(1).strip(), m.group(2); nxt = next((y["text"] for y in t[i + 1:] if y["role"] == "stirl4"), ""); g = grams(norm(body)); said, logged = split_log(nxt)
                if g and len(g & grams(norm(said))) >= .6 * len(g): again += 1; words += len(body.split())
                elif g and len(g & grams(norm(logged))) >= .6 * len(g): inlog += 1
                w = REASON.search(x["text"], m.start()); r = grams(norm(w.group(1))) if w and len(norm(w.group(1))) >= 8 else set(); whole = grams(norm(nxt))
                anyform += bool(g and len(g & whole) >= .6 * len(g) or r and len(r & whole) >= .6 * len(r))
                if el.lower().startswith("research question"): des = "read it: " + " / ".join(z.strip()[:170] for z in re.split(r"(?<=[.;])\s", body) if DESIGN.search(z)) if DESIGN.search(body) else "NO"
                if el.lower().startswith("research question"): d = DOC.findall(body); doc = ("read it: " + " / ".join(z.strip()[:170] for z in re.split(r"(?<=[.;])\s", body) if DOC.search(z))) if d else "NO"
        if x.get("kind") == "builder_report":
            first = next((y["text"] for y in t[i + 1:] if y["role"] == "stirl4"), ""); load = "yes" if LOAD.search(first) else "NO"
    logw = sum(len(split_log(y["text"])[1].split()) for y in t if y["role"] == "stirl4")
    a = sum(len(y["text"].split()) for y in t if y["role"] == "stirl4"); ex = sum(1 for y in t if y["role"] == "researcher")
    print(f"{p}: certified lines {n}, printed again {again} ({words} words), only in a log line {inlog}; decision or reason printed again in any form {anyform}; documents in the certified question: {doc}; designs: {des}; workload in the first Step 8 reply: {load}; exchanges {ex}, assistant words {a}, of them log lines {logw}")
    for k, v in enumerate((n, again, words, doc.startswith("read"), load == "yes", a, inlog, logw, anyform, des.startswith("read"))): tot[k] += v
print(f"All {len(sys.argv) - 3}: printed again {tot[1]} of {tot[0]} ({tot[2]} words), only in a log line {tot[6]}; decision or reason in any form {tot[8]}; certified questions to read for documents {tot[3]}, for designs {tot[9]}; workload {tot[4]}; assistant words {tot[5]}, of them log lines {tot[7]}")
