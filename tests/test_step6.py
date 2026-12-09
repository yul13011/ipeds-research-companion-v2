"""Step 6 maintenance: fields of study (owner order 2026-12-08, DECISIONS.md). No API call.

1. Change B: a reply on a decline, or explaining the last decline, is a claim about what IPEDS has, so it is kept only
   with its dictionary row. Enrollment by major: a field outside the nine EFCP fields is declined, naming the nine
   (category_codes.csv `field`), with degrees awarded in that field offered instead; a field inside is read at its row.
2. Degrees by level for a subject: a breakdown at a summed value is tested through each of its codes; the set's own
   column is never held at one value; no internal notation; the look-around never lists a total level.
3. First and second majors: the request's `majors`; the labels; the offer; the guardrail.
"""
import re
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import config
from path import answer, request as rq, resolve, summary
from path.log import Log

DB = config.LOCAL_DB.as_posix()
YALE, MIT, ASU = 130794, 166683, 104151
LEVELS = "Awards by level"


def req(op, mid, rows=(), schools=(), breakdown=None, **extra):
    r = rq.empty(op)
    r.update(schools=[dict(name=str(u), id=u) for u in schools],
             measures=[dict(id=mid, row=[dict(column=c, code=v) for c, v in rows])], **extra)
    if breakdown:
        r["breakdown"] = dict(set=breakdown, fixed=[], parts=[], combine=False)
    return r


def run(r, state=None):
    return answer.run_direct(r, state if state is not None else {}, Log(Path(tempfile.mkdtemp())), DB, question="[test]")


def text(p):
    return " ".join([p.get("interpreted") or "", p.get("message") or ""] + list(map(str, p.get("notes") or []))
                    + list(map(str, p.get("statements") or [])))


def figure(p, label):
    return next(r[1] for r in p["table"]["rows"] if r[0] == label)


def n(x):
    return int(str(x).replace(",", ""))


def sql(query, *args):
    with sqlite3.connect(DB) as c:
        return c.execute(query, args).fetchall()


class ChangeBDeclines(unittest.TestCase):
    def test_a_decline_reply_needs_its_row_whatever_its_wording(self):
        said = "The shortlist has no measure for computer science enrollment; it covers only biological sciences."
        text_, why = summary.check_say(said, [], [], [], declines=True)
        self.assertIsNone(text_)
        self.assertIn("dictionary row", why)
        self.assertEqual(summary.check_say(said, [("outside", "x")], [], [], declines=True)[0], said)
        self.assertEqual(summary.check_say(said, [], [], [])[0], said)        # an answer's reply: the other checks

    def test_a_reply_explaining_the_last_decline_needs_its_row(self):
        reply = dict(say="No: IPEDS has nothing on that.", say_from=[], say_unknown=[])
        page, row = dict(kind="decline", about=True, message="m"), {}
        answer.checked_say(reply, {"last_decline": dict(message="x")}, page, row)
        self.assertEqual(page["message"], "m")
        self.assertTrue(row["say_dropped"])
        page, row = dict(kind="decline", about=True, message="m"), {}       # about the figures of the last answer
        answer.checked_say(dict(reply, say="It is an average of the schools."), {}, page, row)
        self.assertEqual(page["message"], "It is an average of the schools.")

    def test_a_clarifying_question_keeps_its_reply(self):
        reply = dict(say="Which Columbia do you mean?", say_from=[], say_unknown=[])
        page, row = dict(kind="clarify", question="q"), {}
        answer.checked_say(reply, {}, page, row)
        self.assertIsNone(row["say_dropped"])


