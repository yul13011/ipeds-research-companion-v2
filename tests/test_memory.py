"""Part A, P2, change A (owner decisions 2026-12-02): the model sees the conversation, writes the complete request
every turn, and "yes" runs exactly what was offered. Also the main-campus rule (9.11). Saved replies only: no API
call, no shared log."""
import json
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


def req(op, **parts):
    r = rq.empty(op)
    r.update(parts)
    return r


def reply(kind="request", request=None, chosen=()):
    return dict(kind=kind, request=request, edit=None, options=[], chosen=list(chosen), decline=None)


def saved(r):
    return lambda *a, **k: (json.dumps(r), {"input_tokens": 1, "output_tokens": 1})


@unittest.skipUnless(config.LOCAL_DB.exists(), "local database not built")
class Memory(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.TemporaryDirectory()
        cls.log = Log(cls.dir.name)

    @classmethod
    def tearDownClass(cls):
        cls.dir.cleanup()

    def ask(self, question, r, state):
        return answer.ask(question, state, self.log, DB, call=saved(r))

    def test_each_turn_is_remembered_in_short_form(self):
        state = {}
        yale = req("schools", measures=[dict(id="DRVEF.ENRTOT", row=[])], schools=[dict(name="Yale", id=130794)])
        self.ask("Yale enrollment", reply(request=yale), state)
        turn = state["memory"][-1]
        self.assertEqual((turn["question"], turn["kind"]), ("Yale enrollment", "answer"))
        self.assertEqual(turn["request"]["schools"][0]["id"], 130794)
        self.assertLessEqual(len(turn["text"]), 200)

    def test_the_prompt_shows_the_conversation_in_tags_and_the_offers_open(self):
        yale = req("schools", measures=[dict(id="DRVEF.ENRTOT", row=[])], schools=[dict(name="Yale", id=130794)])
        turns = [dict(question=f"question {i}", request=yale, kind="answer", text=f"answer {i}") for i in range(7)]
        offers = [dict(label="Today's schools only", request=yale)]
        short = shortlist.shortlist("now Harvard", DB, [yale])
        user, parts = interpret.render(short, "now Harvard", turns=turns, offers=offers)
        self.assertIn("EARLIER TURNS (oldest first):\n  question 0 -> answered", user)     # older turns: one line each
        self.assertEqual(user.count("  USER: "), interpret.TURNS_SHOWN)                    # the last five in full
        self.assertRegex(user, r'REQUEST: \{"operation": "schools", "measures": \[\{"measure": "M\d+"')
        self.assertIn("OFFERS OPEN: 0: Today's schools only", user)
        self.assertNotIn("130794", user)                                                   # IDs only as tags
        first, _ = interpret.render(short, "now Harvard")
        self.assertIn("OFFERS OPEN: none", first)
        self.assertNotIn("CONVERSATION", first)                                            # a first turn shows none

    def test_yes_runs_exactly_the_offer(self):
        state = {}
        trend = req("group", measures=[dict(id="DRVEF.ENRTOT", row=[])], groups=["State: Connecticut"],
                    year=dict(rq.no_year(), span="the last N years", last=3), schools_shown="total")
        page = answer.run_direct(trend, state, self.log, DB, "Connecticut enrollment, last three years")
        self.assertIn("Today's schools only", page["offers"])
        offered = state["offers"][0]["request"]
        page = self.ask("yes", reply("choose", chosen=[0]), state)
        self.assertEqual(page["kind"], "answer")
        self.assertEqual(state["history"][-1], offered)                                    # nothing re-read
        self.assertIn("today", page["interpreted"].lower())

    def test_yes_with_no_offer_open_asks_what_is_meant(self):
        page = self.ask("yes", reply("choose", chosen=[0]), {})
        self.assertEqual(page["kind"], "clarify")

    def test_a_declines_instead_is_an_offer_too(self):
        from path import resolve
        state = {"last_decline": dict(message="m", missing="years", closest=dict(text="the latest year", request=req("schools")))}
        self.assertEqual([o["label"] for o in resolve.open_offers(state)], ["the latest year"])


@unittest.skipUnless(config.LOCAL_DB.exists(), "local database not built")
class MainCampus(unittest.TestCase):
    """Owner decision 2026-12-02 (9.11): a multi-campus name reads as its main campus, said, the others offered."""
    def test_every_mapping_points_to_a_school_of_that_name(self):
        db = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
        rows = db.execute("SELECT nickname, unitid, name FROM dict_school_nicknames WHERE kind = 'main campus'").fetchall()
        self.assertGreaterEqual(len(rows), 40)
        for nick, unitid, name in rows:
            got = db.execute("SELECT INSTNM FROM directory WHERE UNITID = ? AND year = (SELECT MAX(year) FROM directory)",
                             (int(unitid),)).fetchone()
            self.assertEqual(got[0] if got else None, name, nick)
        db.close()

    def test_rutgers_reads_as_new_brunswick_with_the_other_campuses_offered(self):
        with tempfile.TemporaryDirectory() as d:
            page = answer.run_direct(req("schools", measures=[dict(id="DRVEF.ENRTOT", row=[])], schools=[dict(name="Rutgers", id=None)]),
                                     {}, Log(d), DB, "rutgers enrollment")
        self.assertEqual(page["kind"], "answer")
        self.assertEqual(page["table"]["rows"][0][0], "Rutgers University-New Brunswick")
        self.assertIn('"Rutgers" is read as Rutgers University-New Brunswick, the main campus', page["interpreted"])
        self.assertIn("Rutgers University-Newark", page["offers"])


if __name__ == "__main__":
    unittest.main()


@unittest.skipUnless(config.LOCAL_DB.exists(), "local database not built")
class AsWritten(unittest.TestCase):
    def test_the_conversation_keeps_the_request_as_the_model_wrote_it(self):
        """A group shown school by school runs as the schools, but the turn keeps the group, so the next complete
        request can copy it (found in the P2 run, C02.2)."""
        state = {}
        ivy = req("group", measures=[dict(id="DRVGR.GBA6RTT", row=[])], groups=["Ivy League"],
                  year=dict(rq.no_year(), span="the last N years", last=10), schools_shown="each")
        with tempfile.TemporaryDirectory() as d:
            page = answer.run_direct(ivy, state, Log(d), DB, "ivy graduation rates")
        self.assertIn("Yale University", page["table"]["columns"])
        kept = state["memory"][-1]["request"]
        self.assertEqual((kept["operation"], kept["groups"], kept["schools"]), ("group", ["Ivy League"], []))
