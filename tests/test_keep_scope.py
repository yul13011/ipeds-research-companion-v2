"""Owner decisions 2026-12-02, before P4: a follow-up that drops schools or groups of the last request keeps the
model's reading and offers to put them back (no merging); a UNITID the user types means that school. Saved replies
only: no API call, no shared log."""
import json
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
YALE, HARVARD = 130794, 166027


def req(op, **parts):
    r = rq.empty(op)
    r.update(parts)
    return r


def reply(request):
    return dict(kind="request", request=request, edit=None, options=[], chosen=[], decline=None, say=None,
                say_from=[], say_unknown=[])


def saved(r):
    return lambda *a, **k: (json.dumps(r), {"input_tokens": 1, "output_tokens": 1})


@unittest.skipUnless(config.LOCAL_DB.exists(), "local database not built")
class KeepScope(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.log = Log(self.dir.name)

    def tearDown(self):
        self.dir.cleanup()

    def ask(self, question, r, state):
        return answer.ask(question, state, self.log, DB, call=saved(reply(r)))

    def test_a_dropped_group_is_offered_back(self):
        state = {}
        self.ask("Yale's enrollment against the Ivy League", req("school_vs_group", measures=[dict(id="DRVEF.ENRTOT", row=[])],
                 schools=[dict(name="Yale", id=YALE)], groups=["Ivy League"]), state)
        page = self.ask("and its graduation rate?", req("schools", measures=[dict(id="DRVGR.GRRTTOT", row=[])],
                        schools=[dict(name="Yale", id=YALE)]), state)
        self.assertEqual(page["kind"], "answer")
        self.assertIn("Keep Ivy League in the comparison", page["offers"])
        index = page["offers"].index("Keep Ivy League in the comparison")
        page = answer.take_offer(index, state, self.log, DB)
        self.assertEqual(state["history"][-1]["operation"], "school_vs_group")
        self.assertEqual(state["history"][-1]["groups"], ["Ivy League"])
        self.assertEqual(page["kind"], "answer")

    def test_a_dropped_school_is_offered_back(self):
        state = {}
        self.ask("Yale and Harvard enrollment", req("schools", measures=[dict(id="DRVEF.ENRTOT", row=[])],
                 schools=[dict(name="Yale", id=YALE), dict(name="Harvard", id=HARVARD)]), state)
        page = self.ask("graduation rate", req("schools", measures=[dict(id="DRVGR.GRRTTOT", row=[])],
                        schools=[dict(name="Yale", id=YALE)]), state)
        self.assertTrue(any(o.startswith("Keep Harvard University in the comparison") for o in page["offers"]))

    def test_an_unrelated_question_gets_no_offer(self):
        state = {}
        self.ask("Yale enrollment", req("schools", measures=[dict(id="DRVEF.ENRTOT", row=[])],
                 schools=[dict(name="Yale", id=YALE)]), state)
        page = self.ask("Harvard graduation rate", req("schools", measures=[dict(id="DRVGR.GRRTTOT", row=[])],
                        schools=[dict(name="Harvard", id=HARVARD)]), state)
        self.assertFalse(any(o.startswith("Keep") for o in page.get("offers") or []))

    def test_a_stated_measure_with_its_terms_reading_stays_alone(self):
        """P4 diagnosis: "bachelor's degrees" came back as M1 plus the "Degrees by level" reading's T tag, and the tag
        brings in all six levels (as "cost" brings in the cost profile, an owner decision). The cause is the tag, so
        the instructions say a question naming one measure of a reading gives that measure with no T tag; without the
        tag the measure stays alone."""
        from path import interpret            # prompt audit (2026-12-02): kept in the instructions; code can't tell
        self.assertIn("A question naming one measure of a reading (\"bachelor's degrees\") gives", interpret.INSTRUCTIONS)
        r = req("group", measures=[dict(id="DRVC.BASDEG", row=[])], groups=["Ivy League"], year=dict(stated="2023-24", kind=None))
        self.ask("How many bachelor's degrees did the Ivy League schools award in 2023-24, all together?", r, state := {})
        self.assertEqual([m["id"] for m in state["history"][-1]["measures"]], ["DRVC.BASDEG"])
        import sqlite3
        from path import resolve
        db = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
        alone = req("group", groups=["Ivy League"])
        resolve.fill_reading(alone, resolve.Dictionary(db, DB), "degrees", "Degrees by level")
        db.close()
        self.assertEqual(len(alone["measures"]), 6)                   # "degrees" alone: the reading fills all six

    def test_a_reading_with_no_measure_is_a_figure(self):
        """P4 runs: "Harvard's endowment over the last 5 years" came back with the endowment reading's T tag and no
        measure. The reading brings its measures in, so the app must not ask "which figure?" (one year or a trend)."""
        reading = [dict(term="endowment", reading="Endowment assets at the end of the fiscal year")]
        for year in (rq.no_year(), dict(rq.no_year(), span="the last N years", last=5)):
            page = self.ask("Harvard's endowment", req("schools", schools=[dict(name="Harvard", id=HARVARD)],
                                                       readings=reading, year=year), {})
            self.assertEqual(page["kind"], "answer")
            self.assertIn("ndowment", page["interpreted"])

    def test_a_typed_unitid_wins_over_a_tag(self):
        """Prompt audit (2026-12-02): the rule "a typed UNITID: the number as the name, tag empty" moved to code."""
        page = self.ask("Harvard, I mean 130794, enrollment", req("schools", measures=[dict(id="DRVEF.ENRTOT", row=[])],
                        schools=[dict(name="130794", id=HARVARD)]), {})
        self.assertEqual(page["table"]["rows"][0][0], "Yale University")

    def test_a_broad_topic_lists_at_most_fifteen_measures(self):
        import sqlite3
        db = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
        ids = [x for (x,) in db.execute("SELECT \"table\" || '.' || variable FROM dict_measures WHERE \"table\" = 'ADM' "
                                        "AND in_first_version = 'yes' LIMIT 20")]
        db.close()
        page = answer.run_direct(req("data_exists", measures=[dict(id=i, row=[]) for i in ids]), {}, self.log, DB, "admissions")
        self.assertEqual(len(page["table"]["rows"]), 15)

    def test_a_typed_unitid_is_that_school(self):
        page = self.ask("enrollment at 130794", req("schools", measures=[dict(id="DRVEF.ENRTOT", row=[])],
                        schools=[dict(name="130794", id=None)]), {})
        self.assertEqual(page["kind"], "answer")
        self.assertEqual(page["table"]["rows"][0][0], "Yale University")
        page = self.ask("enrollment at 999999", req("schools", measures=[dict(id="DRVEF.ENRTOT", row=[])],
                        schools=[dict(name="999999", id=None)]), {})
        self.assertEqual(page["kind"], "picker")                      # not a UNITID: the picker, as for any name


if __name__ == "__main__":
    unittest.main()
