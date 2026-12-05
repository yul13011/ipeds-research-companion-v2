"""Part A, P1 (owner decisions 2026-12-02): the request says how schools and years are shown.

    schools_shown  each school, the total, or the mean per school (rates stay pooled from summed counts)
    years_shown    one year, each year, the sum or the yearly average over the years, or the change

Saved replies only: no API call, no shared log. Every expected figure comes from its own SQL query."""
import json
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import config
from path import answer, request as rq
from path.log import Log

DB = config.LOCAL_DB.as_posix()
YALE, HARVARD, PRINCETON = 130794, 166027, 186131
THREE = (YALE, HARVARD, PRINCETON)
IVY = "Ivy League"
Y5 = (2020, 2021, 2022, 2023, 2024)


def req(op, measure="DRVC.BASDEG", **parts):
    r = rq.empty(op)
    r["measures"] = [dict(id=measure, row=[])]
    r.update(parts)
    return r


def last(n):
    return dict(rq.no_year(), span="the last N years", last=n)


def number(cell):
    return float(str(cell).replace(",", "").replace("$", "").replace("%", ""))


@unittest.skipUnless(config.LOCAL_DB.exists(), "local database not built")
class Shown(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.TemporaryDirectory()
        cls.log = Log(cls.dir.name)
        cls.db = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)

    @classmethod
    def tearDownClass(cls):
        cls.db.close()
        cls.dir.cleanup()

    def ask(self, request, question="a question"):
        """The request run as the model would hand it over, past the shortlist check (run_direct, as for an offer)."""
        return answer.run_direct(request, {}, self.log, None, question)

    def v(self, sql, *args):
        return self.db.execute(sql, args).fetchone()[0]

    def ivy_sum(self, years, column="BASDEG", table="DRVC"):
        return self.v(f"SELECT SUM(t.{column}) FROM {table} t JOIN group_membership g ON g.unitid = t.UNITID AND g.year = t.year "
                      f"AND g.group_name = ? WHERE t.year IN ({','.join('?' * len(years))})", IVY, *years)

    def cells(self, page):
        return [c for r in page["table"]["rows"] for c in r]

    # ---- schools_shown, one year
    def test_one_year_each_school_of_a_group(self):
        page = self.ask(req("group", groups=[IVY], schools_shown="each"))
        self.assertEqual(page["kind"], "answer")
        names = {r[0] for r in page["table"]["rows"]}
        self.assertEqual(len(page["table"]["rows"]), 8)
        self.assertIn("Yale University", names)
        self.assertIn("Each school in", json.dumps(page))

    def test_one_year_each_school_of_a_group_under_the_schools_operation(self):
        # Step 5.3 measurement: "Compare Ivy League admission rates" came back as operation schools with the group and
        # schools_shown each; it declined ("which school?") instead of showing each school of the group
        page = self.ask(req("schools", groups=[IVY], schools_shown="each"))
        self.assertEqual(page["kind"], "answer")
        self.assertEqual(len(page["table"]["rows"]), 8)
        self.assertIn("Each school in", json.dumps(page))

    def test_one_year_total_and_mean_per_school(self):
        total = self.ask(req("group", groups=[IVY], schools_shown="total"))
        expected = self.ivy_sum([2024])
        self.assertEqual(number(total["table"]["rows"][0][1]), expected)
        mean = self.ask(req("group", groups=[IVY], schools_shown="average"))
        n = self.v("SELECT COUNT(t.BASDEG) FROM DRVC t JOIN group_membership g ON g.unitid = t.UNITID AND g.year = t.year "
                   "AND g.group_name = ? WHERE t.year = 2024", IVY)
        self.assertAlmostEqual(number(mean["table"]["rows"][0][1]), round(expected / n), delta=1)
        self.assertIn("mean per school", json.dumps(mean))

    def test_named_schools_taken_together(self):
        page = self.ask(req("schools", schools=[dict(name=n, id=u) for n, u in zip(("Yale", "Harvard", "Princeton"), THREE)],
                            schools_shown="total"))
        expected = self.v(f"SELECT SUM(BASDEG) FROM DRVC WHERE year = 2024 AND UNITID IN {THREE}")
        self.assertEqual(number(page["table"]["rows"][0][1]), expected)

    def test_a_rate_is_pooled_under_average(self):
        page = self.ask(req("group", measure="rate:Admission rate", groups=[IVY], schools_shown="average"))
        self.assertEqual(page["kind"], "answer")
        self.assertIn("pooled", json.dumps(page))

    # ---- years_shown
    def test_group_total_each_year_then_sum_then_average(self):
        each = self.ask(req("group", groups=[IVY], schools_shown="total", year=last(5), years_shown="each"))
        self.assertEqual([r[0][:7] for r in each["table"]["rows"]], [f"{y}-{(y + 1) % 100:02d}" for y in Y5])
        total = self.ask(req("group", groups=[IVY], schools_shown="total", year=last(5), years_shown="sum"))
        self.assertEqual(len(total["table"]["rows"]), 1)
        self.assertEqual(number(total["table"]["rows"][0][2]), self.ivy_sum(Y5))
        average = self.ask(req("group", groups=[IVY], schools_shown="total", year=last(5), years_shown="average"))
        self.assertAlmostEqual(number(average["table"]["rows"][0][2]), self.ivy_sum(Y5) / 5, delta=1)

    def test_each_school_summed_over_the_years(self):
        page = self.ask(req("schools", schools=[dict(name=n, id=u) for n, u in zip(("Yale", "Harvard", "Princeton"), THREE)],
                            year=last(5), years_shown="sum"))
        row = page["table"]["rows"][0]
        for i, u in enumerate(THREE):
            self.assertEqual(number(row[2 + i]), self.v(f"SELECT SUM(BASDEG) FROM DRVC WHERE UNITID = ? AND year IN {Y5}", u))

    def test_a_rate_is_never_added_up_over_years(self):
        page = self.ask(req("schools", measure="DRVADM.DVADM01", schools=[dict(name="Yale", id=YALE)], year=last(5), years_shown="sum"))
        self.assertIn("not added up", " ".join(map(str, self.cells(page))))

    def test_change_shows_the_difference_and_the_percent_change(self):
        page = self.ask(req("schools", schools=[dict(name="Yale", id=YALE)], year=last(5), years_shown="change"))
        labels = [r[0] for r in page["table"]["rows"]]
        self.assertEqual(len(labels), 3)                                  # first year, last year, the change
        a, b = (self.v("SELECT BASDEG FROM DRVC WHERE UNITID = ? AND year = ?", YALE, y) for y in (2020, 2024))
        self.assertIn(f"({100 * (b / a - 1):+.1f}%)", page["table"]["rows"][-1][-1])
        rate = self.ask(req("schools", measure="DRVADM.DVADM01", schools=[dict(name="Yale", id=YALE)], year=last(5),
                            years_shown="change"))
        self.assertIn("points (", rate["table"]["rows"][-1][-1])         # percents: points and the percent change

    # ---- convention 3 and the limit
    def test_a_small_group_trend_shows_each_school_by_default(self):
        page = self.ask(req("group", measure="DRVGR.GBA6RTT", groups=[IVY], year=last(10)))
        self.assertEqual(page["kind"], "answer")
        heads = page["table"]["columns"]
        self.assertIn("Yale University", heads)
        self.assertEqual(len(page["table"]["rows"]), 10)                  # every year, not the first and last only
        page = self.ask(req("group", measure="DRVGR.GBA6RTT", groups=[IVY], year=last(10), schools_shown="total"))
        self.assertNotIn("Yale University", page["table"]["columns"])    # asked for the total: one figure a year

    def test_a_big_group_school_by_school_over_years_has_no_chart_and_offers_the_total(self):
        """Owner decision 2026-12-02: above 20 schools, the school-by-year table without a chart, the total offered."""
        page = self.ask(req("group", groups=["HBCUs"], year=last(5), schools_shown="each"))
        self.assertEqual(page["kind"], "answer")
        self.assertGreater(len(page["table"]["columns"]), 22)              # Year, Period and each school
        self.assertFalse(page.get("chart"))
        self.assertIn("more than a chart can show", page["interpreted"])
        self.assertTrue(any(o.startswith("The total for") for o in page["offers"]))

    def test_an_unweighted_average_for_a_ratio_with_no_counts(self):
        """Owner decision 2026-12-02: a percent with no counts behind it, averaged over a group: the unweighted mean of
        the schools' percentages, labelled, with the ranking offered."""
        page = self.ask(req("group", measure="DRVF.F2TUFEPC", groups=[IVY], schools_shown="average"))
        self.assertEqual(page["kind"], "answer")
        label = page["table"]["rows"][0][0]
        self.assertRegex(label, r"unweighted average of \d+ schools' percentages")
        values = [v for (v,) in self.db.execute("SELECT t.F2TUFEPC FROM DRVF t JOIN group_membership g ON g.unitid = t.UNITID AND "
                                                "g.year = t.year AND g.group_name = ? WHERE t.year = 2024 AND t.F2TUFEPC IS NOT NULL", (IVY,))]
        self.assertAlmostEqual(number(page["table"]["rows"][0][1]), round(sum(values) / len(values)), delta=1)
        self.assertIn("Each school's figure, ranked", page["offers"])


