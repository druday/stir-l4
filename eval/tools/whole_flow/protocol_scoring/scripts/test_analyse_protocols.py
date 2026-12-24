"""Tests of analyse_protocols.py and make_protocol_table.py on made-up data with known answers.

    python3 test_analyse_protocols.py                                  all tests (about a minute)
    python3 test_analyse_protocols.py --coverage FILE.json [--studies 20000]
                                                                       how often the 95% interval holds the true difference, for 20 and 30
                                                                       reviews with a standard deviation of 0.3 and 0.4, and which reading
                                                                       a test set would get for several true differences (some minutes)

No file of the study is read, and no result is computed here. All numbers are made up."""
import argparse
import csv
import hashlib
import itertools
import json
import math
import os
import random
import statistics
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction

os.environ.setdefault("VECLIB_MAXIMUM_THREADS", "1")
import numpy as np

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
FORM = f"{os.path.dirname(HERE)}/docs/fit_form_v1.json"
sys.path.insert(0, HERE)
import analyse_protocols as Q
import make_protocol_table as T

A, F = Q.A, T.FIELDS


# ------------------------------------------------------------------------------------------------ made-up tables

def scores(x):
    """12 scores: from one number, from a list, or from text such as '4x6 5x6'."""
    if isinstance(x, int):
        return [x] * 12
    if isinstance(x, str):
        x = [int(a) for part in x.split() for a, n in [part.split("x")] for _ in range(int(n))]
    assert len(x) == 12
    return x


def line(p, arm, run, beside=3, alone=None, readers=None, alone_readers=None, fit="yes", counts=(0, 0, 0), wanted="test", **more):
    """One line of the table. Without other words the mode alone has the same scores, and the readers agree with the settled score."""
    alone = beside if alone is None else alone
    row = {**dict.fromkeys(T.COLUMNS, ""), "review_pmid": str(p), "set": wanted, "arm": arm, "run": str(run), "version": f"{arm} v1", "name": f"N{p}{arm}{run}", "no_protocol": "0",
           "exchanges": "10", "minutes": "20.0", "pubmed_calls": "30", "output_tokens": "4000", "no_search": "0", "included_n": "10", "included_found": "8", "ref_n": "5", "ref_found": "4",
           "records": "1000", "yardstick": "1000", "yardstick_unsound": "0", "weak_yardstick": "0", "size": "1.0000"}
    if beside is None:  # no protocol
        row.update(no_protocol="1", name="")
    else:
        for mode, x, two in (("beside", beside, readers), ("alone", alone, alone_readers)):
            refused = x == T.REFUSED
            one, a, b = ([T.REFUSED] * 12,) * 3 if refused else (scores(x), *((scores(x),) * 2 if two is None else map(scores, two)))
            row.update({f"{mode}_{f}": str(v) for f, v in zip(F, one)})
            row.update({f"{mode}_reader1": " ".join(map(str, a)), f"{mode}_reader2": " ".join(map(str, b)), f"{mode}_mean": T.mean(one), f"{mode}_readers_mean": T.mean(a + b)})
        row.update({f"fit_{q}": x for q, x in zip(T.QUESTIONS, [fit] * 10 if isinstance(fit, str) else fit)}, **{k: str(v) for k, v in zip(T.COUNTS, counts)})
    row.update({k: str(v) for k, v in more.items()})
    return row


def review(p, stirl4, plain, **more):
    """Four lines: two runs in each arm. stirl4 and plain: the scores of the two runs."""
    return [line(p, arm, run, x, **more) for arm, two in (("stirl4", stirl4), ("plain", plain)) for run, x in enumerate(two, 1)]


def write(rows, folder, name="table.csv"):
    path = f"{folder}/{name}"
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, T.COLUMNS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    return path


# Four reviews. Differences by hand: 1: 3.5 - 3 = 0.5. 2: (4.5 + 4) / 2 - 4 = 0.25. 3: 3 - (3 + 3.5) / 2 = -0.25. 4: 0
HAND = review(1, (4, 3), (3, 3)) + review(2, ("4x6 5x6", 4), (4, 4)) + review(3, (3, 3), (3, "3x6 4x6")) + review(4, (2, 2), (2, 2))


