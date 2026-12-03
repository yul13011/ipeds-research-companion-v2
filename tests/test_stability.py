"""Issue 9 (2026-12-01): a slow question must not freeze the app. The large tables carry an index on year and their
category columns, so a national ten-year completions question reads only its own rows, and every answer's data
queries run under a time limit, after which the user is told to narrow the question. Saved replies only: no API
call, no shared log."""
import json
import sqlite3
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import config
from build import build_dictionary as bd
from path import answer, fetch, request as rq
from path.log import Log

DB = config.LOCAL_DB.as_posix()
SLOW = "WITH RECURSIVE n(i) AS (SELECT 1 UNION ALL SELECT i + 1 FROM n) SELECT COUNT(*) FROM n"   # never ends alone


def saved(request):
    reply = dict(kind="request", request=request, edit=None, options=[], chosen=[], decline=None)
    return lambda system, user, model, schema=None: (json.dumps(reply), {"input_tokens": 1, "output_tokens": 1})


def cs_bachelors_ten_years():
    r = rq.empty("group")
    r["measures"] = [dict(id="C_A.CTOTALT", row=[dict(column="CIPCODE", code="S:Computer science"), dict(column="AWLEVEL", code="5")])]
    r["year"] = dict(rq.no_year(), span="the last N years", last=10)
    return r


class TimeLimit(unittest.TestCase):
    def test_a_slow_query_is_stopped_and_the_connection_still_works(self):
        db = sqlite3.connect(":memory:")
        start = time.monotonic()
        out = answer.timed(lambda plan, d: d.execute(SLOW).fetchall(), None, db, seconds=0.3)
        self.assertIsNone(out)
        self.assertLess(time.monotonic() - start, 3)
        self.assertEqual(db.execute("SELECT 1").fetchone(), (1,))          # the handler is removed afterwards

    def test_a_fast_step_returns_its_result(self):
        db = sqlite3.connect(":memory:")
        self.assertEqual(answer.timed(lambda plan, d: d.execute("SELECT 2").fetchone(), None, db, seconds=5), (2,))

    def test_other_database_errors_are_not_hidden(self):
        db = sqlite3.connect(":memory:")
        with self.assertRaises(sqlite3.OperationalError):
            answer.timed(lambda plan, d: d.execute("SELECT * FROM no_such_table").fetchall(), None, db, seconds=5)