if __name__ == "__main__":
    unittest.main()


@unittest.skipUnless(config.LOCAL_DB.exists(), "local database not built")
class BugsFoundInTheBaseline(unittest.TestCase):
    """Part A P1 (owner decision 2026-12-02, 9.12): bugs found in the new rows' baseline, each with a test."""
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.TemporaryDirectory()
        cls.log = Log(cls.dir.name)
        cls.db = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)

    @classmethod
    def tearDownClass(cls):
        cls.db.close()
        cls.dir.cleanup()

    def run_request(self, request):
        return answer.run_direct(request, {}, self.log, None, "q")

    def test_f24_a_year_written_in_words_is_not_declined(self):
        r = req("schools", measure="F_F2.F2H03B", schools=[dict(name="Stanford", id=243744)],
                year=dict(rq.no_year(), span="one year", stated="last year"))
        page = self.run_request(r)
        self.assertEqual(page["kind"], "answer")
        latest = self.db.execute("SELECT F2H03B FROM F_F2 WHERE UNITID = 243744 AND year = 2024").fetchone()[0]
        self.assertEqual(number(page["table"]["rows"][0][1]), latest)

    def test_f30_a_system_reporting_through_one_record_is_answered_for_it(self):
        page = self.run_request(req("group", measure="F_F1A.F1D01", groups=["System: University of California"]))
        self.assertEqual(page["kind"], "answer")
        self.assertIn("University of California-System Administration Central Office", json.dumps(page))
        office = self.db.execute("SELECT F1D01 FROM F_F1A WHERE UNITID = 124557 AND year = 2024").fetchone()[0]
        self.assertEqual(number(page["table"]["rows"][0][1]), office)
        self.assertIn("through one record", json.dumps(page))

    def test_f29_the_parent_campus_answers_for_the_system(self):
        page = self.run_request(req("group", measure="F_F3.F3E011", groups=["System: University of Phoenix"]))
        self.assertEqual(page["kind"], "answer")
        self.assertIn("University of Phoenix-Arizona", json.dumps(page))

    def test_an_ordinary_group_is_left_alone(self):
        page = self.run_request(req("group", groups=[IVY]))
        self.assertNotIn("through one record", json.dumps(page))
