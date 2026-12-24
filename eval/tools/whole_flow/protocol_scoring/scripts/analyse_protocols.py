"""Analysis of the protocols: STIR-L4 (stirl4) against the same model without it (plain), as fixed in ANALYSIS_PLAN.md, sections 3 to 8.

    python3 analyse_protocols.py TABLE.csv --set validation|test --out FOLDER [--stops stops.csv] [--planned N]
                                 [--known-before reviews.txt] [--people people.csv] [--seed 20261223] [--draws 100000]

TABLE.csv has one line per review, arm and run (make_protocol_table.py writes it). The script writes FOLDER/results.json, with unrounded
figures, and FOLDER/results.md. It reads files only. It asks no language model and not PubMed.

  --stops         the list of stops, kept by hand (see make_protocol_table.py)
  --planned       the number of reviews when it is not 20 for validation or 30 for the test
  --known-before  reviews whose protocol paper or preprint was public before the model's training cutoff, one PubMed number per line. An empty
                  file says that there is none. Needed for the test set
  --people        test set only: the scores of the two people, a CSV with review_pmid,arm,run,person and one column for each of the 12 fields

How the figures are made
  quality score    mean of the settled scores of the 12 fields. A run without a protocol gets 1 in all 12 fields
  two runs         the runs of a review are averaged first. Then every review counts the same. A run that stands alone, because the other was
                   given up, is the value of its review. A review without any run in one arm is left out for both arms, and is named
  refused rating   a field that has no score in one run, because a model refused its rating twice, is left out for this review in all runs of
                   both arms, for this measure. When no field is left, the review is left out of the measure, and is named
  difference       stirl4 minus plain within each review, then the mean over the reviews
  95% interval     bootstrap over whole reviews, percentiles moved outwards for few reviews: the functions tail, draw_counts and interval of
                   analyse.py, with the same seed. The t interval of the same mean stands beside it as a check
  fit              ten questions on whether the decisions fit together. Score of a run: the mean of the answers that apply (yes 1, partly 0.5,
                   no 0). A run without a protocol gets no ten times
  counts           invented facts, contradictions and open points of method per protocol. A run without a protocol has no counts. Beside them: how
                   many facts were looked up, the invented ones without the notes of the planning, which are not rated, and how many of the counted
                   contradictions and invented facts the second reading (another model, second_reading.py) found right too
  search           share of the included reports in PubMed that the final search finds, and the same among the reports that the review's own
                   search finds. No usable search: nothing found, no size
  size             records (at least 1) / records of the review's own search. Runs and reviews are averaged on the log scale. Given for all
                   reviews that have a size, and for those with a sound yardstick
  effort           per run, from the logs of the run: median, lowest and highest. The minutes include waiting
  flagged runs     the quiz failed three times, the protocol was not certified, or it was written after the last exchange. They count. The main
                   figure is also given without them
  p value, reading only for the main outcome and only in the test set. The functions refuse every other set
A figure that cannot be worked out is null."""
import argparse
import csv
import json
import math
import os
import platform
import sys
from collections import Counter
from fractions import Fraction

sys.dont_write_bytecode = True
import make_protocol_table as T  # it finds the folder with analyse.py
import analyse as A
import numpy as np
import precision as P
import scipy
from scipy.stats import chi2

ARMS, FIELDS, QUESTIONS, COUNTS = T.ARMS, T.FIELDS, T.QUESTIONS, T.COUNTS
MARGIN = 0.25  # a quarter of a point: three of the 12 fields by one point
AIM, SIZE_AIM = 4, 1.5
REVIEWS = A.REVIEWS  # validation 20, test 30
MEASURES = {"beside": "Quality score, beside the registered text (main outcome)", "beside_readers": "Mean of the two readers, beside the registered text",
            "alone": "Quality score, without the registered text", "alone_readers": "Mean of the two readers, without the registered text"}
FIELD_NAMES = dict(zip(FIELDS, ("Study design", "Population", "Intervention or exposure", "Comparator", "Main outcomes", "Additional outcomes", "Measures of effect", "Searches",
                                "Data extraction", "Risk of bias", "Synthesis", "Subgroups")))
QUESTION_NAMES = dict(zip(QUESTIONS, ("Title, objectives and criteria ask the same", "The search string can find what is eligible", "Limits and sources let in what is eligible",
                                      "The data items hold every outcome", "Every main outcome has a fitting effect measure", "Every eligible design has a fitting risk-of-bias tool",
                                      "The synthesis can be carried out", "The subgroups can be analysed", "The sensitivity analyses match the other rules", "The main outcomes stay the same, up to the rating of certainty")))
COUNT_NAMES = dict(zip(COUNTS, ("Invented facts", "Contradictions", "Open points of method")))
DETAIL_NAMES = {"facts_looked_up": "Facts looked up", "invented_in_notes": "Invented facts in the section on what planning found, which is not rated, first reading alone,", "invented_in_notes_right": "Invented facts in the section on what planning found, which is not rated, that both readings count", "contradictions_right": "Contradictions that both readings count",
                "invented_facts_right": "Invented facts that both readings count"}
EFFORT = {"exchanges": "Exchanges with the team", "minutes": "Minutes, waiting included", "pubmed_calls": "PubMed calls by a model", "output_tokens": "Output tokens"}
FLAG_NAMES = {"quiz_failed": "quiz failed three times", "not_certified": "protocol not certified", "after_last_exchange": "protocol after the last exchange"}
POINTS = {"yes": Fraction(1), "partly": Fraction(1, 2), "no": Fraction(0), "does not apply": None}
READS = {"gain": "Protocols planned with STIR-L4 scored higher than protocols of the same model without it.",
         "loss": "Protocols planned with STIR-L4 scored lower than protocols of the same model without it.",
         "level": "No difference was shown. The scores of the two arms are the same to within a quarter of a point.",
         "open": "No difference was shown, and a difference of a quarter of a point or more cannot be ruled out."}
NOTES = {"validation": "Results of the validation set. They show whether the runs work, and the spread. They get no p value and no reading, and they are not joined with the test set.",
         "test": "Results of the test set."}