class Case(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dir = folder.name

    def run_on(self, rows, wanted="test", **more):
        return Q.analyse(write(rows, self.dir), wanted, draws=more.pop("draws", 10000), **more)

    def close(self, a, b, places=9):
        if isinstance(b, (list, tuple)):
            self.assertEqual(len(a), len(b))
            for x, y in zip(a, b):
                self.assertAlmostEqual(x, y, places)
        else:
            self.assertAlmostEqual(a, b, places)

    def refused(self, call, *words):
        with self.assertRaises(SystemExit) as e:
            call()
        for w in words:
            self.assertIn(w, str(e.exception))


class ByHand(Case):
    def test_main_figure(self):
        x = self.run_on(HAND)["quality"]["beside"]
        self.assertEqual((x["reviews"], x["higher"], x["equal"], x["lower"]), (4, 2, 1, 1))
        self.close(x["mean_stirl4"], (3.5 + 4.25 + 3 + 2) / 4)
        self.close(x["mean_plain"], (3 + 4 + 3.25 + 2) / 4)
        self.close(x["difference"], 0.125)
        self.close(x["median_difference"], 0.125)
        self.close(x["sd_of_differences"], math.sqrt(0.3125 / 3))
        half = 3.182446305 * math.sqrt(0.3125 / 3) / 2  # t with 3 degrees of freedom, from a printed table
        self.close(x["ci_t"], [0.125 - half, 0.125 + half], 7)
        self.close(x["ci"], [-0.25, 0.5])  # 4 reviews: under 0.02% is cut off at each end, and the lowest draw has a share of 1 / 256

    def test_interval_against_all_draws(self):
        """Six reviews: all 6 ** 6 draws are counted here, without the functions of the analysis."""
        d = [0.5, 0.25, -0.25, 0.0, 0.75, 0.125]
        rows = [r for i, x in enumerate(d) for r in review(i + 1, *(([round(48 + 12 * x) // 12 + (k < round(12 * x) % 12) for k in range(12)],) * 2, (4, 4)) if x >= 0 else ((4, 4), ("4x9 5x3",) * 2))]
        got = self.run_on(rows, draws=100_000)["quality"]["beside"]
        exact = [round(12 * x) / 12 for x in d]
        self.close(got["difference"], sum(exact) / 6)
        means = sorted(sum(c) / 6 for c in itertools.product(exact, repeat=6))
        cut = statistics.NormalDist().cdf(-math.sqrt(6 / 5) * 2.570581836)
        self.assertLess(abs(got["ci"][0] - means[int(cut * len(means))]), 0.03)
        self.assertLess(abs(got["ci"][1] - means[-1 - int(cut * len(means))]), 0.03)

    def test_reviews_at_4_or_more(self):
        r = self.run_on(HAND)["reviews_at_4_or_more"]
        self.assertEqual(r["beside"], {"stirl4": 1, "plain": 1})
        rows = review(1, ("4x11 3x1", "4x11 5x1"), ("4x11 3x1", 4)) + review(2, (3, 3), (3, 3))  # 47/12 and 49/12 give 4 exactly; 47/12 and 4 do not
        self.assertEqual(self.run_on(rows)["reviews_at_4_or_more"]["beside"], {"stirl4": 1, "plain": 0})

    def test_readers_modes_and_fields(self):
        rows = [line(1, "stirl4", 1, 4, 3, (4, 5), (2, 3)), line(1, "stirl4", 2, "4x11 2x1", 3, (4, 4), (3, 3)), line(1, "plain", 1, 3, 3, (3, 3), (3, 3)), line(1, "plain", 2, 3, 2, (2, 3), (3, 3))]
        r = self.run_on(rows + review(2, (3, 3), (3, 3)))
        q, f = r["quality"], r["fields"]["beside"]
        self.close(q["beside"]["difference"], ((4 + 46 / 12) / 2 - 3) / 2)
        self.close(q["beside_readers"]["difference"], ((4.5 + 4) / 2 - (3 + 2.5) / 2) / 2)
        self.close(q["alone"]["difference"], (3 - 2.5) / 2)
        self.close(q["alone_readers"]["difference"], ((2.5 + 3) / 2 - 3) / 2)
        self.close(f["design"]["difference"], (4 - 3) / 2)
        self.close(f["subgroups"]["difference"], ((4 + 2) / 2 - 3) / 2)
        self.close(sum(x["difference"] for x in f.values()) / 12, q["beside"]["difference"])

    def test_fit_and_counts(self):
        one = ["yes"] * 5 + ["partly"] * 2 + ["no"] * 2 + ["does not apply"]
        rows = [line(1, "stirl4", 1, fit=one, counts=(1, 0, 4)), line(1, "stirl4", 2, fit="yes", counts=(0, 1, 2)), line(1, "plain", 1, fit="no", counts=(5, 0, 6)), line(1, "plain", 2, fit="partly", counts=(2, 0, 7))]
        r = self.run_on(rows + review(2, (3, 3), (3, 3)))
        self.close(r["fit"]["score"]["mean_stirl4"], ((6 / 9 + 1) / 2 + 1) / 2)
        self.close(r["fit"]["score"]["mean_plain"], (0.25 + 1) / 2)
        self.assertEqual(r["fit"]["answers"]["same_outcomes"]["stirl4"], {"yes": 3, "partly": 0, "no": 0, "does not apply": 1})
        self.assertEqual(r["fit"]["answers"]["scope"]["plain"], {"yes": 2, "partly": 1, "no": 1, "does not apply": 0})
        self.close([r["counts"][k]["difference"] for k in T.COUNTS], [(0.5 - 3.5) / 2, 0.5 / 2, (3 - 6.5) / 2])

    def test_search_and_size(self):
        rows = review(1, (3, 3), (3, 3)) + review(2, (3, 3), (3, 3), weak_yardstick=1) + review(3, (3, 3), (3, 3), yardstick_unsound=1, weak_yardstick=1) + review(4, (3, 3), (3, 3), ref_n=0, ref_found=0)
        rows[0].update(included_found="10", ref_found="5", records="4000")  # run 1 of stirl4 in review 1: four times the own search; run 2 has the same size
        rows[4].update(records="0", included_found="0", ref_found="0")  # review 2: no record counts as one
        r = self.run_on(rows)["search"]
        self.close(r["included"]["difference"], (0.1 + -0.4) / 4)
        self.assertEqual(r["reference"]["reviews"], 3)
        self.close(r["reference"]["difference"], (0.1 - 0.4) / 3)
        whole, sound = r["size_all_reviews"], r["size_sound_yardstick"]
        self.assertEqual((whole["stirl4"]["reviews"], sound["stirl4"]["reviews"], whole["stirl4"]["over_1_5"], whole["plain"]["over_1_5"]), (3, 2, 1, 0))
        self.close(whole["stirl4"]["geometric_mean"], (2 * math.sqrt(1 / 1000) * 1) ** (1 / 3))
        self.close(sound["ratio"]["stirl4_to_plain"], math.sqrt(2))

    def test_effort(self):
        rows = review(1, (3, 3), (3, 3)) + review(2, (3, 3), (3, 3))
        for row, n in zip([r for r in rows if r["arm"] == "stirl4"], (10, 30, 20, 60)):
            row["exchanges"] = str(n)
        x = self.run_on(rows)["effort"]
        self.assertEqual(x["stirl4"]["exchanges"], {"median": 25, "lowest": 10, "highest": 60})
        self.assertEqual(x["plain"]["minutes"], {"median": 20, "lowest": 20, "highest": 20})

    def test_spread(self):
        r = self.run_on([{**x, "set": "validation"} for x in HAND], "validation")["spread"]
        self.close(r["arms"]["stirl4"]["sd_of_the_difference_between_two_runs"], math.sqrt((1 + 0.25 + 0 + 0) / 4))
        self.close(r["arms"]["stirl4"]["sd_of_one_run"], math.sqrt(1.25 / 8))
        self.close(r["arms"]["plain"]["mean_distance_between_two_runs"], 0.5 / 4)
        self.close(r["arms"]["stirl4"]["sd_between_reviews"], statistics.stdev([3.5, 4.25, 3, 2]))
        self.close(r["sd_of_differences"], math.sqrt(0.3125 / 3))
        self.close(r["expected"][30]["half_width"], 2.045229642 * math.sqrt(0.3125 / 3) / math.sqrt(30), 7)

    def test_the_figures_of_the_plan(self):
        """Section 5: a standard deviation of 0.4 gives 0.19 and 0.15, and 0.2 is shown in 8 of 10 studies."""
        x, y = Q.P.from_spread(0.4, [0.4, 0.4], 20), Q.P.from_spread(0.4, [0.4, 0.4], 30)
        self.assertEqual([round(v, 2) for v in (x["half_width"], y["half_width"], y["smallest_difference_80_power"])], [0.19, 0.15, 0.21])


class Runs(Case):
    def test_a_run_without_a_protocol(self):
        """It gets 1 in all 12 fields in both modes, no to all ten questions, and no counts."""
        rows = HAND + [line(5, "stirl4", 1, None), line(5, "stirl4", 2, 4, counts=(2, 0, 0)), line(5, "plain", 1, 3), line(5, "plain", 2, 3)]
        r = self.run_on(rows)
        x = r["each_review"]["5"]
        self.assertEqual([x[m][0] for m in Q.MEASURES], [2.5] * 4)
        self.close(r["quality"]["beside"]["difference"], (0.5 + 0.25 - 0.25 + 0 - 0.5) / 5)
        self.close(r["fields"]["alone"]["rob"]["difference"], (0.5 + 0 + 0 + 0 - 0.5) / 5)
        self.close(r["fit"]["score"]["difference"], -0.5 / 5)
        self.close(r["counts"]["invented_facts"]["mean_stirl4"], 2 / 5)
        self.assertEqual((r["runs"]["stirl4"]["no_protocol"], r["runs"]["plain"]["no_protocol"], r["fit"]["answers"]["scope"]["stirl4"]["no"]), (1, 0, 1))
        self.assertIn("2.50 (1.00x, 4.00)", Q.report(r))

    def test_both_runs_without_a_protocol(self):
        r = self.run_on(HAND + [line(5, "stirl4", 1, None), line(5, "stirl4", 2, None), line(5, "plain", 1, 3), line(5, "plain", 2, 3)])
        self.assertEqual(r["each_review"]["5"]["beside"], [1, 3])
        self.assertEqual((r["quality"]["beside"]["reviews"], r["counts"]["open_points"]["reviews"]), (5, 4))  # the review counts, but it has no counts in one arm

    def test_no_search(self):
        r = self.run_on(HAND + [line(5, "stirl4", 1, 4, no_search=1, included_found=0, ref_found=0, records="", size=""), line(5, "stirl4", 2, 4), line(5, "plain", 1, 4), line(5, "plain", 2, 4)])
        self.close(r["search"]["included"]["difference"], -0.4 / 5)
        self.assertEqual((r["runs"]["stirl4"]["no_search"], r["search"]["size_all_reviews"]["stirl4"]["reviews"], r["quality"]["beside"]["equal"]), (1, 5, 2))

    def test_a_missing_run_is_named(self):
        data, _ = Q.read_table(write(HAND[1:], self.dir), "test")
        self.assertEqual(Q.incomplete(data, 4), ["1, stirl4: the table has run 2, and run 1, run 2 is expected"])
        self.assertEqual(Q.incomplete(data, 5)[0], "4 reviews, 5 are planned")
        self.assertEqual(Q.incomplete(data, 4, [("1", "stirl4", 1, "given up")]), [])
        full, _ = Q.read_table(write(HAND, self.dir), "test")
        self.assertEqual(Q.incomplete(full, 4), [])
        self.assertEqual(len(Q.incomplete(full, 4, [("1", "stirl4", 1, "given up")])), 1)  # given up, and there all the same

    def test_a_run_that_was_given_up(self):
        """The other run stands alone: review 1 has 3 - 3 = 0 instead of 0.5."""
        r = self.run_on(HAND[1:], stops=[("1", "stirl4", 1, "given up")])
        self.assertEqual(r["each_review"]["1"]["beside"], [3, 3])
        self.close(r["quality"]["beside"]["difference"], 0)

    def test_a_review_without_any_run_in_one_arm(self):
        """Both runs of plain were given up: the review leaves both arms and is named."""
        stops = [("1", "plain", 1, "given up"), ("1", "plain", 2, "given up")]
        rows = [x for x in HAND if (x["review_pmid"], x["arm"]) != ("1", "plain")]
        data, _ = Q.read_table(write(rows, self.dir), "test")
        self.assertEqual(Q.incomplete(data, 4, stops), [])
        r = self.run_on(rows, stops=stops)
        self.assertEqual((r["reviews"], r["left_out_no_run_ended"], r["runs"]["stirl4"]["runs"]), (3, {"1": ["plain"]}, 6))
        self.close(r["quality"]["beside"]["difference"], 0)
        self.assertIn("1 (plain)", Q.report(r))

    def test_two_versions_are_named(self):
        rows = [dict(x) for x in HAND]
        rows[0]["version"] = "another"
        self.assertIn("stirl4 has more than one version", Q.incomplete(Q.read_table(write(rows, self.dir), "test")[0], 4)[0])

    def test_flagged_runs(self):
        """Flagged: run 1 of stirl4 in review 1 (then 3 - 3 = 0), and both runs of plain in review 2 (the review leaves this check)."""
        rows = [dict(x) for x in HAND]
        rows[0]["flags"] = "quiz_failed"
        rows[6]["flags"], rows[7]["flags"] = "after_last_exchange", "after_last_exchange"
        r = self.run_on(rows)
        self.close(r["quality"]["beside"]["difference"], 0.125)  # they count in the main figure
        x = r["checks"]["without_flagged_runs"]["beside"]
        self.assertEqual((x["reviews"], r["runs"]["stirl4"]["flagged"], r["runs"]["plain"]["flags"]), (3, 1, {"after_last_exchange": 2}))
        self.close(x["difference"], (0 - 0.25 + 0) / 3)
        self.assertIn("Without the flagged runs (3)", Q.report(r))
        rows[0]["flags"] = "something"
        self.refused(lambda: self.run_on(rows), "unknown flag")

    def test_a_refused_rating(self):
        """One run of plain in review 1 has no rating without the registered text: the review leaves this mode, and only this one."""
        rows = [x for x in HAND if x["review_pmid"] != "1"] + [line(1, "stirl4", 1, 4), line(1, "stirl4", 2, 3), line(1, "plain", 1, 3, T.REFUSED), line(1, "plain", 2, 3)]
        r = self.run_on(rows)
        self.assertEqual((r["quality"]["beside"]["reviews"], r["quality"]["alone"]["reviews"], r["quality"]["alone_readers"]["reviews"]), (4, 3, 3))
        self.close(r["quality"]["beside"]["difference"], 0.125)
        self.close(r["quality"]["alone"]["difference"], 0)
        self.assertEqual(r["refused_fields"]["alone"], {"1": F})
        self.assertIn("1, all 12 fields", Q.report(r))

    def test_one_refused_field(self):
        """The field is left out in all runs of both arms: review 1 of stirl4 has 5 in this field, which then does not count."""
        rows = [line(1, "stirl4", 1, "5x1 4x11"), line(1, "stirl4", 2, "5x1 4x11"), line(1, "plain", 1, "1x1 3x11"), line(1, "plain", 2, 3)] + review(2, (3, 3), (3, 3))
        rows[2].update(beside_design=T.REFUSED, beside_mean=T.REFUSED)
        r = self.run_on(rows)
        self.assertEqual(r["each_review"]["1"]["beside"], [4, 3])
        self.assertEqual((r["refused_fields"]["beside"], r["fields"]["beside"]["design"]["reviews"], r["fields"]["beside"]["population"]["reviews"]), ({"1": ["design"]}, 1, 2))
        self.assertEqual(r["refused_fields"]["beside_readers"], {})
        self.assertIn("1, Study design", Q.report(r))

    def test_a_refused_check_of_fit(self):
        rows = [dict(x) for x in HAND]
        rows[0].update({f"fit_{q}": T.REFUSED for q in T.QUESTIONS}, contradictions=T.REFUSED, open_points=T.REFUSED)
        r = self.run_on(rows)
        self.assertEqual([r["fit"]["score"]["reviews"], *(r["counts"][k]["reviews"] for k in T.COUNTS)], [3, 4, 3, 3])
        self.assertIn("Fit: 1; Contradictions: 1; Open points of method: 1.", Q.report(r))

    def test_wrong_tables(self):
        for change, words in (({"beside_design": "6"}, "a score from 1 to 5"), ({"beside_mean": "4.1000"}, "the scores of the fields give"), ({"fit_scope": "maybe"}, "an answer on fit"), ({"alone_design": ""}, "a score from 1 to 5"),
                              ({"included_found": "11"}, "more reports found"), ({"records": "3"}, "fewer records"), ({"run": "3"}, "run 1 or 2"), ({"arm": "own"}, "the arm"), ({"included_n": "9"}, "own search"),
                              ({"no_protocol": "1"}, "cannot have scores"), ({"open_points": ""}, "a whole number"), ({"no_search": "1"}, "without a search"), ({"contradictions_right": "1"}, "than there can be"), ({"facts_looked_up": "2", "invented_facts_right": "x"}, "a whole number")):
            rows = [dict(x) for x in HAND]
            rows[1].update(change)
            self.refused(lambda: self.run_on(rows), "line 3", words)
        self.refused(lambda: self.run_on(HAND + HAND[:1]), "there twice")
        self.refused(lambda: Q.read_table(write(HAND, self.dir), "validation"), "no line of the set 'validation'; the table has test")

    def test_other_sets_are_not_joined(self):
        more = [{**x, "set": "validation", "review_pmid": "9" + x["review_pmid"]} for x in HAND]
        a, b = self.run_on(HAND), self.run_on(HAND + more)
        self.assertEqual((a["quality"], b["lines_of_other_sets_not_used"]), (b["quality"], {"validation": 16}))

    def test_order_of_rows(self):
        a = self.run_on(HAND)
        for seed in range(3):
            rows = list(HAND)
            random.Random(seed).shuffle(rows)
            b = self.run_on(rows)
            self.assertEqual({k: v for k, v in a.items() if k != "settings"}, {k: v for k, v in b.items() if k != "settings"})
            self.assertEqual(Q.report(a), Q.report(b))


def many(differences, alone=None, spread=0):
    """One review for each difference, given in steps of 1/12: plain has 3 in every field, stirl4 one point more or less in so many fields."""
    made = lambda k: [3 + (k > i) - (-k > i) for i in range(12)]
    return [r for p, (k, m) in enumerate(zip(differences, alone or differences), 1)
            for r in [line(p, "stirl4", run, made(k), made(m)) for run in (1, 2)] + [line(p, "plain", run, 3) for run in (1, 2)]]


class Reading(Case):
    def test_all_equal(self):
        r = self.run_on(many([0] * 30))
        x = r["quality"]["beside"]
        self.assertEqual((x["difference"], x["ci"], x["ci_t"], x["equal"], r["test"]["p"], r["test"]["readings"]["beside"]), (0, [0, 0], [0, 0], 30, 1, "level"))
        self.assertFalse(r["test"]["supports_stirl4"])

    def test_gain_loss_level_open(self):
        for d, says in (([3, 4, 5] * 10, "gain"), ([-3, -4, -5] * 10, "loss"), ([1, -1, 0] * 10, "level"), ([12, -10, 1] * 10, "open")):
            r = self.run_on(many(d))
            self.assertEqual(r["test"]["readings"], dict.fromkeys(Q.MEASURES, says))
            self.assertEqual(r["test"]["supports_stirl4"], says == "gain")
            self.assertTrue(r["test"]["sentences"].startswith(Q.READS[says]))
            self.assertIn(f"Reading beside the registered text: **{says}**", Q.report(r))

    def test_limits(self):
        for ci, says in (([0.01, 0.2], "gain"), ([1e-9, 0.5], "gain"), ([0, 0.2], "level"), ([-0.2, 0], "level"), ([-0.3, -0.01], "loss"), ([-0.25, 0.1], "open"), ([-0.1, 0.25], "open"),
                         ([-0.249, 0.249], "level"), ([-0.3, 0.3], "open"), ([-0.3, 0.1], "open")):
            self.assertEqual(Q.reading(ci, "test"), says, ci)

    def test_the_mode_without_the_registered_text_reads_differently(self):
        """Section 6: a gain only beside the registered text is not claimed."""
        r = self.run_on(many([3, 4, 5] * 10, [1, -1, 0] * 10))
        self.assertEqual((r["test"]["readings"]["beside"], r["test"]["readings"]["alone"], r["test"]["supports_stirl4"]), ("gain", "level", False))
        self.assertIn("The two readings differ, so no gain is claimed.", r["test"]["sentences"])
        r = self.run_on(many([1, -1, 0] * 10, [3, 4, 5] * 10))
        self.assertEqual((r["test"]["readings"]["beside"], r["test"]["readings"]["alone"], r["test"]["supports_stirl4"]), ("level", "gain", False))
        self.assertIn("no gain is claimed", r["test"]["sentences"])

    def test_p_value(self):
        self.assertEqual(self.run_on(many([1, 2, 3, 4, 5]))["test"]["p"], 2 / 32)
        d = [1, 2, -3, 4, 5, -1, 2, 2, 6, 0]
        sums = [abs(sum(s * x for s, x in zip(signs, d))) for signs in itertools.product((1, -1), repeat=10)]
        self.close(self.run_on(many(d))["test"]["p"], sum(s >= sum(d) for s in sums) / 1024)

    def test_no_p_value_and_no_reading_for_validation(self):
        rows = [{**x, "set": "validation"} for x in many([3, 4, 5, 3] * 5)]
        r = self.run_on(rows, "validation")
        self.assertIsNone(r["test"])
        self.assertIsNone(r["checks"]["leave_one_out"]["readings"])
        text = Q.report(r)
        for word in ("p =", "p below", "eading beside", "supports", "What the result says", *Q.READS.values()):
            self.assertNotIn(word, text)
        self.assertIn("Spread, and what it means for the test set", text)
        self.refused(lambda: Q.p_value([1, 2, 3], "validation"), "for the test set only")
        self.refused(lambda: Q.reading([1, 2], "validation"), "for the test set only")
        self.assertIsNone(self.run_on(many([3, 4, 5]))["spread"])

    def test_each_review_left_out(self):
        r = self.run_on(many([12] + [0] * 9))  # one review carries the whole difference
        x = r["checks"]["leave_one_out"]
        self.assertEqual((x["lowest"], x["lowest_without"], x["readings"]["1"]), (0, "1", "level"))
        self.close(x["highest"], 1 / 9)
        self.assertEqual(len(x["each"]), 10)

    def test_reviews_that_were_public_before(self):
        r = self.run_on(many([12, 0, 0, 0]), known=["1"])
        self.assertEqual((r["checks"]["without_reviews_public_before"]["difference"], r["checks"]["without_reviews_public_before"]["reviews"]), (0, 3))
        self.close(r["quality"]["beside"]["difference"], 0.25)
        self.assertIn("No review is on the list", Q.report(self.run_on(many([1, 2, 3]), known=[])))
        self.refused(lambda: self.run_on(many([1, 2, 3]), known=["77"]), "not in the table: 77")

    def test_the_two_people(self):
        path = f"{self.dir}/people.csv"
        with open(path, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["review_pmid", "arm", "run", "person", *F])
            for p in (1, 2):
                for arm, one, two in (("stirl4", 4, 5), ("plain", 3, 2)):
                    w.writerow([p, arm, 1, "first", *[one] * 12])
                    w.writerow([p, arm, 1, "second", *[two] * 12])
        x = self.run_on(many([12, 0, 3]), people=path)["people"]  # the AI gives stirl4 4 and 3, and plain 3 and 3
        self.assertEqual((x["protocols"], x["person_and_person"]["same"], x["person_and_person"]["within_one_point"]), (4, 0, 1))
        self.close(x["people_minus_ai"], (0.5 + 1.5 - 0.5 - 0.5) / 4)
        self.close(x["people_and_ai"]["same"], 3 / 8)  # by review, arm and person: 1 the first twice, 2 the first of plain
        self.close(x["difference_by_the_people"]["difference"], 2)


class CommandLine(Case):
    def call(self, *words):
        return subprocess.run([sys.executable, "-B", f"{HERE}/analyse_protocols.py", *words, "--draws", "2000"], capture_output=True, text=True)

    def test_validation(self):
        table = write([{**x, "set": "validation"} for x in many([1, -1, 2, 0] * 5)], self.dir)
        out = self.call(table, "--set", "validation", "--out", f"{self.dir}/out")
        self.assertEqual(out.returncode, 0, out.stderr)
        with open(f"{self.dir}/out/results.json") as f:
            r = json.load(f)
        self.assertEqual((r["reviews"], r["test"], r["settings"]["seed"]), (20, None, 20261223))
        self.assertTrue(os.path.getsize(f"{self.dir}/out/results.md") > 4000)

    def test_refusals(self):
        table = write(many([1] * 29), self.dir)
        empty = f"{self.dir}/none.txt"
        open(empty, "w").close()
        for words, says in (((table, "--set", "test"), "needs --known-before"), ((table, "--set", "test", "--known-before", empty), "29 reviews, 30 are planned"),
                            ((table, "--set", "validation"), "no line of the set 'validation'"), ((table, "--set", "validation", "--people", empty), "belong to the test set"), ((table, "--set", "training"), "invalid choice")):
            out = self.call(*words, "--out", f"{self.dir}/out")
            self.assertNotEqual(out.returncode, 0)
            self.assertIn(says, out.stderr)
            self.assertFalse(os.path.exists(f"{self.dir}/out"))
        out = self.call(table, "--set", "test", "--known-before", empty, "--planned", "29", "--out", f"{self.dir}/out")
        self.assertEqual(out.returncode, 0, out.stderr)


# ------------------------------------------------------------------------------------------------ the builder of the table

INCLUDED = [str(n) for n in range(101, 111)]  # ten included reports; the own search finds the first eight
SEARCH = "asthma[tiab] AND steroid*[tiab]"


class Study:
    """A made-up study on the disk: runs, their records and scores, and the ratings."""
    LABELS = {("stirl4", 1): "full_r1", ("stirl4", 2): "full_r2", ("plain", 1): "plain_r1", ("plain", 2): "plain_r2"}

    def __init__(self, root, pmids=("11", "22"), wanted="validation"):
        self.root, self.pmids, self.wanted, self.key, self.stops, self.ratings = root, pmids, wanted, {}, [], {"beside": {}, "alone": {}}
        self.save("release.json", {"batches": [{"batch": 1, "use": wanted, "reviews": [{"pmid": p} for p in pmids]}]})
        self.text("sets.csv", "set,pmid\n" + "".join(f"{wanted},{p}\n" for p in pmids))
        for p in pmids:
            self.save(f"runs/{p}/executed_pubmed.json", {"label": "reproducible", "reported_count": 1000})
            self.save(f"runs/{p}/scores.json", {"n_included_indexed": 10, "size_benchmark": 1000, "cap": "2020/01/31", "arms": {"executed": {
                "string": "own", "n_retrieved": 900, "recall_n": 8, "missed": INCLUDED[8:], "label": "reproducible"}}})
            for arm, run in self.LABELS:
                self.run(p, arm, run)

    def text(self, path, text):
        path = f"{self.root}/{path}"
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)
        return hashlib.sha256(text.encode()).hexdigest()

    def save(self, path, x):
        return self.text(path, json.dumps(x))

    def edit(self, path, change):
        with open(f"{self.root}/{path}") as f:
            x = json.load(f)
        change(x)
        self.save(path, x)

    def run(self, p, arm, run, found=7, records=1200, protocol=True, search=SEARCH, **record):
        """One run with its record, its logs, its score and, with a protocol, its ratings."""
        label = self.LABELS[arm, run]
        home, name = f"runs/{p}/{label}", f"{p}{arm}{run}"
        team = 5 if arm == "stirl4" else 3
        files = {"transcript.jsonl": "".join(json.dumps({"role": r, "text": "x"}) + "\n" for r in ["harness"] + ["assistant", "researcher"] * team + ["assistant", "harness"]),
                 "final_plan.txt": f"Here it is.\n```\n{search}\n```\n" if search else "I have no search.\n"}
        if protocol:
            files["protocol.md"] = f"Protocol {name}\n"
        for x in ("protocol.md", "final_plan.txt"):
            if os.path.exists(f"{self.root}/{home}/{x}"):
                os.remove(f"{self.root}/{home}/{x}")
        shas = {n: self.text(f"{home}/{n}", t) for n, t in files.items()}
        self.text(f"{home}/pubmed_calls.jsonl", "{}\n" * 6)
        self.text(f"{home}/researcher_events.jsonl", json.dumps({"events": [{"type": "result", "session_id": "a", "modelUsage": {"m": {"outputTokens": 40}}}]}) + "\n")
        self.text(f"{home}/main_events.jsonl", "".join(json.dumps({"events": [{"type": "result", "session_id": "b", "modelUsage": {"m": {"outputTokens": n}}}]}) + "\n" for n in (100, 160)))
        self.save(f"{home}/leak_registered.json", {"hits_to_read": 0, "registration_number_hits": 0})
        self.save(f"{home}/manifest.json", {"failed": False, "failure_state": None, "flags": [], "stopped": T.DONE[arm][0], "started": "2026-01-01T10:00:00Z", "ended": "2026-01-01T10:30:00Z", "model": "m",
                                            "scripts_sha256": {"run_ordinary.py": "abcdefgh"}, "protocol": {"written": protocol}, "files": [{"path": n, "sha256": s} for n, s in shas.items()], **record})
        failed = bool(record.get("failed"))
        got = INCLUDED[:found]
        if search:
            self.edit(f"runs/{p}/scores.json", lambda x: x["arms"].update({label: {"string": search, "n_retrieved": records, "recall_n": found, "missed": INCLUDED[found:], "relative_recall_n": min(found, 8), "relative_ref_n": 8}}))
            self.save(f"{home}/score_baseline.json", {"string": search, "failed": failed, "records": records, "found": got, "included": 10, "ref": INCLUDED[:8], "benchmark": 1000, "outside": None, "date_parts": [],
                                                      "string_no_dates": search, "records_no_dates": records, "found_no_dates": got, "pubmed_errors": None})
        else:
            self.edit(f"runs/{p}/scores.json", lambda x: x["arms"].pop(label, None))
            if os.path.exists(f"{self.root}/{home}/score_baseline.json"):
                os.remove(f"{self.root}/{home}/score_baseline.json")
        self.key.pop(name, None)
        for x in ("beside/ai", "alone/ai", "fit"):
            if os.path.exists(f"{self.root}/rating/{x}/{name}.json"):
                os.remove(f"{self.root}/rating/{x}/{name}.json")
        if protocol:
            self.key[name] = {"pmid": p, "arm": arm, "run": run, "sha256": shas["protocol.md"]}
            for mode, n in (("beside", 4), ("alone", 3)):
                self.rate(mode, name, [n] * 12)
            notes = int(arm == "stirl4")  # the third invented fact of stirl4 stands in its section on what planning found
            fact = lambda i: {"verdict": "against" if i == 1 else "not held", "sentence": f"Sentence {i} of {name}.", "part": f"Part {i}.", "says": f"The record lacks {i}.", "in_the_notes": i == 3 and bool(notes)}
            self.save(f"rating/fit/{name}.json", {"source": {"sha256": shas["protocol.md"]}, "form": {"sha256": T.digest(FORM)},
                                                  "fit": {"settled": {"contradictions": [{"says": "Both cannot hold.", "passages": [f"One of {name}.", f"Two of {name}."]}]}},
                                                  "facts": {"settled": [fact(1), {"verdict": "held", "sentence": "A held one."}, fact(2), fact(3)], "read": {"sentences_in_the_notes": 4 * notes}},
                                                  "counts": {"answers": dict.fromkeys(T.QUESTIONS, "yes"), "contradictions": 1, "open_points": 2, "invented_facts": 3, "facts_looked_up": 9, "invented_in_the_notes": notes}})

    def rate(self, mode, name, settled, one=None, two=None):
        entries = lambda x: [{"id": f, "score": s} for f, s in zip(F, x)]
        self.save(f"rating/{mode}/ai/{name}.json", {"mode": mode, "models": ["claude-sonnet-5-5"] * 3, "readers": [{"fields": entries(one or settled)}, {"fields": entries(two or settled)}], "settled": entries(settled)})
        k, home = self.key[name], f"{mode}/jobs/{name}/try1"  # what score_set.py keeps of the start that made the rating
        self.save(f"rating/{home}/work/{k['pmid']}/manifest.json", {"source_sha256": k["sha256"]})
        with open(f"{self.root}/rating/{mode}/ai/{name}.json", encoding="utf-8") as f:
            self.save(f"rating/{home}/ai/{k['pmid']}.json", json.load(f))
        self.ratings[mode][name] = {"result": "rated", "from": home}

    def build(self, *more, labels=None):
        self.save("rating/key.json", self.key)
        self.save("rating/set.json", {"test": False, "use": "validation", "reviews": sorted({r["pmid"] for r in T.M.read_csv(f"{self.root}/sets.csv") if r["set"] == "validation"})})
        self.save("rating/ratings.json", self.ratings)
        self.save("rating/cleaning.json", {n: {"sections_removed": ["## 12. What planning found"] if k["arm"] == "stirl4" else []} for n, k in self.key.items()})
        self.text("stops.csv", "review_pmid,arm,run,state,reason\n" + "".join(",".join(map(str, x)) + ",a reason\n" for x in self.stops))
        words = [f"--label={a}:{r}={x}" for (a, r), x in (labels or self.LABELS).items()]
        if os.path.exists(f"{self.root}/table.csv"):
            os.remove(f"{self.root}/table.csv")
        out = subprocess.run([sys.executable, "-B", f"{HERE}/make_protocol_table.py", "--set", self.wanted, "--release", f"{self.root}/release.json", "--sets", f"{self.root}/sets.csv", "--runs", f"{self.root}/runs",
                              "--rating", f"{self.root}/rating", "--stops", f"{self.root}/stops.csv", "--form", FORM, *words, *more, "--out", f"{self.root}/table.csv"], capture_output=True, text=True)
        rows = {}
        if out.returncode == 0:
            with open(f"{self.root}/table.csv", newline="") as f:
                rows = {(r["review_pmid"], r["arm"], r["run"]): r for r in csv.DictReader(f)}
        return out, rows


class Builder(Case):
    def setUp(self):
        super().setUp()
        self.study = Study(self.dir)

    def good(self, *more):
        out, rows = self.study.build(*more)
        self.assertEqual(out.returncode, 0, out.stderr)
        return out, rows

    def bad(self, *words):
        out, _ = self.study.build()
        self.assertNotEqual(out.returncode, 0, out.stdout)
        for w in words:
            self.assertIn(w, out.stderr)
        self.assertFalse(os.path.exists(f"{self.dir}/table.csv"))

    def test_a_complete_set(self):
        self.study.rate("beside", "11plain2", [5] * 6 + [4] * 6, [5] * 12, [4] * 11 + [1])
        out, rows = self.good()
        self.assertEqual(len(rows), 8)
        self.assertIn("Scores read: beside 8, alone 8, fit 8, searches 8", out.stdout)
        x = rows["11", "plain", "2"]
        self.assertEqual({k: x[k] for k in ("beside_mean", "beside_readers_mean", "beside_design", "beside_subgroups", "alone_mean", "fit_scope", "invented_facts", "contradictions", "open_points", "exchanges", "minutes", "pubmed_calls",
                                            "output_tokens", "included_found", "included_n", "ref_found", "ref_n", "records", "size", "weak_yardstick", "no_protocol", "flags")},
                         {"beside_mean": "4.5000", "beside_readers_mean": "4.3750", "beside_design": "5", "beside_subgroups": "4", "alone_mean": "3.0000", "fit_scope": "yes", "invented_facts": "3", "contradictions": "1", "open_points": "2",
                          "exchanges": "3", "minutes": "30.0", "pubmed_calls": "6", "output_tokens": "200", "included_found": "7", "included_n": "10", "ref_found": "7", "ref_n": "8", "records": "1200", "size": "1.2000",
                          "weak_yardstick": "0", "no_protocol": "0", "flags": ""})
        r = Q.analyse(f"{self.dir}/table.csv", "validation", draws=2000)  # the analysis reads what the builder wrote
        self.close(r["quality"]["beside"]["difference"], (4 - 4.25) / 2)
        self.close(r["quality"]["beside_readers"]["difference"], (4 - (4 + 4.375) / 2) / 2)

    def test_what_is_missing_is_named(self):
        os.remove(f"{self.dir}/rating/alone/ai/11plain1.json")
        self.study.ratings["alone"].pop("11plain1")
        os.remove(f"{self.dir}/runs/22/full_r2/manifest.json")
        del self.study.key["22stirl42"]
        self.bad("11, plain, run 1: no rating alone yet", "22, stirl4, run 2: not run")

    def test_a_run_without_a_protocol(self):
        """With a search, which counts although score_baseline.py calls the run failed; and without one."""
        self.study.run("11", "plain", 1, protocol=False, failed=True, failure_state="protocol_missing")
        self.study.run("22", "stirl4", 1, protocol=False, search=None, failed=True, failure_state="stalled_before_step8", stopped="stalled")
        out, rows = self.good()
        x, y = rows["11", "plain", "1"], rows["22", "stirl4", "1"]
        self.assertEqual([x[k] for k in ("no_protocol", "beside_mean", "beside_design", "fit_scope", "open_points", "no_search", "records", "included_found")], ["1", "", "", "", "", "0", "1200", "7"])
        self.assertEqual([y[k] for k in ("no_protocol", "no_search", "records", "included_found", "size", "exchanges")], ["1", "1", "", "0", "", "5"])
        r = Q.analyse(f"{self.dir}/table.csv", "validation", draws=2000)
        self.assertEqual((r["each_review"]["11"]["beside"], r["each_review"]["22"]["beside"]), ([4, 2.5], [2.5, 4]))

    def test_a_protocol_without_a_search(self):
        self.study.run("11", "plain", 1, search=None, failed=True, failure_state="no_string_in_final_plan", flags=["no_string_in_final_plan"])
        x = self.good()[1]["11", "plain", "1"]
        self.assertEqual([x[k] for k in ("no_protocol", "beside_mean", "no_search", "included_found", "records")], ["0", "4.0000", "1", "0", ""])

    def test_a_search_that_was_never_certified_does_not_count(self):
        self.study.run("11", "stirl4", 1, protocol=False, failed=True, failure_state="step8_not_certified", flags=["certified_without_line"])
        x = self.good()[1]["11", "stirl4", "1"]
        self.assertEqual([x[k] for k in ("no_protocol", "no_search", "included_found", "records")], ["1", "1", "0", ""])

    def test_flags(self):
        self.study.run("11", "stirl4", 1, flags=["not_calibrated", "title_words_match"], protocol_certified=True)
        self.study.run("11", "stirl4", 2, flags=["protocol_cap"], protocol_certified=False)
        self.study.run("22", "plain", 2, flags=["exchange_cap"], stopped="exchange cap")
        self.study.run("22", "stirl4", 2, flags=["protocol_stalled"], protocol_certified=False)
        rows = self.good()[1]
        got = {k: (r["flags"], r["other_flags"]) for k, r in rows.items() if r["flags"] or r["other_flags"]}
        self.assertEqual(got, {("11", "stirl4", "1"): ("quiz_failed", "title_words_match"), ("11", "stirl4", "2"): ("after_last_exchange not_certified", ""), ("22", "plain", "2"): ("after_last_exchange", ""),
                               ("22", "stirl4", "2"): ("not_certified", "protocol_stalled")})

    def test_technical_stops_and_runs_that_are_not_valid(self):
        self.study.run("11", "stirl4", 1, failed=True, failure_state="agent_error", stopped="RuntimeError")
        self.study.run("11", "plain", 1, failed=True, flags=["names_stirl4"])
        self.study.run("22", "plain", 1, models_unexpected=["another-model"], flags=["unexpected_model"])
        self.study.run("22", "stirl4", 1, failed=True, failure_state="identifier_leak", identifier_check={"hits": [{"what": "DOI"}]})
        self.study.run("22", "stirl4", 2, stopped="in progress: protocol")
        self.bad("11, stirl4, run 1: technical stop (agent_error)", "11, plain, run 1: invalid (names_stirl4)", "22, plain, run 1: invalid (another-model, unexpected_model)", "22, stirl4, run 1: invalid (identifier_check, identifier_leak)",
                 "22, stirl4, run 2: technical stop (not finished: in progress: protocol)")

    def test_a_changed_protocol(self):
        self.study.text("runs/11/plain_r1/protocol.md", "Changed\n")
        self.bad("11, plain, run 1: technical stop (protocol.md is not the file that the run record lists)")
        self.study.run("11", "plain", 1)
        self.study.key["11plain1"]["sha256"] = "0"
        self.bad("another protocol was rated than the one in the run folder")

    def test_given_up(self):
        self.study.run("11", "stirl4", 1, protocol=False, search=None, failed=True, failure_state="agent_error")
        self.study.stops = [("11", "stirl4", 1, "repeated")] * 2 + [("11", "stirl4", 1, "given up")]
        self.bad("a run is given up after 3 restarts")
        self.study.stops.append(("11", "stirl4", 1, "repeated"))
        out, rows = self.good()
        self.assertEqual(len(rows), 7)
        self.assertIn("given up, no line", out.stdout)
        self.assertEqual(Q.incomplete(Q.read_table(f"{self.dir}/table.csv", "validation")[0], 2, T.read_stops(f"{self.dir}/stops.csv")), [])
        self.study.stops = [("22", "stirl4", 1, "repeated")] * 3 + [("22", "stirl4", 1, "given up")]
        self.study.run("11", "stirl4", 1)
        self.bad("the list of stops says 'given up', but the run says 'ended'")

    def test_refused_ratings(self):
        os.remove(f"{self.dir}/rating/alone/ai/11plain1.json")
        self.study.ratings["alone"]["11plain1"] = {"result": "refused"}
        self.study.edit("rating/fit/11stirl41.json", lambda x: x.pop("facts"))
        self.bad("11, stirl4, run 1: the part 'facts' of the check of fit is not there yet")
        self.study.stops = [("11", "stirl4", 1, "facts refused")]
        out, rows = self.good()
        self.assertEqual([rows["11", "plain", "1"][k] for k in ("beside_mean", "alone_mean", "alone_design", "alone_readers_mean")], ["4.0000"] + ["refused"] * 3)
        self.assertEqual([rows["11", "stirl4", "1"][k] for k in ("fit_scope", "contradictions", "invented_facts")], ["yes", "1", "refused"])
        r = Q.analyse(f"{self.dir}/table.csv", "validation", draws=2000)
        self.assertEqual((r["quality"]["beside"]["reviews"], r["quality"]["alone"]["reviews"], r["counts"]["invented_facts"]["reviews"], r["counts"]["contradictions"]["reviews"]), (2, 1, 1, 2))
        self.study.ratings["alone"]["11plain1"] = {"result": "to read"}
        self.bad("11, plain, run 1: no rating alone yet (to read)")

    def test_a_part_of_the_check_of_fit_that_has_no_answer(self):
        """score_fit_set.py wrote down that the part was refused twice, or had no valid form twice: no line in the list of stops is needed."""
        self.study.edit("rating/fit/11stirl41.json", lambda x: x.pop("facts"))
        self.study.save("rating/fit_work/ratings.json", {"fit": {}, "facts": {"11stirl41": {"result": "technical"}}})
        self.bad("11, stirl4, run 1: the part 'facts' of the check of fit is not there yet (technical)")
        self.study.save("rating/fit_work/ratings.json", {"fit": {}, "facts": {"11stirl41": {"result": "not valid"}}})
        out, rows = self.good()
        self.assertEqual([rows["11", "stirl4", "1"][k] for k in ("fit_scope", "invented_facts", *(k for k, p in T.DETAILS.items() if p == "facts"))], ["yes"] + ["refused"] * 5)
        self.assertIn("the part 'facts' of the check of fit has no answer (not valid twice)", out.stdout)
        self.study.save("rating/fit_work/set.json", {"test": True})
        self.bad("the check of fit is a test")

    def test_a_rating_that_was_made_of_another_protocol(self):
        """Two files change places by hand: nothing in them names a protocol, so the start that made them is asked."""
        self.study.rate("beside", "11plain1", [2] * 12)
        one, two = (f"{self.study.root}/rating/beside/ai/{n}.json" for n in ("11stirl41", "11plain1"))
        os.replace(one, one + "x"), os.replace(two, one), os.replace(one + "x", two)
        self.bad("beside/ai/11stirl41.json is not the rating that was made of this protocol")

    def test_an_older_table_does_not_stay_under_its_name(self):
        """The start is refused; the older table and the older results are put aside, so that the next command cannot take them for new ones."""
        self.good()
        with open(f"{self.dir}/table.csv") as f:
            old = f.read()
        self.study.text("other/table.csv", old)
        out = subprocess.run([sys.executable, "-B", f"{HERE}/make_protocol_table.py", "--set", "validation", "--release", f"{self.dir}/none.json", "--sets", f"{self.dir}/sets.csv", "--runs", f"{self.dir}/runs", "--rating", f"{self.dir}/rating",
                              "--label", "plain:1=x", "--out", f"{self.dir}/other/table.csv"], capture_output=True, text=True)
        self.assertNotEqual(out.returncode, 0)
        self.assertEqual(os.listdir(f"{self.dir}/other"), ["table.csv.old"])
        for name in ("results.json", "results.md"):
            self.study.text(f"res/{name}", "old")
        out = subprocess.run([sys.executable, "-B", f"{HERE}/analyse_protocols.py", f"{self.dir}/other/table.csv", "--set", "validation", "--out", f"{self.dir}/res"], capture_output=True, text=True)
        self.assertNotEqual(out.returncode, 0)
        self.assertEqual(sorted(os.listdir(f"{self.dir}/res")), ["results.json.old", "results.md.old"])

    def test_the_section_on_what_planning_found(self):
        out, _ = self.good()
        self.assertIn("was looked up in 4 protocols of stirl4 and 0 protocols of plain", out.stdout)
        self.study.edit("rating/fit/11stirl42.json", lambda x: x["facts"]["read"].update(sentences_in_the_notes=0))
        out, _ = self.good()
        self.assertIn("11, stirl4, run 2: the section on what planning found was taken out, but no sentence of it was looked up", out.stdout)
        self.assertIn("was looked up in 3 protocols of stirl4 and 0 protocols of plain", out.stdout)

    def test_the_list_of_stops_and_the_log_of_the_runs(self):
        tries = [{"pmid": p, "label": x, "try": 1} for p in ("11", "22") for x in self.study.LABELS.values()] + [{"pmid": "11", "label": self.study.LABELS["plain", 2], "skipped": "has ended before"}]
        log = lambda x: self.study.text("log.jsonl", "".join(json.dumps(y) + "\n" for y in x))
        path = f"{self.study.root}/log.jsonl"
        log(tries)
        self.good("--log", path)
        log(tries + [{"pmid": "11", "label": self.study.LABELS["plain", 1], "try": 2}])
        out, _ = self.study.build("--log", path)
        self.assertIn("11, plain, run 1: 2 tries in the log, 0 folders in runs_stopped, 0 lines 'repeated' or 'invalid'", out.stderr)
        self.study.stops.append(("11", "plain", 1, "repeated"))
        self.assertIn("compared with the log: 9 tries, 1 of them repeated", self.good("--log", path)[0].stdout)
        self.assertIn("was not compared with the log", self.good()[0].stdout)
        self.study.stops.append(("22", "plain", 2, "invalid"))
        self.assertIn("more lines in the list of stops than in the log: 22, plain, run 2", self.good("--log", path)[0].stdout)
        self.study.stops.pop()
        os.makedirs(f"{self.dir}/runs_stopped/22/{self.study.LABELS['stirl4', 1]}_try1_17")  # a folder that no line of the log and of the list tells of
        out, _ = self.study.build("--log", path)
        self.assertIn("22, stirl4, run 1: 1 tries in the log, 1 folders in runs_stopped, 0 lines", out.stderr)
        # given up, with the last try left in runs, and then with all four in runs_stopped and none in runs
        label = self.study.LABELS["stirl4", 1]
        self.study.run("22", "stirl4", 1, protocol=False, search=None, failed=True, failure_state="agent_error")
        log(tries + [{"pmid": "11", "label": self.study.LABELS["plain", 1], "try": 2}] + [{"pmid": "22", "label": label, "try": n} for n in (2, 3, 4)] + [{"pmid": "22", "label": label, "given_up": True}])
        for n in (2, 3):
            os.makedirs(f"{self.dir}/runs_stopped/22/{label}_try{n}_17")
        self.study.stops += [("22", "stirl4", 1, "repeated")] * 3 + [("22", "stirl4", 1, "given up")]
        self.assertIn("22, stirl4, run 1: given up, no line (agent_error)", self.good("--log", path)[0].stdout)
        os.replace(f"{self.dir}/runs/22/{label}", f"{self.dir}/runs_stopped/22/{label}_try4_17")
        out, rows = self.good("--log", path)
        self.assertEqual((len(rows), "more lines in the list" in out.stdout), (7, False))

    def test_what_the_second_reading_found_right(self):
        """Each protocol has 1 contradiction and 3 invented facts. The second reading finds the second and the third fact right, and the contradictions of plain only.
        The third fact of stirl4 stands in its section on what planning found."""
        names = [(n, k["arm"]) for n, k in self.study.key.items()]
        lines = [(n, "contradiction", 1, "yes" if arm == "plain" else "No") for n, arm in names] + [(n, "invented fact", i, "yes" if i > 1 else "no") for n, _ in names for i in (1, 2, 3)]
        def sheet(x, words="", model="claude-opus-5-5"):
            says = lambda n, kind, i: f"Both cannot hold.{words},One of {n}.,Two of {n}." if kind == "contradiction" else f"The record lacks {i}.,Sentence {i} of {n}.,Part {i}."
            self.study.text("read.csv", "entry,name,kind,says,passage_1,passage_2,right,model\n" + "".join(f"{n} {kind} {i},{n},{kind},{says(n, kind, i)},{said},{'' if said == 'refused' else model}\n" for n, kind, i, said in x))
        self.study.save("rating/fit_second/set.json", {"test": False, "form_sha256": T.digest(FORM)})
        path = f"{self.dir}/read.csv"
        self.assertIn("have had no second reading", self.good()[0].stdout)
        r = Q.analyse(f"{self.dir}/table.csv", "validation", draws=2000)
        self.assertEqual((r["counts_in_detail"]["contradictions_right"], r["counts_in_detail"]["facts_looked_up"]["mean_stirl4"], r["counts_in_detail"]["invented_in_notes"]["mean_stirl4"], r["counts_in_detail"]["invented_in_notes"]["mean_plain"]), (None, 9, 1, 0))
        self.assertEqual((r["invented_in_rated_text"]["invented_facts_right"], r["invented_in_rated_text"]["invented_facts"]["difference"]), (None, -1))
        self.assertIn("Invented facts without the section on what planning found per protocol", Q.report(r))
        self.assertIn("have had no second reading", Q.report(r))
        sheet(lines)
        rows = self.good("--read-counts", path)[1]
        self.assertEqual({(k[1], r["contradictions_right"], r["invented_facts_right"], r["invented_in_notes_right"]) for k, r in rows.items()}, {("stirl4", "0", "2", "1"), ("plain", "1", "2", "0")})
        r = Q.analyse(f"{self.dir}/table.csv", "validation", draws=2000)
        self.assertEqual((r["counts"]["contradictions"]["difference"], r["counts_in_detail"]["contradictions_right"]["difference"]), (0, -1))
        self.assertEqual((r["counts_in_detail"]["invented_facts_right"]["difference"], r["invented_in_rated_text"]["invented_facts_right"]["difference"], r["invented_in_rated_text"]["invented_facts"]["mean_stirl4"]), (0, -1, 2))
        for x in ("The same invented facts without the section on what planning found per protocol", "Invented facts without the section on what planning found, first reading alone, per protocol", "Both readings are by AI models"):
            self.assertIn(x, Q.report(r))
        self.assertIn("Contradictions that both readings count per protocol", Q.report(r))
        self.assertNotIn("no second reading", Q.report(r))
        self.assertLess(Q.report(r).index("Contradictions that both readings count"), Q.report(r).index("Contradictions, first reading alone, per protocol"))
        self.assertIn("Open points of method per protocol", Q.report(r))
        for wrong, words in ((lines[:-1] + [(*lines[-1][:3], "")], "'yes', 'no' or 'refused' is needed"), (lines[1:], "1 contradictions are counted, but the list of the second reading has 0")):
            sheet(wrong)
            out, _ = self.study.build("--read-counts", path)
            self.assertNotEqual(out.returncode, 0)
            self.assertIn(words, out.stderr)
        for more, words in (({"words": " Not so."}, "not an entry of the first reading with the same words"), ({"model": "claude-sonnet-5-5"}, "from claude-opus-5-5")):
            sheet(lines, **more)
            self.assertIn(words, self.study.build("--read-counts", path)[0].stderr)
        sheet(lines + lines[:1])
        self.assertIn("it is there twice", self.study.build("--read-counts", path)[0].stderr)
        name, arm = names[0]
        sheet([(n, kind, i, "refused" if (n, kind) == (name, "contradiction") else said) for n, kind, i, said in lines])
        out, rows = self.good("--read-counts", path)
        pmid = self.study.key[name]["pmid"]
        self.assertEqual({(k[0], r["contradictions_right"]) for k, r in rows.items() if r["contradictions_right"] not in ("0", "1")}, {(pmid, "refused")})
        self.assertIn("the second reading of the contradictions has no answer", out.stdout)
        r = Q.analyse(f"{self.dir}/table.csv", "validation", draws=2000)
        self.assertEqual((r["counts_in_detail"]["contradictions_right"]["reviews"], r["counts"]["contradictions"]["reviews"], r["refused_checks_of_fit"]["contradictions_right"]), (len({k["pmid"] for k in self.study.key.values()}) - 1, len({k["pmid"] for k in self.study.key.values()}), [pmid]))
        self.assertIn(f"Contradictions that both readings count: {pmid}", Q.report(r))
        sheet([(n, kind, i, "refused" if (n, kind) == (name, "invented fact") else said) for n, kind, i, said in lines])
        rows = self.good("--read-counts", path)[1]
        self.assertEqual([(r["invented_facts"], r["invented_facts_right"], r["invented_in_notes_right"]) for r in rows.values() if r["name"] == name], [("3", "refused", "refused")])
        self.assertEqual(Q.analyse(f"{self.dir}/table.csv", "validation", draws=2000)["invented_in_rated_text"]["invented_facts_right"]["reviews"], len({k["pmid"] for k in self.study.key.values()}) - 1)
        sheet(lines)
        for about in ({"test": True, "form_sha256": T.digest(FORM)}, {"test": False, "form_sha256": "0"}):
            self.study.save("rating/fit_second/set.json", about)
            self.assertIn("does not say that this is the real second reading", self.study.build("--read-counts", path)[0].stderr)

    def test_a_script_that_was_repaired(self):
        """One run of plain was made with another version of the script of the ordinary request, one of stirl4 with another run_full.py."""
        both = {"run_ordinary.py": "abcdefgh", "run_full.py": {"sha256": "1111111aa"}}
        for p, arm, run in itertools.product(("11", "22"), T.ARMS, (1, 2)):
            mine = {**both, **({"run_ordinary.py": "beef123aa"} if (p, arm, run) == ("22", "plain", 2) else {}), **({"run_full.py": {"sha256": "2222222bb"}} if (p, arm, run) == ("11", "stirl4", 2) else {})}
            self.study.run(p, arm, run, scripts_sha256=mine)
        self.bad("run_full.py has more than one version in the runs: 1111111 (7 runs), 2222222 (1 runs)", "run_ordinary.py has more than one version")
        out, _ = self.study.build("--repair", "beef123=a wrong file name")
        self.assertIn("run_full.py has more than one version", out.stderr)
        self.assertNotIn("run_ordinary.py has more than one version", out.stderr)
        repairs = ("--repair", "beef123=a wrong file name", "--repair", "2222222=a longer waiting time")
        out, rows = self.good(*repairs)
        self.assertIn("run_full.py: 1 of 8 runs with the repaired version 2222222: a longer waiting time", out.stdout)
        self.assertEqual({k for k, r in rows.items() if "repaired_script" in r["other_flags"]}, {("22", "plain", "2"), ("11", "stirl4", "2")})
        self.assertEqual(len({r["version"] for r in rows.values() if r["arm"] == "plain"}), 1)
        r = Q.analyse(f"{self.dir}/table.csv", "validation", draws=2000)
        self.assertIn("Made with a script that was repaired during the runs", Q.report(r))
        out, _ = self.study.build(*repairs, "--repair", "9999999=nothing")
        self.assertIn("--repair names a version that no run was made with", out.stderr)

    def test_passages_of_the_registered_text(self):
        self.study.save("runs/11/plain_r1/leak_registered.json", {"hits_to_read": 2, "registration_number_hits": 0})
        self.bad("11, plain, run 1: 2 passages found by leak_registered.py must be read")
        self.study.stops = [("11", "plain", 1, "hits read")]
        self.good()
        self.study.stops.append(("22", "plain", 1, "hits read"))
        self.bad("lines that fit no run: 22, plain, run 1: hits read")

    def test_date_lines(self):
        """The figures without date lines are used; a date without a second score stops the program."""
        dated = SEARCH + " AND 2010:2020[dp]"
        self.study.run("11", "plain", 1, search=dated)
        self.study.edit("runs/11/plain_r1/score_baseline.json", lambda x: x.update(date_parts=["2010:2020[dp]"], string_no_dates=SEARCH, records_no_dates=1500, found_no_dates=INCLUDED[:9]))
        x = self.good()[1]["11", "plain", "1"]
        self.assertEqual((x["records"], x["included_found"], x["ref_found"], x["size"]), ("1500", "9", "8", "1.5000"))
        os.remove(f"{self.dir}/runs/11/plain_r1/score_baseline.json")
        self.bad("A date is left in these searches", "11, plain, run 1")

    def test_a_search_that_pubmed_refuses(self):
        os.remove(f"{self.dir}/runs/11/plain_r1/score_baseline.json")
        self.study.edit("runs/11/scores.json", lambda x: x["arms"].update(plain_r1={"string": SEARCH, "error": "refused"}))
        self.bad("11, plain, run 1: the search is not scored yet")
        self.study.stops = [("11", "plain", 1, "no search")]
        x = self.good()[1]["11", "plain", "1"]
        self.assertEqual((x["no_search"], x["included_found"], x["beside_mean"]), ("1", "0", "4.0000"))

    def test_the_rule_on_the_yardstick(self):
        facts = lambda bench, rerun, ref, n=10, reproduced=True, marked=0: {"own": {"n_retrieved": rerun}, "benchmark": bench, "reproduced": reproduced, "benchmark_outside": marked, "included_n": n, "ref_n": ref}
        for f, reported, why in ((facts(500, 500, 6), None, ""), (facts(499, 499, 6), None, "under 500 records"), (facts(1000, 1000, 5), None, "finds under 60%"), (facts(1000, 2000, 6), 1000, ""),
                                 (facts(1000, 2001, 6), 1000, "reported and re-run differ more than twofold"), (facts(2001, 1000, 6), 2001, "reported and re-run differ more than twofold"),
                                 (facts(300, 700, 0, reproduced=False), 300, "outside the gate; under 500 records; reported and re-run differ more than twofold"), (facts(1000, 1000, 9, marked=1), 1000, "marked as unsound at extraction")):
            x = T.yardstick(f, reported)
            self.assertEqual((x["yardstick_why"], x["weak_yardstick"]), (why, int(bool(why))))

    def test_the_questions_are_those_of_the_form(self):
        with open(FORM, encoding="utf-8") as f:
            form = json.load(f)
        self.assertEqual([q["id"] for q in form["questions"]], T.QUESTIONS)
        self.assertEqual({k: v for k, v in form["answers"].items()}, {k: None if v is None else float(v) for k, v in Q.POINTS.items()})
        self.assertEqual(list(Q.QUESTION_NAMES), T.QUESTIONS)

    def test_labels_and_key(self):
        self.study.key["other"] = {"pmid": "99", "arm": "plain", "run": 1, "sha256": "0"}
        self.bad("key.json names reviews that are not in this set: 99")
        del self.study.key["other"]
        out, _ = self.study.build(labels={k: v for k, v in Study.LABELS.items() if k != ("plain", 2)})
        self.assertIn("No label for plain:2", out.stderr)
        for items in (["plain:3=x"], ["own:1=x"], ["plain:1=x", "plain:1=y"], ["plain:1=x", "plain:2=x"]):
            self.refused(lambda: T.labels_of(items))

    def test_a_review_that_is_not_released(self):
        self.study.text("sets.csv", "set,pmid\nvalidation,11\nvalidation,22\nvalidation,33\n")
        self.bad("no file of a review was opened", "Not released: 33")


# ------------------------------------------------------------------------------------------------ coverage of the interval

def studies(kind, sd, n, number, rng):
    """Differences of made-up studies, reviews x studies, with a true mean of zero. normal: a bell curve. steps: the same in steps of 1/24 of a point,
    as two runs of 12 whole scores in each arm give them. skewed: a few reviews lie far out on one side."""
    if kind == "skewed":
        return sd * (rng.gamma(2, 1, (n, number)) - 2) / math.sqrt(2)
    x = rng.normal(0, sd, (n, number))
    return np.round(x * 24) / 24 if kind == "steps" else x


def coverage(path, number, part=2000, draws=10_000):
    out = {"studies": number, "draws_per_study": draws, "coverage": [], "readings": []}
    rng = np.random.default_rng([A.SEED, 7])
    for n in (20, 30):
        for sd in (0.3, 0.4):
            for kind in ("normal", "steps", "skewed"):
                held, below, above, held_t, width = 0, 0, 0, 0, 0.0
                for i in range(number // part):
                    x = studies(kind, sd, n, part, rng)
                    low, high = A.interval(x, None, A.SEED + i, draws)
                    A.draw_counts.cache_clear()
                    half = A.t.ppf(.975, n - 1) * x.std(axis=0, ddof=1) / math.sqrt(n)
                    held += int(np.sum((low <= 0) & (high >= 0)))
                    below, above, width = below + int(np.sum(high < 0)), above + int(np.sum(low > 0)), width + float(np.sum(high - low)) / 2
                    held_t += int(np.sum(np.abs(x.mean(axis=0)) <= half))
                k = number // part * part
                out["coverage"].append({"reviews": n, "sd": sd, "kind": kind, "studies": k, "holds_the_true_value": held / k, "interval_too_low": below / k, "interval_too_high": above / k, "t_interval_holds_it": held_t / k, "mean_half_width": width / k})
                print(json.dumps(out["coverage"][-1]), flush=True)
    for n in (20, 30):
        for sd in (0.3, 0.4):
            for true in (0, 0.1, 0.2, 0.3):
                said = dict.fromkeys(Q.READS, 0)
                for i in range(max(1, number // part // 2)):
                    low, high = A.interval(studies("steps", sd, n, part, rng) + true, None, A.SEED + i, draws)
                    A.draw_counts.cache_clear()
                    for ci in zip(low, high):
                        said[Q.reading(ci, "test")] += 1
                k = sum(said.values())
                out["readings"].append({"reviews": n, "sd": sd, "true_difference": true, "studies": k, **{r: v / k for r, v in said.items()}})
                print(json.dumps(out["readings"][-1]), flush=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
        f.write("\n")


class Coverage(unittest.TestCase):
    def test_quickly(self):
        """2,000 studies of 20 reviews with a standard deviation of 0.4. The long simulation is --coverage."""
        low, high = A.interval(studies("steps", 0.4, 20, 2000, np.random.default_rng(1)), None, 1, 5000)
        self.assertTrue(0.92 < np.mean((low <= 0) & (high >= 0)) < 0.965)


if __name__ == "__main__":
    if "--coverage" in sys.argv:
        ap = argparse.ArgumentParser()
        ap.add_argument("--coverage", required=True)
        ap.add_argument("--studies", type=int, default=20000)
        a = ap.parse_args()
        coverage(a.coverage, a.studies)
    else:
        unittest.main()
