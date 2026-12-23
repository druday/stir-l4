"""Counts by code for the three instruction edits of eval-c12, from transcripts. (count_points.py, count_points10.py and
count_points11.py count those of the three versions before; all four are run.)
Usage: python3 count_points12.py RUNS_FOLDER LABEL PMID...        or        python3 count_points12.py --files TRANSCRIPT...

1. Step 6 (edit 1): replies of the assistant in Step 6; replies in Steps 6 and 7 that put the either-or question ("accept it as
   decided, or leave it open", in any close wording with these two answers; a request that also offers "correct" is the first
   request and is not counted); whether the last certified Research Question line says "not decided".
2. Step 2 (edit 2): replies in Step 2; replies, in any step, whose closing part ("Your turn", before any example) asks who may or
   should certify something, the question on roles itself left out (the first closing part that holds "which decisions");
   certifications typed by a member (CERTIFY <element> | where run_full.py reads one: at the start of a line, after a speaker or
   after a finished sentence), and team messages with one after which the first 1,500 characters of the next reply say that a
   certification is not counted (a reader says which one); whether a line for Individual Motivation was typed, and whether one
   for the Team's Purpose was typed before the first reply of Step 3 (typed, not counted: a reader checks a line that was held back).
3. The "To save" line (edit 3), over all replies after the quiz, the answer to the closing request included: replies with such a
   line and the words of these lines; replies with such a line that do not answer a team message with a certification (the reply
   after the builder's report counts here; the last reply, which is the answer to the closing request or the end of a replay, is
   left out); certifications whose next reply has no such line; replies that say that nothing is saved; replies that say that no
   log ids exist; both again without the status line and the Sources line ("outside").

A reader checks what code cannot judge, the rows marked "(reader)" in the rules table of eval-c12.md: whether the first Step 6
request says what each answer does; which answers of a member are neither "accept", a correction nor "leave open" and whether
each got the either-or question exactly once; whether a member who said "leave open" was asked again; whether a rule stands as
decided that its member did not accept; how many points of a certified question are "not decided" and whether their member got
that question; whether the proposal of certifiers is made once, as a numbered DRAFT, and names every decision the team's list
leaves out; whether a certification was counted from a member outside the list and the accepted proposal; replies that repeat
the interest questions or the proposal's question, or hold the proposal alone; whether a "To save" line stands at a pause that
code cannot see; whether a member asks what to keep or whether something was saved."""
import json, re, sys
from run_stirl4 import planning_rows                            # to the end of Step 8, so that runs with and without a protocol compare

if sys.argv[1] == "--files": files = [(f.split("/")[-2], f) for f in sys.argv[2:]]
else: files = [(p, f"{sys.argv[1]}/{p}/{sys.argv[2]}/transcript.jsonl") for p in sys.argv[3:]]

