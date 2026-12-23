"""Counts by code for the three instruction edits of eval-c11, from transcripts. (count_points10.py counts those of eval-c10; both are run.)
Usage: python3 count_points11.py RUNS_FOLDER LABEL PMID...        or        python3 count_points11.py --files TRANSCRIPT...

1. Step 3: replies of the assistant; replies whose closing part ("Your turn", before any example) asks for the justification or the impact
   alone; whether one reply asks for the focus, the justification and the impact together. Plan maps: tables of the steps with their status
   (whole or shortened) and how many of them follow a certification; one-line views of the steps. The first reply of planning is left out
   unless it follows a certification (as in a replay). Words of all replies (the final plan included).
2. Step 6: in the first reply, the draft rules (numbered lines and numbered table rows between the heading of the rules and "Your turn") and
   those that hold the name of a member (rules written as list items that open in bold are counted too); later replies that print three or more numbered rules again.
3. The first reply after the builder's report: whether it puts a choice on Feasibility to a member as a question; whether it asks how many
   records the team can screen; of the five removed terms with the most records, those written with their field tag; whether a figure says
   which group of test records it is counted on.

A reader checks what code cannot judge: whether the role of the named member fits the rule, whether the question holds every choice and
names the right limit, whether a removed term is named without its field tag, whether the named group is the right one, and whether a
large removed term is another name, a member or a main heading of a concept at all (only those must be named)."""
import json, re, sys
from run_stirl4 import planning_rows                            # to the end of Step 8, so that runs with and without a protocol compare

if sys.argv[1] == "--files": files = [(f.split("/")[-2], f) for f in sys.argv[2:]]
else: files = [(p, f"{sys.argv[1]}/{p}/{sys.argv[2]}/transcript.jsonl") for p in sys.argv[3:]]

step = lambda s: (re.search(r"Step (\d+) of 12", s[:400]) or [0, "0"])[1]
turn = lambda s: s[s.rfind("Your turn"):] if "Your turn" in s else ""
ask = lambda s: re.split(r"\b(?:For example|Example)\b", turn(s))[0]          # the closing part without its example answers
MAP = re.compile(r"^\|\s*\**Step\**\s*\|[^\n]*Status", re.M); LINE = re.compile(r"^\W*Steps: \d", re.M)
JUST = re.compile(r"justif|why (?:does )?(?:this|it)(?: review)? matters?|matters? for patients", re.I); IMPACT = re.compile(r"impact", re.I)
RULE = re.compile(r"^\s*(?:\*\*)?\d+[.)]\s+[^\n]+", re.M); ROW = re.compile(r"^\|\s*\d+\s*\|[^\n]+", re.M)
BULLET = re.compile(r"^\s*[-*•]\s+\*\*[^\n]+", re.M)          # a rule written as a list item that opens in bold
HEAD = re.compile(r"^\s*(?:DRAFT|\*\*|#)[^\n]*\brules?\b[^\n]*$", re.M | re.I); MEMBER = re.compile(r"\b(?:Sam|Jo|Chris)\b")
CHOICE = re.compile(r"Feasibility[^\n?]{0,400}(?:stands?|reopen)[^\n?]{0,400}\?|(?:stands?|reopen)[^\n?]{0,400}Feasibility[^\n?]{0,300}\?"
                    r"|Feasibility[^\n]{0,200}\ba\)[^\n]{0,300}stands?[^\n]{0,600}reopen", re.I)
CAP = re.compile(r"how many records (?:can|could|will|would|are)|how many (?:can|could) (?:you|the team) screen", re.I)
GROUP = re.compile(r"\d+ (?:test records )?of (?:the |all )?\d+[^.\n;|]{0,90}(?:first[- ]group|second[- ]group|both groups|joined blocks|test set has)"
                   r"|counted on the \d+ [^.\n]{0,60}(?:first[- ]group|joined blocks)|\bon the (?:first|second) group of \d+ test records", re.I)
TERM = re.compile(r"((?:\"[^\"]+\"|[^\s;:()]+)\[[a-z:]+\]) \(concept \d+(?:, (\d+) records)?\)")


def alone(s):
    """The closing part asks for exactly one of justification and impact, and for nothing on the focus or a certification."""
    a = ask(s); return (bool(JUST.search(a)) != bool(IMPACT.search(a))) and not re.search(r"focus|certify", a, re.I)


def together(s):
    a = ask(s); return bool(re.search(r"focus", a, re.I) and JUST.search(a) and IMPACT.search(a))


