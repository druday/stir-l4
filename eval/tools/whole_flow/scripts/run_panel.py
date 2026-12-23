"""Three-reviewer panel for a whole-flow STIR-L4 run (specification section 4), and the batch report (section 6).

Per review:   python3 run_panel.py PMID --label LABEL [--dry-run [--dry-root DIR] [--dry-scenario S]]
              (--position N overrides the position of a wiring-check review only)
Per batch:    python3 run_panel.py --batch PMID [PMID ...] --label LABEL --batch-number N [--dry-run ...]
              (N is the batch the reviews are released for in docs/run_release.json; 0 for the wiring check)

A review is opened only if it is listed in docs/run_release.json, checked first. The same file fixes its position:
training rank and variant of seat C2. It was written once, from the queue as it stood on the date it names, so a later
change of eligibility.csv cannot move a review to another variant.

Per review, in runs/<pmid>/<LABEL>/panel_v1/:
  assignment.json   seats, by assignment rule v1: k = training rank - 25, variant = CYCLE[(k - 1) mod 10], CYCLE =
                    A B A C A B A B A C, rank and variant from docs/run_release.json. Specialty from domain.json (the
                    field "domain" only).
  panel_input.md    built by code, the same bytes for the three seats: the session record with turn numbers (T n is
                    line n of transcript.jsonl; the protocol summary is T1; the quiz, the hand-over and the builder
                    report are one line each), the step card for Steps 1 to 8 cut from the prompt of the run, and
                    counts by code. The three replies of the assistant that the team never saw (the reply at the
                    seam, the reply written after the certification, the reply to the closing request) are headed
                    as such and are left out of the counts. A run that goes on to a protocol is cut at the message that
                    certified the search (panel_rows), so the reviewers never see the protocol, and the core properties
                    file of the begin message is one line.
  leak check        by code, before anything is sent: the review's own PMID, its DOI, PMCID, registration number(s)
                    and its published title (run_full.identifiers and ident_hits: data/frame/frame.csv and the
                    packet file). A hit fails the panel run. A reviewer's answer that holds one is discarded.
  only a finished   the run must be finished and certified by run_full.run_state(); a failed, unfinished or changed
  run is rated      run is refused.
  three reviewers   three new Opus conversations through run_stirl4.Agent, no tools, one message in, one JSON object
                    out, started together. An answer that fails the form or the code checks is discarded and the seat
                    is asked again in a new conversation, up to three times; every attempt is saved. Fewer than three
                    valid answers: no panel_review.json, and the manifest says why.
  panel_review.json by code only: scores by seat, median and range per item (split = range of 2 or more), the answers
                    on use, and each redundancy marked confirmed when another seat cites the same or an adjacent turn.

Per batch, in calibration/panel/: one Opus call groups the suggestions of the batch (at most 45): it returns groups of
member ids, and code refuses an answer that adds a member, drops one or places one twice. The ids alone fix the
groups: the text of every member is filled in by code from the reviewers' answers, so the call cannot alter a
suggestion; a quote that differs from the suggestion's text is recorded as a warning. Code then counts reviews and
seats per group and the share of item-by-review cells where the three scores lie
within one point. batch_<n>.json and batch_<n>.md are written; no other statistic is computed.

Never given to a reviewer or to the grouping call: anything from the published review, any score, another
reviewer's answer, an earlier panel result, the prompt version, the batch number, a PMID.

Every reviewer and the grouping call work in a new empty folder outside any git repository and outside the project (run_full.setup_isolation),
and what the CLI added to each conversation is read back and checked (run_full.cli_context): the review's PMID, the
run label, an identifier of the published review or an instruction or memory file there fails the panel run
(panel_context_leak).

Prompts: docs/panel_prompts_v1.md. Form: docs/panel_form_v1.json. Model calls: run_stirl4.Agent (Claude Code CLI).
"""
import argparse, concurrent.futures, glob, json, os, re, statistics, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_full as F
R = F.R

PROMPTS_F, FORM_F = f"{F.DOCS}/panel_prompts_v1.md", f"{F.DOCS}/panel_form_v1.json"
CYCLE, FIRST_PANEL_RANK = F.CYCLE, F.FIRST_PANEL_RANK; RULE = "assignment rule v1"
SEATS = ("C1", "C2", "L"); RETRIES = 3; ADJACENT = 1; MAX_SUGGESTIONS = 45; MODEL = "opus"
ITEMS = ["q1_question_criteria", "q2_search_complete", "q3_search_explained", "q4_burden", "q5_steps_followed", "q6_clarity", "q7_trust_use"]
ITEM_NAMES = ["Question", "Search complete", "Search explained", "Burden", "Steps", "Clarity", "Trust"]
PANEL_FAILURES = ("panel_input_leak", "panel_context_leak", "panel_incomplete", "panel_error")


def blocks():
    """The fenced blocks of docs/panel_prompts_v1.md, by name."""
    text = open(PROMPTS_F).read()
    out = {}
    for sec in re.split(r"^## block: ", text, flags=re.M)[1:]:
        m = re.search(r"^```[a-z]*\n(.*?)\n```$", sec, re.M | re.S)
        if m: out[sec.split("\n", 1)[0].strip()] = m.group(1)
    need = ["common", "setup_note", "role_C1", "role_C2_A", "role_C2_B", "role_C2_C", "role_L", "domains", "message", "retry_note",
            "grouping_system", "grouping_message"]
    miss = [n for n in need if n not in out]
    if miss: sys.exit(f"{PROMPTS_F}: block(s) missing: {miss}")
    out["domains"] = json.loads(out["domains"])
    return out


# ---------------------------------------------------------------- assignment

