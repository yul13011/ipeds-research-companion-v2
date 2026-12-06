"""Tests for Stage 3, the question path. No test calls the API: every model reply is a saved file in
tests/replies/ or is written here. Logs go to a temporary folder, never the shared log.

Run:  python -m unittest discover -s tests -v
"""
import json
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config
from latest import latest_only  # the tests' own expected figures use the latest year only
from path import answer, interpret, request as rq, shortlist, show
from path.log import Log

DB = config.LOCAL_DB.as_posix()
REPLIES = Path(__file__).with_name("replies")


def req(op, **parts):
    r = rq.empty(op)
    r.update(parts)
    return r


def M(i, row=()):
    return dict(id=i, row=[dict(column=c, code=v) for c, v in row])


def S(name, i):
    return dict(name=name, id=i)


def reply_request(r):
    return dict(kind="request", request=r, edit=None, options=[], chosen=[], decline=None)


def saved(call_reply):
    """A stand-in for the API call that returns a fixed reply."""
    return lambda system, user, model, schema=None: (json.dumps(call_reply), {"input_tokens": 1000, "output_tokens": 100})


class Request(unittest.TestCase):
    def test_period_patterns_fill_from_the_release_year(self):
        self.assertEqual(rq.fill_years("July 1, {Y-1} - June 30, {Y}", 2024), "July 1, 2023 - June 30, 2024")
        self.assertEqual(rq.fill_years("Academic year {Y}-{Y+1:yy}", 2015), "Academic year 2015-16")
        self.assertEqual(rq.fill_years("{Y-1}-{Y:yy}", 2000), "1999-00")
        self.assertEqual(rq.fill_years("Fall 2024", 2015), "Fall 2024")            # no pattern words: unchanged
        self.assertIsNone(rq.fill_years(None, 2024))

    def setUp(self):
        self.base = req("schools", measures=[M("DRVGR.GBA6RTT")], schools=[S("RIT", 195003), S("WPI", 168421)])

    def test_a_follow_up_is_always_a_complete_request(self):
        """Change A (owner decision 2026-12-02, 9.2): the reply format has no edit kind and no list of changes; the
        model writes the whole request each turn, and code merges nothing."""
        schema = rq.REPLY_SCHEMA["properties"]
        self.assertNotIn("edit", schema["kind"]["enum"])
        self.assertNotIn("changes", schema)
        self.assertFalse(hasattr(rq, "apply_edit"))
        request = schema["requests"]["items"]["properties"]
        self.assertEqual(request["schools_shown"]["enum"], ["", "each", "total", "average"])
        self.assertEqual(request["years_shown"]["enum"], ["", "one", "each", "sum", "average", "change"])

    TAGS = {"M1": ("measures", "DRVADM.DVADM01"), "M2": ("measures", "EFA.EFTOTLT"), "S1": ("schools", 130794),
            "G1": ("groups", "State: Ohio"), "R1": ("rows", ("EFA", "EFALEVEL", "2")), "B1": ("sets", ("By gender", "EFA")),
            "T1": ("readings", ("ranking guard", "Include all schools")), "O1": ("outside", "Loan default rates")}

    def test_schema_stays_within_the_api_limit(self):
        """The API allows at most 16 fields that can be empty (union-typed); the tag ranges are fixed."""
        text = json.dumps(rq.REPLY_SCHEMA)
        self.assertLessEqual(text.count('"anyOf"'), 16)
        self.assertNotIn('"none"', text.lower())
        self.assertIn('"M64"', text)
        self.assertNotIn('"M65"', text)

    def test_tag_not_on_the_shortlist_is_reported(self):
        wire = dict(label="", operation="schools", measures=[dict(measure="M40", row=[])], schools=[], groups=[], peers_of=None,
                    conditions=[], breakdown=None, split_by=None, sort=None, year=dict(stated=None, kind=None), topic=None,
                    outside=None, readings=[])
        reply = rq.from_wire(dict(kind="request", requests=[wire], changes=[], chosen=[], decline=None), self.TAGS)
        self.assertEqual(reply["unknown_tags"], ["M40"])

    def test_tags_map_back_to_ids(self):
        wire = dict(label="", operation="breakdown", measures=[dict(measure="M2", row=["R1"])], schools=[dict(name="Yale", school="S1"),
                    dict(name="Somewhere", school=None)], groups=["G1"], peers_of=None, conditions=[], breakdown=dict(set="B1", fixed=[]),
                    split_by=None, sort=None, year=dict(stated=None, kind=None), topic=None, outside=None, readings=["T1"])
        r = rq.request_from_wire(wire, self.TAGS)
        self.assertEqual(r["measures"], [M("EFA.EFTOTLT", [("EFALEVEL", "2")])])
        self.assertEqual([s["id"] for s in r["schools"]], [130794, None])
        self.assertEqual((r["groups"], r["breakdown"]["set"], r["readings"]),
                         (["State: Ohio"], "By gender", [dict(term="ranking guard", reading="Include all schools")]))
        self.assertEqual(rq.request_from_wire(dict(wire, outside="O1", measures=[]), self.TAGS)["topic"], "Loan default rates")
        back = rq.to_wire(r, self.TAGS)
        self.assertEqual((back["measures"][0]["measure"], back["schools"][0]["school"], back["groups"]), ("M2", "S1", ["G1"]))
        reply = rq.from_wire(dict(kind="options", requests=[dict(wire, label="A"), dict(wire, label="B")], changes=[],
                                  chosen=[], decline=None), self.TAGS)
        self.assertEqual([o["label"] for o in reply["options"]], ["A", "B"])

    def test_request_shape_appears_once_in_the_reply_shape(self):
        self.assertEqual(json.dumps(rq.REPLY_SCHEMA).count('"peers_of": {'), 1)

    def test_schema_is_strict_everywhere(self):
        def walk(node):
            if isinstance(node, dict):
                if node.get("type") == "object":
                    self.assertFalse(node["additionalProperties"])
                    self.assertEqual(sorted(node["required"]), sorted(node["properties"]))
                for v in node.values():
                    walk(v)
            elif isinstance(node, list):
                for v in node:
                    walk(v)
        walk(rq.REPLY_SCHEMA)


@unittest.skipUnless(config.LOCAL_DB.exists(), "local database not built")
class Shortlist(unittest.TestCase):
    def test_finds_schools_groups_and_measures(self):
        s = shortlist.shortlist("Which public four-year colleges in Texas have the highest retention rate?", DB)
        self.assertIn("State: Texas", [g["name"] for g in s["groups"]])
        self.assertIn("Public, 4-year or above", [g["name"] for g in s["groups"]])
        self.assertIn("EFD.RET_PCF", [m["id"] for m in s["measures"]])
        s = shortlist.shortlist("Compare RIT, WPI and FRCC", DB)
        self.assertLessEqual({195003, 168421, 127200}, {x["id"] for x in s["schools"]})        # by IPEDS alias

    def test_measures_set_up_come_first(self):
        s = shortlist.shortlist("What was Yale's admission rate?", DB)
        flags = [m["set_up"] for m in s["measures"] if not m.get("retired")]
        self.assertLessEqual(flags.count(False), shortlist.NOT_SET_UP)
        self.assertLessEqual(sum(bool(m.get("retired")) for m in s["measures"]), shortlist.RETIRED)
        self.assertIn("DRVADM.DVADM01", [m["id"] for m in s["measures"]])

    def test_a_matched_term_brings_its_measures(self):
        s = shortlist.shortlist("How many faculty does Yale have?", DB)
        self.assertIn("EAP.EAPTOT", [m["id"] for m in s["measures"]])
        faculty = next(t for t in s["terms"] if t["term"] == "faculty")
        self.assertEqual(faculty["always_ask"], "yes")

    def test_previous_request_is_carried(self):
        earlier = req("schools", measures=[M("DRVGR.GBA6RTT")], schools=[S("RIT", 195003)], groups=["State: Ohio"],
                      readings=[dict(term="graduation rate", reading="Bachelor's degree within six years")])
        s = shortlist.shortlist("add Northeastern", DB, [earlier])
        ids = shortlist.ids(s)
        self.assertLessEqual(rq.used_ids(earlier)["measure"], ids["measure"])
        self.assertIn(195003, ids["school"])
        self.assertIn("State: Ohio", ids["group"])
        self.assertIn(("graduation rate", "Bachelor's degree within six years"), ids["reading"])


@unittest.skipUnless(config.LOCAL_DB.exists(), "local database not built")
class Interpret(unittest.TestCase):
    def setUp(self):
        self.short = shortlist.shortlist("What was Yale's admission rate?", DB)
        self.good = reply_request(req("schools", measures=[M("DRVADM.DVADM01")], schools=[S("Yale", 130794)]))

    def test_one_retry_then_a_plain_failure(self):
        replies = iter(["not json", json.dumps(self.good)])
        reply, meta = interpret.interpret("q", self.short, call=lambda s, u, m, x=None: (next(replies), {"input_tokens": 10, "output_tokens": 5}))
        self.assertEqual((reply, meta["attempts"], meta["error"]), (self.good, 2, None))
        reply, meta = interpret.interpret("q", self.short, call=lambda s, u, m, x=None: ("{}", {"input_tokens": 10, "output_tokens": 5}))
        self.assertIsNone(reply)
        self.assertEqual(meta["attempts"], 2)
        self.assertIn("KeyError", meta["error"])

    def test_reply_missing_its_part_is_retried(self):
        broken = dict(self.good, request=None)
        reply, meta = interpret.interpret("q", self.short, call=saved(broken))
        self.assertIsNone(reply)
        self.assertIn("without its request", meta["error"])

    def test_prompt_shows_the_shortlist_only(self):
        seen = {}
        def call(system, user, model, schema=None):
            seen["text"] = system + user
            seen["schema"] = schema
            return json.dumps(self.good), {"input_tokens": 1000, "output_tokens": 100}
        _, meta = interpret.interpret("What was Yale's admission rate?", self.short, call=call, model="claude-haiku-5-5")
        self.assertIn("Percent admitted, total", seen["text"])
        self.assertNotIn("DRVADM.DVADM01", seen["text"])                   # tags, not IDs
        self.assertEqual(seen["schema"], rq.REPLY_SCHEMA)                  # the same shape for every question
        # the instructions' strict cap (owner decision 2026-12-03); the shortlist is measured across runs instead
        # (scripts/prompt_size.py), never on one question
        self.assertLessEqual(len(interpret.INSTRUCTIONS.split()), interpret.INSTRUCTION_WORDS)
        self.assertAlmostEqual(meta["cost_usd"], (1000 * 0.10 + 100 * 0.50) / 1e6)


@unittest.skipUnless(config.LOCAL_DB.exists(), "local database not built")
class Path_(unittest.TestCase):
    """The whole path, from saved replies to the page, checked against figures computed here from the data."""

    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.TemporaryDirectory()
        cls.log = Log(cls.dir.name)
        cls.db = latest_only(sqlite3.connect(f"file:{DB}?mode=ro", uri=True))

    @classmethod
    def tearDownClass(cls):
        cls.db.close()
        cls.dir.cleanup()

    def v(self, sql, *args):
        return self.db.execute(sql, args).fetchone()[0]

    def ask(self, question, reply, state=None):
        state = {} if state is None else state
        return answer.ask(question, state, self.log, call=saved(reply)), state

    def saved_case(self, name, state=None):
        case = json.loads((REPLIES / f"{name}.json").read_text(encoding="utf-8"))
        return self.ask(case["question"], case["reply"], state)

    def column(self, page, name):
        i = page["table"]["columns"].index(name)
        return [r[i] for r in page["table"]["rows"]]

    # ---- the nine questions of the design note
    def test_a_lookup(self):
        page, _ = self.saved_case("a_yale_admission")
        self.assertEqual(page["table"]["rows"], [["Yale University", f"{self.v('SELECT DVADM01 FROM DRVADM WHERE UNITID=130794')}%"]])
        self.assertIn("Fall 2024", page["interpreted"])
        self.assertIn("provisional", page["warnings"][0])

    def test_b_compare_and_i_add_a_school(self):
        page, state = self.saved_case("b_compare_grad")
        expected = [f"{self.v('SELECT GBA6RTT FROM DRVGR WHERE UNITID=?', u)}%" for u in (195003, 168421, 212054)]
        self.assertEqual([r[1] for r in page["table"]["rows"]], expected)
        page, _ = self.saved_case("i_add_northeastern", state)
        self.assertEqual([r[0] for r in page["table"]["rows"]][-1], "Northeastern University")
        self.assertEqual(len(page["table"]["rows"]), 4)

    def test_c_rank_with_the_guard(self):
        page, _ = self.saved_case("c_rank_retention")
        self.assertEqual(page["table"]["rows"][0][1], "The University of Texas at Austin")
        self.assertEqual(len(page["table"]["rows"]), 10)
        self.assertTrue(all(int(r[4].replace(",", "")) >= 30 for r in page["table"]["rows"]))
        self.assertIn("fewer than 30 in the denominator", page["notes"][0])
        self.assertIn("top 10", page["interpreted"])

    def test_d_breakdown_stored_as_columns(self):
        page, _ = self.saved_case("d_yale_race")
        rows = {r[0]: int(r[1].replace(",", "")) for r in page["table"]["rows"]}
        self.assertEqual(rows.pop("Total"), 6814)
        self.assertEqual(sum(rows.values()), 6814)
        self.assertEqual(len(rows), 9)

    def test_e_group_rate_from_counts(self):
        page, _ = self.saved_case("e_group_grad")
        members = ("(SELECT unitid FROM group_membership WHERE group_name='Public, 2-year' AND unitid IN "
                   "(SELECT unitid FROM group_membership WHERE group_name='National universe'))")
        num = self.v(f"SELECT SUM(a.GRTOTLT) FROM GR a JOIN GR b USING (UNITID) WHERE a.GRTYPE=30 AND b.GRTYPE=29 "
                     f"AND a.GRTOTLT IS NOT NULL AND b.GRTOTLT > 0 AND a.UNITID IN {members}")
        den = self.v(f"SELECT SUM(b.GRTOTLT) FROM GR a JOIN GR b USING (UNITID) WHERE a.GRTYPE=30 AND b.GRTYPE=29 "
                     f"AND a.GRTOTLT IS NOT NULL AND b.GRTOTLT > 0 AND a.UNITID IN {members}")
        self.assertEqual(page["table"]["rows"][0][1], f"{100 * num / den:.1f}%")
        self.assertEqual(page["counts"]["rows"][0][1:], [f"{num:,}", f"{den:,}"])
        self.assertIn("bachelor's degrees are classified by IPEDS as four-year", " ".join(page["warnings"]))
        self.assertIn("students who entered in fall 2021, status as of August 31, 2024", page["interpreted"])
        self.assertIn("limited to the national universe", page["interpreted"])

    def test_f_breakdown_with_a_changed_fixed_value(self):
        page, _ = self.saved_case("f_yale_degrees_field")
        rows = {r[0]: int(r[1].replace(",", "")) for r in page["table"]["rows"]}
        total = self.v("SELECT CTOTALT FROM C_A WHERE unitid=130794 AND AWLEVEL=5 AND MAJORNUM=1 AND CIPCODE='99'")
        self.assertEqual(rows.pop("Total"), total)
        self.assertEqual(sum(rows.values()), total)
        self.assertIn("Bachelor's degree", page["interpreted"])

    def test_g_school_against_its_peers(self):
        page, _ = self.saved_case("g_frcc_peers")
        self.assertIn("own IPEDS comparison group (36 schools)", page["interpreted"])
        self.assertEqual(page["counts"]["rows"][0], ["Front Range Community College", "Full-time retention rate, 2024", "1", "1"])
        self.assertIn("rests on 1 students, fewer than 30", " ".join(page["warnings"]))     # shown, not hidden

    def test_h_data_not_in_ipeds(self):
        page, _ = self.saved_case("h_ai_policies")
        self.assertEqual(page["message"], "IPEDS has no data on AI policies.")       # no pointer invented

    # ---- rules
    def test_tag_off_the_shortlist_is_a_wrong_reading(self):
        wire = dict(label="", operation="schools", measures=[dict(measure="M64", row=[])], schools=[dict(name="Yale", school="S1")],
                    groups=[], peers_of=None, conditions=[], breakdown=None, split_by=None, sort=None,
                    year=dict(stated=None, kind=None), topic=None, outside=None, readings=[])
        page, _ = self.ask("What was Yale's admission rate?", dict(kind="request", requests=[wire], changes=[], chosen=[], decline=None))
        self.assertEqual(page["kind"], "wrong_reading")

    def test_name_not_on_the_shortlist_is_a_wrong_reading(self):
        page, _ = self.ask("What was Yale's admission rate?",
                           reply_request(req("schools", measures=[M("SFA.UPGRNTP")], schools=[S("Yale", 130794)])))
        self.assertEqual(page["kind"], "wrong_reading")
        last = json.loads((Path(self.dir.name) / "questions.jsonl").read_text(encoding="utf-8").splitlines()[-1])
        self.assertEqual(last["outcome"], "wrong_reading")
        self.assertIn("SFA.UPGRNTP", json.dumps(last["detail"]))
        self.assertIn("DRVADM.DVADM01", last["shortlist"].values())             # the shortlist is logged, tag by tag

    def test_log_lines_carry_the_conversation_and_turn(self):
        wrong = reply_request(req("schools", measures=[M("SFA.UPGRNTP")], schools=[S("Yale", 130794)]))
        state = {}
        self.ask("What was Yale's admission rate?", wrong, state)
        self.ask("What was Yale's admission rate?", wrong, state)
        self.ask("What was Yale's admission rate?", wrong, {})                  # a new conversation
        rows = [json.loads(x) for x in (Path(self.dir.name) / "questions.jsonl").read_text(encoding="utf-8").splitlines()[-3:]]
        self.assertEqual([r["turn"] for r in rows], [1, 2, 1])
        self.assertEqual(rows[0]["conversation"], rows[1]["conversation"])
        self.assertNotEqual(rows[1]["conversation"], rows[2]["conversation"])

    def test_unclear_school_opens_the_picker(self):
        state = {}
        page, _ = self.ask("How many degrees did Marian University award?",
                           reply_request(req("schools", measures=[M("DRVC.BASDEG")], schools=[S("Marian University", None)])), state)
        self.assertEqual(page["kind"], "picker")
        self.assertGreaterEqual(sum("Marian University" in label for _, label in page["candidates"]), 2)
        unitid = page["candidates"][0][0]
        page = answer.pick_school(unitid, state, self.log)
        self.assertEqual(page["kind"], "answer")

    def test_always_ask_term_and_option_buttons(self):
        state = {}
        page, _ = self.ask("How many faculty does Yale have?",
                           reply_request(req("schools", measures=[M("EAP.EAPTOT")], schools=[S("Yale", 130794)])), state)
        self.assertEqual((page["kind"], page["options"]), ("clarify", ["Instructional staff", "All staff with faculty status"]))
        page = answer.choose(0, dict(state), self.log)                       # a button runs the option directly
        self.assertEqual(page["table"]["columns"], ["School", "Total", "Full-time", "Part-time"])
        self.assertEqual(page["table"]["rows"][0][1:], ["3,800", "2,995", "805"])
        self.assertIn("Counts include medical school staff", page["interpreted"])
        typed = dict(kind="choose", request=None, edit=None, options=[], chosen=[1], decline=None)
        page, _ = self.ask("the second one", typed, state)                   # a typed reply is matched to the options
        self.assertEqual(page["table"]["rows"][0][1], "5,735")

    def test_mixed_levels_ask_and_split(self):
        state = {}
        page, _ = self.ask("What is the graduation rate in Ohio?",
                           reply_request(req("group", measures=[M("DRVGR.GRRTTOT")], groups=["State: Ohio"])), state)
        self.assertEqual(page["kind"], "clarify")
        self.assertEqual(page["options"], ["Four-year schools only", "Two-year schools only", "Both shown separately"])
        page = answer.choose(2, state, self.log)
        self.assertEqual(len(page["table"]["rows"]), 2)
        self.assertTrue(page["table"]["rows"][0][0].startswith("Four or more years"))

    def test_year_outside_the_data_is_declined_and_logged(self):
        page, _ = self.ask("Yale's admission rate in 2015",
                           reply_request(req("schools", measures=[M("DRVADM.DVADM01")], schools=[S("Yale", 130794)],
                                             year=dict(stated="2015", kind=None))))
        self.assertEqual(page["kind"], "decline")
        self.assertIn("for Academic year Fall 2024 only, so I can't show 2015", page["message"])
        last = json.loads((Path(self.dir.name) / "declines.jsonl").read_text(encoding="utf-8").splitlines()[-1])
        self.assertEqual(last["missing"], "years")

    def test_average_with_no_rate_row_is_declined_for_a_group(self):
        page, _ = self.ask("Average federal loan at private colleges",
                           reply_request(req("group", measures=[M("SFA.UFLOANA")], groups=["Private not-for-profit"])))
        self.assertEqual(page["kind"], "decline")
        self.assertIn("Instead, I can show each school's figure, ranked.", page["message"])

    def test_group_average_from_counts(self):
        page, _ = self.ask("What is the average Pell grant?", reply_request(req("group", measures=[M("SFA.UPGRNTA")])))
        self.assertEqual(page["table"]["rows"][0][1], "$5,300")             # NCES 5,300
        self.assertIn("national universe", page["interpreted"])

    def test_finance_is_split_by_reporting_form(self):
        page, _ = self.ask("Core expenses per FTE student nationally",
                           reply_request(req("group", measures=[M("rate:Core expenses per FTE student")])))
        self.assertEqual(len(page["table"]["rows"]), 3)
        self.assertEqual(page["table"]["rows"][0][1], "$32,973")
        self.assertIn("different accounting standards", page["interpreted"])

    def test_group_total_is_a_sum(self):
        page, _ = self.ask("Total fall enrollment", reply_request(req("group", measures=[M("DRVEF.ENRTOT")])))
        expected = self.v("SELECT SUM(ENRTOT) FROM DRVEF WHERE UNITID IN (SELECT unitid FROM group_membership "
                          "WHERE group_name='National universe')")
        self.assertEqual(page["table"]["rows"][0][1], f"{expected:,}")

    def test_declined_group(self):
        page, _ = self.ask("Graduation rate at women's colleges",
                           reply_request(req("group", measures=[M("DRVGR.GRRTTOT")], groups=["women's colleges"])))
        self.assertEqual(page["kind"], "decline")
        self.assertTrue(page["message"].startswith("IPEDS has no flag for this group."))

    def test_data_exists_yes_and_not_set_up(self):
        page, _ = self.ask("Do you have data on admission rates?",
                           reply_request(req("data_exists", measures=[M("DRVADM.DVADM01")], topic="admission rates")))
        self.assertTrue(page["message"].startswith("Yes."))
        page, _ = self.ask("Do you have data on calendar systems?",
                           reply_request(req("data_exists", measures=[M("IC.CALSYS")], topic="calendar systems")))
        self.assertTrue(page["message"].startswith("Yes."))                    # set up in part 5b2

    def test_edits_now_for_texas_rank_them_break_down(self):
        """Change A: each follow-up is a complete request, run as written."""
        state = {}
        self.ask("Fall enrollment in Ohio", reply_request(req("group", measures=[M("DRVEF.ENRTOT")], groups=["State: Ohio"])), state)
        page, _ = self.ask("now for Texas", reply_request(req("group", measures=[M("DRVEF.ENRTOT")], groups=["State: Texas"])), state)
        self.assertIn("Texas", page["interpreted"])
        page, _ = self.ask("rank them", reply_request(req("rank", measures=[M("DRVEF.ENRTOT")], groups=["State: Texas"])), state)
        self.assertEqual(page["table"]["columns"][:2], ["Rank", "School"])
        undergraduates = [M("EFA.EFTOTLT", [("EFALEVEL", "2")])]
        self.ask("Yale undergraduates", reply_request(req("schools", measures=undergraduates, schools=[S("Yale", 130794)])), state)
        page, _ = self.ask("break that down by gender", reply_request(req("breakdown", measures=undergraduates, schools=[S("Yale", 130794)],
                                                                          breakdown=dict(set="By gender", fixed=[]))), state)
        rows = {r[0]: r[1] for r in page["table"]["rows"]}
        self.assertEqual(rows["Total"], "6,814")

    def test_cohort_period_from_offsets(self):
        page, _ = self.saved_case("b_compare_grad")
        self.assertIn("students who entered in fall 2018, status as of August 31, 2024", page["interpreted"])
        two_year = self.v("SELECT UNITID FROM directory WHERE ICLEVEL=2 AND UNITID IN (SELECT UNITID FROM DRVGR WHERE GRRTTOT IS NOT NULL) LIMIT 1")
        name = self.v("SELECT INSTNM FROM directory WHERE UNITID=?", two_year)
        page, _ = self.ask(f"Graduation rate at Yale and {name}", reply_request(req(
            "schools", measures=[M("DRVGR.GRRTTOT")], schools=[S("Yale", 130794), S(name, two_year)],
            readings=[dict(term="graduation rate", reading="Total cohort within 150% of normal time")])))
        self.assertIn("fall 2018 (four or more years schools) or fall 2021 (at least 2 but less than 4 years schools)",
                      page["interpreted"])

    def test_universe_applies_to_every_group_figure_unless_asked(self):
        count = lambda page: int(page["table"]["rows"][0][1].replace(",", ""))
        page, _ = self.ask("How many public two-year colleges are there?",
                           reply_request(req("count_schools", groups=["Public, 2-year"])))
        inside = count(page)
        self.assertEqual(inside, self.v("SELECT COUNT(*) FROM group_membership a JOIN group_membership b USING (unitid) "
                                        "WHERE a.group_name='Public, 2-year' AND b.group_name='National universe'"))
        self.assertIn("limited to the national universe", page["interpreted"])
        page, _ = self.ask("How many public two-year colleges are there, all institutions?",
                           reply_request(req("count_schools", groups=["Public, 2-year"],
                                             readings=[dict(term="national universe", reading="All institutions")])))
        self.assertEqual(count(page), self.v("SELECT COUNT(*) FROM group_membership WHERE group_name='Public, 2-year'"))
        self.assertGreater(count(page), inside)

    def test_word_notes_move_to_definitions(self):
        page, _ = self.saved_case("c_rank_retention")
        self.assertNotIn("State schools", page["interpreted"])
        self.assertIn('"State schools" and "public universities" mean public four-year.', page["definitions"][0]["notes"])

    def test_plain_names_and_user_facing_statements(self):
        page, _ = self.saved_case("d_yale_race")
        self.assertTrue(page["interpreted"].startswith("Fall enrollment, All students, Undergraduate total"))
        statements = [s for (s,) in self.db.execute("SELECT DISTINCT statement FROM dict_terms WHERE statement IS NOT NULL")]
        self.assertFalse([s for s in statements if s.startswith("State ")])          # no instructions to the app left
        shown = {}                                                              # every name shown for two or more
        for t, v, name in self.db.execute('SELECT "table", variable, shown_name FROM dict_measures'):   # measures, after
            shown.setdefault(" ".join((name or "").lower().split()), []).append(f"{t}.{v}")   # the subjects, is listed
        clashing = {n for n, ms in shown.items() if len(ms) > 1}
        self.assertEqual(clashing, {n for (n,) in self.db.execute("SELECT name FROM main.name_clashes")})

    def test_tests_never_write_to_the_shared_log(self):
        shared = config.LOG_DIR
        before = {p.name: p.stat().st_size for p in shared.glob("*.jsonl")} if shared.exists() else {}
        self.ask("What was Yale's admission rate?",
                 reply_request(req("schools", measures=[M("DRVADM.DVADM01")], schools=[S("Yale", 130794)])))
        after = {p.name: p.stat().st_size for p in shared.glob("*.jsonl")} if shared.exists() else {}
        self.assertEqual(before, after)


