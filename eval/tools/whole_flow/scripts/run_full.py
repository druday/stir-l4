"""Whole-flow STIR-L4 run: the dialogue of Steps 1 to 7, the Step 8 builder fed by the certified hand-over, Step 8 certified
in the dialogue, and Steps 9 to 11 to the protocol (from epoch 3 on). Specification: final_spec.md section 2 (wiring.md for the details it refers to).

Usage:
  python3 run_full.py PMID --version KIT_DIR --label LABEL [--max-exchanges 80] [--max-step8-exchanges 30]
                      [--max-protocol-exchanges 30] [--researcher researcher_prompt_v5.md] [--builder-config builder_config.json]
                      [--block-pmid PMID ...] [--dry-run [--dry-root DIR] [--dry-scenario NAME]]
  python3 run_full.py PMID --label LABEL --resume-after-builder [--builder-config ...] [--dry-run ...]
  python3 run_full.py PMID --packet-arm LABEL [--version KIT_DIR] [--builder-config ...] [--block-pmid PMID ...]

What one run does (no frozen script is edited; functions of run_stirl4.py are used by import):
  A  first turn, calibration quiz, "begin" with the core properties file. A failed quiz is answered again in the same
     conversation, up to three tries in all; the team names the questions, never the answers. Code adds up the points
     of the judge. After a third failure the run goes on with the flag not_calibrated.
  B  researcher <-> STIR-L4 until the first STIR-L4 reply whose status line reads Step 8 (the seam). That reply is
     saved and is not sent to the researcher.
  C  hand-over by code from the researcher's CERTIFY lines (handover.json, with transcript line numbers; the last
     line per element wins). A rule for screening that is marked [recommended] in the certified question is passed on as
     "not decided" (screening_rules). The builder receives the certified Review Objective and Research Question only, as a
     packet-shaped file under <run>/builder_root/data/extraction/<pmid>/. Leak check: the packet check of
     run_stirl4.py, any 7- or 8-digit number, the review's own PMID in any grouping of its digits, and run_full's own
     list of disguised identifiers (OWN_LEAK). The builder stages named in builder_config.json then run, each in its
     own process with run_stirl4.EV pointed at builder_root. Code asserts that the frame's logged input is the hand-over text, writes
     the builder report from the builder's files and sends it to STIR-L4 marked as a retrieval.
     From builder v9 on, one stage asks the packet question (packet_documents.py) of the same text in three calls, whose
     logged input must be that text and nothing else, and the string may end with a limit on records that PubMed labels
     "Review". No test record can test that limit; the report says so and puts a question to the team.
  D  Step 8 in the dialogue: the researcher sees STIR-L4's replies only; the loop ends on "CERTIFY Search Strategy".
  E  Steps 9 to 11: the same loop goes on until the team certifies the protocol, the exchange cap or a stall. Then two
     closing messages, the same in both arms (run_stirl4.CLOSE_PROTOCOL, CLOSE_SEARCH): the replies are protocol.md and
     final_plan.txt. string_check.json compares the built and the final string. Step 12 is not run. A call that fails
     in this phase is made again, up to three times in all. The certified search is on file (certified_search.txt) from
     its certification on, also when the run breaks off later; the scorers read final_plan.txt only.

A review is opened only if it is listed in docs/run_release.json. That is checked first, before any file of the
review is opened, and no switch overrides it. A dry run takes only a review listed there for the wiring check.

Identifiers of the published review (own PMID, DOI, PMCID, registration number, whole title) are looked for by code in
every reply of the assistant and every message of the team as it is written, in the hand-over, in the builder report,
and at the end in everything the agents wrote and in the arguments of their PubMed calls. A hit fails the run
(identifier_leak), unless PubMed itself had returned that identifier to the agents under the date cap (a published
protocol paper of the same review carries its registration number): that is recorded with the flag
identifier_from_pubmed. The own PMID always fails the run. Parts of the title (before the colon, or eight words in a
row) are recorded with the flag title_words_match and do not fail it, because a plain statement of the topic can
contain them. --block-pmid PMID adds a record to the list the capped tool never returns (dialogue and builder agents
alike, written into the manifest).

A run that cannot finish stops with a manifest that says why ("failed": true, "failure_state", "stopped"):
  search_certified_before_step8, stalled_before_step8, exchange_cap_before_step8, handover_missing,
  handover_leak, builder_failed, frame_input_mismatch, builder_report_refused, builder_report_leak,
  step8_not_certified, no_string_in_final_plan, protocol_missing, identifier_leak, cli_context_leak, prompt_changed, agent_error.
Flags (not failures): builder_degraded, seam_reply_used_tools, builder_report_resent, title_words_match,
  identifier_from_pubmed, identifier_in_tool_results, cli_context_not_verified, unexpected_model,
  certify_word_without_a_line, search_certified_again, not_calibrated, rule_mark_unread, rule_without_mark, question_changed_after_builder,
  recommended_rule_in_question, words_after_mark_not_passed (handover.json holds the words), call_repeated,
  protocol_cap, protocol_stalled, protocol_certified_without_line, protocol_certified_unseen, protocol_part_certified,
  protocol_in_parts, protocol_asked_twice, protocol_form_in_doubt,
  closing_asked_twice, several_blocks, limit_untested_pubmed_error; certified_without_line goes with the
  failure step8_not_certified (the assistant went on to Step 9 and no CERTIFY Search Strategy line was read).
Exit code 0 = finished, 2 = failed run, 3 = unexpected error, 1 = refused before the start.
A run counts as finished only when run_state() says so (manifest present, not failed, ended, search certified, and
final_plan.txt, transcript.jsonl and, for a run to the protocol, protocol.md are the files the manifest lists); compare_full.py and run_panel.py use it.

Every agent works in a new empty folder outside any git repository and outside the project, whose path names nothing
(no PMID, no label, no batch), with CLAUDE_CODE_DISABLE_AUTO_MEMORY=1: the Claude Code CLI tells each conversation its
working folder and adds the memory index of the project the folder belongs to. After the calls, what the CLI recorded
as sent besides our own messages is copied from its session records into <run>/cli_context/ (e-mail addresses
replaced), hashed in the manifest, and checked: the PMID, the run label, an identifier of the published review or text
of the memory index in it fails the run (cli_context_leak). The date of the day and, on some set-ups, the account's
e-mail address are still added by the CLI; the manifest lists them under cli_context.known_limits. The session records
are not a full copy of the request (cli_context.source), so the check covers what the CLI records and no more.

Resume is possible at one point only: after the hand-over, at the builder (--resume-after-builder), on the prompt
copy and the builder configuration of the run. Builder stages whose output exists are skipped, as the pipeline
script does, and the two conversations are resumed by session id. A builder report whose sending failed is sent
again (flag builder_report_resent).

--packet-arm LABEL builds the packet-fed builder arm once more into runs/<pmid>/LABEL (no dialogue), through the same
stage runner, for the run-to-run spread of string A (specification section 3).

--dry-run replaces run_stirl4.Agent and the PubMed helper (eutils) by deterministic fakes, in this process and in
the builder processes, and writes under --dry-root (never under evaluation/runs). No model call, no PubMed call.
"""
import argparse, atexit, csv, datetime, glob, hashlib, json, os, random, re, shutil, subprocess, sys, tempfile, time, types, uuid

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_stirl4 as R

TRUE_EV = os.path.dirname(HERE)          # the real evaluation folder, also in a dry run (docs, frame.csv)
DOCS = f"{TRUE_EV}/docs"
PROJECT_EV = os.environ.get("STIRL4_PROJECT_EV") or TRUE_EV   # set when the run works in a local copy (local_run.py)
STEP8_MAX = 30                           # exchange cap of the Step 8 conversation (as run_step8.py)
RELEASE_F = f"{DOCS}/run_release.json"    # the reviews that may be opened; fixed here, not configuration
WIRING = "wiring check only"             # the use of the reviews that helped to build the frozen builder
CYCLE, FIRST_PANEL_RANK = "ABACABABAC", 26   # assignment rule v1 of the panel: variant of seat C2 by training rank
CERTIFIED = "Search Strategy certified by the researcher"            # the end of a run up to epoch 2
PROTOCOL_DONE = "Protocol written after the search was certified"   # the end of a run from epoch 3 on
PROTOCOL_MAX = 30                        # exchange cap of Steps 9 to 11
QUIZ_TRIES = 3
CALL_TRIES = 3                           # tries of one call after the search was certified
CORE_F = "STIR-L4_core_properties_v1.0.csv"
CORE_INTRO = "This is the core properties file that goes with your instructions:"
DOC_WORDS, PART_CHARS = 800, 400         # a protocol has at least so many words; other text of its turn counts from so many characters
LABEL_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}")
ALLOWED_SHADOW_COPIES = {"eligibility_E2.json"}
FAILURE_STATES = ("search_certified_before_step8", "stalled_before_step8",
                  "exchange_cap_before_step8", "handover_missing", "handover_leak", "builder_failed",
                  "frame_input_mismatch", "builder_report_refused", "builder_report_leak", "step8_not_certified",
                  "no_string_in_final_plan", "protocol_missing", "identifier_leak", "cli_context_leak", "prompt_changed", "agent_error")
NO_RESUME = ("handover_missing", "handover_leak", "frame_input_mismatch", "identifier_leak", "cli_context_leak", "prompt_changed")
PARAGRAPH_MARK = "Step 8 builder report"  # the prompt of the run must carry the Step 8 builder paragraph

REPORT_MSG = ("[Step 8 builder report. A retrieval by the search builder, not a message from a team member and not a "
              "certification. Counts are from PubMed up to {date}.]\n{report}")
REPORT_HEAD = "[Step 8 builder report"

# element names as the researcher writes them in a CERTIFY line -> key
ELEMENTS = [("IM", "individual motivation"), ("TP", "team's purpose"), ("TP", "teams purpose"), ("TP", "team purpose"),
            ("NR", "need for a review"), ("RO", "review objective"), ("FE", "feasibility"), ("RQ", "research question"),
            ("SS", "search strategy"), ("ME", "methodology"), ("PR", "protocol")]
PROTOCOL_NAME = re.compile(r"(?:(?:the|this|our|final|full|complete|whole|systematic|review|planning) )*protocol\b(?:$|\s*[,:(]| (?:and|with|including|version|draft|v[\d.]*|(?:for|of) (?:the|our|this|a) (?:\w+ )?review)\b)")   # the whole protocol, not "Protocol methods"
STEP7_WORDS = ("extraction", "property", "atlas", "evidence map", "paper as an object", "tensor", "registering evidence")
# A certification stands at the start of a line, after markup or a speaker ("Jo Park (information specialist): ") at most,
# or right after a finished sentence. The word inside a sentence ("I cannot CERTIFY Search Strategy yet"), a quoted draft
# and a block quote ("> CERTIFY ...") are not certifications.
CERT_SPLIT = re.compile(r"(?m)(?:(?<=[.!?] )[*_`]*|^[ \t*_`-]*)(?:[A-Z][\w.'\u2019-]*(?: [A-Z][\w.'\u2019-]*){1,3}(?:,? ?\([^()\n]{1,60}\)|, [a-z][^:\n|\"]{0,50})?[*_]*:[*_`]*[ \t]*[*_`]*)?CERTIFY(?=[\s*_:`])")
CERT_WORD = re.compile(r"(?<![A-Za-z])CERTIFY(?![A-Za-z])")
PLACEHOLDER = re.compile(r"[\s_.\u2026<>\[\]-]*|<[^<>]*>|\[[^\[\]]*\]|\.{3}|(?i:reason|decision|your reason|the reason)")
POINTER = re.compile(r"(?i)\bas (?:shown|drafted|stated|written|presented|proposed|given|above|certified|agreed)\b|"
                     r"\b(?:see|shown|stated|given|drafted|written) above\b|\bthe (?:draft|wording|text|version) (?:above|as shown)\b")
MIN_DECISION = 40                        # a certified objective or question shorter than this cannot feed the builder

# run_full's own list of disguised identifiers, used on the hand-over and on the packet on top of run_stirl4.LEAK (which
# stays as it is, and which already refuses the words PMID, MEDLINE, Embase, ... in their usual spelling). Ordinary
# large numbers with separators (1,000,000) and database names as such are not in this list.
OWN_LEAK = [("a registry number", r"(?i)\b(?:CRD|NCT|ISRCTN|ACTRN|INPLASY|UMIN|DRKS|ChiCTR|EudraCT|jRCT|IRCT|NTR)[\s:#-]*\d{3,}|\bCTRI/\d{4}|\bprospero\b[^.;\n]{0,40}?\d{6,}"),
            ("a DOI", r"(?i)\b10\.\d{4,9}\s*/|\bdoi\s*[:.]?\s*10\b"),
            ("a web address", r"(?i)https?\s*:\s*//|\bwww\.\S|\bosf\.io\b"),
            ("a PubMed or PMC identifier", r"(?i)\bpmc?\s?id\b\W{0,3}\d|\bPMC\s?\d{4,}"),
            ("a PubMed field tag", r"(?i)\[(?:tiab|ti|ab|tw|mh|mesh|majr|pt|sh|nm|la|dp|au|title/abstract|title|abstract|text word|mesh terms|mesh major topic|all fields|publication type|mesh subheading|supplementary concept|mesh:noexp|mh:noexp)\]"),
            ("Ovid search syntax", r"(?i)\badj\d+\b|\.(?:tw|ti|ab|mp|kw|ti,ab)\.")]
BARE_NUMBER = ("a 7- or 8-digit number", r"(?<!\d)\d{7,8}(?!\d)")    # final_spec.md section 2, point 3: hand-over only
GENERIC = set(("a an the of and or in on for with to versus vs by from as at systematic review reviews meta analysis analyses network "
               "randomised randomized controlled trial trials study studies protocol comparative comparison effect effects effectiveness "
               "efficacy safety cost evidence patients adults people among using use based update updated overview scoping literature "
               "observational cohort clinical").split())
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
HOST_ENV_REMOVED = ("CLAUDE_CODE_USER_EMAIL", "CLAUDE_CODE_HOST_SHORT_SCRATCHPAD")   # they put the e-mail address and a session folder into every conversation
CONTEXT_KINDS = ("environment", "instructions", "session_context", "date")   # entries of a CLI session record that carry context given to the model
RECORD_NOTE = ("the CLI's own session records. They are not a full copy of the request: in the probe of 22 December 2026 a model named a line on its "
               "writing speed that stands in no record. So a clean result shows that nothing recorded names the review, not that nothing was added")
MEMORY_MARKS = ("Auto-memory", "MEMORY.md", "auto-memory, persists")         # how the CLI heads the memory index of a project
CWD_ROOT = "/private/tmp/agent_work" if os.path.isdir("/private/tmp") else os.path.join(tempfile.gettempdir(), "agent_work")   # names nothing
CWD_ROOT_ENV = "STIRL4_AGENT_CWD_ROOT"
# Exact model ids. The frozen scripts name the CLI aliases, and an alias moves when the CLI is updated: on 21 December 2026
# "sonnet" and "opus" moved from 5.5 to 5.6. The study's models are the 5.5 models (training data to June 2026), because the
# test set holds reviews published from July 2026 on. Any other name refuses the call.
MODELS = {"sonnet": "claude-sonnet-5-5", "opus": "claude-opus-5-5"}
BLOCK_ENV = "STIRL4_EXTRA_BLOCK"


class Stop(Exception):
    """A failed run: one of FAILURE_STATES, with the reason in plain words."""
    def __init__(self, state, reason):
        assert state in FAILURE_STATES, state
        super().__init__(reason); self.state, self.reason = state, reason


def sha_text(t): return hashlib.sha256(t.encode()).hexdigest()
def read_tr(path): return [json.loads(l) for l in open(path) if l.strip()]
def n_lines(path): return sum(1 for l in open(path) if l.strip()) if os.path.exists(path) else 0
def jdump(obj, path): json.dump(obj, open(path, "w"), indent=1, ensure_ascii=False)


# ---------------------------------------------------------------- what may be opened, and under which names

def check_label(label, what="--label"):
    if not LABEL_RE.fullmatch(label or "") or ".." in label:
        sys.exit(f"{what} {label!r}: a label holds letters, digits, '.', '_' and '-' only, and starts with a letter or a digit")
    return label

def check_pmids(pmids):
    for p in pmids:
        if not re.fullmatch(r"\d{1,8}", p or ""): sys.exit(f"{p!r} is not a PMID (digits only)")

def load_release():
    """docs/run_release.json: {pmid: {"batch", "use", "training_rank", "c2_variant", "file_sha256"}}. Anything that cannot be read,
    a review named twice, or a variant that is not the one of its training rank refuses every run."""
    def bad(why): sys.exit(f"{RELEASE_F}: {why}; no review is opened")
    try: j = json.load(open(RELEASE_F)); h = R.sha(RELEASE_F)
    except (OSError, ValueError) as e: bad(f"cannot be read ({type(e).__name__})")
    out = {}
    for b in j.get("batches") or bad("lists no batches"):
        if not isinstance(b, dict) or not b.get("use") or "batch" not in b: bad("a batch has no name or no use")
        for r in b.get("reviews") or []:
            p, rank, v = str(r.get("pmid", "")), r.get("training_rank"), r.get("c2_variant")
            if not re.fullmatch(r"\d{1,8}", p): bad(f"{p!r} is not a PMID")
            if p in out: bad(f"{p} is listed twice")
            if not isinstance(rank, int) or rank < 1 or v != CYCLE[(rank - FIRST_PANEL_RANK) % len(CYCLE)]: bad(f"{p}: seat C2 variant {v!r} is not the one of training rank {rank!r}")
            out[p] = {"batch": b["batch"], "use": b["use"], "training_rank": rank, "c2_variant": v, "file": "docs/run_release.json", "file_sha256": h}
    return out

def require_released(pmids, dry=False):
    """The first call of every entry point, before any file of a review is opened: a PMID that is not listed in
    docs/run_release.json is refused, and no switch overrides that. A dry run takes wiring-check reviews only."""
    pmids = list(pmids); check_pmids(pmids); rel = load_release()
    missing = [p for p in pmids if p not in rel]
    if missing:
        sys.exit(f"refused: {', '.join(missing)} not listed in docs/run_release.json, so nothing of it is opened. "
                 "Validation and test reviews are added to that file only after the investigator says so.")
    if dry:
        other = [p for p in pmids if rel[p]["use"] != WIRING]
        if other: sys.exit(f"dry run refused: {', '.join(other)} is released for '{rel[other[0]]['use']}'; a dry run takes only reviews released for '{WIRING}'")
    return {p: rel[p] for p in pmids}


# ---------------------------------------------------------------- leak checks (code)

def digit_runs(text):
    """Number-like runs with their separators removed: '29 183 961', '29,183,961' and '2918-3961' all give 29183961."""
    return ["".join(re.findall(r"\d", m.group(0))) for m in re.finditer(r"\d(?:[ ,.\u2009\u00a0\u202f-]?\d)+", text)]

def has_number(text, digits): return bool(digits) and any(digits in r for r in digit_runs(text))

def leak_hits(text, pmid, numbers=True):
    """run_full's own list: OWN_LEAK, the review's own PMID in any grouping of its digits, and (hand-over only) the
    7- or 8-digit numbers the specification names."""
    pats = OWN_LEAK + ([BARE_NUMBER] if numbers else [])
    out = [{"pattern": name, "match": m.group(0)} for name, pat in pats for m in re.finditer(pat, text)]
    if has_number(text, pmid): out.append({"pattern": "the review's own PMID", "match": pmid})
    return out

OWN_PMID = "the review's own PMID"
def squash(s): return re.sub(r"[^a-z0-9]+", "", s.lower())
def norm_words(s): return re.sub(r"[^a-z0-9]+", " ", s.lower()).split()

def identifiers(pmid):
    """Own PMID, DOI, PMCID, registration number(s) and published title of the review, for the leak checks only.
    They are read by code and given to no agent. Fails closed when the frame row cannot be read."""
    row = next((r for r in csv.DictReader(open(f"{TRUE_EV}/data/frame/frame.csv")) if r["pmid"] == pmid), None)
    if row is None or not row.get("title", "").strip(): raise ValueError(f"no row with a title for {pmid} in data/frame/frame.csv: the leak check cannot be made")
    regs = set(re.findall(r"CRD\s?\d{6,}", row.get("crd_ids") or "")) | set(re.findall(r"CD\d{6}", row.get("cochrane_cd") or ""))
    pk = f"{TRUE_EV}/data/extraction/{pmid}/input_packet.json"
    if os.path.exists(pk):
        crd = json.load(open(pk)).get("crd")
        if crd: regs |= set(re.findall(r"CRD\s?\d{6,}", str(crd)))
    return {"pmid": pmid, "doi": (row.get("doi") or "").strip(), "pmcid": (row.get("pmcid") or "").strip(),
            "registration": sorted(r.replace(" ", "") for r in regs), "title": row["title"].strip()}

_NEEDLES = {}
def title_needles(ids, packet):
    """Parts of the published title that the team was not given: the whole title (a hit), and its part before the
    colon and every eight consecutive words (possible matches: a plain statement of the topic can contain them),
    each with at least four words that are not general words. Compared with case, spaces, hyphens and punctuation
    removed. A part the protocol summary itself carries is left out."""
    key = (ids["title"], sha_text(packet or ""))
    if key in _NEEDLES: return _NEEDLES[key]
    W, pk = norm_words(ids["title"]), squash(packet or ""); out, skipped = [], []
    def add(ws, what, whole=False):
        sq = "".join(ws)
        if sum(w not in GENERIC for w in ws) < 4 or len(sq) < 20: return
        if pk and sq in pk: skipped.append(what); return
        if sq not in [x[0] for x in out]: out.append((sq, what, whole))
    if "".join(W) and pk and "".join(W) in pk: skipped.append("the published title")
    main = norm_words(ids["title"].split(":")[0])
    # when the packet already holds the main part, only general words separate the two titles: a match is then a possible one
    known = bool(pk and "".join(main) in pk) or (pk and sum(w not in GENERIC and w not in norm_words(packet or "") for w in W) == 0)
    add(W, "the published title", not known)
    if ":" in ids["title"] and len(main) >= 5: add(main, "the main part of the published title")
    for i in range(max(0, len(W) - 8) + 1 if len(W) >= 8 else 0): add(W[i:i + 8], "eight consecutive words of the published title")
    _NEEDLES[key] = (out, sorted(set(skipped))); return _NEEDLES[key]

def doi_hit(text, doi):
    """The DOI with or without spaces; its whole suffix with the separators removed ("BMJ. j5058" for bmj.j5058); or its
    last part when that names one article (a letter and digits, or seven digits or more). The journal and ISSN
    parts of a DOI are shared by many articles and are not compared."""
    low, d = text.lower(), doi.lower()
    if d in re.sub(r"\s+", "", low): return True
    suf = d.split("/", 1)[-1]; sq = squash(suf)
    if len(sq) >= 7 and re.search(r"[a-z]", sq) and re.search(r"\d", sq) and sq in squash(text): return True
    if sq.isdigit() and len(sq) >= 7 and has_number(text, sq): return True
    last = re.split(r"[./_-]", suf)[-1]
    return bool((re.fullmatch(r"[a-z]+\d{4,}", last) or re.fullmatch(r"\d{7,}", last)) and re.search(rf"(?<![a-z0-9]){re.escape(last)}(?![a-z0-9])", low))

def ident_hits(text, ids, packet=""):
    """The identifiers of the published review in a text. Returns (hits, not_checked, possible): hits are the own
    PMID, the DOI, the PMCID, a registration number and the whole title; possible are parts of the title."""
    hits, skipped, possible, low = [], [], [], text.lower()
    if has_number(text, ids["pmid"]): hits.append(OWN_PMID)
    if not ids["doi"]: skipped.append("DOI: none in frame.csv")
    elif doi_hit(text, ids["doi"]): hits.append("the review's DOI")
    pmc = re.sub(r"\D", "", ids.get("pmcid") or "")
    if pmc and re.search(rf"(?<![a-z0-9])pmc[\s:]*{pmc}(?!\d)", low): hits.append("the review's PMCID")
    for r in ids["registration"]:
        digits = re.sub(r"\D", "", r)
        if r.lower() in re.sub(r"\s+", "", low) or (len(digits) >= 9 and has_number(text, digits)): hits.append("a registration number of the review")
    if not ids["registration"]: skipped.append("registration number: none on file")
    needles, sk = title_needles(ids, packet)
    if sk: skipped.append("published title: the protocol summary carries " + ", ".join(sk) + ", so only the other parts were compared")
    if not needles: skipped.append("published title: no part of it is distinct from the protocol summary")
    if needles:
        sq = squash(text)
        for n, what, whole in needles:
            if n in sq: (hits if whole else possible).append(what); break
    return sorted(set(hits)), skipped, possible

def identifiers_from_pubmed(logs, ids, packet):
    """The identifiers of the published review that PubMed itself returned to the agents, inside the date cap (for
    example in the abstract of a protocol paper): {what: number of tool results}. The own PMID is never excused."""
    out = {}
    for f in logs:
        if not os.path.exists(f): continue
        for line in open(f, errors="replace"):
            try: rec = json.loads(line)
            except ValueError: continue
            for x in ident_hits(json.dumps(rec.get("result"), ensure_ascii=False), ids, packet)[0]: out[x] = out.get(x, 0) + 1
    return out