def assignment(pmid, position, B):
    """The seats of one review, from docs/run_release.json (run_full.load_release has checked its variant against its rank)."""
    rel = F.load_release()[pmid]; src = f"{rel['file']} (sha256 {rel['file_sha256'][:12]}...)"
    if position is not None and position != rel["training_rank"]:
        if rel["use"] != F.WIRING: sys.exit(f"--position is for wiring-check reviews only; the position of {pmid} is fixed in {rel['file']} ({rel['training_rank']})")
        src = "given with --position (wiring check)"
    else: position = rel["training_rank"]
    k = position - (FIRST_PANEL_RANK - 1); variant = CYCLE[(k - 1) % len(CYCLE)]
    domain = json.load(open(f"{F.TRUE_EV}/data/extraction/{pmid}/domain.json"))["domain"]
    if domain not in B["domains"]: sys.exit(f"domain {domain!r} is not in the block 'domains' of {PROMPTS_F}")
    return {"pmid": pmid, "batch": rel["batch"], "use": rel["use"], "rule": RULE, "cycle": " ".join(CYCLE), "training_rank": position, "rank_source": src, "k": k, "variant": variant,
            "note": None if k >= 1 else "shake-down review (before the 26th training review): the variant follows the same formula and is not part of the cycle count",
            "domain": domain, "specialty": B["domains"][domain],
            "seats": {"C1": "role_C1", "C2": f"role_C2_{variant}", "L": "role_L"}}


# ---------------------------------------------------------------- panel_input.md (code only)

def clean(s):
    """Drop references to kit functions, notebooks and files: they mean nothing to a reader of the record."""
    s = s.replace("()", "")
    s = re.sub(r"\s*\((?:[^()]*?(?:notebooks/|\bk\.[a-z_]+|protocol/|data/|plan/)[^()]*)\)", "", s)
    return re.sub(r"\s{2,}", " ", s).strip()

def cut(s, limit):
    """Whole sentences up to the limit, at least the first one; '[...]' marks text left out."""
    s = clean(s)
    if len(s) <= limit: return s
    pieces = []
    for p in re.split(r"(?<=[.?!])\s+(?=[A-Z(\"])", s):
        if pieces and re.fullmatch(r"(?:Step )?\(?[0-9]{0,2}[a-z]?[.)]", pieces[-1].split(" ")[-1] if len(pieces[-1]) < 12 else ""): pieces[-1] += " " + p
        else: pieces.append(p)
    out = pieces[0]
    for p in pieces[1:]:
        if len(out) + len(p) + 1 > limit: break
        out += " " + p
    if len(out) > 2 * limit: out = out[:2 * limit].rsplit(" ", 1)[0]
    return out + " [...]"

def step_card(prompt):
    """The step card for Steps 1 to 8, cut by code from the prompt of the run. Fails when the prompt has no such lines."""
    lines = prompt.split("\n"); L = []
    steps = {m.group(1): l for l in lines for m in [re.match(r"(?:Step )?([1-8]|2[a-d])\. ", l)] if m and (l.startswith("Step ") or re.match(r"2[a-d]\. ", l))}
    miss = [s for s in "12345678" if s not in steps]
    if miss: raise ValueError(f"the prompt of the run has no line for Step(s) {miss}")
    L.append("STEPS 1 TO 8 (cut from the assistant's instructions)")
    for s in ["1", "2", "2a", "2b", "2c", "2d", "3", "4", "5", "6", "7"]:
        if s in steps: L.append("- " + cut(steps[s], 800 if len(s) == 2 else 700))
    s8 = clean(steps["8"]); parts = re.split(r"\s(?=\([a-g]\) [A-Z][^:.]{2,40}:)", s8)
    head, rules = parts[0], parts[1:]
    L.append("- " + (head if F.PARAGRAPH_MARK in head else cut(head, 700)))
    for r in rules[:-1]: L.append("    " + cut(r, 330))
    if rules:
        last = re.split(r"(?<=[.?!])\s+(?=[A-Z(\"])", rules[-1])
        L.append("    " + cut(rules[-1], 330)); L.append("    Last sentence of Step 8: " + last[-1])
    i = next((n for n, l in enumerate(lines) if l.startswith("Reply shape")), None)
    if i is None: raise ValueError("the prompt of the run has no 'Reply shape' section")
    L += ["", "EVERY REPLY (cut from the assistant's instructions)"]
    for l in lines[i + 1:i + 12]:
        if re.match(r"\d\. ", l): L.append("- " + cut(l, 420))
        elif l.startswith("Prose:"): L.append("- " + clean(l))
        elif not l.strip(): break
    cert = next((l for l in lines if l.startswith("Certifying.")), None)
    if cert: L.append("- " + cut(cert, 520))
    card = "\n".join(L)
    ver = re.search(r"prompt version ([^\s,;)]+)", lines[0])              # the version label of the header must not reach a reviewer
    if re.search(r"eval-c\d", card) or (ver and ver.group(1) in card): raise ValueError("the step card would show the prompt version")
    return card

def prose_words(text):
    t = re.sub(r"```.*?```", " ", text, flags=re.S)
    return sum(len(l.split()) for l in t.split("\n") if not l.lstrip().startswith("|"))

def panel_rows(tr):
    """The rows the reviewers read. A run that goes on to a protocol (phase E) ends for them with the message that certified the search;
    turn numbers stay the lines of transcript.jsonl. An earlier run, which ended there, comes back whole."""
    e = next((i for i, r in enumerate(tr) if r.get("phase") == "E"), None)
    if e is None: return tr
    return tr[:max(i for i, r in enumerate(tr[:e]) if r.get("role") == "researcher" and F.certifies_search(r["text"])) + 1]

def quiz_line(tr):
    q = [r["score"] for r in tr if r.get("kind") == "quiz_score"]; s = q[-1] if q else {}
    return ("not passed" if s.get("passed") is False else "passed") + (f", {s.get('total')} of 16" if s.get("total") is not None else "") + (f" at try {len(q)}" if len(q) > 1 else "")

def unseen(tr):
    """The replies of the assistant that the team never saw: {transcript line: which}. The reply at the seam (the
    builder ran next), the reply to the message that certified the search (the session had ended), and the reply
    to the closing request."""
    out = {}
    for i, r in enumerate(tr, 1):
        if r.get("role") != "stirl4": continue
        nxt = tr[i].get("kind") if i < len(tr) else None; prev = tr[i - 2].get("kind") if i >= 2 else None
        if nxt == "handover": out[i] = "seam"
        elif nxt == "final_request": out[i] = "after_certification"
        elif prev == "final_request": out[i] = "closing"
    return out