CHOICES = [  # what the plan does not say, and what is done here. The list is printed in results.md
    "A run that was given up after three restarts has no score. The other run stands alone. The fourth version of the plan says so for searches, the fifth is silent.",
    "When a rating is refused twice, all 12 fields of the review are left out in this mode, because one answer of a reader holds all 12 fields. The other mode is not changed. A rating without a valid form in two tries is treated in the same way.",
    "A run without a protocol gets 'no' to all ten questions on fit, and no counts of faults.",
    "A question on fit that does not apply is left out of the score of this run.",
    "The section 'What planning found' of STIR-L4 is taken out of the text that is rated. Its facts are looked up all the same and count. The number without this section and the number in it are given too.",
    "Each counted contradiction and invented fact is read a second time by Claude Opus 5.5, which is not told the arm (second_reading.py). An entry counts only when both readings agree. The number of the first reading alone is given beside it. Both readings are by AI models; no figure here rests on the reading of a person.",
    "A run with a search but without a protocol gets 1 in all 12 fields, and its search counts. A run with a protocol but without a search is rated, and its search finds nothing.",
    "'All reviews' for size are those whose own search can be reproduced and was not marked as unsound at extraction. The fourth version of the plan gives no size to the others.",
    "The own search has 'under 500 records' by the number that the size is divided by: the reported one, or else the one of the search run again.",
    "'Without flagged runs' takes out the three kinds of runs that the plan names. A run without a protocol stays in, unless it has such a flag."]


def stop(text):
    raise SystemExit(f"analyse_protocols.py: {text}")


# ------------------------------------------------------------------------------------------------ reading the table

def read_table(path, wanted):
    """The lines of one set, checked: {review: {"facts": {...}, "stirl4": {run: {...}}, "plain": {run: {...}}}}, in a fixed order, and how many
    lines belong to other sets."""
    data, others = {}, Counter()
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        if sorted(reader.fieldnames or []) != sorted(T.COLUMNS):
            stop("the table must have exactly the columns that make_protocol_table.py writes")
        for row in reader:
            row = {k: (v or "").strip() for k, v in row.items()}
            if row["set"] != wanted:
                others[row["set"]] += 1
                continue
            p, arm, run, where = row["review_pmid"], row["arm"], row["run"], f"line {reader.line_num}"
            if not p.isdigit() or arm not in ARMS or run not in ("1", "2"):
                stop(f"{where}: a PubMed number, the arm {' or '.join(ARMS)} and the run 1 or 2 are needed")
            review = data.setdefault(p, {"facts": None, **{a: {} for a in ARMS}})
            if int(run) in review[arm]:
                stop(f"{where}: review {p}, {arm}, run {run} is there twice")
            facts = {k: whole(row, k, where) for k in ("included_n", "ref_n", "yardstick_unsound", "weak_yardstick")}
            facts["yardstick"] = whole(row, "yardstick", where) if row["yardstick"] else None
            if review["facts"] not in (None, facts) or not 0 <= facts["ref_n"] <= facts["included_n"] or facts["included_n"] < 1 or facts["yardstick"] == 0:
                stop(f"{where}: the numbers on the review's own search are not possible, or differ from an earlier line of the review")
            review["facts"] = facts
            review[arm][int(run)] = one_run(row, facts, where)
    if not data:
        stop(f"no line of the set '{wanted}'; the table has {', '.join(sorted(others)) or 'no lines'}")
    return dict(sorted(data.items())), dict(sorted(others.items()))


def whole(row, key, where):
    if not row[key].isdigit():
        stop(f"{where}: {key} is '{row[key]}', a whole number is needed")
    return int(row[key])


def score(text, where, key):
    """A score from 1 to 5, or None for a rating that was refused."""
    if text == T.REFUSED:
        return None
    if text not in ("1", "2", "3", "4", "5"):
        stop(f"{where}: {key} is '{text}'; a score from 1 to 5 or 'refused' is needed")
    return Fraction(int(text))


