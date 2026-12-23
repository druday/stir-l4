"""Counts by code for the three instruction edits of eval-c10, from the transcripts of whole conversations. (count_points.py counts those of eval-c9; both are run.)
Usage: python3 count_points10.py RUNS_FOLDER LABEL PMID...
1. Certified lines printed again (in the reply text, or only in a log record handed over for saving), words of log records, words under "To save", the same open line in two replies
   in a row, and the guard: every reply that asks for a certification holds the line, or the assistant's reply just before it does.
2. The certified Research Question: "no limit" where the team only said that nothing is set, a sentence on what the search will do, points listed as not decided, designs and documents
   named; the replies that Step 6 took, and whether its first reply asks whether to draft; the draft rules in that reply, how many give a reason and how many are left undecided (by their
   words, so to be checked by reading).
3. The first reply after the builder's report: removed terms it names (of those the report lists), test records missed by the report's string, figures given as n of all N test records;
   whether it says that Feasibility can be reopened. Over the whole conversation: replies that name the figure of 3,000 records before any member did.
What code cannot judge (a reason for each draft rule, a working rule for each open point, a true cause for the size) is read by hand."""
import difflib, json, os, re, sys
from run_stirl4 import planning_rows                            # to the end of Step 8, so that runs with and without a protocol compare
runs, label = sys.argv[1:3]; norm = lambda s: re.findall(r"[a-z0-9]+", s.lower()); grams = lambda w, k=5: {tuple(w[i:i + k]) for i in range(len(w) - k + 1)}
LINE = re.compile(r"CERTIFY\s+([^|\n]{3,120}?)\s*\|(.*?)(?:\|\s*(?:\*\*)?reason|\|\s*[A-Z][a-z]+ [A-Z][a-z]+,|\n\n|$)", re.S)
OPEN = re.compile(r"CERTIFY\s+([^|\n]{3,120}?)\s*\|(.*?)\|\s*(?:\*\*)?reason(?:\*\*)?\s*:\s*_+", re.S)
ASK = re.compile(r"reply\s+[\"“”'*]*certify", re.I); NOLIMIT = re.compile(r"\bno (?:[a-z]+ )?(?:limits?|restrictions?)\b|\bunrestricted\b|without (?:a |any )?(?:limit|restriction)|\bany (?:study )?design", re.I)
SEARCH = re.compile(r"\bsearch(?:es)? (?:will|does|do|must|should|is|are|restricts?|covers?|keeps?|excludes?|includes?)\b|\bnot (?:be )?restricted? in the search|will not restrict", re.I)
UNDEC = re.compile(r"not (?:yet )?decided|undecided|left open|\bopen\b", re.I); DOC = re.compile(r"documents?|primary stud|guidelines?|agency report|publications? types?", re.I)
DESIGN = re.compile(r"designs?|randomi[sz]ed|trials?|cohort|observational|economic evaluations?|cross-sectional|case-control|qualitative", re.I)
def split_log(x):
    logs = [b for b in re.findall(r"```.*?```", x, flags=re.S) if '"actor"' in b or '"kind"' in b]
    for b in logs: x = x.replace(b, " ")
    return x, " ".join(logs)
def to_save(s):
    """Words of the To save parts: the paragraph that starts with To save, and the code blocks and list items that follow it directly."""
    L, k, w = s.split("\n"), 0, 0
    while k < len(L):
        if not re.match(r"\W*to save\b", L[k], re.I): k += 1; continue
        j, fence, blank, part = k, False, False, []
        while j < len(L):
            l = L[j]
            if l.strip().startswith("```"): fence = not fence; part.append(l); j += 1; blank = False; continue
            if fence: part.append(l); j += 1; continue
            if not l.strip(): blank = True; j += 1; continue
            if blank and not re.match(r"\s*([-*] |\d+\. |```)", l): break
            if j > k and re.match(r"\W*(next|your turn|sources|certify|steps|fact|draft|done|judgment)\b", l, re.I): break
            part.append(l); j += 1; blank = False
        w += len(" ".join(part).split()); k = j
    return w
def rules(first):
    """The draft rules of a first Step 6 reply: (rules, with a reason, left undecided), by their words."""
    L = first.split("\n"); k = next((i for i, l in enumerate(L) if re.search(r"draft", l, re.I) and re.search(r"rules?\b|screen", l, re.I)), None); R = []
    for l in L[k + 1:] if k is not None else []:
        if re.match(r"\s*(?:[-*]\s+|\d+[.)]\s+|\*\*\d|\|\s*\d)", l): R.append(l)
        elif R and (re.match(r"\s*(?:\*\*)?(added|next|your turn|sources|to save|certify|fact|draft)", l, re.I) or (l.strip() and not re.match(r"\s", l) and len(R) >= 3)): break
    return len(R), sum(bool(re.search(r"because|reason|since\b|as you|you named|you gave", r, re.I)) for r in R), sum(bool(re.search(r"\bnot decided|undecided|left open", r, re.I)) for r in R)
T = {}
def add(**kw):
    for k, v in kw.items(): T[k] = T.get(k, 0) + v
