"""Part A, P3 (owner decisions 2026-12-02): change B (the model's short reply, checked before it is shown), the
schools an answer listed kept in the conversation, "tell me about Stanford" asks, a school against a group on a ratio,
and Georgia State's main campus. Saved replies only: no API call, no shared log."""
import json
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import config
from path import answer, interpret, request as rq, shortlist, summary
from path.log import Log

DB = config.LOCAL_DB.as_posix()


def req(op, **parts):
    r = rq.empty(op)
    r.update(parts)
    return r


def reply(kind="request", request=None, say=None, say_from=(), decline=None):
    return dict(kind=kind, request=request, edit=None, options=[], chosen=[], decline=decline, say=say,
                say_from=list(say_from), say_unknown=[])


def saved(r):
    return lambda *a, **k: (json.dumps(r), {"input_tokens": 1, "output_tokens": 1})


class TheCheck(unittest.TestCase):
    def test_numbers_must_be_in_the_answer_and_ipeds_claims_need_a_row(self):
        sources = ["Yale University", "1,327", "Interpreted as: Bachelor's degrees for Yale University"]
        self.assertEqual(summary.check_say("That is 1,327 degrees, a total.", [], [], sources)[0], "That is 1,327 degrees, a total.")
        self.assertIsNone(summary.check_say("That is 1,400 degrees.", [], [], sources)[0])
        self.assertIsNone(summary.check_say("IPEDS does not collect that.", [], [], sources)[0])
        self.assertEqual(summary.check_say("IPEDS does not collect that.", [("outside", "x")], [], sources)[1], None)
        self.assertIsNone(summary.check_say("Fine.", [], ["O9"], sources)[0])          # a tag not on the shortlist
        # owner decision 2026-12-04: a reply naming an internal shortlist tag is dropped, and the reason logged
        text, why = summary.check_say("It covers the schools in group G1 and measure M3.", [], [], sources)
        self.assertIsNone(text)
        self.assertEqual(why, "internal tags in the reply: G1, M3")
        self.assertIsNone(summary.check_say("Pick T2 or S10.", [], [], sources)[0])
        self.assertEqual(summary.check_say("The Big Ten average, as shown.", [], [], sources)[1], None)


@unittest.skipUnless(config.LOCAL_DB.exists(), "local database not built")
class OnTheData(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.TemporaryDirectory()
        cls.log = Log(cls.dir.name)

    @classmethod
    def tearDownClass(cls):
        cls.dir.cleanup()

    def ask(self, question, r, state):
        return answer.ask(question, state, self.log, DB, call=saved(r))

    def yale_degrees(self, state):
        r = req("schools", measures=[dict(id="DRVC.BASDEG", row=[])], schools=[dict(name="Yale", id=130794)])
        return self.ask("How many bachelor's degrees did Yale award?", reply(request=r), state)

    def test_a_question_about_the_last_answer_gets_the_checked_reply_or_the_codes_message(self):
        state = {}
        page = self.yale_degrees(state)
        figure = page["table"]["rows"][0][1]
        page = self.ask("is that a total?", reply("answer_about", say=f"Yes: {figure} bachelor's degrees in total at Yale."), state)
        self.assertEqual(page["message"], f"Yes: {figure} bachelor's degrees in total at Yale.")
        page = self.ask("is that a total?", reply("answer_about", say="Yes: 9,999 degrees."), state)
        self.assertTrue(page["message"].startswith("The last answer showed:"))       # dropped: the code's own message
        logged = json.loads((Path(self.dir.name) / "questions.jsonl").read_text(encoding="utf-8").splitlines()[-1])
        self.assertIn("9,999", logged["say_dropped"])

    def test_a_checked_reply_shows_above_an_answer(self):
        state = {}
        r = req("schools", measures=[dict(id="DRVC.BASDEG", row=[])], schools=[dict(name="Yale", id=130794)])
        page = self.ask("Yale bachelor's degrees", reply(request=r, say="Degrees counted, not students."), state)
        self.assertEqual(page["say"], "Degrees counted, not students.")

    def test_the_schools_an_answer_listed_are_kept_as_tags(self):
        state = {}
        top = req("rank", measures=[dict(id="DRVEF.ENRTOT", row=[])], groups=["Ivy League"], sort=dict(order="highest", limit=3))
        with tempfile.TemporaryDirectory() as d:
            answer.run_direct(top, state, Log(d), DB, "the three largest Ivies")
        listed = state["memory"][-1]["listed"]
        self.assertEqual(len(listed), 3)
        db = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
        largest = db.execute("SELECT d.UNITID FROM DRVEF d JOIN group_membership g ON g.unitid = d.UNITID AND g.year = d.year "
                             "AND g.group_name = 'Ivy League' WHERE d.year = 2024 ORDER BY d.ENRTOT DESC LIMIT 1").fetchone()[0]
        db.close()
        self.assertEqual(listed[0][0], largest)
        short = shortlist.shortlist("their average", DB, [req("schools", schools=[dict(name=n, id=u) for u, n in listed])])
        user = interpret.render(short, "their average", turns=state["memory"])[0]
        self.assertRegex(user, r"LISTED: S\d+ ")

    def test_a_school_with_no_figure_asks_which(self):
        stanford = req("schools", schools=[dict(name="Stanford", id=243744)])
        page = self.ask("hi can u tell me abt stanford", reply(request=stanford), {})
        self.assertEqual(page["kind"], "clarify")
        declined = reply("decline", request=stanford, decline=dict(reason="", wanted="", missing="not a data question", closest=""))
        page = self.ask("hi can u tell me abt stanford", declined, {})
        self.assertEqual(page["kind"], "clarify")                                   # the decline asks too

    def test_a_school_against_a_group_on_a_ratio_shows_the_unweighted_average(self):
        r = req("school_vs_group", measures=[dict(id="DRVF.F2TUFEPC", row=[])], schools=[dict(name="Oberlin", id=204501)],
                groups=["Baccalaureate Colleges: Arts & Sciences Focus", "State: Ohio"])
        with tempfile.TemporaryDirectory() as d:
            page = answer.run_direct(r, {}, Log(d), DB, "Oberlin tuition share against Ohio liberal arts colleges")
        self.assertEqual(page["kind"], "answer")
        self.assertRegex(json.dumps(page["table"]["rows"]), r"unweighted average of \d+ schools' percentages")

    def test_georgia_state_reads_as_its_main_campus(self):
        r = req("schools", measures=[dict(id="DRVEF.ENRTOT", row=[])], schools=[dict(name="Georgia State", id=None)])
        with tempfile.TemporaryDirectory() as d:
            page = answer.run_direct(r, {}, Log(d), DB, "georgia state enrollment")
        self.assertEqual(page["table"]["rows"][0][0], "Georgia State University")
        self.assertIn("Georgia State University-Perimeter College", page["offers"])


if __name__ == "__main__":
    unittest.main()
