"""Step 5 builds (owner order, DECISIONS.md 2026-12-02 and 2026-12-03). No API call.

5.1 Shortlist tidying: earlier-year copies of a figure are one entry (the release's own column); the measures of the
tables kept off the shortlist (terms.csv setting, FLAGS) are never listed; code labels are searched at low weight.
5.2 Codes in the prompt: a shortlisted coded school characteristic shows its codes (at most CODES_UP_TO of them; longer lists are not shown); a condition on a
code is named in "Interpreted as" by its IPEDS label and year.
"""
import json
import tempfile
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import config
from path import answer, interpret, request as rq, shortlist
from path.log import Log

DB = config.LOCAL_DB.as_posix()


def listed(question):
    return [m["id"] for m in shortlist.shortlist(question, DB)["measures"]]


class YearCopies(unittest.TestCase):
    def test_no_earlier_year_copy_is_listed(self):
        entries = shortlist.get_index(DB)["measures"][1]
        for q in ("Net price by family income at Harvard", "average net price at Yale", "tuition at MIT",
                  "students awarded aid by living arrangement at Purdue"):
            copies = [m for m in listed(q) if entries[m].get("own")]
            self.assertEqual(copies, [], q)

    def test_harvard_net_price_by_income_lists_the_set_not_the_bands(self):
        # Step 5.3 (owner decision 2026-12-04): a listed side-by-side set stands for its parts, so the band columns are
        # left off and the two totals take the first band's place; the set's line lists all five bands.
        bands = {f"COST2_NETPRICE.{k}4{i}2" for i in range(1, 6) for k in ("NPT", "NPIS")}
        for q in ("Net price by family income at Harvard",
                  "What is the net price at Harvard for families earning $30,000 to $110,000?"):
            short = shortlist.shortlist(q, DB)
            ids = [m["id"] for m in short["measures"]]
            self.assertEqual(bands & set(ids), set(), q)
            self.assertLess(ids.index("COST2_NETPRICE.NPIS42"), 3, q)
            sets = [s for s in short["sets"] if s["set"] == "By family income"]
            self.assertIn("over $110,000", sets[0]["parts"], q)

    def test_a_copy_found_by_the_search_brings_its_own_column(self):
        entries = shortlist.get_index(DB)["measures"][1]
        own = {e["own"] for e in entries.values() if e.get("own")}
        self.assertIn("COST2_NETPRICE.NPIST2", own)


class KeptOff(unittest.TestCase):
    def test_flags_measures_are_never_listed(self):
        for q in ("response status for the finance survey", "type of imputation method", "parent child reporting",
                  "Expenses by function and type at the University of Michigan"):
            self.assertEqual([m for m in listed(q) if m.startswith("FLAGS.")], [], q)

    def test_flags_measures_are_still_in_the_dictionary(self):
        entries = shortlist.get_index(DB)["measures"][1]
        self.assertTrue(any(k.startswith("FLAGS.") and e.get("off") for k, e in entries.items()))


class CodeLabels(unittest.TestCase):
    def test_words_found_only_in_a_code_label(self):
        for q, mid in (("Which schools are test blind?", "ADM.ADMCON7"),
                       ("Which schools use the quarter system?", "IC.CALSYS"),
                       ("Which schools consider legacy?", "ADM.ADMCON12"),
                       ("Is Yale test optional?", "ADM.ADMCON7"),
                       ("How many schools are test optional?", "ADM.ADMCON7"),
                       ("Which Ivies are test optional?", "ADM.ADMCON7")):
            self.assertIn(mid, listed(q)[:5], q)

    def test_a_label_counts_less_than_a_name(self):
        self.assertLess(shortlist.LABEL_WEIGHT, 1)
        self.assertLess(shortlist.LABEL_WEIGHT, shortlist.NAME_WEIGHT)

    def test_missing_value_codes_and_long_code_lists_are_not_indexed(self):
        entries = shortlist.get_index(DB)["measures"][1]
        self.assertNotIn("Not reported", entries["ADM.ADMCON7"]["labels"])
        self.assertIn("Test Blind", entries["ADM.ADMCON7"]["labels"])
        self.assertEqual(entries["HD.COUNTYCD"]["labels"], "")        # 1,453 county names: not searched

    def test_jesuit_is_not_an_ipeds_label(self):
        # IPEDS's religious affiliation codes say "Roman Catholic", never "Jesuit": the label index cannot find it.
        # Everyday words for codes are part 4 (owner review), not a rule here.
        self.assertNotIn("IC.RELAFFIL", listed("Which Jesuit colleges are in Massachusetts?"))
        groups = [g["name"] for g in shortlist.shortlist("Is Boston College Roman Catholic?", DB)["groups"]]
        self.assertIn("Religious affiliation: Roman Catholic", groups)   # IPEDS's own words: already a group