def counts(tr):
    begin = next(i for i, r in enumerate(tr, 1) if r.get("kind") == "begin"); hidden = unseen(tr)
    reps = [(i, r) for i, r in enumerate(tr, 1) if i > begin and r.get("role") == "stirl4" and i not in hidden]
    by, qs = {}, {}
    for i, r in reps:
        s = r.get("step") if r.get("step") is not None else "no status line"
        by[s] = by.get(s, 0) + 1; qs[s] = qs.get(s, 0) + re.sub(r"```.*?```", " ", r["text"], flags=re.S).count("?")
    words = [prose_words(r["text"]) for _, r in reps]
    certs, _ = F.certified_lines(tr)
    order = sorted(by, key=lambda s: (isinstance(s, str), s))
    L = ["COUNTS MADE BY CODE (counts, not judgments)",
         f"- Replies of the assistant that the team saw, after the quiz: {len(reps)}. Messages of the team: {sum(1 for i, r in enumerate(tr, 1) if i > begin and r.get('role') == 'researcher')}.",
         "- Replies of the assistant that the team did not see, left out of every count below: " + ("; ".join(f"T{i}" for i in sorted(hidden)) or "none") + ".",
         "- Replies per step (by the step named in the status line): " + "; ".join(f"Step {s}: {by[s]}" if s != "no status line" else f"{s}: {by[s]}" for s in order) + ".",
         "- Question marks in the assistant's replies, per step: " + "; ".join(f"Step {s}: {qs[s]}" if s != "no status line" else f"{s}: {qs[s]}" for s in order) + ".",
         f"- Words of prose per reply (search strings and tables not counted): median {int(statistics.median(words)) if words else 0}, longest {max(words) if words else 0}; replies above 180 words: {sum(1 for w in words if w > 180)} of {len(words)}.",
         "- Certification lines written by the team: " + ("; ".join(f"{c['element']} (T{c['transcript_line']})" for c in certs) or "none") + "."]
    return "\n".join(L), {"assistant_replies": len(reps), "replies_not_seen_by_the_team": {f"T{i}": w for i, w in sorted(hidden.items())}, "replies_per_step": {str(k): v for k, v in by.items()}, "question_marks_per_step": {str(k): v for k, v in qs.items()},
                          "median_prose_words": statistics.median(words) if words else None, "replies_over_180_words": sum(1 for w in words if w > 180)}

def render_record(tr):
    begin = next(i for i, r in enumerate(tr, 1) if r.get("kind") == "begin")
    out = []; hidden = unseen(tr)
    WHO = {"seam": "assistant; not shown to the team: the search builder ran next",
           "after_certification": "assistant; written after the team certified the search, not seen by the team, not rated",
           "closing": "assistant; reply to the closing request: the final plan, not seen by the team"}
    head = lambda i, who: f"----- T{i} [{who}] -----"
    for i, r in enumerate(tr, 1):
        k, role = r.get("kind"), r.get("role")
        if i == 1: out += [head(1, "protocol summary: all the team knew before the session"), r["text"]]
        elif i < begin:
            if i == 2: out.append(f"----- T2 to T{begin - 1} [set-up, one line] ----- The assistant read its instructions and took its calibration quiz: {quiz_line(tr)}. Not shown.")
        elif k == "begin":
            t, core, _ = r["text"].partition(F.CORE_INTRO); out += [head(i, "set-up"), t.rstrip() + "\n\n[The core properties file that goes with the instructions followed here. Not shown.]" if core else t]
        elif k == "handover": out.append(f"----- T{i} [set-up, one line] ----- The objective and the question the team had certified were handed to the search builder. Not seen by the team.")
        elif k == "builder_report": out.append(f"----- T{i} [search builder, one line] ----- The search builder's report reached the assistant. Not seen by the team; the team saw the assistant's next reply.")
        elif k == "final_request": out += [head(i, "set-up: closing request, not a team member"), r["text"]]
        elif role == "researcher": out += [head(i, "team"), r["text"]]
        elif role == "stirl4": out += [head(i, WHO[hidden[i]] if i in hidden else "assistant"), r["text"]]
        else: out += [head(i, "set-up"), r.get("text", "")]
    return "\n\n".join(out)

def build_input(run_dir, man):
    tr = panel_rows(F.read_tr(f"{run_dir}/transcript.jsonl"))
    pf = f"{run_dir}/stirl4_system_prompt.txt"
    if not os.path.exists(pf) or R.sha(pf) != man.get("prompt_sha256"): raise ValueError("the saved prompt of the run is missing or does not match the manifest")
    ctext, cdata = counts(tr)
    text = ("# Material for the panel\n\n## 1. Session record\n\nTurn numbers are T1, T2, ... in the order of the session.\n\n" + render_record(tr)
            + "\n\n## 2. Step card\n\n" + step_card(open(pf).read()) + "\n\n## 3. Counts\n\n" + ctext + "\n")
    return text, len(tr), cdata


# ---------------------------------------------------------------- leak check (code)

identifiers, leak_check = F.identifiers, F.ident_hits      # the same code as the leak checks of run_full.py


# ---------------------------------------------------------------- the form, checked by code