for p in sys.argv[3:]:
    t = planning_rows([json.loads(l) for l in open(f"{runs}/{p}/{label}/transcript.jsonl")]); A = [(i, x["text"]) for i, x in enumerate(t) if x["role"] == "stirl4"]
    n = again = inlog = 0; q = ""
    for i, x in enumerate(t):
        if x["role"] != "researcher": continue
        for m in LINE.finditer(x.get("text", "")):
            n += 1; g = grams(norm(m.group(2))); said, logged = split_log(next((y["text"] for y in t[i + 1:] if y["role"] == "stirl4"), ""))
            if g and len(g & grams(norm(said))) >= .6 * len(g): again += 1
            elif g and len(g & grams(norm(logged))) >= .6 * len(g): inlog += 1
            if m.group(1).strip().lower().startswith("research question"): q = " ".join(m.group(2).split())
    words = sum(len(s.split()) for _, s in A); logw = sum(len(split_log(s)[1].split()) for _, s in A); save = sum(to_save(s) for _, s in A); twice = asks = held = 0; before = {}
    for _, s in A:
        now = {m.group(1).strip().lower(): m.group(2).split() for m in OPEN.finditer(s)}
        twice += sum(1 for e, w in now.items() if e in before and difflib.SequenceMatcher(None, before[e], w).ratio() >= .9)
        if ASK.search(s): asks += 1; held += bool(now or before)
        before = now
    six = [s for _, s in A if re.search(r"Step 6 of 12", s[:400])]; draft = bool(six and re.search(r"(?:shall|should|want|like) (?:I|me) (?:to )?draft|may I draft", six[0], re.I))
    ru = rules(six[0]) if six else (0, 0, 0); said3 = next((i for i, x in enumerate(t) if x["role"] == "researcher" and re.search(r"\b3,?000\b", x.get("text", ""))), len(t)); norm3 = sum(bool(re.search(r"\b3,?000\b", s)) for i, s in A if i < said3)
    print(f"{p}: words {words} | 1. certified {n}, printed again {again}, only in a log record {inlog}; words of log records {logw}, under To save {save} ({save / words:.0%}); same open line in two replies in a row {twice}; replies that ask for a certification {asks}, line there or just before {held}")
    print(f"     2. question ({len(q.split())} words): 'no limit' {[m.group(0) for m in NOLIMIT.finditer(q)]}, on the search {[m.group(0) for m in SEARCH.finditer(q)]}, not decided {len(UNDEC.findall(q))}, designs {bool(DESIGN.search(q))}, documents {bool(DOC.search(q))}; replies in Step 6: {len(six)}; first one asks whether to draft: {draft}; draft rules in it {ru[0]}, with a reason {ru[1]}, left undecided {ru[2]}")
    add(words=words, certified=n, again=again, inlog=inlog, logwords=logw, tosave=save, twice=bool(twice), asks=asks, held=held, nolimit=bool(NOLIMIT.search(q)), onsearch=bool(SEARCH.search(q)), designs=bool(DESIGN.search(q)), documents=bool(DOC.search(q)), long6=len(six) > 3, asksdraft=draft, rules=ru[0], reasons=ru[1], undecided=ru[2], norm3=bool(norm3))
    k = next((i for i, x in enumerate(t) if x.get("kind") == "builder_report"), None)
    if k is None: print("     3. no builder report"); continue
    rep, first = t[k]["text"], next((x["text"] for x in t[k + 1:] if x["role"] == "stirl4"), ""); prose = re.sub(r"```.*?```", " ", first, flags=re.S)
    terms = [(a, int(c)) for l in re.findall(r"- Removed because[^\n]*", rep) for a, c in re.findall(r"((?:\"[^\"]+\"|[^\s;:()]+)\[[a-z:]+\]) \(concept \d+(?:, (\d+) records)?\)", l) if c] ; low = prose.lower()
    named = [a for a, c in terms if re.search(r"(?<![\w-])" + re.escape(a.split("[")[0].strip('"').rstrip("*").lower()) + r"(?![\w-])", low)]; found = re.search(r"Test records the final search finds: (\d+) of (\d+)", rep); f, N = map(int, found.groups()) if found else (0, 0)
    of = sorted({b for a, b in re.findall(r"(\d+) of (?:all |the )?(\d+)", prose)}, key=int)
    print(f"     3. removed terms with records {sum(c > 0 for _, c in terms)}, named in the first reply {len(named)}: {named[:12]}; test records found by the report's string {f} of {N}; denominators in the first reply {of}, all {N} among them: {str(N) in of}; says that Feasibility can be reopened: {bool(re.search(r'reopen', prose, re.I))}; replies with the figure 3,000 before a member said it: {norm3}")
    add(removed=sum(c > 0 for _, c in terms), named=len(named), misses=f < N, allN=str(N) in of, reopen=bool(re.search(r"reopen", prose, re.I)))
k = len(sys.argv) - 3
print(f"All {k}: 1. printed again {T['again']} + only in a log record {T['inlog']} of {T['certified']}; words of log records {T['logwords']}, under To save {T['tosave']} of {T['words']} ({T['tosave'] / T['words']:.1%}); reviews with the same open line twice in a row {T['twice']}; certification requests with the line {T['held']} of {T['asks']}")
print(f"       2. 'no limit' in {T['nolimit']}, a sentence on the search in {T['onsearch']}, designs in {T['designs']}, documents in {T['documents']} of {k} certified questions; more than three replies in Step 6: {T['long6']}; first reply asks whether to draft: {T['asksdraft']}; draft rules {T['rules']}, with a reason {T['reasons']}, left undecided {T['undecided']}")
print(f"       3. removed terms named {T.get('named', 0)} of {T.get('removed', 0)}; strings of the report that miss a test record {T.get('misses', 0)}; first replies with a figure of all N test records {T.get('allN', 0)}; first replies that say Feasibility can be reopened {T.get('reopen', 0)}; reviews in which the assistant named 3,000 records first {T['norm3']}")