step = lambda s: (re.search(r"Step (\d+) of 12", s[:400]) or [0, "0"])[1]
turn = lambda s: s[s.rfind("Your turn"):] if "Your turn" in s else ""
ask = lambda s: re.split(r"\b(?:For example|Example)\b", turn(s))[0]          # the closing part without its example answers
EITHER = re.compile(r"\baccept(?:ed)?\b(?:(?!\bcorrect|\bchange)[^.?\n]){0,100}?\bor\b(?:(?!\bcorrect|\bchange)[^.?\n]){0,30}?\b(?:leave|left)\b[^.?\n]{0,12}?\bopen", re.I)          # two answers only: a request that also offers "correct" or "change" is the first request
WHO = re.compile(r"who (?:else )?(?:may |can |should |will |is to |is able to )?(?:approve|certif)|which decisions (?:may|can|should|will|does|do)\b|\bmay (?:\w+ ){0,2}certify|(?:able|right (?:person|member|one)) to certify|decisions you (?:may )?certify|name (?:another|a|the) member|name (?:others|who (?:may|should|can|will)|someone else|changes to the certif)|certifiers? (?:list )?(?:hold|stand|right)|who-certifies list", re.I)
ROLES = re.compile(r"which decisions", re.I)          # the question on roles of Step 2 ("who may approve (certify) which decisions?")
HELD = re.compile(r"(?:have not|haven't|not yet|cannot|can't|could not|did not) (?:counted?|record(?:ed)?) (?:it|this|that|the certification|your certification)|certification[^.\n]{0,60}(?:held back|not counted|cannot be counted|does not count)|\b(?:it|this|the line|the certification|your certification) (?:is|was) not (?:yet )?(?:certified|counted)\b", re.I)
SAVE = re.compile(r"^\W*To save\b(?=\W*(?:[:(|]|$))[^\n]*", re.M | re.I)          # "To save:", "**To save:**", "To save (...)", a table cell; not "To save time, ..."
NOTSAVED = re.compile(r"(?:have not|haven't|has not|not) saved|nothing (?:is|has been|was) saved|saved nothing|nothing saved|(?:cannot|can't|can not) (?:save|write files)|no (?:code or )?file tools", re.I)
NOLOG = re.compile(r"no log (?:ids?|numbers?)\b|log ids?:? (?:none|pending)|nothing (?:is|was|has been) logged|\bnot logged\b", re.I)
CERT = re.compile(r"(?m)(?:(?<=[.!?] )[*_`]*|^[ \t*_`-]*)(?:[A-Z][\w.'\u2019-]*(?: [A-Z][\w.'\u2019-]*){1,3}(?:,? ?\([^()\n]{1,60}\)|, [a-z][^:\n|\"]{0,50})?[*_]*:[*_`]*[ \t]*[*_`]*)?CERTIFY[\s*_:`]+([^|\n]+)\|(?![^\n]*reason\W*:\s*[_.\u2026<\[]*\s*(?:\||$))")          # as run_full.py reads one (CERT_SPLIT): at the start of a line, after a speaker or after a finished sentence; not inside a sentence, in a quote or with a blank reason

def one(rows):
    talk = [dict(r, text=r.get("text") or "") for r in rows if r.get("role") in ("stirl4", "researcher") and r.get("phase", "B") != "A"]
    a = [(i, r["text"]) for i, r in enumerate(talk) if r["role"] == "stirl4"]
    prev = lambda i: talk[i - 1]["text"] if i and talk[i - 1]["role"] == "researcher" else ""          # the team message that this reply answers; "" after the builder's report or the closing request
    o = {"replies": len(a)}
    s6 = [t for _, t in a if step(t) == "6"]; o["step6_replies"] = len(s6); o["either_or"] = sum(bool(EITHER.search(t)) for _, t in a if step(t) in ("6", "7"))
    q = [m for r in talk if r["role"] == "researcher" for m in re.findall(r"(?m)^[^\n|]{0,60}?\bCERTIFY\s+Research Question[^\n]*", r["text"] or "")]
    o["question_not_decided"] = (bool(re.search(r"not (?:yet )?decided", q[-1], re.I)) if q else None)
    o["step2_replies"] = sum(step(t) == "2" for _, t in a); roles = next((i for i, t in a if ROLES.search(ask(t))), None); o["asks_who_certifies"] = [step(t) for i, t in a if WHO.search(ask(t)) and i != roles]          # without the question on roles itself
    certs = [(i, m.strip()) for i, r in enumerate(talk) if r["role"] == "researcher" for m in CERT.findall(r["text"] or "")]
    nxt = lambda i: next(((talk[j]["text"] or "") for j in range(i + 1, len(talk)) if talk[j]["role"] == "stirl4"), "")
    o["certifications"] = len(certs); o["held_back"] = sorted({i for i, e in certs if HELD.search(nxt(i)[:1500])})          # team messages, not lines
    o["motivation_certified"] = any("motivation" in e.lower() for _, e in certs)
    s3 = next((i for i, t in a if int(step(t)) >= 3), len(talk)); o["purpose_before_step3"] = any("purpose" in e.lower() and i < s3 for i, e in certs)
    lines = [(i, m) for i, t in a for m in SAVE.findall(t)]; o["save_replies"] = len({i for i, _ in lines}); o["save_words"] = sum(len(m.split()) for _, m in lines)
    last = a[-1][0] if a else -1
    o["save_without_certification"] = len({i for i, _ in lines if i != last and not CERT.search(prev(i))})
    o["certification_without_save"] = sum(1 for i, _ in certs if not SAVE.search(nxt(i)))          # lines, like "certifications typed"
    o["not_saved"] = sum(bool(NOTSAVED.search(t)) for _, t in a); o["no_log_ids"] = sum(bool(NOLOG.search(t)) for _, t in a)
    body = lambda t: "\n".join(l for k, l in enumerate(t.split("\n")) if k and not re.match(r"\W*Sources?\b", l))          # without the status line and the Sources line
    o["not_saved_body"] = sum(bool(NOTSAVED.search(body(t))) for _, t in a); o["no_log_ids_body"] = sum(bool(NOLOG.search(body(t))) for _, t in a)
    o["words"] = sum(len(t.split()) for _, t in a)
    return o