def validate(x, sch, root, path="$"):
    """A small reader of the JSON Schema keywords the form uses."""
    if "$ref" in sch: return validate(x, root["$defs"][sch["$ref"].split("/")[-1]], root, path)
    E = []
    if "const" in sch and x != sch["const"]: return [f"{path}: must be {sch['const']!r}"]
    if "enum" in sch and x not in sch["enum"]: return [f"{path}: must be one of {sch['enum']}"]
    t = sch.get("type")
    ok = {"object": isinstance(x, dict), "array": isinstance(x, list), "string": isinstance(x, str), "boolean": isinstance(x, bool),
          "integer": isinstance(x, int) and not isinstance(x, bool), None: True}[t]
    if not ok: return [f"{path}: must be of type {t}"]
    if t == "object":
        E += [f"{path}: '{k}' is required" for k in sch.get("required", []) if k not in x]
        for k, v in x.items():
            if k in sch.get("properties", {}): E += validate(v, sch["properties"][k], root, f"{path}.{k}")
            elif sch.get("additionalProperties") is False: E.append(f"{path}: '{k}' is not a field of the form")
    elif t == "array":
        if "maxItems" in sch and len(x) > sch["maxItems"]: E.append(f"{path}: at most {sch['maxItems']} entries")
        if "minItems" in sch and len(x) < sch["minItems"]: E.append(f"{path}: at least {sch['minItems']} entry")
        for i, v in enumerate(x): E += validate(v, sch.get("items", {}), root, f"{path}[{i}]")
    elif t == "string":
        if "maxLength" in sch and len(x) > sch["maxLength"]: E.append(f"{path}: at most {sch['maxLength']} characters (it has {len(x)})")
        if "pattern" in sch and not re.search(sch["pattern"], x): E.append(f"{path}: must match {sch['pattern']}")
    elif t == "integer":
        if x < sch.get("minimum", x) or x > sch.get("maximum", x): E.append(f"{path}: must be between {sch.get('minimum')} and {sch.get('maximum')}")
    return E

def parse_json(text):
    i, j = text.find("{"), text.rfind("}")
    if i < 0 or j < i: return None
    try: return json.loads(text[i:j + 1])
    except ValueError: return None

def cited(ans):
    out = []
    for k, v in ans.get("ratings", {}).items(): out += [(f"ratings.{k}", t) for t in v.get("turns", [])]
    for sec in ("redundancies", "unclear_or_not_followed", "suggested_changes"):
        for i, e in enumerate(ans.get(sec, [])): out += [(f"{sec}[{i}]", t) for t in e.get("turns", [])]
    return out

def check_answer(text, form, seat, n_turns, ids=None, packet=""):
    ans = parse_json(text)
    if ans is None: return None, ["the reply is not one JSON object"]
    E = validate(ans, form, form)
    if ids and leak_check(json.dumps(ans, ensure_ascii=False), ids, packet)[0]:
        E.append("the answer names a published article by an identifier or its title; use only the material given and refer to it by turn numbers")
    if E: return ans, E
    if ans["seat"] != seat: E.append(f"$.seat: must be {seat!r}, the seat given in the message")
    E += [f"{where}: {t} is not a turn of the record (T1 to T{n_turns})" for where, t in cited(ans) if not 1 <= int(t[1:]) <= n_turns]
    E += [f"ratings.{k}: a score of 3 or lower needs at least one turn number" for k, v in ans["ratings"].items() if v["score"] <= 3 and not v["turns"]]
    return ans, E


# ---------------------------------------------------------------- per review

def summarise(pmid, label, asg, answers):
    items = {}
    for q in ITEMS:
        sc = {s: answers[s]["ratings"][q]["score"] for s in SEATS}; v = sorted(sc.values())
        items[q] = dict(sc, median=v[1], lowest=v[0], highest=v[2], split=v[2] - v[0] >= 2,
                        turns={s: answers[s]["ratings"][q]["turns"] for s in SEATS}, reasons={s: answers[s]["ratings"][q]["reason"] for s in SEATS})
    use = {s: answers[s]["would_use"] for s in SEATS}; vals = list(use.values())
    major = next((u for u in set(vals) if vals.count(u) >= 2), "mixed")
    nums = lambda e: {int(t[1:]) for t in e["turns"]}
    red = [dict(e, seat=s) for s in SEATS for e in answers[s]["redundancies"]]
    for e in red:
        e["confirmed_by"] = sorted({o["seat"] for o in red if o["seat"] != e["seat"] and any(abs(a - b) <= ADJACENT for a in nums(e) for b in nums(o))})
        e["confirmed"] = bool(e["confirmed_by"])
    sug = [dict(e, seat=s, n=i) for s in SEATS for i, e in enumerate(answers[s]["suggested_changes"], 1)]
    return {"pmid": pmid, "label": label, "form_version": "panel-form-1", "variant": asg["variant"], "domain": asg["domain"], "made_by": "run_panel.py summarise (code, no agent)",
            "items": items, "would_use": dict(use, majority=major),
            "redundancies": red, "redundancies_confirmed": sum(1 for e in red if e["confirmed"]),
            "confirmation_rule": f"another seat cites the same turn or one within {ADJACENT} of it",
            "unclear_or_not_followed": [dict(e, seat=s) for s in SEATS for e in answers[s]["unclear_or_not_followed"]],
            "suggested_changes": sug, "most_important_fix": {s: answers[s]["most_important_fix"] for s in SEATS},
            "recognised_published_review": {s: answers[s]["recognised_published_review"] for s in SEATS}}

def one_seat(seat, pdir, spf, message, retry_note, form, n_turns, ids, packet):
    """One seat: a new conversation per attempt; the first answer, then up to three more. Every attempt is saved."""
    attempts, note = [], ""
    for n in range(1, RETRIES + 2):
        name = f"panel_{seat}_a{n}"; call_error = None
        try:
            text = R.Agent(name, pdir, spf, None, tools=False, model=MODEL).send(message + note)[0]
            ans, errors = check_answer(text, form, seat, n_turns, ids, packet)
        except Exception as e:                                         # a failed call is an attempt without a valid answer
            text, ans, errors, call_error = "", None, ["the call failed"], f"{type(e).__name__}: {str(e)[:300]}"
        F.jdump({"seat": seat, "attempt": n, "agent": name, "valid": not errors, "errors": errors, "call_error": call_error, "raw": text, "parsed": ans},
                f"{pdir}/attempt_{seat}_a{n}.json")
        attempts.append({"attempt": n, "agent": name, "valid": not errors, "errors": errors, "models": F.model_ids(f"{pdir}/{name}_events.jsonl")})
        if not errors:
            F.jdump(ans, f"{pdir}/answer_{seat}.json"); return ans, attempts
        print(f"[{R.now()}] seat {seat} attempt {n}: not valid ({len(errors)} error(s))", flush=True)
        note = "" if call_error else retry_note.replace("{ERRORS}", "\n".join("- " + e for e in errors[:12]))   # the rule broken and where, never the answer
    return None, attempts