@unittest.skipUnless(config.LOCAL_DB.exists(), "local database not built")
class RealReplies(unittest.TestCase):
    """What the model actually returned in the live smoke test of 2026-11-16 (tests/replies/real_*.json), replayed.
    Where the old format let the model write something tags now rule out, the file keeps both."""

    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.TemporaryDirectory()
        cls.log = Log(cls.dir.name)
        cls.states = {}

    @classmethod
    def tearDownClass(cls):
        cls.dir.cleanup()

    def run_case(self, name):
        case = json.loads((REPLIES / f"real_{name}.json").read_text(encoding="utf-8"))
        state = self.states.setdefault(name, {}) if not case.get("after") else self.states[case["after"].replace("real_", "")]
        page = answer.ask(case["question"], state, self.log, call=saved(case["reply"]))
        self.assertEqual(page["kind"], case["expect"], name)
        return page

    def test_all_nine(self):
        for name in ["a_yale_admission", "b_compare_grad", "c_rank_retention", "e_group_grad", "f_yale_degrees_field",
                     "g_frcc_peers", "h_ai_policies", "i_add_northeastern"]:
            self.run_case(name)

    def test_d_summary_measure_switches_to_the_detailed_one(self):
        page = self.run_case("d_yale_race")                         # the model chose undergraduate enrollment, DRVEF.EFUG
        rows = {r[0]: r[1] for r in page["table"]["rows"]}
        self.assertEqual(rows["Total"], "6,814")
        self.assertIn("Undergraduate enrollment has no breakdown of its own, so it is broken down using Fall enrollment, "
                      "All students, Undergraduate total", page["interpreted"])


    def run_second(self, name):
        case = json.loads((REPLIES / f"real2_{name}.json").read_text(encoding="utf-8"))
        return answer.ask(case["question"], {}, self.log, call=saved(case["reply"]))

    def test_d2_reading_then_switch_keeps_the_detailed_measure(self):
        """Live reply: undergraduate enrollment (summary), the race set and the reading 'Undergraduate fall enrollment'."""
        page = self.run_second("d_yale_race")
        self.assertEqual(page["kind"], "answer")
        self.assertEqual({r[0]: r[1] for r in page["table"]["rows"]}["Total"], "6,814")
        self.assertIn("broken down using Fall enrollment, All students, Undergraduate total", page["interpreted"])

    def test_f2_switch_keeps_the_bachelors_level(self):
        """Live reply: bachelor's degrees (summary) with the field breakdown; the set's default level must not win."""
        page = self.run_second("f_yale_degrees_field")
        rows = {r[0]: int(r[1].replace(",", "")) for r in page["table"]["rows"]}
        db = latest_only(sqlite3.connect(f"file:{DB}?mode=ro", uri=True))
        bachelors = db.execute("SELECT CTOTALT FROM C_A WHERE unitid=130794 AND AWLEVEL=5 AND MAJORNUM=1 AND CIPCODE='99'").fetchone()[0]
        db.close()
        self.assertEqual(rows.pop("Total"), bachelors)
        self.assertEqual(sum(rows.values()), bachelors)
        self.assertNotIn("Degrees total", page["interpreted"])


    def test_flagged_school_gets_the_related_campus_note(self):
        page = answer.ask("Southern University and A & M College enrollment", {}, self.log, call=saved(reply_request(req(
            "schools", measures=[M("DRVEF.ENRTOT")], schools=[S("Southern University and A & M College", 160621)]))))
        self.assertIn("together with its related campuses: Southern University Law Center", " ".join(page["warnings"]))
        page = answer.ask("Southern University Law Center enrollment", {}, self.log, call=saved(reply_request(req(
            "schools", measures=[M("DRVEF.ENRTOT")], schools=[S("Southern University Law Center", 440916)]))))
        self.assertIn("with its parent campus, Southern University and A & M College", " ".join(page["warnings"]))


class Precedence(unittest.TestCase):
    def test_first_layer_wins_and_defaults_only_fill(self):
        from path.resolve import first_present
        self.assertEqual(first_present({"awlevel": "5"}, {"AWLEVEL": "12", "MAJORNUM": "1"}, {"CIPCODE": "99", "MAJORNUM": "2"}),
                         {"AWLEVEL": "5", "MAJORNUM": "1", "CIPCODE": "99"})


class ChangeOrder1121(unittest.TestCase):
    """The change order of 2026-11-21: defects A to F, net-price group averages, state-or-school names, categories."""

    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.TemporaryDirectory()
        cls.log = Log(cls.dir.name)
        cls.db = latest_only(sqlite3.connect(f"file:{DB}?mode=ro", uri=True))
        cls.NET = [M("COST2_NETPRICE.NPIST2"), M("COST2_NETPRICE.NPGRN2")]
        cls.READ = [dict(term="net price", reading="Students awarded grant or scholarship aid")]

    @classmethod
    def tearDownClass(cls):
        cls.db.close()
        cls.dir.cleanup()

    def ask(self, question, reply, state=None):
        return answer.ask(question, {} if state is None else state, self.log, call=saved(reply))

    def members(self, group):
        return {u for (u,) in self.db.execute("SELECT unitid FROM group_membership WHERE group_name=?", (group,))}

    def test_a_net_price_ranking_uses_the_measure_for_each_kind_of_school(self):
        page = self.ask("Compare net price for grant-aided students across the Ivy League",
                        reply_request(req("rank", measures=self.NET, groups=["Ivy League"], readings=self.READ)))
        self.assertEqual(len(page["table"]["rows"]), 8)                     # was empty: the public column was ranked

    def test_a_empty_ranking_says_so(self):
        page = self.ask("Rank administrative units by enrollment",
                        reply_request(req("rank", measures=[M("DRVEF.ENRTOT")], groups=["Administrative Unit"])))
        self.assertEqual(page["table"]["rows"], [])
        self.assertTrue(any(n.startswith("No school in") for n in page["notes"]))

    def test_net_price_group_average_is_weighted_by_the_cohort(self):
        page = self.ask("Average net price for grant-aided students in the Ivy League",
                        reply_request(req("group", measures=self.NET, groups=["Ivy League"], readings=self.READ)))
        ivy = self.members("Ivy League")
        rows = self.db.execute("SELECT n.NPGRN2, c.GRNTN2 FROM COST2_NETPRICE n JOIN COST2_FINANCIALAID c USING (UNITID, year) "
                               "WHERE n.NPGRN2 IS NOT NULL AND c.GRNTN2 > 0 AND n.UNITID IN (%s)" % ",".join(map(str, ivy))).fetchall()
        expected = sum(a * b for a, b in rows) / sum(b for _, b in rows)
        self.assertEqual(len(page["table"]["rows"]), 1)                     # all private: one figure
        self.assertEqual(page["table"]["rows"][0][1], show.fmt((expected, "average")))

    def test_net_price_group_mixing_public_and_private_is_split_with_a_statement(self):
        page = self.ask("Average net price for grant-aided students in Ohio",
                        reply_request(req("group", measures=self.NET, groups=["State: Ohio"], readings=self.READ)))
        labels = [r[0] for r in page["table"]["rows"]]
        self.assertEqual(len(labels), 2)
        self.assertTrue(any("(Public)" in x for x in labels) and any("(Private, nonprofit or for-profit)" in x for x in labels))
        self.assertIn("kind of school", page["interpreted"])

    def test_b_topic_outside_ipeds_has_no_empty_table(self):
        page = self.ask("Any variable that shows economic mobility", reply_request(req(
            "data_exists", topic="Earnings after graduation; return on investment; economic mobility")))
        self.assertEqual(page["table"]["columns"], [])
        self.assertIn("College Scorecard", page["message"])

    def test_c_level_check_covers_the_named_schools(self):
        names = [S("Worcester Polytechnic Institute", 168421), S("Case Western Reserve University", 201645),
                 S("Drexel University", 212054)]
        page = self.ask("Graduation rate at Worcester Polytechnic Institute, Case Western Reserve University and Drexel University",
                        reply_request(req("school_vs_group", measures=[M("DRVGR.GBA6RTT")], schools=names)))
        self.assertNotEqual(page["kind"], "clarify")                        # all four-year: no level question

    def test_d_rate_from_counts_is_shown_as_a_percent(self):
        page = self.ask("Award within eight years, Outcome Measures, national",
                        reply_request(req("group", measures=[M("rate:Award within eight years (Outcome Measures)")])))
        self.assertEqual(page["table"]["rows"][0][1], "47.3%")              # NCES 47.3; was "$0"

    def test_e_a_chosen_reading_wins_over_the_level_default(self):
        page = self.ask("Graduation rate within 150% of normal time at four-year schools", reply_request(req(
            "group", measures=[M("DRVGR.GRRTTOT")], groups=["Four or more years"],
            readings=[dict(term="graduation rate", reading="Total cohort within 150% of normal time")])))
        self.assertEqual(page["table"]["rows"][0][1], "61.0%")             # NCES 61; the bachelor's rate would be 64.8

    def test_f_latest_year_is_not_a_stated_year(self):
        page = self.ask("Dual enrollment, most recent year, all colleges", reply_request(req(
            "group", measures=[M("EFFY_HS.EFYTOTLT")], year=dict(stated="most recent year", kind="latest"))))
        self.assertEqual(page["kind"], "answer")

    def test_state_or_school_name_asks(self):
        page = self.ask("Michigan enrollment", reply_request(req("group", measures=[M("DRVEF.ENRTOT")], groups=["State: Michigan"])))
        self.assertEqual(page["kind"], "clarify")
        self.assertIn("University of Michigan-Ann Arbor", page["options"])
        page = self.ask("How many colleges are in Michigan?", reply_request(req("count_schools", groups=["State: Michigan"])))
        self.assertEqual(page["kind"], "answer")                            # counting schools: only the state makes sense

    def test_one_measure_at_two_category_rows_keeps_both_columns(self):
        page = self.ask("How many full-time and part-time instructional staff did Yale have in Fall 2024?", reply_request(req(
            "schools", schools=[S("Yale", 130794)],
            measures=[M("S_OC.HRTOTLT", [("STAFFCAT", "2210")]), M("S_OC.HRTOTLT", [("STAFFCAT", "3210")])])))
        ft, pt = [self.db.execute("SELECT HRTOTLT FROM S_OC WHERE UNITID=130794 AND STAFFCAT=?", (c,)).fetchone()[0]
                  for c in (2210, 3210)]
        self.assertEqual(page["table"]["rows"][0][1:], [f"{ft:,}", f"{pt:,}"])

    def test_per_school_group_means_its_peers(self):
        page = self.ask("compare RIT's completion rate to its peer institutions", reply_request(req(
            "school_vs_group", measures=[M("DRVGR.GBA6RTT")], groups=["IPEDS comparison group"], peers_of=195003)))
        self.assertEqual(len(page["table"]["rows"]), 2)                     # RIT, and its comparison group

    def test_staff_total_says_it_excludes_graduate_assistants_and_offers_them(self):
        page = self.ask("How many staff did Yale employ in fall 2024?",
                        reply_request(req("schools", measures=[M("S_OC.HRTOTLT")], schools=[S("Yale", 130794)])))
        self.assertIn("excludes graduate assistants", page["interpreted"])
        page = self.ask("How many graduate assistants did Yale have in fall 2024?", reply_request(req(
            "schools", measures=[M("S_OC.HRTOTLT", [("STAFFCAT", "4400")])], schools=[S("Yale", 130794)])))
        ga = self.db.execute("SELECT HRTOTLT FROM S_OC WHERE UNITID=130794 AND STAFFCAT=4400").fetchone()[0]
        self.assertEqual(page["table"]["rows"][0][1], f"{ga:,}")
        self.assertNotIn("excludes graduate assistants", page["interpreted"])

    def test_go_back_restores_the_whole_earlier_request(self):
        """Change A: "go back" is the earlier complete request written again; its items stay on the shortlist."""
        state = {}
        q = "Compare net price for grant-aided students across the Ivy League"
        eight = req("rank", measures=self.NET, groups=["Ivy League"], readings=self.READ)
        self.ask(q, reply_request(eight), state)
        narrow = req("schools", measures=self.NET, schools=[S("Yale", 130794), S("Harvard", 166027)], readings=self.READ)
        page = self.ask(q + " Just Yale and Harvard.", reply_request(narrow), state)
        self.assertEqual(len(page["table"]["rows"]), 2)
        page = self.ask("Actually, go back to all eight.", reply_request(eight), state)
        self.assertEqual(page["table"]["columns"][0], "Rank")              # the operation comes back too
        self.assertEqual(len(page["table"]["rows"]), 8)

    def test_shortlist_shows_where_a_breakdown_is_held(self):
        s = shortlist.shortlist("Yale fall undergraduate enrollment by race and ethnicity", DB)
        ug = next(m for m in s["measures"] if m["id"] == "DRVEF.EFUG")
        self.assertEqual(ug["detail_held"], "All students, Undergraduate total")
        text, _ = interpret.render(s, "q")
        self.assertIn("held at All students, Undergraduate total", text)
        self.assertIn("unless `row` names another", text)                   # column sets keep the measure's row

    def test_undergrad_and_grad_shorthand_reach_the_shortlist(self):
        s = shortlist.shortlist("Show Yale's undergrad population by race and ethnicity", DB)
        self.assertIn(("EFA", "2"), {(r["table"], r["code"]) for r in s["rows"]})    # the undergraduate row
        s = shortlist.shortlist("How many grad students did Yale enroll?", DB)
        self.assertIn("DRVEF12.E12GRAD", [m["id"] for m in s["measures"]])
        s = shortlist.shortlist("What is the grad rate at RIT?", DB)
        self.assertIn("DRVGR.GRRTTOT", [m["id"] for m in s["measures"]])

    def test_shorthand_reaches_the_shortlist(self):
        cases = {"What is the universe with the lowest net cost?": "COST2_NETPRICE.NPGRN2",
                 "What is Yale's SFR?": "EFD.STUFACR",
                 "Spending per student at public universities": "rate:Core expenses per FTE student",
                 "How many freshmen did Yale enroll?": "DRVEF12.E12UG1ST"}
        for question, wanted in cases.items():
            self.assertIn(wanted, [m["id"] for m in shortlist.shortlist(question, DB)["measures"]], question)

    def test_first_time_and_retention_statements(self):
        page = self.ask("How many freshmen did Yale enroll?",
                        reply_request(req("schools", measures=[M("DRVEF12.E12UG1ST")], schools=[S("Yale", 130794)])))
        self.assertIn("first-year transfer students are not included", page["interpreted"])
        page = self.ask("What is the persistence rate nationally?", reply_request(req("group", measures=[M("EFD.RET_PCF")])))
        self.assertIn("IPEDS calls this the retention rate", page["interpreted"])

    def test_low_income_is_a_term_with_its_statement(self):
        page = self.ask("Share of low-income students at Yale", reply_request(req(
            "schools", measures=[M("SFA.UPGRNTP")], schools=[S("Yale", 130794)],
            readings=[dict(term="low-income", reading="Percent of undergraduates awarded Pell grants")])))
        self.assertIn("For all students, the Pell share is the usual proxy", page["interpreted"])   # owner wording, 2026-11-24
        page = self.ask("Percent of undergraduates awarded Pell grants at Yale", reply_request(req(
            "schools", measures=[M("SFA.UPGRNTP")], schools=[S("Yale", 130794)])))
        self.assertNotIn("IPEDS does not measure income", page["interpreted"])   # only when the reading was chosen

    def test_ranking_weights_names_and_caps_one_table(self):
        s = shortlist.shortlist("How many applicants did Yale have?", DB)
        main = [m for m in s["measures"] if m["set_up"]][:shortlist.SET_UP]
        self.assertEqual(main[0]["id"], "ADM.APPLCN")                       # was crowded out by the table title
        s = shortlist.shortlist("What about part time student persistence", DB)   # no table clearly wins: the cap holds
        tables = [m["table"] or "rate" for m in s["measures"] if m["set_up"]][:shortlist.SET_UP]
        self.assertLessEqual(max(tables.count(t) for t in tables), shortlist.PER_TABLE)
        s = shortlist.shortlist("How many of Yale's admitted students submitted ACT scores for fall 2024?", DB)
        self.assertIn("ADM.ACTNUM", [m["id"] for m in s["measures"]])      # a sixth admissions measure, let in by score

    def test_word_endings_offering_and_enrollment(self):
        self.assertEqual(shortlist.words("offering enrollment enrolled"), ["offer", "enroll", "enroll"])
        s = shortlist.shortlist("Do Smith, Mount Holyoke, and Wellesley offer bachelor's and master's degrees?", DB)
        self.assertIn("HD.UGOFFER", [m["id"] for m in s["measures"]])

    def test_urm_is_outside_ipeds(self):
        s = shortlist.shortlist("What share of students are URM at Yale?", DB)
        self.assertIn("Underrepresented minority (URM) students", [o["topic"] for o in s["outside"]])

    def test_shortlist_shows_category_columns(self):
        s = shortlist.shortlist("How many full-time and part-time instructional staff did Yale have in Fall 2024?", DB)
        staff = next(m for m in s["measures"] if m["id"] == "S_OC.HRTOTLT")
        self.assertEqual(staff["categories"][0]["column"].upper(), "STAFFCAT")
        text, _ = interpret.render(s, "q")
        self.assertIn("categories by STAFFCAT (default: Grand Total)", text)


