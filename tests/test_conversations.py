"""Part A step 2: the conversation test set and its grader. No API call and no shared log: an app page is made with a
saved reply."""
import csv
import json
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import config
import conversation_figures
import conversation_grade as cg
from path import answer, request as rq
from path.log import Log

import evaluation
SET = evaluation.conversations()                     # docs/evaluation/questions.csv
KNOWN_GAPS = {"Universities that award research doctorates"}   # C01.4: no group row yet (convention 1; report)


def row(**k):
    base = {c: "" for c in SET[0]}
    base.update(expect="answer", **k)
    return base


class TheSet(unittest.TestCase):
    def test_shape_of_the_set(self):
        convs = {r["conv"] for r in SET}
        self.assertEqual(len(convs), 36)        # C01-C27 from the draft, C28-C31 for Issue 10, 5 manual-testing (2026-12-01)
        self.assertEqual(len(SET), 94)
        test = {r["conv"] for r in SET if r["split"] == "test"}
        self.assertEqual(len(test), 10)                                    # about a third held back
        self.assertEqual({r["split"] for r in SET}, {"dev", "test"})
        for r in SET:
            for k in r["expect"].split(" or "):
                self.assertIn(k, cg.KINDS, r["conv"])
            self.assertIn(r["schools_shown"], ("", "each", "combined"))
            self.assertIn(r["years_shown"], ("", "one", "each", "sum", "average"))

    def test_issue_10_switches_are_covered(self):
        moves = {(r["schools_shown"], r["years_shown"]) for r in SET if r["conv"] in ("C28", "C29", "C30", "C31")}
        self.assertLessEqual({("combined", "one"), ("each", "one"), ("combined", "each"), ("each", "each"), ("combined", "sum"),
                              ("each", "sum"), ("combined", "average")}, moves)