class Indexes(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.executescript("""
            CREATE TABLE dict_category_codes ("table" TEXT, "column" TEXT, code TEXT);
            CREATE TABLE BIG (year INTEGER, UNITID INTEGER, CIPCODE TEXT, AWLEVEL INTEGER, X INTEGER);
            CREATE TABLE SMALL (year INTEGER, UNITID INTEGER, LEVEL INTEGER);
            INSERT INTO dict_category_codes VALUES ('BIG', 'awlevel', '3'), ('BIG', 'AWLEVEL', '5'),
                ('BIG', 'CIPCODE', '11'), ('BIG', 'CIPCODE', '11.07'), ('BIG', 'CIPCODE', '99'), ('SMALL', 'LEVEL', '1');
            INSERT INTO BIG (year) VALUES (2024), (2024), (2024), (2024), (2024);
            INSERT INTO SMALL (year) VALUES (2024);""")

    def indexes(self):
        return dict(self.db.execute("SELECT name, sql FROM sqlite_master WHERE type = 'index' AND name LIKE 'ix_%_rows'"))

    def test_listed_tables_only_most_codes_first(self):
        with mock.patch.object(config, "INDEX_TABLES", ("BIG",)):
            self.assertEqual(bd.build_query_indexes(self.db), ["ix_BIG_rows"])
        self.assertEqual(self.indexes(), {"ix_BIG_rows": 'CREATE INDEX "ix_BIG_rows" ON "BIG" (year, CAST("CIPCODE" AS TEXT), '
                                                         'CAST("AWLEVEL" AS TEXT))'})

    def test_rebuilt_when_columns_change_and_dropped_when_unlisted(self):
        with mock.patch.object(config, "INDEX_TABLES", ("BIG",)):
            bd.build_query_indexes(self.db)
            self.db.execute("INSERT INTO dict_category_codes VALUES ('BIG', 'X', '1')")
            bd.build_query_indexes(self.db)
            self.assertIn('CAST("X" AS TEXT)', self.indexes()["ix_BIG_rows"])
        with mock.patch.object(config, "INDEX_TABLES", ()):
            self.assertEqual(bd.build_query_indexes(self.db), [])
        self.assertEqual(self.indexes(), {})


@unittest.skipUnless(config.LOCAL_DB.exists(), "local database not built")
class OnTheData(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.TemporaryDirectory()
        cls.log = Log(cls.dir.name)
        cls.db = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)

    @classmethod
    def tearDownClass(cls):
        cls.db.close()
        cls.dir.cleanup()

    def test_completions_and_programs_are_indexed(self):
        names = {n for (n,) in self.db.execute("SELECT name FROM sqlite_master WHERE type = 'index' AND name LIKE 'ix_%_rows'")}
        self.assertEqual({"ix_C_A_rows", "ix_CDEP_rows"}, names)          # not EAP (owner decision 2026-12-01)

    def test_the_field_query_uses_the_index(self):
        seen = []
        db = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
        db.set_trace_callback(seen.append)
        data = fetch.Data(db)
        data.column("C_A", "CTOTALT", rows={"CIPCODE": "11.07", "AWLEVEL": "5", "MAJORNUM": "1"})
        db.set_trace_callback(None)
        sql = next(s for s in seen if 'FROM "C_A"' in s)
        plan = " ".join(r[-1] for r in db.execute("EXPLAIN QUERY PLAN " + sql))
        self.assertIn("ix_C_A_rows", plan)
        db.close()

    def test_national_ten_year_field_trend_is_quick_and_right(self):
        start = time.monotonic()
        page = answer.ask("number of computer science bachelor's degrees in the past 10 years in all universities", {},
                          self.log, call=saved(cs_bachelors_ten_years()))
        self.assertLess(time.monotonic() - start, 10)                 # was 93 seconds before the index (2026-12-01)
        self.assertEqual(page["kind"], "answer")
        rows = page["table"]["rows"]
        self.assertEqual(len(rows), 10)
        latest = self.db.execute("SELECT MAX(year) FROM C_A").fetchone()[0]
        expected = self.db.execute(
            "SELECT SUM(c.CTOTALT) FROM C_A c JOIN group_membership g ON g.unitid = c.UNITID AND g.year = c.year "
            "WHERE c.year = ? AND c.CIPCODE IN ('11.01', '11.07') AND c.AWLEVEL = 5 AND c.MAJORNUM = 1 AND g.group_name = 'National universe'",
            (latest,)).fetchone()[0]
        self.assertEqual(int(rows[-1][-1].replace(",", "")), expected)

    def test_a_rate_for_named_schools_reads_only_those_schools(self):
        page = answer.ask("Core expenses per FTE student at Yale and MIT", {}, self.log, call=saved(dict(
            rq.empty("schools"), measures=[dict(id="rate:Core expenses per FTE student", row=[])],
            schools=[dict(name="Yale", id=130794), dict(name="MIT", id=166683)])))
        self.assertEqual(page["kind"], "answer")
        seen, real = [], fetch.count_column
        def spy(data, ref, category, code, units=None):
            seen.append(units)
            return real(data, ref, category, code, units)
        with mock.patch.object(fetch, "count_column", spy):
            again = answer.ask("Core expenses per FTE student at Yale and MIT", {}, self.log, call=saved(dict(
                rq.empty("schools"), measures=[dict(id="rate:Core expenses per FTE student", row=[])],
                schools=[dict(name="Yale", id=130794), dict(name="MIT", id=166683)])))
        self.assertEqual(again["table"]["rows"], page["table"]["rows"])
        self.assertTrue(seen)
        data = fetch.Data(self.db)                                     # the same figure as reading every school
        everyone = {u: v for u, v in fetch.school_values(self.rate(data), data).items() if u in (130794, 166683)}
        self.assertEqual(fetch.school_values(self.rate(data), data, [130794, 166683]), everyone)

    def rate(self, data):
        from path import resolve
        plan = resolve.resolve_request(dict(rq.empty("schools"), measures=[dict(id="rate:Core expenses per FTE student", row=[])],
                                            schools=[dict(name="Yale", id=130794)]), resolve.Dictionary(self.db, DB), None)["plan"]
        return plan["measures"][0]

    def test_past_the_limit_the_user_is_told_to_narrow_it_and_can_follow_up(self):
        state = {}
        slow = lambda plan, db: db.execute(SLOW).fetchall()
        with mock.patch.object(config, "QUERY_SECONDS", 0.3), mock.patch.object(fetch, "fetch", slow):
            page = answer.ask("number of computer science bachelor's degrees in the past 10 years in all universities", state,
                              self.log, call=saved(cs_bachelors_ten_years()))
        self.assertEqual(page["kind"], "decline")
        self.assertIn("0.3 seconds", page["message"])
        self.assertIn("fewer years", page["message"])
        self.assertEqual(state["history"][-1]["measures"][0]["id"], "C_A.CTOTALT")   # kept for "just 2024-25"
        rows = (Path(self.dir.name) / "questions.jsonl").read_text(encoding="utf-8").splitlines()
        self.assertEqual(json.loads(rows[-1])["outcome"], "too_slow")


if __name__ == "__main__":
    unittest.main()