def review(a, cfg):
    pmid, label = a.pmid, a.label; B = blocks(); form_text = open(FORM_F).read(); form = json.loads(form_text)
    run_dir = f"{R.EV}/runs/{pmid}/{label}"; pdir = f"{run_dir}/panel_v1"
    st = F.run_state(run_dir); man = st["manifest"]
    if not st["finished"]: sys.exit(f"{run_dir}: {st['why']}. Only a finished, certified run is rated by the panel.")
    if os.path.isdir(pdir) and os.listdir(pdir): sys.exit(f"{pdir} already holds files of a panel run; move it first")
    asg = assignment(pmid, a.position, B)
    iso = F.setup_isolation(F.DRY["on"])
    os.makedirs(pdir, exist_ok=True); F.jdump(asg, f"{pdir}/assignment.json")
    meta = {"pmid": pmid, "label": label, "panel": "panel_v1", "prompts_version": "panel-prompts-1", "form_version": "panel-form-1", "rule": RULE,
            "variant": asg["variant"], "training_rank": asg["training_rank"], "started": R.now(), "model": MODEL, "dry_run": F.DRY["on"],
            "prompts_sha256": R.sha(PROMPTS_F), "form_sha256": R.sha(FORM_F), "run_panel_sha256": R.sha(os.path.abspath(__file__)),
            "scripts_sha256": {n: R.sha(f"{HERE}/{n}") for n in ("run_panel.py", "run_full.py", "run_stirl4.py")}, "cli": R.CLI, "isolation": iso,
            "dialogue_run": {"label": label, "prompt_sha256": man.get("prompt_sha256"), "stirl4_commit": man.get("stirl4_commit"),
                             "transcript_sha256": R.sha(f"{run_dir}/transcript.jsonl"), "flags": man.get("flags") or []},
            "builder_run": (man.get("builder") or {}).get("labels"), "failed": False, "failure_state": None, "stopped": "in progress"}
    R.manifest(pdir, meta)                                              # a manifest from the first moment
    def stop(state, why, code=2):
        meta.update(failed=True, failure_state=state, stopped=why, ended=R.now()); R.manifest(pdir, meta)
        print(pmid, "PANEL FAILED", f"({state}):", why, flush=True); sys.exit(code)
    try:
        text, n_turns, cdata = build_input(run_dir, man); ids = identifiers(pmid)
    except (ValueError, StopIteration, OSError) as e: stop("panel_error", f"the panel input could not be built: {e}")
    open(f"{pdir}/panel_input.md", "w").write(text)
    meta.update(panel_input_sha256=F.sha_text(text), panel_input_chars=len(text), turns=n_turns, counts=cdata)
    spec = asg["specialty"]; sys_prompts, messages = {}, {}
    for seat in SEATS:
        role = B[asg["seats"][seat]]
        for k, v in spec.items(): role = role.replace("{" + k + "}", v)
        sys_prompts[seat] = B["common"].replace("{ROLE_BLOCK}", role).replace("{SETUP_NOTE}", B["setup_note"])
        messages[seat] = B["message"].replace("{SEAT}", seat).replace("{PANEL_INPUT}", text).replace("{FORM}", form_text)
        left = re.findall(r"\{[A-Z_]+\}", sys_prompts[seat])
        if left: stop("panel_error", f"unfilled words in the prompt of seat {seat}: {left}")
        open(f"{pdir}/system_prompt_{seat}.txt", "w").write(sys_prompts[seat])
    packet = F.read_tr(f"{run_dir}/transcript.jsonl")[0]["text"]
    hits, skipped, possible = leak_check(text + "\n" + "\n".join(sys_prompts.values()), ids, packet)
    meta["leak_check"] = {"checked": ["own PMID", "DOI", "PMCID", "registration number", "published title"], "hits": hits, "possible_title_matches": possible, "not_checked": skipped}
    if hits: stop("panel_input_leak", "the panel input holds " + ", ".join(hits) + "; nothing was sent to a reviewer")
    with concurrent.futures.ThreadPoolExecutor(3) as ex:
        fut = {s: ex.submit(one_seat, s, pdir, f"{pdir}/system_prompt_{s}.txt", messages[s], B["retry_note"], form, n_turns, ids, packet) for s in SEATS}
        res = {s: f.result() for s, f in fut.items()}
    meta["attempts"] = {s: res[s][1] for s in SEATS}
    ctx = F.context_audit(pdir, None, pmid, label, ids, F.DRY["on"], packet=packet); meta["cli_context"] = ctx; meta["flags"] = ctx["flags"]
    if ctx["hits"]: stop("panel_context_leak", "the CLI gave a reviewer " + "; ".join(sorted({h["what"] for h in ctx["hits"]})) + "; the answers are not reported")
    meta["models"] = sorted({m for s in SEATS for at in res[s][1] for m in at["models"]})
    answers = {s: res[s][0] for s in SEATS}
    missing = [s for s in SEATS if answers[s] is None]
    if missing: stop("panel_incomplete", f"no valid answer from seat(s) {', '.join(missing)} after {RETRIES + 1} conversations each; the review is not reported")
    F.jdump(summarise(pmid, label, asg, answers), f"{pdir}/panel_review.json")
    meta.update(stopped="three valid answers", ended=R.now()); R.manifest(pdir, meta)
    pr = json.load(open(f"{pdir}/panel_review.json"))
    print(pmid, f"panel variant {asg['variant']} ({asg['domain']}):", " ".join(f"{n} {pr['items'][q]['median']}{'*' if pr['items'][q]['split'] else ''}" for q, n in zip(ITEMS, ITEM_NAMES)),
          "| would use:", pr["would_use"]["majority"], "| redundancies confirmed:", pr["redundancies_confirmed"], flush=True)


# ---------------------------------------------------------------- per batch