class EnrollmentByMajor(unittest.TestCase):
    NINE = ("Education (CIP 13)", "Engineering (CIP 14)", "Biological and Biomedical Sciences (CIP 26)",
            "Mathematics and Statistics (CIP 27)", "Physical Sciences (CIP 40)", "(CIP 52)", "Law (CIP 22.01)",
            "Dentistry (CIP 51.04)", "Medicine (CIP 51.12)")

    def test_each_field_row_is_the_field_in_the_data(self):
        rows = sql("SELECT code, field FROM dict_category_codes WHERE \"table\" = 'EFCP' AND field IS NOT NULL")
        self.assertEqual(len(rows), 9)
        for code, field in rows:
            got = {c for (c,) in sql("SELECT DISTINCT CIPCODE FROM EFCP WHERE EFCIPLEV = ?", int(code))}
            self.assertEqual(len(got), 1, code)
            self.assertTrue(got.pop().startswith(field), code)

    def test_a_field_outside_the_nine_is_declined_with_degrees_offered(self):
        for code, label in (("S:Computer science", "Computer science (CIP 11.01 + 11.07)"), ("45.06", "Economics (CIP 45.06)"),
                            ("S:Nursing", "Nursing (CIP 51.38)")):
            r = req("schools", "EFCP.EFTOTLT", [("CIPCODE", code)], [MIT])
            r["measures"][0]["row"][0]["table"] = "C_A"          # the model takes the field from completions
            out = resolve.resolve_request(r, resolve.Dictionary(sqlite3.connect(DB), DB), None)
            self.assertEqual(out["kind"], "decline", code)
            self.assertEqual(out["missing"], "field not collected", code)
            for f in self.NINE:
                self.assertIn(f, out["message"], code)
            self.assertIn(f"{label} is not one of them", out["message"], code)
            offer = out["closest"]["request"]
            one = {"S:Nursing": "51.38"}.get(code, code)         # a subject of one code is that code (2026-12-09)
            self.assertEqual(offer["measures"], [dict(id="C_A.CTOTALT", row=[dict(column="CIPCODE", code=one)])], code)
            self.assertEqual(offer["schools"], r["schools"], code)
            got = run(offer)
            self.assertEqual(got["kind"], "answer", code)

    def test_yes_carries_out_the_offer(self):
        state = {}
        r = req("schools", "EFCP.EFTOTLT", [("CIPCODE", "S:Computer science")], [MIT])
        first = run(r, state)
        self.assertEqual(first["kind"], "decline")
        offers = resolve.open_offers(state)
        self.assertEqual(offers[-1]["request"]["measures"][0]["id"], "C_A.CTOTALT")
        self.assertEqual(figure(run(offers[-1]["request"]), "Massachusetts Institute of Technology"), "703")

    def test_a_field_inside_is_read_at_its_row(self):
        for code in ("14", "S:Engineering"):
            p = run(req("schools", "EFCP.EFTOTLT", [("CIPCODE", code)], [MIT]))
            self.assertEqual(p["kind"], "answer", code)
            self.assertEqual(figure(p, "Massachusetts Institute of Technology"), "3,575", code)
            self.assertIn("four-year schools, in even-numbered fall terms", text(p), code)

    def test_engineering_over_five_years_shows_the_even_falls(self):
        r = req("schools", "EFCP.EFTOTLT", [("CIPCODE", "14")], [MIT])
        r["year"].update(stated="past 5 years", span="the last N years", last=5)
        p = run(r)
        self.assertEqual(p["kind"], "answer")
        heads = " ".join(map(str, p["table"]["columns"] + [c for row in p["table"]["rows"] for c in row]))
        for y in ("2020", "2022", "2024"):
            self.assertIn(y, heads)

    def test_a_model_decline_with_the_field_gets_the_rule(self):
        r = req("schools", "EFCP.EFTOTLT", [("CIPCODE", "S:Computer science")], [MIT])
        reply = dict(kind="decline", request=r, decline=dict(reason="", wanted="", missing="measure", closest=""))
        out = resolve.model_decline(reply, None, resolve.Dictionary(sqlite3.connect(DB), DB))
        self.assertEqual(out["missing"], "field not collected")