def reply_decline(missing, request=None, about=None, say=None, say_from=()):
    """A decline, or with `about` a question about the last answer (change B: kind answer_about, the reply in say)."""
    if about:
        return dict(kind="answer_about", request=None, edit=None, options=[], chosen=[], decline=None, say=say,
                    say_from=list(say_from), say_unknown=[])
    return dict(kind="decline", request=request, edit=None, options=[], chosen=[],
                decline=dict(reason="model's own reason, for the log", wanted="", missing=missing,
                             closest="model's own suggestion"))


DEGREES = [M(f"DRVC.{c}") for c in ("ASCDEG", "BASDEG", "MASDEG", "DOCDEGRS", "DOCDEGPP", "DOCDEGOT")]
DEGREE_READING = [dict(term="degrees", reading="Degrees by level")]


class Stage50(unittest.TestCase):
    """Part 5.0: misspellings, the four answers, code-written messages, kept declines, questions about them,
    partial answers."""

    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.TemporaryDirectory()
        cls.log = Log(cls.dir.name)

    @classmethod
    def tearDownClass(cls):
        cls.dir.cleanup()

    def ask(self, question, reply, state):
        return answer.ask(question, state, self.log, call=saved(reply))

    def test_misspelling_rules(self):
        v = {4: {"tech", "yale"}, 9: {"admission"}, 7: {"college"}}
        self.assertIn("tech", shortlist.corrected("wsu tehc", v))         # four letters: a swap of neighbours
        self.assertNotIn("tech", shortlist.corrected("tach", v))          # four letters: no substitution
        self.assertIn("yale", shortlist.corrected("Yael", v))
        self.assertIn("college", shortlist.corrected("colege", v))        # six letters: one letter off
        self.assertNotIn("college", shortlist.corrected("colige", v))     # ... not two
        self.assertIn("admission", shortlist.corrected("admisisons", v))  # nine letters: up to two

    def test_misspelled_questions_reach_the_right_items(self):
        s = shortlist.shortlist("what data do you have on admisisons", DB)
        self.assertIn("DRVADM.DVADM01", [m["id"] for m in s["measures"]])
        s = shortlist.shortlist("what was the fall enrollment for wsu tehc", DB)
        ids = [x["id"] for x in s["schools"]]
        self.assertEqual(ids[0], 156107)                                  # WSU Tech
        self.assertNotIn(229115, ids)                                     # never Texas Tech

    def test_messages_have_no_internal_words(self):
        db = latest_only(sqlite3.connect(f"file:{DB}?mode=ro", uri=True))
        for (text,) in db.execute("SELECT statement FROM dict_terms WHERE term='message'"):
            self.assertNotRegex(text.lower(), r"shortlist|\btag\b|dictionary|\bm\d+\b")
        db.close()

    def test_not_in_ipeds_without_an_outside_row_is_not_found(self):
        state = {}
        page = self.ask("What is the summer melt rate at Yale?", reply_decline("not in IPEDS", req("schools", schools=[S("Yale", 130794)])), state)
        self.assertNotIn("IPEDS does not", page["message"])
        self.assertTrue(page["message"].startswith("I couldn't find data matching that."))
        self.assertNotIn("model's own", page["message"])                   # the model's words go to the log only
        row = json.loads((Path(self.dir.name) / "questions.jsonl").read_text(encoding="utf-8").splitlines()[-1])
        self.assertTrue(row["search_miss"])
        self.assertEqual(row["model_explanation"]["reason"], "model's own reason, for the log")

    def test_data_exists_with_nothing_found_is_not_found(self):
        page = self.ask("what data do you have on summer melt", reply_request(req("data_exists", topic="summer melt")), {})
        self.assertNotIn("does not collect", page["message"])
        self.assertIn("I couldn't find data on summer melt", page["message"])

    def test_decline_is_kept_and_a_follow_up_edits_it(self):
        state = {}
        q = "How many degrees did Marian University award over the last ten years?"
        marian = req("schools", measures=DEGREES, schools=[S("Marian University", 151786)], readings=DEGREE_READING,
                     year=dict(stated="2005", kind=None))        # a year not held (a year in words is no longer checked: bug f24)
        page = self.ask(q, reply_decline("years", marian), state)
        self.assertEqual(page["kind"], "decline")
        self.assertIn("degrees by level", page["message"])                 # not just "Associate's degree"
        self.assertNotIn("Associate's degree", page["message"])
        page = self.ask(q + " show 2023-24", reply_request(dict(marian, year=dict(stated="2023-24", kind=None))), state)
        self.assertEqual(page["kind"], "answer")
        self.assertEqual(page["table"]["rows"][0][0], "Marian University")

    def test_why_where_and_instead(self):
        """Change B: a question about the last decline is answered in the model's own words when they pass the check
        (a claim about IPEDS names its dictionary row), and with the decline's message when they don't; "instead" is
        the decline's offer, run as offered."""
        state = {}
        roi = "Earnings after graduation; return on investment; economic mobility"
        page = self.ask("What's the ROI for Yale?", reply_decline("not in IPEDS", req("data_exists", topic=roi)), state)
        self.assertIn("IPEDS does not collect earnings", page["message"])
        page = self.ask("Where can I find that?", reply_decline("other", about="where", say="The College Scorecard publishes "
                        "earnings; IPEDS does not collect them.", say_from=[("outside", roi)]), state)
        self.assertEqual(page["message"], "The College Scorecard publishes earnings; IPEDS does not collect them.")
        page = self.ask("Why not?", reply_decline("other", about="why", say="IPEDS stopped collecting it."), state)
        self.assertIn("IPEDS does not collect earnings", page["message"])   # no dictionary row named: the decline again
        state = {}
        self.ask("Graduation rate for Hispanic-serving institutions", reply_request(req(
            "group", measures=[M("DRVGR.GRRTTOT")], groups=["Hispanic-serving institutions (HSIs)"])), state)
        page = self.ask("Why not?", reply_decline("other", about="why", say="Because 412 schools are missing."), state)
        self.assertIn("IPEDS has no flag for this group", page["message"])    # a number not in the answer: dropped
        state = {}
        q = "Enrollment at Yale in 1990"
        page = self.ask(q, reply_request(req("schools", measures=[M("DRVEF.ENRTOT")], schools=[S("Yale", 130794)],
                                             year=dict(stated="1990", kind=None))), state)
        self.assertEqual(page["kind"], "decline")
        page = self.ask("What can you show me instead?", dict(kind="choose", request=None, edit=None, options=[], chosen=[0],
                                                              decline=None), state)
        self.assertEqual(page["kind"], "answer")                           # the decline's offer, run

    def test_part_of_the_years_held_is_answered(self):
        page = self.ask("Yale admission rate in 2015 and 2024", reply_request(req(
            "schools", measures=[M("DRVADM.DVADM01")], schools=[S("Yale", 130794)], year=dict(stated="2015 and 2024", kind=None))), {})
        self.assertEqual(page["kind"], "answer")
        self.assertIn("2015 is not available", page["interpreted"])

    def test_a_measure_set_up_in_part_5b2_is_answered_beside_another(self):
        page = self.ask("Yale enrollment and its library physical book count", reply_request(req(
            "schools", measures=[M("DRVEF.ENRTOT"), M("AL.LPBOOKS")], schools=[S("Yale", 130794)])), {})
        self.assertEqual(page["kind"], "answer")
        self.assertNotIn("isn't set up", page["interpreted"])                   # every measure is set up (part 5b2)

    def test_a_change_while_options_are_open_gives_the_options_again(self):
        """Change A: a change made while options are open comes back as the options again, each with the change."""
        base = req("schools", measures=DEGREES, readings=DEGREE_READING, year=dict(stated="2023-24", kind=None))
        state = {"pending": [dict(label="Marian University, Indianapolis", request=dict(base, schools=[S("Marian University", 151786)])),
                             dict(label="Marian University, Fond du Lac", request=dict(base, schools=[S("Marian University", 239080)]))]}
        options = dict(kind="options", request=None, chosen=[], decline=None, edit=None,
                       options=[dict(label="Marian University, Indianapolis (2023-24)", request=dict(base, schools=[S("Marian University", 151786)])),
                                dict(label="Marian University, Fond du Lac (2023-24)", request=dict(base, schools=[S("Marian University", 239080)]))])
        page = self.ask("How many degrees did Marian University award? show 2023-24", options, state)
        self.assertEqual(page["kind"], "clarify")
        self.assertEqual(page["options"], ["Marian University, Indianapolis (2023-24)", "Marian University, Fond du Lac (2023-24)"])

    def test_a_model_decline_of_a_named_group_uses_the_group_entry(self):
        state = {}
        page = self.ask("Graduation rate for Hispanic-serving institutions", reply_decline("group", req(
            "group", measures=[M("DRVGR.GRRTTOT")], groups=["Hispanic-serving institutions (HSIs)"])), state)
        self.assertTrue(page["message"].startswith("IPEDS has no flag for this group."))
        page = self.ask("Graduation rate for Hispanic-serving institutions. Why not?", reply_decline("other", about="why"), state)
        self.assertTrue(page["message"].startswith("IPEDS has no flag for this group."))

    def test_a_model_decline_of_a_group_with_no_list_answers_the_named_schools(self):
        # Step 5.3 (owner order 2026-12-04): Haiku declined "women's colleges" with the group dropped from a full request
        page = self.ask("Mount Holyoke's admission rate against other women's colleges", reply_decline("group", req(
            "school_vs_group", measures=[M("DRVADM.DVADM01")], groups=["women's colleges"],
            schools=[S("Mount Holyoke College", 166939)])), {})
        self.assertEqual(page["kind"], "answer")
        self.assertEqual([r[0] for r in page["table"]["rows"]], ["Mount Holyoke College"])
        self.assertIn("IPEDS has no list of women's colleges, so only the schools you named are shown.", json.dumps(page))

    def test_a_group_decline_that_names_no_group_says_that_group(self):
        # Found in the round 3 run (WSU Tech): the decline carried no group, and the line read "no list of , so"
        page = self.ask("WSU Tech's graduation rate against Kansas community colleges", reply_decline("group", req(
            "school_vs_group", measures=[M("DRVGR.GRRTTOT")], schools=[S("WSU Tech", 156107)])), {})
        self.assertIn("IPEDS has no list of that group, so only the schools you named are shown.", json.dumps(page))

    def test_the_group_asked_again_makes_the_offer_instead_of_repeating_the_figure(self):
        # Step 5.3 round 3 (owner order 2026-12-05): no figure repeated, no schools listed from memory
        state = {}
        ask = lambda q: self.ask(q, reply_decline("group", req("school_vs_group", measures=[M("DRVADM.DVADM01")],
                                 groups=["women's colleges"], schools=[S("Mount Holyoke College", 166939)])), state)
        self.assertEqual(ask("Mount Holyoke's admission rate against other women's colleges")["kind"], "answer")
        page = ask("Compare to other women's colleges")
        self.assertEqual(page["kind"], "clarify")
        self.assertIn("IPEDS has no list of women's colleges. Name the schools you'd like to compare with Mount Holyoke College",
                      json.dumps(page))
        # Owner decision 2026-12-06: "yes" to that offer gets a short question asking which schools, not an action
        page = self.ask("Yes", dict(kind="choose", request=None, edit=None, options=[], chosen=[0], decline=None), state)
        self.assertEqual(page["kind"], "clarify")
        self.assertIn("Which schools would you like to compare with Mount Holyoke College?", json.dumps(page))

    def test_school_vs_group_shows_every_named_school(self):
        page = self.ask("Graduation rate at WPI and Drexel beside RIT's peers", reply_request(req(
            "school_vs_group", measures=[M("DRVGR.GBA6RTT")], peers_of=195003,
            schools=[S("Worcester Polytechnic Institute", 168421), S("Drexel University", 212054)])), {})
        names = [r[0] for r in page["table"]["rows"]]
        self.assertIn("Worcester Polytechnic Institute", names)
        self.assertIn("Drexel University", names)                          # not silently dropped

    def test_option_labels_never_show_tags(self):
        self.assertEqual(rq.no_tags("Smith College (S4)"), "Smith College")
        self.assertEqual(rq.no_tags("Admission rate M1 for G2"), "Admission rate for")
        self.assertEqual(rq.no_tags("Fall 2024 enrollment"), "Fall 2024 enrollment")

    def test_a_change_while_the_school_picker_is_open_asks_again_with_the_change(self):
        state = {}
        q = "How many degrees did Marian University award over the last ten years?"
        ten = req("schools", measures=DEGREES, readings=DEGREE_READING, schools=[dict(name="Marian University", id=None)],
                  year=dict(stated="last ten years", kind=None))
        page = self.ask(q, reply_request(ten), state)
        self.assertEqual(page["kind"], "picker")
        page = self.ask(q + " show 2023-24", reply_request(dict(ten, year=dict(stated="2023-24", kind=None))), state)
        self.assertEqual(page["kind"], "picker")                           # still which Marian, now for 2023-24
        page = answer.pick_school(151786, state, self.log)
        self.assertEqual(page["kind"], "answer")
        self.assertEqual(page["table"]["rows"][0][0], "Marian University")

    def test_an_outside_row_covers_only_its_part(self):
        topic = "Graduation rates by major"
        request = req("group", measures=[M("DRVEF.ENRTOT")], topic=topic)
        q = "total fall enrollment, and graduation rates by major"
        for reply in (reply_request(request), reply_decline("not in IPEDS", request)):
            page = self.ask(q, reply, {})
            self.assertEqual(page["kind"], "answer")                       # the part IPEDS has is answered
            self.assertIn("not by major", page["interpreted"])             # and the part it lacks is named

    def test_choosing_an_option_clears_the_pending_question(self):
        state = {"pending": [dict(label="A", request=req("schools", measures=[M("DRVEF.ENRTOT")], schools=[S("Yale", 130794)]))]}
        answer.choose(0, state, self.log)
        self.assertIsNone(state["pending"])


