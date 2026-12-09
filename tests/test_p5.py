"""P5 (approved 2026-12-02, decision 9.8 and the owner's page additions): the Stop button, "How I got this answer",
the tester link, the question id and who asked in the log, and feedback. Saved replies only: no API call, and every
log goes to a temporary folder, never the shared log or the real sheet."""
import copy
import json
import sqlite3
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import config
from page import ui
from path import answer, interpret, log as logmod, request as rq, summary
from path.log import Log

DB = config.LOCAL_DB.as_posix()
SLOW = "WITH RECURSIVE n(i) AS (SELECT 1 UNION ALL SELECT i + 1 FROM n) SELECT COUNT(*) FROM n"   # never ends alone
YALE = 130794


def reply(request=None, **parts):
    r = dict(kind="request", request=request, edit=None, options=[], chosen=[], decline=None, say=None, say_from=[],
             say_unknown=[])
    r.update(parts)
    return r


def yale_enrollment():
    r = rq.empty("schools")
    r.update(measures=[dict(id="DRVEF.ENRTOT", row=[])], schools=[dict(name="Yale", id=YALE)])
    return reply(r)


def saved(r):
    return lambda *a, **k: (json.dumps(r), {"input_tokens": 1, "output_tokens": 1})


def lines(folder, name):
    path = Path(folder) / name
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []


class Who(unittest.TestCase):
    def test_the_tester_link(self):
        self.assertEqual(ui.who_for(None, hosted=False, code=""), "owner")          # locally: the owner
        self.assertEqual(ui.who_for(None, hosted=True, code="s3cret"), "user")
        self.assertEqual(ui.who_for("wrong", hosted=True, code="s3cret"), "user")
        self.assertEqual(ui.who_for("s3cret", hosted=True, code="s3cret"), "owner")
        self.assertEqual(ui.who_for("", hosted=True, code=""), "user")              # no code set: nobody is the owner
        self.assertEqual(ui.who_for("anything", hosted=True, code=""), "user")