class SubjectsByLevel(unittest.TestCase):
    def test_subjects_and_single_codes_by_level_add_up_to_their_figure(self):
        for code in ("S:Computer science", "S:Information technology", "S:Nursing", "45.06", "27.01"):
            for schools in ([YALE], [MIT], []):
                p = run(req("breakdown", "C_A.CTOTALT", [("CIPCODE", code)], schools, breakdown=LEVELS))
                self.assertEqual(p["kind"], "answer", (code, schools))
                self.assertNotIn("CIPCODE", text(p), (code, schools))
                self.assertNotIn("MAJORNUM", text(p), (code, schools))
                self.assertIn("First majors only", text(p), (code, schools))
                total = figure(p, "Total")
                parts = sum(n(r[1]) for r in p["table"]["rows"] if r[0] != "Total" and re.fullmatch(r"[\d,]+", str(r[1])))
                if re.fullmatch(r"[\d,]+", str(total)):
                    self.assertEqual(parts, n(total), (code, schools))
                    whole = run(req("schools" if schools else "group", "C_A.CTOTALT", [("CIPCODE", code)], schools))
                    self.assertEqual(n(whole["table"]["rows"][0][1]), n(total), (code, schools))

    def test_mit_computer_science_by_level(self):
        p = run(req("breakdown", "C_A.CTOTALT", [("CIPCODE", "S:Computer science")], [MIT], breakdown=LEVELS))
        got = {r[0]: r[1] for r in p["table"]["rows"]}
        self.assertEqual((got["Bachelor's degree"], got["Master's degree"], got["Doctor's degree - research/scholarship"],
                          got["Total"]), ("342", "261", "100", "703"))
        self.assertIn("Computer science (CIP 11.01 + 11.07)", p["interpreted"])

    def test_yale_computer_science_by_level_over_ten_years(self):
        r = req("breakdown", "C_A.CTOTALT", [("CIPCODE", "S:Computer science")], [YALE], breakdown=LEVELS)
        r["year"].update(stated="past 10 years", span="the last N years", last=10)
        p = run(r)
        self.assertEqual(p["kind"], "answer")
        self.assertNotIn("don't add up", text(p))

    def test_the_sets_own_column_is_never_held_at_one_level(self):
        r = req("breakdown", "C_A.CTOTALT", [("CIPCODE", "S:Computer science"), ("AWLEVEL", "8")], [MIT], breakdown=LEVELS)
        r["breakdown"]["fixed"] = [dict(column="AWLEVEL", code="8")]
        p = run(r)
        labels = [row[0] for row in p["table"]["rows"]]
        self.assertIn("Bachelor's degree", labels)
        self.assertEqual(figure(p, "Total"), "703")

    def test_a_summed_value_is_tested_through_its_codes(self):
        d = resolve.Dictionary(sqlite3.connect(DB), DB)
        for fixed in ({"CIPCODE": "S:Computer science", "MAJORNUM": "1"}, {"CIPCODE": "27.01", "MAJORNUM": "1+2"},
                      {"CIPCODE": "S:Nursing", "MAJORNUM": "1+2"}):
            self.assertTrue(resolve.slice_tested(d, LEVELS, "C_A", "CTOTALT", fixed), fixed)
        self.assertFalse(resolve.slice_tested(d, LEVELS, "C_A", "CTOTALT", {"CIPCODE": "no such code", "MAJORNUM": "1"}))

    def test_the_look_around_lists_no_total_level(self):
        p = run(req("schools", "C_A.CTOTALT", [("CIPCODE", "S:Computer science"), ("AWLEVEL", "8")], [MIT]))
        self.assertIn("At other award levels", p.get("message") or "")
        self.assertNotIn("total", (p.get("message") or "").split("At other award levels")[1].split(".")[0].lower())

    def test_no_message_prints_a_slice(self):
        rows = sql("SELECT statement FROM dict_terms WHERE term = 'message' AND statement LIKE '%{where}%'")
        self.assertEqual(rows, [])


