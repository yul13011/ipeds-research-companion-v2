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

    def test_harvard_net_price_by_income_lists_more_bands(self):
        # 2023-24 own columns for a private school. Before 5.1, 1 of 5 bands was listed; the per-table limit still
        # cuts the middle two (the public columns compete): the named category sets (step 5, part 3) list all five.
        bands = {f"COST2_NETPRICE.NPT4{i}2" for i in range(1, 6)}
        self.assertGreaterEqual(len(bands & set(listed("Net price by family income at Harvard"))), 3)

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