class ReleaseLabel(unittest.TestCase):
    """Part 5a: each year's figures are labelled with their release, provisional or final."""

    def test_label_and_warning_follow_the_status(self):
        db = sqlite3.connect(":memory:")
        db.execute("CREATE TABLE _releases (year INTEGER, release TEXT, status TEXT, source_file TEXT, loaded_at TEXT, seconds REAL)")
        db.executemany("INSERT INTO _releases VALUES (?,?,?,?,?,?)", [(2023, "IPEDS_2023-24_Final", "final", "", "", 0),
                                                                      (2024, "IPEDS_2024-25_Provisional", "provisional", "", "", 0)])
        self.assertEqual(answer.release(db)["status"], "provisional")             # the latest year by default
        self.assertEqual(answer.release(db, 2023)["status"], "final")
        self.assertEqual(show.release_label(answer.release(db)), "IPEDS 2024-25 release (provisional)")
        self.assertEqual(show.release_label(answer.release(db, 2023)), "IPEDS 2023-24 release (final)")

    def test_an_answer_names_its_release(self):
        log = Log(tempfile.mkdtemp())
        page = answer.ask("What was Yale's admission rate?", {}, log, call=saved(reply_request(req(
            "schools", measures=[M("DRVADM.DVADM01")], schools=[S("Yale", 130794)]))))
        self.assertEqual(page["data_release"], "Figures from the IPEDS 2024-25 release (provisional).")
        self.assertTrue(any("provisional and may change" in w for w in page["warnings"]))


class Show(unittest.TestCase):
    def test_formats(self):
        self.assertEqual([show.fmt(c) for c in [(5, "percent"), (77.86, "percent"), (5300.4, "average"), (20066904, "count"),
                                                 (14, "ratio"), None]], ["5%", "77.9%", "$5,300", "20,066,904", "14", "no value"])


class Retired(unittest.TestCase):
    """Part 5b addition: variables IPEDS collected in earlier releases only. Never "not found"."""

    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.TemporaryDirectory()
        cls.log = Log(cls.dir.name)

    @classmethod
    def tearDownClass(cls):
        cls.dir.cleanup()

    def run_request(self, request):
        return answer.run_direct(request, {}, self.log, DB, question="[test]")

    # Step 5.3 round 3 (owner order 2026-12-05): with no year asked, the latest year held is shown, and the
    # "retired" sentence goes with it in "Interpreted as" (before, the question was declined with that sentence)
    def said(self, page):
        return page.get("interpreted") or page.get("message") or ""

    def test_retired_with_a_successor(self):
        page = self.run_request(req("schools", measures=[M("IC.ENRHSST")], schools=[S("Yale", 130794)]))
        self.assertEqual(page["kind"], "answer")
        self.assertIn("was last collected in", self.said(page))
        self.assertRegex(self.said(page), r"IPEDS collected .+ in 2023-24 only\. It was replaced by .+\.")

    def test_retired_with_no_successor(self):
        page = self.run_request(req("schools", measures=[M("IC_PCCAMPUSES.CAMPUSID")], schools=[S("Yale", 130794)]))
        self.assertRegex(self.said(page), r"IPEDS collected .+ to 2023-24\. It is no longer collected\.")

    def test_retired_with_an_approved_successor_and_a_rejected_one(self):
        page = self.run_request(req("schools", measures=[M("DRVF.F1INSTPS")], schools=[S("Yale", 130794)]))
        self.assertRegex(self.said(page), r"IPEDS collected .+ in 2015-16 only\. It was replaced by Salaries and wages .+\.")
        page = self.run_request(req("schools", measures=[M("HD.CARNEGIE")], schools=[S("Yale", 130794)]))   # rejected
        self.assertIn("It is no longer collected.", self.said(page))

    def test_retired_beside_a_current_measure_is_named_and_the_rest_answered(self):
        page = self.run_request(req("schools", measures=[M("DRVADM.DVADM01"), M("IC.ENRHSST")], schools=[S("Yale", 130794)]))
        self.assertEqual(page["kind"], "answer")
        self.assertIn("IPEDS collected", page["interpreted"])                # named in "Interpreted as"

    def test_a_category_column_is_a_row_choice_never_the_figure(self):
        """Part 5b2 decision 1, from the instructional-staff question: the model named the coded full-/part-time column
        (S_OC.FTPT) as the figure, once for each staff row, and the answer showed the words Full-time, Part-time."""
        logged = req("schools", schools=[S("Yale University", 130794)], year=dict(stated="Fall 2024", kind="fall"),
                     measures=[M("S_OC.FTPT", [("STAFFCAT", "3210")]), M("S_OC.FTPT", [("STAFFCAT", "2210")])])
        page = self.run_request(logged)
        self.assertEqual(page["kind"], "clarify")                            # which figure, never the codes
        self.assertIn("is not a figure", page["message"])
        self.assertIn("Staff headcount, from the occupation table", page["options"])   # the table's total, by its plain name
        state = {"pending": None}
        answer.run_direct(logged, state, self.log, DB, "[test]")
        chosen = answer.choose(page["options"].index("Staff headcount, from the occupation table"), state, self.log, DB)
        self.assertEqual(chosen["kind"], "answer")
        values = [v for row in chosen["table"]["rows"] for v in row[1:]]
        self.assertEqual(len(values), 2)                                       # part-time and full-time staff ...
        self.assertTrue(all(v.replace(",", "").isdigit() for v in values))   # ... as counts, not the words
        short = shortlist.shortlist("How many full-time and part-time instructional staff did Yale have in Fall 2024?", DB)
        self.assertNotIn("S_OC.FTPT", [m["id"] for m in short["measures"]])  # never offered as a measure

    def test_earlier_net_price_and_tuition_take_the_measure_for_each_kind_of_school(self):
        """Part 5b2 decision 2, from the Haiku runs: the model picked the in-state net price for Wellesley (private) and
        the program-year tuition for Smith (academic calendar); both showed no value."""
        page = self.run_request(req("schools", measures=[M("COST2_NETPRICE.NPIST1")], schools=[S("Wellesley College", 168218)]))
        self.assertEqual(page["kind"], "answer")
        self.assertNotEqual(page["table"]["rows"][0][-1], "no value")          # the private-school net price, 2022-23
        page = self.run_request(req("schools", measures=[M("COST1.chg1py2")], schools=[S("Smith College", 167835)]))
        self.assertEqual(page["kind"], "answer")
        self.assertNotEqual(page["table"]["rows"][0][-1], "no value")          # the academic-year tuition, 2023-24

    def test_other_charges_take_the_measure_for_each_calendar(self):
        """Decision of 2026-11-23 (item 1), from the Mount Holyoke room-and-board question: the model picked the
        program-year food and housing column, which an academic-calendar school leaves empty."""
        page = self.run_request(req("schools", measures=[M("COST1.chg5py2")], schools=[S("Mount Holyoke College", 166939)]))
        self.assertEqual(page["kind"], "answer")
        self.assertNotEqual(page["table"]["rows"][0][-1], "no value")          # the academic-year charge, 2023-24

    def test_a_condition_uses_each_schools_own_finance_form(self):
        """Decision of 2026-11-23 (item 2), from "How many schools have negative net worth and which are they?": each
        school is tested on its own form's measure, and the list is grouped by form."""
        page = self.run_request(req("list", conditions=[dict(measure="F_F1A.F1A18", comparison="<", value=0)]))
        self.assertEqual(page["kind"], "answer")
        table = page["table"]
        self.assertEqual(table["columns"][:2], ["Kind of school", "Measure"])
        forms = [r[0] for r in table["rows"]]
        self.assertEqual(forms, sorted(forms, key=["Reports on the GASB finance form", "Reports on the FASB finance form",
                                                  "Reports on the for-profit finance form"].index))   # grouped by form
        self.assertEqual({r[1].split(": ")[-1] for r in table["rows"]}, {"Net position", "Total net assets", "Total equity"})
        self.assertTrue(all(r[-1].startswith("$-") for r in table["rows"]))     # each below zero on its own measure
        text = page["interpreted"]
        self.assertIn("Fiscal year 2024", text)
        self.assertIn("different accounting standards", text)                  # not strictly comparable
        self.assertIn("pension", text)                                          # the note on net position (dictionary)
        self.assertIn("excluding administrative offices", text)                 # system offices left out, and said

    def test_codes_without_labels_and_measures_without_values(self):
        """Decisions of 2026-11-23: a code the codebook does not label is shown as the code, with the note "IPEDS gives
        no label for this code"; a measure with no value in any year is "IPEDS has no values for this measure"."""
        from path import fetch
        data = fetch.Data(sqlite3.connect(f"file:{DB}?mode=ro", uri=True))
        self.assertEqual(data.label("HD", "SECTOR", 1.0), data.label("HD", "SECTOR", 1))   # 1.0 is code 1
        self.assertFalse(getattr(data, "unlabelled", False))
        self.assertEqual(data.label("HD", "SECTOR", 987), 987)                            # no label: the code itself
        self.assertTrue(data.unlabelled)
        page = self.run_request(req("schools", measures=[M("IC_PCCAMPUSES.PCCHG5PY3")], schools=[S("Yale", 130794)]))
        self.assertEqual(page["kind"], "decline")      # (2026-11-25: COST1.CHG10AY0 now reads its own column's release)
        self.assertTrue(page["message"].startswith("IPEDS has no values for this measure"))

    def test_both_after_options_runs_every_option(self):
        """Decision of 2026-11-23: "both" after the app has offered options resolves against those options."""
        base = req("schools", measures=[M("DRVADM.DVADM01")])
        state = {"pending": [dict(label="Yale University", request=dict(base, schools=[S("Yale", 130794)])),
                             dict(label="Harvard University", request=dict(base, schools=[S("Harvard", 166027)]))]}
        reply = dict(kind="choose", request=None, edit=None, options=[], chosen=[0, 1], decline=None)
        page = answer.ask("both", state, self.log, call=saved(reply))
        self.assertEqual(page["kind"], "many")                               # one answer per option chosen
        self.assertEqual([p["kind"] for p in page["pages"]], ["answer", "answer"])

    def test_a_breakdown_with_no_school_and_no_group_takes_the_default_group(self):
        """Part 5b2 Haiku run, conversation 62: a breakdown naming no school and no group stopped with an error."""
        page = self.run_request(req("breakdown", measures=[M("DRVEF.ENRTOT")], breakdown=dict(set="By gender", fixed=[])))
        self.assertIn(page["kind"], ("answer", "decline"))                   # never an error

    def test_what_data_exists_for_a_retired_variable(self):
        page = self.run_request(req("data_exists", measures=[M("IC_PCCAMPUSES.CAMPUSID")], topic="branch campus IDs"))
        self.assertTrue(page["message"].startswith("IPEDS collected"))

    def test_retired_variables_rank_below_current_ones(self):
        short = shortlist.shortlist("branch campus locations listed on College Navigator", DB)
        kinds = [bool(m.get("retired")) for m in short["measures"]]
        self.assertIn(True, kinds)                                  # found, so never "not found" ...
        self.assertLessEqual(sum(kinds), shortlist.RETIRED)          # ... at most two ...
        self.assertEqual(kinds, sorted(kinds))                       # ... and all after the current measures


def Y(**parts):
    y = rq.no_year()
    y.update(parts)
    return y