class Majors(unittest.TestCase):
    def cs(self, unitid, **extra):
        return req("schools", "C_A.CTOTALT", [("CIPCODE", "S:Computer science"), ("AWLEVEL", "5")], [unitid], **extra)

    def test_first_majors_by_default_labelled_with_the_offer(self):
        state = {}
        p = run(self.cs(YALE), state)
        self.assertEqual(figure(p, "Yale University"), "150")
        self.assertIn("First majors only: a student's second major is not counted.", text(p))
        self.assertIn("Including second majors would add 26 degrees (+17%). Show first and second majors?", p["offers"])
        offer = next(o for o in resolve.open_offers(state) if o["label"].startswith("Including second majors"))
        both = run(offer["request"])
        self.assertEqual(figure(both, "Yale University"), "176")
        self.assertIn("First and second majors: counts majors in this field", text(both))

    def test_no_offer_where_second_majors_add_little(self):
        p = run(self.cs(ASU))
        self.assertFalse(any(o.startswith("Including second majors") for o in p.get("offers") or []))

    def test_second_majors_alone(self):
        p = run(self.cs(YALE, majors="second"))
        self.assertEqual(figure(p, "Yale University"), "26")
        self.assertIn("Second majors only", text(p))

    def test_both_works_with_a_breakdown_and_a_trend(self):
        p = run(req("breakdown", "C_A.CTOTALT", [("CIPCODE", "27.01")], [MIT], breakdown=LEVELS, majors="both"))
        self.assertEqual(figure(p, "Bachelor's degree"), "173")          # 98 first + 75 second
        r = self.cs(YALE, majors="both")
        r["year"].update(stated="2022 to 2024", span="a range of years", start=2022, end=2024)
        p = run(r)
        self.assertEqual(p["kind"], "answer")
        self.assertIn("176", " ".join(str(c) for row in p["table"]["rows"] for c in row))

    def test_all_fields_keep_first_majors(self):
        p = run(req("schools", "C_A.CTOTALT", [("AWLEVEL", "5")], [YALE], majors="both"))
        self.assertEqual(figure(p, "Yale University"), "1,665")
        self.assertIn("First majors are counted here", text(p))

    def test_a_breakdown_by_field_with_both_shows_no_total(self):
        p = run(req("breakdown", "C_A.CTOTALT", [], [YALE], breakdown="Degrees by field of study", majors="both"))
        self.assertEqual(p["kind"], "answer")
        self.assertNotIn("Total", [r[0] for r in p["table"]["rows"]])
        self.assertIn("No total is shown", text(p))

    def test_majors_reaches_the_wire_and_back(self):
        self.assertIn("majors", rq.REPLY_SCHEMA["properties"]["requests"]["items"]["properties"])
        self.assertEqual(rq.empty()["majors"], None)


if __name__ == "__main__":
    unittest.main()


# Step 6, the second round (owner order 2026-12-09): fields in the shortlist, one word one meaning, several measures
# broken down, and the chart.
from path import interpret, show, shortlist as sl  # noqa: E402

HARVARD = 166027


def shortlisted_rows(question):
    short = sl.shortlist(question, DB)
    return short, [(r["label"], r["for"]) for r in short["rows"]]


class FieldsInTheShortlist(unittest.TestCase):
    def test_a_field_row_is_offered_for_the_measure_that_counts_only_some_fields(self):
        for question in ("How has computer science enrollment changed in the past 5 years?",
                         "Fall enrollment in economics at Yale", "Nursing enrollment at Ohio State"):
            short, rows = shortlisted_rows(question)
            efcp = [m["tag"] for m in short["measures"] if m.get("fields")]
            self.assertTrue(efcp, question)
            cip = [(label, tags) for label, tags in rows if "(CIP" in label]
            self.assertTrue(cip and all(efcp[0] in tags for _, tags in cip), question)

    def test_the_field_list_tells_the_model_to_give_another_field_anyway(self):
        short = sl.shortlist("Fall enrollment in economics at Yale", DB)
        text_, _ = interpret.render(short, "Fall enrollment in economics at Yale")
        self.assertIn("another field: put its R row anyway", text_)

    def test_economics_and_nursing_enrollment_are_declined_with_degrees_offered(self):
        for code, name in (("S:Economics", "Economics"), ("S:Nursing", "Nursing"), ("S:Computer science", "Computer science")):
            r = req("schools", "EFCP.EFTOTLT", [("CIPCODE", code)], [YALE])
            r["measures"][0]["row"][0]["table"] = "C_A"
            p = run(r)
            self.assertEqual(p["kind"], "decline", name)
            self.assertIn(f"{name} (CIP", p["message"])
            self.assertIn("is not one of them", p["message"])
            self.assertIn("Awards and degrees conferred", p["message"])


