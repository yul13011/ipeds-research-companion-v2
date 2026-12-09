"""Part A, P4 (owner decisions 9.6 and 9.7, 2026-12-02): the subjects list (dictionary/subjects.csv) and change C, the
look-around on an empty field of study. Direct requests only: no API call, no shared log."""
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import config
from build import build_dictionary as bd
from path import answer, request as rq, shortlist
from path.log import Log

DB = config.LOCAL_DB.as_posix()
YALE = 130794


def req(op, **parts):
    r = rq.empty(op)
    r.update(parts)
    return r


def awards(code, level="5"):
    return [dict(id="C_A.CTOTALT", row=[dict(column="CIPCODE", code=code), dict(column="AWLEVEL", code=level),
                                         dict(column="MAJORNUM", code="1")])]


class Overlap(unittest.TestCase):
    def test_the_build_refuses_overlapping_codes(self):
        db = sqlite3.connect(":memory:")
        db.execute('CREATE TABLE dict_subjects (subject, words, "table", codes, years, status, note)')
        db.execute('CREATE TABLE dict_category_codes ("table", "column", code, level)')
        db.executemany("INSERT INTO dict_category_codes VALUES ('C_A', 'CIPCODE', ?, ?)", [("11", "family"), ("11.01", "series")])
        db.execute("INSERT INTO dict_subjects VALUES ('Bad', '', 'C_A', '11; 11.01', '', 'approved', '')")
        db.execute("INSERT INTO dict_subjects VALUES ('Unknown', '', 'C_A', '99.99', '', 'approved', '')")
        problems = bd.subject_problems(db)
        self.assertTrue(any("11.01 inside 11" in p for p in problems))
        self.assertTrue(any("99.99" in p for p in problems))


@unittest.skipUnless(config.LOCAL_DB.exists(), "local database not built")
class OnTheData(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.TemporaryDirectory()
        cls.log = Log(cls.dir.name)
        cls.db = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
        cls.year = cls.db.execute("SELECT MAX(year) FROM directory").fetchone()[0]

    @classmethod
    def tearDownClass(cls):
        cls.db.close()
        cls.dir.cleanup()

    def sql(self, codes, unitid=YALE, level="5"):
        return self.db.execute(f"SELECT SUM(CTOTALT) FROM C_A WHERE year = ? AND UNITID = ? AND AWLEVEL = ? AND MAJORNUM = 1 "
                               f"AND CIPCODE IN ({','.join('?' * len(codes))})", (self.year, unitid, level, *codes)).fetchone()[0]

    def run_(self, r, state=None):
        return answer.run_direct(r, {} if state is None else state, self.log, DB, "test")

    def test_computer_science_adds_its_two_codes(self):
        page = self.run_(req("schools", measures=awards("S:Computer science"), schools=[dict(name="Yale", id=YALE)]))
        self.assertEqual(page["kind"], "answer")
        self.assertEqual(page["table"]["rows"][0][1], f'{self.sql(["11.01", "11.07"]):,}')
        self.assertIn("11.01 + 11.07", page["interpreted"])

    def test_an_empty_series_looks_around_its_family(self):
        if self.sql(["11.07"]):
            self.skipTest("Yale reports under 11.07 in this release")
        state = {}
        page = self.run_(req("schools", measures=awards("11.07"), schools=[dict(name="Yale", id=YALE)]), state)
        general = self.sql(["11.01"])
        self.assertIn(f"{general:,.0f} under Computer and Information Sciences, General (CIP 11.01)", page["message"])
        self.assertLessEqual(len(page["offers"]), 3)
        label = "Show Computer and Information Sciences, General (CIP 11.01)"
        self.assertIn(label, page["offers"])
        page = answer.take_offer(page["offers"].index(label), state, self.log, DB)
        self.assertEqual(page["table"]["rows"][0][1], f"{general:,}")      # the offer runs that row

    def test_the_latest_earlier_year_is_offered_and_runs(self):
        gone = self.db.execute("SELECT UNITID FROM C_A WHERE CIPCODE = '11.07' AND AWLEVEL = 5 AND MAJORNUM = 1 AND year = ? "
                               "AND CTOTALT > 0 AND UNITID NOT IN (SELECT UNITID FROM C_A WHERE CIPCODE = '11.07' AND year = ?) "
                               "LIMIT 1", (self.year - 1, self.year)).fetchone()[0]   # CS last year, none this year
        state = {}
        page = self.run_(req("schools", measures=awards("11.07"), schools=[dict(name="x", id=gone)]), state)
        self.assertIn(f"Show {self.year - 2}-{(self.year - 1) % 100:02d}", page["offers"])   # awards of July to June
        label = next(o for o in page["offers"] if o.startswith("Show 20"))
        page = answer.take_offer(page["offers"].index(label), state, self.log, DB)
        self.assertEqual(page["kind"], "answer")
        self.assertNotEqual(page["table"]["rows"][0][1], "no value")          # that year's figure

    def test_a_strong_subject_keeps_the_award_level_on_the_shortlist(self):
        # rows are judged within each column: the subject's high score must not push out "bachelor's" (AWLEVEL 5)
        s = shortlist.shortlist("number of computer science bachelor's degrees in the past 10 years", DB)
        rows = {(r["column"], r["code"]) for r in s["rows"] if r["table"] == "C_A"}
        self.assertLessEqual({("CIPCODE", "S:Computer science"), ("AWLEVEL", "5")}, rows)

    def test_a_subject_is_listed_before_its_series_with_its_codes(self):
        s = shortlist.shortlist("how many computer science bachelor's degrees did Yale award?", DB)
        cip = [r for r in s["rows"] if r["table"] == "C_A" and r["column"] == "CIPCODE"]
        self.assertEqual(cip[0]["code"], "S:Computer science")
        self.assertEqual(cip[0]["label"], "Computer science (CIP 11.01 + 11.07)")
        self.assertNotIn("Computer Science (CIP 11.07)", [r["label"] for r in cip])   # one name: the subject only, unless
                                                                                       # the code is named (owner order 2026-12-09)

    def test_nothing_found_makes_no_offer(self):
        none = self.db.execute("SELECT UNITID FROM C_A GROUP BY UNITID HAVING SUM(CIPCODE LIKE '11%') = 0 AND "
                               "MAX(year) = ? LIMIT 1", (self.year,)).fetchone()[0]   # never any computing award
        page = self.run_(req("schools", measures=awards("11.07"), schools=[dict(name="x", id=none)]))
        self.assertIn("reports no figures", page["message"])
        self.assertFalse([o for o in page.get("offers") or [] if o.startswith("Show")])


if __name__ == "__main__":
    unittest.main()