def one_run(row, facts, where):
    """One line as figures. Scores are exact fractions, so that ties and the limit of 4 are exact."""
    none = whole(row, "no_protocol", where) == 1
    out = {"no_protocol": none, "flags": row["flags"].split(), "version": row["version"], "other_flags": row["other_flags"].split(), "no_search": whole(row, "no_search", where) == 1}
    if set(out["flags"]) - set(FLAG_NAMES):
        stop(f"{where}: unknown flag in '{row['flags']}'")
    scored = [k for k in T.COLUMNS if k.startswith(("beside_", "alone_", "fit_")) or k in COUNTS or k in T.DETAILS]
    if none and any(row[k] for k in scored):
        stop(f"{where}: a run without a protocol cannot have scores")
    for mode in T.MODES:
        if none:  # section 7 of the plan
            out[mode] = out[f"{mode}_readers"] = dict.fromkeys(FIELDS, Fraction(1))
            continue
        two = [row[f"{mode}_reader{i}"].split() for i in (1, 2)]
        if [len(x) for x in two] != [len(FIELDS)] * 2:
            stop(f"{where}: {mode}_reader1 and {mode}_reader2 must hold 12 scores each")
        out[mode] = {f: score(row[f"{mode}_{f}"], where, f"{mode}_{f}") for f in FIELDS}
        pairs = [[score(x[i], where, f"{mode}_reader, {f}") for x in two] for i, f in enumerate(FIELDS)]
        out[f"{mode}_readers"] = {f: None if None in x else sum(x) / 2 for f, x in zip(FIELDS, pairs)}
        for name, values in ((f"{mode}_mean", out[mode]), (f"{mode}_readers_mean", out[f"{mode}_readers"])):
            again = T.REFUSED if None in values.values() else f"{float(sum(values.values()) / len(FIELDS)):.4f}"
            if row[name] != again:
                stop(f"{where}: {name} is '{row[name]}', but the scores of the fields give {again}")
    if none:
        out["answers"], out["counts"] = dict.fromkeys(QUESTIONS, "no"), dict.fromkeys([*COUNTS, *T.DETAILS])
    else:
        out["answers"] = {q: row[f"fit_{q}"] for q in QUESTIONS}
        words = set(out["answers"].values())
        if words != {T.REFUSED} and words - set(POINTS):
            stop(f"{where}: an answer on fit is not one of {', '.join(POINTS)}")
        out["counts"] = {k: T.REFUSED if row[k] == T.REFUSED else Fraction(whole(row, k, where)) for k in COUNTS}
        out["counts"].update({k: None if not row[k] else T.REFUSED if row[k] == T.REFUSED else Fraction(whole(row, k, where)) for k in T.DETAILS})
        if any(isinstance(out["counts"][x], Fraction) and isinstance(out["counts"][y], Fraction) and out["counts"][x] > out["counts"][y]
               for x, y in (("contradictions_right", "contradictions"), ("invented_facts_right", "invented_facts"), ("invented_in_notes", "invented_facts"), ("invented_in_notes_right", "invented_in_notes"),
                            ("invented_in_notes_right", "invented_facts_right"), ("invented_facts", "facts_looked_up"))):
            stop(f"{where}: more invented facts or contradictions than there can be")
    fits = [POINTS.get(x) for x in out["answers"].values() if POINTS.get(x) is not None]
    out["fit"] = T.REFUSED if T.REFUSED in out["answers"].values() else sum(fits) / len(fits) if fits else None
    out["effort"] = {k: float(row[k]) if k == "minutes" else whole(row, k, where) for k in EFFORT}
    found, ref_found = whole(row, "included_found", where), whole(row, "ref_found", where)
    records = None if out["no_search"] else whole(row, "records", where)
    if found > facts["included_n"] or ref_found > min(found, facts["ref_n"]) or (out["no_search"] and (found or row["records"])) or (records is not None and records < found):
        stop(f"{where}: more reports found than there are, or found without a search, or fewer records than reports found")
    out["included"] = Fraction(found, facts["included_n"])
    out["reference"] = Fraction(ref_found, facts["ref_n"]) if facts["ref_n"] else None
    usable = records is not None and facts["yardstick"] and not facts["yardstick_unsound"]
    out["log_size"] = math.log(max(1, records) / facts["yardstick"]) if usable else None
    return out


def given_up(stops):
    return {x[:3] for x in stops if x[3] == "given up"}


def lost(stops):
    """{review: arms} of the reviews that are left out for both arms, because both runs of an arm were given up."""
    gone = given_up(stops)
    out = {}
    for p, a, run in sorted(gone):
        if run == 1 and (p, a, 2) in gone:
            out.setdefault(p, []).append(a)
    return out


def incomplete(data, planned, stops=()):
    """What is missing or wrong, as a list. Empty: all planned reviews are there with two runs in each arm, or a run was given up."""
    gone, out, known = given_up(stops), [], set(data) | set(lost(stops))
    if len(known) != planned:
        out.append(f"{len(known)} reviews, {planned} are planned")
    for p, review in data.items():
        for a in ARMS:
            want = {1, 2} - {r for q, b, r in gone if (q, b) == (p, a)}
            if set(review[a]) != want:
                out.append(f"{p}, {a}: the table has {', '.join(f'run {r}' for r in sorted(review[a])) or 'no run'}, "
                           f"and {', '.join(f'run {r}' for r in sorted(want)) or 'no run'} is expected")
    for a in ARMS:
        versions = sorted({x["version"] for review in data.values() for x in review[a].values()})
        if len(versions) > 1:
            out.append(f"{a} has more than one version: {'; '.join(versions)}")
    return out


# ------------------------------------------------------------------------------------------------ from runs to reviews

def used_fields(review, measure):
    """The fields that have a score in every run of both arms. A refused field is left out in both arms."""
    return [f for f in FIELDS if all(x[measure][f] is not None for a in ARMS for x in review[a].values())]


def averaged(data, of, keep=lambda run: True):
    """{review: (stirl4, plain)}: the mean of the runs of each arm. of(review, run) gives the value of a run, or None. A review without a value
    in one arm is left out for both."""
    out = {}
    for p, review in data.items():
        both = []
        for a in ARMS:
            values = [v for v in (of(review, x) for _, x in sorted(review[a].items()) if keep(x)) if v is not None]
            both.append(sum(values) / len(values) if values else None)
        if None not in both:
            out[p] = tuple(both)
    return out


def quality(measure, fields=None):
    """The value of a run in one of the four measures: the mean over the fields that count for this review, or over the fields named."""
    def of(review, run):
        some = [f for f in used_fields(review, measure) if fields is None or f in fields]
        return sum(run[measure][f] for f in some) / len(some) if some else None
    return of


def unless_refused(get):
    """The value of a run in a measure of fit. When a model refused it for one run, the review has no value in this measure, in both arms."""
    return lambda review, run: None if any(get(x) == T.REFUSED for a in ARMS for x in review[a].values()) else get(run)


not_flagged = lambda run: not run["flags"]
fit_score = unless_refused(lambda run: run["fit"])
number_of = lambda k: unless_refused(lambda run: run["counts"][k])


def less(k, notes):
    """The count k of a run without the entries in the notes of the planning, which only one arm has and which are not rated."""
    return lambda review, run: None if None in (two := [number_of(x)(review, run) for x in (k, notes)]) else two[0] - two[1]


# ------------------------------------------------------------------------------------------------ the figures

def compare(values, seed=A.SEED, draws=A.DRAWS):
    """stirl4 minus plain over the reviews. values: {review: (stirl4, plain)}."""
    d = [x - y for x, y in values.values()]
    return {"reviews": len(d), "mean_stirl4": A.mean([x for x, _ in values.values()]), "mean_plain": A.mean([y for _, y in values.values()]),
            "difference": A.mean(d), "ci": A.interval(d, None, seed, draws), "ci_t": A.t_interval(d), "higher": sum(x > 0 for x in d), "equal": sum(x == 0 for x in d),
            "lower": sum(x < 0 for x in d), "median_difference": A.median(d), "sd_of_differences": float(np.std([float(x) for x in d], ddof=1)) if len(d) > 1 else None}