class Trends(unittest.TestCase):
    """Part 5c: a school, several schools or a group over time, with the trend rules decided in Part 5b."""

    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.TemporaryDirectory()
        cls.log = Log(cls.dir.name)
        cls.db = sqlite3.connect(DB)

    @classmethod
    def tearDownClass(cls):
        cls.db.close()
        cls.dir.cleanup()

    def run_request(self, request, state=None):
        return answer.run_direct(request, {} if state is None else state, self.log, DB, question="[test]")

    def column(self, page, i=2):
        return [row[i] for row in page["table"]["rows"]]

    # ---- choosing the years
    def test_years_are_chosen_by_the_period_each_figure_covers(self):
        from path.trend import choose
        years = list(range(2015, 2025))
        self.assertEqual(choose(Y(start=2015), "Fall {Y}", years), years)
        self.assertEqual(choose(Y(start=2020), "Fall {Y}", years), list(range(2020, 2025)))
        self.assertEqual(choose(Y(last=5), "Fall {Y}", years), list(range(2020, 2025)))
        self.assertEqual(choose(Y(start=2016, end=2018), "Fall {Y}", years), [2016, 2017, 2018])
        self.assertEqual(choose(Y(start=2015, end=2024, change=True), "Fall {Y}", years), [2015, 2024])
        # periods that start in the year asked (owner decision 2026-11-23): aid year 2018-19 is in the 2019 release
        self.assertEqual(choose(Y(start=2018), "July 1, {Y-1} - June 30, {Y}", years)[0], 2019)
        self.assertEqual(choose(Y(start=2015), "Fiscal year {Y}", years)[0], 2015)
        self.assertEqual(choose(Y(span="one year", start=2018), "Fall {Y}", years), [2018])
        self.assertEqual(choose(Y(start=2030), "Fall {Y}", years), [])

    def test_entering_cohorts_are_matched_by_cohort(self):
        """Log 4.3: "cohorts 2009 through 2018" for the bachelor's six-year rate are the 2015 to 2024 releases (fall -6,
        year_meaning.csv entering_cohort), and each row names its cohort."""
        page = self.run_request(req("schools", measures=[M("DRVGR.GBA6RTT")], schools=[S("Yale", 130794)],
                                    year=Y(stated="2009 through 2018", kind="entering cohort", start=2009, end=2018)))
        rows = page["table"]["rows"]
        self.assertEqual([r[0][:7] for r in rows], [f"{y}-{(y + 1) % 100:02d}" for y in range(2015, 2025)])
        self.assertEqual(rows[0][1], "students who entered in fall 2009, status as of August 31, 2015")
        self.assertIn("fall 2009", page["interpreted"])
        self.assertIn("fall 2018", page["interpreted"])

    def test_a_text_value_is_shown_as_text(self):
        """probe_cat_city_smith: the model's search found the directory's city column; a text value must not be read
        as a number."""
        page = self.run_request(req("schools", measures=[M("HD.CITY")], schools=[S("Smith", 167835)]))
        self.assertEqual(page["table"]["rows"][0][1], "Northampton")

    def test_a_rate_computed_from_counts_over_time(self):
        """Log 58.7: a rate with no table of its own (core expenses per FTE student, counts from DRVF and DRVEF12)
        crashed the break notes. Each year divides that year's counts, and the breaks of the counts' tables apply."""
        page = self.run_request(req("schools", measures=[M("rate:Core expenses per FTE student")],
                                    schools=[S("RIT", 195003), S("WPI", 168421)], year=Y(stated="ten years", last=10)))
        self.assertEqual(page["kind"], "answer")
        self.assertEqual(len(page["table"]["rows"]), 10)
        self.assertTrue(all(c.startswith("$") for r in page["table"]["rows"] for c in r[2:]), page["table"]["rows"][:2])

    # ---- owner decisions on the Part 5c report
    def test_a_single_earlier_year_is_a_one_year_answer(self):
        """Decision 3: "Yale's enrollment in 2018" from the 2018-19 release, in the usual one-year layout."""
        page = self.run_request(req("schools", measures=[M("DRVEF.ENRTOT")], schools=[S("Yale", 130794), S("Harvard", 166027)],
                                    year=Y(stated="2018", span="one year", start=2018)))
        self.assertEqual(page["table"]["columns"][0], "School")
        yale = self.db.execute("SELECT ENRTOT FROM DRVEF WHERE UNITID = 130794 AND year = 2018").fetchone()[0]
        self.assertEqual(page["table"]["rows"][0][1], show.fmt((yale, "count")))
        self.assertIn("Fall 2018", page["interpreted"])
        self.assertEqual(page["data_release"], "Figures from the IPEDS 2018-19 release.")
        self.assertEqual(page["chart"]["kind"], "bar")
        latest = self.run_request(req("schools", measures=[M("DRVEF.ENRTOT")], schools=[S("Yale", 130794)],
                                      year=Y(stated="fall 2024", span="one year", start=2024)))
        self.assertIn("2024-25 release", latest["data_release"])           # the latest year: the usual answer
        before = self.run_request(req("schools", measures=[M("DRVEF.ENRTOT")], schools=[S("Yale", 130794)],
                                      year=Y(stated="1990", span="one year", start=1990)))
        self.assertEqual(before["kind"], "decline")

    def test_a_year_written_as_two_is_matched_by_its_months(self):
        """"Yale's total expenses in 2022-23" is fiscal year 2023 (July 2022 to June 2023), not fiscal year 2022; a
        fall figure for 2022-23 is fall 2022."""
        page = self.run_request(req("schools", measures=[M("F_F2.F2B02")], schools=[S("Yale", 130794)],
                                    year=Y(stated="2022-23", span="one year", start=2022, end=2023)))
        self.assertIn("Fiscal year 2023", page["interpreted"])
        page = self.run_request(req("schools", measures=[M("DRVEF.ENRTOT")], schools=[S("Yale", 130794)],
                                    year=Y(stated="2022-23", span="one year", start=2022, end=2023)))
        self.assertIn("Fall 2022", page["interpreted"])

    def test_the_newest_year_asked_falls_back_to_the_latest_answer(self):
        """"Net price for 2024-25": no period starts in 2024 (net price runs a year behind); the usual latest-year
        answer, with the measure's own statement about the lag."""
        page = self.run_request(req("schools", measures=[M("COST2_NETPRICE.NPGRN2")], schools=[S("Yale", 130794)],
                                    year=Y(stated="2024-25", span="one year", start=2024, end=2025)))
        self.assertEqual(page["kind"], "answer")
        self.assertIn("one year behind", page["interpreted"])

    def test_a_future_year_is_declined(self):
        page = self.run_request(req("schools", measures=[M("DRVGR.GBA6RTT")], schools=[S("Harvard", 166027)],
                                    year=Y(stated="2030", span="one year", start=2030)))
        self.assertEqual(page["kind"], "decline")

    def test_an_entering_cohort_uses_the_measure_that_has_one(self):
        """fu_change_measure: bachelor's degrees beside the six-year rate for "the 2016 entering cohort": the cohort
        decides the release (2022-23 for four-year schools), for both measures."""
        page = self.run_request(req("schools", measures=[M("DRVC.BASDEG"), M("DRVGR.GBA6RTT")], schools=[S("Yale", 130794)],
                                    year=Y(stated="2016 entering cohort", kind="entering cohort", span="one year", start=2016)))
        self.assertIn("students who entered in fall 2016", page["interpreted"])

    def test_a_year_not_held_offers_the_latest_instead(self):
        state = {}
        page = self.run_request(req("schools", measures=[M("DRVEF.ENRTOT")], schools=[S("Yale", 130794)],
                                    year=Y(stated="1990", span="one year", start=1990)), state)
        self.assertEqual(page["kind"], "decline")
        self.assertIn("Instead, I can show", page["message"])
        self.assertIsNotNone(state["last_decline"]["closest"]["request"])

    def test_one_measure_has_no_total_column(self):
        page = self.run_request(req("schools", measures=[M("DRVC.BASDEG")], schools=[S("Yale", 130794)]))
        self.assertNotIn("Total", page["table"]["columns"])

    def test_ranking_in_a_single_earlier_year(self):
        page = self.run_request(req("rank", measures=[M("DRVEF.ENRTOT")], groups=["State: Connecticut"],
                                    sort=dict(order="highest", limit=3), year=Y(stated="fall 2016", span="one year", start=2016)))
        top = self.db.execute("SELECT e.UNITID FROM DRVEF e JOIN group_membership g ON g.unitid = e.UNITID AND g.year = 2016 "
                              "AND g.group_name = 'State: Connecticut' WHERE e.year = 2016 AND e.ENRTOT > 0 "
                              "ORDER BY e.ENRTOT DESC LIMIT 1").fetchone()[0]
        name = self.db.execute("SELECT INSTNM FROM directory WHERE UNITID = ? AND year = 2016", (top,)).fetchone()[0]
        self.assertEqual(page["table"]["rows"][0][1], name)

    def test_ranking_by_the_change_between_two_years(self):
        """Decision 5: "which Connecticut schools grew enrollment the most since 2015?": each year's own schools, a
        school counted only with a value in both years, never zero."""
        page = self.run_request(req("rank", measures=[M("DRVEF.ENRTOT")], groups=["State: Connecticut"],
                                    sort=dict(order="highest", limit=5), year=Y(stated="since 2015", start=2015)))
        self.assertEqual(page["table"]["columns"], ["Rank", "School", "State", "2015-16", "2024-25", "Change"])
        self.assertIn("the change in", page["interpreted"])
        changes = [int(r[5].split()[0].replace(",", "").replace("+", "")) for r in page["table"]["rows"]]
        self.assertEqual(changes, sorted(changes, reverse=True))
        first = page["table"]["rows"][0]
        a, b = (int(first[i].replace(",", "")) for i in (3, 4))
        self.assertEqual(changes[0], b - a)
        self.assertTrue(any("ranked by the change" in n for n in page["notes"]))
        self.assertFalse(any("zero or below" in n for n in page["notes"]))   # a change keeps values of zero (2026-11-24)

    def test_ranking_a_rate_by_change_keeps_the_guard(self):
        page = self.run_request(req("rank", measures=[M("EFD.RET_PCF")], groups=["State: Connecticut"],
                                    sort=dict(order="highest", limit=5), year=Y(stated="2016 to 2024", start=2016, end=2024)))
        self.assertTrue(any("in the denominator in one of the years" in n for n in page["notes"]), page["notes"])
        self.assertTrue(all(" points" in r[5] for r in page["table"]["rows"]))   # points, and the percent change

    def test_a_change_keeps_values_of_zero(self):
        from path.trend import difference
        self.assertEqual(difference(0, 25, "count"), "+25")              # no percent change from zero
        self.assertEqual(difference(100, 125, "count"), "+25 (+25.0%)")

    def test_listing_by_the_change(self):
        """"Which Connecticut schools lost enrollment since 2015?": the condition applies to the change."""
        page = self.run_request(req("list", measures=[M("DRVEF.ENRTOT")], groups=["State: Connecticut"],
                                    conditions=[dict(measure="DRVEF.ENRTOT", comparison="<", value="0")],
                                    year=Y(stated="since 2015", start=2015)))
        self.assertTrue(page["table"]["rows"])
        self.assertTrue(all(r[4].startswith("-") for r in page["table"]["rows"]), page["table"]["rows"][:3])
        self.assertTrue(any("meet the conditions on the change" in n for n in page["notes"]))

    def test_plain_names_from_the_part_5c_decisions(self):
        names = dict(self.db.execute("SELECT \"table\" || '.' || variable, shown_name FROM dict_measures WHERE variable IN "
                                     "('F1N04', 'F1C197', 'F1C19IN', 'TUITVRY1')"))
        self.assertEqual(names["F_F1A.F1N04"], "Net position (financial health section)")
        self.assertEqual(names["F_F1A.F1C197"], "Total expenses deductions - Interest (until 2015-16)")
        self.assertEqual(names["F_F1A.F1C19IN"], "Total expenses deductions - Interest")
        both = dict(self.db.execute("SELECT variable, shown_name FROM dict_measures WHERE variable IN ('F3B01', 'F3D09')"))
        self.assertEqual(both, {"F3B01": "Total revenues and investment return (summary of changes in equity)",
                                "F3D09": "Total revenues and investment return (revenues section)"})
        clashes = [n for (n,) in self.db.execute("SELECT name FROM name_clashes")]
        self.assertEqual(clashes, ["institutional characteristics: none"])     # IC TUITVRY1-3, left unnamed
        self.assertEqual(self.db.execute("SELECT in_first_version FROM dict_measures WHERE variable = 'TUITVRY1'").fetchone()[0], "no")

    def test_the_instruction_for_questions_wholly_outside_ipeds(self):
        self.assertIn("If the question as a whole is about an outside-IPEDS topic (O tag), the request names no measure.",
                      interpret.INSTRUCTIONS)
        # Put back after P6 (owner decision 2026-12-03): without it, the model gave up on answerable parts
        self.assertIn("If only one part of the question is outside IPEDS", interpret.INSTRUCTIONS)
        self.assertIn('A UNITID the user types (a six-digit number)', interpret.INSTRUCTIONS)
        self.assertIn("or chosen empty if none is open", interpret.INSTRUCTIONS)
        self.assertIn("never decide on your own that IPEDS lacks something", interpret.INSTRUCTIONS)
        self.assertIn('"How has it changed since 2015" is every year', interpret.INSTRUCTIONS)

    def test_a_decline_with_an_outside_topic_and_an_answerable_part_answers_that_part(self):
        """Prompt audit (2026-12-02): a decline naming an outside topic and a measure answers the measure (resolve's
        model_decline); the code backs up the instruction."""
        r = req("schools", measures=[M("DRVEF.ENRTOT")], schools=[S("Yale", 130794)], topic="Student loan default rates")
        reply = dict(kind="decline", request=r, edit=None, options=[], chosen=[],
                     decline=dict(reason="", wanted="", missing="not in IPEDS", closest=""), say=None, say_from=[], say_unknown=[])
        page = answer.ask("Yale enrollment and its loan default rate", {}, self.log, DB, call=saved(reply))
        self.assertEqual(page["kind"], "answer")

    def test_earlier_codes_are_read_through_same_as(self):
        """Graduate students are EFFYALEV 12 from 2020-21 and EFFYLEV 4 before (category_codes.csv same_as)."""
        from path.trend import year_rows
        self.assertEqual(year_rows(self.db, "EFFY", {"EFFYALEV": "12"}, 2024), {"EFFYALEV": "12"})
        self.assertEqual(year_rows(self.db, "EFFY", {"EFFYALEV": "12"}, 2017), {"EFFYLEV": "4"})
        self.assertIsNone(year_rows(self.db, "EFFY", {"EFFYALEV": "3"}, 2017))     # no such row before 2020-21

    # ---- the owner's two test questions
    def test_yale_pell_since_2015_has_nine_years(self):
        """o50: the all-undergraduate Pell measure, the trend default. "Since 2015" is aid years 2015-16 on (periods
        that start in 2015 or later): nine releases, 2016-17 to 2024-25."""
        page = self.run_request(req("schools", measures=[M("SFA.UPGRNTP")], schools=[S("Yale", 130794)],
                                    year=Y(stated="since 2015", start=2015)))
        self.assertEqual(page["kind"], "answer")
        self.assertEqual(page["table"]["columns"][:2], ["Year", "Period"])
        self.assertEqual(len(page["table"]["rows"]), 9)
        self.assertEqual(page["table"]["rows"][0][1], "July 1, 2015 - June 30, 2016")
        self.assertNotIn("not collected", self.column(page))
        latest = self.db.execute("SELECT UPGRNTP FROM SFA WHERE UNITID = 130794 AND year = 2024").fetchone()[0]
        self.assertEqual(self.column(page)[-1], show.fmt((latest, "percent")))
        self.assertEqual(page["chart"]["kind"], "line")
        self.assertIn("releases 2016-17 to 2024-25", page["data_release"])

    def test_degree_seeking_pell_starts_in_its_own_first_year(self):
        """o50: the degree-seeking split starts in the 2022-23 release; the earlier years are named as not collected,
        never zero, and never filled from the all-undergraduate measure."""
        page = self.run_request(req("schools", measures=[M("SFA.UDGPGRNTP")], schools=[S("Front Range", 127200)],
                                    year=Y(stated="since 2015", start=2015)))
        values = self.column(page)
        self.assertEqual(values[:6], ["not collected"] * 6)
        self.assertTrue(all(v.endswith("%") for v in values[6:]), values)
        self.assertIn("IPEDS did not collect", " ".join(page["notes"]))
        self.assertIn("2016-17 to 2021-22", " ".join(page["notes"]))
        self.assertEqual(len(page["table"]["columns"]), 3)                   # one measure, never mixed

    # ---- groups
    def test_group_counts_each_years_own_schools_and_offers_todays(self):
        state = {}
        page = self.run_request(req("group", measures=[M("DRVEF.ENRTOT")], groups=["State: Connecticut"],
                                    year=Y(stated="2015 to 2024", start=2015, end=2024, change=True)), state)
        self.assertIn("belonged to it that year", page["interpreted"])
        self.assertEqual(page["offers"], ["Today's schools only"])
        each = self.column(page)
        today = answer.take_offer(0, state, self.log, DB)
        self.assertIn("only the schools that belong to it today", today["interpreted"])
        self.assertEqual(self.column(today)[1], each[1])                     # 2024-25: the same schools
        self.assertNotEqual(self.column(today)[0], each[0])                  # 2015-16: schools that closed or merged
        self.assertEqual(page["table"]["rows"][-1][0], "Change")

    def test_group_counts_match_each_years_own_membership(self):
        page = self.run_request(req("group", measures=[M("DRVEF.ENRTOT")], groups=["State: Connecticut"],
                                    year=Y(stated="2016 to 2017", start=2016, end=2017)))
        for y, shown in zip((2016, 2017), self.column(page)):
            total = self.db.execute("SELECT SUM(e.ENRTOT) FROM DRVEF e WHERE e.year = ? AND e.UNITID IN (SELECT unitid FROM "
                                    "group_membership WHERE year = ? AND group_name = 'State: Connecticut') AND e.UNITID IN "
                                    "(SELECT unitid FROM group_membership g WHERE year = ? AND group_name = "
                                    "(SELECT condition FROM dict_terms WHERE term = 'national universe' AND is_default = 'yes'))",
                                    (y, y, y)).fetchone()[0]
            self.assertEqual(shown, show.fmt((total, "count")))

    def test_national_retention_trend_matches_nces(self):
        """A rate computed from counts, year by year, matches the NCES Trend Generator figures (rates_by_year.csv)."""
        import csv
        with open(Path(__file__).resolve().parents[1] / "docs" / "reports" / "stage5b" / "rates_by_year.csv", encoding="utf-8") as f:
            nces = {int(r["release_year"]): float(r["nces"]) for r in csv.DictReader(f)
                    if r["rate"] == "Full-time retention rate" and not r["applies_to"] and r["status"] == "match"}
        page = self.run_request(req("group", measures=[M("EFD.RET_PCF")], year=Y(stated="since 2015", start=2015)))
        got = dict(zip([int(r[0][:4]) for r in page["table"]["rows"]], self.column(page)))
        self.assertGreaterEqual(len(nces), 5)
        for y, figure in nces.items():
            self.assertAlmostEqual(float(got[y].rstrip("%")), figure, delta=0.051, msg=y)

    def test_peers_are_todays_comparison_group_in_every_year(self):
        page = self.run_request(req("school_vs_group", measures=[M("COST2_NETPRICE.NPGRN2")], schools=[S("Yale", 130794)],
                                    peers_of=130794, year=Y(stated="since 2020", start=2020)))
        self.assertIn("today's comparison group, used for every year", page["interpreted"])
        self.assertEqual(page["offers"], [])
        self.assertEqual(len(page["table"]["columns"]), 4)                   # Year, Period, Yale, its peers

    # ---- gaps, breaks and notes
    def test_pandemic_note_goes_by_the_period_a_figure_covers(self):
        page = self.run_request(req("schools", measures=[M("DRVEF.ENRTOT")], schools=[S("Yale", 130794)],
                                    year=Y(stated="since 2019", start=2019)))
        marked = {r[0].split()[0]: "*" in r[0] for r in page["table"]["rows"]}
        self.assertEqual(marked, {"2019-20": False, "2020-21": True, "2021-22": True, "2022-23": False, "2023-24": False,
                                  "2024-25": False})                         # fall 2020 and fall 2021 only
        self.assertTrue(any("pandemic" in n for n in page["notes"]))

    def test_a_break_is_noted_only_when_the_trend_crosses_it(self):
        crossing = self.run_request(req("schools", measures=[M("DRVEF12.E12GRAD")], schools=[S("Yale", 130794)],
                                        year=Y(stated="2018 to 2021", start=2018, end=2021)))
        self.assertTrue(any("12-month enrollment" in n for n in crossing["notes"]), crossing["notes"])
        after = self.run_request(req("schools", measures=[M("DRVEF12.E12GRAD")], schools=[S("Yale", 130794)],
                                     year=Y(stated="the last two years", last=2)))
        self.assertFalse(any("12-month enrollment" in n for n in after["notes"]), after["notes"])

    def test_graduate_headcount_before_2020_comes_from_the_detailed_table(self):
        page = self.run_request(req("schools", measures=[M("DRVEF12.E12GRAD")], schools=[S("Yale", 130794)],
                                    year=Y(stated="since 2015", start=2015)))
        self.assertNotIn("not collected", self.column(page))
        detail = [n for n in page["notes"] if "detailed table" in n]
        self.assertEqual(len(detail), 1)
        self.assertIn("2016-17 to 2019-20", detail[0])
        graduate_2017 = self.db.execute("SELECT EFYTOTLT FROM EFFY WHERE UNITID = 130794 AND year = 2017 AND EFFYLEV = 4").fetchone()[0]
        self.assertEqual(self.column(page)[1], show.fmt((graduate_2017, "count")))

    def test_a_retired_measure_is_read_in_the_years_ipeds_collected_it(self):
        page = self.run_request(req("schools", measures=[M("IC_PCCAMPUSES.CAMPUSID")], schools=[S("Yale", 130794)],
                                    year=Y(stated="since 2015", start=2015)))
        self.assertEqual(page["kind"], "answer")
        self.assertIn("IPEDS collected", page["interpreted"])
        self.assertEqual(self.column(page)[-1], "not collected")             # a gap, never zero
        self.assertNotIn("0", self.column(page))

    def test_school_names_today_with_earlier_names_and_mergers(self):
        page = self.run_request(req("schools", measures=[M("DRVEF.ENRTOT")], schools=[S("ASU", 104151)],
                                    year=Y(stated="since 2015", start=2015)))
        self.assertEqual(page["table"]["columns"][2], "Arizona State University Campus Immersion")
        self.assertTrue(any("(then: Arizona State University-Tempe" in n for n in page["notes"]), page["notes"])
        page = self.run_request(req("schools", measures=[M("DRVEF.ENRTOT")], schools=[S("Lyme", 129686)],
                                    year=Y(stated="since 2015", start=2015)))
        self.assertIn("Lyme Academy College of Fine Arts merged into University of New Haven in 2016-17.", page["notes"])

    def test_change_between_two_years_in_points_and_percent(self):
        page = self.run_request(req("schools", measures=[M("SFA.UPGRNTP"), M("DRVEF.ENRTOT")], schools=[S("Yale", 130794)],
                                    year=Y(stated="2015 to 2024", start=2015, end=2024, change=True)))
        change = page["table"]["rows"][-1]
        self.assertEqual(change[0], "Change")
        self.assertRegex(change[2], r"^[+-]\d+\.\d points \([+-]\d+\.\d%\)$")   # and the percent change (2026-12-02)
        self.assertRegex(change[3], r"^[+-][\d,]+ \([+-]\d+\.\d%\)$")

    def test_breakdown_over_time_and_a_year_without_it(self):
        page = self.run_request(req("breakdown", measures=[M("EFFY.EFYTOTLT")], schools=[S("Yale", 130794)],
                                    breakdown=dict(set="By race and ethnicity", fixed=[]), year=Y(stated="since 2022", start=2022)))
        self.assertEqual(page["table"]["columns"][-1], "Total")
        self.assertTrue(all(r[-1] != "no value" for r in page["table"]["rows"]))
        # a year whose breakdown check failed: the total only, with the message (the real data has no such year for a
        # set loaded today, so the check's answer is replaced for one year)
        from path import fetch, resolve, trend

        class OneYearFails:
            def __init__(self, db):
                self.db = db

            def execute(self, sql, args=()):
                if "FROM year_checks" in sql and args[2] == 2023:
                    return self.db.execute("SELECT 'failed'")
                return self.db.execute(sql, args)

        d = resolve.Dictionary(self.db, DB)
        out = resolve.resolve_request(req("breakdown", measures=[M("EFFY.EFYTOTLT")], schools=[S("Yale", 130794)],
                                          breakdown=dict(set="By race and ethnicity", fixed=[]),
                                          year=Y(stated="since 2022", start=2022)), d, None)
        result = fetch.fetch(out["plan"], OneYearFails(self.db))
        row_2023 = next(r for r in result["rows"] if r[0].startswith("2023-24"))
        self.assertTrue(all(c == "not collected" for c in row_2023[2:-1]), row_2023)
        self.assertIsNotNone(row_2023[-1])
        self.assertTrue(any(n.startswith('The breakdown "By race and ethnicity" isn\'t available for 2023-24') and
                            n.endswith("The total is shown.") for n in result["notes"]), result["notes"])

    def test_questions_a_trend_cannot_answer_yet_are_declined_with_the_latest_year_offered(self):
        page = self.run_request(req("count_schools", groups=["State: Connecticut"], year=Y(stated="since 2018", start=2018)))
        self.assertEqual(page["kind"], "decline")
        self.assertIn("over several years", page["message"])
        self.assertIn("the latest year", page["message"])

    def test_a_follow_up_changes_the_period(self):
        first = req("schools", measures=[M("DRVEF.ENRTOT")], schools=[S("Yale", 130794)], year=Y(stated="since 2015", start=2015))
        page = self.run_request(dict(first, year=Y(stated="the last three years", last=3)))   # the complete request (change A)
        self.assertEqual([r[0][:7] for r in page["table"]["rows"]], ["2022-23", "2023-24", "2024-25"])

    def test_the_trend_fields_come_through_from_the_model(self):
        y = rq.year_from_wire({"stated": "since 2015", "start": 2015, "kind": None})
        self.assertTrue(rq.is_trend(y))
        self.assertEqual((y["end"], y["last"], y["change"], y["membership"]), (None, None, False, None))
        self.assertFalse(rq.is_trend(rq.year_from_wire({"stated": "2023-24"})))
        year = rq.REPLY_SCHEMA["properties"]["requests"]["items"]["properties"]["year"]["properties"]
        for field in ("span", "start", "end", "last", "membership"):     # no nullable trend fields: with them the API
            self.assertNotIn("anyOf", year[field])                      # refused the reply shape as too large
        self.assertIsNone(rq.year_from_wire({"start": 0, "end": 0, "last": 0})["start"])
        one = rq.year_from_wire({"stated": "2022-23", "span": "one year", "start": 2022, "end": 2023, "last": 0})
        self.assertFalse(rq.is_trend(one))                                   # a single year, even with years written
        since = rq.year_from_wire({"span": "from a year on", "start": 2015, "end": 2024})
        self.assertEqual((since["start"], since["end"]), (2015, None))
        self.assertTrue(rq.year_from_wire({"span": "the change between two years", "start": 2015, "end": 2024})["change"])

    def test_a_single_year_question_is_unchanged(self):
        page = self.run_request(req("schools", measures=[M("DRVEF.ENRTOT")], schools=[S("Yale", 130794), S("Harvard", 166027)]))
        self.assertEqual(page["table"]["columns"][0], "School")
        self.assertEqual(page["chart"]["kind"], "bar")                       # a comparison: bars
        self.assertEqual(len(page["chart"]["points"]), 2)


