"""Builds the table for analyse_protocols.py from the files of the study: one line per review, arm and run.
It only reads files. It makes no PubMed query and calls no language model.

    python3 make_protocol_table.py --set SET --release run_release.json --sets set_description_reviews.csv --runs RUNS --rating OUT \\
        --label stirl4:1=LABEL --label stirl4:2=LABEL --label plain:1=LABEL --label plain:2=LABEL --form fit_form_v1.json [--stops stops.csv] [--log set_log.jsonl] \\
        [--read-counts OUT/fit_second_reading.csv] [--repair SHA=REASON] --out TABLE.csv

  --set      training, validation or test. A review is opened only when the sets file names it for this set and the release file lists it
  --runs     the folder with RUNS/<PubMed number>/scores.json and RUNS/<PubMed number>/<LABEL>/ for every run
  --rating   the folder of the ratings (score_set.py writes it): OUT/key.json = {name: {pmid, arm, run, sha256}}, OUT/beside/ai/<name>.json
             (beside the registered text), OUT/alone/ai/<name>.json (without it), OUT/ratings.json (how each rating ended) and
             OUT/fit/<name>.json (fit_check.py: the answers on fit and the counts). For validation and test OUT/set.json must say that these are
             the real ratings of this set. OUT/<mode>/jobs/ must still be there: each rating is compared with the start that made it
  --form     the public form of the check of fit. The answers must have been made with it. Needed for validation and test
  --read-counts   the list of the second reading, OUT/fit_second_reading.csv (second_reading.py writes it), with yes, no or refused under
             "right" for every counted entry. Each entry must be one of OUT/fit/, with the same words. The columns contradictions_right,
             invented_facts_right and invented_in_notes_right hold the entries that both readings count. Without the list they are empty, and
             the program and the report say so
  --log      set_log.jsonl of the runs. Every try beyond the first, by this log or by the folder runs_stopped beside RUNS, needs a line
             "repeated" or "invalid" in the list of stops. Without it the program says that the two were not compared
  --repair   the first 7 or more characters of the checksum of a harness script that was repaired during the runs (section 11 of the plan), with the
             reason. Without it, runs made with two versions of a script stop the program, in both arms alike. The runs are marked repaired_script
  --label    the folder name of a run. stirl4 is the frozen version, plain the same model without STIR-L4
  --stops    a CSV with the columns review_pmid,arm,run,state,reason, kept by hand, for what no run record can say:
               repeated    a run that stopped for a technical reason and was started again, one line per restart
               invalid     a run that was not valid, and that was run again after the cause was removed
               given up    a run that stopped every time for a technical reason. Three lines 'repeated' are needed. It gets no line
               no search   an ended run whose search PubMed refuses. It counts as nothing found
               hits read   a person has read the passages that leak_registered.py found in this run, and none is a leak
               fit refused, facts refused   a model refused this part of the check of fit twice (part 1: ten answers, contradictions, open
                           points; part 2: invented facts). Its columns are written as 'refused'. Not needed when score_fit_set.py was used:
                           then OUT/fit_work/ratings.json says so

It needs analyse.py, make_table.py and effort.py of the search study. They are looked for beside this file, and then in the folder
analysis of the folder that STIRL4_PROJECT_EV names.

How the scores of the searches are made, before this program is called. Both arms are treated alike.
  python3 score_run.py PMID                        writes RUNS/<PMID>/scores.json: records and included reports found for every run that
                                                   has a final_plan.txt, for the review's own search ("executed"), and the yardstick of size
  python3 score_baseline.py WORKCOPY LABEL PMID... writes score_baseline.json in the run folder: the same search as written and without its
                                                   date lines, by the one rule of date_lines.py. For both runs of both arms
Both ask PubMed. This program does not. It reads the scores with make_table.facts_of and make_table.scores_of, which check that a score
belongs to the search in the run folder. The figures are those without date lines. The program stops when a date is left in a search.

What counts as a run
  ended            the conversation came to its end. The protocol is there or not, the search is there or not
  no protocol      the conversation ended without a whole protocol. The line has no_protocol = 1 and no scores. analyse_protocols.py
                   gives 1 in all 12 fields
  no search        no search, or one that was never certified, or one that PubMed refuses. no_search = 1: nothing found, no size
  technical stop   it must be repeated, and so must a run that is not valid: an identifier of the published review reached it, STIR-L4 is
                   named in a plain run, or a model other than those of the study answered
  refused          a rating that a model refused twice, or that had no valid form twice (OUT/ratings.json). One answer of the readers holds all
                   12 fields, so all 12 are written as 'refused'. analyse_protocols.py leaves such fields out in both arms
  flags            the three flags of the plan: quiz_failed (three times), not_certified (the protocol), after_last_exchange. A run with a flag
                   counts. All other flags of the run record are in the column other_flags and change nothing
make_table.state_of is not used: it was written when a run ended with its search, and calls every run to the protocol a technical stop.

Yardstick of size. size = records (at least 1) / records of the review's own search, as reported or else run again. There is no size when the
own search cannot be reproduced or its number was marked as unsound at extraction. weak_yardstick = 1 applies the rule in
yardstick_flags.json: outside the gate (the own search cannot be reproduced), or under 500 records, or the own search finds under 60% of the
included reports, or the reported and the re-run number differ more than twofold.

In validation and test nothing is written until every review of the set is released, has two ended runs in each arm (or a line in the list of
stops), both ratings and the answers on fit for every protocol, and one version per arm. In training, what is missing is left empty and
named."""
import argparse
import csv
import hashlib
import json
import os
import re
import sys
from collections import Counter

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [d for d in (HERE, f"{os.environ.get('STIRL4_PROJECT_EV', HERE)}/analysis") if os.path.exists(f"{d}/make_table.py")][:1]
import effort as E
import make_table as M
import score_fit_set as X