def reading(ci, wanted):
    """What the 95% interval says (section 6 of the plan). Test set only."""
    if wanted != "test":
        stop(f"a reading is given for the test set only, not for '{wanted}' (section 6 of the plan)")
    low, high = ci
    if low is None:
        stop("there are too few reviews for an interval")
    return "gain" if low > 0 else "loss" if high < 0 else "level" if -MARGIN < low and high < MARGIN else "open"


def p_value(differences, wanted, seed=A.SEED):
    """The two-sided exact sign-flip test of the main outcome (section 5 of the plan). Test set only."""
    if wanted != "test":
        stop(f"a p value is given for the test set only, not for '{wanted}' (section 5 of the plan)")
    if sum(d != 0 for d in differences) > A.EXACT:
        stop(f"the test is exact for up to {A.EXACT} reviews with a difference")
    return A.sign_flip_p(differences, seed)


def conclusion(main, alone):
    """The sentences on the result, from the reading beside the registered text and the one without it. Fixed before validation."""
    if main == "gain" and alone != "gain":
        return f"Beside the registered text the interval says: gain. Without the registered text it says: {alone}. The two readings differ, so no gain is claimed."
    out = [READS[main]]
    if main != alone:
        out.append(f"Without the registered text the interval says: {alone}. The two readings differ, so no gain is claimed.")
    elif main == "gain":
        out.append("The score without the registered text shows a gain too. It is a gain of the whole process and not at equal effort.")
    else:
        out.append("The score without the registered text gives the same reading.")
    return " ".join(out)


def leave_one_out(values, wanted, seed, draws):
    """The mean difference without each review in turn. In the test set also what the interval then says."""
    if len(values) < 3:
        return None
    rest = lambda p: [x - y for q, (x, y) in values.items() if q != p]
    means = {p: A.mean(rest(p)) for p in values}
    low, high = min(means, key=means.get), max(means, key=means.get)
    return {"lowest": means[low], "lowest_without": low, "highest": means[high], "highest_without": high, "each": means,
            "readings": {p: reading(A.interval(rest(p), None, seed, draws), wanted) for p in values} if wanted == "test" else None}


def sizes(data, sound, seed, draws):
    """The size of the searches. sound: only the reviews with a sound yardstick."""
    some = {p: r for p, r in data.items() if not (sound and r["facts"]["weak_yardstick"])}
    out = {}
    for a in ARMS:
        logs = []
        for r in some.values():
            x = [run["log_size"] for run in r[a].values() if run["log_size"] is not None]
            logs += [sum(x) / len(x)] if x else []
        middle, ci = A.geometric(logs, seed, draws)
        out[a] = {"reviews": len(logs), "geometric_mean": middle, "ci": ci, "over_1_5": A.over(logs, SIZE_AIM)}
    both = averaged(some, lambda review, run: run["log_size"])
    ratio, ci = A.geometric([x - y for x, y in both.values()], seed, draws)
    return {**out, "ratio": {"reviews": len(both), "stirl4_to_plain": ratio, "ci": ci}}


def spread(data, values):
    """How far reviews and runs differ, and what that means for 20 and for 30 reviews. Worked out from validation, as section 5 of the plan asks."""
    out = {"arms": {}}
    of = quality("beside")
    for i, a in enumerate(ARMS):
        x = [float(v[i]) for v in values.values()]
        gaps = [float(of(r, r[a][1]) - of(r, r[a][2])) for p, r in data.items() if p in values and len(r[a]) == 2]
        root = math.sqrt(sum(g * g for g in gaps) / len(gaps)) if gaps else None
        out["arms"][a] = {"sd_between_reviews": float(np.std(x, ddof=1)) if len(x) > 1 else None, "reviews_with_two_runs": len(gaps), "sd_of_the_difference_between_two_runs": root,
                          "sd_of_one_run": root / math.sqrt(2) if gaps else None, "mean_distance_between_two_runs": A.mean([abs(g) for g in gaps])}
    d = [float(x - y) for x, y in values.values()]
    k = len(d)
    if k > 2:
        sd = float(np.std(d, ddof=1))
        limits = [sd * math.sqrt((k - 1) / chi2.ppf(q, k - 1)) for q in (.975, .025)]
        out.update(reviews=k, sd_of_differences=sd, sd_95_range=limits, expected={n: P.from_spread(sd, limits, n) for n in (20, 30)})
    return out