@unittest.skipUnless(config.LOCAL_DB.exists(), "local database not built")
class AgainstTheData(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = sqlite3.connect(f"file:{config.LOCAL_DB.as_posix()}?mode=ro", uri=True)

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def test_every_school_group_and_measure_exists(self):
        latest = self.db.execute("SELECT MAX(year) FROM directory").fetchone()[0]
        ids = {u for (u,) in self.db.execute("SELECT UNITID FROM directory WHERE year = ?", (latest,))}
        groups = {g for (g,) in self.db.execute("SELECT group_name FROM group_list")}
        measures = {m for (m,) in self.db.execute("SELECT \"table\" || '.' || variable FROM dict_measures")} | \
                   {"rate:" + r for (r,) in self.db.execute("SELECT rate FROM dict_rates")}
        for r in SET:
            for u in cg.items(r["schools"]):
                self.assertIn(int(u), ids, r["conv"])
            for g in cg.items(r["groups"]):
                self.assertTrue(set(g.split("|")) & (groups | KNOWN_GAPS), (r["conv"], g))
            for m in cg.items(r["measures"]):
                self.assertTrue(any(a.split("[")[0] in measures for a in m.split("|")), (r["conv"], m))

    def test_recorded_figures_match_the_database(self):
        found = conversation_figures.figures(self.db)
        for r in SET:
            want = "; ".join(f"{label}={v}" for label, v in found.get((r["conv"], int(r["turn"])), []))
            self.assertEqual(r["figures"], want, (r["conv"], r["turn"]))
        self.assertIn("Yale 2015-16=1,327", next(r["figures"] for r in SET if (r["conv"], r["turn"]) == ("C01", "1")))

    def test_a_right_answer_passes_every_check(self):
        e = next(r for r in SET if (r["conv"], r["turn"]) == ("C30", "1"))
        request = dict(rq.empty("schools"), measures=[dict(id="DRVC.BASDEG", row=[])],
                       schools=[dict(name="Yale", id=130794), dict(name="Harvard", id=166027), dict(name="Princeton", id=186131)])
        reply = dict(kind="request", request=request, edit=None, options=[], chosen=[], decline=None)
        with tempfile.TemporaryDirectory() as d:
            log = Log(d)
            page = answer.ask(e["question"], {}, log, call=lambda *a, **k: (json.dumps(reply), {"input_tokens": 1, "output_tokens": 1}))
            requests = [json.loads(x)["request"] for x in (Path(d) / "questions.jsonl").read_text(encoding="utf-8").splitlines()]
        g = cg.grade_turn(e, dict(page=page, requests=requests), self.db)
        self.assertTrue(g["pass"], g)

    def test_a_combined_figure_fails_where_each_school_is_expected(self):
        e = row(schools_shown="each", groups="Ivy League")
        page = dict(kind="answer", table=dict(columns=["Measure", "Value"], rows=[["Bachelor's degrees", "17,237"]]))
        ok, why = cg.check_shape(e, page, cg.school_names(self.db, e))
        self.assertFalse(ok)
        self.assertIn("expected each school", why)


class Grader(unittest.TestCase):
    def test_kind(self):
        self.assertEqual(cg.check_kind("ask or answer", dict(kind="clarify"))[0], True)
        self.assertEqual(cg.check_kind("answer", dict(kind="picker"))[0], False)
        self.assertEqual(cg.check_kind("answer", dict(kind="many", pages=[dict(kind="decline"), dict(kind="answer")]))[0], True)

    def test_request_parts(self):
        e = row(operation="schools|rank", measures="C_A.CTOTALT[CIPCODE=11.01]", schools="166683", groups="Ivy League")
        good = dict(operation="rank", measures=[dict(id="C_A.CTOTALT", row=[dict(column="CIPCODE", code="11.01")])],
                    schools=[], plus_schools=[dict(name="MIT", id=166683)], groups=["Ivy League"])
        self.assertEqual(cg.check_request(e, [good]), (True, ""))
        wrong = dict(good, measures=[dict(id="C_A.CTOTALT", row=[dict(column="CIPCODE", code="11.07")])], plus_schools=[])
        ok, why = cg.check_request(e, [wrong])
        self.assertFalse(ok)
        self.assertIn("measures", why)
        self.assertIn("schools", why)
        national = dict(operation="group", measures=[dict(id="X.Y", row=[])], schools=[], groups=["National universe"])
        self.assertTrue(cg.check_request(row(operation="group", measures="X.Y"), [national])[0])   # no group = national

    def test_a_student_count_counts_only_when_the_page_names_it(self):
        e = row(operation="schools", measures="DRVC.BASDEG|DRVC.SBASDEG?students receiving a bachelor", schools="130794")
        req = dict(operation="schools", measures=[dict(id="DRVC.SBASDEG", row=[])], schools=[dict(id=130794)], groups=[])
        self.assertFalse(cg.check_request(e, [req], "Bachelor's degree for Yale University")[0])
        self.assertTrue(cg.check_request(e, [req], "Number of students receiving a Bachelor's degree for Yale")[0])
        self.assertTrue(cg.check_request(e, [dict(req, measures=[dict(id="DRVC.BASDEG", row=[])])], "")[0])

    def test_figures_are_whole_numbers_in_the_table(self):
        page = dict(kind="answer", table=dict(columns=["School", "Value"], rows=[["Yale", "1,3270"], ["Harvard", "96%"]]))
        self.assertFalse(cg.check_page(row(figures="Yale=1,327"), page)[0])
        self.assertTrue(cg.check_page(row(figures="Harvard=96%"), page)[0])
        self.assertTrue(cg.check_page(row(figures="mean=16,288|16,288.4"), dict(kind="answer", table=dict(columns=[], rows=[["16,288.4"]])))[0])

    def test_must_show_and_must_not(self):
        page = dict(kind="clarify", message="Which comparison group?", options=["Yale's IPEDS comparison group (12 schools)"])
        self.assertTrue(cg.check_page(row(must_show="comparison group", must_not="choose an option"), page)[0])
        self.assertFalse(cg.check_page(row(must_show="Hawaii"), page)[0])

    def test_years(self):
        each = row(years_shown="each", years="2020-21..2024-25")
        page = dict(kind="answer", table=dict(columns=["Year", "Value"], rows=[[f"{y}-{(y + 1) % 100:02d}", "1"] for y in range(2020, 2025)]))
        self.assertTrue(cg.check_shape(each, page, [])[0])
        self.assertFalse(cg.check_shape(row(years_shown="sum", years="2020-21..2024-25"), page, [])[0])
        two = dict(page, table=dict(columns=["Year", "Value"], rows=[["2020-21", "1"], ["2024-25", "2"]]))
        self.assertIn("3 of 5 years missing", cg.check_shape(each, two, [])[1])


if __name__ == "__main__":
    unittest.main()
