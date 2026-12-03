"""Fixes for the regressions found in the question-set guard after P2, and the degrees/graduates convention
(owner decisions 2026-12-02). No API call, no shared log."""
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import config
from path import answer, interpret, request as rq, shortlist
from path.log import Log

DB = config.LOCAL_DB.as_posix()


def ids(question):
    return shortlist.ids(shortlist.shortlist(question, DB))["measure"]


@unittest.skipUnless(config.LOCAL_DB.exists(), "local database not built")
class GuardFixes(unittest.TestCase):
    def test_degrees_are_the_awards_count_and_graduates_the_student_count(self):
        db = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
        syn = dict(db.execute("SELECT \"table\" || '.' || variable, synonyms FROM dict_measures WHERE \"table\" IN ('DRVC', 'C_C')"))
        db.close()
        self.assertIn("bachelor's degrees awarded", syn["DRVC.BASDEG"])
        self.assertIn("bachelor's graduates", syn["DRVC.SBASDEG"])
        self.assertIn("students who earned a bachelor's degree", syn["DRVC.SBASDEG"])
        self.assertNotIn("graduates", syn["DRVC.BASDEG"])
        self.assertIn("completers", syn["C_C.CSTOTLT"])
        self.assertIn("DRVC.BASDEG", ids("How many bachelor's degrees did Yale award?"))
        self.assertIn("DRVC.SBASDEG", ids("How many bachelor's graduates did Yale have?"))

    def test_test_score_requirements_and_distance_education_offered_are_found(self):
        self.assertIn("ADM.ADMCON7", ids("What are Yale's admissions test score requirements?"))
        self.assertIn("IC.DSTNUGC", ids("Which Massachusetts colleges offer distance education to undergraduates?"))

    def test_the_combined_charge_says_room_and_board_is_the_on_campus_price(self):
        short = shortlist.shortlist("uw madison room and board", DB)
        text = interpret.render(short, "uw madison room and board")[0]
        self.assertIn("on campus, food and housing", text.lower())
        if "COST1.RMBRDAMT" in shortlist.ids(short)["measure"]:
            self.assertIn("only where a school charges one combined amount", text)

    def test_two_rows_of_one_measure_are_two_columns_in_a_trend(self):
        r = rq.empty("schools")
        r["measures"] = [dict(id="S_OC.HRTOTLT", row=[dict(column="STAFFCAT", code="2210")]),
                         dict(id="S_OC.HRTOTLT", row=[dict(column="STAFFCAT", code="3210")])]
        r["schools"] = [dict(name="Yale", id=130794)]
        r["year"] = dict(rq.no_year(), span="a range of years", start=2015, end=2024)
        with tempfile.TemporaryDirectory() as d:
            page = answer.run_direct(r, {}, Log(d), DB, "Yale full-time and part-time instructional staff, 2015 to 2024")
        self.assertEqual(len(page["table"]["columns"]), 4)                # Year, Period, full-time, part-time
        db = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
        ft = db.execute("SELECT HRTOTLT FROM S_OC WHERE UNITID = 130794 AND year = 2015 AND STAFFCAT = 2210").fetchone()[0]
        db.close()
        self.assertEqual(int(page["table"]["rows"][0][2].replace(",", "")), ft)

    def test_the_instructions_carry_what_the_merge_code_used_to_do(self):
        text = interpret.INSTRUCTIONS
        self.assertIn("Schools named to compare a school with join it", text)
        self.assertIn("with operation school_vs_group", text)
        self.assertIn('"how has it changed since 2015"', text)
        self.assertIn("A year given as an entering cohort", text)


if __name__ == "__main__":
    unittest.main()