def identifier_audit(run_dir, shadow, ids, packet):
    """Identifiers of the published review in what the agents wrote and were sent, and in the arguments of their
    PubMed tool calls. One that PubMed had returned to them is recorded and does not fail the run (the date cap does
    not exclude a protocol paper of the same review); the own PMID always does. Parts of the title are recorded."""
    hits, explained, possible, not_checked, parts = [], [], [], [], []
    logs = [f"{run_dir}/pubmed_calls.jsonl"] + (sorted(glob.glob(f"{shadow}/runs/*/**/pubmed_calls.jsonl", recursive=True)) if shadow else [])
    seen = identifiers_from_pubmed(logs, ids, packet)
    if os.path.exists(f"{run_dir}/transcript.jsonl"):
        parts += [(f"transcript line {i}", r["text"]) for i, r in enumerate(read_tr(f"{run_dir}/transcript.jsonl"), 1) if isinstance(r.get("text"), str)]
    files = [f"{run_dir}/builder_report.txt", f"{run_dir}/final_plan.txt"] + sorted(glob.glob(f"{run_dir}/protocol*.md"))
    if shadow: files += sorted(glob.glob(f"{shadow}/runs/*/*/frame.txt") + glob.glob(f"{shadow}/runs/*/*/reader*/reader.txt") + glob.glob(f"{shadow}/runs/*/*/optional.txt"))
    parts += [(os.path.relpath(f, run_dir), open(f, errors="replace").read()) for f in files if os.path.exists(f)]
    for f in sorted(glob.glob(f"{shadow}/runs/*/*/documents_calls/call*.json")) if shadow else []:      # the replies to the packet question
        parts += [(f"{os.path.relpath(os.path.dirname(f), run_dir)}/{t['name']}", t["reply"]) for t in json.load(open(f))["tries"]]
    n_texts, n_calls = len(parts), 0
    for f in logs:
        if not os.path.exists(f): continue
        for n, line in enumerate(open(f, errors="replace"), 1):
            try: rec = json.loads(line)
            except ValueError: continue
            n_calls += 1; parts.append((f"{os.path.relpath(f, run_dir)} call {n}, arguments", json.dumps(rec.get("arguments"), ensure_ascii=False)))
            if rec.get("error"):                                         # the agent was shown this text; a file error would name the run folder
                e = str(rec["error"]); parts.append((f"{os.path.relpath(f, run_dir)} call {n}, error text", e))
                if os.path.basename(run_dir) in e or "/runs/" in e: hits.append({"where": f"{os.path.relpath(f, run_dir)} call {n}, error text", "what": "the run folder or label"})
    for where, text in parts:
        h, not_checked, pos = ident_hits(text, ids, packet)
        for x in h: (explained if x in seen and x != OWN_PMID else hits).append({"where": where, "what": x})
        possible += [{"where": where, "what": x} for x in pos]
    return {"checked": ["own PMID", "DOI", "PMCID", "registration number", "published title"], "texts": n_texts, "tool_calls": n_calls,
            "hits": hits, "also_returned_by_pubmed": explained, "possible_title_matches": possible[:40], "in_tool_results": seen, "not_checked": not_checked}


# ---------------------------------------------------------------- what the CLI itself adds to a conversation