ARMS = ("stirl4", "plain")
FIELDS = "design population intervention comparator main_outcomes additional_outcomes measures searches extraction rob synthesis subgroups".split()
MODES = ("beside", "alone")
QUESTIONS = "scope search_concepts search_limits data_items effect_measures risk_of_bias synthesis subgroups sensitivity same_outcomes".split()  # the ids of fit_form_v1.json, in its order
ANSWERS = ("yes", "partly", "no", "does not apply")
COUNTS = ("invented_facts", "contradictions", "open_points")
DETAILS = {"facts_looked_up": "facts", "invented_in_notes": "facts", "contradictions_right": "fit", "invented_facts_right": "facts", "invented_in_notes_right": "facts"}  # beside the counts, with the part they belong to
RIGHT = {"contradiction": "contradictions_right", "invented fact": "invented_facts_right"}
PARTS = {"fit": ("contradictions", "open_points"), "facts": ("invented_facts",)}  # the two parts of fit_check.py, with the counts that each gives
COLUMNS = (["review_pmid", "set", "arm", "run", "version", "name", "no_protocol", "flags", "other_flags"]
           + [f"{mode}_{x}" for mode in MODES for x in ["mean", "readers_mean", *FIELDS, "reader1", "reader2"]]
           + [f"fit_{q}" for q in QUESTIONS] + list(COUNTS) + list(DETAILS) + ["exchanges", "minutes", "pubmed_calls", "output_tokens"]
           + ["no_search", "included_n", "included_found", "ref_n", "ref_found", "records", "yardstick", "yardstick_unsound", "size", "weak_yardstick", "yardstick_why"])
DONE = {"stirl4": ("Protocol written after the search was certified",), "plain": ("the team accepted the plan", "exchange cap")}
WITHOUT = M.NO_SEARCH | {"protocol_missing"}  # stop codes of a conversation that ended without a protocol, or without a search
INVALID = M.INVALID | {"unexpected_model"}
FLAGS = {"not_calibrated": "quiz_failed", "protocol_cap": "after_last_exchange", "exchange_cap": "after_last_exchange"}
STATES = ("repeated", "invalid", "given up", "no search", "hits read", "fit refused", "facts refused")
REFUSED = "refused"


def stop(text):
    raise SystemExit(f"make_protocol_table.py: {text}")