def wire_reply(kind, request=None, words=""):
    """A reply as the model writes it (tags), for the AI's own search tests."""
    blank = dict(label="", operation="schools", measures=[], schools=[], groups=[], peers_of=None, conditions=[],
                 breakdown=None, split_by=None, sort=None, topic=None, outside=None, readings=[],
                 year=dict(stated=None, kind=None, span="one year", start=0, end=0, last=0, membership="each year"))
    return dict(kind=kind, search_words=words, requests=[dict(blank, **request)] if request else [], changes=[], chosen=[],
                decline=None)


def tag_of(user, name):
    """The tag the shortlist shown to the model gives an item, read from the prompt text."""
    import re
    found = re.search(r"([MSG]\d+) \| " + re.escape(name) + r" \|", user)
    return found.group(1) if found else None


class AISearch(unittest.TestCase):
    """Part 5d: when nothing on the shortlist fits, the model searches with its own words, at most twice."""

    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.TemporaryDirectory()
        cls.log = Log(cls.dir.name)

    @classmethod
    def tearDownClass(cls):
        cls.dir.cleanup()

    def scripted(self, steps):
        """A stand-in for the API: each step is a function of the prompt text that returns a wire reply."""
        prompts = []
        def call(system, user, model, schema=None):
            prompts.append(user)
            return json.dumps(steps[min(len(prompts), len(steps)) - 1](user)), {"input_tokens": 100, "output_tokens": 10}
        return call, prompts

    def test_a_search_brings_a_school_the_shortlist_lacked(self):
        """"Wazzu enrollment": no nickname row ("Mizzou" has one since 2026-12-02), so the word search misses the school; the model searches for it."""
        q = "Wazzu enrollment"
        self.assertIsNone(tag_of(interpret.render(shortlist.shortlist(q, DB), q)[0], "Washington State University"))
        call, prompts = self.scripted([
            lambda u: wire_reply("search", words="Washington State University"),
            lambda u: wire_reply("request", dict(operation="schools", measures=[dict(measure=tag_of(u, "Total  enrollment"), row=[])],
                                                 schools=[dict(name="Wazzu", school=tag_of(u, "Washington State University"))]))])
        state = {}
        page = answer.ask(q, state, self.log, DB, call=call)
        self.assertEqual(page["kind"], "answer", page.get("message"))
        self.assertEqual(page["table"]["rows"][0][0], "Washington State University")
        self.assertIn("SEARCHES LEFT: 2", prompts[0])
        self.assertIn("YOUR SEARCH: 'Washington State University'", prompts[1])
        self.assertIn("SEARCHES LEFT: 1", prompts[1])
        logged = json.loads(Path(self.dir.name, "questions.jsonl").read_text(encoding="utf-8").splitlines()[-1])
        self.assertEqual(logged["calls"], 2)
        self.assertEqual(logged["searches"][0]["words"], "Washington State University")
        self.assertIn("schools", logged["searches"][0]["added"])
        self.assertIn(236939, logged["shortlist"].values())          # the shortlist logged is the one the answer used

    def test_at_most_two_searches(self):
        call, prompts = self.scripted([lambda u: wire_reply("search", words="something that is not there")])
        page = answer.ask("frobnication index at yale", {}, self.log, DB, call=call)
        self.assertEqual(len(prompts), 3)                             # two searches, then no more
        self.assertIn("SEARCHES LEFT: 0", prompts[2])
        self.assertEqual(page["kind"], "decline")
        logged = json.loads(Path(self.dir.name, "questions.jsonl").read_text(encoding="utf-8").splitlines()[-1])
        self.assertEqual(len(logged["searches"]), 2)

    def test_a_tag_never_shown_is_still_rejected(self):
        call, _ = self.scripted([
            lambda u: wire_reply("search", words="University of Missouri"),
            lambda u: wire_reply("request", dict(measures=[dict(measure="M64", row=[])], schools=[dict(name="x", school="S16")]))])
        page = answer.ask("Mizzou enrollment", {}, self.log, DB, call=call)
        self.assertEqual(page["kind"], "wrong_reading")

    def test_search_can_be_turned_off(self):
        saved, config.AI_SEARCH = config.AI_SEARCH, False
        try:
            call, prompts = self.scripted([lambda u: wire_reply("search", words="University of Missouri")])
            page = answer.ask("Mizzou enrollment", {}, self.log, DB, call=call)
            self.assertIn("SEARCHES LEFT: 0", prompts[0])
            self.assertEqual(len(prompts), 1)
            self.assertEqual(page["kind"], "decline")
        finally:
            config.AI_SEARCH = saved

    def test_the_reply_shape_holds_the_search(self):
        props = rq.REPLY_SCHEMA["properties"]
        self.assertIn("search", props["kind"]["enum"])
        self.assertEqual(props["search_words"], {"type": "string"})  # plain text: nullable fields grow the grammar


class Part5dSearch(unittest.TestCase):
    """Part 5d decisions: system abbreviations, a system or one school, shared abbreviations, unclear school names,
    misspelled groups, and near-duplicate measures on the shortlist."""

    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.TemporaryDirectory()
        cls.log = Log(cls.dir.name)

    @classmethod
    def tearDownClass(cls):
        cls.dir.cleanup()

    def groups(self, q):
        return [g["name"] for g in shortlist.shortlist(q, DB)["groups"]]

    def ask(self, q, reply):
        return answer.ask(q, {}, self.log, DB, call=AISearch.scripted(None, [reply])[0])

    def test_system_abbreviations_find_their_system(self):
        for q, group in [("how many students at CUNY", "System: City University of New York"),
                         ("SUNY graduation rates", "System: State University of New York System"),
                         ("cal state tuition", "System: California State University"),
                         ("UC system admit rate", "System: University of California")]:
            self.assertIn(group, self.groups(q)[:3], q)

    def test_a_four_letter_word_missing_a_letter_is_corrected(self):
        fixed = shortlist.corrected("texs", shortlist.get_index(DB)["vocabulary"]).split()
        self.assertIn("texa", fixed)                                    # the index holds words trimmed: texas -> texa

    def test_misspelled_community_colleges_in_texas_find_both_groups(self):
        """"comunity colleges in texs retention": the public two-year group had ranked 108th among groups."""
        found = self.groups("comunity colleges in texs retention")
        self.assertIn("Public, 2-year", found)
        self.assertIn("State: Texas", found)

    def test_a_system_or_one_school_is_asked(self):
        """"UNC enrollment": the system and Chapel Hill are both on the shortlist; whichever the model picks, the app asks."""
        page = self.ask("UNC enrollment", lambda u: wire_reply("request", dict(
            measures=[dict(measure=tag_of(u, "Total  enrollment"), row=[])],
            schools=[dict(name="UNC", school=tag_of(u, "University of North Carolina at Chapel Hill"))])))
        self.assertEqual(page["kind"], "clarify")
        self.assertIn("can mean the system or one school", page["message"])
        self.assertEqual(len(page["options"]), 2)
        self.assertIn("University of North Carolina at Chapel Hill", page["options"])

    def test_the_models_search_words_do_not_ask_system_or_school(self):
        """"tamu enrollment": the model searched for "Texas A&M University"; the user never wrote a name that means
        the system, so no question."""
        short = shortlist.shortlist("tamu enrollment", DB)
        extended, _ = shortlist.extend(short, "Texas A&M University", DB)
        self.assertEqual(extended["either"], [])

    def test_the_school_named_in_full_is_not_asked(self):
        short = shortlist.shortlist("unc chapel hill sat scores", DB)
        self.assertEqual(short["either"], [])

    def test_a_shared_abbreviation_goes_to_the_picker(self):
        """"BU graduation rate": the model chose Boston University; BU is also Binghamton and Baylor, so the picker."""
        page = self.ask("BU graduation rate", lambda u: wire_reply("request", dict(
            measures=[dict(measure=tag_of(u, "Graduation rate - Bachelor degree within 6 years, total"), row=[])],
            schools=[dict(name="BU", school=tag_of(u, "Boston University"))])))
        self.assertEqual(page["kind"], "picker")
        names = " ".join(label for _, label in page["candidates"])
        for school in ("Boston University", "Binghamton University", "Baylor University"):
            self.assertIn(school, names)

    def test_u_of_m_goes_to_the_picker(self):
        page = self.ask("U of M graduation rate", lambda u: wire_reply("request", dict(
            measures=[dict(measure=tag_of(u, "Graduation rate - Bachelor degree within 6 years, total"), row=[])],
            schools=[dict(name="U of M", school=tag_of(u, "University of Michigan-Ann Arbor"))])))
        self.assertEqual(page["kind"], "picker")
        names = " ".join(label for _, label in page["candidates"])
        self.assertIn("University of Michigan-Ann Arbor", names)
        self.assertIn("University of Minnesota-Twin Cities", names)

    def test_a_nickname_for_one_school_is_unaffected(self):
        page = self.ask("Mizzou tuition", lambda u: wire_reply("search", words="University of Missouri") if "YOUR SEARCH" not in u
                        else wire_reply("request", dict(measures=[dict(measure=tag_of(u, "Tuition and fees, 2024-25"), row=[])],
                                                        schools=[dict(name="Mizzou", school=tag_of(u, "University of Missouri-Columbia"))])))
        self.assertNotEqual(page["kind"], "picker")

    def test_a_decline_naming_an_unclear_school_goes_to_the_picker(self):
        """"RTI graduation rate": the model declined; RTI names no school, so the picker offers the nearest (RIT)."""
        for q in ("RTI graduation rate", "is rti a real college"):
            reply = dict(wire_reply("decline", dict(schools=[dict(name="RTI", school=None)])),
                         decline=dict(reason="no such school", wanted="RTI", missing="other", closest="", about=None))
            page = self.ask(q, lambda u: reply)
            self.assertEqual(page["kind"], "picker", q)
            self.assertIn("Rochester Institute of Technology", " ".join(label for _, label in page["candidates"]), q)

    def test_an_unresolved_nickname_offers_its_school_first(self):
        """A run found the model leaving UConn unresolved; the picker then had nothing to offer."""
        reply = wire_reply("request", dict(schools=[dict(name="UConn", school=None)]))
        page = self.ask("UConn enrollment", lambda u: dict(reply, requests=[dict(reply["requests"][0],
                        measures=[dict(measure=tag_of(u, "Total  enrollment"), row=[])])]))
        self.assertEqual(page["kind"], "picker")
        self.assertTrue(page["candidates"][0][1].startswith("University of Connecticut"), page["candidates"][:2])

    def test_a_direct_nickname_resolves_even_when_left_empty(self):
        reply = wire_reply("request", dict(schools=[dict(name="yale", school=None)]))
        page = self.ask("yale enrollment", lambda u: dict(reply, requests=[dict(reply["requests"][0],
                        measures=[dict(measure=tag_of(u, "Total  enrollment"), row=[])])]))
        self.assertEqual(page["kind"], "answer")

    def test_near_duplicates_are_listed_once(self):
        short = shortlist.shortlist("graduation rate at Yale", DB)
        ids = [m["id"] for m in short["measures"]]
        self.assertIn("DRVGR.GRRTTOT", ids)
        for variant in ("DRVGR.GRRTW", "DRVGR.GRRTM", "DRVGR.GRRTHS", "DRVGR.GRRTBK"):
            self.assertNotIn(variant, ids)
        total = next(m for m in short["measures"] if m["id"] == "DRVGR.GRRTTOT")
        self.assertIn("women", total["variants"])
        self.assertIn("graduation rate", interpret.render(short, "x")[0].lower())
        self.assertIn("also by subgroup", interpret.render(short, "x")[0])

    def test_the_subgroup_asked_for_is_the_one_listed(self):
        ids = [m["id"] for m in shortlist.shortlist("graduation rate for women at Yale", DB)["measures"]]
        self.assertIn("DRVGR.GRRTW", ids)
        self.assertNotIn("DRVGR.GRRTM", ids)


class Part5dDecisions(unittest.TestCase):
    """The owner's decisions on the Part 5d report: word abbreviations, finance pairings, LSTUDY, years outside."""

    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.TemporaryDirectory()
        cls.log = Log(cls.dir.name)

    @classmethod
    def tearDownClass(cls):
        cls.dir.cleanup()

    def names(self, name):
        return [c["name"] for c in shortlist.search_schools(name, DB)][:5]

    def test_abbreviated_words_in_school_names(self):
        self.assertIn("Wayne State University", self.names("wayne st"))
        self.assertTrue(all(n.startswith("Pennsylvania State University") for n in self.names("penn st")))   # campuses
                                                # (the main campus's name lacks "penn": it is not first; see the report)
        self.assertEqual(self.names("st. olaf")[0], "St Olaf College")

    def test_finance_concepts_are_paired_by_form(self):
        """Yale reports on the FASB form: whichever form's line the model names, Yale gets its own form's figure."""
        db = sqlite3.connect(DB)
        cases = {"F_F1A.F1B01": "F2D01", "F_F3.F3D01": "F2D01", "F_F1A.F1D02": "F2B02", "F_F1A.F1D01": "F2B01"}
        for named, own in cases.items():
            page = answer.run_direct(req("schools", measures=[M(named)], schools=[S("Yale", 130794)]), {}, self.log, DB, "[t]")
            yale = db.execute(f"SELECT {own} FROM F_F2 WHERE UNITID = 130794 AND year = 2024").fetchone()[0]
            self.assertEqual(page["table"]["rows"][0][1], show.fmt((yale, "dollars")), named)

    def test_level_of_student_is_a_row_choice(self):
        page = answer.run_direct(req("schools", measures=[M("EFA.LSTUDY")], schools=[S("Yale", 130794)]), {}, self.log, DB, "[t]")
        self.assertEqual(page["kind"], "clarify")
        self.assertNotIn("EFA.LSTUDY", [m["id"] for m in shortlist.shortlist("level of student at yale", DB)["measures"]])

    def test_years_outside_offer_the_years_held(self):
        q = "Enrollment at Yale in 1990"
        short = shortlist.shortlist(q, DB)
        user = interpret.render(short, q)[0]
        self.assertFalse([o for o in short["outside"] if o["topic"].startswith("Years outside")])   # 2026-11-25: the code
        reply = wire_reply("request", dict(measures=[dict(measure=tag_of(user, "Total  enrollment"), row=[])],  # decides
                                           schools=[dict(name="Yale", school=tag_of(user, "Yale University"))],
                                           year=dict(stated="1990", kind="", span="one year", start=1990, end=0, last=0,
                                                     membership="each year")))
        state = {}
        page = answer.ask(q, state, self.log, DB, call=AISearch.scripted(None, [lambda u: reply])[0])
        self.assertEqual(page["kind"], "decline")
        self.assertIn("so I can't show 1990", page["message"])
        self.assertIn("NCES IPEDS Data Center for earlier years", page["message"])   # the row's pointer
        self.assertIsNotNone(state["last_decline"]["closest"]["request"])


class Part5e(unittest.TestCase):
    """Part 5e: the written summary and its number check, the status line, the single-number tile."""

    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.TemporaryDirectory()
        cls.log = Log(cls.dir.name)
        cls.page = answer.run_direct(req("schools", measures=[M("DRVEF.ENRTOT")], schools=[S("Yale", 130794), S("Harvard", 166027)]),
                                     {}, cls.log, DB, "[t]")

    @classmethod
    def tearDownClass(cls):
        cls.dir.cleanup()

    def test_the_number_check(self):
        from path.summary import numbers_check
        table = ["Yale University", "15,564", "Harvard University", "30,259", "Fall 2024", "12.3%", "$22,408", "1,234,567"]
        self.assertEqual(numbers_check("Yale enrolled 15,564 students in fall 2024; Harvard 30,259.", table), [])
        self.assertEqual(numbers_check("About 12% were awarded aid; the price was $22,408; about 1.2 million in all.", table), [])
        self.assertEqual(numbers_check("Harvard enrolled 14,695 more students than Yale.", table), ["14,695"])
        self.assertEqual(numbers_check("The share was 13%.", table), ["13%"])
        period = ["(July 1, 2023 - June 30, 2024)"]                   # a year label is its two years (P4)
        self.assertEqual(numbers_check("That is the 2023-24 award year.", period), [])
        self.assertEqual(numbers_check("That is the 2024-25 award year.", period), ["2025"])

    def summarize(self, text):
        return answer.summarize(self.page, {"conversation_id": "t", "turns": 1}, self.log,
                                call=lambda system, user, model, on_text=None: (text, {"input_tokens": 300, "output_tokens": 40}))

    def last_logged(self):
        return json.loads(Path(self.dir.name, "summaries.jsonl").read_text(encoding="utf-8").splitlines()[-1])

    def test_a_summary_whose_numbers_check_out_is_kept(self):
        rows = self.page["table"]["rows"]
        self.assertIsNotNone(self.summarize(f"Fall 2024 enrollment was {rows[0][1]} at Yale and {rows[1][1]} at Harvard."))
        self.assertTrue(self.last_logged()["kept"])
        self.assertGreater(self.last_logged()["cost_usd"], 0)

    def test_a_summary_with_a_number_not_in_the_table_is_dropped_and_logged(self):
        self.assertIsNone(self.summarize("Harvard enrolled 14,695 more students than Yale."))
        self.assertFalse(self.last_logged()["kept"])
        self.assertEqual(self.last_logged()["missing"], ["14,695"])

    def test_no_summary_for_what_data_exists(self):
        topic = answer.run_direct(req("data_exists", measures=[M("DRVADM.DVADM01")]), {}, self.log, DB, "[t]")
        self.assertIsNone(answer.summarize(topic, {}, self.log, call=lambda *a, **k: ("x", {"input_tokens": 1, "output_tokens": 1})))

    def test_penn_state_reads_as_the_main_campus_with_the_others_offered(self):
        """Owner decision 2026-12-02 (9.11): a multi-campus name is its main campus, said, with the other campuses offered."""
        reply = wire_reply("request", dict(schools=[dict(name="penn state", school=None)]))
        page = answer.ask("penn state enrollment", {}, self.log, DB, call=AISearch.scripted(None, [lambda u: dict(
            reply, requests=[dict(reply["requests"][0], measures=[dict(measure=tag_of(u, "Total  enrollment"), row=[])])])])[0])
        self.assertEqual(page["kind"], "answer")
        self.assertEqual(page["table"]["rows"][0][0], "Pennsylvania State University-Main Campus")
        self.assertIn("the main campus", page["interpreted"])
        self.assertGreaterEqual(len(page["offers"]), 3)                  # the other campuses, as buttons

    def test_an_empty_summary_is_not_kept(self):
        self.assertIsNone(self.summarize("   "))

    def test_the_summary_sees_only_the_result(self):
        seen = []
        answer.summarize(self.page, {}, self.log,
                         call=lambda system, user, model, on_text=None: (seen.append(user) or "x", {"input_tokens": 1, "output_tokens": 1}))
        self.assertTrue(seen[0].startswith("WHAT THE TABLE SHOWS:"))
        self.assertIn("Yale University", seen[0])

    def test_status_line_steps(self):
        self.assertEqual(answer.status("searching"), "Searching for more matching data\u2026")
        steps = []
        def step(u):
            if "YOUR SEARCH" not in u:
                return wire_reply("search", words="University of Missouri")
            return wire_reply("request", dict(measures=[dict(measure=tag_of(u, "Total  enrollment"), row=[])],
                                              schools=[dict(name="Mizzou", school=tag_of(u, "University of Missouri-Columbia"))]))
        answer.ask("Mizzou enrollment", {}, self.log, DB, call=AISearch.scripted(None, [step])[0], progress=steps.append)
        self.assertEqual(steps, ["finding", "reading", "searching", "getting"])

    def test_the_single_number_tile(self):
        one = answer.run_direct(req("schools", measures=[M("DRVEF.ENRTOT")], schools=[S("Yale", 130794)]), {}, self.log, DB, "[t]")
        self.assertEqual(one["tile"]["label"], one["table"]["columns"][1])
        self.assertEqual(one["tile"]["value"], one["table"]["rows"][0][1])
        self.assertEqual(one["tile"]["who"], "Yale University")
        self.assertEqual(one["tile"]["period"], "Fall 2024")
        self.assertIsNone(self.page["tile"])                                     # two schools: no tile
        group = answer.run_direct(req("group", measures=[M("DRVEF.ENRTOT")], groups=["Ivy League"]), {}, self.log, DB, "[t]")
        self.assertEqual(group["tile"]["value"], group["table"]["rows"][0][1])
        trend = answer.run_direct(req("schools", measures=[M("DRVEF.ENRTOT")], schools=[S("Yale", 130794)],
                                      year=dict(rq.no_year(), stated="since 2020", start=2020)), {}, self.log, DB, "[t]")
        self.assertIsNone(trend["tile"])



