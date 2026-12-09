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
SET = evaluation.conversations(include_new=True)     # docs/evaluation/questions.csv, new rows too
KNOWN_GAPS = {"Universities that award research doctorates"}   # C01.4: no group row yet (convention 1; report)


def row(**k):
    base = {c: "" for c in SET[0]}
    base.update(expect="answer", **k)
    return base


class TheSet(unittest.TestCase):
    def test_shape_of_the_set(self):
        convs = {r["conv"] for r in SET}
        self.assertEqual(len(convs), 132)       # conversations: (5 st6_ added 2026-12-08, 1 more 2026-12-09) 31 test set, 5 manual-testing, 31 finance, 30 coverage (2026-12-01),
                                                # 18 "about" (P4, 2026-12-02), 11 step 5 (st5_, 2026-12-03 and 5.3)
        self.assertEqual(len(SET), 226)                                    # 8 st6_ turns (6 on 2026-12-08, 2 on 2026-12-09)
        self.assertEqual(len({r["conv"] for r in SET if r["source"] == "conversation"}), 31)
        test = {r["conv"] for r in SET if r["split"] == "test"}
        self.assertEqual(len(test), 10)                                    # about a third held back
        self.assertEqual({r["split"] for r in SET}, {"dev", "test"})
        for r in SET:
            for k in r["expect"].split("|"):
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
                self.assertTrue(any(a.strip().split("[")[0] in measures for a in m.split("|") if a.strip()), (r["conv"], m))

    def test_finance_and_coverage_rows_name_real_measures_schools_and_groups(self):
        latest = self.db.execute("SELECT MAX(year) FROM directory").fetchone()[0]
        ids = {u for (u,) in self.db.execute("SELECT UNITID FROM directory WHERE year = ?", (latest,))}
        groups = {g for (g,) in self.db.execute("SELECT group_name FROM group_list")}
        measures = {m for (m,) in self.db.execute("SELECT \"table\" || '.' || variable FROM dict_measures")} |                    {"rate:" + r for (r,) in self.db.execute("SELECT rate FROM dict_rates")}
        rows = [r for r in evaluation.rows() if r["source"] in ("finance", "coverage")]
        self.assertEqual(len(rows), 73)
        for r in rows:
            self.assertIn(r["status"], ("approved", "tested"), r["id"])   # approved 2026-12-01; tested once run
            for u in cg.items(r["schools"]):
                self.assertIn(int(u), ids, r["id"])
            for g in cg.items(r["groups"]):
                self.assertTrue(set(g.split("|")) <= groups, (r["id"], g))
            for m in cg.items(r["measures"]):
                self.assertTrue(all(a.split("[")[0].split("?")[0] in measures for a in m.split("|")), (r["id"], m))
            for k in r["expect"].split("|"):
                self.assertIn(k, ("answer", "clarify", "decline"), r["id"])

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

    def test_whole_alternative_lists(self):
        # Step 5.3 (owner decision 2026-12-04): one net price total, or both kinds' totals together
        e = row(operation="breakdown", measures="A.T|A.U || A.T; A.U", schools="1")
        req = lambda *ids: dict(operation="breakdown", measures=[dict(id=i, row=[]) for i in ids], schools=[dict(id=1)], groups=[])
        self.assertTrue(cg.check_request(e, [req("A.U")])[0])
        self.assertTrue(cg.check_request(e, [req("A.T", "A.U")])[0])
        self.assertFalse(cg.check_request(e, [req("A.T", "B.X")])[0])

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


class DerivedColumns(unittest.TestCase):
    """is_correct, question_type and failure_reason in docs/evaluation/questions.csv (owner request 2026-12-01)."""
    def s4(self, **k):
        base = dict(category="scored", score="correct answer", expect="answer", got="answer", measure_right="True",
                    schools_right="True", why="")
        base.update(k)
        return base

    def r(self, **k):
        base = dict(source="log", conversation="1", turn="1", category="scored", expect="answer")
        base.update(k)
        return base

    def test_one_style_for_the_expected_kind(self):
        self.assertEqual(evaluation.kind_style("ask or answer"), "answer|clarify")
        self.assertEqual(evaluation.kind_style("decline or answer"), "answer|decline")
        self.assertEqual(cg.check_kind("answer|clarify", dict(kind="picker"))[0], True)        # the graders read it
        self.assertEqual(cg.check_kind("clarify", dict(kind="clarify"))[0], True)

    def test_a_clarifying_question_is_correct_only_where_allowed(self):
        ok, _, why = evaluation._stage4_derived(self.r(), self.s4(score="clarifying question", got="clarify", expect="answer|clarify"), "x")
        self.assertEqual((ok, why), ("1", ""))
        ok, _, why = evaluation._stage4_derived(self.r(), self.s4(score="clarifying question", got="clarify", expect="answer"), "x")
        self.assertEqual(ok, "0")
        self.assertIn("clarifying question", why)

    def test_failure_reason_from_the_review_or_the_grader(self):
        _, _, why = evaluation._stage4_derived(self.r(), self.s4(score="wrong reading", why="showed all students"), "x")
        self.assertEqual(why, "showed all students")
        _, _, why = evaluation._stage4_derived(self.r(), self.s4(score="wrong reading", measure_right="False"), "x")
        self.assertEqual(why, "measure not the expected one")
        ok, kind, why = evaluation._stage4_derived(self.r(category="greeting"), self.s4(category="greeting", score="decline"), "x")
        self.assertEqual((ok, why), ("", ""))                                          # not scored: blank

    def test_question_type_from_recorded_columns_only(self):
        self.assertEqual(evaluation._conversation_type(dict(operation="group", years_shown="sum", years="2020-21..2024-25")), "group + trend")
        self.assertEqual(evaluation._conversation_type(dict(operation="", years_shown="", years="")), "unclear")
        self.assertEqual(evaluation._type(None, True), "trend")

    def test_the_file_is_consistent(self):
        rows = evaluation.rows()
        for r in rows:
            self.assertIn(r["is_correct"], ("", "0", "1"), r["id"])
            if r["is_correct"] == "0":
                self.assertTrue(r["failure_reason"], r["id"])
            if r["status"] in ("approved", "new", "not run (all repeats)") or r["repeat"] == "yes":
                self.assertEqual(r["is_correct"], "", r["id"])
            if r["source"] in ("conversation", "manual"):
                self.assertNotIn("ask", r["expect"].split("|"), r["id"])
        self.assertEqual(sum(r["source"] == "manual" and r["status"] in ("approved", "tested") for r in rows), 30)   # 11 manual-testing rows, 11 step 5 rows (st5_; 3 added in step 5.3), 8 step 6 rows (st6_)
        self.assertEqual(len([c for c in evaluation.conversations() if c["conv"].startswith("m0")]), 11)   # run from step 3 on