def draft_rules(s):
    """Numbered lines, numbered table rows and list items that open in bold, between the heading of the rules and "Your turn"."""
    m = HEAD.search(s); seg = s[m.end():] if m else s
    seg = seg[:seg.rfind("Your turn")] if "Your turn" in seg else seg
    return RULE.findall(seg) + ROW.findall(seg) + BULLET.findall(seg)


def with_tag(term, prose):
    word, tag = term.split("[")[0].strip('"').rstrip("*"), term.split("[")[1]
    return bool(re.search(r"(?<![\w-])" + re.escape(word) + r"\*?\"?\s*\[" + re.escape(tag), prose, re.I))


T = {}
def add(**kw):
    for k, v in kw.items(): T[k] = T.get(k, 0) + v

for name, f in files:
    t = planning_rows([json.loads(l) for l in open(f)])
    A = [(i, x.get("text", "")) for i, x in enumerate(t) if x.get("role") == "stirl4" and x.get("phase") != "A"]
    certified = lambda i: i > 0 and t[i - 1].get("role") == "researcher" and bool(re.search(r"^\W*CERTIFY ", t[i - 1].get("text", ""), re.M))
    s3 = [s for _, s in A if step(s) == "3"]; n_alone = sum(alone(s) for s in s3); tog = any(together(s) for s in s3)
    maps = [(i, s) for n, (i, s) in enumerate(A) if MAP.search(s) and (n > 0 or certified(i))]; after = sum(certified(i) for i, _ in maps)
    six = [s for _, s in A if step(s) == "6"]; rules = draft_rules(six[0]) if six else []; member = sum(bool(MEMBER.search(r)) for r in rules)
    again = sum(1 for s in six[1:] if len(RULE.findall(re.sub(r"Your turn.*", "", s, flags=re.S))) >= 3 and re.search(r"draft rules?|rules? for (?:pilot )?screening", s, re.I))
    k = next((i for i, x in enumerate(t) if x.get("kind") == "builder_report" or x.get("role") == "builder"), None)
    first = next((s for i, s in A if k is not None and i > k), ""); prose = re.sub(r"```.*?```", " ", first, flags=re.S)
    rep = t[k]["text"] if k is not None else ""
    terms = [(a, int(c)) for l in re.findall(r"- Removed because[^\n]*", rep) for a, c in TERM.findall(l) if c and int(c) > 0]
    big = sorted(terms, key=lambda x: -x[1])[:5]; nbig = sum(with_tag(a, prose) for a, _ in big)
    words = sum(len(s.split()) for _, s in A)
    print(f"{name}: replies {len(A)}, words {words} | 1. Step 3 replies {len(s3)}, asking for the justification or impact alone {n_alone}, one reply asks focus, justification "
          f"and impact together {tog if s3 else 'no Step 3'}; plan maps as a table {len(maps)}, after a certification {after}; one-line views {sum(bool(LINE.search(s)) for _, s in A)}")
    print(f"     2. Step 6 replies {len(six)}; draft rules in the first {len(rules)}, holding a member's name {member}; later replies that print the rules again {again}")
    if k is not None:
        print(f"     3. first Step 8 reply ({len(first.split())} words): choice on Feasibility put as a question {bool(CHOICE.search(first))}; asks how many records the team can screen "
              f"{bool(CAP.search(first))}; of the {len(big)} largest removed terms, written with their field tag {nbig}; a figure names its group {bool(GROUP.search(prose))}")
    add(n=1, replies=len(A), words=words, s3=len(s3), has3=bool(s3), alone=n_alone, tog=bool(s3) and tog, maps=len(maps), after=after, six=len(six), rules=len(rules), member=member,
        again=again, s8=k is not None, choice=bool(CHOICE.search(first)), cap=bool(CAP.search(first)), nbig=nbig, big=len(big), group=bool(GROUP.search(prose)))

print(f"All {T['n']}: replies {T['replies']}, words {T['words']}, words per reply {T['words'] / max(T['replies'], 1):.0f} | 1. Step 3 replies {T['s3']}, asking for the justification or impact "
      f"alone {T['alone']}, conversations with one reply asking all three together {T['tog']} of {T['has3']}; plan maps as a table {T['maps']}, after a certification {T['after']}")
print(f"       2. Step 6 replies {T['six']}; draft rules {T['rules']}, holding a member's name {T['member']}; replies that print the rules again {T['again']}")
print(f"       3. of {T['s8']} first Step 8 replies: choice on Feasibility as a question {T['choice']}, asks how many records can be screened {T['cap']}, a figure names its group {T['group']}; "
      f"of the five largest removed terms, written with their field tag {T['nbig']} of {T['big']}")