def explain_tag(user, name):
    """The C or D tag the shortlist shown to the model gives a concept or glossary entry, read from the prompt text."""
    import re
    found = re.search(r"([CD]\d+) \| " + re.escape(name) + r" \|", user)
    return found.group(1) if found else None


class Explanations(unittest.TestCase):
    """Part 5f: "what does X mean" from the concepts table, then the glossary (with its edition and the app's own
    convention), then the measures; general knowledge only when none of these explains the word, labelled and logged.
    Data questions whose words match glossary entries still return data."""

    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.TemporaryDirectory()
        cls.log = Log(cls.dir.name)

    @classmethod
    def tearDownClass(cls):
        cls.dir.cleanup()

    def define(self, question, pick):
        """Ask, with a model reply that puts in `explain` the tags `pick` chooses from the prompt."""
        def call(system, user, model, schema=None):
            got = pick(user)
            return json.dumps(wire_reply("request", dict(operation="define", topic=question,
                                                         explain=[t for t in got.get("explain", []) if t],
                                                         general=got.get("general", "")))),                 {"input_tokens": 100, "output_tokens": 10}
        return answer.ask(question, {}, self.log, DB, call=call)

    def last_row(self):
        return json.loads((Path(self.dir.name) / "questions.jsonl").read_text(encoding="utf-8").splitlines()[-1])

    def test_data_questions_that_match_glossary_words_keep_their_measures(self):
        for q, mid in (("retention rate at Yale", "EFD.RET_PCF"), ("net price for Harvard", "COST2_NETPRICE.NPIST2"),
                       ("graduation rate for public universities in Texas", "DRVGR.GBA6RTT")):
            s = shortlist.shortlist(q, DB)
            self.assertIn(mid, [m["id"] for m in s["measures"]], q)
            self.assertLessEqual(len(s["glossary"]), 3)
            self.assertLessEqual(len(s["concepts"]), 3)
        page = answer.run_direct(req("schools", measures=[M("EFD.RET_PCF")], schools=[S("Yale", 130794)]), {}, self.log, DB, "[t]")
        self.assertEqual(page["kind"], "answer")
        self.assertTrue(page["table"]["rows"])

    def test_the_explanation_sections_do_not_change_a_data_questions_measures(self):
        """The two new sections are searched on their own word weights: the measures and their order are the same as
        with an index built without them."""
        index = shortlist.get_index(DB)
        saved_kinds = {k: index[k] for k in ("concepts", "glossary")}
        q = "retention rate at Yale"
        with_them = [m["id"] for m in shortlist.shortlist(q, DB)["measures"]]
        try:
            for k in saved_kinds:
                index[k] = (shortlist.BM25([], {}), {})
            without = [m["id"] for m in shortlist.shortlist(q, DB)["measures"]]
        finally:
            index.update(saved_kinds)
        self.assertEqual(with_them, without)

    def test_concept_comes_first_then_the_glossary_with_its_edition(self):
        q = "what is an adjusted cohort?"
        page = self.define(q, lambda u: dict(explain=[explain_tag(u, "Adjusted cohort")]))     # the concept's tag
        self.assertEqual(page["kind"], "answer")
        self.assertTrue(page["message"].startswith("**Adjusted cohort**: The group of students a rate is calculated on"))
        self.assertIn("*Source: IPEDS glossary 2025-26", page["message"])
        s = shortlist.shortlist(q, DB)
        u = interpret.render(s, q)[0]
        c, d = explain_tag(u, "Adjusted cohort"), next(g["tag"] for g in s["glossary"] if g["term"] == "Adjusted cohort")
        page = self.define(q, lambda u: dict(explain=[d, c]))          # the concept still comes first
        self.assertLess(page["message"].index("The group of students"), page["message"].index("(IPEDS glossary, 2025-26 edition)"))
        self.assertIn("**Adjusted cohort** (IPEDS glossary, 2025-26 edition): The result of removing any allowable exclusions",
                      page["message"])
        self.assertIsNone(page.get("summary"))

    def test_glossary_entry_is_followed_by_the_apps_convention(self):
        q = "what does net price mean?"
        page = self.define(q, lambda u: dict(explain=[explain_tag(u, "Net price")]))
        self.assertIn("**Net price** (IPEDS glossary, 2025-26 edition): The Higher Education Act", page["message"])
        self.assertIn("In this app: Net price is reported one year behind the rest of the release", page["message"])
        self.assertLess(page["message"].index("Higher Education Act"), page["message"].index("In this app:"))

    def test_historical_carnegie_entries_are_never_offered(self):
        for q in ("what is a Carnegie liberal arts baccalaureate college?", "what does R1 Carnegie classification mean?",
                  "what is a doctoral research university extensive"):
            s = shortlist.shortlist(q, DB)
            self.assertFalse([g for g in s["glossary"] if "carnegie" in g["term"].lower()], q)
        db = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
        self.assertEqual(db.execute("SELECT COUNT(*) FROM dict_glossary WHERE term LIKE '%(Carnegie)%' AND historical IS NULL").fetchone()[0], 0)
        db.close()

    def test_a_general_explanation_is_labelled_and_logged(self):
        page = self.define("what is a bursar?", lambda u: dict(explain=[], general="The office that handles student bills."))
        self.assertEqual(page["message"], "General explanation, not from IPEDS documentation: The office that handles student bills.")
        self.assertTrue(self.last_row()["general_explanation"])

    def test_a_general_explanation_with_a_number_is_not_shown(self):
        page = self.define("what is a bursar?", lambda u: dict(explain=[], general="About 90% of colleges have one."))
        self.assertNotIn("90", page["message"])
        self.assertIn("I couldn't find data on", page["message"])

    def test_a_measure_is_explained_with_its_period_year_rule_and_breaks(self):
        page = answer.run_direct(req("define", measures=[M("DRVOM.OM1TotlAwdp6")]), {}, self.log, DB, "[t]")
        self.assertIn("Outcome Measures cohorts changed in 2017-18", page["message"])     # the comparability break
        page = answer.run_direct(req("define", measures=[M("EFB.EFBAGE")]), {}, self.log, DB, "[t]")
        self.assertIn("Enrollment by age is optional for schools to report in even-numbered years", page["message"])

    def test_explain_and_general_are_read_only_for_define(self):
        tags = {"C1": ("concepts", "Adjusted cohort"), "D2": ("glossary", "Cohort")}
        wire = wire_reply("request", dict(operation="define", topic="", explain=["C1", "D2"], general="An idea."))["requests"][0]
        r = rq.request_from_wire(wire, tags)
        self.assertEqual(r["explain"], [dict(kind="concepts", key="Adjusted cohort"), dict(kind="glossary", key="Cohort")])
        self.assertIsNone(r["topic"])
        self.assertEqual(r["general"], "An idea.")
        r = rq.request_from_wire(dict(wire, operation="schools"), tags)
        self.assertEqual((r["explain"], r["general"]), ([], None))   # never read for a data question
        self.assertEqual(rq.to_wire(rq.request_from_wire(wire, tags), tags)["explain"], ["C1", "D2"])

    def test_explanations_name_no_internal_files(self):
        db = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
        for row in db.execute("SELECT concept, explanation, source, app_convention FROM dict_concepts"):
            for text in row[1:]:
                self.assertNotRegex(text or "", r"\.csv|\.md|_[a-z]+|dict_", row[0])
        db.close()

    def test_dashes_reach_the_model_as_hyphens(self):
        seen = []
        def call(system, user, model, schema=None):
            seen.append(user)
            return json.dumps(wire_reply("request", dict(operation="define", topic="dashes"))), {"input_tokens": 1, "output_tokens": 1}
        answer.ask("bachelor’s degrees in 2014–15 and 2015—16", {}, self.log, DB, call=call)
        self.assertIn("2014-15 and 2015-16", seen[0])
        self.assertNotRegex(seen[0], "[–—]")

    def test_explanation_tags_must_be_on_the_shortlist(self):
        page = self.define("what is a widget?", lambda u: dict(explain=["C4"]))
        self.assertNotEqual(page["kind"], "answer")                     # C4 is not on this question's shortlist



class ConventionSentences(unittest.TestCase):
    """Owner decision 2026-11-25: each convention sentence in concepts.csv describes what the app does. Each sentence
    is checked here against the app's behaviour or the dictionary row it rests on; a sentence with no check fails."""

    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.TemporaryDirectory()
        cls.log = Log(cls.dir.name)
        cls.db = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)

    @classmethod
    def tearDownClass(cls):
        cls.db.close()
        cls.dir.cleanup()

    def run_(self, r):
        return answer.run_direct(r, {}, self.log, DB, "[t]")

    def default(self, term):
        return self.db.execute("SELECT reading, measure FROM dict_terms WHERE term=? AND is_default='yes' AND status='in use'",
                               (term,)).fetchone()

    def trend(self, group):
        return self.run_(req("group", measures=[M("DRVEF.ENRTOT")], groups=[group],
                             year=dict(rq.no_year(), span="a range of years", start=2020, end=2024)))

    def test_every_convention_sentence_has_a_check(self):
        checked = {"Published price versus net price", "Provisional versus final data", "Title IV institution", "Imputation",
                   "Fall enrollment versus 12-month enrollment", "Instructional staff versus faculty status",
                   "Pell grants as an income measure", "Carnegie classification", "GASB and FASB finance forms"}
        have = {c for c, conv in self.db.execute("SELECT concept, app_convention FROM dict_concepts") if conv}
        self.assertEqual(have, checked)

    def test_net_price_defaults_to_grant_aided_students(self):
        self.assertEqual(self.default("net price")[0], "Students awarded grant or scholarship aid")

    def test_answers_from_the_provisional_release_say_so(self):
        page = self.run_(req("schools", measures=[M("DRVEF.ENRTOT")], schools=[S("Yale", 130794)]))
        self.assertIn("provisional", " ".join(page["warnings"]))

    def test_no_group_means_title_iv_schools_in_the_50_states_and_dc(self):
        statement = self.db.execute("SELECT statement FROM group_list WHERE group_name='National universe'").fetchone()[0]
        self.assertIn("50 states and DC, Title IV participating", statement)

    def test_imputed_figures_are_not_labelled(self):
        self.assertFalse([r for r in self.db.execute("SELECT term FROM dict_terms WHERE statement LIKE '%imputed%'")])

    def test_enrollment_defaults_to_fall_headcount_and_12_month_can_be_asked(self):
        self.assertEqual(self.default("enrollment")[1], "DRVEF.ENRTOT")
        self.assertTrue(self.db.execute("SELECT 1 FROM dict_terms WHERE term='enrollment' AND reading LIKE '12-month%'").fetchone())

    def test_faculty_asks_which_is_meant(self):
        readings = {r for r, a in self.db.execute("SELECT reading, always_ask FROM dict_terms WHERE term='faculty'") if a == "yes"}
        self.assertEqual(readings, {"Instructional staff", "All staff with faculty status"})   # and test_always_ask_term_and_option_buttons

    def test_low_income_shows_the_pell_share(self):
        self.assertEqual(self.default("low-income")[1], "SFA.UPGRNTP")

    def test_carnegie_r1_is_2025_and_a_trend_uses_the_latest_list(self):
        self.assertEqual(self.db.execute("SELECT \"column\" FROM dict_school_groups WHERE words LIKE 'R1%'").fetchone()[0], "CARNEGIERSCH")
        page = self.trend("Research 1: Very High Spending and Doctorate Production")
        self.assertIn("every year counts the schools in the group in 2024-25", page["interpreted"])
        self.assertNotIn("belonged to it that year", page["interpreted"])
        self.assertFalse(page.get("offers"))                    # no "today's schools" button: it would change nothing
        page = self.trend("State: Texas")                       # a group with each year's own list: unchanged
        self.assertIn("belonged to it that year", page["interpreted"])

    def test_a_group_finance_figure_is_shown_for_each_form(self):
        page = self.run_(req("group", measures=[M("rate:Core expenses per FTE student")]))   # and test_finance_is_split_by_reporting_form
        self.assertEqual(len(page["table"]["rows"]), 3)



class YearsHeldByCode(unittest.TestCase):
    """Owner decision 2026-11-25: only the code decides whether the years asked for are held; the model never declines,
    or adds a note, on that basis. The question is the logged one: "How many bachelor's degrees did Yale award in
    2014–15?" (held: the 2015-16 release covers July 2014 to June 2015; 1,327)."""
    Q = "How many bachelor’s degrees did Yale award in 2014–15?"

    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.TemporaryDirectory()
        cls.log = Log(cls.dir.name)

    @classmethod
    def tearDownClass(cls):
        cls.dir.cleanup()

    def request(self):
        return req("schools", measures=[M("DRVC.BASDEG")], schools=[S("Yale", 130794)],
                   year=dict(rq.no_year(), stated="2014-15", span="one year", start=2014, end=2015))

    def test_the_model_cannot_decline_or_add_a_note_for_years(self):
        self.assertNotIn("years", rq.REPLY_SCHEMA["properties"]["decline"]["properties"]["missing"]["enum"])
        s = shortlist.shortlist(self.Q, DB)
        self.assertFalse([o for o in s["outside"] if o["topic"].startswith("Years outside")])
        self.assertIn("app checks which years it holds", interpret.INSTRUCTIONS)

    def test_2014_15_is_answered_without_a_note_on_earlier_years(self):
        page = answer.ask(self.Q, {}, self.log, DB, call=saved(reply_request(self.request())))
        self.assertEqual(page["kind"], "answer")
        self.assertEqual(page["table"]["rows"][0][1], "1,327")
        self.assertIn("July 1, 2014 - June 30, 2015", page["interpreted"])
        self.assertNotIn("Earlier years", page["interpreted"] + (page.get("message") or ""))

    def test_a_years_decline_from_an_older_reply_is_checked_by_the_code(self):
        reply = dict(kind="decline", request=self.request(), edit=None, options=[], chosen=[],
                     decline=dict(reason="", wanted="", missing="years", closest="", about=None))
        page = answer.ask(self.Q, {}, self.log, DB, call=saved(reply))
        self.assertEqual((page["kind"], page["table"]["rows"][0][1]), ("answer", "1,327"))

    def test_years_not_held_are_declined_by_the_code_with_the_pointer(self):
        r = req("schools", measures=[M("DRVC.BASDEG")], schools=[S("Yale", 130794)],
                year=dict(rq.no_year(), stated="2009-10", span="one year", start=2009, end=2010))
        page = answer.ask("Yale bachelor's degrees in 2009-10", {}, self.log, DB, call=saved(reply_request(r)))
        self.assertEqual(page["kind"], "decline")
        self.assertIn("so I can't show 2009-10", page["message"])
        self.assertIn("NCES IPEDS Data Center", page["message"])