class OneWordOneMeaning(unittest.TestCase):
    def test_math_finds_mathematics_and_not_the_math_and_stats_subject(self):
        _, rows = shortlisted_rows("How many math degrees did MIT award by degree level")
        labels = [label for label, _ in rows]
        self.assertIn("Mathematics (CIP 27.01)", labels)
        self.assertNotIn("Mathematics and statistics (CIP 27)", labels)

    def test_the_longer_phrase_wins_when_it_is_said(self):
        _, rows = shortlisted_rows("math and stats degrees at MIT")
        labels = [label for label, _ in rows]
        self.assertIn("Mathematics and statistics (CIP 27)", labels)
        self.assertNotIn("Mathematics (CIP 27.01)", labels)

    def test_a_word_inside_a_longer_name_does_not_bring_that_row(self):
        _, rows = shortlisted_rows("How has computer science enrollment changed in the past 5 years?")
        self.assertFalse([label for label, _ in rows if "Mathematics and Computer Science" in label])

    def test_the_rule_drops_a_word_only_from_rows_without_the_whole_term(self):
        rows = {"a": dict(column="CIPCODE", terms=(("math",),)), "b": dict(column="CIPCODE", terms=(("math", "and", "stat"),)),
                "c": dict(column="AWLEVEL", terms=(("math", "and", "stat"),))}
        self.assertEqual(sl.one_meaning("math degrees", rows, rows), {"b": {"math"}})
        self.assertEqual(sl.one_meaning("math and stats", rows, rows), {"a": {"math", "and", "stat"}})


class SeveralMeasuresBrokenDown(unittest.TestCase):
    def request(self, trend=False):
        r = rq.empty("schools")
        r.update(schools=[dict(name="Yale University", id=YALE)],
                 measures=[dict(id=f"DRVC.{v}", row=[]) for v in ("ASCDEG", "BASDEG", "MASDEG")],
                 breakdown=dict(set="Degrees by field of study", fixed=[], parts=[], combine=False))
        if trend:
            r["year"].update(kind="range", start=2021, end=2024)
        return r

    def test_every_measure_is_shown_and_one_with_no_value_is_one_line(self):
        for trend in (False, True):
            p = run(self.request(trend))
            self.assertEqual(p["kind"], "many", trend)
            self.assertEqual(len(p["pages"]), 2)                 # bachelor's and master's; associate's has no value
            self.assertTrue(all("no value" not in [c for r in q["table"]["rows"] for c in r[1:]] or
                                any(c not in ("no value", "not collected") for r in q["table"]["rows"] for c in r[2 if trend else 1:])
                                for q in p["pages"]))
            self.assertIn("Associate's degree: no value is reported", " ".join(p["pages"][0]["notes"]))
            self.assertIn("Bachelor's", p["pages"][0]["interpreted"])
            self.assertIn("Master's", p["pages"][1]["interpreted"])