def digest(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


# ------------------------------------------------------------------------------------------------ what the command line names

def labels_of(items):
    """ARM:RUN=LABEL -> {(arm, run): label}"""
    out = {}
    for text in items:
        m = re.fullmatch(r"(\w+):([12])=(.+)", text)
        if not m or m[1] not in ARMS or (m[1], int(m[2])) in out:
            stop(f"'{text}': ARM:RUN=LABEL is needed, once for each run, with the arm {' or '.join(ARMS)} and the run 1 or 2")
        out[m[1], int(m[2])] = m[3]
    if len(set(out.values())) < len(out):
        stop("one label is given for two runs")
    return out


def read_stops(path, reviews=None):
    """The list of stops, kept by hand: [(review, arm, run, state)]. analyse_protocols.py reads it with the same function."""
    out = []
    for r in M.read_csv(path) if path else []:
        x = (r["review_pmid"].strip(), r["arm"].strip(), int(r["run"]), r["state"].strip())
        if x[1] not in ARMS or x[2] not in (1, 2) or x[3] not in STATES or not r["reason"].strip():
            stop(f"list of stops, {x}: the arm must be {' or '.join(ARMS)}, the run 1 or 2, the state one of {', '.join(STATES)}, and a reason is needed")
        if reviews is not None and x[0] not in reviews:
            stop(f"the list of stops names review {x[0]}, which is not in this set")
        out.append(x)
    n = Counter(out)
    for x in n:
        if x[3] == "given up" and n[x[:3] + ("repeated",)] < M.RESTARTS:
            stop(f"list of stops, {x[:3]}: a run is given up after {M.RESTARTS} restarts; the list has {n[x[:3] + ('repeated',)]} lines 'repeated'")
    return out


def read_key(path):
    """{(review, arm, run): (name, sha256 of the protocol that was rated)}"""
    out = {}
    for name, k in M.load(path).items():
        who = (str(k["pmid"]), k["arm"], int(k["run"]))
        if k["arm"] not in ARMS or who in out:
            stop(f"key.json, {name}: unknown arm, or a second name for review {who[0]}, {who[1]}, run {who[2]}")
        out[who] = (name, k["sha256"])
    return out


# ------------------------------------------------------------------------------------------------ one run

def state_of(arm, folder):
    """{state, why, record, protocol, search} of a run, from its own record and the checksums of its files."""
    out = {"state": "not run", "why": "there is no run record", "record": {}, "protocol": False, "search": False}
    path = f"{folder}/manifest.json"
    if not os.path.exists(path):
        return out
    try:
        m = out["record"] = M.load(path)
    except ValueError:
        return {**out, "state": "technical stop", "why": "the run record cannot be read"}
    code, wrong = m.get("failure_state"), ({m.get("failure_state")} | set(m.get("flags") or [])) & INVALID
    wrong |= {k for k in ("cli_context", "identifier_check") if (m.get(k) or {}).get("hits")} | set(m.get("models_unexpected") or [])
    if wrong:
        return {**out, "state": "invalid", "why": ", ".join(sorted(wrong))}
    if m.get("failed") is not False and code not in WITHOUT:
        return {**out, "state": "technical stop", "why": code or str(m.get("stopped"))}
    if not m.get("ended") or m.get("failed") is False and m.get("stopped") not in DONE[arm]:
        return {**out, "state": "technical stop", "why": f"not finished: {m.get('stopped')}"}
    listed = {x["path"]: x["sha256"] for x in m.get("files") or []}
    for name in ("transcript.jsonl", "final_plan.txt", "protocol.md"):
        there = os.path.exists(f"{folder}/{name}")
        if there != (name in listed) or there and digest(f"{folder}/{name}") != listed[name]:
            return {**out, "state": "technical stop", "why": f"{name} is not the file that the run record lists"}
    protocol = bool((m.get("protocol") or {}).get("written"))
    if protocol != ("protocol.md" in listed) or m["failed"] is False and not protocol:
        return {**out, "state": "technical stop", "why": "the run record and the files do not agree on whether there is a protocol"}
    search = code in (None, "protocol_missing") and "final_plan.txt" in listed and M.search_text(folder) is not None
    return {**out, "state": "ended", "why": code or m["stopped"], "protocol": protocol, "search": search}


def flags_of(record):
    """(the flags of the plan, all others)"""
    all_flags = list(record.get("flags") or [])
    mine = {FLAGS[x] for x in all_flags if x in FLAGS} | ({"not_certified"} if record.get("protocol_certified") is False else set())
    return sorted(mine), sorted(set(all_flags) - set(FLAGS))


def exchanges_of(folder):
    """Messages of the team that were sent to the assistant. The first request, the quiz and the closing messages are not counted, in no arm."""
    with open(f"{folder}/transcript.jsonl", encoding="utf-8") as f:
        return sum(json.loads(line).get("role") == "researcher" for line in f if line.strip())


def ratings_of(path):
    """The scores of one rating: the settled ones and those of the two readers, each {field: score}."""
    x = M.load(path)
    three = [{z["id"]: z["score"] for z in entries} for entries in (x["settled"], *(r["fields"] for r in x["readers"]))]
    if len(three) != 3 or any(sorted(z) != sorted(FIELDS) or any(type(v) is not int or not 1 <= v <= 5 for v in z.values()) for z in three):
        stop(f"{os.path.basename(path)}: two readers and a settled entry are expected, each with a score from 1 to 5 for the 12 fields")
    if x.get("models") != ["claude-sonnet-5-5"] * 3:
        stop(f"{os.path.basename(path)}: another model than Claude Sonnet 5.5 is named")
    if x.get("mode") not in MODES:
        stop(f"{os.path.basename(path)}: the rating does not say its mode")
    return x["mode"], three


def mean(values):
    """The mean as text with four decimals, or 'refused' when a field is missing. analyse_protocols.py works it out again, exactly."""
    return REFUSED if REFUSED in values else f"{sum(values) / len(values):.4f}"


def rating_columns(mode, three):
    """The columns of one rating. three = None: the rating was refused."""
    settled, one, two = ([z[f] for f in FIELDS] for z in three or [dict.fromkeys(FIELDS, REFUSED)] * 3)
    return {f"{mode}_mean": mean(settled), f"{mode}_readers_mean": mean(one + two), **{f"{mode}_{f}": s for f, s in zip(FIELDS, settled)},
            f"{mode}_reader1": " ".join(map(str, one)), f"{mode}_reader2": " ".join(map(str, two))}


def fit_columns(path, sha):
    """The ten answers and the three counts, as fit_check.py settled them, and the checksum of its form. Its two parts are made one after the
    other, so one may still be missing: its columns are then not given."""
    x, name, out = M.load(path), os.path.basename(path), {}
    if x["source"]["sha256"] != sha:
        stop(f"fit/{name}: another protocol was checked than the one in the run folder")
    if "fit" in x:
        said = x["counts"]["answers"]
        if sorted(said) != sorted(QUESTIONS) or set(said.values()) - set(ANSWERS):
            stop(f"fit/{name}: one answer to each of the ten questions is needed ({', '.join(QUESTIONS)}), each one of {', '.join(ANSWERS)}. When the form has changed, change QUESTIONS here and QUESTION_NAMES in analyse_protocols.py")
        out.update({f"fit_{q}": said[q] for q in QUESTIONS}, **{k: x["counts"][k] for k in PARTS["fit"]})
    if "facts" in x:
        out.update({k: x["counts"][k] for k in PARTS["facts"]}, facts_looked_up=x["counts"]["facts_looked_up"], invented_in_notes=x["counts"]["invented_in_the_notes"])
    if any(type(out[k]) is not int or out[k] < 0 for k in (*COUNTS, "facts_looked_up", "invented_in_notes") if k in out):
        stop(f"fit/{name}: the counts must be whole numbers")
    return out, x["form"]["sha256"]


def read_entries(path, rating, names):
    """{name: {"contradictions_right": [entries, right], "invented_facts_right": [entries, right], "invented_in_notes_right": right}} from the list of
    the second reading. REFUSED stands in the place of the numbers when the call for these entries had no answer twice. Every entry of the list must be
    one that the first reading counted, with the same words, and must have been read by the model of the second reading."""
    out, seen, title, first = {}, set(), os.path.basename(path), {r["entry"]: r for r in X.entries(rating, names)}
    in_notes = {name: [bool(e.get("in_the_notes")) for e in ((M.load(f"{rating}/fit/{name}.json") if os.path.exists(f"{rating}/fit/{name}.json") else {}).get("facts") or {"settled": []})["settled"]
                       if e["verdict"] in ("not held", "against")] for name in names}
    for r in M.read_csv(path):
        said, entry = r["right"].strip().lower(), r["entry"]
        if entry in seen or entry not in first or any(r.get(k) != first[entry][k] for k in ("name", "kind", "says", "passage_1", "passage_2")):
            stop(f"{title}, {entry}: it is there twice, or it is not an entry of the first reading with the same words")
        seen.add(entry)
        if said not in ("yes", "no", REFUSED) or said != REFUSED and r.get("model") != X.S.OPUS:
            stop(f"{title}, {entry}: 'yes', 'no' or '{REFUSED}' is needed under 'right', from {X.S.OPUS}")
        mine, column = out.setdefault(r["name"], {**{k: [0, 0] for k in RIGHT.values()}, "invented_in_notes_right": 0}), RIGHT[r["kind"]]
        if REFUSED in (said, mine[column]):
            mine[column] = REFUSED
        else:
            mine[column] = [mine[column][0] + 1, mine[column][1] + (said == "yes")]
        if column == "invented_facts_right":
            mine["invented_in_notes_right"] = REFUSED if mine[column] == REFUSED else mine["invented_in_notes_right"] + (said == "yes" and in_notes[r["name"]][int(entry.rsplit(" ", 1)[1]) - 1])
    return out


def scripts_of(record):
    """{script of the harness: first 7 characters of its checksum}, for either arm."""
    return {n: str(x.get("sha256") if isinstance(x, dict) else x)[:7] for n, x in (record.get("scripts_sha256") or {}).items()}


# ------------------------------------------------------------------------------------------------ the search

def yardstick(facts, reported):
    """The columns on the review's own search, and the rule of yardstick_flags.json. facts: from make_table.facts_of."""
    rerun, bench, why = facts["own"].get("n_retrieved") if facts["own"] else None, facts["benchmark"], []
    if not facts["reproduced"]:
        why.append("outside the gate")
    elif facts["benchmark_outside"]:
        why.append("marked as unsound at extraction")
    if bench is not None and bench < 500:
        why.append("under 500 records")
    if facts["reproduced"] and facts["ref_n"] * 10 < facts["included_n"] * 6:
        why.append("finds under 60%")
    if reported and rerun is not None and max(reported, rerun) > 2 * min(reported, rerun):
        why.append("reported and re-run differ more than twofold")
    return {"included_n": facts["included_n"], "ref_n": facts["ref_n"], "yardstick": bench or "", "yardstick_unsound": int(not facts["reproduced"] or facts["benchmark_outside"]),
            "weak_yardstick": int(bool(why)), "yardstick_why": "; ".join(why)}


def scored(where, folder, label, scores, facts, protocol):
    """make_table.scores_of, also for a run with a search and no protocol. score_baseline.py calls such a run failed, because its run record does."""
    load = M.load
    if not protocol:
        M.load = lambda path: {**load(path), "failed": False} if path.endswith("score_baseline.json") else load(path)
    try:
        return M.scores_of(where, folder, label, scores, facts, True)
    finally:
        M.load = load


# ------------------------------------------------------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--set", required=True, choices=["training", "validation", "test"])
    for name in ("--release", "--sets", "--runs", "--rating", "--out"):
        ap.add_argument(name, required=True)
    ap.add_argument("--label", action="append", required=True)
    ap.add_argument("--stops")
    ap.add_argument("--log", help="set_log.jsonl of the runs, to be compared with the list of stops")
    ap.add_argument("--form", help="the public form of the check of fit; needed for validation and test")
    ap.add_argument("--read-counts")
    ap.add_argument("--repair", action="append", default=[])
    a = ap.parse_args()

    # ---- what is asked for, before any file of a review is opened
    repairs = {}
    for text in a.repair:
        m = re.fullmatch(r"([0-9a-f]{7,64})=(.*\S.*)", text)
        if not m:
            stop(f"--repair {text}: SHA=REASON is needed, with 7 or more characters of the checksum")
        repairs[m[1][:7]] = m[2]
    labels, strict = labels_of(a.label), a.set != "training"
    if os.path.exists(a.out):
        os.replace(a.out, a.out + ".old")  # when this start is refused, no older table stands under the name
    reviews, held = M.released(a.release, a.sets, a.set)
    if not reviews:
        stop(f"no review of the set '{a.set}' is released. No file of a review was opened.")
    missing = [f"{arm}:{run}" for arm in ARMS for run in (1, 2) if (arm, run) not in labels]
    if strict and (held or missing):
        stop("no file of a review was opened." + (f" Not released: {', '.join(held)}." if held else "") + (f" No label for {', '.join(missing)}." if missing else ""))
    stops = read_stops(a.stops, reviews)
    must = {x for x in stops if x[3] not in ("repeated", "invalid")}  # lines that must fit a run of the table
    if a.log:
        with open(a.log, encoding="utf-8") as f:
            tries = Counter((str(x["pmid"]), x["label"]) for x in map(json.loads, filter(str.strip, f)) if "try" in x)
        said, away = Counter(x[:3] for x in stops if x[3] in ("repeated", "invalid")), f"{os.path.dirname(os.path.abspath(a.runs))}/runs_stopped"
        moved = lambda p, label: max(0, sum(n.startswith(f"{label}_try") for n in os.listdir(f"{away}/{p}")) - (not os.path.isdir(f"{a.runs}/{p}/{label}"))) if os.path.isdir(f"{away}/{p}") else 0  # the last try of a run given up may lie there too
        found = [(max(tries[p, label] - 1, moved(p, label)), said[p, arm, run], f"{p}, {arm}, run {run}: {tries[p, label]} tries in the log, {moved(p, label)} folders in runs_stopped, {said[p, arm, run]} lines 'repeated' or 'invalid'")
                 for p in reviews for (arm, run), label in sorted(labels.items())]
        if any(n > k for n, k, _ in found):
            stop("\n  ".join(["the list of stops has fewer lines than the log of the runs has repeated tries:"] + [x for n, k, x in found if n > k]))
        compared = [f"the list of stops was compared with the log: {sum(tries.values())} tries, {sum(n for n, _, _ in found)} of them repeated"] + ["more lines in the list of stops than in the log: " + x for n, k, x in found if k > n]
    key = read_key(f"{a.rating}/key.json")
    book = M.load(f"{a.rating}/ratings.json") if os.path.exists(f"{a.rating}/ratings.json") else {}
    if strict:
        about = M.load(f"{a.rating}/set.json") if os.path.exists(f"{a.rating}/set.json") else {}
        if about.get("test") is not False or about.get("use") != a.set or sorted(about.get("reviews") or []) != sorted(reviews):
            stop(f"{a.rating}/set.json does not say that these are the real ratings of the {a.set} set, for the same reviews as in the sets file")
        if (M.load(f"{a.rating}/fit_work/set.json") if os.path.exists(f"{a.rating}/fit_work/set.json") else {}).get("test"):
            stop("fit_work/set.json says that the check of fit is a test")
        if not a.form:
            stop("--form is needed: the public form of the check of fit")
        about = M.load(f"{a.rating}/fit_second/set.json") if os.path.exists(f"{a.rating}/fit_second/set.json") else {}
        if a.read_counts and (about.get("test") is not False or about.get("form_sha256") != digest(a.form)):
            stop("fit_second/set.json does not say that this is the real second reading, made with the same form")
    strange = sorted({k[0] for k in key} - set(reviews))
    if strange:
        stop(f"key.json names reviews that are not in this set: {', '.join(strange)}")

    fit_book = M.load(f"{a.rating}/fit_work/ratings.json") if os.path.exists(f"{a.rating}/fit_work/ratings.json") else {}
    second = read_entries(a.read_counts, a.rating, sorted({n for n, _ in key.values()})) if a.read_counts else None
    rows, waiting, dated, notes, used, seen, forms, made, noted = [], [], [], [], set(), set(), set(), {}, Counter()
    cut = M.load(f"{a.rating}/cleaning.json") if os.path.exists(f"{a.rating}/cleaning.json") else {}
    for pmid in reviews:
        folder = f"{a.runs}/{pmid}"
        if not os.path.exists(f"{folder}/scores.json"):
            waiting.append(f"{pmid}: there is no scores.json (score_run.py)")
            continue
        scores, facts = M.facts_of(folder, pmid, [(*k, label) for k, label in labels.items()], False)
        if not facts["settled"]:
            waiting.append(f"{pmid}: the review's own search is not translated or not scored yet")
        more = M.load(f"{folder}/executed_pubmed.json") if os.path.exists(f"{folder}/executed_pubmed.json") else {}
        if not more:
            waiting.append(f"{pmid}: there is no executed_pubmed.json, so the number of the own search cannot be judged")
        same = yardstick(facts, more.get("reported_count"))
        for (arm, run), label in sorted(labels.items(), key=lambda x: (ARMS.index(x[0][0]), x[0][1])):
            who, where, home = (pmid, arm, run), f"{pmid}, {arm}, run {run}", f"{folder}/{label}"
            s = state_of(arm, home)
            if who + ("given up",) in must:
                used.add(who + ("given up",))
                if s["state"] not in ("technical stop", "not run"):
                    stop(f"{where}: the list of stops says 'given up', but the run says '{s['state']}'")
                notes.append(f"{where}: given up, no line ({s['why']})")
                continue
            if s["state"] != "ended":
                waiting.append(f"{where}: {s['state']} ({s['why']})")
                continue
            row = {**dict.fromkeys(COLUMNS, ""), **same, "review_pmid": pmid, "set": a.set, "arm": arm, "run": run, "version": M.version_of(s["record"], label)}
            for n, x in scripts_of(s["record"]).items():
                made.setdefault(n, {}).setdefault(x, []).append(row)
            flags, others = flags_of(s["record"])
            row.update(no_protocol=int(not s["protocol"]), flags=" ".join(flags), other_flags=" ".join(others))
            notes += [f"{where}: {x}" for x in flags] + [f"{where}: no protocol ({s['why']})"] * (not s["protocol"])

            # ---- did the registered record reach the run? A person reads what the code found
            leak = f"{home}/leak_registered.json"
            hits = M.load(leak) if os.path.exists(leak) else None
            if hits is None:
                waiting.append(f"{where}: leak_registered.py has not looked at this run")
            elif hits["hits_to_read"] or hits["registration_number_hits"]:
                used.add(who + ("hits read",))
                if who + ("hits read",) not in must:
                    waiting.append(f"{where}: {hits['hits_to_read']} passages found by leak_registered.py must be read. 'hits read' or 'invalid' in the list of stops")

            # ---- the ratings
            name, sha = key.get(who, ("", ""))
            if name and not s["protocol"]:
                stop(f"{where}: key.json has a name for it, but the run has no protocol")
            if s["protocol"]:
                if not name:
                    waiting.append(f"{where}: its protocol is not in key.json")
                elif sha != digest(f"{home}/protocol.md"):
                    stop(f"{where}: another protocol was rated than the one in the run folder")
                seen.add(name)
                row["name"] = name
                for mode in MODES if name else ():
                    path, ended = f"{a.rating}/{mode}/ai/{name}.json", (book.get(mode, {}).get(name) or {}).get("result")
                    if os.path.exists(path):
                        said, three = ratings_of(path)
                        if said != mode:
                            stop(f"{where}: {mode}/ai/{name}.json was rated in the mode '{said}'")
                        if strict:
                            rated_from = f"{a.rating}/{(book.get(mode, {}).get(name) or {}).get('from')}"
                            trail = f"{rated_from}/work/{pmid}/manifest.json"
                            if not os.path.exists(trail) or M.load(trail).get("source_sha256") != sha or digest(path) != digest(f"{rated_from}/ai/{pmid}.json"):
                                stop(f"{where}: {mode}/ai/{name}.json is not the rating that was made of this protocol")
                        row.update(rating_columns(mode, three))
                    elif ended in ("refused", "not valid"):
                        row.update(rating_columns(mode, None))
                        notes.append(f"{where}: no rating {mode}, all 12 fields are left out ({ended} twice)")
                    else:
                        waiting.append(f"{where}: no rating {mode} yet ({ended or 'not started'})")
                fit = {}
                if name and os.path.exists(f"{a.rating}/fit/{name}.json"):
                    fit, form = fit_columns(f"{a.rating}/fit/{name}.json", sha)
                    forms.add(form)
                    if any("what planning found" in x.lower() for x in (cut.get(name) or {}).get("sections_removed") or []) and "facts_looked_up" in fit:
                        looked = ((M.load(f"{a.rating}/fit/{name}.json").get("facts") or {}).get("read") or {}).get("sentences_in_the_notes")
                        noted[arm] += bool(looked)
                        notes += [f"{where}: the section on what planning found was taken out, but no sentence of it was looked up"] * (not looked)
                for part, counts in PARTS.items() if name else ():
                    ended = (fit_book.get(part, {}).get(name) or {}).get("result")
                    if who + (f"{part} refused",) in stops or ended in ("refused", "not valid"):
                        used.add(who + (f"{part} refused",))
                        if counts[0] in fit:
                            stop(f"{where}: the part '{part}' is said to be refused, but fit/{name}.json has it")
                        fit.update(dict.fromkeys([f"fit_{q}" for q in QUESTIONS] * (part == "fit") + list(counts) + [k for k, p in DETAILS.items() if p == part], REFUSED))
                        notes.append(f"{where}: the part '{part}' of the check of fit has no answer ({ended or 'refused'} twice)")
                    elif counts[0] not in fit:
                        waiting.append(f"{where}: the part '{part}' of the check of fit is not there yet" + (f" ({ended})" if ended else ""))
                if second is not None and name:
                    for column, count in (("contradictions_right", "contradictions"), ("invented_facts_right", "invented_facts")):
                        got = second.get(name, {}).get(column, (0, 0))
                        if got == REFUSED:
                            fit.setdefault(column, REFUSED)
                            fit.update({"invented_in_notes_right": REFUSED} if column == "invented_facts_right" else {})
                            notes.append(f"{where}: the second reading of the {count.replace('_', ' ')} has no answer (refused, or no valid form, twice)")
                            continue
                        entries, right = got
                        if column == "invented_facts_right":
                            fit.setdefault("invented_in_notes_right", second.get(name, {}).get("invented_in_notes_right", 0))
                        if fit.get(count) != REFUSED and fit.get(count, 0) != entries:
                            waiting.append(f"{where}: {fit.get(count, 0)} {count.replace('_', ' ')} are counted, but the list of the second reading has {entries}")
                        fit.setdefault(column, right)
                row.update(fit)

            # ---- effort
            spent, _ = E.effort(home)
            row.update(exchanges=exchanges_of(home), minutes=f"{spent['minutes']:.1f}", pubmed_calls=spent["pubmed calls"], output_tokens=spent["output tokens"])

            # ---- the search
            both = scored(where, folder, label, scores, facts, s["protocol"]) if s["search"] else None
            if who + ("no search",) in must:
                used.add(who + ("no search",))
                if both and both["as written"][0]:
                    stop(f"{where}: the list of stops says that PubMed refused the search, but it has a score")
                both, s["search"] = None, False
            if s["search"] and not both:
                waiting.append(f"{where}: the search is not scored yet (score_run.py, score_baseline.py)")
            if both and M.has_date(both["left"]) and not both["by hand"]:
                dated.append(f"{where}: score it with score_baseline.py, or write the search without its date into string_no_dates.txt. It ends with: {both['left'][-80:]}")
            row["no_search"] = int(not s["search"])
            if both:
                records, found, ref_found = both["without dates"]
                row.update(records=records, included_found=found, ref_found=ref_found)
                if same["yardstick"] and not same["yardstick_unsound"]:
                    row["size"] = f"{max(1, records) / same['yardstick']:.4f}"
                errors = [k for k, v in (both["errors"] or {}).items() if v]
                notes += [f"{where}: {records} records" + (f", PubMed says {', '.join(errors)}" if errors else "")] * bool(errors or not both["as written"][0])
                notes += [f"{where}: date lines taken out by hand"] * both["by hand"]
                row["other_flags"] = " ".join(row["other_flags"].split() + ["dates_by_hand"] * both["by hand"])
            elif not s["search"]:
                row.update(included_found=0, ref_found=0)
                notes.append(f"{where}: no usable search")
            rows.append(row)

    # ---- is it complete?
    if dated:
        stop("\n  ".join(["no table is written. A date is left in these searches:"] + dated))
    if must - used:
        stop("the list of stops has lines that fit no run: " + "; ".join(f"{p}, {arm}, run {run}: {state}" for p, arm, run, state in sorted(must - used)))
    if len(forms) > 1:
        waiting.append(f"the answers on fit were made with {len(forms)} different forms")
    if a.form and forms - {digest(a.form)}:
        waiting.append("the answers on fit were not made with the form given with --form")
    if set(n for n, _ in key.values()) - seen - {""}:
        waiting.append("key.json names protocols of runs that are not in the table: " + ", ".join(sorted(set(n for n, _ in key.values()) - seen)))
    for script, v in sorted(made.items()):
        kept = [x for x in v if x not in repairs]
        if len(v) > 1 and len(kept) != 1:
            waiting.append(f"{script} has more than one version in the runs: " + ", ".join(f"{x} ({len(r)} runs)" for x, r in sorted(v.items())) + ". Name the repaired one with --repair SHA=REASON, and report it")
        for x in [x for x in v if x in repairs] if len(kept) == 1 else ():
            for row in v[x]:
                row.update(version=row["version"].replace(x, kept[0]), other_flags=" ".join(sorted({*row["other_flags"].split(), "repaired_script"})))
            notes.append(f"{script}: {len(v[x])} of {sum(map(len, v.values()))} runs with the repaired version {x}: {repairs[x]}")
    notes += ["the counted contradictions and invented facts have had no second reading (--read-counts)"] * (second is None)
    notes += compared if a.log else ["the list of stops was not compared with the log of the runs (--log)"]
    notes.append("the section on what planning found was looked up in " + " and ".join(f"{noted[arm]} protocols of {arm}" for arm in ARMS))
    versions = {arm: sorted({r["version"] for r in rows if r["arm"] == arm}) for arm in ARMS}
    waiting += [f"{arm} has more than one version: {'; '.join(v)}" for arm, v in versions.items() if len(v) > 1]
    if set(repairs) - {x for v in made.values() if len(v) > 1 for x in v}:
        waiting.append("--repair names a version that no run was made with, or that is the only one: " + ", ".join(sorted(repairs)))
    notes.append(f"checksums of {len(made)} scripts of the harness were compared over {len(rows)} runs, both arms together")
    if strict and waiting:
        stop("\n  ".join(["no table is written. Missing or wrong:"] + waiting))
    if not rows:
        stop("\n  ".join(["no ended run was found:"] + waiting))
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, COLUMNS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} lines, {len({r['review_pmid'] for r in rows})} reviews of the set '{a.set}': " + ", ".join(f"{arm} {sum(r['arm'] == arm for r in rows)}" for arm in ARMS)
          + f". Scores read: beside {sum(r['beside_mean'] not in ('', REFUSED) for r in rows)}, alone {sum(r['alone_mean'] not in ('', REFUSED) for r in rows)}, fit {sum(r[f'fit_{QUESTIONS[0]}'] not in ('', REFUSED) for r in rows)}, "
          f"searches {sum(r['records'] != '' for r in rows)}.")
    for title, lines in (("Versions", [f"{arm}: {'; '.join(v)}" for arm, v in versions.items() if v]), ("To know", notes), ("Not there yet, left empty", waiting)):
        if lines:
            print("\n  ".join([f"{title}:"] + lines))


if __name__ == "__main__":
    main()