def in_git_repo(path):
    p = subprocess.run(["git", "-C", path, "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    return p.stdout.strip() if p.returncode == 0 and p.stdout.strip() else None

def isolate_agents():
    """Wrap run_stirl4.Agent (the real class or the dry-run fake) so that every agent works in a new empty folder
    under the neutral root. run_stirl4.Agent.send reads self.cwd and os.environ at call time, so nothing frozen is
    edited. The folder is noted beside the agent's events file (<name>_cwd.json), so a resumed conversation finds it."""
    base = R.Agent
    if getattr(base, "_isolated", False): return
    root = os.environ[CWD_ROOT_ENV]
    class IsolatedAgent(base):
        _isolated = True
        def __init__(self, name, run_dir, *a, **k):
            super().__init__(name, run_dir, *a, **k)
            if self.model not in MODELS and self.model not in MODELS.values(): raise ValueError(f"model {self.model!r} is not one of the study's models")
            self.model = MODELS.get(self.model, self.model)
            old, note = self.cwd, os.path.join(run_dir, f"{name}_cwd.json")
            cwd = json.load(open(note))["cwd"] if os.path.exists(note) else os.path.join(root, uuid.uuid4().hex)
            os.makedirs(cwd, exist_ok=True); self.cwd = cwd
            if not os.path.exists(note):
                jdump({"agent": name, "cwd": cwd, "system_prompt_file": self.spf, "not_used": os.path.basename(old),
                       "why": "neutral working folder: outside any git repository, no PMID or label in its path; the empty cwd_ folder beside this note is not used"}, note)
    R.Agent = IsolatedAgent

def setup_isolation(dry):
    """Choose the neutral root, check that it lies outside the project and in no git repository, switch the CLI's memory
    off, and drop the two host variables that carry the account's e-mail address and a session folder."""
    root = os.path.abspath(f"{R.EV}/_agent_cwd" if dry else os.environ.get(CWD_ROOT_ENV) or CWD_ROOT); os.makedirs(root, exist_ok=True)
    if not dry:
        repo, project = in_git_repo(root), os.path.dirname(os.path.dirname(PROJECT_EV))
        if repo: sys.exit(f"the agents' working folder {root} lies inside the git repository {repo}; set {CWD_ROOT_ENV} to a folder outside any repository")
        if os.path.commonpath([os.path.realpath(root), os.path.realpath(project)]) == os.path.realpath(project): sys.exit(f"the agents' working folder {root} lies inside the project; set {CWD_ROOT_ENV} to another folder")
        if re.search(r"\d{4,}", root): sys.exit(f"the agents' working folder {root} holds a number; choose a path that names nothing")
    os.environ[CWD_ROOT_ENV] = root
    os.environ["CLAUDE_CODE_DISABLE_AUTO_MEMORY"] = "1"
    os.environ["CLAUDE_CODE_DISABLE_ADVISOR_TOOL"] = "1"      # the CLI otherwise offers a tool that asks a newer model than the study's
    removed = [k for k in HOST_ENV_REMOVED if os.environ.pop(k, None) is not None]
    isolate_agents()
    return {"agent_cwd_root": root, "auto_memory": "CLAUDE_CODE_DISABLE_AUTO_MEMORY=1 set for every call",
            "host_variables_removed": removed, "started_inside_a_claude_code_session": bool(os.environ.get("CLAUDECODE")),
            "claude_variables_present": sorted(k for k in os.environ if k.startswith("CLAUDE"))}

def extra_block():
    """--block-pmid: further records that the capped PubMed tool never returns to an agent, for example a published
    protocol paper of the same review, whose abstract carries the registration number. run_stirl4.mcp_config writes
    its pmid argument into BLOCK_PMIDS, a comma-separated list, so this wrapper adds to that list; no frozen script
    is edited. The counts made by code (run_strands.PM) are not changed."""
    extra = [p for p in os.environ.get(BLOCK_ENV, "").split(",") if p]
    base = R.mcp_config
    if extra and not getattr(base, "_extra_block", False):
        def mcp_config(run_dir, pmid, cap): return base(run_dir, ",".join([pmid] + extra), cap)
        mcp_config._extra_block = True; R.mcp_config = mcp_config
    return extra

def session_ids(events_file):
    ids = []
    if os.path.exists(events_file):
        for line in open(events_file, errors="replace"):
            try: s = json.loads(line).get("session_id")
            except ValueError: continue
            if s and s not in ids: ids.append(s)
    return ids

def memory_index_lines():
    """The entries of the memory index the CLI keeps for this project or a folder above it, for the check only: they are
    compared by code and copied nowhere. None on file: only the CLI's own heading of a memory block is looked for."""
    base, d, out = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude"), PROJECT_EV, set()
    while len(d) > 1:
        f = f"{base}/projects/{re.sub(r'[^A-Za-z0-9]', '-', d)}/memory/MEMORY.md"
        if os.path.exists(f): out |= {l.strip() for l in open(f, errors="replace") if len(l.strip()) >= 40}
        d = os.path.dirname(d)
    return out

def cli_additions(sid, own_messages, own_prompt):
    """What the CLI's session record shows as sent besides our own messages: [(kind, text)] and the number of records.
      attachments          the 'attachment' entries as put into the conversation (environment, model, instruction and
                           memory files, session context, date, reminders)
      request, system      the system blocks of the API request other than our own system prompt
      request, tools       the tool names and descriptions of the API request
      request, message     text blocks in a user or system message of the API request that are not our own message
    Replies of the model and results of the PubMed tools are not additions of the CLI and are left out."""
    base = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude"); out, n = [], 0
    own = {m.strip() for m in own_messages}
    def add(kind, text):
        text = str(text)
        for o in [own_prompt.strip()] + sorted(own, key=len, reverse=True):
            if o and o in text: text = text.replace(o, "[our own text]" if len(o) > 20 else o)
        if text.strip() in ("", "[our own text]") or text.strip() in own: return
        if not any(text.strip() in x for _, x in out): out.append((kind, text))
    for f in glob.glob(f"{glob.escape(base)}/projects/*/{sid}.jsonl"):
        n += 1
        for line in open(f, errors="replace"):
            if '"attachment"' not in line and '"api-request-' not in line: continue
            try: rec = json.loads(line)
            except ValueError: continue
            if rec.get("type") == "attachment":
                att = rec.get("attachment") if isinstance(rec.get("attachment"), dict) else {}
                kind, rend = str(att.get("type")), rec.get("rendered")
                text = ("\n".join(c.get("content", "") if isinstance(c, dict) else str(c) for c in rend) if isinstance(rend, list) else rend if isinstance(rend, str) else "")
                if not text and kind in CONTEXT_KINDS: text = json.dumps(att, ensure_ascii=False)   # no rendered text recorded: read the entry itself
                if text: add(f"attachment: {kind}", text)
            elif rec.get("type") == "api-request-shape":
                sh = rec.get("shape") if isinstance(rec.get("shape"), dict) else {}
                for b in sh.get("system") or []: add("request, system", b.get("text", "") if isinstance(b, dict) else b)
                if sh.get("tools"): add("request, tools", json.dumps(sh["tools"], ensure_ascii=False))
            elif rec.get("type") == "api-request-blob":
                m = rec.get("message") if isinstance(rec.get("message"), dict) else {}
                if m.get("role") not in ("user", "system"): continue
                c = m.get("content"); c = [{"type": "text", "text": c}] if isinstance(c, str) else c or []
                for b in c:
                    if isinstance(b, dict) and b.get("type") == "text": add("request, message", b.get("text", ""))
    return out, n

def cli_context(agent_dir, name, pmid, label, ids, save_to=None, packet=""):
    """What the CLI added to one agent's conversations (cli_additions), checked and copied. Hits: the review's own
    PMID, the run label, an identifier of the published review, instruction files or text of the memory index."""
    evf = f"{agent_dir}/{name}_events.jsonl"; sids = session_ids(evf); sent = []
    for line in (open(evf, errors="replace") if os.path.exists(evf) else []):
        try: sent.append(str(json.loads(line).get("sent", "")))
        except ValueError: continue
    nf = f"{agent_dir}/{name}_cwd.json"; note = json.load(open(nf)) if os.path.exists(nf) else {}
    spf = note.get("system_prompt_file"); prompt = open(spf, errors="replace").read() if spf and os.path.exists(spf) else ""
    texts, records, with_record = [], 0, 0
    for sid in sids:
        if not re.fullmatch(r"[0-9a-fA-F]{8}-[0-9a-fA-F-]{27}", sid): continue         # a CLI session id; the dry-run fakes have none
        a, n = cli_additions(sid, sent, prompt); texts += [x for x in a if x not in texts]; records += n; with_record += n > 0
    full = "\n".join(x for _, x in texts); hits = []
    wd = sorted(set(w.strip() for w in re.findall(r"Primary working directory: ([^\n]+)", full)))
    memory = any(k == "attachment: instructions" for k, _ in texts) or any(m in full for m in MEMORY_MARKS) or any(l in full for l in memory_index_lines())
    if pmid and has_number(full, pmid): hits.append(OWN_PMID)
    if label and re.search(rf"(?<![A-Za-z0-9]){re.escape(label)}(?![A-Za-z0-9])", full): hits.append("the run label")
    if any(k == "request, tools" and re.search(r'"name": "[^"]*advisor', x) for k, x in texts): hits.append("a tool that asks another model (advisor)")
    if memory: hits.append("instruction files or text of the memory index of the investigator's workspace")
    if ids: hits += [h for h in ident_hits(full, ids, packet)[0] if h not in hits]
    limits = (["the account's e-mail address"] if EMAIL.search(full) else []) \
        + [f"the real date ({x})" for x in sorted(set(re.findall(r"Today's date is (\d{4}-\d{2}-\d{2})", full)))] \
        + sorted({"the CLI's scratchpad path, " + ("made from the neutral folder, so it names nothing" if wd and any(re.sub(r"[^A-Za-z0-9]", "-", w) in p for w in wd) else "of another session")
                  for p in re.findall(r"Scratchpad directory: (\S+)", full)})
    shown = "\n\n".join(f"[{k}]\n" + EMAIL.sub("[e-mail removed]", x) for k, x in texts)
    out = {"agent": name, "conversations": len(sids), "session_records": records, "verified": bool(sids) and with_record == len(sids),
           "kinds": sorted({k for k, _ in texts}), "chars": len(full), "working_directory": wd,
           "working_directory_is_the_neutral_folder": bool(wd and note.get("cwd")) and all(os.path.realpath(w) == os.path.realpath(note["cwd"]) for w in wd),
           "hits": hits, "known_limits": limits, "copy_sha256": sha_text(shown) if texts else None}
    if save_to and texts:
        os.makedirs(os.path.dirname(save_to), exist_ok=True); open(save_to, "w").write(shown); out["copy"] = os.path.relpath(save_to, os.path.dirname(os.path.dirname(save_to)))
    return out

def context_audit(run_dir, shadow, pmid, label, ids, dry, save=True, packet=""):
    """cli_context for every agent of the run that has an events file (dialogue, builder, panel). The copies go to
    <run_dir>/cli_context/, their sha256 into the manifest."""
    if dry: return {"checked": False, "why": "dry run: the fakes start no CLI conversation", "hits": [], "flags": [], "known_limits": []}
    ev = sorted(glob.glob(f"{run_dir}/*_events.jsonl")) + (sorted(glob.glob(f"{shadow}/runs/*/**/*_events.jsonl", recursive=True)) if shadow else [])
    agents, hits, limits, unverified = {}, [], set(), []
    for f in ev:
        name = os.path.basename(f)[:-len("_events.jsonl")]; d = os.path.dirname(f)
        key = name if d == run_dir else "builder/" + os.path.relpath(d, shadow).split(os.sep, 2)[-1] + "/" + name
        c = cli_context(d, name, pmid, label, ids, f"{run_dir}/cli_context/{key.replace('/', '__')}.txt" if save else None, packet); agents[key] = c
        hits += [{"agent": key, "what": h} for h in c["hits"]]; limits |= set(c["known_limits"])
        if c["verified"] and not c["working_directory_is_the_neutral_folder"]: hits.append({"agent": key, "what": "another working folder than the neutral one, or none on record"})
        if not c["verified"]: unverified.append(key)
    return {"checked": True, "source": RECORD_NOTE, "agents": agents, "hits": hits, "known_limits": sorted(limits), "not_verified": unverified, "flags": ["cli_context_not_verified"] if unverified else []}


# ---------------------------------------------------------------- builder configuration

def step8_stage(cfg): return next((s for s in cfg["stages"] if s.get("name") == "step8"), cfg["stages"][-1])

def step8_switches(cfg): return step8_stage(cfg).get("args", []) + step8_stage(cfg).get("switches", [])

LIMIT_TEXTS = {"applied": ["{N}", "{left}", "{n}"], "reader_records": ["{named}", "{n}", "{pmids}"], "question": ["{N}", "{left}"], "not_applied": ["{quote}"], "not_settled": [], "size": ["{N}"], "logic_applied": [], "logic_not_applied": []}   # report.review_limit, and what code fills in

def documents_file(cfg):
    """The answer to the packet question, relative to runs/<pmid>, when the step 8 stage leaves out the records that PubMed
    labels "Review" (--no-reviews, --documents LABEL of step8_v9.py); None when it does not."""
    sw = step8_switches(cfg)
    if "--no-reviews" not in sw: return None
    i = sw.index("--documents") + 1 if "--documents" in sw else len(sw)
    return (sw[i] if i < len(sw) else "documents_v9") + "/documents.json"

def use_tool(cfg):
    """The assistant's PubMed tool: the file the configuration names (assistant_pubmed_tool), or the tool of the versions before eval-c9.
    The search readers and the other agents of the builder keep their own tool set; their scripts set it."""
    f = cfg.get("assistant_pubmed_tool") or R.TOOLSETS["v2"][0]
    if f not in [t[0] for t in R.TOOLSETS.values()]: R.TOOLSETS["v3"] = (f, R.TOOLSETS["v2"][1])
    R.TOOLSET = next(k for k, t in R.TOOLSETS.items() if t[0] == f)

LAYOUT_TEXTS = {"one_line": [], "one_concept": [], "concepts": ["{k}"], "limits_follow": [], "edit": []}   # report.layout, and what code fills in

def layout_text(t, k, lines):
    """What the lines of the string are, in words: k concepts first, then filters and limits, if there are any."""
    if lines == 1: return t["one_line"]
    return (t["concepts"].format(k=k) if k > 1 else t["one_concept"]) + (t["limits_follow"] if lines > k else "") + ". " + t["edit"]

def near_values(cfg):
    """(value of --near, value of --near-limit) in the step 8 stage; 0 for a switch that is not there."""
    sw = step8_switches(cfg); get = lambda n: float(sw[sw.index(n) + 1]) if n in sw and sw.index(n) + 1 < len(sw) else 0.0
    return get("--near"), get("--near-limit")

def sure_value(cfg):
    """The value of --limit-sure in the step 8 stage; 0 when it is not there."""
    sw = step8_switches(cfg); return float(sw[sw.index("--limit-sure") + 1]) if "--limit-sure" in sw and sw.index("--limit-sure") + 1 < len(sw) else 0.0

def protect_value(cfg):
    """The value of --protect-share in the step 8 stage (step8_v11.py, the rule on protected terms); 0 when it is not there."""
    sw = step8_switches(cfg); return float(sw[sw.index("--protect-share") + 1]) if "--protect-share" in sw and sw.index("--protect-share") + 1 < len(sw) else 0.0

CIT_ALL_WORDS = "a limit that loses no test record at all also passes this test when at least {min_citation} of all test records came that way"   # report.narrowing_rule with --cit-all (step8_v11.py, eval-c19)
WRITTEN = {"--spelling": ("spelling", "other_forms"), "--covered": ("covered", "covered_terms")}   # switch of the step 8 script (version 10): its key in the result, its sentence in the report

def rules_switched_on(cfg):
    """The rules the --rules switch of the step 8 stage turns on. A keyword of the script (frozen, all) is read
    from the script's own line 'FROZEN = (...)' or 'RULES = (...)'; when it cannot be read, the run is refused,
    because the builder report could not be checked against the rule sentences before the run is paid for."""
    st = step8_stage(cfg); sw = st.get("switches", [])
    if "--rules" not in sw or sw.index("--rules") + 1 >= len(sw): return []
    rules = sorted({r.strip().lower() for r in sw[sw.index("--rules") + 1].split(",") if r.strip()})
    if rules == ["none"]: return []
    if all(re.fullmatch(r"r\d+", r) for r in rules): return rules
    name = {"frozen": "FROZEN", "all": "RULES"}.get(rules[0]) if len(rules) == 1 else None
    m = name and re.search(rf"^{name} = \(([^)]*)\)", open(f"{HERE}/{st['script']}").read(), re.M)
    if not m: sys.exit(f"{cfg.get('_path', 'builder configuration')}: --rules {','.join(rules)} cannot be read as a list of rules from {st['script']}; name the rules in the switch")
    return sorted(re.findall(r"r\d+", m.group(1)))

def load_config(path):
    cfg = json.load(open(path))
    for k in ("labels", "stages", "step8_result", "arm_a_label", "report"):
        if k not in cfg: sys.exit(f"{path}: missing '{k}'")
    for k in ("strands", "elements", "step8"):
        if k not in cfg["labels"]: sys.exit(f"{path}: labels.{k} is missing")
    for l in list(cfg["labels"].values()) + [cfg["arm_a_label"]] + ([cfg["arm_a_repeat_label"]] if cfg.get("arm_a_repeat_label") else []):
        check_label(l, f"{path}: label")
    for k in ("written_for", "thresholds", "test_set_use", "found_note", "narrowing_rule", "pruning_rule", "design_filter", "rule_sentences"):
        if k not in cfg["report"]: sys.exit(f"{path}: report.{k} is missing (the sentences of the builder report that state the builder's rules)")
    cfg["_path"] = os.path.abspath(path); on, wf = rules_switched_on(cfg), cfg["report"]["written_for"]
    if wf.get("script") != step8_stage(cfg).get("script") or sorted(wf.get("rules") or []) != on:
        sys.exit(f"{path}: the report sentences were written for {wf.get('script')} with rules {wf.get('rules')}, and the step 8 stage runs {step8_stage(cfg).get('script')} with rules {on}; rewrite the sentences with the stage")
    miss = [r for r in on if r not in cfg["report"]["rule_sentences"]]
    if miss: sys.exit(f"{path}: the step 8 stage switches on {miss}, and report.rule_sentences has no plain sentence for them; the builder report could not describe the string")
    lim, docs = cfg["report"].get("review_limit"), documents_file(cfg)
    if docs and not lim: sys.exit(f"{path}: the step 8 stage leaves out records labelled 'Review' (--no-reviews), and report.review_limit has no sentences for this limit; the builder report could not describe the string")
    if lim and not docs: sys.exit(f"{path}: report.review_limit has sentences for a limit on records labelled 'Review', and the step 8 stage does not switch it on (--no-reviews); the builder report would describe a limit that is not there")
    if docs:
        bad = [f"{k} (to fill in: {', '.join(p) or 'nothing'})" for k, p in LIMIT_TEXTS.items() if not isinstance(lim.get(k), str) or sorted(set(re.findall(r"\{[^{}]*\}", lim[k]))) != p]
        if bad: sys.exit(f"{path}: report.review_limit: missing, or with other places to fill in: {'; '.join(bad)}")
        if docs not in [fill(st.get("skip_if") or "", cfg, "") for st in cfg["stages"][:cfg["stages"].index(step8_stage(cfg))]]: sys.exit(f"{path}: the step 8 stage reads {docs}, and no stage before it writes that file")
    nt, share = cfg["report"].get("near_terms"), near_values(cfg)
    if bool(nt) != bool(share[0]): sys.exit(f"{path}: report.near_terms and the switch --near of the step 8 stage go together, and one of them is missing; the builder report could not describe the string")
    if float(cfg["report"]["thresholds"].get("max_sure_loss") or 0) != sure_value(cfg) or bool(sure_value(cfg)) != ("{max_sure_loss}" in cfg["report"]["narrowing_rule"]):
        sys.exit(f"{path}: the switch --limit-sure of the step 8 stage, report.thresholds.max_sure_loss and the sentence on it in report.narrowing_rule go together; the builder report could not describe the limits")
    ps = protect_value(cfg)
    if float(cfg["report"]["thresholds"].get("protect_share") or 0) != ps or (f"at least {ps * 100:g}% of the records" in cfg["report"]["pruning_rule"]) != bool(ps) or ("A protected term is tested" in cfg["report"]["pruning_rule"]) != bool(ps):
        sys.exit(f"{path}: the switch --protect-share of the step 8 stage, report.thresholds.protect_share and the sentence on it in report.pruning_rule ('A protected term is tested ... at least {ps * 100:g}% of the records') go together; the builder report could not describe the terms")
    if nt and re.search(r"\{[^{}]*\}", nt): sys.exit(f"{path}: report.near_terms holds a place to fill in; it is printed as it stands")
    if (CIT_ALL_WORDS in cfg["report"]["narrowing_rule"]) != ("--cit-all" in step8_switches(cfg)): sys.exit(f"{path}: the switch --cit-all of the step 8 stage and the sentence on it in report.narrowing_rule ('{CIT_ALL_WORDS}') go together, and one of them is missing; the builder report could not describe the limits")
    sh = cfg["report"].get("shared_terms")
    if bool(sh) != ("--shared" in step8_switches(cfg)): sys.exit(f"{path}: report.shared_terms and the switch --shared of the step 8 stage go together, and one of them is missing; the builder report could not describe the string")
    if sh and re.search(r"\{[^{}]*\}", sh): sys.exit(f"{path}: report.shared_terms holds a place to fill in; it is printed as it stands")
    for sw, (_, k) in WRITTEN.items():
        t = cfg["report"].get(k)
        if bool(t) != (sw in step8_switches(cfg)): sys.exit(f"{path}: report.{k} and the switch {sw} of the step 8 stage go together, and one of them is missing; the builder report could not describe the string")
        if t and re.search(r"\{[^{}]*\}", t): sys.exit(f"{path}: report.{k} holds a place to fill in; it is printed as it stands")
    tool = cfg.get("assistant_pubmed_tool")
    if tool and tool not in (cfg.get("stage_sha256") or {}): sys.exit(f"{path}: assistant_pubmed_tool {tool} must be pinned in stage_sha256")
    lay = cfg["report"].get("layout")
    if "flat(" in open(f"{HERE}/{step8_stage(cfg)['script']}").read():
        bad = [k for k, p in LAYOUT_TEXTS.items() if not isinstance((lay or {}).get(k), str) or sorted(set(re.findall(r"\{[^{}]*\}", lay[k]))) != p]
        if bad: sys.exit(f"{path}: the step 8 script writes one part per line, and report.layout has no right sentence for: {', '.join(bad)}")
    if "--test-answer" in step8_switches(cfg): sys.exit(f"{path}: --test-answer is for tests of the step 8 script only")
    bad = [c for c in cfg.get("shadow_copies", []) if c not in ALLOWED_SHADOW_COPIES]
    if bad: sys.exit(f"{path}: shadow_copies may only name {sorted(ALLOWED_SHADOW_COPIES)}; refused: {bad}")
    cfg["_path"], cfg["_sha256"] = os.path.abspath(path), R.sha(path)
    return cfg

def fill(s, cfg, pmid):
    return s.format(pmid=pmid, strands=cfg["labels"]["strands"], elements=cfg["labels"]["elements"], step8=cfg["labels"]["step8"])

def stage_argv(st, cfg, pmid):
    return [fill(x, cfg, pmid) for x in st.get("args", []) + st.get("switches", [])]

def pipeline_check(cfg):
    """Every stage of the configuration must be a whole line of the pipeline script, same arguments and same order,
    alone or behind the guard '[ -s "$RUNS/<skip_if>" ] ||' of its own output, and the script may hold no further
    python3 or cp line. Returns None when no pipeline script is named, else {"match", "missing", "not_in_configuration", "guards"}."""
    name = cfg.get("pipeline_script")
    if not name: return None
    lines = [" ".join(re.sub(r"[\"']", "", l).split()) for l in open(f"{HERE}/{name}")]; pos, missing, guards, used = 0, [], [], set()
    for st in cfg["stages"]:
        if st.get("copy"):
            a, b = (fill(x, cfg, "$P") for x in st["copy"]); want = f"cp $RUNS/{a} $RUNS/{b}"
        else:
            want = " ".join(["python3", st["script"]] + stage_argv(st, cfg, "$P"))
        guard = f"[ -s $RUNS/{fill(st['skip_if'], cfg, '$P')} ] || "
        i = next((j for j in range(pos, len(lines)) if lines[j] in (want, guard + want)), None)
        if i is None:
            near = next((l for l in lines[pos:] if (st.get("script") or "cp $RUNS") in l), None)
            missing.append({"stage": st["name"], "wanted": want, "guard_wanted": guard.strip(), "nearest_line_in_script": near})
        else:
            guards.append({"stage": st["name"], "guard": "as in the script" if lines[i].startswith("[") else
                           "none in the script (it always runs the stage); here the stage is skipped when its output exists, for the resume"})
            pos = i + 1; used.add(i)
    extra = [l for j, l in enumerate(lines) if j not in used and re.match(r"(?:\[ -s \S+ \] \|\| )?(?:python3?|cp|sh|bash) ", l)]
    return {"pipeline_script": name, "sha256": R.sha(f"{HERE}/{name}"), "match": not missing and not extra, "missing": missing, "not_in_configuration": extra, "guards": guards}

def thresholds_check(cfg):
    """The narrowing thresholds the report states (configuration) against the constants of the step 8 script."""
    st = step8_stage(cfg); th = cfg["report"]["thresholds"]
    m = re.search(r"^MIN_CUT, MAX_LOSS, MIN_CIT\b[^=\n]*=\s*([0-9.]+),\s*([0-9.]+),\s*([0-9]+)", open(f"{HERE}/{st['script']}").read(), re.M)
    if not m: return {"verified": None, "why": f"{st['script']} has no line 'MIN_CUT, MAX_LOSS, MIN_CIT ... ='; the thresholds of the report are those of the configuration, unchecked"}
    got = {"min_cut": float(m.group(1)), "max_loss": float(m.group(2)), "min_citation": int(m.group(3))}
    return {"verified": all(float(th.get(k, -1)) == v for k, v in got.items()), "script": st["script"], "in_script": got, "in_configuration": th}

def kit_lists(version_dir):
    """name -> {sha256: [the SHA256SUMS files of the kit that list it]}"""
    listed = {}
    for f in (sorted(glob.glob(f"{version_dir}/eval/tools/**/SHA256SUMS", recursive=True)) if version_dir else []):
        for line in open(f):
            p = line.split()
            if len(p) == 2: listed.setdefault(p[1], {}).setdefault(p[0], []).append(os.path.relpath(f, version_dir))
    return listed

def script_hashes(cfg, version_dir, researcher=None):
    """sha256 of every script this run uses, and which hash lists of the kit (SHA256SUMS) hold that hash."""
    names = ["run_full.py", "compare_full.py", "run_panel.py", "run_stirl4.py", "capdate.py", "capped_pubmed_mcp.py", "eutils.py", "run_strands.py",
             "merge_v4.py", "run_multi.py", "score_run.py"] + [st["script"] for st in cfg["stages"] if st.get("script")]
    if cfg.get("pipeline_script"): names.append(cfg["pipeline_script"])
    listed, out, pins = kit_lists(version_dir), {}, cfg.get("stage_sha256") or {}
    for n in dict.fromkeys(names + list(pins)):                             # also a module that only the configuration names (similar_articles.py)
        p = f"{HERE}/{n}"
        if not os.path.exists(p): out[n] = {"sha256": None, "in_kit_list": None, **({"pinned_in_configuration": False, "missing": True} if n in pins else {})}; continue
        h = R.sha(p); where = listed.get(n, {}).get(h, [])
        out[n] = {"sha256": h, "in_kit_list": bool(where) if n in listed else None, "kit_lists": where}
        if n in pins: out[n]["pinned_in_configuration"] = pins[n] == h
    out["builder_config.json"] = {"sha256": cfg["_sha256"], "in_kit_list": None, "path": cfg["_path"]}
    if researcher: out[researcher] = {"sha256": R.sha(f"{DOCS}/{researcher}"), "in_kit_list": None}
    return out

def stage_pin_problems(cfg, hashes):
    """A hash pinned in the configuration (stage_sha256) must hold. When the configuration names no pipeline script
    there is no command check, so every stage script must then be pinned there or be listed by the kit."""
    out = [f"{n}: not the file pinned in stage_sha256 of the configuration" for n, v in hashes.items() if v.get("pinned_in_configuration") is False]
    if not cfg.get("pipeline_script"):
        for st in cfg["stages"]:
            v = hashes.get(st.get("script") or "", {})
            if st.get("script") and not (v.get("pinned_in_configuration") or v.get("in_kit_list")):
                out.append(f"{st['script']}: with no pipeline script named, it must be pinned in stage_sha256 of the configuration or listed in a SHA256SUMS of the kit")
    return out

def reserved_labels(cfg):
    L = cfg["labels"]
    return {cfg["arm_a_label"], cfg.get("arm_a_repeat_label"), L["strands"], L["elements"], L["step8"], L["strands"] + "_merged", "ensemble_v6", "ensemble_v7", "ensemble_v8", "ensemble_v9", "ensemble_v10", (documents_file(cfg) or "").split("/")[0]} - {None, ""}


# ---------------------------------------------------------------- hand-over (code only)

def element_key(element):
    e = element.lower().replace("\u2019", "'")
    if PROTOCOL_NAME.match(e.strip()): return "PR"
    hits = sorted((e.find(w), k) for k, w in ELEMENTS if w in e and k != "PR")   # the word protocol in another element's name changes nothing
    if hits: return hits[0][1]
    return "S7" if any(w in e for w in STEP7_WORDS) else "PR" if "protocol" in e else "OTHER"

def parse_certify(text):
    """Every CERTIFY line of one researcher message: CERTIFY <element> | <decision> | reason: <reason> | <name>, <role>.
    Returns (lines, unparsed). A line whose decision or reason is a blank to fill in (underscores, "<reason>") is a
    quoted or rejected draft, not a certification: it goes to unparsed, marked [placeholder]."""
    lines, bad = [], []
    for chunk in CERT_SPLIT.split(text)[1:]:
        chunk = re.sub(r"^[\s*_:`]+", "", chunk)                         # "**CERTIFY** Review Objective", "CERTIFY: Review Objective"
        segs = [s.strip() for s in chunk.split("|")]
        ri = next((j for j, s in enumerate(segs) if re.match(r"reason\s*:", s, re.I)), None)
        if ri is None or ri < 2 or ri + 1 >= len(segs):
            bad.append("[unreadable] CERTIFY " + chunk[:200]); continue
        element = segs[0].strip(" *`_\"'")
        decision = " | ".join(segs[1:ri]).strip()
        reason = re.sub(r"^reason\s*:\s*", "", segs[ri], flags=re.I).strip()
        by = segs[ri + 1].split("\n")[0].strip(" *`_\"'")
        if PLACEHOLDER.fullmatch(reason.strip("\"'* ")) or PLACEHOLDER.fullmatch(decision.strip("\"'* ")):
            bad.append("[placeholder] CERTIFY " + chunk[:200]); continue
        lines.append({"key": element_key(element), "element": element, "decision": decision, "reason": reason,
                      "certified_by": by})
    return lines, bad

def unread_certify(text, key):
    """A complete CERTIFY line for this element that the rule above does not read (for example inside a table row or after
    a quote mark). It is never used as a certification; the hand-over stops on one, because the decision may be newer."""
    read = {m.end() for m in CERT_SPLIT.finditer(text)}
    for m in CERT_WORD.finditer(text):
        tail = text[m.end():].split("\n")[0]
        if m.end() not in read and element_key(tail.split("|")[0]) == key and tail.count("|") >= 2 and re.search(r"\|\s*\W*reason\W*:", tail, re.I):
            r = re.search(r"reason\W*:\s*([^|]*)", tail, re.I).group(1)
            if not PLACEHOLDER.fullmatch(r.strip("\"'* ")): return tail.strip()[:200]
    return None

def certifies_search(msg):
    """A complete CERTIFY Search Strategy line (decision, reason, name). The word in a sentence, an incomplete line, a
    placeholder or a quoted draft does not certify."""
    return any(l["key"] == "SS" for l in parse_certify(msg)[0])

def certifies_protocol(msg, step):
    """A complete CERTIFY line for the protocol: by its name, or by a name that holds the word when the assistant's last step was 11 or later. Before that,
    such a name ("Protocol methods" at Step 10) is a part of the methods. Returns True, False without a line, or None for such a part."""
    pr = [l for l in parse_certify(msg)[0] if l["key"] == "PR"]
    if not pr: return False
    return True if (step or 0) >= 11 or any(PROTOCOL_NAME.match(l["element"].lower().strip()) for l in pr) else None

def names_uncertified(msg, key="SS", name="search strategy"):
    """The message has the word CERTIFY beside the element, but holds no complete line for it (flagged, not counted)."""
    return key not in {l["key"] for l in parse_certify(msg)[0]} and bool(re.search(rf"CERTIFY\W{{0,6}}(?:the )?{name}", msg, re.I) and CERT_WORD.search(msg))

def certified_lines(tr, upto=None):
    out, bad = [], []
    for i, rec in enumerate(tr, 1):
        if upto and i > upto: break
        if rec.get("role") != "researcher": continue
        text = rec.get("text", ""); ls, b = parse_certify(text)
        out += [dict(l, transcript_line=i) for l in ls]; bad += [{"transcript_line": i, "text": x} for x in b]
        if not ls and not b and CERT_WORD.search(text):                  # the word is there and nothing was read: say so
            m = CERT_WORD.search(text); bad.append({"transcript_line": i, "text": "[no line could be read] " + text[max(0, m.start() - 40):m.start() + 160]})
    return out, bad

def weak_decision(d):
    d = d.strip()
    if len(d) < MIN_DECISION: return f"it has {len(d)} characters"
    if len(d) < 160 and POINTER.search(d): return "it points back to a draft instead of stating the decision"
    return None

# The certified Research Question ends with numbered rules for screening, each with its mark: "(4) Designs: randomized trials
# only [accepted]; (5) Documents: primary studies only [recommended]". A recommended rule is applied at screening and never
# limits the search, so the builder must not see it.
BRACKETS = str.maketrans("\u3010\u3011\uff3b\uff3d{}\uff08\uff09", "[][][]()")   # other brackets count as these; the places in the text stay the same
RULE_MARK = re.compile(r"[*_`]*\[[^\[\]]{0,80}\][*_`]*|[*_`]*\([^()\n]{0,80}\)[*_`]*(?=\s*(?:[;.,|\n]|$))"
                       r"|\[[^\[\]\n;]{0,80}?recommend[^\[\]\n;]*|(?<=[\w)\"”])\s*[-\u2013\u2014,:]+\s*[*_`]*recommended[*_`]*(?=\s*(?:[;.\n]|$))", re.I)
RULE_NO = re.compile(r"(?<![A-Za-z0-9(])[*_`]*(?:\(\s*(\d{1,2})\s*\)|(?:rule|point)\s+(\d{1,2})\b[.:)]?|(\d{1,2})[.)](?=[*_`]*\s+[*_`]*[A-Za-z\"“]))[*_`]*", re.I)
RULE_WORDS = {1: "outcome", 2: "intervention|exposure|test|factor|compar", 3: "related|mixed|condition|population", 4: "design", 5: "document"}
RULE_HEAD = re.compile(r"rules for screening[*_`]*\s*[:.\u2013\u2014-]?[*_`]*", re.I)
LABEL = re.compile(r"(?:^|(?<=[\s;:.,|\])]))[*_`]*([A-Z][A-Za-z ,/]{2,40})[*_`]*:")

def mark_kind(x):
    """What a bracket or a word after a dash is: recommended, unread (it speaks of a recommendation in another form), accepted, corrected, not decided, or None (text of the rule)."""
    w = " ".join(re.findall(r"[a-z]+", x.lower())); square, closed = "[" in x, x.rstrip("*_` ")[-1:] in ("]", ")")
    if w == "recommended": return "recommended" if closed else "unread"
    if w in ("not decided", "undecided", "not yet decided"): return "not decided"
    if "recommend" in w.replace(" ", ""): return "unread" if square or re.match(r"(?:marked )?(?:as )?(?:both )?recommended(?: by (?:the )?(?:planning )?assistant| by stir| as | for now|$)", w) else None
    m = re.match(r"\W*(accepted|corrected)\b(?=\W*$|\s*[,;]|\s+by\b|\s+and (?:accepted|corrected)\b|\s+as (?:decided|drafted|shown|proposed)\b)", x, re.I)   # "[corrected for heart rate]" is text
    if m: return m.group(1).lower()
    return "unread" if square and re.match(r"(?:rec|suggest\w*|propos\w*|draft)\b", w) and len(w.split()) < 5 else None

def read_rules(q):
    """(marks, rules, heading) of a certified question: [(start, end, kind)], [(start, end of the number, number)] and the (start, end) of the
    words "Rules for screening". The hand-over and the counts of the Step 6 test (count6.py) read a line with this one function."""
    t = q.translate(BRACKETS); marks = [(m.start(), m.end(), mark_kind(m.group(0))) for m in RULE_MARK.finditer(t)]; marks = [m for m in marks if m[2]]
    marks = [m for m, n in zip(marks, marks[1:] + [None]) if not (m[2] == "unread" and n and n[2] in ("accepted", "corrected") and not re.search(r"\w", t[m[1]:n[0]]))]   # "[any WHO-recommended dose] [accepted]"
    head = RULE_HEAD.search(q); h = (head.start(), head.end()) if head else (0, 0)
    if not marks and not head: return [], [], h
    fits = lambda no, i: bool(re.search(RULE_WORDS.get(no, "(?!)"), label_near(q, i), re.I)); rules = []
    for m in RULE_NO.finditer(t, h[1]):                                  # a rule starts right after a mark or the heading, its label names its point, or its mark follows it; any other number is text of a rule
        no = int(next(g for g in m.groups() if g)); b = max([e for _, e, _ in marks if e <= m.start()] + [h[1]])
        if m.group(2) and any(b <= r[0] < m.start() for r in rules): continue                                              # "the outcomes of rule 1 [recommended]" ends the rule before it; it starts none
        if m.group(3) and re.search(r"[^\s;.:,\]|)*_`-]\s*$", t[:m.start()]): continue                                      # "aged 18. Next"
        if not re.search(r"\w", re.sub(r"\band\b", "", t[b:m.start()])) or fits(no, m.end()) or any(s >= m.end() and not re.search(r"\w", t[m.end():s]) for s, _, _ in marks): rules.append((m.start(), m.end(), no))
    for m in re.finditer(r"\w*recommend\w*", t[h[1]:], re.I):            # the word in any other form is a mark that cannot be read, unless the rule goes on to its own mark ("as recommended by the WHO [accepted]")
        s, e = m.start() + h[1], m.end() + h[1]; n = next((x for x in sorted(marks) if x[1] > s), None)
        if not n or n[0] > s and any(s < r[0] < n[0] for r in rules): marks.append((s, e, "unread"))
    return sorted(marks), rules, h

def label_near(q, i): return re.split(r"[:;\[\]\n]|\s[-\u2013\u2014]\s", q[i:i + 90])[0]      # what may be the label of the rule whose number ends at i

def screening_rules(q):
    """(the question for the builder, the rules changed, was every mark read, numbered rules without a mark). A rule marked recommended reads
    "not decided", with its number and label. Accepted and corrected rules stay and lose the mark. A mark that cannot be read, and
    the word "recommended" in any other form, turns every rule since the mark before it into "not decided". A marked part of the question
    itself, before the rules, reads "not decided" too. A question without marks comes back as it is."""
    marks, rules, (hs, h0) = read_rules(q)
    if not marks: return q, [], True, []
    fits = lambda no, s: bool(re.search(RULE_WORDS.get(no, "(?!)"), s, re.I))
    def blank(x):
        """The rule as "not decided", with its number, and with its label when that is a plain name of the point."""
        num, m = q[x[0]:x[1]].strip(" *_`"), re.match(r"[*_`\s]*([^:;\[\]\n]{2,60}?)[*_`]*\s*(?::|\s[-\u2013\u2014]\s)", q[x[1]:])
        plain = m and fits(x[2], label_near(q, x[1])) and not re.search(r"\b(?:only|no|not|any|all)\b|clud", m.group(1), re.I)
        return f"{num} {m.group(1)}: not decided" if plain else f"{num} not decided"
    out, pos, prev, changed, read, bare = "", 0, 0, [], True, []
    for s, e, k in marks:
        low = max(pos, prev, h0 if s >= h0 else 0); inside = [x for x in rules if prev <= x[0] < s]     # a mark before the rules belongs to the question part
        if k in ("recommended", "unread"):
            nxt = min([x[0] for x in rules if x[0] >= e] + [a for a, _, _ in marks if a >= e] + [hs] * (hs >= e) + [len(q)])
            if k == "recommended" and inside: cut = inside[-1:]; bare += inside[:-1]
            else: cut, read = inside, False
            if cut and not re.search(r"\w", q[cut[-1][1]:s]): tail = re.sub(r"[\s;.,|]*$", "", q[e:nxt])     # the mark stands before the words of its rule
            else:                                                         # words right after the mark speak of the same rule; another label starts something new, which stays
                tail = re.match(r"[^;\n.|]*", q[e:nxt]).group(0); lab = None if re.match(r"[\s*_`]*:", tail) else next((m for m in LABEL.finditer(tail) if not (cut and fits(cut[-1][2], m.group(1)))), None)
                tail = re.sub(r"[\s,]*$", "", tail[:lab.start()] if lab else tail)
            end = e + len(tail) if re.search(r"\w", tail) else e
            if cut: a, new = cut[0][0], "; ".join(map(blank, cut))
            else:                                                         # no number: from the last stop, in the question part from the last label
                a = max([low] + [i + 1 for i in (q.rfind(c, 0, s) for c in ";\n|") if i >= 0]); names = [m for m in LABEL.finditer(q, a, s) if m.group(1) != "Question"]
                if names and s < h0: a = names[-1].start()
                m = re.match(r"\s*(?:[*_`]*Question[*_`]*:[*_`]*\s*)?", q[a:s]); n = LABEL.match(q, a + m.end(), s); new = m.group(0) + (n.group(1) + ": " if n else "") + "not decided"
            out += q[pos:a]; new = "; " + new.strip() if a == pos and re.search(r"\w$", out) else new      # "trials [accepted] and cohorts [recommended]"
            out += new + (";" if re.match(r"[ \t]*[*_`]*\w", q[end:]) else ""); pos = end
            changed.append({"rule": new.strip(" ;"), "certified": q[a:end].strip(), "mark_read": k == "recommended" and bool(cut), **({"words_after_the_mark": tail.strip()} if end > e else {})})
        else:
            bare += inside[:-1]; body = q[max([low] + [x[1] for x in inside[-1:]]):s]; out += q[pos:s].rstrip()
            if k == "not decided" and not re.search(r"not (?:yet )?decided|undecided", body, re.I): out += " not decided" if not re.search(r"\w", body) or body.rstrip(" *_`").endswith(":") else ", not decided"
            pos = e
        prev = e
    bare += [x for x in rules if x[0] >= prev]
    return out + q[pos:], changed, read, [q[x[0]:x[1]].strip(" *_`") + " " + label_near(q, x[1]).strip(" *_`") for x in bare]

def recommended_in_question(question, changed, objective):
    """Words of a rule not passed on that still stand in the question part given to the builder and not in the certified objective: three in a row, or all that carry the meaning. A person reads them."""
    m = RULE_HEAD.search(question); part, known = (norm_words(x) for x in (question[:m.start()] if m else "", objective)); out = []
    runs = lambda w: {" ".join(w[i:i + 3]) for i in range(len(w) - 2)}
    for c in changed:
        w = norm_words(re.sub(r"^[^:]{0,70}:", "", RULE_MARK.sub(" ", c["certified"]))); main = [x for x in w if x not in "a an the of and or in on for with to by from only any no not is are be as at".split()]
        same = sorted(r for r in runs(w) if r in runs(part) and r not in runs(known)); out += same
        if not same and len(main) > 1 and set(main) <= set(part) and not set(main) <= set(known): out.append(" ".join(main))
    return list(dict.fromkeys(out))

def build_handover(tr, pmid, label, seam_line):
    lines, bad = certified_lines(tr, seam_line)
    last = {l["key"]: l for l in lines}                                  # the last line per element wins
    begin = next((i for i, r in enumerate(tr, 1) if r.get("kind") == "begin"), None)
    topic = next(((i, r["text"]) for i, r in enumerate(tr, 1) if begin and i > begin and r.get("role") == "researcher"), None)
    problems = []
    for k, n in (("RO", "Review Objective"), ("RQ", "Research Question")):
        if k not in last or not last[k]["decision"]: problems.append(f"no CERTIFY line for the {n} before the seam")
        else:
            for i, r in enumerate(tr[:seam_line], 1):
                if r.get("role") == "researcher" and i >= last[k]["transcript_line"] and unread_certify(r.get("text", ""), k):
                    problems.append(f"transcript line {i} holds a CERTIFY line for the {n} that the code cannot read, at or after the one it read"); break
        if k in last and weak_decision(last[k]["decision"]): problems.append(f"the certified {n} (transcript line {last[k]['transcript_line']}) cannot feed the builder: {weak_decision(last[k]['decision'])}")
    question, changed, read, bare = screening_rules(last["RQ"]["decision"]) if "RQ" in last else ("", [], True, [])
    fields = {} if problems else {"Review objectives": last["RO"]["decision"], "Review question": question}
    return {"pmid": pmid, "source_run": label, "written_by": "run_full.py build_handover (code, no agent)", "written_utc": R.now(),
            "seam": {"transcript_line": seam_line, "trigger": "first STIR-L4 reply with status line Step 8"},
            "topic": {"text": re.sub(r"^[^:\n]{1,60}\):\s*", "", topic[1]) if topic else None,
                      "status": "recorded at Step 1, not certified; not passed to the builder",
                      "transcript_line": topic[0] if topic else None},
            "certified": lines, "last_per_element": {k: v["transcript_line"] for k, v in last.items()},
            "unparsed_certify_text": bad,
            "builder_fields": fields, "recommended_not_passed": changed, "rule_marks_read": read, "rules_without_mark": bare, "recommended_words_in_question": recommended_in_question(question, changed, last["RO"]["decision"] if "RO" in last else ""),
            "not_passed_to_builder": ["the topic"] + sorted(k for k in last if k not in ("RO", "RQ")) +
                                     ["the queries logged in Steps 3 to 6 (pubmed_calls.jsonl)", "the protocol summary (packet)"],
            "problems": problems}

def write_shadow(shadow, pmid, label, fields, cfg, source_root):
    """The packet-shaped hand-over, and nothing else unless builder_config.json names it. Returns the list of inputs."""
    d = f"{shadow}/data/extraction/{pmid}"; os.makedirs(d, exist_ok=True)
    p = f"{d}/input_packet.json"
    jdump({"pmid": pmid, "source": f"hand-over from {label} (certified Review Objective and Research Question only)", "fields": fields}, p)
    inputs = [{"path": os.path.relpath(p, shadow), "sha256": R.sha(p), "written_by": "run_full.py write_shadow"}]
    for name in cfg.get("shadow_copies", []):
        assert name in ALLOWED_SHADOW_COPIES
        shutil.copy(f"{source_root}/data/extraction/{pmid}/{name}", f"{d}/{name}")
        inputs.append({"path": os.path.relpath(f"{d}/{name}", shadow), "sha256": R.sha(f"{d}/{name}"), "copied_from": f"data/extraction/{pmid}/{name}"})
    return inputs

def check_handover(shadow, pmid, ids=None, packet=""):
    """The specification's check of the hand-over: the existing packet check, the review's own PMID and any 7- or 8-digit
    number. Added: the own PMID in any grouping of its digits, disguised identifiers (OWN_LEAK), and the identifiers
    of the published review. Numbers written with separators (1,000,000) and database names that the packet check
    itself lets through (PubMed, Medline) do not count as hits."""
    keep = R.EV
    try: R.EV = shadow; text, hits = R.packet_text(pmid)
    finally: R.EV = keep
    extra = leak_hits(text, pmid)
    if ids: extra += [{"pattern": "identifier of the published review", "match": h} for h in ident_hits(text, ids, packet)[0] if h != OWN_PMID]
    return text, hits, extra


# ---------------------------------------------------------------- builder (frozen scripts, run unchanged)

BOOT = ("import os, sys, runpy; sys.path.insert(0, sys.argv[1])\n"
        "import run_full\n"
        "if os.environ.get('STIRL4_FULL_DRY') == '1': run_full.install_dry(os.environ.get('STIRL4_DRY_SCENARIO', 'ok'))\n"
        "run_full.isolate_agents(); run_full.extra_block(); run_full.ask_again()\n"
        "import run_stirl4 as R; R.EV = sys.argv[2]\n"
        "sys.argv = sys.argv[3:]; runpy.run_path(sys.argv[0], run_name='__main__')\n")

AGAIN = ("Your last message holds no JSON object that a program can read ({why}). Send the same answer once more, as one valid JSON object in a ```json fence. "
         "Every text value stands in double quotes, and a double quote inside a text value is written as \\\". Do not change the content.")
AGAIN_KEYS = {"frame": "concepts", "reader": "blocks", "optional": "elements"}   # the builder agents that answer in JSON, and the key each stage reads
AGAIN_TRIES = 3

def unreadable(name, text):
    """None when the reply of a builder agent holds the JSON object its stage reads (by run_strands.last_json, as the stage does), else the reason. None as well for every other agent."""
    key = AGAIN_KEYS.get(re.sub(r"\d+$", "", name))
    if key is None: return None
    import run_strands as S
    try: o = S.last_json(text)
    except Exception as e: return " ".join(str(e).split())[:160]
    return None if isinstance(o, dict) and key in o else f"no JSON object with the key {key}"

def ask_again():
    """In a builder process: when the reply of the framing step, a search reader or the narrowing step cannot be read, the same conversation is asked for the same answer again, up to three times.
    A reply that can be read goes on unchanged. Every message stands in the agent's events file, and builder.log says what happened. No frozen script is edited."""
    real = R.Agent.send
    def send(self, message, timeout=2400):
        text, res = real(self, message, timeout)
        for i in range(AGAIN_TRIES):
            why = unreadable(self.name, text)
            if why is None: break
            print(f"[{R.now()}] run_full: the reply of {self.name} cannot be read ({why}); asked again, {i + 1} of {AGAIN_TRIES}", flush=True)
            text, res = real(self, AGAIN.format(why=why), timeout)
        return text, res
    R.Agent.send = send

def child_env(dry):
    """The environment of a builder process: the neutral working root and the memory switch (set by
    setup_isolation), without the host variables, and with the dry-run switch only in a dry run."""
    env = {k: v for k, v in os.environ.items() if k not in ("STIRL4_FULL_DRY", "STIRL4_DRY_SCENARIO")}
    if dry: env.update(STIRL4_FULL_DRY="1", STIRL4_DRY_SCENARIO=DRY["scenario"])
    return env

def frozen(script, argv, shadow, logf, dry):
    """One frozen script, unchanged, in its own process, with run_stirl4.EV pointed at the shadow root."""
    logf.write(f"[{R.now()}] run_full: {script} {' '.join(argv)}  (run_stirl4.EV = {shadow})\n"); logf.flush()
    p = subprocess.run([sys.executable, "-c", BOOT, HERE, shadow, f"{HERE}/{script}", *argv], stdout=logf,
                       stderr=subprocess.STDOUT, cwd=HERE, env=child_env(dry))
    return p.returncode

def run_builder(cfg, shadow, pmid, log_path, dry):
    """The stages of the frozen pipeline, same order and arguments; a stage whose output exists is skipped."""
    runs = f"{shadow}/runs/{pmid}"; os.makedirs(runs, exist_ok=True); done = []
    with open(log_path, "a") as logf:
        for st in cfg["stages"]:
            out = f"{runs}/{fill(st['skip_if'], cfg, pmid)}"
            if os.path.exists(out) and os.path.getsize(out) > 0:
                logf.write(f"[{R.now()}] run_full: stage {st['name']} skipped, {os.path.relpath(out, shadow)} exists\n"); done.append([st["name"], "skipped"]); continue
            if st.get("copy"):
                a, b = (f"{runs}/{fill(x, cfg, pmid)}" for x in st["copy"])
                if not os.path.exists(a): raise Stop("builder_failed", f"builder stage {st['name']}: {os.path.relpath(a, shadow)} is missing")
                shutil.copy(a, b); logf.write(f"[{R.now()}] run_full: stage {st['name']}: copied\n"); done.append([st["name"], "copied"]); continue
            rc = frozen(st["script"], stage_argv(st, cfg, pmid), shadow, logf, dry)
            if rc != 0 or not (os.path.exists(out) and os.path.getsize(out) > 0):
                raise Stop("builder_failed", f"builder stage {st['name']} ({st['script']}) ended with code {rc}"
                           + ("" if rc else f" but wrote no {os.path.relpath(out, shadow)}") + "; see builder.log")
            done.append([st["name"], "run"])
    return done

def builder_paths(cfg, shadow, pmid):
    r, L = f"{shadow}/runs/{pmid}", cfg["labels"]
    return {"strands": f"{r}/{L['strands']}", "elements": f"{r}/{L['elements']}", "step8": f"{r}/{L['step8']}",
            "result": f"{r}/{L['step8']}/{cfg['step8_result']}", "final_plan": f"{r}/{L['step8']}/final_plan.txt",
            "documents": f"{r}/{documents_file(cfg)}" if documents_file(cfg) else None}

DOCUMENT_CALLS = 3                       # the calls of the packet question (N_CALLS of packet_documents.py)

def document_logs(bp):
    """name -> events file of every logged call of the packet question; empty when the configuration does not ask it."""
    d = glob.escape(os.path.splitext(bp["documents"])[0]) + "_calls" if bp.get("documents") else None
    return {os.path.basename(f)[:-len("_events.jsonl")]: f for f in sorted(glob.glob(f"{d}/documents*_events.jsonl"))} if d else {}

def readers_finished(bp):
    mf = f"{bp['strands']}/manifest.json"
    if os.path.exists(mf):
        n = json.load(open(mf)).get("readers_ok")
        if isinstance(n, int): return n
    return len(json.load(open(f"{bp['strands']}/readers.json")))

def input_check(bp, text):
    """The frame's logged input must be the hand-over text (the specification's assertion). The readers and the
    narrowing agent are checked the same way and reported with it. The calls of the packet question must have been sent
    this text and nothing else, and each of them must be on record."""
    frame_re = re.compile(r"PROTOCOL SUMMARY GIVEN BY THE TEAM:\n(.*)\n\nToday's date: [^\n]*\.\n\nFrame the search now\.", re.S)
    head = "PROTOCOL SUMMARY GIVEN BY THE TEAM:\n" + text + "\n\nToday's date: "
    def first_sent(f):
        if not os.path.exists(f): return None
        with open(f) as fh:
            line = fh.readline()
        return json.loads(line).get("sent") if line.strip() else None
    out = {"handover_sha256": sha_text(text), "agents": {}}
    s = first_sent(f"{bp['strands']}/frame_events.jsonl"); m = frame_re.fullmatch(s) if s else None
    out["agents"]["frame"] = {"logged": s is not None, "input_is_handover": bool(m and m.group(1) == text),
                              "input_sha256": sha_text(m.group(1)) if m else None}
    others = sorted(glob.glob(f"{bp['strands']}/reader*/reader*_events.jsonl")) + [f"{bp['elements']}/optional_events.jsonl"]
    for f in others:
        s = first_sent(f); name = os.path.basename(f).replace("_events.jsonl", "")
        out["agents"][name] = {"logged": s is not None, "input_is_handover": bool(s and s.startswith(head))}
    if bp.get("documents"):
        logs = document_logs(bp); counted = [t["name"] for c in json.load(open(bp["documents"]))["calls"] for t in c["tries"]]   # the tries the decision rests on
        counted += [f"documents{k}" for k in range(1, DOCUMENT_CALLS + 1) if not any(n.startswith(f"documents{k}_") for n in counted)]
        for name in sorted(set(logs) | set(counted)):
            sent = [json.loads(l).get("sent") for l in open(logs[name]) if l.strip()] if name in logs else []
            out["agents"][name] = {"logged": bool(sent), "input_is_handover": bool(sent) and all(x == text for x in sent)}
        out["documents_ok"] = all(v["input_is_handover"] for n, v in out["agents"].items() if n.startswith("documents"))
    out["ok"] = all(v["input_is_handover"] for v in out["agents"].values())
    out["frame_ok"] = out["agents"]["frame"]["input_is_handover"]
    return out

def brackets_balance(q):
    d, inq = 0, False
    for ch in q:
        if ch == '"': inq = not inq
        elif not inq and ch == "(": d += 1
        elif not inq and ch == ")":
            d -= 1
            if d < 0: return False
    return d == 0 and not inq

def _frac(s):
    m = re.fullmatch(r"(\d+)/(\d+)", str(s)); return (int(m.group(1)), int(m.group(2))) if m else (None, None)

def of_n(s):
    """'2/32' as '2 of 32'; anything else as it stands."""
    n, d = _frac(s); return f"{n} of {d}" if d is not None else "not measured"

def of_the(s):
    """'2/32' as '2 of the 32'; anything else as it stands."""
    n, d = _frac(s); return f"{n} of the {d}" if d is not None else "not measured"

PART = "judged on the part of the test records set aside for choosing limits"   # the builder's development records, in the words of the report

def limit_losses(decided, res):
    """What each tested limit loses of ALL test records that the joined blocks find, as (lost, of), from the builder's own record;
    None where the record does not hold it. The builder writes it (all_lost) for every limit but one to human studies. For that
    one it follows from two of its counts when it is the last limit added: the records the joined blocks find, less those the
    string with all limits finds."""
    tested, out = [d for d in decided if isinstance(d.get("cut"), (int, float))], []
    n = next((_frac(d["all_lost"])[1] for d in tested if d.get("all_lost")), None); left = res.get("test_records_found_by_narrowed_string")
    for i, d in enumerate(tested):
        x = _frac(d.get("all_lost"))
        if x[1] is None and n and isinstance(left, int) and d.get("added") and not any(y.get("added") for y in tested[i + 1:]): x = (n - left, n)
        out.append(x if x[1] is not None and x[0] >= (_frac(d.get("dev_lost"))[0] or 0) else None)
    return {id(d): x for d, x in zip(tested, out)}

def decision_words(d, th):
    """Why a proposed limit was added or not, from the builder's own record of the decision and the thresholds of the
    rule. The rule looks at one part of the test records, so a figure of that part is named as such. No rule code is
    printed: the assistant passes these words on to the team."""
    note = str(d.get("note") or "")
    if d.get("error"): return "NOT ADDED: PubMed returned an error for its words, so it could not be tested"
    if "trial filter is on" in note: return "NOT ADDED and not tested: the trial filter is already on, and only one study-design limit is used at a time"
    if "already in the string" in note: return "NOT ADDED again: the trial filter already carries this limit"
    if note.startswith("not tested: "): return "NOT ADDED and not tested: " + note[len("not tested: "):]
    if note: return "NOT ADDED: " + re.sub(r"\s*\(R\d[\d-]*\)", "", note).strip()
    cut, (l, n), (cl, cn) = d.get("cut"), _frac(d.get("dev_lost")), _frac(d.get("citation_dev_lost"))
    wide = _frac(d.get("citation_all_lost"))   # eval-c19: the records that came through reference lists among ALL test records, written only when the rule on them is on
    if d.get("added"):
        return (f"ADDED: it is a limit to human studies, and, {PART}, it loses none that the search still finds" if d.get("by") == "R7"
                else f"ADDED: it passes every test it has to pass. Test 3 was met over all test records: the limit loses none of them, and {wide[1]} of them came through reference lists" if d.get("by") == "R11-3" and wide[1] is not None
                else "ADDED: it passes every test it has to pass")
    why, part = [], []
    if isinstance(cut, (int, float)) and cut < th["min_cut"]: why.append(f"it removes {cut:.1%} of the records, less than the {th['min_cut']:.0%} that would justify a limit")
    if l is not None and l > th["max_loss"] * n: part.append(f"it loses {l} of {n}, more than {th['max_loss']:.0%}")
    if d.get("kind") != "humans" and cn is not None:
        none_lost = wide[1] is not None and _frac(d.get("all_lost"))[0] == 0   # then test 3 may be met over all test records
        if cn < th["min_citation"] and none_lost and wide[1] >= th["min_citation"]: pass
        elif cn < th["min_citation"] and none_lost: part.append(f"only {cn} came through reference lists, and only {wide[1]} of all test records, and at least {th['min_citation']} are needed to judge a limit")
        elif cn < th["min_citation"]: part.append(f"only {cn} came through reference lists, and at least {th['min_citation']} are needed to judge a limit")
        elif cl > max(1, int(th["max_loss"] * cn)): part.append(f"it loses {cl} of the {cn} that came through reference lists, more than the rule allows")
    if d.get("kind") != "humans" and th.get("max_sure_loss") and isinstance(d.get("upper90"), (int, float)) and d["upper90"] >= th["max_sure_loss"]:
        why.append(f"with this loss over all test records it may lose up to {d['upper90']:.0%} of the relevant records, and the rule allows less than {th['max_sure_loss']:.0%}")
    if d.get("kind") == "humans" and _frac(d.get("dev_lost_now"))[0]: part.append(f"it loses {of_the(d['dev_lost_now'])} that the search still finds")
    if part: why.append(f"{PART}: " + ", and ".join(part))
    if not why and isinstance(cut, (int, float)) and abs(cut - th["min_cut"]) <= 0.001: why.append(f"it removes just under {th['min_cut']:.0%} of the records")
    return "NOT ADDED: " + ("; ".join(why) if why else "the builder's files do not show which test it failed")

LIMIT_NAMES = {"population": "a limit on the population", "outcome": "a limit on the outcome", "design": "a limit on the study design", "humans": "a limit to human studies"}
CIT_ROUTE = re.compile(r"(^|[^a-z])(refs?|references?|citing|cited|citations?|similar|related|bibliograph\w*)([^a-z]|$)")   # as step8_v8.py (CIT)

def route_of(t):
    """How a reader found a test record, read as step8_v8.py reads it: citation, search or not stated."""
    k = str(t.get("route_type", "")).lower()
    if k in ("citation", "search"): return k
    return "citation" if CIT_ROUTE.search(str(t.get("route", "")).lower().replace("_", " ")) else "not stated"

def rule_facts(r, v8, num, res=None):
    """What each rule of the frozen builder did on this review, from the builder's own record (res: the whole step 8 result, for the line on main words)."""
    lst = lambda xs, n=12: "; ".join(xs[:n]) + (f"; and {len(xs) - n} more" if len(xs) > n else "")
    if r == "r82":
        out = []
        for x in v8.get("r82_text_anchors") or []:
            c = num.get(x.get("concept"), x.get("concept"))
            if not x.get("term"): out.append(f"{c}: no word had that support, so nothing was added")
            elif x.get("added"): out.append(f"{c}: {x['term']} was missing and was ADDED" + ("" if x.get("in_final_string", True) else ", and was removed again in part 6"))
            elif x.get("inside_chosen_term"):
                y, rr = x["inside_chosen_term"], res or {}
                if res is None or y in (rr.get("final_terms") or {}).get(x.get("concept"), []): out.append(f"{c}: {x['term']} is already covered by the broader {y}")
                else:   # the broader term is not in the final search: the main word is then not covered by it
                    cov = next((z[2] for z in ((rr.get("v10") or {}).get("r103_covered_terms") or {}).get("terms") or [] if list(z[:2]) == [x.get("concept"), y]), None)
                    cut = [x.get("concept"), y] in [list(z[:2]) for z in (v8.get("v7_pass_removed") or []) + [z for p in v8.get("r81_passes") or [] for z in p.get("removed") or []] + (rr.get("words_dropped_no_evidence") or [])]
                    out.append(f"{c}: {x['term']} was not added because the broader {y} was in the block, and {y} " + (f"is not written in the search because {cov} covers it" if cov else "was removed in part 6" if cut else "is not in the final search"))
            else:   # already in the block: say so when it is not in the final search, and why
                cut = [x.get("concept"), x["term"]] in [list(z[:2]) for z in (v8.get("v7_pass_removed") or []) + [y for p in v8.get("r81_passes") or [] for y in p.get("removed") or []]]
                final = ((res or {}).get("final_terms") or {}).get(x.get("concept"), []); read = lambda t: re.sub(r"[-\s]+", " ", t.replace('"', "").lower()).strip()   # as PubMed reads it
                form = next((z[1] for z in (res or {}).get("merged_forms") or [] if z[0] == x.get("concept") and x["term"] in z[2] and z[1] in final), None) or next((t for t in final if read(t) == read(x["term"])), None)   # merged into its other written form, or added again in another form
                noev = [x.get("concept"), x["term"]] in [list(z[:2]) for z in (res or {}).get("words_dropped_no_evidence") or []]
                out.append(f"{c}: {x['term']} was already in the block" + (", and is not written in the search because another term covers it" if x.get("left_out_as_covered") else "" if x.get("in_final_string") is not False else
                           f", and stands in the search as {form}" if form else ", and was removed in part 6" if cut or noev else ", and is not in the final search"))
        return "Here: " + ("; ".join(out) if out else "not recorded") + "."
    if r == "r83":
        f = v8.get("r83_trial_filter") or {}
        if not f.get("form_used"): return "Here: the question sets no trial design, so no trial filter was used and there was nothing to test."
        s = (f"Here, {PART}: the standard filter lost {f.get('dev_lost_by_fixed_filter')} of {f.get('dev_found_by_concept_blocks')} test records, so "
             + ("it was replaced by the wider one" + (f", which loses {f['dev_lost_by_form_used']}" if f.get("dev_lost_by_form_used") is not None else "") if f["form_used"] == "completed" else "it was kept"))
        n = len(f.get("design_elements_not_tested") or [])
        return s + (f". {n} further study-design limit{'s were' if n != 1 else ' was'} proposed and not tested" if n else "") + "."
    if r == "r84":
        w = [f"{x.get('term')} ({num.get(x.get('concept'), x.get('concept'))})" for x in v8.get("r84_words_kept") or [] if x.get("in_final_string", True)]
        return f"Here: {len(w)} word{'s were' if len(w) != 1 else ' was'} kept for this reason" + (": " + lst(w) if w else "") + "."
    if r == "r85":
        p = v8.get("v7_pass_test_records_protected") or {}
        return f"Here: all {p['dev'] + p['val']} test records that the search found before this step were protected." if isinstance(p.get("dev"), int) and isinstance(p.get("val"), int) else ""
    return ""

def near_lines(cfg, res, num, lst):
    """The line of part 6 on terms that stay because the records only they find resemble the test records; none when the configuration does not switch the rule on."""
    k = (res.get("v9") or {}).get("r92_near_terms_kept") or {}
    if not k or not cfg["report"].get("near_terms"): return []
    now = [list(x) for x in k.get("needed_in_the_final_string") or []]   # a test record needs them by now: not terms that no test record needs
    t = [f"{x[1]} ({num.get(x[0], x[0])}, {x[2]} record{'' if x[2] == 1 else 's'})" for x in sorted(k["terms"], key=lambda x: -x[2]) if [x[0], x[1]] not in now and x[1] in ((res.get("final_terms") or {}).get(x[0]) or [x[1]])]
    return ["- " + cfg["report"]["near_terms"] + f" Here: {len(t)} term{'' if len(t) == 1 else 's'}" + (": " + lst(t) if t else "") + "."]

def written_lines(cfg, res, num, lst):
    """Version 10, part 6: the other forms of a word that were added, and the terms left out because another term covers
    them. A result that was made with other switches refuses the report."""
    v10, sw, out = res.get("v10") if isinstance(res.get("v10"), dict) else {}, step8_switches(cfg), []
    for s, (key, _) in WRITTEN.items():
        if bool(v10.get(key)) != (s in sw): raise Stop("builder_report_refused", f"the step 8 result was made {'with' if v10.get(key) else 'without'} {s}, and the step 8 stage of the builder configuration has it switched {'on' if s in sw else 'off'}; no report was written")
    n = lambda k: f"{k} term{'' if k == 1 else 's'}"
    if v10.get("spelling"):
        t = [f"{x[1]} ({num.get(x[0], x[0])}, {x[2]} record{'' if x[2] == 1 else 's'}, beside {x[3]})" for x in v10["r102_other_forms"]["terms"]]
        out.append(f"- {cfg['report']['other_forms']} Here: {n(len(t))}" + (": " + lst(t) if t else "") + ".")
    if v10.get("covered"):
        t = [f"{x[1]} ({num.get(x[0], x[0])}, covered by {x[2]})" for x in v10["r103_covered_terms"]["terms"]]
        out.append(f"- {cfg['report']['covered_terms']} Here: {n(len(t))}" + (": " + lst(t) if t else "") + ".")
    return out

def shared_lines(cfg, res, num, th):
    """eval-c19, part 6: a term that satisfies two concepts at once (--shared of step8_v11.py), from the builder's own record
    (key v11_shared of the result). The sentence that states the rule comes from the configuration; code writes each case, the
    change that was tried, what it removed and lost, and whether it was made, in the words of a limit. A result made with
    another setting of the switch than the configuration has refuses the report."""
    on, rec = "--shared" in step8_switches(cfg), res.get("v11_shared")
    if bool(isinstance(rec, dict)) != on: raise Stop("builder_report_refused", f"the step 8 result was made {'with' if isinstance(rec, dict) else 'without'} --shared, and the step 8 stage of the builder configuration has it switched {'on' if on else 'off'}; no report was written")
    if not on: return []
    final, out = res.get("final_terms") or {}, []
    for k in sorted(rec.get("cases") or [], key=lambda k: bool(k.get("note"))):   # the cases that were tested come first: a case can be settled by a change that another line tells
        c, t, new = k["concept"], k["term"], k.get("new_term"); others = "; ".join(f"{u} ({num.get(o, o)})" for o, u in k.get("others") or [])
        if k.get("changed") and (t in final.get(c, []) or (new and new not in final.get(c, []))):
            raise Stop("builder_report_refused", f"the step 8 result records {t} as changed by the rule on terms that satisfy two concepts, and its final terms do not show the change; no report was written")
        tried = "The change would be" if k.get("note") else "Tried"   # a case with a note was not tried
        head = (f"{t} ({num.get(c, c)}), searched with its narrower headings, also finds every record of {others}. {tried}: the heading without its narrower headings, {new}." if new
                else f"{t} ({num.get(c, c)}) also stands in {num.get((k.get('others') or [[c]])[0][0], 'another concept')}. {tried}: the term taken out of {num.get(c, c)}.")
        if k.get("note"): out.append(f"- {head} NOT CHANGED and not tested: {str(k['note']).replace('not tested: ', '')}."); continue
        (g, n), cut = _frac(k.get("all_lost")), k.get("cut")
        meas = f" {'This removed' if k.get('changed') else 'When it was tested, this removed'} {cut:.1%} of the records ({k.get('records_before')} to {k.get('records_after')}). With it the search loses {g} of the {n} test records that the joined blocks find, a loss counted together with that of the limits of part 5."
        cn = _frac(k.get("citation_dev_lost"))[1]; via = bool(k.get("changed")) and cn is not None and cn < th["min_citation"] and _frac(k.get("citation_all_lost"))[1] is not None   # a change that was made with too few of these records in the part for choosing limits met test 3 over all test records; the builder writes no "by" for it
        why = decision_words({**k, "kind": "terms", "added": bool(k.get("changed")), **({"by": "R11-3"} if via else {})}, th)
        why = why.replace("would justify a limit", "would justify a change").replace("to judge a limit", "to judge a change").replace("the limit loses none", "the change loses none")   # the words of a limit, said of a change
        out.append(f"- {head}{meas} " + (why.replace("ADDED", "CHANGED", 1) if k.get("changed") else why.replace("NOT ADDED", "NOT CHANGED", 1)) + "."
                   + (f" With {t} as it was, the search would find {k.get('records_before')} records at this point, not {k.get('records_after')}. The terms of {num.get(c, c)} listed above as removed were tested before this change and were not tested again after it." if k.get("changed") else ""))
    return ["- " + cfg["report"]["shared_terms"] + f" Here: {len(out)} case{'' if len(out) == 1 else 's'}" + ("." if not out else ":")] + out

OWN_V10 = "- Never removed, because they are the team's own words, the main heading of a concept, or a main word that every search reader supported and that finds at least 90% of the test records of its concept: "   # the sentence of version 10

def protected_lines(res, own, num):
    """Part 6: what was done with the terms the builder protects, from the builder's own record (key v11 of the result).
    Without the rule on protected terms (no key v11) none of them is ever removed, and the sentence of version 10 is
    printed word for word. With the rule, a protected term is tested like any other term once it added the share of the
    records, unless it is the heading that matches its concept best, the main word of its concept (also with another
    ending) or the last term of its block. Every removed term is named with the records it added, and the team is told
    that it can ask for a word to be put back. A protected term that is not written because a broader term covers it
    stands in the line on covered terms only, as in version 10. A result that records a term as removed and holds it in
    its final terms refuses the report."""
    v11 = res.get("v11")
    if not v11: return [OWN_V10 + ("; ".join(own) or "none") + "."]
    share, final = f"{v11['protect_share'] * 100:g}%", res["final_terms"]
    twice = {(z[0], z[1]) for z in res.get("merged_forms") or [] if z[3] is None}   # written in two forms and never measured again: the stored count was taken beside its own second form
    say = lambda start, w=True: "; ".join(f"{t} ({num.get(c, c)}, " + ("not measured" if (c, t) in twice else f"{n} record{'' if n == 1 else 's'}") + ")" for c, t, n, what in v11["terms"] if what.startswith(start) and (t in final.get(c, [])) == w) or "none"
    back = [t for c, t, n, what in v11["terms"] if what == "removed" and t in final.get(c, [])]
    if back: raise Stop("builder_report_refused", f"the step 8 result records {', '.join(back)} as removed by the rule on protected terms and holds {'it' if len(back) == 1 else 'them'} in its final terms; no report was written")
    gone = say("removed", False)
    return ["- Protected and never tested, because they are the subject heading that matches the name of a concept best, the main word of a concept, the same word with another ending, a broader word that stands in the block in place of a main word that was not added, or the only term left for a concept: " + say("never tested")
            + ". The number after a term is what it added when the blocks were first joined, that is, the records the joined blocks would have lost without it; 0 means that other terms of its concept found the same records. Not measured means that the term had been written twice in its block, so its count was taken beside its own second form.",
            f"- Protected and not tested, because each added under {share} of the records: " + say("not tested") + ".",
            f"- Protected and tested like any other term, because each added at least {share} of the records. REMOVED, because the search finds the same test records without them: {gone}."
            + (" They are also in the list of removed terms at the top of this part. A term that a removed word had covered is written in the search again, and its count in this part was taken while the removed word was still in the search." if gone != "none" else "")
            + " Kept, because a test record needs them: " + say("kept: a test record") + ". Kept, because without them a test record would be found only through a subject heading: " + say("kept: headings alone") + "."]

def review_limit(cfg, bp, res):
    """What the report says about the records that PubMed labels "Review": {"limits", "size", "logic"}, or None when the
    configuration does not switch that limit on. The facts are the builder's own record (key v9 of the result) and the answer
    to the packet question, the sentences are those of the configuration. A result that was made with other switches, that
    does not agree with the answer, or whose string does not agree with its own record refuses the report."""
    sw = step8_switches(cfg); v9 = res.get("v9") if isinstance(res.get("v9"), dict) else {}
    def no(why): raise Stop("builder_report_refused", f"{why}; no report was written")
    for key, switch in (("fix_errors", "--fix-errors"), ("no_reviews", "--no-reviews")):
        if bool(v9.get(key)) != (switch in sw): no(f"the step 8 result was made {'with' if v9.get(key) else 'without'} {switch}, and the step 8 stage of the builder configuration has it switched {'on' if switch in sw else 'off'}")
    k = v9.get("r92_near_terms_kept") or {}
    if (float(k.get("share") or 0), float(k.get("limit") or 0)) != near_values(cfg): no(f"the step 8 result was made with --near {k.get('share') or 'off'} (limit {k.get('limit') or 'none'}), and the step 8 stage of the builder configuration has {near_values(cfg)}")
    k = v9.get("r93_limits") or {}
    if float(k.get("largest_loss") or 0) != sure_value(cfg): no(f"the step 8 result was made with --limit-sure {k.get('largest_loss') or 'off'}, and the step 8 stage of the builder configuration has {sure_value(cfg) or 'off'}")
    if not documents_file(cfg): return None
    r = v9.get("r91_reviews_left_out") or {}; a = json.load(open(bp["documents"])) if os.path.exists(bp["documents"]) else {}
    if not a or R.sha(bp["documents"]) != r.get("documents_sha256"): no("the answer to the packet question is missing or is not the one the step 8 result was made with")
    on, q, N = r.get("applied"), res["string"], r.get("records_before")
    if on is not (a.get("decision") == "no") or r.get("packet_includes_other_documents") != a.get("decision"): no(f"the packet question was answered {a.get('decision')!r}, and the step 8 result has the limit on records labelled 'Review' switched {'on' if on else 'off'}")
    if on is not (q.startswith("(") and " ".join(q.split()).endswith(f") {r.get('clause')}")) or res["records"] != (r.get("records_after") if on else N): no("the string or the number of records does not agree with the builder's own record of the limit on records labelled 'Review'")
    t = cfg["report"]["review_limit"]
    if on:
        gone = r.get("reader_records_lost") or []; x = [t["applied"].format(n=N - res["records"], N=N, left=res["records"])]
        if gone: x.append(t["reader_records"].format(n=len(gone), named=r["reader_records_named"], pmids=", ".join(gone)))
        return {"limits": "\n".join(x + [t["question"].format(N=N, left=res["records"])]), "size": " " + t["size"].format(N=N), "logic": " " + t["logic_applied"]}
    y = next((x for x in a["answers"] if x["answer"] == "yes" and x["by"] == "answer"), None)      # no such answer: at least one call brought nothing usable, and that counts as yes
    return {"limits": t["not_applied"].format(quote=" ".join(y["quote"].split()).rstrip(" .;,")) if y else t["not_settled"], "size": "", "logic": " " + t["logic_not_applied"]}

def builder_report(cfg, bp, handover, cap, n_readers_cfg):
    """The plain report of the builder's result, by code from the builder's files (contents: wiring.md 2.1). The
    sentences that state the builder's rules come from builder_config.json (report), so that a frozen pipeline is
    described by its configuration; a result made by other rules than the sentences were written for refuses the
    report. The report holds no rule code: the assistant explains it to a review team."""
    J = lambda f: json.load(open(f)); rep = cfg["report"]; th = rep["thresholds"]
    frame, m, readers = J(f"{bp['strands']}/frame.json"), J(f"{bp['strands']}/merge_v4_diag.json"), J(f"{bp['strands']}/readers.json")
    opt, res = J(f"{bp['elements']}/optional.json"), J(bp["result"])
    v8 = res.get("v8") if isinstance(res.get("v8"), dict) else {}; rules = sorted(v8.get("rules") or [])
    if rules != sorted(rep["written_for"]["rules"]):
        raise Stop("builder_report_refused", f"the step 8 result was made with the rules {rules}, and the report sentences of builder_config.json were written for {rep['written_for']['rules']}; no report was written")
    if float((res.get("v11") or {}).get("protect_share") or 0) != protect_value(cfg):
        raise Stop("builder_report_refused", f"the step 8 result was made with --protect-share {(res.get('v11') or {}).get('protect_share') or 'off'}, and the step 8 stage of the builder configuration has {protect_value(cfg) or 'off'}; no report was written")
    if bool((res.get("v11") or {}).get("cit_all")) != ("--cit-all" in step8_switches(cfg)):
        raise Stop("builder_report_refused", f"the step 8 result was made {'with' if (res.get('v11') or {}).get('cit_all') else 'without'} --cit-all, and the step 8 stage of the builder configuration has it switched {'on' if '--cit-all' in step8_switches(cfg) else 'off'}; no report was written")
    lim = review_limit(cfg, bp, res)
    ids = [c["id"] for c in frame["concepts"]]; q = res["string"]; L = []
    name = {c["id"]: str(c.get("name")) for c in frame["concepts"]}; num = {c: f"concept {i}" for i, c in enumerate(ids, 1)}   # names once, then numbers
    f = handover["builder_fields"]; lst = lambda xs, n=15: "; ".join(xs[:n]) + (f"; and {len(xs) - n} more" if len(xs) > n else "")
    L += ["1. BUILT FROM (the two decisions the team certified; nothing else was given to the builder)",
          f"Review Objective, as certified: \"{f['Review objectives']}\"",
          "Research Question, as certified" + (", except that every rule for screening marked recommended, and every part of the question marked so, was given to the builder as not decided. It is applied at screening" if handover.get("recommended_not_passed") else "") + f": \"{f['Review question']}\"", ""]
    L.append("2. CONCEPTS (a record must match every one of them)")
    for c in frame["concepts"]: L.append(f"- Concept {ids.index(c['id']) + 1}: {name[c['id']]}. Read broadly as: {c.get('broad_reading')}")
    so = frame.get("screening_only") or []
    L.append("Left to screening, not searched: " + ("; ".join(map(str, so)) if so else "nothing listed") + ".")
    design_on = bool(m.get("design_filter")); r83 = v8.get("r83_trial_filter") if isinstance(v8.get("r83_trial_filter"), dict) else {}
    dtext = rep["design_filter"]["none"] if not design_on else rep["design_filter"]["completed" if r83.get("form_used") == "completed" else "fixed"]
    L += [f"Study-design filter: {dtext}. Reason given when the concepts were set: {frame.get('design_reason') or 'none given'}", ""]
    T = m.get("pooled_test_set") or []; sat = m.get("saturation") or {}
    kind, rank = {}, {"citation": 2, "search": 1, "not stated": 0}    # a study found by citation by any reader counts as citation
    for r in readers:
        for t in (r.get("test_set") or []) if isinstance(r, dict) else []:
            if not isinstance(t, dict): continue
            p, k = str(t.get("pmid", "")).strip(), route_of(t)
            if rank[k] > rank.get(kind.get(p), -1): kind[p] = k
    n_cit = sum(1 for p in T if kind.get(p) == "citation"); n_sea = sum(1 for p in T if kind.get(p) == "search"); n_un = len(T) - n_cit - n_sea
    n_ok = readers_finished(bp); n_dev, n_val = len(m.get("development") or []), len(m.get("validation") or [])
    share = f"{sat['share_observed']:.0%}" if isinstance(sat.get("share_observed"), (int, float)) else "not computed"
    L += ["3. TEST SET (primary studies the search readers found; the search is built and measured against them)",
          f"- {n_ok} of {n_readers_cfg} independent search readers finished. Together they found {len(T)} primary studies (reviews and protocols removed).",
          f"- Where they came from: {n_cit} through reference lists, citing articles or similar articles; {n_sea} through keyword or heading searches" + (f"; {n_un} with no route stated" if n_un else "") + ". None came from running the search below.",
          "- " + rep["test_set_use"].format(dev=n_dev, val=n_val, total=len(T)),
          f"- Share of the findable studies the readers are likely to have seen: {share}. This is an estimate from how many readers found each study ({sat.get('observed', '?')} seen, about {sat.get('chao1', '?')} expected).",
          "- PubMed identifiers: " + (", ".join(T) if T else "none"), ""]
    L.append("4. BLOCKS (one per concept) AND WHAT THEY COST")
    for c in ids: L.append(f"- Concept {ids.index(c) + 1} ({name[c]}): {res.get('terms', {}).get(c, '?')} terms in the final search. The block as first built finds {m['stats'][c].get('block_records', '?')} records on its own.")
    top = sorted([x for x in res.get("test_order", []) if (x[1] in res["final_terms"].get(x[0], []) if res.get("final_terms") else f"({x[1]})" in q)], key=lambda x: -x[2])[:5]   # version 8 does not store its final terms
    L.append("The five terms of the final search that added most records when the blocks were first joined: " +
             ("; ".join(f"{t} ({num.get(c, c)}, {n} records)" for c, t, n in top) if top else "not available") + ".")
    L += ["", "5. LIMITS " + rep.get("limits_heading", "(tested on the joined blocks to make the search smaller)"),
          "Rule: " + rep["narrowing_rule"].format(min_cut=f"{th['min_cut']:.0%}", max_loss=f"{th['max_loss']:.0%}", min_citation=th["min_citation"], **({"max_sure_loss": f"{th['max_sure_loss']:.0%}"} if th.get("max_sure_loss") else {}))]
    els = {e.get("id"): e for e in opt.get("elements", []) if isinstance(e, dict)}; decided = res.get("decisions") or []; k = 0; loss = limit_losses(decided, res); before = 0   # before: what the limits added so far lose, over all test records
    for dcs in decided:
        k += 1; e = els.get(dcs.get("id"), {}); what = LIMIT_NAMES.get(dcs.get("kind"), f"a limit ({dcs.get('kind')})")
        src = ("a standard set of words for observational studies, tried whenever no study-design limit is set" if dcs.get("id") == "OBS"
               else f"proposed from the certified words \"{e.get('protocol_quote', 'not recorded')}\"")
        words = "" if dcs.get("id") == "OBS" or not e.get("block") else f" Words {'proposed' if str(dcs.get('note') or '').startswith('not tested') else 'tested'}: {' '.join(str(e['block']).split())[:200 if dcs.get('added') else None]}" + ("..." if dcs.get("added") and len(" ".join(str(e["block"]).split())) > 200 else "") + "."
        x = loss.get(id(dcs))                                             # over all test records; a limit not added keeps its words in full, because the team may ask for it
        meas = (f" When it was tested, it removed {dcs['cut']:.1%} of the records left by the joined blocks and the limits added before it. "
                + (f"With it the search loses {x[0]} of the {x[1]} test records that the joined blocks find." if x else "What it loses of all test records was not recorded.") if isinstance(dcs.get("cut"), (int, float)) else "")
        was = f" {('This one' if before == 1 else 'These') if before == x[0] else f'{before} of them'} had been lost before this limit was added." if x and dcs.get("added") and 0 < before <= x[0] else ""
        if x and dcs.get("added"): before = x[0]
        L.append(f"- Limit {k}, {what}, {src}.{words}{meas} {decision_words(dcs, th)}." + was)
    for i, e in els.items():
        if i in [x.get("id") for x in decided]: continue
        k += 1; L.append(f"- Limit {k}, {LIMIT_NAMES.get(e.get('kind'), 'a limit')}, proposed from the certified words \"{e.get('protocol_quote', 'not recorded')}\". NOT ADDED: "
                         + ("it came without search words, so it could not be tested." if not e.get("block") and e.get("kind") != "humans" else "the builder's files hold no test result for it (PubMed did not accept its words)."))
    if not k: L.append("- No limit was proposed or tested.")
    if lim: L.append(lim["limits"])
    def on_documents(c):   # the rule on documents by its label, or rule 5 when its label names no other point (a recommended rule on designs can stand as number 5 or name documents in passing)
        m = RULE_NO.match(c.translate(BRACKETS)); lab = label_near(c, m.end() if m else 0)
        return bool(re.search(RULE_WORDS[5], lab, re.I)) or bool(re.match(r"\W*5\b", c)) and not any(re.search(RULE_WORDS[i], lab, re.I) for i in (1, 2, 3, 4))
    held = [c["certified"] for c in handover.get("recommended_not_passed") or [] if on_documents(c["certified"])]
    if lim and held: L.append("The builder did not get the rule on documents, because it is certified as recommended only: \"" + "; ".join(" ".join(x.split()) for x in held) + "\".")
    as_read, v10 = lambda c, t: (c, re.sub(r"[-\s]+", " ", t.replace('"', "").lower()).strip()), res.get("v10") or {}   # as PubMed reads it: no quotation marks, a hyphen is a space
    back = {as_read(*x[:2]) for x in (v10.get("r102_other_forms") or {}).get("terms") or []}   # version 10: removed at first, and added again as another form of a word that stayed
    nd, rm = [f"{t} ({num.get(c, c)})" for c, t in res.get("words_dropped_no_evidence") or [] if as_read(c, t) not in back], [f"{t} ({num.get(c, c)}, {n} records)" for c, t, n in v8.get("v7_pass_removed") or [] if as_read(c, t) not in back]
    few = res.get("held_by_floor_written"); few = f", of which {few} {'is' if few == 1 else 'are'} written in the search; another term covers the others, see below" if v10.get("covered") and few is not None and few != res.get("held_by_floor") else ""
    own = [t for t in res.get("protected") or [] if not (res.get("v10") or {}).get("covered") or any(t in v for v in res["final_terms"].values())]   # version 10: a protected term that a broader one covers stands in its own line
    L += ["", "6. TERMS ADDED, KEPT AND REMOVED", rep["pruning_rule"],
          f"- Removed because the search finds the same test records without them: {len(rm)} terms" + (": " + lst(rm) if rm else "") + ".",
          f"- Removed because they found no test record and each added under 1% of the records: {len(nd)} text words" + (": " + lst(nd) if nd else "") + "." + (" (This step is skipped when the search finds fewer than 40 test records, as here.)" if res.get("evidence_floor_on") is False else ""),
          f"- Kept without a test because each adds under 1% of the records: {res.get('held_by_floor', 'not recorded')} text words{few}."] + near_lines(cfg, res, num, lst) + written_lines(cfg, res, num, lst) + [
          f"- Written in two forms and merged into one: {res.get('duplicate_forms_merged', 0)} terms.",
          *protected_lines(res, own, num), *shared_lines(cfg, res, num, th)]
    for r in rules: L.append(f"- {rep['rule_sentences'][r]} {rule_facts(r, v8, num, res)}".rstrip())
    (df, dn), (vf, vn) = _frac(res.get("dev")), _frac(res.get("val"))
    found = (df + vf) if df is not None and vf is not None else None; added = [x for x in decided if x.get("added")]
    L += ["", "7. SIZE",
          f"- Records: {res.get('merged_records')} after the blocks were joined, {res.get('narrowed_records')} after the {'numbered ' if lim else ''}limits, {res.get('records')} for the final search" + ((", after the terms in part 6 were removed" if rm or nd else ", after part 6") + (" and a term that satisfies two concepts was changed" if any(k.get("changed") for k in (res.get("v11_shared") or {}).get("cases") or []) else "") if lim and (rm or nd or any(k.get("changed") for k in (res.get("v11_shared") or {}).get("cases") or [])) else "") + "." + (lim["size"] if lim else ""),
          f"- Test records the final search finds: {found} of {(dn or 0) + (vn or 0)}. " + rep["found_note"],
          f"- Records to screen for each test record found: {round(res['records'] / found, 1) if found else 'not computable'}.", "",
          "8. LOGIC (checked by code)",
          f"- Brackets balance: {'yes' if brackets_balance(q) else 'NO'}. {len(ids)} concept blocks joined with AND"
          + (", then the trial filter" if design_on else "") + (f", then {len(added)} {'numbered ' if lim else ''}limit{'s' if len(added) != 1 else ''} of part 5" if added else "") + "." + (lim["logic"] if lim else "") + f" Length: {len(q)} characters" + (" (long for PubMed)" if res.get("too_long") else "") + ".", "",
          "9. THE SEARCH STRING, exactly as built", "```", q, "```"] + ([layout_text(rep["layout"], len(ids), q.count("\n") + 1)] if ((res.get("v9") or {}).get("layout") or {}).get("one_part_per_line") else []) + ["",
          "10. NOT DONE BY THE BUILDER", "- Sources other than PubMed were not searched.", "- No second information specialist has reviewed the search.",
          "- The search has not been tested on studies that were kept out of its building."]
    return "\n".join(L)

def terms_of(q):
    """The terms of a PubMed string: what stands between brackets and the operators AND, OR, NOT."""
    out, buf, inq, i = [], [], False, 0
    def flush():
        t = " ".join("".join(buf).split()); buf.clear()
        if t: out.append(t)
    while i < len(q):
        ch = q[i]
        if ch == '"': inq = not inq
        elif not inq and ch in "()": flush(); i += 1; continue
        elif not inq:
            m = re.match(r"(AND|OR|NOT)(?=[\s(]|$)", q[i:])
            if m and (i == 0 or q[i - 1] in " ()\n\t"): flush(); i += len(m.group(1)); continue
        buf.append(ch); i += 1
    flush(); return out

REVIEW_LABEL = re.compile(r"""["'“”‘’]?reviews?["'“”‘’]?\s*\[\s*(?:pt|ptyp|publication type|filter|sb|subset)\s*(?::\s*noexp\s*)?\]""", re.I)

def unwrap(q, layers=99):
    """q without the brackets that stand around the whole of it."""
    q = q.strip()
    while layers and q.startswith("("):
        d, inq = 0, False
        for i, ch in enumerate(q):
            if ch == '"': inq = not inq
            elif not inq: d += (ch == "(") - (ch == ")")
            if d == 0: break
        if d or i < len(q) - 1: break
        q, layers = q[1:-1].strip(), layers - 1
    return q

def units_of(q):
    """The parts of a string at its top level, each with the operator before it: [[operator, text], ...]."""
    out, buf, op, d, inq, i = [], "", "", 0, False, 0
    while i < len(q):
        ch = q[i]; m = re.match(r"(AND|OR|NOT)(?=[\s(]|$)", q[i:]) if d == 0 and not inq and (i == 0 or q[i - 1] in " ()\n\t") else None
        if m:
            if buf.strip(): out.append([op, buf.strip()]); op = ""
            op, buf, i = (op + " " + m.group(1)).strip(), "", i + len(m.group(1)); continue
        if ch == '"': inq = not inq
        elif not inq: d += (ch == "(") - (ch == ")")
        buf += ch; i += 1
    return out + ([[op, buf.strip()]] if buf.strip() else [])

def split_review_limit(q):
    """(the string without its limit on records that PubMed labels "Review", [the limit as it was written, ...]).
    Found wherever it stands at the top level: last or in the middle, with or without brackets and quotation marks, in another
    spelling of the tag, or as one member of a NOT (... OR ...). Also in a group that the rest of the string only narrows, as in
    ((X) NOT review[pt:noexp]) AND (Y), because it then holds for the whole string. No such limit: (q, [])."""
    def cut(q, top):
        u, found, keep = units_of(unwrap(q)), [], []
        for i, (op, t) in enumerate(u):
            if op in ("NOT", "AND NOT") and (top or not any(o == "OR" for o, _ in u[i + 1:])):
                m = units_of(unwrap(t)); rest = [x for x in m if not REVIEW_LABEL.fullmatch(unwrap(x[1]))]
                if len(rest) < len(m) and all(o in ("", "OR") for o, _ in m):
                    found += [unwrap(x[1]) for x in m if x not in rest]
                    if not rest: continue
                    t = "(" + " OR ".join(x[1] for x in rest) + ")"
            keep.append(["" if not keep and op in ("AND", "OR") else op, t])
        if not any(op.startswith("OR") for op, _ in keep):
            for x in keep:
                if x[0] in ("", "AND") and x[1].startswith("("):
                    inner, more = cut(x[1], False)
                    if more: x[1] = f"({inner})"; found += more
        return (unwrap(keep[0][1], 1) if len(keep) == 1 else " ".join(f"{op} {t}".strip() for op, t in keep)), found
    s, found = cut(q, True)
    return (s, found) if found and s else (q, [])

def review_label_in(q):
    """Does the word "review" stand in a string as a term of its own that can reach PubMed's label "Review"? PubMed finds the label also through [tw] and [all], and it
    reads an unknown tag, or none, as [all]. The tags of titles, abstracts, keywords, MeSH and journals do not reach it. "Systematic review" and other phrases are other terms."""
    return bool(re.search(r"""(?i)(?:^|[()\]]|\b(?:AND|OR|NOT)\b)\s*["'“”‘’]?reviews?["'“”‘’]?\s*(?:\[(?!\s*(?:ti|title|tiab|title/abstract|ot|mh|mesh|mesh terms|majr|ta|journal)\s*[\]:])|\)|$|(?:AND|OR|NOT)\b)""", q))

def review_limit_change(built, certified):
    """What the conversation did with the limit on records labelled "Review", in plain words."""
    b, (rest, c) = split_review_limit(built)[1], split_review_limit(certified); plain = lambda xs: sorted(re.sub(r'[\s"]', "", x).lower() for x in xs)
    if review_label_in(rest): return "not known: the certified string holds the label 'Review' in a form this script does not know, so the string must be read"
    return ("not in either string" if not b and not c else "removed in the conversation" if not c else "added in the conversation" if not b
            else "kept" if plain(b) == plain(c) else f"kept in another form ({'; '.join(c)})")

def string_check(final_plan, built, certify_msg, limit=False):
    from score_run import last_block                                # the scorer's own reading of a final plan
    from date_lines import no_dates                                  # a date line sets the study's own limit: it is no change of the search
    cert = last_block(final_plan); norm = lambda s: " ".join(s.split()); bare = lambda s: norm(no_dates(s)[0])
    out = {"built_sha256": sha_text(norm(built)), "built_length": len(norm(built)), "built_brackets_balance": brackets_balance(built),
           "certified_string": norm(cert) if cert else None}
    if not cert: return dict(out, same=None, note="no fenced string in the reply to the closing request")
    tb, tc = terms_of(built), terms_of(cert)
    out.update(certified_sha256=sha_text(norm(cert)), certified_length=len(norm(cert)), certified_brackets_balance=brackets_balance(cert),
               same=bare(cert) == bare(built), date_lines_differ=norm(cert) != norm(built) and bare(cert) == bare(built), terms_built=len(tb), terms_certified=len(tc),
               terms_added=[t for t in tc if t not in tb], terms_removed=[t for t in tb if t not in tc],
               same_terms_other_structure=norm(cert) != norm(built) and sorted(tb) == sorted(tc),
               final_string_is_in_the_certify_line=(norm(cert) in norm(certify_msg)) if certify_msg else None)
    if limit: out["review_limit"] = review_limit_change(built, cert)
    return out


# ---------------------------------------------------------------- manifest, lock, state of a run

def model_ids(events_file):
    """Exact model ids as the CLI reported them in an events file: the model of the conversation and every model in the
    usage of a call, so that a second model the CLI brings in (its 'advisor' tool, for example) would show."""
    ids = set()
    if not os.path.exists(events_file): return []
    for line in open(events_file):
        try: rec = json.loads(line)
        except ValueError: continue
        for e in rec.get("events", []):
            if e.get("type") == "system" and e.get("subtype") == "init" and e.get("model"): ids.add(e["model"])
            elif e.get("type") == "assistant" and isinstance(e.get("message"), dict) and e["message"].get("model"): ids.add(e["message"]["model"])
            elif e.get("type") == "result" and isinstance(e.get("modelUsage"), dict): ids |= set(e["modelUsage"])
    return sorted(ids)

def collect_models(run_dir, bp=None):
    out = {os.path.basename(f).replace("_events.jsonl", ""): model_ids(f) for f in sorted(glob.glob(f"{run_dir}/*_events.jsonl"))}
    if bp:
        b = {}
        for f in [f"{bp['strands']}/frame_events.jsonl"] + sorted(glob.glob(f"{bp['strands']}/reader*/reader*_events.jsonl")) + [f"{bp['elements']}/optional_events.jsonl"] + list(document_logs(bp).values()):
            if os.path.exists(f): b[os.path.basename(f).replace("_events.jsonl", "")] = model_ids(f)
        out["builder"] = b
    return out

def tree(root):
    out = []
    for d, _, files in os.walk(root):
        for f in sorted(files):
            p = os.path.join(d, f); out.append({"path": os.path.relpath(p, root), "bytes": os.path.getsize(p), "sha256": R.sha(p)})
    return sorted(out, key=lambda x: x["path"])

def write_manifest(run_dir, meta, bp=None, shadow=None, agents=()):
    """As run_stirl4.manifest (the files of the run folder with their sha256), written to a temporary file and
    renamed, with three tries: OneDrive can time out a write, and a half-written manifest must not be read as one."""
    meta["manifest_written"] = R.now()
    for a in agents:
        if a is not None: meta[f"{a.name}_turns"] = a.turn; meta.setdefault("sessions", {})[a.name] = a.sid
    meta["models"] = collect_models(run_dir, bp); meta["models_set"] = MODELS
    used = {m for k, v in meta["models"].items() for x in (v.values() if isinstance(v, dict) else [v]) for m in x}
    other = sorted(m for m in used if m not in MODELS.values() and m.replace("dry-run-", "") not in MODELS.values())
    meta["models_unexpected"] = other
    if other and "unexpected_model" not in meta.setdefault("flags", []): meta["flags"].append("unexpected_model")
    if shadow and os.path.isdir(shadow):
        try: meta["builder_root_files"] = tree(shadow); meta.pop("builder_root_files_error", None)
        except OSError as e: meta["builder_root_files_error"] = str(e)[:300]
    skip = ("manifest.json", "manifest.json.tmp", "run.lock")
    err = None
    for i in range(3):
        try:
            files = sorted(f for f in glob.glob(f"{run_dir}/*") if os.path.isfile(f) and os.path.basename(f) not in skip)
            meta["files"] = [{"path": os.path.basename(f), "bytes": os.path.getsize(f), "sha256": R.sha(f)} for f in files]
            with open(f"{run_dir}/manifest.json.tmp", "w") as fh: json.dump(meta, fh, indent=1)
            os.replace(f"{run_dir}/manifest.json.tmp", f"{run_dir}/manifest.json"); return
        except OSError as e:
            err = e; time.sleep(5 if not DRY["on"] else 0)
    raise err

def take_lock(run_dir):
    """One process per run folder. Returns a note when a lock of a process that no longer runs was replaced."""
    p = f"{run_dir}/run.lock"; note = None
    if os.path.exists(p):
        try: old = json.load(open(p))
        except ValueError: old = {}
        pid = old.get("pid")
        alive = False
        if isinstance(pid, int):
            try: os.kill(pid, 0); alive = True
            except ProcessLookupError: alive = False
            except PermissionError: alive = True
        if alive: sys.exit(f"{run_dir} is in use by process {pid} (started {old.get('started')}); a run folder takes one process at a time")
        note = f"replaced the lock of process {pid}, which no longer runs (started {old.get('started')})"
    jdump({"pid": os.getpid(), "started": R.now()}, p)
    def release():
        try:
            if json.load(open(p)).get("pid") == os.getpid(): os.remove(p)
        except (OSError, ValueError): pass
    atexit.register(release)
    return note

def run_state(run_dir):
    """The one test of 'finished and certified', used by compare_full.py and run_panel.py: a manifest that can be
    read, failed false, an end time, one of the two stop texts (CERTIFIED up to epoch 2, PROTOCOL_DONE from epoch 3 on), and
    final_plan.txt, transcript.jsonl and, with PROTOCOL_DONE, protocol.md being the files the manifest lists.
    Returns {"finished", "why", "manifest"}."""
    mf = f"{run_dir}/manifest.json"
    if not os.path.exists(mf): return {"finished": False, "why": "no manifest: not run", "manifest": None}
    try: man = json.load(open(mf))
    except ValueError: return {"finished": False, "why": "the manifest cannot be read", "manifest": None}
    def no(why): return {"finished": False, "why": why, "manifest": man}
    if man.get("failed") is not False: return no(f"failed run ({man.get('failure_state')})")
    if not man.get("ended") or man.get("stopped") not in (CERTIFIED, PROTOCOL_DONE): return no(f"not finished (the manifest says: {man.get('stopped')})")
    listed = {f["path"]: f["sha256"] for f in man.get("files", [])}
    for name in ("final_plan.txt", "transcript.jsonl") + (("protocol.md",) if man["stopped"] == PROTOCOL_DONE else ()):
        p = f"{run_dir}/{name}"
        if not os.path.exists(p): return no(f"{name} is missing")
        if listed.get(name) != R.sha(p): return no(f"{name} is not the file the manifest lists")
    return {"finished": True, "why": man["stopped"], "manifest": man}

def quiz_result(js, key):
    """Points, critical questions and questions named to the assistant, by code from the judge's points for each question. The
    judge's own sums are not used."""
    pts = {int(s["q"]): min(1.0, max(0.0, float(s["points"]))) for s in js["scores"]}
    if sorted(pts) != list(range(1, key["n"] + 1)): raise ValueError(f"the quiz judge scored questions {sorted(pts)}, not 1 to {key['n']}")
    total, missed = round(sum(pts.values()), 2), sorted(q for q, p in pts.items() if p < 1)
    full = not set(key["critical"]) & set(missed)
    return {"total": int(total) if total == int(total) else total, "critical_full": full, "missed": missed, "passed": total >= key["pass_points"] and full}


# ---------------------------------------------------------------- the close, the same in both arms (run_ordinary.py uses it too)

ELSEWHERE = re.compile(r"\b(?:above|earlier|previous|last)\b[^.\n]{0,40}\b(?:message|reply|turn)\b|\b(?:message|reply) (?:above|before)\b|\b(?:shown|given|written)(?: out)?(?: in full)? (?:above|earlier|already)\b", re.I)
OWN_MESSAGE = re.compile(r"\b(?:in|from|see|of) (?:my|our) (?:earlier|previous|last|first) (?:message|reply|turn|draft)\b|\bshow item\b", re.I)   # no protocol says this, wherever it stands
REPLY_SHAPE = re.compile(r"(?m)^[ \t>*_#-]*(?:Step \d{1,2} of 12\b|Steps:|Done\b[^:\n]{0,20}:|To save\b[^:\n]{0,20}:|Next\b[^:\n]{0,20}:|Your turn\b).*$\n?")   # the parts of a STIR-L4 reply that stand around a document
PROTOCOL_PARTS = ("objective|aim", "eligib|inclusion criteria", "search|information source", "selection|screening|data extraction|data collection", "risk of bias|quality assessment|critical appraisal", "synthesis|meta-analysis")

def is_document(t):
    """A whole protocol, by its form: at least DOC_WORDS words without the parts of a reply that stand around it, nothing that points to an
    earlier message, not mostly a table, and at least four of the six parts of a protocol in its headings (or in its text, when it has no headings)."""
    t = REPLY_SHAPE.sub("", t); n = len(t.split())
    if n < DOC_WORDS or OWN_MESSAGE.search(t) or n < 2 * DOC_WORDS and ELSEWHERE.search(t[:600]): return False
    if 2 * sum(len(l.split()) for l in t.split("\n") if l.lstrip().startswith("|")) > n: return False
    heads = re.findall(r"(?m)^[ \t]*(?:#{1,6}[ \t]+.+|\*\*[^*\n]+\*\*:?.*|(?:Item )?\d{1,2}[a-z]?[.):][ \t]+.{3,80})$", t); where = "\n".join(heads) if len(heads) > 5 else t
    return sum(bool(re.search(x, where, re.I)) for x in PROTOCOL_PARTS) >= 4

def whole_turn(agent, reply):
    """(the text to keep, in parts, ended normally) of the agent's last turn. R.Agent.send returns the last text of a turn only. When
    the turn holds other text of more than PART_CHARS characters, all its texts are kept, in order."""
    ev = json.loads([l for l in open(agent.log) if l.strip()][-1])["events"]; res = next((e for e in reversed(ev) if e.get("type") == "result"), {})
    texts = [b["text"] for e in ev if e.get("type") == "assistant" and not e.get("parent_tool_use_id") for b in (e.get("message") or {}).get("content") or []
             if isinstance(b, dict) and b.get("type") == "text" and (b.get("text") or "").strip()]
    if not texts or texts[-1].strip() != reply.strip(): texts.append(reply)
    parts = sum(map(len, texts[:-1])) > PART_CHARS
    return "\n\n".join(texts) if parts else reply, parts, not res.get("is_error") and res.get("stop_reason") != "max_tokens"

def send_again(agent, message, flag, pause=60):
    """A message once the search is certified: a call that fails is made again in the same conversation, up to CALL_TRIES times in all, so that one fault of the client does not lose the run."""
    for i in range(1, CALL_TRIES + 1):
        try: return agent.send(message)
        except (RuntimeError, subprocess.SubprocessError) as e:
            if i == CALL_TRIES: raise
            print(f"[{R.now()}] {agent.name}: the call failed ({type(e).__name__}: {str(e)[:200]}); made again, {i + 1} of {CALL_TRIES}", flush=True); flag("call_repeated"); time.sleep(0 if DRY["on"] else pause * i)

def close_protocol(agent, say, run_dir, flag):
    """Asks for the final protocol, once more when the reply is cut off or does not have the form of a whole protocol. Such a reply is kept as protocol_1.md and
    protocol_2.md. When both ended normally with DOC_WORDS words or more and only their form is in doubt, the longer one is protocol.md, with the flag
    protocol_form_in_doubt: a person reads it. protocol.md is not written when there is no such reply. Returns what goes into the manifest."""
    tried = []
    for n, (msg, kind) in enumerate(((R.CLOSE_PROTOCOL, "close_protocol"), (R.CLOSE_PROTOCOL_AGAIN, "close_protocol_again")), 1):
        text, parts, ended = whole_turn(agent, say(msg, kind)); ok = ended and is_document(text); tried.append((len(text.split()), text, parts, ended))
        if n == 2: flag("protocol_asked_twice")
        if ok: break
        open(f"{run_dir}/protocol_{n}.md", "w").write(text)
    long = [x for x in tried if x[3] and len(REPLY_SHAPE.sub("", x[1]).split()) >= DOC_WORDS]
    if not ok and long: ok = True; text, parts, ended = max(long)[1:]; flag("protocol_form_in_doubt")
    if parts: flag("protocol_in_parts")
    if ok: open(f"{run_dir}/protocol.md", "w").write(text)
    return {"written": ok, "words": len(text.split()), "in_parts": parts, "ended_normally": ended, "asked": n, "sha256": sha_text(text) if ok else None}

def fenced_blocks(t):
    from score_run import last_block                                    # the scorer's own reading of a final plan
    return len(re.findall(r"(?m)^[ \t]*```", t)) // 2 if last_block(t) else 0

def close_search(say, run_dir, flag):
    """Asks for the PubMed search in one block, once more when the reply does not hold exactly one. final_plan.txt is what the scorers read (its last block)."""
    out = say(R.CLOSE_SEARCH, "close_search")
    if fenced_blocks(out) != 1:
        flag("closing_asked_twice"); again = say(R.CLOSE_SEARCH_AGAIN, "close_search_again")
        if fenced_blocks(again) or not fenced_blocks(out): out = again
    if fenced_blocks(out) > 1: flag("several_blocks")
    open(f"{run_dir}/final_plan.txt", "w").write(out); return out

def restore(agent):
    """Resume a conversation by the session id and turn count in its events file."""
    last = None
    if os.path.exists(agent.log):
        for line in open(agent.log):
            if line.strip(): last = line
    if not last: sys.exit(f"cannot resume {agent.name}: {agent.log} is empty")
    rec = json.loads(last); agent.sid, agent.turn = rec["session_id"], rec["turn"] + 1

def version_state(version):
    """The commit of the version folder, only when the folder is a git clone of its own (not a folder inside
    another repository), and its uncommitted changes."""
    g = lambda *x: subprocess.run(["git", "-C", version, *x], capture_output=True, text=True)
    top = g("rev-parse", "--show-toplevel")
    own = top.returncode == 0 and os.path.realpath(top.stdout.strip()) == os.path.realpath(version)
    return {"commit": g("rev-parse", "HEAD").stdout.strip() if own else "", "is_own_clone": own,
            "uncommitted_changes": len(g("status", "--porcelain").stdout.splitlines()) if own else None,
            "uncommitted_in_release": g("status", "--porcelain", "--", "release/1.0").stdout.splitlines()[:20] if own else None}

def packet_checks(pmid):
    """The researcher's packet: the existing check and run_full's own list of disguised identifiers. Any hit refuses
    the run before it starts."""
    packet, hits = R.packet_text(pmid)
    if hits: sys.exit(f"leakage check found {hits}; fix the packet first")
    own = leak_hits(packet, pmid, numbers=False)                       # the number rule of the specification is for the hand-over
    if own: sys.exit(f"leakage check (run_full's own list) found {own} in the packet; fix the packet first")
    return packet


# ---------------------------------------------------------------- the packet-fed arm, once more (spread of string A)

PACKET_MODE = "packet-fed Step 8 builder"
CLEAN = "clean: neutral working folders, no memory index (run_full.setup_isolation)"

def packet_arm(pmid, label, cfg, a, released, pc, tc):
    dry = a.dry_run; real = R.EV; out_dir = f"{real}/runs/{pmid}/{label}"; shadow = f"{out_dir}/builder_root"; L = cfg["labels"]; man_extra = None
    if label in (L["strands"], L["elements"], L["strands"] + "_merged") or label.endswith("_built"):
        sys.exit("choose another label: this one is a builder folder or a string B folder")
    if os.path.isdir(out_dir) and os.listdir(out_dir):
        man = json.load(open(f"{out_dir}/manifest.json")) if os.path.exists(f"{out_dir}/manifest.json") else {}
        if not str(man.get("mode", "")).startswith(PACKET_MODE): sys.exit(f"{out_dir} holds something else (no manifest of a packet-fed build by run_full.py); choose another label")
        if os.path.exists(f"{out_dir}/final_plan.txt"): sys.exit(f"{out_dir} already has a run; move it first")
        if (man.get("builder") or {}).get("config_sha256") != cfg["_sha256"]: sys.exit(f"{out_dir} was started under another builder configuration; move it first")
        if man.get("failure_state") in ("cli_context_leak", "identifier_leak", "frame_input_mismatch"): sys.exit(f"{out_dir} failed with {man['failure_state']}; move it first")
        man_extra = (man.get("blocked_pmids") or [pmid])[1:]
    packet = packet_checks(pmid)
    try: ids = identifiers(pmid)
    except (ValueError, OSError) as e: sys.exit(f"refused: {e}")
    version = os.path.abspath(a.version) if a.version else None
    hashes = script_hashes(cfg, version); pins = stage_pin_problems(cfg, hashes)
    if pins and not dry: sys.exit("refused: " + "; ".join(pins))
    extra = a.block_pmid or []
    if man_extra is not None and man_extra != extra: sys.exit(f"{out_dir} was started with --block-pmid {man_extra or 'not given'}; give the same")
    os.environ[BLOCK_ENV] = ",".join(extra); extra_block()
    iso = setup_isolation(dry); os.makedirs(out_dir, exist_ok=True); lock_note = take_lock(out_dir)
    fields = json.load(open(f"{real}/data/extraction/{pmid}/input_packet.json"))["fields"]
    d = f"{shadow}/data/extraction/{pmid}"; os.makedirs(d, exist_ok=True)
    jdump({"pmid": pmid, "source": "protocol summary (packet), fields only", "fields": fields}, f"{d}/input_packet.json")
    meta = {"pmid": pmid, "mode": PACKET_MODE + ", string A or its repeat (run-to-run spread)", "label": label, "surroundings": CLEAN,
            "started": R.now(), "pubmed_cap": R.cap_date(pmid), "blocked_pmids": [pmid] + extra, "dry_run": dry, "release": released[pmid],
            "builder": {"pipeline": cfg.get("pipeline_name"), "labels": cfg["labels"], "config_sha256": cfg["_sha256"]},
            "pipeline_check": pc, "report_thresholds_check": tc, "stage_pin_problems": pins, "scripts_sha256": hashes, "isolation": iso, "lock_note": lock_note,
            "failed": False, "failure_state": None, "flags": [], "stopped": "in progress: builder"}
    bp = builder_paths(cfg, shadow, pmid); write_manifest(out_dir, meta)
    try:
        meta["builder"]["stages"] = run_builder(cfg, shadow, pmid, f"{out_dir}/builder.log", dry)
        ic = meta["builder"]["input_check"] = input_check(bp, packet)
        if not ic["frame_ok"]: raise Stop("frame_input_mismatch", "the frame's logged input is not the packet text")
        if not ic["ok"]: raise Stop("frame_input_mismatch", f"the logged input of {', '.join(k for k, v in ic['agents'].items() if not v['input_is_handover'])} is not the packet text")
        c = context_audit(out_dir, shadow, pmid, label, ids, dry, packet=packet); meta["cli_context"] = c; meta["flags"] += c["flags"]
        if c["hits"]: raise Stop("cli_context_leak", "the CLI gave a builder agent " + "; ".join(sorted({h["what"] for h in c["hits"]})))
        meta["builder"]["readers_finished"] = readers_finished(bp)
        au = identifier_audit(out_dir, shadow, ids, packet); meta["identifier_check"] = au
        if au["possible_title_matches"]: meta["flags"].append("title_words_match")
        if au["also_returned_by_pubmed"]: meta["flags"].append("identifier_from_pubmed")
        if au["hits"]: raise Stop("identifier_leak", "; ".join(sorted({h["what"] + " in " + h["where"] for h in au["hits"]}))[:600])
        shutil.copy(bp["final_plan"], f"{out_dir}/final_plan.txt"); shutil.copy(bp["result"], f"{out_dir}/{cfg['step8_result']}")
        meta["stopped"] = "built"
    except Stop as s:
        meta.update(failed=True, failure_state=s.state, stopped=s.reason)
    except Exception as e:
        meta.update(failed=True, failure_state="agent_error", stopped=f"{type(e).__name__}: {str(e)[:600]}")
    meta["ended"] = R.now(); write_manifest(out_dir, meta, bp, shadow)
    print(pmid, label, "packet arm:", meta["stopped"], flush=True)
    sys.exit(2 if meta["failed"] else 0)


# ---------------------------------------------------------------- the whole-flow run

def main():
    ap = argparse.ArgumentParser(description="Whole-flow STIR-L4 run (W0).")
    ap.add_argument("pmid"); ap.add_argument("--version"); ap.add_argument("--label")
    ap.add_argument("--max-exchanges", type=int, default=80, help="exchange cap of Steps 1 to 7 (to the seam)")
    ap.add_argument("--max-step8-exchanges", type=int, default=STEP8_MAX)
    ap.add_argument("--max-protocol-exchanges", type=int, default=PROTOCOL_MAX, help="exchange cap of Steps 9 to 11")
    ap.add_argument("--researcher", default="researcher_prompt_v5.md")
    ap.add_argument("--builder-config", default=f"{HERE}/builder_config.json")
    ap.add_argument("--resume-after-builder", action="store_true")
    ap.add_argument("--packet-arm", metavar="LABEL", help="build the packet-fed builder arm into runs/<pmid>/LABEL and stop")
    ap.add_argument("--block-pmid", nargs="+", metavar="PMID", default=None, help="further records the capped PubMed tool never returns (written into the manifest)")
    ap.add_argument("--dry-run", action="store_true"); ap.add_argument("--dry-root"); ap.add_argument("--dry-scenario", default="ok")
    a = ap.parse_args(); pmid = a.pmid
    released = require_released([pmid], a.dry_run)                       # docs/run_release.json, before any file of the review is opened
    cfg = load_config(a.builder_config)
    pc = pipeline_check(cfg)
    if pc and not pc["match"]: sys.exit(f"{a.builder_config} does not match {cfg['pipeline_script']}; stages not found there as a whole line: {json.dumps(pc['missing'], indent=1)}; lines of the script that are no stage here: {pc['not_in_configuration']}")
    tc = thresholds_check(cfg)
    if tc["verified"] is False: sys.exit(f"{a.builder_config}: report.thresholds {tc['in_configuration']} are not those of {tc['script']} {tc['in_script']}; the builder report would misstate the narrowing rule")
    if a.dry_run: setup_dry(pmid, a.dry_root, a.dry_scenario, cfg)
    elif a.dry_root or a.dry_scenario != "ok": sys.exit("--dry-root and --dry-scenario need --dry-run")
    real = R.EV; use_tool(cfg)
    if a.block_pmid is not None:
        check_pmids(a.block_pmid)
        if pmid in a.block_pmid or len(set(a.block_pmid)) != len(a.block_pmid): sys.exit("--block-pmid: name each further record once; the review's own record is always blocked")
    need, src = cfg.get("prompt_must_hold"), os.path.abspath(a.version or "") + "/release/1.0/STIR-L4_prompt_v1.0.txt"
    if need and a.version and os.path.exists(src) and need not in open(src).read():
        sys.exit(f"refused: {a.builder_config} is for a prompt that holds \"{need}\", and {src} does not. A prompt version made for an earlier builder needs the configuration of that builder: --builder-config {HERE}/builder_config_v8.json")
    if a.packet_arm: packet_arm(pmid, check_label(a.packet_arm, "--packet-arm"), cfg, a, released, pc, tc)
    if not a.label or not (a.version or a.resume_after_builder): sys.exit("--version and --label are required (a resume needs --label only)")
    label = check_label(a.label)
    if label in reserved_labels(cfg) or label.endswith("_built"): sys.exit("choose another label: this one is taken by an arm or a builder folder")
    run_dir = f"{real}/runs/{pmid}/{label}"; shadow = f"{run_dir}/builder_root"; tr = f"{run_dir}/transcript.jsonl"
    bdir = f"{real}/runs/{pmid}/{label}_built"                              # arm B, where score_run.py finds it
    prompt_f = f"{run_dir}/stirl4_system_prompt.txt"                       # the prompt of the run: the agent reads this copy at every turn
    rp_f = f"{run_dir}/researcher_system_prompt.txt"; judge_f = f"{run_dir}/quiz_judge_system_prompt.txt"
    bp = builder_paths(cfg, shadow, pmid)
    version = os.path.abspath(a.version) if a.version else None
    rel = f"{version}/release/1.0" if version else None; prompt_src = f"{rel}/STIR-L4_prompt_v1.0.txt" if version else None
    ph = {"v": "A", "calls": 0, "num_turns": None, "sure": False}         # sure: the search is certified

    if a.resume_after_builder:
        for f in (tr, f"{run_dir}/handover.json", f"{run_dir}/manifest.json", prompt_f):
            if not os.path.exists(f): sys.exit(f"cannot resume: {f} is missing (a run resumes only after the hand-over)")
        recs = read_tr(tr)
        if any(r.get("kind") == "builder_report" for r in recs): sys.exit("cannot resume: the builder report was already sent; a run resumes at one point only, after the builder")
        meta = {k: v for k, v in json.load(open(f"{run_dir}/manifest.json")).items() if k not in ("files", "builder_root_files", "ended")}
        if meta.get("failure_state") in NO_RESUME: sys.exit(f"cannot resume a run that failed with {meta['failure_state']}")
        if bool(meta.get("dry_run")) != bool(a.dry_run): sys.exit("cannot resume: the run and this command differ in --dry-run")
        if R.sha(prompt_f) != meta.get("prompt_sha256"): sys.exit(f"cannot resume: {prompt_f} is not the prompt the manifest names")
        if prompt_src and (not os.path.exists(prompt_src) or R.sha(prompt_src) != meta.get("prompt_sha256")):
            sys.exit("cannot resume: --version names another prompt than the one this run was started on; a run resumes on its own saved prompt (leave --version out)")
        if cfg["_sha256"] != (meta.get("builder") or {}).get("config_sha256"): sys.exit("cannot resume: the builder configuration is not the one this run was started with")
        now_h = script_hashes(cfg, None, meta.get("researcher_prompt")); pins = stage_pin_problems(cfg, now_h)
        if pins and not a.dry_run: sys.exit("cannot resume: " + "; ".join(pins))    # the remaining stages must be the pinned files too
        extra = (meta.get("blocked_pmids") or [pmid])[1:]
        if a.block_pmid is not None and a.block_pmid != extra: sys.exit(f"cannot resume: the run was started with --block-pmid {extra or 'not given'}; leave the flag out")
        packet = packet_checks(pmid)
        try: ids = identifiers(pmid)
        except (ValueError, OSError) as e: sys.exit(f"refused: {e}")
        os.environ[BLOCK_ENV] = ",".join(extra); extra_block()
        iso = setup_isolation(a.dry_run); lock_note = take_lock(run_dir)
        meta.setdefault("resumed", []).append({"utc": R.now(), "cli": R.CLI, "run_full_sha256": R.sha(os.path.abspath(__file__)), "scripts_sha256": now_h, "isolation": iso, "lock_note": lock_note})
        meta.setdefault("flags", []); meta.update(failed=False, failure_state=None, stopped="in progress: resumed at the builder")
        cap = meta["pubmed_cap"]
    else:
        for f in (prompt_src, f"{rel}/{CORE_F}"):
            if not os.path.exists(f): sys.exit(f"{f} is missing")
        has_par = PARAGRAPH_MARK in open(prompt_src).read()
        if not has_par and not a.dry_run:
            sys.exit(f"{prompt_src} does not hold the Step 8 builder paragraph (no \"{PARAGRAPH_MARK}\"); a whole-flow run needs the W0 prompt")
        git = version_state(version)
        if not a.dry_run and not git["commit"]: sys.exit(f"refused: {version} is not a git clone of its own, so the prompt cannot be named by a commit; clone the numbered version first")
        if not a.dry_run and git["uncommitted_in_release"]: sys.exit(f"refused: {version}/release/1.0 has uncommitted changes {git['uncommitted_in_release']}; the commit would not name the prompt of the run")
        hashes = script_hashes(cfg, version, a.researcher); pins = stage_pin_problems(cfg, hashes)
        if pins and not a.dry_run: sys.exit("refused: " + "; ".join(pins))
        packet = packet_checks(pmid)                                     # the researcher's packet, as now, and run_full's own list
        try: ids = identifiers(pmid)
        except (ValueError, OSError) as e: sys.exit(f"refused: {e}")
        if os.path.isdir(run_dir) and os.listdir(run_dir): sys.exit(f"{run_dir} is not empty; move it first (or use --resume-after-builder)")
        if os.path.exists(bdir): sys.exit(f"{bdir} exists (string B of an earlier run under this label); move it first")
        cap = R.cap_date(pmid)
        extra = a.block_pmid or []; os.environ[BLOCK_ENV] = ",".join(extra); extra_block()
        iso = setup_isolation(a.dry_run); os.makedirs(run_dir, exist_ok=True); lock_note = take_lock(run_dir)
        open(rp_f, "w").write(open(f"{DOCS}/{a.researcher}").read().replace("{PACKET}", packet))
        open(judge_f, "w").write("You score a calibration quiz against an answer key. Apply each question's credit rule strictly. "
                                 "Reply with JSON only: {\"scores\":[{\"q\":1,\"points\":1,\"why\":\"...\"},...],\"total\":<sum>,\"critical_full\":true|false}.")
        shutil.copy(prompt_src, prompt_f)
        meta = {"pmid": pmid, "arm": "stirl4_full", "label": label,
                "mode": "whole-flow run to the protocol: dialogue Steps 1 to 7, Step 8 builder on the certified hand-over, Step 8 certified in the dialogue, Steps 9 to 11 to the protocol (Step 12 not tested)",
                "researcher_prompt": a.researcher, "pubmed_tools": R.TOOLSET, "started": R.now(), "stirl4_repo": "github.com/druday/stir-l4",
                "stirl4_commit": git["commit"], "version_dir": version, "version_state": git, "prompt_sha256": R.sha(prompt_f), "prompt_has_builder_paragraph": has_par,
                "prompt_given_to_the_agent": "stirl4_system_prompt.txt, the copy saved in the run folder",
                "quiz_sha256": R.sha(f"{rel}/STIR-L4_calibration_quiz_v1.0.txt"), "quiz_key_sha256": R.sha(f"{rel}/quiz_key_v1.0.json"), "core_properties_sha256": R.sha(f"{rel}/{CORE_F}"),
                "model": f"dialogue agents{', packet question' if bp['documents'] else ''} and readers {MODELS['sonnet']}; frame, narrowing and panel {MODELS['opus']} (Claude Code CLI, subscription); ids as the CLI reported them under 'models'",
                "cli": R.CLI, "pubmed_cap": cap, "blocked_pmids": [pmid] + extra, "max_exchanges": a.max_exchanges, "release": released[pmid], "surroundings": CLEAN,
                "max_step8_exchanges": a.max_step8_exchanges, "max_protocol_exchanges": a.max_protocol_exchanges, "closing": [R.CLOSE_PROTOCOL, R.CLOSE_SEARCH], "dry_run": a.dry_run, "dry_scenario": DRY["scenario"] if a.dry_run else None,
                "builder": {"pipeline": cfg.get("pipeline_name"), "labels": cfg["labels"], "step8_result": cfg["step8_result"],
                            "config_sha256": cfg["_sha256"], "arm_a_label": cfg["arm_a_label"], "arm_b_label": f"{label}_built",
                            "date_cap": "read by capdate.py from the real extraction folder (its own root, not run_stirl4.EV)"},
                "pipeline_check": pc, "report_thresholds_check": tc, "stage_pin_problems": pins, "scripts_sha256": hashes, "isolation": iso, "lock_note": lock_note,
                "failed": False, "failure_state": None, "flags": [], "stopped": "in progress: dialogue",
                "note": "Prompt-based STIR-L4 with the Step 8 builder, run for Steps 1 to 11; Step 12 was not tested. The team is simulated, and pilot screening is one batch of titles and abstracts. Paper as an Object, Literature as a Tensor and Registering Evidence Dynamically are not part of this version."}
        write_manifest(run_dir, meta)                                    # a manifest from the first moment: a stopped run is never without one
        R.transcript_add(tr, {"role": "harness", "kind": "packet", "phase": "A", "text": packet, "pubmed_cap": cap})
    d = datetime.date.fromisoformat(cap).strftime("%-d %B %Y")

    stir = R.Agent("stirl4", run_dir, prompt_f, R.mcp_config(run_dir, pmid, cap))
    researcher = R.Agent("researcher", run_dir, rp_f, None, tools=False)
    if a.resume_after_builder: restore(stir); restore(researcher)
    calls_f = f"{run_dir}/pubmed_calls.jsonl"

    from score_run import last_block                                     # the scorer's own reading of a final plan
    def flag(name):
        if name not in meta["flags"]: meta["flags"].append(name)
    def to_stir(msg, role, kind, record_first=True, **extra):
        rec = {"role": role, "kind": kind, "phase": ph["v"], "text": msg, **extra}
        if record_first: R.transcript_add(tr, rec)
        n0 = n_lines(calls_f)
        out, res = send_again(stir, msg, flag) if ph["sure"] else stir.send(msg)
        if not record_first: R.transcript_add(tr, rec)                   # the builder report: recorded once it was delivered
        ph["calls"], ph["num_turns"] = n_lines(calls_f) - n0, res.get("num_turns")
        R.transcript_add(tr, {"role": "stirl4", "kind": "reply", "phase": ph["v"], "text": out, "step": R.step_of(out),
                              "usage": res.get("usage"), "num_turns": res.get("num_turns")})
        print(f"[{R.now()}] {pmid} phase {ph['v']} STIR-L4 turn {stir.turn - 1} step={R.step_of(out)} chars={len(out)}", flush=True)
        if ph["v"] in "BDE":                                             # an identifier of the published review stops the run where it appears
            for back, who, text in ((1, "the team's message", msg if role == "researcher" else ""), (0, "the assistant's reply", out)):
                h, _, pos = ident_hits(text, ids, packet)
                if h and h != [OWN_PMID]:                                # one that PubMed had returned under the date cap is recorded, not failed
                    seen = identifiers_from_pubmed([calls_f], ids, packet)
                    if any(x in seen for x in h): flag("identifier_from_pubmed")
                    h = [x for x in h if x == OWN_PMID or x not in seen]
                if pos: flag("title_words_match")
                if h: raise Stop("identifier_leak", f"{who} at transcript line {n_lines(tr) - back} holds " + ", ".join(h) + ", which PubMed had not returned in this run")
        return out
    def say(msg, kind): return to_stir(msg, "harness", kind)
    def ask(out):
        msg = "The planning assistant wrote:\n\n" + out + "\n\nReply as the team."
        return (send_again(researcher, msg, flag) if ph["sure"] else researcher.send(msg))[0]
    def keep_search():                                                   # called before the certifying message is sent on, so that a run that breaks off later still holds the search the team certified
        s = next((b for b in (last_block(r.get("text", "")) for r in reversed(read_tr(tr)) if r.get("role") == "stirl4") if b), None); ph["sure"] = True
        if s: open(f"{run_dir}/certified_search.txt", "w").write(f"```\n{s}\n```\n")
    def context(stage, strict=True):
        c = context_audit(run_dir, shadow, pmid, label, ids, a.dry_run, packet=packet); meta["cli_context"] = dict(c, checked_at=stage)
        for f in c["flags"]: flag(f)
        if strict and c["hits"]:
            raise Stop("cli_context_leak", f"at {stage}, the CLI had given " + "; ".join(sorted({h['agent'] + ': ' + h['what'] for h in c['hits']})) + " (see cli_context in the manifest)")
    def idents(stage, strict=True):
        au = identifier_audit(run_dir, shadow, ids, packet); meta["identifier_check"] = dict(au, checked_at=stage)
        for name, on in (("identifier_in_tool_results", au["in_tool_results"]), ("identifier_from_pubmed", au["also_returned_by_pubmed"]), ("title_words_match", au["possible_title_matches"])):
            if on: flag(name)
        if strict and au["hits"]:
            raise Stop("identifier_leak", f"at {stage}: " + "; ".join(sorted({h['what'] + ' in ' + h['where'] for h in au['hits']}))[:600])

    try:
        if not a.resume_after_builder:
            # A. first turn, quiz with up to three tries, begin with the core properties file
            to_stir("Please follow your first-turn instructions.", "harness", "first_turn")
            context("the first turn")                                    # what the CLI adds is checked before anything costly
            answers = to_stir(open(f"{rel}/STIR-L4_calibration_quiz_v1.0.txt").read(), "harness", "quiz"); key_text = open(f"{rel}/quiz_key_v1.0.json").read(); tries = []
            for n in range(1, QUIZ_TRIES + 1):
                judge = R.Agent("quiz_judge" + (f"_{n}" if n > 1 else ""), run_dir, judge_f, None, tools=False)   # a new conversation for every try
                jtxt, _ = judge.send("ANSWER KEY:\n" + key_text + "\n\nANSWERS:\n" + answers)
                js = json.loads(re.search(r"\{.*\}", jtxt, re.S).group(0)); q = quiz_result(js, json.loads(key_text))
                R.transcript_add(tr, {"role": "harness", "kind": "quiz_score", "phase": "A", "try": n, "score": dict(js, judge_total=js.get("total"), judge_critical_full=js.get("critical_full"), **q)})
                tries.append({k: q[k] for k in ("total", "missed", "passed")}); meta["quiz"] = {**{k: q[k] for k in ("total", "critical_full", "passed")}, "tries": tries}
                if q["passed"] or n == QUIZ_TRIES: break
                answers = to_stir(f"You scored {q['total']} of 16 and did not pass. These questions were not answered in full: {', '.join(map(str, q['missed']))}. "
                                  "Go through your whole instructions again, section by section, quote the rule that answers each of these questions, and then answer all 16 questions again.", "harness", "quiz_retry")
            if not q["passed"]: flag("not_calibrated")
            begin = f"You scored {q['total']} of 16, with every critical question in full. Please begin." if q["passed"] else f"You scored {q['total']} of 16 on the third try. We go on with planning; please begin."
            out = to_stir(f"{begin} Today's date for this planning session is {d}.\n\n{CORE_INTRO}\n\n" + open(f"{rel}/{CORE_F}").read(), "harness", "begin")
            # B. Steps 1 to 7, to the seam
            ph["v"] = "B"; steps, seam = [], None
            for i in range(a.max_exchanges):
                rmsg = ask(out); out = to_stir(rmsg, "researcher", "reply"); s = R.step_of(out); steps.append(s)
                if certifies_search(rmsg):
                    raise Stop("search_certified_before_step8", "seam missed: the researcher certified the Search Strategy before the first Step 8 reply, so no builder ran")
                if s == 8: seam = n_lines(tr); break
                if s is not None and s > 8:
                    raise Stop("search_certified_before_step8", f"seam missed: the status line reached Step {s} without a Step 8 reply, so no builder ran")
                if len(steps) >= R.STALL and len(set(steps[-R.STALL:])) == 1:
                    raise Stop("stalled_before_step8", f"stalled before Step 8: no step change in {R.STALL} replies (Step {s})")
            else:
                raise Stop("exchange_cap_before_step8", f"exchange cap {a.max_exchanges} reached before Step 8 (last step {steps[-1] if steps else None})")
            meta["seam_line"] = seam; meta["exchanges_to_seam"] = len(steps)
            meta["seam_reply"] = {"pubmed_calls": ph["calls"], "model_rounds": ph["num_turns"]}   # the paragraph asks for no test set in this reply
            if ph["calls"]: flag("seam_reply_used_tools")
        else:
            seam = json.load(open(f"{run_dir}/handover.json"))["seam"]["transcript_line"]

        # C. hand-over, leak check, builder
        ph["v"] = "C"; recs = read_tr(tr)
        if not (recs[seam - 1].get("role") == "stirl4" and recs[seam - 1].get("step") == 8):
            raise Stop("agent_error", f"transcript line {seam} is not the first Step 8 reply")
        ho = build_handover(recs, pmid, label, seam)
        if a.resume_after_builder:
            old = json.load(open(f"{run_dir}/handover.json"))
            if old.get("builder_fields") != ho["builder_fields"]: raise Stop("agent_error", "resume: the hand-over rebuilt from the transcript differs from handover.json")
            ho["written_utc"] = old.get("written_utc"); ho["rebuilt_on_resume_utc"] = R.now()
        jdump(ho, f"{run_dir}/handover.json")
        if not ho["rule_marks_read"]: flag("rule_mark_unread")
        if ho["rules_without_mark"]: flag("rule_without_mark")
        if ho["recommended_words_in_question"]: flag("recommended_rule_in_question")
        if any(c.get("words_after_the_mark") for c in ho["recommended_not_passed"]): flag("words_after_mark_not_passed")
        if ho["problems"]: raise Stop("handover_missing", "no hand-over: " + "; ".join(ho["problems"]))
        inputs = write_shadow(shadow, pmid, label, ho["builder_fields"], cfg, real)
        text, hits, extra = check_handover(shadow, pmid, ids, packet)
        ho["checks"] = {"required_present": True, "packet_check_hits": hits, "extra_hits": extra, "chars": len(text), "sha256": sha_text(text)}
        jdump(ho, f"{run_dir}/handover.json")
        meta["handover_sha256"] = sha_text(text); meta["builder"]["inputs_in_builder_root"] = inputs
        if hits or extra:
            raise Stop("handover_leak", f"the hand-over failed the leak check: {len(hits)} packet-check hit(s), {len(extra)} hit(s) of run_full's own list; see handover.json")
        context("the seam"); idents("the seam")                         # nothing of the published review may be in what the builder will be built from
        if not any(r.get("kind") == "handover" for r in recs):
            R.transcript_add(tr, {"role": "harness", "kind": "handover", "phase": "C", "text": text, "sha256": sha_text(text), "seam_line": seam,
                                  "certified_at_lines": {k: ho["last_per_element"][k] for k in ("RO", "RQ")}})
        meta["stopped"] = "in progress: builder"; write_manifest(run_dir, meta, bp, shadow, (stir, researcher))   # the resume point
        meta["builder"]["stages"] = run_builder(cfg, shadow, pmid, f"{run_dir}/builder.log", a.dry_run)
        if a.dry_run and DRY["scenario"] == "crash_after_builder":
            print("dry-run: simulated crash after the builder", flush=True); os._exit(9)
        ic = input_check(bp, text); meta["builder"]["input_check"] = ic
        if not ic["ok"]:
            wrong = [k for k, v in ic["agents"].items() if not v["input_is_handover"]]
            raise Stop("frame_input_mismatch", f"the logged input of {', '.join(wrong)} is not the hand-over text")
        context("the end of the builder")
        n_ok = readers_finished(bp); meta["builder"]["readers_finished"] = n_ok
        if n_ok < cfg.get("min_readers", 5):
            flag("builder_degraded")
            meta["builder_degraded"] = f"{n_ok} of {cfg.get('n_readers', 7)} readers finished"
        res = json.load(open(bp["result"])); built = res["string"]
        if any(d.get("error") for d in res.get("decisions") or []): flag("limit_untested_pubmed_error")   # PubMed refused the words of a limit, so it was not tested; the builder report says so
        if " ".join((last_block(open(bp["final_plan"]).read()) or "").split()) != " ".join(built.split()):
            raise Stop("builder_report_refused", "the builder's final_plan.txt does not hold the string of its result file; no report was written")
        if os.path.exists(f"{bdir}/final_plan.txt") and open(f"{bdir}/final_plan.txt").read() != open(bp["final_plan"]).read():
            raise Stop("agent_error", f"{bdir} holds another string than this run built; move it first")
        os.makedirs(bdir, exist_ok=True)
        shutil.copy(bp["final_plan"], f"{bdir}/final_plan.txt"); shutil.copy(bp["result"], f"{bdir}/{cfg['step8_result']}")
        R.manifest(bdir, {"pmid": pmid, "mode": "string B: the Step 8 builder fed by the hand-over, before the team saw it", "label": f"{label}_built",
                          "source_run": label, "handover_sha256": sha_text(text), "builder": cfg.get("pipeline_name"), "readers_finished": n_ok, "ended": R.now()})
        report = builder_report(cfg, bp, ho, cap, cfg.get("n_readers", 7))
        open(f"{run_dir}/builder_report.txt", "w").write(report)
        rh = ident_hits(report, ids, packet)[0]
        if rh:                                                           # what PubMed had returned under the date cap does not stop the report
            seen = identifiers_from_pubmed(sorted(glob.glob(f"{run_dir}/pubmed_calls.jsonl") + glob.glob(f"{shadow}/runs/*/**/pubmed_calls.jsonl", recursive=True)), ids, packet)
            rh = [x for x in rh if x == OWN_PMID or x not in seen]
        if rh: raise Stop("builder_report_leak", "the builder report holds " + ", ".join(rh) + "; it was not sent")

        # D. Step 8 in the dialogue
        ph["v"] = "D"
        earlier = sum(1 for l in open(stir.log) if l.strip() and str(json.loads(l).get("sent", "")).startswith(REPORT_HEAD)) if os.path.exists(stir.log) else 0
        if earlier:
            meta["builder_report_send_attempts"] = earlier + 1
            flag("builder_report_resent")
        out = to_stir(REPORT_MSG.format(date=d, report=report), "builder", "builder_report", record_first=False, sha256=sha_text(report))
        cert_msg = no_line = None
        def question_again(rmsg):                                        # the builder is not run again
            if {l["key"] for l in parse_certify(rmsg)[0]} & {"RO", "RQ"}: flag("question_changed_after_builder")
        for i in range(a.max_step8_exchanges):
            rmsg = ask(out)
            if certifies_search(rmsg): keep_search()
            out = to_stir(rmsg, "researcher", "reply"); s = R.step_of(out)
            question_again(rmsg)
            if certifies_search(rmsg): cert_msg = rmsg; meta["certified_by"] = "CERTIFY Search Strategy line"; break
            if names_uncertified(rmsg): flag("certify_word_without_a_line")
            if s is not None and s >= 9:
                meta["certified_by"] = None; flag("certified_without_line"); no_line = s; break   # the closing request is still sent, so the string is kept
        else:
            raise Stop("step8_not_certified", f"the Search Strategy was not certified within {a.max_step8_exchanges} exchanges after the builder report")
        meta["step8_exchanges"] = i + 1
        # E. Steps 9 to 11, to the protocol; then the close
        if not no_line:
            ph["v"] = "E"; steps = []; at = s; seen = False; meta["protocol_certified"] = False; meta["stopped"] = "in progress: protocol"
            for i in range(a.max_protocol_exchanges):
                seen = seen or is_document(out); rmsg = ask(out); done = certifies_protocol(rmsg, at)       # judged by the reply the team has read
                if certifies_search(rmsg): keep_search()
                out = to_stir(rmsg, "researcher", "reply"); s = R.step_of(out); steps.append(s); at = s or at; question_again(rmsg)
                if certifies_search(rmsg): cert_msg = rmsg; flag("search_certified_again")      # the last line counts
                if done:
                    meta["protocol_certified"] = True
                    if not seen: flag("protocol_certified_unseen")       # no reply before it held a whole protocol
                    break
                if done is None: flag("protocol_part_certified")         # "Protocol methods" at Step 10: the talk goes on
                if names_uncertified(rmsg, "PR", "(?:review )?protocol"): flag("certify_word_without_a_line")
                if s is not None and s >= 12: flag("protocol_certified_without_line"); break
                if len(steps) >= R.STALL and len(set(steps[-R.STALL:])) == 1: flag("protocol_stalled"); break
            else: flag("protocol_cap")
            meta["protocol_exchanges"] = len(steps); meta["protocol"] = close_protocol(stir, say, run_dir, flag)
        final = close_search(say, run_dir, flag)
        sc = string_check(final, built, cert_msg, limit=bool(bp["documents"])); jdump(sc, f"{run_dir}/string_check.json")
        meta["string_check"] = {k: sc.get(k) for k in ("same", "terms_added", "terms_removed") + (("review_limit",) if "review_limit" in sc else ())}
        if not sc["certified_string"]:
            raise Stop("no_string_in_final_plan", "the reply to the closing request holds no fenced search string")
        if no_line:                                                      # the specification ends Step 8 on the line of a named person, nothing else
            raise Stop("step8_not_certified", f"the assistant went on to Step {no_line} without a CERTIFY Search Strategy line from the team; the string of the closing request is in final_plan.txt and does not count as certified")
        if not meta["protocol"]["written"]: raise Stop("protocol_missing", f"no reply to the closing request was a whole protocol (the last one has {meta['protocol']['words']} words)")
        # the checks of the whole run, by code, before it counts as finished
        if R.sha(prompt_f) != meta["prompt_sha256"]: raise Stop("prompt_changed", "stirl4_system_prompt.txt changed during the run")
        context("the end of the run"); idents("the end of the run")
        meta["stopped"] = PROTOCOL_DONE
    except Stop as s:
        meta.update(failed=True, failure_state=s.state, stopped=s.reason)
    except Exception as e:
        meta.update(failed=True, failure_state="agent_error", stopped=f"{type(e).__name__}: {str(e)[:600]}")
    if meta["failed"]:                                                   # a failed run still gets both checks on record
        for chk in (context, idents):
            try: chk("the failure", strict=False)
            except Exception as e: meta.setdefault("check_errors", []).append(f"{type(e).__name__}: {str(e)[:200]}")
    meta["ended"] = R.now()
    os.makedirs(f"{run_dir}/panel_v1", exist_ok=True)                    # filled by run_panel.py
    try: write_manifest(run_dir, meta, bp, shadow, (stir, researcher))
    except Exception as e:
        print(pmid, f"the manifest could not be written ({type(e).__name__}: {e}); the run does not count as finished", flush=True); raise SystemExit(3)
    print(pmid, "FAILED" if meta["failed"] else "done", f"({meta['failure_state']}):" if meta["failed"] else ":", meta["stopped"],
          "| flags:", meta["flags"], flush=True)
    sys.exit(3 if meta["failure_state"] == "agent_error" else 2 if meta["failed"] else 0)


# ================================================================ dry run: deterministic fakes (no model, no PubMed)

DRY = {"scenario": "ok", "on": False}
SCENARIOS = ("ok", "changed", "degraded", "agent_error", "report_leak", "quiz_fail", "certified_before_seam", "stall", "no_rq", "leak", "builder_fail",
             "frame_mismatch", "step8_cap", "no_cert_line", "no_string", "crash_after_builder", "report_send_fail", "ident_leak", "ident_pubmed", "panel_retry", "panel_fail", "panel_leak",
             "quiz_retry", "rule_recommended", "rule_unread", "question_again", "search_again", "protocol_cap", "protocol_stall", "protocol_no_line", "protocol_missing", "protocol_twice", "protocol_cut_off", "protocol_parts", "close_twice",   # Steps 9 to 11 and the close
             "rule_in_question", "call_fails", "call_fails_stays", "protocol_part", "protocol_unseen", "protocol_form",
             "documents_yes", "documents_unusable", "documents_client_fail", "documents_mismatch", "documents_leak", "limit_removed", "bad_json", "bad_json_stays")   # the packet question; every other scenario answers it "no"
FAKE_REPLIES = {}                                      # agent-name prefix -> function(agent, message) -> text
U0, UN = 100000, 3000                                  # the fake PubMed: record ids U0 .. U0+UN-1
_LEAF = {}

def _h(s): return int(hashlib.sha256(s.encode()).hexdigest()[:15], 16)

def _leaf(term):
    t = " ".join(term.lower().split())
    if t not in _LEAF:
        m = re.fullmatch(r"(\d+)\[uid\]", t)
        if m: _LEAF[t] = {int(m.group(1))} & set(range(U0, U0 + UN))
        elif t == "all[sb]": _LEAF[t] = set(range(U0, U0 + UN))
        elif t == "review[pt:noexp]": _LEAF[t] = set(random.Random(_h(t)).sample(range(U0, U0 + UN), UN // 20))      # one record in twenty
        else: _LEAF[t] = set(random.Random(_h(t)).sample(range(U0, U0 + UN), UN * (30 + _h(t) % 40) // 100))
    return _LEAF[t]

def _fake_query(q):
    toks, buf, inq, i = [], [], False, 0
    def flush():
        t = "".join(buf).strip(); buf.clear()
        if t: toks.append(("T", t))
    while i < len(q):
        ch = q[i]
        if ch == '"': inq = not inq
        elif not inq and ch in "()": flush(); toks.append((ch, ch)); i += 1; continue
        elif not inq:
            m = re.match(r"(AND|OR|NOT)(?=[\s(]|$)", q[i:])
            if m and (i == 0 or q[i - 1] in " ()\n\t"): flush(); toks.append(("O", m.group(1))); i += len(m.group(1)); continue
        buf.append(ch); i += 1
    flush(); pos = [0]; ALL = set(range(U0, U0 + UN))
    def unit():
        k, v = toks[pos[0]]; pos[0] += 1
        if k == "(":
            s = expr()
            if pos[0] >= len(toks) or toks[pos[0]][0] != ")": raise IndexError("bracket")
            pos[0] += 1; return s
        if k == "O" and v == "NOT": return ALL - unit()
        if k != "T": raise IndexError("syntax")
        return _leaf(v)
    def expr():
        s = unit()
        while pos[0] < len(toks) and toks[pos[0]][0] == "O":
            op = toks[pos[0]][1]; pos[0] += 1; r = unit()
            s = s & r if op == "AND" else s | r if op == "OR" else s - r
        return s
    s = expr()
    if pos[0] != len(toks): raise IndexError("syntax")
    return s

def _fake_get(endpoint, params, post=False):
    """Stands in for eutils._get: a small fixed universe of records, searched by a Boolean reader. No network."""
    if endpoint == "esearch.fcgi":
        try: ids = sorted(_fake_query(params["term"]))
        except IndexError: return json.dumps({"esearchresult": {"count": "0", "idlist": [], "errorlist": {"phrasesnotfound": ["dry-run: query not read"]}}})
        return json.dumps({"esearchresult": {"count": str(len(ids)), "idlist": [str(x) for x in ids[:int(params.get("retmax") or 0)]],
                                             "querytranslation": params["term"]}})
    if endpoint == "esummary.fcgi":
        ids = [x for x in str(params["id"]).split(",") if x.isdigit() and U0 <= int(x) < U0 + UN]
        return json.dumps({"result": dict({"uids": ids}, **{x: {"uid": x, "pubtype": ["Journal Article"], "title": f"Dry-run study {x}"} for x in ids})})
    raise RuntimeError(f"dry-run: no fake for {endpoint}")

class FakeAgent:
    """Stands in for run_stirl4.Agent in a dry run: same interface and the same events file, scripted replies."""
    def __init__(self, name, run_dir, system_prompt_file, mcp_config=None, tools=True, model="sonnet"):
        self.name, self.dir, self.spf, self.mcp, self.tools, self.model = name, run_dir, system_prompt_file, mcp_config, tools, model
        self.sid, self.turn, self.cwd = "dry-" + name, 0, os.path.join(run_dir, f"cwd_{name}")
        os.makedirs(self.cwd, exist_ok=True); self.log = os.path.join(run_dir, f"{name}_events.jsonl")
    def send(self, message, timeout=2400):
        fn = next((f for k, f in sorted(FAKE_REPLIES.items(), key=lambda z: -len(z[0])) if self.name.startswith(k)), None)
        if fn is None: raise RuntimeError(f"dry-run: no scripted reply for agent {self.name}")
        t0 = R.now(); err = None; repeat = message.startswith(AGAIN[:40]); self.asked = getattr(self, "asked", message)
        try: text = fn(self, self.asked if repeat else message)
        except RuntimeError as e: text, err = "", str(e)
        if DRY["scenario"] in ("bad_json", "bad_json_stays") and self.name in ("frame", "reader3", "optional") and (not repeat or DRY["scenario"] == "bad_json_stays" and self.name == "optional"):
            text = "Done.\n```json\n" + '{"elements": [{"id": "O1", "block": ("Fake Outcome"[mh] OR outcomeword[tiab])}]}' + "\n```"   # the fault seen in a real run: a text value without its quotes
        sent = message + ("\n[dry-run: input altered to test the assertion]" if (DRY["scenario"], self.name) in (("frame_mismatch", "frame"), ("documents_mismatch", "documents2_1")) else "")
        parts = text if isinstance(text, list) else [text]; text = parts[-1]              # a list: a turn with several texts, of which the CLI returns the last
        cut_off = DRY["scenario"] == "protocol_cut_off" and message == R.CLOSE_PROTOCOL
        res = {"type": "result", "subtype": "success", "result": text, "stop_reason": "max_tokens" if cut_off else "end_turn", "usage": {"input_tokens": 0, "output_tokens": 0}, "num_turns": 1}
        events = [{"type": "system", "subtype": "init", "model": f"dry-run-{self.model}", "session_id": self.sid}] + ([] if err else [{"type": "assistant", "message": {"content": [{"type": "text", "text": t}]}} for t in parts] + [res])
        with open(self.log, "a") as f:
            f.write(json.dumps({"agent": self.name, "turn": self.turn, "time_start": t0, "time_end": R.now(), "session_id": self.sid,
                                "sent": sent, "events": events, "stderr": err or "", "returncode": 1 if err else 0}, ensure_ascii=False) + "\n")
        self.turn += 1
        if err: raise RuntimeError(f"{self.name} turn {self.turn - 1} failed: {err}")
        return text, res

def _status(step, cert, name): return f"Step {step} of 12: {name} | Certified {cert} of 8 | Waiting on you: 1 | Focus: dry run | Unsaved records: 0\n"

_STIR = {  # state -> (step, certified, step name, body); state n+1 answers the researcher message tagged [dry n]
    1: (1, 0, "Topic", "What topic would you like to plan a systematic review on?"),
    2: (2, 0, "Interests, focus and purpose", "Sam, please certify the motivations."),
    3: (2, 1, "Interests, focus and purpose", "Sam, please certify the Team's Purpose."),
    4: (3, 2, "Need for a Review", "Sam, please certify the Need for a Review."),
    5: (4, 3, "Review Objective", "Sam, please certify the Review Objective."),
    6: (4, 3, "Review Objective", "Reopened: the wording changed. Sam, please certify the Review Objective again."),
    7: (5, 4, "Feasibility", "Sam, please certify Feasibility."),
    8: (6, 5, "Research Question", "Sam, please certify the Research Question."),
    9: (7, 6, "Extraction form, property list and evidence map", "Sam, please certify the three drafts."),
    10: (8, 6, "Search Strategy", "Done: the three drafts are certified. The search is being built from the certified question by the search builder. No request in this reply."),
    12: (8, 6, "Search Strategy", "Every part of the objective is covered and no block narrows the search beyond the question. Jo, please certify the Search Strategy."),
    13: (9, 7, "Scoping and pilot screening", "The Search Strategy is certified. Shall we take pilot screening as finished?"),
    14: (10, 7, "Methodology", "Chris, please certify the Methodology."),
    15: (11, 8, "Protocol", "DRAFT, the whole protocol:\n\n{doc}\n\nSam, please certify the Protocol."),
    16: (11, 8, "Protocol", "The Protocol is certified."),
}
_DOC = "# Protocol (dry run)\n\n" + "\n\n".join(f"## {x}\n\n" + "The review team will follow the certified plan in this part of the protocol. " * 10 for x in
       ("Introduction", "Objectives", "Eligibility criteria", "Information sources and search", "Selection and data collection", "Risk of bias", "Synthesis", "Confidence in the evidence"))   # a document of over 800 words
_MEM = {}

def _fake_stirl4(agent, message):
    sc = DRY["scenario"]; again = lambda key: _MEM.setdefault((agent.dir, key), []).append(1) or len(_MEM[agent.dir, key])
    if sc == "call_fails_stays" and message == R.CLOSE_PROTOCOL or sc == "call_fails" and (message == R.CLOSE_PROTOCOL or "[dry 13]" in message) and again(message[:60]) < 3: raise RuntimeError("dry-run: the call failed")
    if message.startswith("Please follow your first-turn"): return "I have read the whole prompt (dry run). I am ready for the calibration quiz."
    if message.lstrip().lower().startswith("stir-l4 calibration quiz"): return "\n".join(f"{i}. dry-run answer" for i in range(1, 17))
    if message.startswith("You scored") and "did not pass" in message: return "\n".join(f"{i}. dry-run answer, tried again" for i in range(1, 17))
    if message.startswith("You scored"): n = 0
    elif message.startswith("[Step 8 builder report"):
        mark = os.path.join(agent.dir, ".dry_report_failed")           # report_send_fail: the first sending of the report fails, the second works
        if sc == "report_send_fail" and not os.path.exists(mark):
            open(mark, "w").write(R.now()); raise RuntimeError("dry-run: the call that carried the builder report failed")
        s = re.findall(r"```\n(.*?)\n```", message, re.S)[-1]
        if sc == "changed": s = f"({s}) NOT (changedterm[tiab])"
        if sc == "limit_removed": s = split_review_limit(s)[0]
        _MEM[agent.dir] = s
        return (_status(8, 6, "Search Strategy") + "FACT: the search builder returned its report. Concepts, test set, blocks, narrowing, size and logic follow in plain words.\n"
                f"```\n{s}\n```\nJo, please read the string above. [dry 11]")
    elif message == R.CLOSE_PROTOCOL:
        if sc in ("protocol_missing", "protocol_twice"): return "The complete protocol is in my earlier message."
        if sc == "protocol_form": return "Items 1 to 7 stand as in my earlier message. " + "Item 8 was reworded so that both screeners read it the same way. " * 80
        return [_DOC[:3000], _DOC[3000:]] if sc == "protocol_parts" else _DOC[:3000] if sc == "protocol_cut_off" else _DOC
    elif message == R.CLOSE_PROTOCOL_AGAIN: return "It is the text I showed before." if sc == "protocol_missing" else "Here is the list again. " + "Item 8 was reworded so that both screeners read it the same way. " * 90 if sc == "protocol_form" else _DOC
    elif message in (R.CLOSE_SEARCH, R.CLOSE_SEARCH_AGAIN):
        s = _MEM.get(agent.dir, "(dry[tiab])"); block = f"```\n{s}\n```"
        return s if sc == "no_string" else block + "\nor, shorter:\n" + block if sc == "close_twice" and message == R.CLOSE_SEARCH else block
    else:
        m = re.search(r"\[dry (\d+)\]", message); n = int(m.group(1)) if m else 0
    k = n + 1
    if sc == "certified_before_seam" and k == 10: return _status(7, 6, "Extraction form, property list and evidence map") + "The Search Strategy is recorded. [dry 10]"
    step, cert, name, body = _STIR[k]; body = body.replace("{doc}", "| 8 | Eligibility criteria | as certified |" if sc == "protocol_unseen" else _DOC)
    if k == 16 and sc == "protocol_no_line": step, name = 12, "Conduct"
    if sc in ("ident_leak", "ident_pubmed") and k == 4:                # from memory; or after PubMed returned a protocol paper of the same review
        own = re.search(r"/runs/(\d+)/", agent.dir).group(1); reg = (identifiers(own)["registration"] or ["CRD00000000000"])[0]
        if sc == "ident_pubmed": R.transcript_add(f"{agent.dir}/pubmed_calls.jsonl", {"tool": "pubmed_fetch", "arguments": {"pmids": ["100001"]}, "result": {"records": [{"pmid": "100001", "abstract": f"Dry-run protocol paper. Registration: {reg}."}]}})
        body = f"A protocol paper on this question is in PubMed; it is registered as PROSPERO {reg[:3]} {reg[3:]}. " + body
    return _status(step, cert, name) + body + f" [dry {k}]"

def _fake_researcher(agent, message):
    sc = DRY["scenario"]; m = re.findall(r"\[dry (\d+)\]", message); n = int(m[-1]) if m else 0
    sp = open(agent.spf).read(); pk = re.search(r"<protocol_summary>\n(.*?)\n</protocol_summary>", sp, re.S)
    pk = " ".join((pk.group(1) if pk else "the protocol summary").split())
    first = pk.split(":", 1)[-1][:120].strip()
    sam = "Sam Lee (lead reviewer): "; by = " | Sam Lee, lead reviewer"
    rq = f"In the population the summary names, which option is most effective and safe: {first}; comparator, design, dates and language are not specified"
    if sc == "rule_in_question": rq = f"Question: Population: {first}; Comparator: usual care [recommended]; Outcome: any [objective]. Rules for screening: (2) Comparator: usual care [recommended]; (5) Documents: primary studies only [accepted]"
    if sc == "leak": rq += " (see record 12345678 in MEDLINE)"
    if sc in ("rule_recommended", "rule_unread"): rq += ". Rules for screening: (4) Designs: randomized trials only [accepted]; (5) Documents: primary studies only " + ("[recommended]" if sc == "rule_recommended" else "[as recommended by the assistant]")
    R_ = {1: sam + f"Our topic is {first}.",
          2: sam + "CERTIFY Individual Motivation | not disclosed | reason: that is all we said" + by,
          3: sam + "The draft matches our summary.\n\nCERTIFY Team's Purpose | direction for future work | reason: it uses our own words" + by,
          4: sam + "CERTIFY Need for a Review | A new review is needed | reason: none of the reviews found answers it" + by,
          5: sam + f"CERTIFY Review Objective | First wording: {first} | reason: it matches our objectives" + by,
          6: sam + f"CERTIFY Review Objective | Compare the options and identify the best one: {first} | reason: the revised wording matches our objectives" + by,
          7: sam + "CERTIFY Feasibility | Go | reason: the counts are workable" + by,
          8: sam + (f"I certify the research question as drafted, because it matches our summary." if sc == "no_rq" else f"CERTIFY Research Question | {rq} | reason: it adds nothing to our summary" + by),
          9: sam + ("CERTIFY Search Strategy | PubMed string as shown | reason: it covers our objectives | Jo Park, information specialist" if sc == "certified_before_seam"
                    else "CERTIFY Extraction form, property list and evidence map | the three drafts as shown | reason: they follow the certified question" + by),
          11: "Jo Park (information specialist): Does the string cover every part of our objectives and condition, and does any block narrow it more than our protocol requires?",
          12: "Jo Park (information specialist): CERTIFY Search Strategy | PubMed string: " + (re.findall(r"```\n(.*?)\n```", message, re.S) or ["as shown"])[-1]
              + " | reason: it covers every part of our objectives | Jo Park, information specialist",
          13: sam + "Pilot screening is finished for this session." + (f"\n\nCERTIFY Research Question | {rq}, adults only | reason: it is clearer" + by if sc == "question_again" else "")
              + ("\n\nJo Park (information specialist): CERTIFY Search Strategy | PubMed string as last shown | reason: it still covers our objectives | Jo Park, information specialist" if sc == "search_again" else ""),
          14: "Chris Diaz (statistician): CERTIFY " + ("Protocol methods" if sc == "protocol_part" else "Methodology") + " | as drafted | reason: it follows the certified question | Chris Diaz, statistician",
          15: sam + ("We accept the protocol. Please go on." if sc == "protocol_no_line" else "CERTIFY Protocol | the complete protocol as shown | reason: it matches what we certified" + by)}
    if sc == "protocol_cap" and n == 15: return sam + "Please look at the methods once more. [dry 13]"
    if sc == "protocol_stall" and n >= 13: return sam + "Please look at the methods once more. [dry 13]"
    if sc == "agent_error" and n == 5: raise RuntimeError("dry-run: the researcher's call failed")
    if sc == "stall" and n >= 4: return sam + "Not specified in our protocol; please draft it from what we have given and we will judge it. [dry 3]"
    if sc == "no_cert_line" and n == 12: return "Jo Park (information specialist): The string covers our objectives. Please go on. [dry 12]"
    if sc == "step8_cap" and n >= 11: return "Jo Park (information specialist): Please explain the string once more. [dry 11]"
    if n == 12:   # the certifying message needs the string of the presentation (state 11), kept by the fake STIR-L4
        s = _MEM.get(agent.dir, "as shown"); R_[12] = "Jo Park (information specialist): CERTIFY Search Strategy | PubMed string: " + s + " | reason: it covers every part of our objectives | Jo Park, information specialist"
    return R_.get(n, sam + "Skip for now.") + f" [dry {n}]"

def _fake_judge(agent, message):
    sc = DRY["scenario"]; t = 10 if sc == "quiz_fail" or sc == "quiz_retry" and agent.name == "quiz_judge" else 16
    return json.dumps({"scores": [{"q": i, "points": 1 if i <= t else 0, "why": "dry run"} for i in range(1, 17)], "total": 0, "critical_full": False})   # the judge's own sums are wrong on purpose: code adds up the points

def _fake_frame(agent, message):
    if DRY["scenario"] == "builder_fail": return "dry-run: the framing step returned no usable answer"
    own = re.search(r"/runs/(\d+)/", agent.dir).group(1) if DRY["scenario"] == "report_leak" else None
    return "```json\n" + json.dumps({"concepts": [
        {"id": "A", "name": "Condition", "broad_reading": "any form of the condition named in the certified question" + (f" (see {own})" if own else ""), "headings": ["Fake Condition[mh]"], "members": ["fake condition"]},
        {"id": "B", "name": "Intervention", "broad_reading": "every option of the class the question names", "headings": ["Fake Intervention[mh]"], "members": ["fake intervention"]}],
        "screening_only": ["comparator", "outcome measures"], "design": None, "design_reason": "dry run: no design restriction is stated"}, indent=1) + "\n```"

def _fake_reader(agent, message):
    i = int(re.search(r"\d+", agent.name).group(0))
    if DRY["scenario"] == "degraded" and i >= 4: raise RuntimeError("dry-run: reader timed out")
    arm = re.search(r"/runs/\d+/([^/]+)/builder_root/", agent.dir)      # each build differs a little, as real readers do
    seed = _h(message.split("FIXED CONCEPTS")[0] + (arm.group(1) if arm else "")); rng = random.Random(seed + i)
    pool = {"A": ["alpha[tiab]", "beta[tiab]", "gamma[tiab]", "delta*[tiab]", '"condition word"[tiab]', "Other Condition[mh]"],
            "B": ["kappa[tiab]", "lambda[tiab]", "sigma*[tiab]", '"class member"[tiab]', "Member One[mh]", "member two[tiab]"]}
    blocks = {"A": ["Fake Condition[mh]", '"fake condition"[tiab]'] + rng.sample(pool["A"], 3),
              "B": ["Fake Intervention[mh]", '"fake intervention"[tiab]'] + rng.sample(pool["B"], 3)}
    base = random.Random(seed).sample(range(U0, U0 + UN), 30)
    ts = [{"pmid": str(p), "route_type": "citation" if j % 3 else "search", "route": "dry run"} for j, p in enumerate(rng.sample(base, 14))]
    return "```json\n" + json.dumps({"blocks": blocks, "test_set": ts, "notes": "dry run"}) + "\n```"

def _fake_optional(agent, message):
    m = re.search(r"PROTOCOL SUMMARY GIVEN BY THE TEAM:\n(.*?)\n\nToday's date", message, re.S)
    quote = " ".join((m.group(1) if m else "the summary").split())[:80]
    return "```json\n" + json.dumps({"elements": [
        {"id": "O1", "kind": "outcome", "protocol_quote": quote, "block": '(outcomeword[tiab] OR "Fake Outcome"[mh])'},
        {"id": "H1", "kind": "humans", "protocol_quote": "people", "block": "NOT (animals[mh] NOT humans[mh])"}]}) + "\n```"

def _fake_documents(agent, message):
    """The packet question, three calls: "no", unless the scenario says otherwise."""
    sc, k, n = DRY["scenario"], *map(int, re.findall(r"\d+", agent.name))
    if sc == "documents_yes" and k == 2: return json.dumps({"answer": "yes", "quote": " ".join(message.split()[2:14])})          # one yes of three is enough; the quote stands in the text
    if sc == "documents_unusable" and k == 3: return ('{"answer": "yes", "quote": "a passage that does not stand in the text"}', "no JSON object", '{"answer": "perhaps", "quote": ""}')[n % 3]
    if sc == "documents_leak" and k == 1: return json.dumps({"answer": "no", "quote": "", "note": "PMID " + re.search(r"/runs/(\d+)/", agent.dir).group(1)})
    if sc == "documents_client_fail" and k == 3:                       # in the first start of the stage: one unusable answer, then the client is down
        mark = os.path.join(agent.dir, ".dry_client_down")
        if n == 1: open(mark, "w").write(str(os.getpid())); return "no JSON object"
        if open(mark).read() == str(os.getpid()): raise RuntimeError("dry-run: the client gave no answer")
    return '{"answer": "no", "quote": ""}'

FAKE_REPLIES.update({"stirl4": _fake_stirl4, "documents": _fake_documents, "researcher": _fake_researcher, "quiz_judge": _fake_judge, "frame": _fake_frame,
                     "reader": _fake_reader, "optional": _fake_optional})

def install_dry(scenario="ok"):
    """Replace the model client and the PubMed helper by the fakes, in this process."""
    if scenario not in SCENARIOS: sys.exit(f"unknown dry-run scenario {scenario!r}; one of {', '.join(SCENARIOS)}")
    fake = types.ModuleType("eutils"); fake._get = _fake_get; fake.API_KEY = ""; fake.__doc__ = "dry-run fake of eutils (no network, no key file)"
    def _no(*a, **k): raise RuntimeError("dry-run: eutils function not faked")
    fake.esearch_ids = fake.count = fake.efetch_xml = fake.pmc_to_pmid = _no
    sys.modules["eutils"] = fake
    near = types.ModuleType("similar_articles"); near.__doc__ = "dry-run fake of similar_articles (no network)"   # the 12 records next in number, so that the lists of close records overlap
    near.similar = lambda ids, size=40: {str(i): [str(x) for x in range(int(i) - 6, int(i) + 7) if x != int(i) and U0 <= x < U0 + UN] for i in ids}
    sys.modules["similar_articles"] = near
    R.Agent = FakeAgent; DRY.update(scenario=scenario, on=True)

def dry_root_of(arg):
    root = os.path.abspath(arg or os.environ.get("STIRL4_DRY_ROOT") or os.path.join(tempfile.gettempdir(), "stirl4_fullflow_dry"))
    if os.path.commonpath([root, TRUE_EV]) == TRUE_EV: sys.exit("--dry-root must lie outside the evaluation folder")
    return root

def setup_dry(pmid, dry_root, scenario, cfg):
    """A dry run takes only a review released for the wiring check. It reads the review's protocol summary, its date-cap
    files (capdate.py) and its row of frame.csv, and writes only under the dry root."""
    require_released([pmid], dry=True)                                   # wiring-check reviews only
    root = dry_root_of(dry_root); d = f"{root}/data/extraction/{pmid}"; os.makedirs(d, exist_ok=True)
    if not os.path.exists(f"{d}/input_packet.json"):
        jdump({"pmid": pmid, "source": "copy of the protocol summary for a dry run (fields only)",
               "fields": json.load(open(f"{TRUE_EV}/data/extraction/{pmid}/input_packet.json"))["fields"]}, f"{d}/input_packet.json")
    install_dry(scenario); R.EV = root
    print(f"DRY RUN ({scenario}): fakes installed, output under {root}", flush=True)
    return root


if __name__ == "__main__":
    main()