class TheChart(unittest.TestCase):
    def test_the_net_price_comparison_chart_matches_its_table_and_says_what_it_shows(self):
        state = {}
        run(req("schools", "COST2_NETPRICE.NPGRN2", schools=[YALE]), state)
        p = run(req("schools", "COST2_NETPRICE.NPGRN2", schools=[YALE, HARVARD]), state)
        chart, rows = p["chart"], p["table"]["rows"]
        self.assertEqual(chart["kind"], "bar")
        self.assertEqual([(c, show.fmt((v, chart["unit"]))) for c, _, v in chart["points"]], [(r[0], r[1]) for r in rows])
        for word in ("Average net price", "Yale University", "Harvard University", "2023-24"):
            self.assertIn(word, chart["title"])

    def test_one_school_has_no_chart_and_too_little_is_never_charted(self):
        self.assertIsNone(run(req("schools", "COST2_NETPRICE.NPGRN2", schools=[YALE])).get("chart"))
        self.assertIsNone(show.enough(dict(kind="bar", points=[("A", "x", 1), ("B", "x", None)])))
        self.assertIsNone(show.enough(dict(kind="line", points=[("2020", "A", 1), ("2020", "B", 2), ("2021", "A", None)])))
        self.assertTrue(show.enough(dict(kind="line", points=[("2020", "A", 1), ("2021", "A", 2)])))

    def test_every_column_of_figures_is_charted_and_a_missing_one_keeps_its_place(self):
        plan = dict(operation="schools", trend=None, measures=[dict(name="A"), dict(name="B")], schools=[])
        result = dict(columns=["School", "A", "B"], rows=[["X", (1, "count"), None], ["Y", (2, "count"), (3, "count")]])
        chart = show.bars(plan, result)
        self.assertEqual(chart["series"], ["A", "B"])
        self.assertEqual(chart["points"], [("X", "A", 1), ("X", "B", None), ("Y", "A", 2), ("Y", "B", 3)])
        mixed = dict(result, rows=[["X", (1, "count"), (50, "percent")], ["Y", (2, "count"), (60, "percent")]])
        self.assertIsNone(show.bars(plan, mixed))                 # two units on one axis would mislead: the table only

    def test_a_trend_chart_names_the_years(self):
        r = req("schools", "COST2_NETPRICE.NPGRN2", schools=[YALE, HARVARD])
        r["year"].update(kind="range", start=2019, end=2023)
        p = run(r)
        self.assertEqual(p["chart"]["kind"], "line")
        self.assertRegex(p["chart"]["title"], r"20\d\d-\d\d to 20\d\d-\d\d")
        years = {r_[0] for r_ in p["table"]["rows"]}
        self.assertTrue({c for c, _, _ in p["chart"]["points"]} <= years | {c.split(" ")[0] for c in years})

    def test_a_degrees_chart_names_its_field_and_major(self):
        p = run(req("breakdown", "C_A.CTOTALT", [("CIPCODE", "S:Computer science")], [MIT], breakdown=LEVELS))
        self.assertIn("Computer science (CIP 11.01 + 11.07), First major", p["chart"]["title"])
        rows = [r for r in p["table"]["rows"] if r[0] != "Total"]
        self.assertEqual([(c, show.fmt((v, p["chart"]["unit"]))) for c, _, v in p["chart"]["points"]], [(r[0], r[1]) for r in rows])

    def test_a_stated_income_range_is_named_with_its_year(self):
        r = req("breakdown", "COST2_NETPRICE.NPIS42", schools=[YALE, HARVARD], breakdown="By family income")
        r["breakdown"]["parts"] = ["$0\u201330,000"]
        p = run(r)
        self.assertIn("by family income ($0\u201330,000) (2023-24)", p["interpreted"])
        band = next(row for row in p["table"]["rows"] if row[0] == "$0\u201330,000")
        self.assertIn("$8,697", band)                                   # Harvard, 2023-24 (owner's figure)
        self.assertIn("$17,633", band)                                  # Yale

    def test_two_measures_one_breakdown_covers_make_one_page(self):
        r = req("breakdown", "COST2_NETPRICE.NPIS42", schools=[YALE, HARVARD], breakdown="By family income")
        r["measures"].append(dict(id="COST2_NETPRICE.NPT42", row=[]))
        r["breakdown"]["parts"] = ["$0\u201330,000"]
        p = run(r)
        self.assertEqual(p["kind"], "answer")                           # private and public: one page, not two alike
        self.assertIn("$8,697", next(row for row in p["table"]["rows"] if row[0] == "$0\u201330,000"))