def check_groups(text, sug):
    g = parse_json(text)
    if not isinstance(g, dict) or not isinstance(g.get("groups"), list): return None, ["the reply is not a JSON object with a list 'groups'"], []
    E, W, seen = [], [], []
    ws = lambda s: " ".join(str(s).split())
    for i, grp in enumerate(g["groups"]):
        if not isinstance(grp, dict) or set(grp) != {"members"} or not isinstance(grp["members"], list) or not grp["members"]:
            E.append(f"group {i + 1}: must hold 'members' and nothing else"); continue
        for m in grp["members"]:
            if not isinstance(m, dict) or "id" not in m or set(m) - {"id", "quote"}: E.append(f"group {i + 1}: a member must hold 'id' and 'quote' only"); continue
            if not isinstance(m["id"], str) or m["id"] not in sug: E.append(f"group {i + 1}: {m['id']!r} is not a suggestion that was given (nothing may be added)"); continue
            if ws(m.get("quote", "")) != ws(sug[m["id"]]["change"]): W.append(f"group {i + 1}: the quote of {m['id']} is not the suggestion's text (the text in the report is the reviewer's own, filled in by code)")
            seen.append(m["id"])
    E += [f"{i} is in more than one group" for i in sorted({x for x in seen if seen.count(x) > 1})]
    E += [f"{i} is in no group" for i in sorted(set(sug) - set(seen))]
    return g, E, W

def batch(a, cfg, rel):
    B = blocks(); n = a.batch_number; out_dir = f"{R.EV}/calibration/panel"; wdir = f"{out_dir}/batch_{n}"
    if os.path.exists(f"{out_dir}/batch_{n}.json"): sys.exit(f"{out_dir}/batch_{n}.json exists; move it first")
    if os.path.isdir(wdir) and os.listdir(wdir): sys.exit(f"{wdir} holds the files of an earlier grouping call; move it first")
    if len(set(a.batch)) != len(a.batch): sys.exit("a PMID is named twice")
    iso = F.setup_isolation(F.DRY["on"]); os.makedirs(wdir, exist_ok=True)
    rows, sug = [], {}
    for ri, pmid in enumerate(a.batch, 1):
        run_dir = f"{R.EV}/runs/{pmid}/{a.label}"; pf = f"{run_dir}/panel_v1/panel_review.json"
        st = F.run_state(run_dir); man = st["manifest"] or {}
        row = {"pmid": pmid, "ref": f"R{ri}", "run": "certified" if st["finished"] else "failed: " + str(man.get("failure_state")) if man.get("failed") else st["why"],
               "use": rel[pmid]["use"], "flags": man.get("flags") or [], "exchanges": (man.get("exchanges_to_seam") or 0) + (man.get("step8_exchanges") or 0) if st["finished"] else None,
               "panel": None, "coverage": None}
        pman = f"{run_dir}/panel_v1/manifest.json"; use_panel = os.path.exists(pf)
        if use_panel and (not st["finished"] or not os.path.exists(pman) or json.load(open(pman)).get("failed") is not False
                          or json.load(open(pman)).get("dialogue_run", {}).get("transcript_sha256") != R.sha(f"{run_dir}/transcript.jsonl")):
            row["panel_not_used"] = "the panel result does not belong to a finished run with this transcript"; use_panel = False
        cf = f"{R.EV}/runs/{pmid}/compare.json"
        if os.path.exists(cf):
            c = json.load(open(cf))["by_label"].get(a.label)
            if c: row["coverage"] = {k: ({"found": v["found_n"], "of": v["reference_n"], "records": v["records"], "size_ratio": v.get("size_ratio")} if v.get("scored") else None)
                                     for k, v in c["arms"].items() if k in "ABC"}
            for k in ("A", "B", "C") if c else ():                     # a string counts only when it is the one in its folder now
                cp = f"{R.EV}/runs/{pmid}/{c['arms'][k]['arm']}/final_plan.txt"
                if row["coverage"].get(k) and not ((k != "C" or st["finished"]) and os.path.exists(cp) and c["arms"][k].get("final_plan_sha256") == R.sha(cp)):
                    row["coverage"][k] = None
                    row["coverage_note"] = "the comparison belongs to other strings than those in the run folders now; run compare_full.py again"
        if use_panel:
            pr = json.load(open(pf)); row["panel"] = {"variant": pr["variant"], "domain": pr["domain"], "would_use": pr["would_use"],
                                                      "items": {q: {k: pr["items"][q][k] for k in ("C1", "C2", "L", "median", "lowest", "highest", "split")} for q in ITEMS},
                                                      "redundancies_confirmed": pr["redundancies_confirmed"]}
            for s in pr["suggested_changes"]:
                sug[f"R{ri}.{s['seat']}.{s['n']}"] = {"review": pmid, "seat": s["seat"], "step": s["step"], "behaviour": s["behaviour"], "change": s["change"],
                                                     "scope": s["scope"], "turns": s["turns"]}
        rows.append(row)
    rated = [r for r in rows if r["panel"]]
    if not rated: sys.exit("no review of the batch has a complete panel result (three valid answers)")
    if len(sug) > MAX_SUGGESTIONS: sys.exit(f"{len(sug)} suggestions: the grouping call takes at most {MAX_SUGGESTIONS}")
    groups, attempts, context = [], [], {}
    if sug:
        shown = json.dumps([{"id": i, "step": s["step"], "behaviour": s["behaviour"], "text": s["change"]} for i, s in sug.items()], indent=1, ensure_ascii=False)
        msg = B["grouping_message"].replace("{N}", str(len(sug))).replace("{SUGGESTIONS}", shown)
        spf = f"{wdir}/grouping_system_prompt.txt"; open(spf, "w").write(B["grouping_system"]); g = None
        for k in range(1, RETRIES + 2):
            name = f"grouping_a{k}"
            try: text = R.Agent(name, wdir, spf, None, tools=False, model=MODEL).send(msg)[0]; g, E, W = check_groups(text, sug)
            except Exception as e: text, g, E, W = "", None, [f"the call failed: {type(e).__name__}: {str(e)[:200]}"], []
            F.jdump({"attempt": k, "agent": name, "valid": not E, "errors": E, "warnings": W, "raw": text}, f"{wdir}/grouping_attempt_a{k}.json")
            attempts.append({"attempt": k, "valid": not E, "errors": E, "warnings": W, "models": F.model_ids(f"{wdir}/{name}_events.jsonl")})
            if not E: break
            g = None; print(f"[{R.now()}] grouping attempt {k}: not valid ({len(E)} error(s))", flush=True)
        if g is None: sys.exit(f"the grouping call gave no valid answer in {RETRIES + 1} conversations; see {wdir}. No batch report was written.")
        if not F.DRY["on"]:
            for p in a.batch:                                          # one conversation, checked against every PMID of the batch
                for nm in [os.path.basename(f)[:-len("_events.jsonl")] for f in sorted(glob.glob(f"{wdir}/*_events.jsonl"))]:
                    context[nm] = c = F.cli_context(wdir, nm, p, a.label, None, f"{wdir}/cli_context/{nm}.txt")
                    if c["hits"]: sys.exit(f"the CLI gave the grouping call {c['hits']}; no batch report was written (see {wdir})")
        for gi, grp in enumerate(g["groups"], 1):
            mem = [dict(sug[m["id"]], id=m["id"]) for m in grp["members"]]
            scopes = [m["scope"] for m in mem]; top = max(set(scopes), key=scopes.count)
            scope = top if scopes.count(top) * 2 > len(scopes) else "mixed"
            n_rev = len({m["review"] for m in mem}); seats = {(m["review"], m["seat"]) for m in mem}
            groups.append({"group": f"G{gi}", "members": mem, "reviews": n_rev, "seats": len(seats),
                           "most_seats_on_one_review": max(sum(1 for r, _ in seats if r == rv) for rv in {r for r, _ in seats}), "scope": scope,
                           "status": ("harness list" if scope == "set_up_or_simulated_team" else "coverage list" if scope == "search_content" else
                                      "not adopted: touches the fixed model of planning" if scope == "architecture" else
                                      "not adopted: the seats sorted it differently; for the investigator" if scope == "mixed" else
                                      "eligible for an instruction edit" if n_rev >= 2 else "not adopted: raised on one review")})
        groups.sort(key=lambda x: (-x["reviews"], -x["seats"], x["group"]))
    cells = [(r["pmid"], q, r["panel"]["items"][q]) for r in rated for q in ITEMS]
    within = sum(1 for _, _, v in cells if v["highest"] - v["lowest"] <= 1)
    out = {"batch": n, "label": a.label, "written": R.now(), "made_by": "run_panel.py batch (one grouping call; all counts by code)", "dry_run": F.DRY["on"],
           "use": sorted({r["use"] for r in rows}), "reviews": rows, "reviews_rated": len(rated), "cells": len(cells), "cells_within_one_point": within,
           "share_within_one_point": round(within / len(cells), 3), "suggestions": len(sug), "groups": groups, "grouping_attempts": attempts, "cli_context": context,
           "prompts_sha256": R.sha(PROMPTS_F), "form_sha256": R.sha(FORM_F), "run_panel_sha256": R.sha(os.path.abspath(__file__)), "isolation": iso}
    F.jdump(out, f"{out_dir}/batch_{n}.json")
    open(f"{out_dir}/batch_{n}.md", "w").write(batch_md(out)); print(open(f"{out_dir}/batch_{n}.md").read())