def prompt(question):
    short = shortlist.shortlist(question, DB)
    return interpret.render(short, question)[0]


def line_of(text, name):
    return next(l for l in text.splitlines() if f"| {name} |" in l)


class CodesInThePrompt(unittest.TestCase):
    def test_a_coded_measure_shows_its_codes(self):
        line = line_of(prompt("Is Yale test optional?"), "Admission test scores")
        for code in ("1 Required to be considered for admission", "(Test Optional)", "(Test Blind)"):
            self.assertIn(code, line)
        self.assertNotIn("Not reported", line)                         # missing-value codes are not codes to choose

    def test_a_code_list_longer_than_fifteen_is_not_shown(self):
        # owner decision 2026-12-04: state, Carnegie, conference, system and the like are places and groups
        short = shortlist.shortlist("Ohio State enrollment", DB)
        m = next(m for m in short["measures"] if m["id"] == "HD.STABBR")
        self.assertFalse(m.get("codes"))
        entries = shortlist.get_index(DB)["measures"][1]
        self.assertTrue(all(len(e["all_codes"]) <= shortlist.CODES_UP_TO for e in entries.values() if e.get("all_codes")))
        self.assertNotIn("more)", interpret.render(short, "q")[0])

    def test_a_many_row_table_layout_column_shows_no_codes(self):
        # owner decision 2 (2026-12-03): codes for school characteristics only (measures.csv rows_per_school "one row")
        short = shortlist.shortlist("What was Yale's admission rate?", DB)
        layout = [m for m in short["measures"] if m["id"] in ("GR.CHRTSTAT", "GR.SECTION", "GR.COHORT")]
        self.assertTrue(layout)
        self.assertFalse(any(m.get("codes") for m in layout))
        entries = shortlist.get_index(DB)["measures"][1]
        self.assertTrue(entries["ADM.ADMCON7"]["all_codes"])
        self.assertIsNone(entries["EFC.LINE"]["all_codes"])

    def test_a_measure_that_is_not_coded_shows_no_codes(self):
        self.assertNotIn("codes:", line_of(prompt("What was Yale's admission rate?"), "Percent admitted, total"))


class CodedConditions(unittest.TestCase):
    def run_request(self, op, **parts):
        r = rq.empty(op)
        r.update(parts)
        return answer.run_direct(r, {}, Log(Path(tempfile.mkdtemp())), DB, question="[test]")

    def test_interpreted_as_names_the_category_and_the_year(self):
        page = self.run_request("count_schools", conditions=[dict(measure="ADM.ADMCON7", comparison="=", value="5")])
        self.assertIn('where Admission test scores is "Not required for admission, but considered if submitted '
                      '(Test Optional)" (IPEDS code 5, Academic year Fall 2024)', page["interpreted"])

    def test_seven_ivies_are_test_optional_and_harvard_is_not(self):
        page = self.run_request("list", groups=["Ivy League"], measures=[dict(id="ADM.ADMCON7", row=[])],
                                conditions=[dict(measure="ADM.ADMCON7", comparison="=", value="5")])
        names = [r[0] for r in page["table"]["rows"]]
        self.assertEqual(len(names), 7)
        self.assertNotIn("Harvard University", names)

    def test_a_number_condition_is_unchanged(self):
        page = self.run_request("count_schools", conditions=[dict(measure="DRVEF.ENRTOT", comparison=">", value="50000")])
        self.assertRegex(page["interpreted"], r"where Total +enrollment > 50000.")