class ChangeOrder1(unittest.TestCase):
    """Stage 6, Part 6.0 (owner decisions 2026-11-25): (a) the years a measure is held; (b) a figure held for several
    years in one table is read from each release's own column, with earlier-year columns only for the years no loaded
    release covers, labelled with the release they came from."""

    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.TemporaryDirectory()
        cls.log = Log(cls.dir.name)
        cls.db = latest_only(sqlite3.connect(f"file:{DB}?mode=ro", uri=True))

    @classmethod
    def tearDownClass(cls):
        cls.db.close()
        cls.dir.cleanup()

    def run_(self, r):
        return answer.run_direct(r, {}, self.log, DB, "[t]")

    def raw(self, table, column, unitid, year):
        con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
        try:
            return con.execute(f'SELECT "{column}" FROM "{table}" WHERE UNITID=? AND year=?', (unitid, year)).fetchone()[0]
        finally:
            con.close()

    def test_an_earlier_year_column_is_its_own_release_figure(self):
        """Done-when check: Yale's net price for 2022-23 is $26,044, read from the 2023-24 release."""
        page = self.run_(req("schools", measures=[M("COST2_NETPRICE.NPGRN1")], schools=[S("Yale", 130794)]))
        self.assertEqual(page["table"]["rows"][0][1], "$26,044")
        self.assertIn("2022-23", page["interpreted"])
        self.assertEqual(self.raw("SFA_P2", "NPGRN2", 130794, 2023), 26044)

    def test_a_trend_reads_each_releases_own_column(self):
        page = self.run_(req("schools", measures=[M("COST2_NETPRICE.NPGRN2")], schools=[S("Harvard", 166027)],
                             year=dict(rq.no_year(), span="a range of years", start=2014, end=2023)))
        for row in page["table"]["rows"]:
            release = int(row[0][:4])
            table = "COST2_NETPRICE" if release == 2024 else "SFA_P2"
            self.assertEqual(row[2], f"${self.raw(table, 'NPGRN2', 166027, release):,.0f}", row)

    def test_years_before_the_releases_come_from_the_earliest_release_labelled(self):
        page = self.run_(req("schools", measures=[M("COST2_NETPRICE.NPGRN2")], schools=[S("Harvard", 166027)],
                             year=dict(rq.no_year(), span="a range of years", start=2012, end=2016)))
        rows = {r[1]: r for r in page["table"]["rows"]}
        self.assertEqual(rows["2012-13"][2], f"${self.raw('SFA_P2', 'NPGRN0', 166027, 2015):,.0f}")   # $16,445
        self.assertEqual(rows["2013-14"][2], f"${self.raw('SFA_P2', 'NPGRN1', 166027, 2015):,.0f}")
        self.assertIn("2012-13, 2013-14: as reported in the 2015-16 release.", " ".join(page["notes"]))
        self.assertIn("*", rows["2012-13"][0])
        self.assertNotIn("*", rows["2015-16"][0].replace("*1", ""))

    def test_several_earlier_columns_named_together_become_one_trend(self):
        page = self.run_(req("schools", measures=[M("COST2_NETPRICE.NPIST0"), M("COST2_NETPRICE.NPIST1"),
                                                  M("COST2_NETPRICE.NPIST2")], schools=[S("Ohio State", 204796)]))
        self.assertEqual([r[1] for r in page["table"]["rows"]], ["2021-22", "2022-23", "2023-24"])
        self.assertEqual(page["chart"]["kind"], "line")

    def test_years_held_in_what_data_exists(self):
        r = req("data_exists", measures=[M("COST2_NETPRICE.NPGRN2"), M("DRVGR.GBA6RTT"), M("IC_PCCAMPUSES.PCCHG1AY2")])
        page = self.run_(r)
        held = {row[0]: row[2] for row in page["table"]["rows"]}
        self.assertEqual(page["table"]["columns"], ["Measure", "Latest period", "Years held", "Set up in this app"])
        self.assertIn("2014-15 to 2023-24 (10 releases); 2012-13, 2013-14 as reported in the 2015-16 release",
                      [v for k, v in held.items() if "net price" in k.lower()][0])
        self.assertIn("students who entered in fall 2009 to fall 2018 (10 releases)", held.values())
        self.assertIn("2018-19, 2019-20 as reported in the 2021-22 release", [v for k, v in held.items() if "Branch" in k][0])
        self.assertFalse(page.get("offers"))            # no schools or group named: nothing to offer

    def test_figures_asked_beside_the_years_are_offered_as_a_button(self):
        state = {}
        r = req("data_exists", measures=[M("DRVADM.DVADM01")], groups=["Ivy League"])
        page = answer.ask("Which years are available for Ivy League admission rates? Compare the latest available year.",
                          state, self.log, DB, call=saved(reply_request(r)))
        self.assertIn("Fall 2015 to Academic year Fall 2024 (10 releases)", page["message"])
        self.assertEqual(len(page["offers"]), 1)
        figures = answer.take_offer(0, state, self.log, DB)
        self.assertEqual((figures["kind"], len(figures["table"]["rows"])), ("answer", 8))   # the eight schools, ranked

    def test_cost_of_attendance_defaults_to_the_published_total_price(self):
        """Owner decision 2026-11-25: "cost of attendance" is the published total price (held in all ten releases); the
        net-price-table cost is a reading of its own, never the default."""
        default = self.db.execute("SELECT measure FROM dict_terms WHERE term='cost of attendance' AND is_default='yes'").fetchall()
        self.assertEqual(default, [("DRVCOST.CINSON",)])
        profile = self.db.execute("SELECT reading FROM dict_terms WHERE term='cost' AND is_default='yes'").fetchall()
        self.assertEqual({r for (r,) in profile}, {"Cost profile"})          # "cost" keeps the profile
        page = self.run_(req("schools", measures=[M("DRVCOST.CINSON")], schools=[S("MIT", 166683)],
                             readings=[dict(term="cost of attendance", reading="Published total price (on campus, in-state)")],
                             year=dict(rq.no_year(), span="from a year on", start=2015)))
        self.assertEqual(len(page["table"]["rows"]), 10)
        self.assertNotIn("not collected", [r[2] for r in page["table"]["rows"]])
        self.assertEqual(self.db.execute("SELECT is_default FROM dict_terms WHERE term='cost of attendance' AND measure='COST2_NETPRICE.COAGS2'")
                         .fetchone()[0], "no")

    def test_a_cost_used_only_when_asked_gives_the_default_otherwise(self):
        """terms.csv only_when_asked: the net-price-table cost named without its reading is read as the published total
        price; with its reading chosen, it is kept, with that reading's own statement."""
        mit = [S("MIT", 166683)]
        page = self.run_(req("schools", measures=[M("COST2_NETPRICE.COAT42")], schools=mit,
                             year=dict(rq.no_year(), span="from a year on", start=2015)))
        self.assertTrue(page["interpreted"].startswith("Total price, in-state students living on campus"))
        self.assertIn("Cost of attendance is read as the published total price", page["interpreted"])
        self.assertEqual(len(page["table"]["rows"]), 10)
        page = self.run_(req("schools", measures=[M("COST2_NETPRICE.COAT40"), M("COST2_NETPRICE.COAT42")], schools=mit))
        self.assertTrue(page["interpreted"].startswith("Total price, in-state students living on campus"))   # one measure
        asked = req("schools", measures=[M("COST2_NETPRICE.COAT42")], schools=mit,
                    readings=[dict(term="cost of attendance", reading="Cost of attendance for students awarded Title IV federal aid")])
        page = self.run_(asked)
        self.assertTrue(page["interpreted"].startswith("Total cost of attendance, students awarded Title IV"))
        self.assertIn("calculate net price for students awarded Title IV", page["interpreted"])
        self.assertNotIn("read as the published total price", page["interpreted"])

    def test_which_years_reads_as_data_exists(self):
        self.assertIn("which years are held", interpret.INSTRUCTIONS)



class Part6a(unittest.TestCase):
    """Stage 6, Part 6a (owner decisions 2026-11-25): a group plus named schools; a trend that names no figure; schools
    named several turns earlier; two requests answered together; no "choose an option" with nothing pending; and the
    cost corrections (the term's default always offered; readings used only when asked marked on the shortlist)."""
    IVY_PLUS = [166683, 243744]                         # MIT and Stanford
    WORCESTER = ("Worcester Polytechnic Institute, Case Western Reserve University, Stevens Institute of Technology, "
                 "Drexel University and Northeastern University")

    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.TemporaryDirectory()
        cls.log = Log(cls.dir.name)

    @classmethod
    def tearDownClass(cls):
        cls.dir.cleanup()

    def run_(self, r):
        return answer.run_direct(r, {}, self.log, DB, "[t]")

    def ask(self, q, reply, state):
        return answer.ask(q, state, self.log, DB, call=saved(reply))

    def test_a_group_plus_named_schools(self):
        page = self.run_(req("rank", measures=[M("DRVGR.GBA6RTT")], groups=["Ivy League"], plus_schools=self.IVY_PLUS))
        self.assertEqual(len(page["table"]["rows"]), 10)
        self.assertIn("The eight Ivy League schools, plus Massachusetts Institute of Technology and Stanford University",
                      page["interpreted"])
        years = dict(rq.no_year(), span="a range of years", start=2022, end=2024)
        trend = self.run_(req("group", measures=[M("DRVEF.ENRTOT")], groups=["Ivy League"], plus_schools=self.IVY_PLUS, year=years,
                              schools_shown="total"))         # the total: a small group's trend is otherwise each school
        alone = self.run_(req("group", measures=[M("DRVEF.ENRTOT")], groups=["Ivy League"], year=years, schools_shown="total"))
        num = lambda c: int(str(c).replace(",", ""))
        for with_, without_ in zip(trend["table"]["rows"], alone["table"]["rows"]):
            self.assertGreater(num(with_[2]), num(without_[2]))      # MIT and Stanford added in every year

    def test_an_added_school_must_be_on_the_shortlist(self):
        wire = wire_reply("request", dict(operation="rank", plus_schools=["S9"]))["requests"][0]
        unknown = []
        rq.request_from_wire(wire, {}, unknown)
        self.assertEqual(unknown, ["S9"])

    def test_a_trend_with_no_figure_uses_the_previous_one(self):
        """Change A: the model writes the earlier figure into the complete request; code no longer fills it in."""
        state = {}
        enrollment = req("schools", measures=[M("DRVEF.ENRTOT")], schools=[S("Yale", 130794)])
        self.ask("Yale enrollment", reply_request(enrollment), state)
        page = self.ask("Show a 10-year trend.", reply_request(dict(enrollment, year=dict(rq.no_year(), span="the last N years", last=10))),
                        state)
        self.assertEqual(len(page["table"]["rows"]), 10)
        self.assertIn("Fall total headcount for Yale University", page["interpreted"])

    def test_a_trend_with_no_figure_and_nothing_before_asks_which(self):
        state = {}
        reply = reply_request(req("group", year=dict(rq.no_year(), span="the last N years", last=10)))
        page = self.ask("Show a 10-year trend.", reply, state)
        self.assertEqual(page["kind"], "clarify")
        self.assertEqual(page["options"], ["Fall enrollment", "Admission rate", "Graduation rate", "Net price"])
        self.assertNotIn("couldn't find", page["message"])
        chosen = answer.choose(1, state, self.log)
        self.assertEqual(len(chosen["table"]["rows"]), 10)        # admission rate, nationally, over ten years

    def test_schools_named_earlier_stay_on_the_shortlist_and_in_the_prompt(self):
        """Log 58.5: five school names fill the shortlist; the measure kept from the earlier question is still on it."""
        earlier = req("school_vs_group", measures=[M("DRVGR.GBA6RTT")], schools=[S("RIT", 195003)], peers_of=195003)
        short = shortlist.shortlist(self.WORCESTER, DB, [earlier])
        self.assertIn("DRVGR.GBA6RTT", shortlist.ids(short)["measure"])
        older = req("schools", measures=[M("DRVEF.ENRTOT")], schools=[S("Yale", 130794)])
        q = "use the institutions in the example set"
        short = shortlist.shortlist(q, DB, [older, earlier])
        turns = [dict(question="Yale enrollment", request=older, kind="answer", text=""),
                 dict(question="RIT against its peers", request=earlier, kind="answer", text="")]
        user = interpret.render(short, q, turns=turns)[0]                   # change A: the conversation, in tags
        self.assertIn("CONVERSATION", user)
        self.assertRegex(user, r'"school": "S\d+"')                         # each earlier school is written as its tag
        self.assertNotIn("195003", user)

    def test_an_edit_may_keep_what_an_earlier_request_named(self):
        from path import resolve
        earlier = req("schools", measures=[M("DRVGR.GBA6RTT")], schools=[S("RIT", 195003)])
        short = shortlist.shortlist("Drexel University", DB)
        edited = dict(earlier, schools=[S("Drexel", 212054)])
        self.assertIsNotNone(resolve.off_shortlist(edited, short))           # alone, the measure is not on this shortlist
        self.assertIsNone(resolve.off_shortlist(edited, short, earlier=[earlier]))

    def test_two_requests_in_one_message_are_answered_together(self):
        q = "Which years are available for Ivy League admission rates? Compare the latest available year."
        a = req("data_exists", measures=[M("DRVADM.DVADM01")], groups=["Ivy League"])
        b = req("rank", measures=[M("DRVADM.DVADM01")], groups=["Ivy League"])
        reply = dict(kind="several", several=[a, b], request=None, edit=None, options=[], chosen=[], decline=None)
        page = self.ask(q, reply, {})
        self.assertEqual([p["kind"] for p in page["pages"]], ["answer", "answer"])
        self.assertIn("10 releases", page["pages"][0]["message"])
        self.assertEqual(len(page["pages"][1]["table"]["rows"]), 8)
        row = json.loads((Path(self.dir.name) / "questions.jsonl").read_text(encoding="utf-8").splitlines()[-1])
        self.assertEqual([p["outcome"] for p in row["parts"]], ["ready", "ready"])

    def test_no_choose_an_option_when_nothing_is_pending(self):
        for q in ("both", "the second"):
            page = self.ask(q, dict(kind="choose", request=None, edit=None, options=[], chosen=[], decline=None), {})
            self.assertEqual(page["kind"], "clarify")
            self.assertIn("there are no options open", page["message"])
        self.assertIsNone(interpret.check(dict(kind="choose", chosen=[])))   # no longer a failed reply

    def test_the_terms_default_is_always_among_the_options(self):
        from path import resolve
        mit, y = [S("MIT", 166683)], dict(rq.no_year(), span="from a year on", start=2015)
        readings = (("Title IV", "COST2_NETPRICE.COAT42", "Cost of attendance for students awarded Title IV federal aid"),
                    ("Net price cost", "COST2_NETPRICE.COAGS2", "Cost of attendance used to calculate net price"))
        opts = [dict(label=label, request=req("schools", measures=[M(m)], schools=mit, year=y,
                                              readings=[dict(term="cost of attendance", reading=reading)]))
                for label, m, reading in readings]
        d = resolve.Dictionary(sqlite3.connect(f"file:{DB}?mode=ro", uri=True), DB)
        out = resolve.with_default(opts, d)
        self.assertEqual(out[0]["label"], "Total price, in-state students living on campus")
        page = self.run_(out[0]["request"])
        self.assertEqual(len(page["table"]["rows"]), 10)           # MIT's published total price, ten releases
        self.assertEqual(len(resolve.with_default(out, d)), 3)    # already there: not added twice

    def test_readings_used_only_when_asked_are_marked_on_the_shortlist(self):
        q = "What is the total cost of attendance at MIT?"
        user = interpret.render(shortlist.shortlist(q, DB), q)[0]
        self.assertRegex(user, r"Cost of attendance used to calculate net price \| [M\d, ]+ \| used only when the question "
                               r"asks for it specifically")
        self.assertRegex(user, r"Published total price \(on campus, in-state\) \| M\d+ \| default\n")

    def test_cost_keeps_the_profile(self):
        page = self.run_(req("schools", measures=[M("DRVCOST.CINSON")], schools=[S("Harvard", 166027)],
                             readings=[dict(term="cost", reading="Cost profile")]))
        self.assertEqual(len(page["table"]["columns"]), 5)        # the school and the four figures of the profile



class Part6aDecisions(unittest.TestCase):
    """Part 6a, the owner's decisions after the first run (2026-11-25): a decline stays a decline; a trend with no
    years named covers every release that holds the figure; the school being compared stays when the comparison
    schools are replaced; the group's label shows both counts when the schools compared are in it."""
    NO_YEARS = dict(rq.no_year(), span="a range of years", start=0, end=0)
    FIVE = [S("WPI", 168421), S("Case Western", 201645), S("Stevens", 186867), S("Drexel", 212054), S("Northeastern", 167358)]

    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.TemporaryDirectory()
        cls.log = Log(cls.dir.name)

    @classmethod
    def tearDownClass(cls):
        cls.dir.cleanup()

    def run_(self, r):
        return answer.run_direct(r, {}, self.log, DB, "[t]")

    def test_a_decline_for_a_figure_ipeds_lacks_stays_a_decline(self):
        """Log 23.1: PhD economics enrollment over five years is declined, not offered four unrelated figures."""
        decline = dict(kind="decline", request=req("group", year=dict(rq.no_year(), span="the last N years", last=5)),
                       edit=None, options=[], chosen=[],
                       decline=dict(reason="", wanted="PhD economics enrollment", missing="measure", closest="", about=None))
        page = answer.ask("do you know the phd economics enrollment for past 5 years", {}, self.log, DB, call=saved(decline))
        self.assertEqual(page["kind"], "decline")

    def test_the_instruction_says_how_to_send_a_trend_with_no_figure_or_no_years(self):
        system = interpret.INSTRUCTIONS
        self.assertIn("name no figure", system)
        self.assertIn("A trend or change with no years named", system)

    def test_a_trend_with_no_years_covers_every_release_held(self):
        page = self.run_(req("schools", measures=[M("COST2_NETPRICE.NPGRN2")], schools=[S("Harvard", 166027)], year=self.NO_YEARS))
        years = [r[0] for r in page["table"]["rows"]]
        self.assertEqual(len(years), 10)                                     # 2014-15 to 2023-24, each release's own
        self.assertFalse(any("2012" in y or "2013-14" in y for y in years))  # no years from earlier-year columns
        self.assertIn("No years were given, so the trend covers every release that holds the figure.", page["interpreted"])
        asked = self.run_(req("schools", measures=[M("COST2_NETPRICE.NPGRN2")], schools=[S("Harvard", 166027)],
                              year=dict(rq.no_year(), span="from a year on", start=2012)))
        self.assertEqual(len(asked["table"]["rows"]), 12)                    # asked for: the earlier years too

    def test_a_trend_with_no_years_starts_at_the_first_release_holding_the_figure(self):
        """The Pell graduation rate is held from the 2016-17 release on: nine releases, no empty years before."""
        page = self.run_(req("schools", measures=[M("DRVGR.PGBA6RT")], schools=[S("Yale", 130794)], year=self.NO_YEARS))
        self.assertEqual(len(page["table"]["rows"]), 9)
        self.assertTrue(page["table"]["rows"][0][0].startswith("2016-17"))

    def test_the_school_being_compared_stays_when_the_model_keeps_it(self):
        """Change A: keeping the school being compared beside new comparison schools is written by the model in the
        complete request (code no longer merges it); the request runs with all six."""
        after = req("schools", measures=[M("DRVGR.GBA6RTT")], schools=[S("RIT", 195003)] + self.FIVE)
        page = answer.run_direct(after, {}, self.log, DB, "[t]")
        self.assertEqual(page["kind"], "answer")
        self.assertEqual(len(page["table"]["rows"]), 6)

    def test_the_group_label_shows_both_counts_when_the_schools_compared_are_in_it(self):
        r = req("school_vs_group", measures=[M("DRVGR.GBA6RTT")], schools=[S("RIT", 195003)] + self.FIVE, peers_of=195003)
        page = self.run_(r)
        label = page["table"]["rows"][-1][0]
        self.assertIn("own IPEDS comparison group: 11 schools in the group; 6 reported this figure "
                      "(the schools compared are not counted in the group figure)", label)
        alone = self.run_(dict(r, schools=[S("RIT", 195003)]))
        self.assertEqual(alone["table"]["rows"][-1][0], "Rochester Institute of Technology's own IPEDS comparison group (11 schools)")
        years = dict(rq.no_year(), span="a range of years", start=2022, end=2024)
        trend_page = self.run_(dict(r, year=years))
        self.assertTrue(any("(the schools compared are not counted in the group figure)" in c for c in trend_page["table"]["columns"]))



class Part6aApproved(unittest.TestCase):
    """Part 6a approved (owner decisions 2026-11-26): added schools with nothing to add them to; a question's own
    schools replace the previous ones; every column of a measure asked at several rows names its row."""

    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.TemporaryDirectory()
        cls.log = Log(cls.dir.name)

    @classmethod
    def tearDownClass(cls):
        cls.dir.cleanup()

    def test_added_schools_with_nothing_to_add_them_to_ask_which_group(self):
        q = "Show fall enrollment for the Big Ten plus Notre Dame"
        for r in (req("schools", measures=[M("DRVEF.ENRTOT")], groups=["Big Ten Conference"], plus_schools=[152080]),
                  req("group", measures=[M("DRVEF.ENRTOT")], plus_schools=[152080])):
            state = {}
            page = answer.ask(q, state, self.log, DB, call=saved(reply_request(r)))
            self.assertEqual(page["kind"], "clarify")
            self.assertEqual(page["message"], "Which group should University of Notre Dame be added to?")
            self.assertIn("Big Ten Conference", page["options"])
            chosen = answer.choose(page["options"].index("Big Ten Conference"), state, self.log)
            self.assertEqual(chosen["kind"], "answer")
            self.assertIn("plus University of Notre Dame", chosen["interpreted"])

    def test_a_question_naming_its_own_schools_replaces_the_previous_ones(self):
        self.assertIn("A question naming its own schools or group replaces the previous ones, unless the user says to add them.",
                      interpret.INSTRUCTIONS)

    def test_every_column_of_a_measure_asked_at_several_rows_names_its_row(self):
        r = req("schools", measures=[dict(id="S_OC.HRTOTLT", row=[dict(column="STAFFCAT", code="2210")]),
                                     dict(id="S_OC.HRTOTLT", row=[dict(column="STAFFCAT", code="3210")])],
                schools=[S("Yale", 130794)])
        cols = answer.run_direct(r, {}, self.log, DB, "[t]")["table"]["columns"]
        self.assertEqual(len(cols), 3)
        self.assertTrue(all("Instructional staff" in c for c in cols[1:]), cols)
        self.assertNotEqual(cols[1], cols[2])


if __name__ == "__main__":
    unittest.main()