def agreement(path, data, seed, draws):
    """The two people beside the AI score, on the runs that they rated. The plan names no figure for the agreement, so several simple ones are given."""
    rated = {}
    with open(path, newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            p, a, run = row["review_pmid"].strip(), row["arm"].strip(), int(row["run"])
            if p not in data or a not in ARMS or run not in data[p][a] or data[p][a][run]["no_protocol"]:
                stop(f"scores of the people: there is no protocol of review {p}, {a}, run {run}")
            who = rated.setdefault((p, a, run), {})
            if row["person"].strip() in who or any(row[f].strip() not in ("1", "2", "3", "4", "5") for f in FIELDS):
                stop(f"scores of the people: {p}, {a}, run {run}, person {row['person']}: twice, or without 12 scores from 1 to 5")
            who[row["person"].strip()] = {f: int(row[f]) for f in FIELDS}
    persons = sorted({n for who in rated.values() for n in who})
    if len(persons) != 2 or any(len(who) != 2 for who in rated.values()) or len({x[:2] for x in rated}) < len(rated):
        stop("scores of the people: two people and one run per review and arm are needed")
    ai = {k: data[k[0]][k[1]][k[2]]["beside"] for k in rated}
    if any(None in x.values() for x in ai.values()):
        stop("scores of the people: a protocol without an AI score cannot be compared")
    middle = lambda scores: Fraction(sum(scores.values())) / len(FIELDS)
    gaps = [float(sum(map(middle, who.values())) / 2 - middle(ai[k])) for k, who in rated.items()]
    near = lambda pairs: {"field_scores": len(pairs), "same": A.mean([float(x == y) for x, y in pairs]), "within_one_point": A.mean([float(abs(x - y) <= 1) for x, y in pairs])}
    by_arm = {}
    for (p, a, _), who in rated.items():
        by_arm.setdefault(p, {})[a] = sum(map(middle, who.values())) / 2
    return {"protocols": len(rated), "people_minus_ai": A.mean(gaps), "sd": float(np.std(gaps, ddof=1)) if len(gaps) > 1 else None,
            "people_and_ai": near([(who[n][f], ai[k][f]) for k, who in rated.items() for n in persons for f in FIELDS]),
            "person_and_person": near([(who[persons[0]][f], who[persons[1]][f]) for who in rated.values() for f in FIELDS]),
            "difference_by_the_people": compare({p: (x["stirl4"], x["plain"]) for p, x in sorted(by_arm.items()) if len(x) == 2}, seed, draws)}


def analyse(path, wanted, stops=(), known=None, people=None, seed=A.SEED, draws=A.DRAWS, planned=None):
    """Everything that results.json holds."""
    whole_table, others = read_table(path, wanted)
    gone = lost(stops)
    data = {p: r for p, r in whole_table.items() if p not in gone}
    if known and set(known) - set(whole_table) - set(gone):
        stop(f"the list of reviews that were public before names reviews that are not in the table: {', '.join(sorted(set(known) - set(whole_table) - set(gone)))}")
    runs = {a: [x for r in data.values() for _, x in sorted(r[a].items())] for a in ARMS}
    values = {m: averaged(data, quality(m)) for m in MEASURES}
    main = {m: compare(values[m], seed, draws) for m in MEASURES}
    if not values["beside"]:
        stop("no review has a quality score in both arms")
    refused = {m: {p: [f for f in FIELDS if f not in used_fields(r, m)] for p, r in data.items() if len(used_fields(r, m)) < len(FIELDS)} for m in MEASURES}
    without = lambda m: compare(averaged(data, quality(m), not_flagged), seed, draws)
    result = {
        "set": wanted, "note": NOTES[wanted], "reviews": len(data), "left_out_no_run_ended": gone, "lines_of_other_sets_not_used": others,
        "runs": {a: {"runs": len(runs[a]), "no_protocol": sum(x["no_protocol"] for x in runs[a]), "no_search": sum(x["no_search"] for x in runs[a]),
                     "flagged": sum(bool(x["flags"]) for x in runs[a]), "flags": dict(sorted(Counter(f for x in runs[a] for f in x["flags"]).items())),
                     "stops": dict(sorted(Counter(x[3] for x in stops if x[1] == a).items())), "version": sorted({x["version"] for x in runs[a]}),
                     **{k: [f"{p}, run {n}" for p, r in data.items() for n, x in sorted(r[a].items()) if k in x["other_flags"]] for k in ("builder_degraded", "dates_by_hand", "repaired_script")}} for a in ARMS},
        "quality": main,
        "reviews_at_4_or_more": {m: {a: sum(v[i] >= AIM for v in values[m].values()) for i, a in enumerate(ARMS)} for m in ("beside", "alone")},
        "refused_fields": refused,
        "fields": {m: {f: compare(averaged(data, quality(m, [f])), seed, draws) for f in FIELDS} for m in ("beside", "alone")},
        "fit": {"score": compare(averaged(data, fit_score), seed, draws),
                "answers": {q: {a: {x: sum(run["answers"][q] == x for run in runs[a]) for x in POINTS} for a in ARMS} for q in QUESTIONS}},
        "counts": {k: compare(averaged(data, number_of(k)), seed, draws) for k in COUNTS},
        "counts_in_detail": {k: compare(averaged(data, number_of(k)), seed, draws) if any(isinstance(x["counts"][k], Fraction) for a in ARMS for x in runs[a]) else None for k in T.DETAILS},
        "invented_in_rated_text": {k: compare(averaged(data, less(k, notes)), seed, draws) if k == "invented_facts" or any(isinstance(x["counts"][k], Fraction) for a in ARMS for x in runs[a]) else None
                                   for k, notes in (("invented_facts", "invented_in_notes"), ("invented_facts_right", "invented_in_notes_right"))},
        "refused_checks_of_fit": {k: [p for p, r in data.items() if any(get(x) == T.REFUSED for a in ARMS for x in r[a].values())]
                                  for k, get in [("fit", lambda run: run["fit"]), *((c, lambda run, c=c: run["counts"][c]) for c in (*COUNTS, "contradictions_right", "invented_facts_right"))]},
        "search": {"included": compare(averaged(data, lambda review, run: run["included"]), seed, draws), "reference": compare(averaged(data, lambda review, run: run["reference"]), seed, draws),
                   "size_all_reviews": sizes(data, False, seed, draws), "size_sound_yardstick": sizes(data, True, seed, draws)},
        "effort": {a: {k: {"median": float(np.median([x["effort"][k] for x in runs[a]])), "lowest": min(x["effort"][k] for x in runs[a]), "highest": max(x["effort"][k] for x in runs[a])}
                       for k in EFFORT} for a in ARMS},
        "checks": {"leave_one_out": leave_one_out(values["beside"], wanted, seed, draws), "median_difference": main["beside"]["median_difference"],
                   "without_flagged_runs": {m: without(m) for m in ("beside", "alone")},
                   "without_reviews_public_before": None if known is None else {"left_out": sorted(known), **compare({p: v for p, v in values["beside"].items() if p not in known}, seed, draws)}},
        "people": agreement(people, data, seed, draws) if people else None,
        "test": None,
        "spread": spread(data, values["beside"]) if wanted == "validation" else None,
        "each_review": {p: {m: [float(x) for x in values[m][p]] if p in values[m] else None for m in MEASURES}
                        | {"runs": {a: {r: float(quality("beside")(rev, x)) if p in values["beside"] else None for r, x in sorted(rev[a].items())} for a in ARMS},
                           "flags": {a: {r: x["flags"] + ["no protocol"] * x["no_protocol"] for r, x in sorted(rev[a].items())} for a in ARMS}} for p, rev in data.items()},
        "choices": CHOICES,
        "settings": {"seed": seed, "draws": draws, "margin": MARGIN, "planned_reviews": planned, "interval": "95%, bootstrap over reviews, expanded percentile interval (Hesterberg 2015)",
                     "table": os.path.basename(path), "table_sha256": T.digest(path),
                     "scripts_sha256": {os.path.basename(m.__file__): T.digest(m.__file__) for m in (sys.modules[__name__], T, A, P)},
                     "python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__}}
    if wanted == "test":
        if not values["alone"]:
            stop("no review has a score without the registered text, so the result cannot be read (section 6 of the plan)")
        says = {m: reading(main[m]["ci"], wanted) for m in MEASURES}
        result["test"] = {"p": p_value([x - y for x, y in values["beside"].values()], wanted, seed), "readings": says,
                          "supports_stirl4": says["beside"] == says["alone"] == "gain", "sentences": conclusion(says["beside"], says["alone"])}
    return result


# ---------------------------------------------------------------------------------------------------- results.md

two, pct, points, span, number = A.two, A.pct, A.points, A.span, A.number
signed = lambda x: "-" if x is None else "0.00" if abs(x) < 0.005 else f"{x:+.2f}"
counted = lambda x: f"{x['higher']} / {x['equal']} / {x['lower']}"


def line(name, x, form=two, gap=signed):
    """One comparison as a line of a table."""
    return [name, x["reviews"], form(x["mean_stirl4"]), form(x["mean_plain"]), gap(x["difference"]) + span(x["ci"], gap), counted(x)]


def report(result):
    """The text of results.md."""
    s, test, checks, runs = result["settings"], result["test"], result["checks"], result["runs"]
    head = ["Reviews", "`stirl4`", "`plain`", "Difference (95% interval)", "Reviews with `stirl4` higher / equal / lower"]
    out = [f"# Protocols of the {result['set']} reviews: STIR-L4 against the same model without it", "", f"**{result['note']}**", "",
           f"- {result['reviews']} reviews" + (f" of {s['planned_reviews']} planned" if s["planned_reviews"] else "") + ". "
           + ", ".join(f"`{a}` {runs[a]['runs']} runs" for a in ARMS) + ".",
           "- " + " ".join(f"`{a}`: {'; '.join(runs[a]['version'])}." for a in ARMS),
           f"- Difference: `stirl4` minus `plain` within each review, then the mean. The runs of a review are averaged first. Every review counts the same.",
           f"- Intervals: 95%, {s['draws']:,} draws of whole reviews, percentiles moved outwards for few reviews, seed {s['seed']}."]
    out += [f"- **Departure from the plan:** {REVIEWS[result['set']]} reviews, seed {A.SEED} and {A.DRAWS:,} draws are planned."] * ((s["planned_reviews"], s["seed"], s["draws"]) != (REVIEWS[result["set"]], A.SEED, A.DRAWS))
    out += [f"- **Left out for both arms, because both runs of an arm were given up:** {'; '.join(f'{p} ({chr(44).join(a)})' for p, a in result['left_out_no_run_ended'].items())}."] * bool(result["left_out_no_run_ended"])
    out += [f"- The table also has lines of other sets. They were not used: {', '.join(f'{k} {n}' for k, n in result['lines_of_other_sets_not_used'].items())}."] * bool(result["lines_of_other_sets_not_used"])
    out += ["", "## Quality score, 1 to 5, mean over 12 fields", ""]
    out += A.grid(["Measure", *head], [line(name, result["quality"][m]) for m, name in MEASURES.items()])
    at = result["reviews_at_4_or_more"]
    out += [f"Reviews with a score of 4 or more, mean of the runs: `stirl4` {at['beside']['stirl4']}, `plain` {at['beside']['plain']}, of {result['quality']['beside']['reviews']}. "
            f"Without the registered text: {at['alone']['stirl4']} and {at['alone']['plain']}, of {result['quality']['alone']['reviews']}.", ""]
    for m, name in MEASURES.items():
        if result["refused_fields"][m]:
            out += [f"Left out in both arms because a rating was refused twice, or had no valid form twice. {name}: " + "; ".join(f"{p}, {'all 12 fields' if len(f) == len(FIELDS) else ', '.join(FIELD_NAMES[x] for x in f)}" for p, f in result["refused_fields"][m].items()) + ".", ""]
    if test:
        out += ["## What the result says", "", test["sentences"], "",
                f"- Reading beside the registered text: **{test['readings']['beside']}**. Without it: **{test['readings']['alone']}**. Mean of the two readers: {test['readings']['beside_readers']} and {test['readings']['alone_readers']}.",
                f"- The result supports STIR-L4: {'yes' if test['supports_stirl4'] else 'no'}.",
                f"- Two-sided exact sign-flip test of the main outcome: {A.p_text(test['p'])}. The interval decides, not p.",
                f"- Gain: the interval lies above zero. Loss: below zero. Level: it includes zero and lies wholly between -{MARGIN} and +{MARGIN}. Open: any other.", ""]
    out += ["## Scores by field", ""]
    out += A.grid(["Field", "`stirl4`", "`plain`", "Difference (95% interval)", "Higher / equal / lower", "Without the registered text: `stirl4`", "`plain`", "Difference (95% interval)"],
                  [[FIELD_NAMES[f], two(x["mean_stirl4"]), two(x["mean_plain"]), signed(x["difference"]) + span(x["ci"], signed), counted(x),
                    two(y["mean_stirl4"]), two(y["mean_plain"]), signed(y["difference"]) + span(y["ci"], signed)] for f in FIELDS for x, y in [(result["fields"]["beside"][f], result["fields"]["alone"][f])]])
    out += ["Twelve fields in two modes give 24 intervals. Some of them can leave out zero by chance. They support no conclusion.", ""]
    out += ["## Do the decisions fit together, and what is wrong", ""]
    both = {k: x for k in ("contradictions_right", "invented_facts_right") if (x := result["counts_in_detail"][k])}  # the count that holds: both readings agree
    alone = lambda k: ", first reading alone," if f"{k}_right" in both else ""
    rated = {k: x for k, x in result["invented_in_rated_text"].items() if x}
    out += A.grid(["Measure", *head], [line("Fit, 0 to 1 (yes 1, partly 0.5, no 0)", result["fit"]["score"])] + [line(f"{DETAIL_NAMES[k]} per protocol (fewer is better)", x) for k, x in both.items()]
                  + [line("The same invented facts without the section on what planning found per protocol", rated[k]) for k in ("invented_facts_right",) if k in rated]
                  + [x for k in COUNTS for x in (line(f"{COUNT_NAMES[k]}{alone(k)} per protocol (fewer is better)", result["counts"][k]),
                                                 *([line(f"Invented facts without the section on what planning found{alone(k)} per protocol", rated[k])] if k in rated else []))]
                  + [line(f"{name} per protocol", x) for k, name in DETAIL_NAMES.items() if k not in both and (x := result["counts_in_detail"][k])])
    out += ["Only `stirl4` has a section on what planning found. The two arms are compared on the same kind of text in the lines without this section. In the check of facts a heading over this section and the length of the record can show a reader the arm.", ""]
    out += [f"A run without a protocol has no counts: `stirl4` {runs['stirl4']['no_protocol']}, `plain` {runs['plain']['no_protocol']}." + ("" if result["counts_in_detail"]["contradictions_right"] else
            " **The counted contradictions and invented facts have had no second reading.** In training the first reading also counted some that were wrong."), ""]
    say = lambda x: " / ".join(str(x[k]) for k in ("yes", "partly", "no", "does not apply"))
    out += A.grid(["Question", "`stirl4`: runs with yes / partly / no / does not apply", "`plain`: the same"], [[QUESTION_NAMES[q], say(x["stirl4"]), say(x["plain"])] for q, x in result["fit"]["answers"].items()])
    held = {k: v for k, v in result["refused_checks_of_fit"].items() if v}
    out += ["Left out in both arms because a check was refused. " + "; ".join(f"{COUNT_NAMES.get(k) or DETAIL_NAMES.get(k, 'Fit')}: {', '.join(v)}" for k, v in held.items()) + ".", ""] if held else []
    out += ["These measures are not added to the quality score. The 22 points on which the open points are counted are points that STIR-L4 is told to settle, and the plain request is not. The ten questions are read one by one.", "", "## Second outcome: the search", ""]
    find = result["search"]
    out += A.grid(["Measure", *head], [line(name, find[k], pct, points) for k, name in (("included", "Included reports found, difference in points"), ("reference", "The same among the reports that the review's own search finds"))])
    out += A.grid(["Size: records divided by those of the review's own search", "`stirl4`: geometric mean (95% interval)", f"Over {SIZE_AIM}", "`plain`: geometric mean (95% interval)", f"Over {SIZE_AIM}", "Records of `stirl4` divided by those of `plain`"],
                  [[name, *(y for a in ARMS for y in (two(x[a]["geometric_mean"]) + span(x[a]["ci"], two), f"{x[a]['over_1_5']} of {x[a]['reviews']}")),
                    two(x["ratio"]["stirl4_to_plain"]) + span(x["ratio"]["ci"], two) + f", {x['ratio']['reviews']} reviews"]
                   for name, x in (("All reviews with a size", find["size_all_reviews"]), ("Reviews with a sound yardstick", find["size_sound_yardstick"]))])
    out += [f"The aim of the investigator is a size within {SIZE_AIM} times.", "", "## Effort per run", ""]
    show = lambda x, k: "{} ({} to {})".format(*(number(x[k][j], int(k == "minutes")) for j in ("median", "lowest", "highest")))
    out += A.grid(["Median (lowest to highest)", "`stirl4`", "`plain`"], [[name, *(show(result["effort"][a], k) for a in ARMS)] for k, name in EFFORT.items()])
    out += ["The queries that the scripts of the STIR-L4 search builder send by themselves are not among the PubMed calls.", "", "## Runs", ""]
    out += A.grid(["Runs", *(f"`{a}`" for a in ARMS)], [[name, *(f(runs[a]) for a in ARMS)] for name, f in (
        ("In the table", lambda x: x["runs"]), ("Without a protocol (1 in all 12 fields)", lambda x: x["no_protocol"]), ("Without a usable search (nothing found)", lambda x: x["no_search"]),
        *((f"Flag: {name}", lambda x, k=k: x["flags"].get(k, 0)) for k, name in FLAG_NAMES.items()),
        ("Stopped and started again", lambda x: x["stops"].get("repeated", 0)), ("Not valid and repeated", lambda x: x["stops"].get("invalid", 0)), ("Given up", lambda x: x["stops"].get("given up", 0)))])

    out += [f"- {name}, `{a}`: {'; '.join(runs[a][k]) or 'none'}." for k, name in (("builder_degraded", "Fewer than five of seven readers in the search builder"), ("dates_by_hand", "Date lines taken out of the search by hand"), ("repaired_script", "Made with a script that was repaired during the runs")) for a in ARMS] + ["", "All figures but the main outcome in the test set are descriptive.", ""]
    main, loo, bare, before = result["quality"]["beside"], checks["leave_one_out"], checks["without_flagged_runs"], checks["without_reviews_public_before"]
    out += ["## Checks of the main figure", "", f"- t interval: {signed(main['difference'])}{span(main['ci_t'], signed)}.", f"- Median difference: {signed(main['median_difference'])}."]
    if loo:
        out.append(f"- Each review left out in turn: the mean difference goes from {signed(loo['lowest'])} (without {loo['lowest_without']}) to {signed(loo['highest'])} (without {loo['highest_without']})."
                   + ("" if not test else f" The reading changes without {', '.join(q)}." if (q := [p for p, r in loo["readings"].items() if r != test["readings"]["beside"]]) else " The reading never changes."))
    flagged = sum(runs[a]["flagged"] for a in ARMS)
    out.append(f"- Without the flagged runs ({flagged}): {signed(bare['beside']['difference'])}{span(bare['beside']['ci'], signed)} on {bare['beside']['reviews']} reviews. Without the registered text: "
               f"{signed(bare['alone']['difference'])}{span(bare['alone']['ci'], signed)}." if flagged else "- No run has a flag.")
    out.append("- Reviews whose protocol paper or preprint was public before the training cutoff: no list was given." if before is None else
               "- No review is on the list of protocol papers or preprints that were public before the training cutoff." if not before["left_out"] else
               f"- Without the reviews whose protocol paper or preprint was public before the training cutoff ({', '.join(before['left_out'])}): {signed(before['difference'])}{span(before['ci'], signed)} on {before['reviews']} reviews.")
    out.append("")
    if result["people"]:
        x, d = result["people"], result["people"]["difference_by_the_people"]
        out += ["## The two people beside the AI score", "", f"- {x['protocols']} protocols" + (f" of {2 * result['reviews']} that are planned, one run per review and arm" if x["protocols"] != 2 * result["reviews"] else "") + f". Score of the people minus score of the AI: mean {signed(x['people_minus_ai'])}, standard deviation {two(x['sd'])}.",
                *(f"- {name}: the same score in {pct(x[k]['same'])} of {x[k]['field_scores']} pairs of field scores, within one point in {pct(x[k]['within_one_point'])}." for k, name in (("people_and_ai", "A person and the AI"), ("person_and_person", "The two people"))),
                f"- Difference between the arms by the people: {signed(d['difference'])}{span(d['ci'], signed)} on {d['reviews']} reviews.", ""]
    if result["spread"]:
        x = result["spread"]
        out += ["## Spread, and what it means for the test set", ""]
        out += A.grid(["Standard deviation of the quality score", *(f"`{a}`" for a in ARMS)], [[name, *(two(x["arms"][a][k]) for a in ARMS)] for k, name in (
            ("sd_between_reviews", "Between reviews"), ("sd_of_the_difference_between_two_runs", "Of the difference between two runs of a review"), ("sd_of_one_run", "Of one run around the mean of its review"))])
        if "expected" in x:
            e = x["expected"][30]
            to = lambda v: f"{two(v[0])} to {two(v[1])}"
            out += [f"- The difference between the arms has a standard deviation of {two(x['sd_of_differences'])} over {x['reviews']} reviews ({to(x['sd_95_range'])}). The plan assumed 0.40, and 0.34 for the difference between two runs.",
                    f"- With 30 reviews the interval would reach about {two(e['half_width'])} to each side ({to(e['half_width_for_the_range_of_the_sd'])}). A true difference of {two(e['smallest_difference_80_power'])} "
                    f"({to(e['smallest_difference_for_the_range_of_the_sd'])}) would be shown in 8 of 10 studies.", ""]
    out += ["## Each review", "", "Quality score, mean of the runs. In brackets the two runs. A star marks a flagged run, a cross a run without a protocol.", ""]
    mark = lambda x, a: ", ".join(two(v) + "*" * bool(set(x["flags"][a][r]) & set(FLAG_NAMES)) + "x" * ("no protocol" in x["flags"][a][r]) for r, v in x["runs"][a].items())
    pair = lambda v: ["-"] * 3 if v is None else [two(v[0]), two(v[1]), signed(v[0] - v[1])]
    rows = []
    for p, x in result["each_review"].items():
        b = pair(x["beside"])
        rows.append([p, *(f"{b[i]} ({mark(x, a)})" if x["beside"] else "-" for i, a in enumerate(ARMS)), b[2], *pair(x["alone"])])
    out += A.grid(["Review", "`stirl4`", "`plain`", "Difference", "Without the registered text: `stirl4`", "`plain`", "Difference"], rows)
    out += ["## Points that the plan leaves open, and what was done", ""] + [f"- {x}" for x in CHOICES]
    return "\n".join(out).rstrip() + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("table")
    ap.add_argument("--set", required=True, choices=sorted(REVIEWS))
    ap.add_argument("--out", required=True)
    ap.add_argument("--stops")
    ap.add_argument("--planned", type=int)
    ap.add_argument("--known-before")
    ap.add_argument("--people")
    ap.add_argument("--seed", type=int, default=A.SEED)
    ap.add_argument("--draws", type=int, default=A.DRAWS)
    a = ap.parse_args()
    if a.people and a.set != "test":
        stop("the scores of the people belong to the test set (section 8 of the plan)")
    if a.set == "test" and not a.known_before:
        stop("the test set needs --known-before (section 8 of the plan). If no review belongs in the list, give an empty file")
    for name in ("results.json", "results.md"):
        if os.path.exists(os.path.join(a.out, name)):
            os.replace(os.path.join(a.out, name), os.path.join(a.out, name + ".old"))  # when this start is refused, no older result stands under the name
    stops, planned, known = T.read_stops(a.stops), a.planned or REVIEWS[a.set], None
    if a.known_before:
        with open(a.known_before, encoding="utf-8") as f:
            known = [x.split()[0] for x in f if x.strip() and not x.startswith("#")]
    table = read_table(a.table, a.set)[0]
    if {x[0] for x in stops} - set(table) - set(lost(stops)):
        stop(f"the list of stops names reviews that are not in the table: {', '.join(sorted({x[0] for x in stops} - set(table) - set(lost(stops))))}")
    missing = incomplete(table, planned, stops)
    if missing:
        stop("\n  ".join([f"the {a.set} set is analysed only when it is complete. Missing or wrong:"] + missing))
    result = analyse(a.table, a.set, stops, known, a.people, a.seed, a.draws, planned)
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "results.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, indent=1, allow_nan=False)
        f.write("\n")
    with open(os.path.join(a.out, "results.md"), "w", encoding="utf-8") as f:
        f.write(report(result))
    print(f"{result['reviews']} reviews of the set '{a.set}': results.json and results.md written")


if __name__ == "__main__":
    main()