class PromptSize(unittest.TestCase):
    def test_the_shortlist_is_measured_across_a_run_and_flagged(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        import prompt_size
        folder = Path(tempfile.mkdtemp())
        lines = [{"prompt_parts": dict(instructions=1632, measures=w, schools=10, conversation=0, question=5)}
                 for w in [1000] * 8 + [5000] * 2]
        (folder / "questions.jsonl").write_text("\n".join(json.dumps(x) for x in lines), encoding="utf-8")
        s = prompt_size.summary(folder)
        self.assertEqual((s["n"], s["short"]), (10, (1010, 5010)))   # median, 90th percentile
        self.assertTrue(s["flagged"])                                  # 90th percentile over interpret.SHORTLIST_FLAG_90TH


if __name__ == "__main__":
    unittest.main()


BANDS = ["$0–30,000", "$30,001–48,000", "$48,001–75,000", "$75,001–110,000", "over $110,000"]
HARVARD, UCLA, ALASKA_CAREER = 166027, 110662, 103501


class NetPriceByIncome(unittest.TestCase):
    """Step 5.3, family 1 (owner approval and decisions 2026-12-04): net price by family income, a side-by-side set.
    Figures checked against COST2_NETPRICE and COST2_FINANCIALAID, 2023-24."""

    def run_request(self, schools=(), groups=(), parts=(), combine=False, year=None):
        r = rq.empty("breakdown")
        r.update(schools=[dict(name=str(u), id=u) for u in schools], groups=list(groups),
                 measures=[dict(id="COST2_NETPRICE.NPT42", row=[])],
                 breakdown=dict(set="By family income", fixed=[], parts=list(parts), combine=combine))
        if year:
            r["year"].update(year)
        return answer.run_direct(r, {}, Log(Path(tempfile.mkdtemp())), DB, question="[test]")

    def rows(self, page):
        return [r for r in page["table"]["rows"]]

    def test_harvard_all_bands_with_aided_students_and_all_incomes_last(self):
        page = self.run_request([HARVARD])
        self.assertEqual(page["table"]["columns"][0], "Family income")
        self.assertEqual(self.rows(page), [
            ["$0–30,000", "$8,697", "49"], ["$30,001–48,000", "$2,991", "81"], ["$48,001–75,000", "$2,091", "112"],
            ["$75,001–110,000", "$9,941", "59"], ["over $110,000", "$53,337", "124"], ["All incomes", "$19,066", "425"]])
        self.assertIn("broken down by family income", page["interpreted"])

    def test_a_range_on_band_edges_is_combined_and_named(self):
        rows = self.rows(self.run_request([HARVARD], parts=BANDS[1:4], combine=True))
        self.assertEqual([r[0] for r in rows[:3]], BANDS[1:4])
        self.assertTrue(rows[3][0].startswith("Combined: $30,001–48,000, $48,001–75,000, $75,001–110,000"))
        self.assertIn("weighted by the number of aided first-time full-time students in each band", rows[3][0])
        self.assertEqual(rows[3][1:], ["$4,218", "252"])
        self.assertEqual(rows[-1][0], "All incomes")

    def test_a_range_that_cuts_a_band_is_not_combined_and_says_why(self):
        page = self.run_request([HARVARD], parts=BANDS[2:4], combine=False)
        self.assertFalse(any(r[0].startswith("Combined") for r in self.rows(page)))
        self.assertTrue(any("fixed income bands" in n for n in page["notes"]))

    def test_a_public_school_uses_the_in_state_columns(self):
        rows = self.rows(self.run_request([UCLA], parts=BANDS[1:4], combine=True))
        self.assertEqual(rows[3][1:], ["$9,613", "1,100"])
        self.assertEqual(rows[-1], ["All incomes", "$12,548", "2,290"])

    def test_a_group_is_pooled_across_students(self):
        rows = self.rows(self.run_request(groups=["Ivy League"]))
        self.assertEqual([r[1:] for r in rows[:5]], [["$3,287", "658"], ["$3,653", "724"], ["$7,177", "915"],
                                                     ["$15,183", "558"], ["$50,528", "1,969"]])

    def test_a_group_with_both_kinds_is_pooled_for_each_kind(self):
        rows = self.rows(self.run_request(groups=["State: Rhode Island"], parts=BANDS[:2], combine=True))
        self.assertIn("$0–30,000 (Public)", [r[0] for r in rows])
        self.assertEqual(sum(r[0].startswith("Combined") for r in rows), 2)

    def test_blank_bands_say_no_aided_students_and_a_combined_figure_names_them(self):
        page = self.run_request([ALASKA_CAREER], parts=BANDS[:4], combine=True)
        rows = self.rows(page)
        self.assertEqual(rows[2], ["$48,001–75,000", "no aided students in this band", "0"])
        self.assertEqual(rows[4][1:], ["$20,150", "67"])
        self.assertTrue(any("leaves out $48,001–75,000, $75,001–110,000" in n for n in page["notes"]))

    def test_a_trend_reads_each_releases_band_column(self):
        page = self.run_request([HARVARD], parts=BANDS[:1], year=dict(span="range", start=2019, end=2024))
        self.assertEqual(page["table"]["rows"][-1][1:], ["2023-24", "$8,697"])
        self.assertEqual(len(page["table"]["rows"]), 5)

    def test_the_set_lists_its_parts_on_the_shortlist(self):
        short = shortlist.shortlist("Net price by family income at Harvard", DB)
        s = next(s for s in short["sets"] if s["set"] == "By family income")
        self.assertIn("parts: $0–30,000; $30,001–48,000", s["parts"])
        self.assertTrue(s["for"])

    def test_parts_and_combine_travel_through_the_reply(self):
        short = shortlist.shortlist("Net price by family income at Harvard", DB)
        tag = next(s["tag"] for s in short["sets"] if s["set"] == "By family income")
        wire = dict(rq.to_wire(rq.empty("breakdown"), short["tags"]), breakdown=dict(set=tag, fixed=[], parts=[" $0–30,000 "], combine=True))
        got = rq.request_from_wire(wire, short["tags"])["breakdown"]
        self.assertEqual((got["set"], got["parts"], got["combine"]), ("By family income", ["$0–30,000"], True))

    def test_the_build_loads_the_set_for_both_kinds_of_school(self):
        import sqlite3
        db = sqlite3.connect(DB)
        got = dict(db.execute("SELECT total, status FROM breakdown_sets WHERE set_name = 'By family income'"))
        self.assertEqual(got, {"NPIS42": "loaded", "NPT42": "loaded"})

    def test_the_build_test_needs_the_weighted_parts_to_give_the_total(self):
        import sqlite3
        from build import build_dictionary as bd
        db = sqlite3.connect(":memory:")
        db.executescript("""CREATE TABLE P (UNITID, year, A, B, T); CREATE TABLE W (UNITID, year, a, b);
            CREATE TABLE dict_rates (rate_measure, denominator, method, status);
            INSERT INTO dict_rates VALUES ('P.A', 'W.a', 'weighted average', 'ok'), ('P.B', 'W.b', 'weighted average', 'ok');
            INSERT INTO P VALUES (1, 2024, 100, 200, 175), (2, 2024, 100, NULL, 100); INSERT INTO W VALUES (1, 2024, 1, 3), (2, 2024, 4, 0);""")
        self.assertEqual(bd.side_by_side(db, "P", [("A", ""), ("B", "")], "T", "1"), (2, 2, 0))
        db.execute("UPDATE P SET T = 150 WHERE UNITID = 1")
        self.assertEqual(bd.side_by_side(db, "P", [("A", ""), ("B", "")], "T", "1"), (2, 1, 0))


GSU, NOVA = 139940, 232946


class GraduationRatesByGroup(unittest.TestCase):
    """Step 5.3, family 2 (owner approval and decisions 2026-12-04): a graduation rate broken down by race and
    ethnicity, gender, or both, each group's rate from its own completers and cohort (GR), as the tested count sets."""

    def run_request(self, measure, set_name, schools=(), groups=(), parts=(), combine=False):
        r = rq.empty("breakdown")
        r.update(schools=[dict(name=str(u), id=u) for u in schools], groups=list(groups),
                 measures=[dict(id=measure, row=[])], breakdown=dict(set=set_name, fixed=[], parts=list(parts), combine=combine))
        return answer.run_direct(r, {}, Log(Path(tempfile.mkdtemp())), DB, question="[test]")

    def test_georgia_state_by_race_with_cohorts_and_all_students_last(self):
        page = self.run_request("DRVGR.GBA6RTT", "By race and ethnicity", [GSU])
        rows = page["table"]["rows"]
        self.assertEqual(page["table"]["columns"], ["Student group", "Bachelor's degree within six years", "Students in the cohort"])
        self.assertIn(["Black or African American", "52.3%", "1,749"], rows)
        self.assertIn(["Hispanic or Latino", "53.9%", "666"], rows)
        self.assertEqual(rows[-1], ["All students", "52.8%", "4,862"])
        self.assertEqual(len(rows), 10)

    def test_a_part_below_the_guard_carries_the_small_cohort_warning(self):
        warnings = self.run_request("DRVGR.GBA6RTT", "By race and ethnicity", [GSU])["warnings"]
        self.assertTrue(any(w.startswith("Native Hawaiian or Other Pacific Islander at Georgia State University: the rate "
                                         "rests on 3 students") for w in warnings))
        self.assertFalse(any(w.startswith("Black or African American at") for w in warnings))

    def test_named_groups_are_combined_from_their_counts(self):
        rows = self.run_request("DRVGR.GBA6RTT", "By race and ethnicity", [GSU],
                                parts=["Black or African American", "Hispanic or Latino"], combine=True)["table"]["rows"]
        self.assertEqual(rows[2], ["Combined: Black or African American, Hispanic or Latino (their completers over their cohorts)",
                                   "52.8%", "2,415"])

    def test_race_by_gender(self):
        rows = self.run_request("DRVGR.GBA6RTT", "By race, ethnicity and gender", [HARVARD],
                                parts=["Hispanic or Latino women", "Hispanic or Latino men"])["table"]["rows"]
        self.assertEqual(rows[:2], [["Hispanic or Latino men", "94.6%", "93"], ["Hispanic or Latino women", "100%", "84"]])

    def test_a_group_is_pooled_from_counts(self):
        rows = self.run_request("DRVGR.GBA6RTT", "By gender", groups=["Ivy League"])["table"]["rows"]
        self.assertEqual(rows, [["Men", "95.3%", "7,007"], ["Women", "97.0%", "7,652"], ["All students", "96.2%", "14,659"]])

    def test_a_two_year_school_uses_the_150_percent_rate(self):
        rows = self.run_request("DRVGR.GRRTTOT", "By race and ethnicity", [NOVA])["table"]["rows"]
        self.assertIn(["Asian", "41.8%", "831"], rows)
        self.assertEqual(rows[-1], ["All students", "33.1%", "4,729"])

    def test_the_rate_offers_the_count_sets_of_its_cohort(self):
        short = shortlist.shortlist("graduation rate by race at Georgia State", DB)
        m = next(m for m in short["measures"] if m["id"] == "DRVGR.GBA6RTT")
        sets = {s["tag"]: s for s in short["sets"]}
        offered = [sets[t]["set"] for t in m["breakdowns"]]
        self.assertIn("By race and ethnicity", offered)
        self.assertIn("groups: American Indian or Alaska Native", sets[m["breakdowns"][offered.index("By race and ethnicity")]]["parts"])

    def test_the_race_by_gender_count_set_adds_up(self):
        import sqlite3
        got = sqlite3.connect(DB).execute("SELECT n_parts, status FROM breakdown_sets WHERE set_name = "
                                          "'By race, ethnicity and gender' AND \"table\" = 'GR'").fetchone()
        self.assertEqual(got, (18, "loaded"))


class OutcomeMeasuresByCohort(unittest.TestCase):
    """Step 5.3, family 3 (owner approval and decisions 2026-12-04): the Outcome Measures award rate broken down by
    entering cohort, Pell status, or both: each part's rate from its own awards and cohort (OM rows at that OMCHRT
    code), the cohort beside it, and "still enrolled or enrolled elsewhere" beside each part of the eight-year rate."""
    R8, R6 = "rate:Award within eight years (Outcome Measures)", "rate:Award within six years (Outcome Measures)"
    ASU, NOVA = 104151, 232946

    def run_request(self, measure, set_name, schools=(), groups=(), parts=(), combine=False):
        r = rq.empty("breakdown")
        r.update(schools=[dict(name=str(u), id=u) for u in schools], groups=list(groups),
                 measures=[dict(id=measure, row=[])], breakdown=dict(set=set_name, fixed=[], parts=list(parts), combine=combine))
        return answer.run_direct(r, {}, Log(Path(tempfile.mkdtemp())), DB, question="[test]")

    def test_asu_by_entering_cohort_with_the_second_figure(self):
        page = self.run_request(self.R8, "By entering cohort", [self.ASU])
        self.assertEqual(page["table"]["columns"], ["Entering students", "Award within eight years (Outcome Measures)",
                                                    "Students in the cohort", "Still enrolled or enrolled elsewhere (no award here)"])
        self.assertEqual(page["table"]["rows"], [
            ["First-time, full-time", "68.5%", "11,795", "20.6%"], ["First-time, part-time", "19.1%", "141", "53.9%"],
            ["Transfer-in (non-first-time), full-time", "73.0%", "6,207", "16.7%"],
            ["Transfer-in (non-first-time), part-time", "50.3%", "1,524", "28.5%"], ["All entering students", "68.2%", "19,667", "20.2%"]])

    def test_pell_status(self):
        rows = self.run_request(self.R8, "By Pell status", [self.ASU])["table"]["rows"]
        self.assertEqual(rows[:2], [["Pell recipients", "63.0%", "6,997", "21.7%"], ["Not Pell recipients", "71.0%", "12,670", "19.4%"]])

    def test_a_group_is_pooled_from_counts(self):
        rows = self.run_request(self.R8, "By entering cohort", groups=["Ivy League"])["table"]["rows"]
        self.assertEqual(rows[0], ["First-time, full-time", "96.8%", "14,467", "1.5%"])
        self.assertEqual(rows[-1], ["All entering students", "96.3%", "16,274", "1.5%"])

    def test_named_cohort_by_pell_parts_are_combined(self):
        rows = self.run_request(self.R8, "By entering cohort and Pell status", [self.NOVA], combine=True,
                                parts=["First-time, part-time, Pell recipients", "Transfer-in (non-first-time), part-time, Pell recipients"])["table"]["rows"]
        self.assertEqual(rows[2][1:], ["22.9%", "1,876", "19.2%"])
        self.assertEqual(rows[-1], ["All entering students", "29.5%", "15,041", "22.7%"])

    def test_six_years_has_no_second_figure(self):
        page = self.run_request(self.R6, "By entering cohort", [self.ASU])
        self.assertEqual(len(page["table"]["columns"]), 3)
        self.assertEqual(page["table"]["rows"][0], ["First-time, full-time", "66.8%", "11,795"])

    def test_the_rate_offers_the_three_sets(self):
        short = shortlist.shortlist("Outcome measures award rate for part-time transfer students at Northern Virginia "
                                    "Community College", DB)
        m = next(m for m in short["measures"] if m["id"] == self.R8)
        offered = {s["set"] for s in short["sets"] if s["tag"] in m["breakdowns"]}
        self.assertEqual(offered, {"By entering cohort", "By Pell status", "By entering cohort and Pell status"})

    def test_the_sets_add_up_for_every_count_the_rates_read(self):
        import sqlite3
        db = sqlite3.connect(DB)
        for name in ("By entering cohort", "By entering cohort and Pell status", "By Pell status"):
            got = dict(db.execute("SELECT measure, status FROM breakdown_sets WHERE set_name = ? AND \"table\" = 'OM' AND "
                                  "measure IN ('OMACHRT', 'OMAWDN8', 'OMAWDN6', 'OMENRYI', 'OMENRAI')", (name,)))
            self.assertEqual(got, dict.fromkeys(["OMACHRT", "OMAWDN8", "OMAWDN6", "OMENRYI", "OMENRAI"], "loaded"), name)

    def test_a_count_adding_columns_is_missing_when_one_is(self):
        from path import fetch

        class Data:
            def column(self, table, column, extra=None, units=None):
                return {"OMENRYI": {1: 2, 2: None, 3: 5}, "OMENRAI": {1: 10, 2: 4}}[column]
        self.assertEqual(fetch.count_column(Data(), "OM.OMENRYI + OM.OMENRAI", "OMCHRT", "50"), {1: 12})


class GraduationCountNames(unittest.TestCase):
    def test_the_gr_count_columns_are_named_as_counts(self):
        # Step 5.3 (owner decision 2026-12-04): "Graduation rates (150%): Hispanic women" led the model to the count
        entries = shortlist.get_index(DB)["measures"][1]
        self.assertEqual(entries["GR.GRHISPW"]["name"], "Graduation-rate cohort and completers (counts): Hispanic or Latino women")
        import sqlite3
        counts = [f"GR.{v}" for (v,) in sqlite3.connect(DB).execute("SELECT variable FROM dict_measures WHERE \"table\" = 'GR' "
                                                                     "AND format = 'Cont' AND data_type = 'N'")]
        self.assertEqual(len(counts), 30)
        self.assertEqual([k for k in counts if not entries[k]["name"].startswith("Graduation-rate cohort")], [])


class TransferInRows(unittest.TestCase):
    def test_transfer_in_rows_carry_no_first_time_words(self):
        # Step 5.3 change order (owner, 2026-12-04): OMCHRT 30-42 are transfer-in (non-first-time) students
        import sqlite3
        rows = sqlite3.connect(DB).execute("SELECT code, label, synonyms, statement FROM dict_category_codes WHERE "
                                           "\"table\" = 'OM' AND \"column\" = 'OMCHRT' AND code IN (30, 31, 32, 40, 41, 42)").fetchall()
        self.assertEqual(len(rows), 6)
        for code, label, synonyms, statement in rows:
            self.assertTrue(label.startswith("Transfer-in (non-first-time), "), code)
            self.assertNotIn("first-year", synonyms or "", code)
            self.assertNotIn("freshm", synonyms or "", code)
            self.assertNotIn("IPEDS counts first-time", statement or "", code)


class FirstTimePellColumns(unittest.TestCase):
    def test_the_first_time_full_time_pell_columns_say_so(self):
        # Step 5.3 (owner order 2026-12-04): DRVOM's Pell columns cover first-time full-time students only
        entries = shortlist.get_index(DB)["measures"][1]
        self.assertEqual(entries["DRVOM.OM1PellAwdp8"]["name"],
                         "Percent of Pell grant recipients receiving an award - 8 years (first-time full-time students only)")
        self.assertTrue(entries["DRVOM.OM1nPelAwdp8"]["name"].endswith("(first-time full-time students only)"))


class PerTableLimit(unittest.TestCase):
    """Step 5.3 (owner order 2026-12-04): a measure scoring close to a table's fifth is added on top, up to eight a
    table, so a small score shift never silently cuts a relevant measure."""
    def test_smiths_three_student_services_are_all_listed(self):
        ids = listed("Does Smith College offer academic counseling, career placement, and on-campus childcare?")
        for k in ("IC.STUSRV2", "IC.STUSRV4", "IC.STUSRV8"):
            self.assertIn(k, ids)


class NothingDroppedSilently(unittest.TestCase):
    """Step 5.3 round 3 (owner orders 2026-12-05): a breakdown or a condition in the request is applied or named on the
    page; the summary-to-detail link reaches a rate; the year rule; the share of reporting schools."""

    def run_request(self, op, measure=None, schools=(), groups=(), breakdown=None, conditions=(), year=None):
        r = rq.empty(op)
        r.update(schools=[dict(name=str(u), id=u) for u in schools], groups=list(groups), breakdown=breakdown,
                 measures=[dict(id=measure, row=[])] if measure else [], conditions=list(conditions))
        if year:
            r["year"].update(year)
        return answer.run_direct(r, {}, Log(Path(tempfile.mkdtemp())), DB, question="[test]")

    def test_a_breakdown_under_the_schools_operation_is_applied(self):
        page = self.run_request("schools", "COST2_NETPRICE.NPIS42", [166027], breakdown=dict(
            set="By family income", fixed=[], combine=True, parts=["$30,001–48,000", "$48,001–75,000", "$75,001–110,000"]))
        self.assertIn("$4,218", json.dumps(page["table"]["rows"], ensure_ascii=False))

    def test_a_breakdown_a_ranking_cannot_show_is_named(self):
        page = self.run_request("rank", "DRVGR.GBA6RTT", groups=["Ivy League"],
                                breakdown=dict(set="By race and ethnicity", fixed=[], parts=[], combine=False))
        self.assertIn("The breakdown by race and ethnicity was not applied", page["interpreted"])

    def test_a_condition_holds_in_a_ranking(self):
        page = self.run_request("rank", "DRVADM.DVADM01", groups=["Ivy League"],
                                conditions=[dict(measure="ADM.ADMCON7", comparison="=", value="5")])
        self.assertNotIn("Harvard University", [r[1] for r in page["table"]["rows"]])
        self.assertIn("7 of 8 schools meet the conditions.", page["notes"])

    def test_a_condition_on_named_schools_names_those_left_out(self):
        page = self.run_request("schools", "DRVADM.DVADM01", [166027, 130794],
                                conditions=[dict(measure="ADM.ADMCON7", comparison="=", value="5")])
        self.assertEqual([r[0] for r in page["table"]["rows"]], ["Yale University"])
        self.assertIn("Harvard University", " ".join(page["notes"]))

    def test_the_pell_column_reaches_the_outcome_measures_pell_set(self):
        page = self.run_request("breakdown", "DRVOM.OM1PellAwdp8", [104151],
                                breakdown=dict(set="By Pell status", fixed=[], parts=["Pell recipients"], combine=False))
        self.assertEqual(page["table"]["rows"][0][:3], ["Pell recipients", "63.0%", "6,997"])
        self.assertIn("broken down using Award within eight years (Outcome Measures)", page["interpreted"])

    def test_the_rate_links_agree_at_every_school_and_bring_the_rate_to_the_shortlist(self):
        import sqlite3
        got = sqlite3.connect(DB).execute("SELECT COUNT(*), SUM(status = 'loaded') FROM detail_links WHERE detailed LIKE 'rate:%'").fetchone()
        self.assertEqual(got, (16, 16))
        short = shortlist.shortlist("What is the 8-year completion rate for Pell recipients at Arizona State University?", DB)
        m = next(m for m in short["measures"] if m["id"] == OutcomeMeasuresByCohort.R8)
        self.assertIn("By Pell status", {s["set"] for s in short["sets"] if s["tag"] in m["breakdowns"]})

    def test_a_year_not_held_offers_the_nearest_held_year(self):
        page = self.run_request("schools", "DRVADM.DVADM01", [130794], year=dict(stated="2010", span="one year", start=2010))
        self.assertTrue(page["message"].endswith("Percent admitted - total for Academic year Fall 2015."))

    def test_no_year_asked_is_the_latest_year_held(self):
        page = self.run_request("schools", "IC.APPLFEEU", [130794])
        self.assertEqual(page["table"]["rows"], [["Yale University", "$80"]])
        self.assertIn("last collected in Academic year 2023-24", page["interpreted"])

    def test_a_count_with_a_condition_gives_the_share_of_reporting_schools(self):
        page = self.run_request("count_schools", groups=["Ivy League"],
                                conditions=[dict(measure="ADM.ADMCON7", comparison="=", value="5")])
        self.assertEqual(page["table"]["rows"][0][1:], ["7", "8", "87.5%"])
        self.assertIn("out of the 8 schools that reported", " ".join(page["notes"]))


class TransferInDrvom(unittest.TestCase):
    def test_transfer_in_columns_carry_no_first_time_words(self):
        # Step 5.3 round 3 change order (owner, 2026-12-05): DRVOM OM3... and OM4... are transfer-in students
        import sqlite3
        rows = sqlite3.connect(DB).execute("SELECT variable, synonyms, statement, plain_name FROM dict_measures WHERE "
                                           "\"table\" = 'DRVOM' AND (variable LIKE 'OM3%' OR variable LIKE 'OM4%')").fetchall()
        self.assertEqual(len(rows), 54)
        for v, synonyms, statement, name in rows:
            self.assertNotIn("freshm", synonyms or "", v)
            self.assertNotIn("first-year", synonyms or "", v)
            self.assertNotIn("IPEDS counts first-time", statement or "", v)
            self.assertIn("transfer-in (non-first-time)", name, v)