class SplitPagesAndNamedParts(unittest.TestCase):
    """Owner order 2026-12-09: each page names only its own measure; a breakdown keeps the fields asked for."""

    def replayed(self):                                 # the request Haiku sent in the st6 rerun (all fields, levels)
        r = rq.empty("breakdown")
        r.update(schools=[dict(name="Yale University", id=YALE)],
                 measures=[dict(id="C_A.CTOTALT", row=[dict(column="AWLEVEL", code=lv), dict(column="CIPCODE", code="99"),
                                                       dict(column="MAJORNUM", code="1")], shown_as=name)
                           for lv, name in (("3", "Associate's degrees"), ("5", "Bachelor's degrees"), ("7", "Master's degrees"))],
                 breakdown=dict(set="Degrees by field of study", fixed=[], parts=["Computer science"], combine=False),
                 readings=[dict(term="degrees", reading="Degrees by level")])
        r["year"].update(span="the last N years", last=10, membership="each year")
        return r

    def test_the_replayed_request_shows_computer_science_by_level(self):
        p = run(self.replayed())
        self.assertEqual(p["kind"], "answer")
        columns = " ".join(p["table"]["columns"])
        self.assertNotIn("Agricultural", columns)                    # never all fields
        self.assertIn("Bachelor's degree", columns)                  # each column names its level
        self.assertEqual(p["table"]["rows"][-1][3], "150")           # Yale computer science bachelor's, 2023-24
        self.assertEqual(p["interpreted"].count("Bachelor's"), 1)    # no level named twice
        self.assertLess(p["seconds"], 20)

    def test_a_named_part_of_the_set_limits_the_breakdown(self):
        r = req("breakdown", "C_A.CTOTALT", schools=[YALE], breakdown="Degrees by field of study")
        r["breakdown"]["parts"] = ["Engineering"]
        p = run(r)
        labels = [row[0] for row in p["table"]["rows"]]
        self.assertIn("Engineering", labels)
        self.assertNotIn("History", labels)

    def test_no_named_part_keeps_every_field(self):
        p = run(req("breakdown", "C_A.CTOTALT", schools=[YALE], breakdown="Degrees by field of study"))
        self.assertGreater(len(p["table"]["rows"]), 20)

    def test_split_pages_name_only_their_own_measure(self):
        p = run(SeveralMeasuresBrokenDown().request())
        self.assertNotIn("Master's", p["pages"][0]["interpreted"])
        self.assertNotIn("Bachelor's", p["pages"][1]["interpreted"])


class SubjectOverCode(unittest.TestCase):
    """Owner order 2026-12-09: a subject and a single code with one name: the subject, unless the code is named."""
    CLASHES = {"computer science": "11.07", "data science": "30.70", "economics": "45.06", "education": "13",
               "engineering": "14", "journalism": "09.04", "mathematics and statistics": "27", "physical sciences": "40",
               "psychology": "42", "public health": "51.22", "social work": "44.07", "statistics": "27.05"}

    def codes(self, question):
        return {r["code"] for r in sl.shortlist(question, DB)["rows"] if r["column"].upper() == "CIPCODE" and r["table"] == "C_A"}

    def test_every_clash_lists_the_subject_and_not_the_code(self):
        for name, code in self.CLASHES.items():
            codes = self.codes(f"How many {name} bachelor's degrees did Yale award?")
            self.assertTrue(any(c.startswith("S:") for c in codes), name)
            self.assertNotIn(code, codes, name)

    def test_the_code_named_brings_the_code(self):
        self.assertIn("11.07", self.codes("How many CIP 11.07 computer science bachelor's degrees did Yale award?"))