class Logging(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.dir.cleanup()

    def test_each_line_carries_the_question_id_and_who(self):
        Log(self.dir.name, context=dict(question_id="ab12cd34", who="user")).question(dict(question="q", outcome="ready"))
        line = lines(self.dir.name, "questions.jsonl")[0]
        self.assertEqual((line["question_id"], line["who"], line["outcome"]), ("ab12cd34", "user", "ready"))
        values = logmod.sheet_values(line)
        self.assertEqual((values["question_id"], values["who"]), ("ab12cd34", "user"))

    def test_a_question_finished_after_stop_is_logged_as_stopped(self):
        stop = threading.Event()
        stop.set()
        Log(self.dir.name, stop=stop).question(dict(question="q", outcome="ready"))
        line = lines(self.dir.name, "questions.jsonl")[0]
        self.assertEqual((line["outcome"], line["outcome_before_stop"]), ("stopped", "ready"))

    def test_feedback_rows_and_the_limit_per_session(self):
        s = {}
        log = Log(self.dir.name, context=dict(who="user"))
        with mock.patch.object(config, "FEEDBACK_PER_SESSION", 2):
            sent = [ui.send_feedback(s, log, question_id="q1", question="Yale enrollment", interpreted_as="Total enrollment",
                                     rating="up", comment="") for _ in range(3)]
        self.assertEqual(sent, [True, True, False])
        rows = lines(self.dir.name, "feedback.jsonl")
        self.assertEqual(len(rows), 2)
        values = logmod.feedback_values(rows[0])
        self.assertEqual(list(values), list(logmod.FEEDBACK_COLUMNS))
        self.assertEqual((values["who"], values["rating"], values["question_id"]), ("user", "up", "q1"))
        self.assertFalse(lines(self.dir.name, "questions.jsonl"))       # feedback is not a question


@unittest.skipUnless(config.LOCAL_DB.exists(), "local database not built")
class Stop(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.saved_call = interpret.call_api

    def tearDown(self):
        interpret.call_api = self.saved_call
        self.dir.cleanup()

    def test_the_stop_event_stops_a_never_ending_query_within_a_second(self):
        db = sqlite3.connect(f"file:{DB}?mode=ro", uri=True, check_same_thread=False)
        event = threading.Event()
        threading.Timer(0.2, event.set).start()
        began = time.monotonic()
        with answer.stop_on(event):
            out = answer.timed(lambda plan, d: d.execute(SLOW).fetchall(), None, db, seconds=60)
        self.assertIsNone(out)
        self.assertLess(time.monotonic() - began, 1.2)                  # 0.2 s before Stop, then under a second
        self.assertEqual(db.execute("SELECT 1").fetchone(), (1,))       # the connection still works
        out = answer.timed(lambda plan, d: d.execute("SELECT 2").fetchone(), None, db, seconds=5)
        self.assertEqual(out, (2,))                                     # outside stop_on the old event is gone
        db.close()

    def test_a_stopped_turn_leaves_the_conversation_unchanged(self):
        """Stop while the model call is in flight: the page finishes at once, the conversation is as it was, and the
        call's result is dropped and logged as "stopped"."""
        release, called = threading.Event(), threading.Event()

        def slow_call(*a, **k):
            called.set()
            release.wait(30)
            return saved(yale_enrollment())()
        interpret.call_api = slow_call
        conversation = dict(conversation_id="c1", turns=3, history=[dict(rq.empty("schools"))])
        before = copy.deepcopy(conversation)
        pending = dict(type="question", question="Yale enrollment")
        s = dict(conversation=conversation, turns=[], transcript_revision=0, pending_action=pending)
        job = s["job"] = ui.start_job(pending, conversation, None, "owner", folder=self.dir.name)
        self.assertTrue(called.wait(60))
        job["stop"].set()
        ui.finish_job(s, job)
        self.assertEqual(s["conversation"], before)
        self.assertIs(s["conversation"], conversation)
        self.assertTrue(s["turns"][-1][1]["stopped"])
        self.assertIsNone(s["pending_action"])
        release.set()
        job["thread"].join(30)
        line = lines(self.dir.name, "questions.jsonl")[-1]
        self.assertEqual((line["outcome"], line["who"], line["question_id"]), ("stopped", "owner", job["question_id"]))
        self.assertEqual(line["outcome_before_stop"], "too_slow")       # Stop also cut the data query that followed
        self.assertEqual(s["conversation"], before)                     # the late result was not adopted

    def test_a_finished_turn_is_kept_with_its_id_steps_and_trace(self):
        interpret.call_api = saved(yale_enrollment())
        pending = dict(type="question", question="Yale enrollment")
        s = dict(conversation={}, turns=[], transcript_revision=0, pending_action=pending)
        job = s["job"] = ui.start_job(pending, s["conversation"], None, "user", folder=self.dir.name)
        self.assertTrue(job["done"].wait(60))
        ui.finish_job(s, job)
        page = s["turns"][-1][1]
        self.assertEqual((page["kind"], page["question_id"]), ("answer", job["question_id"]))
        self.assertEqual(len(job["question_id"]), 8)
        self.assertTrue(page["steps"] and page["trace"])
        self.assertEqual(s["conversation"]["turns"], 1)                 # the job's copy was adopted
        self.assertEqual(lines(self.dir.name, "questions.jsonl")[-1]["who"], "user")


@unittest.skipUnless(config.LOCAL_DB.exists(), "local database not built")
class Trace(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.log = Log(self.dir.name)

    def tearDown(self):
        self.dir.cleanup()

    def test_an_answer_shows_the_search_the_reading_the_query_and_the_checks(self):
        page = answer.ask("Yale enrollment", {}, self.log, DB, call=saved(yale_enrollment()))
        text = "\n".join(page["trace"])
        for part in ("What the search found:", "Read as: show one or more measures for one or more named schools",
                     "Schools or group: Yale", "Data read:", "Years: every year asked for is in the data.",
                     "Rows found: 1.", "Time:"):
            self.assertIn(part, text)
        self.assertNotIn("DRVEF", text)                                 # labels only: no table or variable names
        self.assertNotIn("ENRTOT", text)

    def test_a_decline_shows_its_trace_too(self):
        declined = reply(None, kind="decline", decline=dict(reason="outside IPEDS", closest=None))
        page = answer.ask("student loan default rate at usc", {}, self.log, DB, call=saved(declined))
        self.assertEqual(page["kind"], "decline")
        text = "\n".join(page["trace"])
        self.assertIn("What the search found:", text)
        self.assertIn("Not answered from the data", text)

    def test_a_button_has_a_trace_without_a_search(self):
        state = {}
        answer.ask("Yale enrollment", state, self.log, DB, call=saved(yale_enrollment()))
        page = answer.run_direct(state["history"][-1], state, self.log, DB, "[offer] again")
        self.assertTrue(any(x.startswith("Read as:") for x in page["trace"]))
        self.assertFalse(any(x.startswith("What the search found") for x in page["trace"]))


@unittest.skipUnless(config.LOCAL_DB.exists(), "local database not built")
class Page(unittest.TestCase):
    def setUp(self):
        from streamlit.testing.v1 import AppTest
        self.dir = tempfile.TemporaryDirectory()
        self.saved = config.LOG_DIR, interpret.call_api, summary.call_api
        config.LOG_DIR = Path(self.dir.name)
        interpret.call_api = lambda system, user, model, schema=None: saved(yale_enrollment())()
        summary.call_api = lambda system, user, model, on_text=None: ("The table shows the figure.", {"input_tokens": 1, "output_tokens": 1})
        self.at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=90)

    def tearDown(self):
        config.LOG_DIR, interpret.call_api, summary.call_api = self.saved
        self.dir.cleanup()

    def ask(self):
        self.at.run()
        next(b for b in self.at.button if b.label == "Ask & Analyze").click().run()
        self.at.chat_input[0].set_value("Yale enrollment").run()

    def test_an_answer_has_its_trace_and_feedback_and_no_stop_button_left(self):
        self.ask()
        self.assertFalse(self.at.exception)
        self.assertIn("How I got this answer", [e.label for e in self.at.expander])
        self.assertIn("Send feedback about the app", [e.label for e in self.at.expander])
        self.assertNotIn("Stop", [b.label for b in self.at.button])
        line = lines(self.dir.name, "questions.jsonl")[-1]
        self.assertEqual((line["who"], len(line["question_id"])), ("owner", 8))   # locally, the owner

    def test_the_tester_code_marks_the_owner_and_is_never_logged(self):
        with mock.patch.object(config, "HOSTED", True), mock.patch.object(config, "TESTER_CODE", "pa55-word"):
            self.at.query_params["tester"] = "pa55-word"
            self.ask()
            self.assertEqual(self.at.session_state["who"], "owner")
            self.assertNotIn("tester", self.at.query_params)
            other = type(self.at).from_file(str(ROOT / "app.py"), default_timeout=90)
            other.query_params["tester"] = "guess"
            other.run()
            self.assertEqual(other.session_state["who"], "user")
        logged = "".join(p.read_text(encoding="utf-8") for p in Path(self.dir.name).glob("*.jsonl"))
        self.assertIn('"who": "owner"', logged)
        self.assertNotIn("pa55-word", logged)



@unittest.skipUnless(config.LOCAL_DB.exists(), "local database not built")
class FeedbackBox(Page):
    """Owner order 2026-12-09: a thumb is confirmed at once; Send always confirms; No thanks closes the box and keeps
    the rating; the box closes at the next question; a comment attaches to the saved rating (one record)."""
    def thumb(self):
        self.ask()
        self.at.feedback[-1].set_value(1).run()

    def captions(self):
        return " ".join(c.value for c in self.at.caption)

    def ratings(self):
        return [r for r in lines(self.dir.name, "feedback.jsonl") if r.get("rating") and not r.get("update")]

    def form_button(self, label):
        return next(b for b in self.at.button if b.label == label)

    def test_thumb_only(self):
        self.thumb()
        self.assertFalse(self.at.exception)
        self.assertIn("Thanks, your rating was recorded.", self.captions())
        self.assertEqual([(r["rating"], r["comment"]) for r in self.ratings()], [("up", "")])
        self.assertTrue(self.at.text_area)                               # the comment box is offered

    def test_thumb_then_empty_send(self):
        self.thumb()
        self.form_button("Send").click().run()
        self.assertIn("Thanks for the feedback.", self.captions())
        self.assertFalse([t for t in self.at.text_area if t.label.startswith("Anything to add")])
        self.assertEqual(len(lines(self.dir.name, "feedback.jsonl")), 1)  # nothing more written

    def test_thumb_then_comment_and_send(self):
        self.thumb()
        next(t for t in self.at.text_area if t.label.startswith("Anything to add")).input("Clear answer")
        self.form_button("Send").click().run()
        self.assertIn("Thanks for the feedback.", self.captions())
        rows = lines(self.dir.name, "feedback.jsonl")
        self.assertEqual(len(self.ratings()), 1)                          # one rating, the comment attached to it
        self.assertEqual((rows[-1]["update"], rows[-1]["comment"], rows[-1]["question_id"]),
                         (True, "Clear answer", rows[0]["question_id"]))

    def test_thumb_then_no_thanks(self):
        self.thumb()
        self.form_button("No thanks").click().run()
        self.assertIn("Thanks, your rating was recorded.", self.captions())
        self.assertFalse([t for t in self.at.text_area if t.label.startswith("Anything to add")])
        self.assertEqual([r["rating"] for r in self.ratings()], ["up"])

    def test_thumb_then_a_new_question_closes_the_box(self):
        self.thumb()
        self.at.chat_input[0].set_value("Yale enrollment again").run()
        self.assertFalse(self.at.exception)
        self.assertFalse([t for t in self.at.text_area if t.label.startswith("Anything to add")])
        self.assertEqual([r["rating"] for r in self.ratings()], ["up"])

    def test_the_other_thumb_changes_the_same_record(self):
        self.thumb()
        self.at.feedback[-1].set_value(0).run()
        self.assertEqual(len(self.ratings()), 1)
        self.assertEqual(lines(self.dir.name, "feedback.jsonl")[-1]["rating"], "down")


class SheetUpdate(unittest.TestCase):
    def test_a_comment_changes_the_rating_row_not_a_new_one(self):
        class Sheet:
            def __init__(self):
                self.rows = [list(logmod.FEEDBACK_COLUMNS), ["t", "q1", "user", "Q", "I", "up", "", "v"]]
            def col_values(self, n):
                return [r[n - 1] for r in self.rows]
            def update_cell(self, r, c, v):
                self.rows[r - 1][c - 1] = v
            def append_row(self, values, **k):
                self.rows.append(values)
        sheet = Sheet()
        with mock.patch.object(logmod, "open_sheet", lambda tab, wanted: (sheet, list(logmod.FEEDBACK_COLUMNS))):
            logmod.sheet_update("q1", dict(comment="Clear"), {}, "feedback", logmod.FEEDBACK_COLUMNS).join()
            logmod.sheet_update("q2", dict(comment="New"), dict(question_id="q2", comment="New"), "feedback",
                                logmod.FEEDBACK_COLUMNS).join()
        self.assertEqual(sheet.rows[1][6], "Clear")
        self.assertEqual(len(sheet.rows), 3)                             # q2 had no row: added whole
        self.assertEqual(sheet.rows[2][1], "q2")


if __name__ == "__main__":
    unittest.main()