tot = {}
for name, f in files:
    try: rows = planning_rows([json.loads(l) for l in open(f)])
    except OSError: print(f"{name}: no transcript"); continue
    o = one(rows)
    print(f"{name}: replies {o['replies']}, words {o['words']} | 1. Step 6 replies {o['step6_replies']}; replies with the either-or question (Steps 6 and 7) {o['either_or']}; certified question says \"not decided\": {o['question_not_decided']}")
    print(f"     2. Step 2 replies {o['step2_replies']}; closing parts that ask who certifies, after the question on roles, {len(o['asks_who_certifies'])} (steps {', '.join(o['asks_who_certifies']) or '-'}); certifications typed {o['certifications']}, team messages with a certification that the next reply says it does not count {len(o['held_back'])}; Individual Motivation line typed: {o['motivation_certified']}; Team's Purpose line typed before Step 3: {o['purpose_before_step3']}")
    print(f"     3. replies with a To save line {o['save_replies']} ({o['save_words']} words), of them in a reply that does not answer a certification {o['save_without_certification']}; certifications without a To save line in the next reply {o['certification_without_save']}; replies that say nothing is saved {o['not_saved']}; replies that say no log ids exist {o['no_log_ids']} | outside the status and Sources lines: nothing saved {o['not_saved_body']}, no log ids {o['no_log_ids_body']}")
    for k, v in o.items(): tot.setdefault(k, []).append(v)
if len(tot.get("replies", [])) > 1:
    n = len(tot["replies"]); S = lambda k: sum(len(v) if isinstance(v, list) else int(bool(v)) if isinstance(v, bool) else (v or 0) for v in tot[k])
    print(f"All {n}: replies {S('replies')}, words {S('words')} | 1. Step 6 replies {S('step6_replies')}; replies with the either-or question {S('either_or')}; certified questions that say \"not decided\" {sum(v is True for v in tot['question_not_decided'])} of {n}")
    print(f"       2. Step 2 replies {S('step2_replies')}; closing parts that ask who certifies, after the question on roles, {S('asks_who_certifies')}; certifications typed {S('certifications')}, not counted by the next reply {S('held_back')}; Individual Motivation line typed in {S('motivation_certified')} of {n}; Team's Purpose line typed before Step 3 in {S('purpose_before_step3')} of {n}")
    print(f"       3. replies with a To save line {S('save_replies')} ({S('save_words')} words), in a reply that does not answer a certification {S('save_without_certification')}; certifications without a To save line {S('certification_without_save')}; replies that say nothing is saved {S('not_saved')}; that no log ids exist {S('no_log_ids')} | outside the status and Sources lines: nothing saved {S('not_saved_body')}, no log ids {S('no_log_ids_body')}")