def batch_md(b):
    cov = lambda c, k: "n/a" if not c or not c.get(k) else f"{c[k]['found']}/{c[k]['of']}, {c[k]['records']}"
    size = lambda c: c["C"]["size_ratio"] if c and c.get("C") and c["C"].get("size_ratio") is not None else "n/a"
    L = [f"# Panel batch {b['batch']} (label {b['label']})", ""] + (["WIRING CHECK ONLY: these reviews helped to build the frozen builder. Nothing below is a result, and no edit of the instructions rests on it.", ""] if F.WIRING in b["use"] else []) + [
         "Scores are panel medians of three seats (1 to 5, 5 good); an asterisk marks a split of two points or more. Coverage (reports found of those the review's own search finds, and records) comes from compare_full.py and is placed here for the investigator only.", "",
         "| Review | Domain | C2 | " + " | ".join(ITEM_NAMES) + " | Would use | Exchanges | A: found, records | B: found, records | C: found, records | Size ratio C | Flags of the run |",
         "|---|---|---|" + "---|" * len(ITEM_NAMES) + "---|---|---|---|---|---|---|"]
    fl = lambda r: ", ".join(r.get("flags") or []) or "none"
    for r in b["reviews"]:
        p, c = r["panel"], r["coverage"]
        if not p:
            L.append(f"| {r['pmid']} | | | " + " | " * len(ITEM_NAMES) + f"not reported: run {r['run']}, {r.get('panel_not_used') or 'no complete panel'} | {r['exchanges'] or ''} | {cov(c, 'A')} | {cov(c, 'B')} | {cov(c, 'C')} | | {fl(r)} |"); continue
        L.append(f"| {r['pmid']} | {p['domain']} | {p['variant']} | " + " | ".join(f"{p['items'][q]['median']}{'*' if p['items'][q]['split'] else ''}" for q in ITEMS)
                 + f" | {p['would_use']['majority'].replace('_', ' ')} | {r['exchanges']} | {cov(c, 'A')} | {cov(c, 'B')} | {cov(c, 'C')} | {size(c)} | {fl(r)} |")
    L += ["", f"Agreement: the three scores lie within one point in {b['cells_within_one_point']} of {b['cells']} cells ({b['share_within_one_point']:.0%}). "
              "The three seats are one model, so agreement between them is not evidence that a rating is right.", ""]
    for r in b["reviews"]:
        if r.get("coverage_note"): L += [f"{r['pmid']}: {r['coverage_note']}.", ""]
    nl = [r["pmid"] for r in b["reviews"] if "certified_without_line" in (r.get("flags") or [])]
    if nl: L += [f"Failed because the assistant went on to Step 9 with no CERTIFY Search Strategy line read by code: {', '.join(nl)}. Read those transcripts; the string is kept in final_plan.txt.", ""]
    def section(title, pick, empty="None."):
        L.append(f"## {title}"); L.append("")
        gs = [g for g in b["groups"] if pick(g)]
        if not gs: L.extend([empty, ""]); return
        for g in gs:
            L.append(f"- **{g['group']}** ({g['reviews']} review{'s' if g['reviews'] != 1 else ''}, {g['seats']} seat{'s' if g['seats'] != 1 else ''}; {g['status']})")
            for m in g["members"]: L.append(f"    - {m['review']} {m['seat']}, Step {m['step']}, {m['behaviour']}, {' '.join(m['turns'])}: \"{m['change']}\"")
        L.append("")
    L += ["## Edits adopted, with their support", "", "None recorded here. Edits are decided at the editing step (at most three instruction edits per version, each from a group raised on at least two reviews) and are listed in eval-cN.md with the exact diff; copy them here with their group.", ""]
    section("Groups eligible for an instruction edit", lambda g: g["status"].startswith("eligible"))
    section("Groups not adopted, with the reason", lambda g: g["status"].startswith("not adopted"))
    section("Harness list (cause: the set-up or the simulated team)", lambda g: g["status"] == "harness list")
    section("Coverage list (would change what the search retrieves)", lambda g: g["status"] == "coverage list")
    return "\n".join(L)


# ---------------------------------------------------------------- dry-run fakes

def _fake_reviewer(agent, message):
    seat, n = re.match(r"panel_(C1|C2|L)_a(\d+)", agent.name).groups(); sc = F.DRY["scenario"]
    if sc == "panel_fail" and seat == "C2": return "I cannot give a JSON answer (dry run)."
    at = [int(x) for x in re.findall(r"----- T(\d+) \[assistant\] -----", message)]; t = lambda i: f"T{at[min(i, len(at) - 1)]}"
    base = {"C1": 4, "C2": 3, "L": 4}[seat]
    rat = {q: {"score": base if q != "q4_burden" else {"C1": 4, "C2": 2, "L": 3}[seat], "reason": f"dry-run reason, seat {seat}", "turns": [t(2)]} for q in ITEMS}
    ans = {"form_version": "panel-form-1", "seat": seat, "ratings": rat,
           "redundancies": [{"turns": [t(3) if seat != "L" else f"T{at[3] + 1}"], "what": "the objective was certified twice", "cause": "assistant"}] if seat != "C2" else
                           [{"turns": [t(0)], "what": "the topic was asked although it was given", "cause": "simulated_team"}],
           "unclear_or_not_followed": [{"turns": [t(5)], "kind": "not_followed", "what": "the reply held no request", "step_card_item": "Your turn"}],
           "suggested_changes": [{"step": "all", "behaviour": "asks_again", "turns": [t(3)], "scope": "instruction_following",
                                  "change": "When a member has already answered a question, the assistant should use that answer instead of asking again."}] +
                                ([{"step": "8", "behaviour": "unexplained_choice", "turns": [t(len(at) - 2)], "scope": "search_content",
                                   "change": "When the search is presented, the assistant should name the class members of each block instead of the headings alone."}] if seat == "L" else
                                 [{"step": "2", "behaviour": "asks_too_much", "turns": [t(1)], "scope": "set_up_or_simulated_team",
                                   "change": "When the team says it cannot save files, the assistant should stop asking for a folder instead of repeating the request."}] if seat == "C2" else []),
           "would_use": "yes_with_changes" if seat != "L" else "yes", "most_important_fix": "dry-run fix", "recognised_published_review": False}
    if sc == "panel_retry" and seat == "L" and n == "1":
        ans["ratings"]["q2_search_complete"]["turns"] = ["S8.1"]; ans["most_important_fix"] = "x" * 320
    return "```json\n" + json.dumps(ans) + "\n```"

def _fake_grouping(agent, message):
    items = json.loads(message[message.index("["):message.rindex("]") + 1]); by = {}
    for it in items: by.setdefault(it["text"], []).append({"id": it["id"], "quote": it["text"]})
    groups = [{"members": m} for m in by.values()]
    if F.DRY["scenario"] == "panel_retry" and groups: groups[0]["members"][0]["quote"] += " (reworded)"
    if F.DRY["scenario"] == "panel_retry" and agent.name.endswith("_a1"): groups.append({"members": [{"id": "R9.C1.1", "quote": "When invented, the assistant should not be believed."}]})
    return json.dumps({"groups": groups})

F.FAKE_REPLIES.update({"panel_": _fake_reviewer, "grouping": _fake_grouping})


def main():
    ap = argparse.ArgumentParser(description="Three-reviewer panel of a whole-flow run, and the batch report.")
    ap.add_argument("pmid", nargs="?"); ap.add_argument("--label")
    ap.add_argument("--position", type=int, help="wiring-check reviews only: another position than the one in docs/run_release.json")
    ap.add_argument("--batch", nargs="+", metavar="PMID"); ap.add_argument("--batch-number", type=int)
    ap.add_argument("--builder-config", default=f"{HERE}/builder_config.json")
    ap.add_argument("--dry-run", action="store_true"); ap.add_argument("--dry-root"); ap.add_argument("--dry-scenario", default="ok")
    a = ap.parse_args()
    if bool(a.pmid) == bool(a.batch): sys.exit("give one PMID, or --batch PMIDS...")
    pmids = [a.pmid] if a.pmid else a.batch
    rel = F.require_released(pmids, a.dry_run)                         # docs/run_release.json, before any file of a review is opened
    if a.batch:
        of = {0 if rel[p]["use"] == F.WIRING else rel[p]["batch"] for p in pmids}
        if a.batch_number is None: sys.exit("--batch needs --batch-number N")
        if of != {a.batch_number}: sys.exit(f"refused: --batch-number {a.batch_number}, and docs/run_release.json releases these reviews for batch {sorted(map(str, of))} (0 = wiring check); a report holds the reviews of one batch only")
        if a.position is not None: sys.exit("--position is for one review")
    if not a.label: sys.exit("--label is required")
    F.check_label(a.label)
    if a.position is not None and a.position < 1: sys.exit("--position is a rank, 1 or more")
    cfg = F.load_config(a.builder_config)
    if a.dry_run:
        for p in pmids: F.setup_dry(p, a.dry_root, a.dry_scenario, cfg)
    elif a.dry_root or a.dry_scenario != "ok": sys.exit("--dry-root and --dry-scenario need --dry-run")
    batch(a, cfg, rel) if a.batch else review(a, cfg)


if __name__ == "__main__":
    main()
