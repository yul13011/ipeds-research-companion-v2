"""Change order, fields of study (CIP), 2026-11-29: the four-digit series under the 38 families, field and award level
combined, a family's series breakdown built from `parent`, programs offered summed from their six-digit programs, and
the CIP 2010 to 2020 note only on series that changed. Saved replies only: no API call, no shared log. Every expected
figure is computed here from the data with its own query."""
import json
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import config
from path import answer, request as rq, shortlist
from path.log import Log

DB = config.LOCAL_DB.as_posix()
YALE, UCLA = 130794, 110662
CIP_NOTE = "Fields of study are classified with CIP 2020 from 2020-21"


def req(op, **parts):
    r = rq.empty(op)
    r.update(parts)
    return r


def M(i, row=()):
    return dict(id=i, row=[dict(column=c, code=v) for c, v in row])


def years(a, b):
    return dict(rq.no_year(), span="a range of years", start=a, end=b)


def number(cell):
    return int(str(cell).replace(",", ""))


@unittest.skipUnless(config.LOCAL_DB.exists(), "local database not built")
class Fields(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.TemporaryDirectory()
        cls.log = Log(cls.dir.name)
        cls.db = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
        cls.latest = cls.db.execute("SELECT MAX(year) FROM C_A").fetchone()[0]

    @classmethod
    def tearDownClass(cls):
        cls.db.close()
        cls.dir.cleanup()

    def v(self, sql, *args):
        return self.db.execute(sql, args).fetchone()[0]

    def ask(self, question, request):
        reply = dict(kind="request", request=request, edit=None, options=[], chosen=[], decline=None)
        call = lambda system, user, model, schema=None: (json.dumps(reply), {"input_tokens": 1, "output_tokens": 1})
        return answer.ask(question, {}, self.log, call=call)

    # ---- the dictionary
    def test_series_loaded_under_the_families(self):
        q = lambda sql: self.db.execute(sql).fetchall()
        self.assertEqual(q("SELECT COUNT(DISTINCT code) FROM dict_category_codes WHERE \"table\"='C_A' AND level='series'"), [(411,)])
        self.assertEqual(q("SELECT COUNT(DISTINCT code) FROM dict_category_codes WHERE \"table\"='C_A' AND level='series' "
                           "AND in_latest='yes'"), [(405,)])
        self.assertEqual(q("SELECT COUNT(*) FROM dict_category_codes WHERE \"table\"='C_A' AND level='family'"), [(38,)])
        self.assertEqual(q("SELECT label, synonyms, parent FROM dict_category_codes WHERE \"table\"='C_A' AND code='45.06'"),
                         [("Economics", None, "45")])           # "econ" is the subject's word (P4)
        self.assertEqual(q("SELECT synonyms FROM dict_category_codes WHERE \"table\"='C_A' AND code IN ('26', '26.01') ORDER BY code"),
                         [(None,), (None,)])                            # "biology" is the subject Biology = 26 (P4)
        self.assertEqual(q("SELECT COUNT(*), MAX(label) FROM dict_category_codes WHERE \"table\"='C_A' AND code='51.38'"),
                         [(1, "Registered Nursing, Nursing Administration, Nursing Research and Clinical Nursing")])   # full name
        self.assertEqual(q("SELECT label, years FROM dict_category_codes WHERE \"table\"='C_A' AND code='31.05' ORDER BY years"),
                         [("Health and Physical Education/Fitness", "2015-2019"),
                          ("Sports, Kinesiology, and Physical Education/Fitness", "2020-2024")])   # a real rename keeps both
        self.assertEqual({s for (s,) in q("SELECT status FROM breakdown_sets WHERE set_name='Degrees by series within a field'")},
                         {"loaded"})

    def test_econ_phds_are_found_by_their_words(self):
        s = shortlist.shortlist("how many econ phds are awarded?", DB)
        rows = {(r["column"], r["code"]) for r in s["rows"] if r["table"] == "C_A"}
        self.assertLessEqual({("CIPCODE", "S:Economics"), ("AWLEVEL", "17")}, rows)   # the subject (P4)

    # ---- the five questions of the change order
    def test_economics_phds_nationally(self):
        page = self.ask("how many econ phds are awarded nationally?",
                        req("group", measures=[M("C_A.CTOTALT", [("CIPCODE", "S:Economics"), ("AWLEVEL", "17")])]))
        self.assertEqual(page["kind"], "answer")
        scope = "National universe"                                 # no group named: the national universe
        expected = self.v("SELECT SUM(c.CTOTALT) FROM C_A c JOIN group_membership g ON g.unitid = c.UNITID AND g.year = c.year "
                          "WHERE c.year = ? AND c.CIPCODE = '45.06' AND c.AWLEVEL = 17 AND c.MAJORNUM = 1 AND g.group_name = ?",
                          self.latest, scope)
        self.assertEqual(number(page["table"]["rows"][0][1]), expected)
        self.assertIn("Economics (CIP 45.06)", page["interpreted"])
        self.assertIn("Doctor's degree - research/scholarship", page["interpreted"])

    def test_economics_bachelors_at_yale_over_ten_years(self):
        page = self.ask("Yale economics bachelor's degrees 2015 to 2024",
                        req("schools", measures=[M("C_A.CTOTALT", [("CIPCODE", "S:Economics"), ("AWLEVEL", "5")])],
                            schools=[dict(name="Yale", id=YALE)], year=years(2015, 2024)))
        got = {int(r[0][:4]): number(r[2]) for r in page["table"]["rows"]}   # each row's own release ("2016-17")
        expected = {y: self.v("SELECT CTOTALT FROM C_A WHERE UNITID = ? AND year = ? AND CIPCODE = '45.06' AND AWLEVEL = 5 "
                              "AND MAJORNUM = 1", YALE, y) for y in got}
        self.assertEqual(sorted(got), list(range(2016, 2025)))         # awards from July 2015 to June 2024
        self.assertEqual(got, expected)
        self.assertFalse(any(CIP_NOTE in n for n in page["notes"]))   # an unchanged series carries no CIP 2020 note

    def test_psychology_degrees_by_series_at_one_school(self):
        page = self.ask("psychology degrees by series at UCLA",
                        req("breakdown", measures=[M("C_A.CTOTALT", [("CIPCODE", "S:Psychology")])], schools=[dict(name="UCLA", id=UCLA)],
                            breakdown=dict(set="Degrees by series within a field", fixed=[])))
        self.assertEqual(page["kind"], "answer")
        rows = {r[0]: number(r[1]) for r in page["table"]["rows"]}
        expected = dict(self.db.execute(
            "SELECT k.label, c.CTOTALT FROM C_A c JOIN dict_category_codes k ON k.\"table\" = 'C_A' AND k.code = c.CIPCODE "
            "AND k.in_latest = 'yes' WHERE c.UNITID = ? AND c.year = ? AND c.AWLEVEL = 12 AND c.MAJORNUM = 1 "
            "AND c.CIPCODE LIKE '42.__'", (UCLA, self.latest)).fetchall())
        family = self.v("SELECT CTOTALT FROM C_A WHERE UNITID = ? AND year = ? AND AWLEVEL = 12 AND MAJORNUM = 1 AND CIPCODE = '42'",
                        UCLA, self.latest)
        self.assertGreater(len(expected), 1)
        self.assertEqual({k: v for k, v in rows.items() if k != "Total"}, expected)
        self.assertEqual(rows["Total"], family)                     # the family row: one CIP level, never added across
        self.assertEqual(sum(expected.values()), family)
        self.assertEqual(page["interpreted"].count("Psychology (CIP 42)"), 1)

    def test_programs_offered_in_economics(self):
        page = self.ask("how many economics programs does Yale offer?",
                        req("schools", measures=[M("CDEP.PTOTAL", [("CIPCODE", "45.06")])], schools=[dict(name="Yale", id=YALE)]))
        expected = self.v("SELECT SUM(PTOTAL) FROM CDEP WHERE UNITID = ? AND year = ? AND CIPCODE LIKE '45.06__'", YALE, self.latest)
        self.assertEqual(number(page["table"]["rows"][0][1]), expected)  # the series: the sum of its six-digit programs
        self.assertIn("Economics (CIP 45.06)", page["interpreted"])

    def test_a_series_new_in_2020(self):
        page = self.ask("data science bachelor's degrees nationally 2018 to 2024",
                        req("group", measures=[M("C_A.CTOTALT", [("CIPCODE", "S:Data science"), ("AWLEVEL", "5")])], year=years(2018, 2024)))
        cells = {r[0].split()[0]: r[2] for r in page["table"]["rows"]}
        self.assertEqual(cells["2019-20"], "not a separate category then")
        self.assertNotEqual(cells["2020-21"], "not a separate category then")
        self.assertTrue(any(CIP_NOTE in n for n in page["notes"]))    # a series added in 2020-21 carries the note
        self.assertTrue(any("was not a separate category in 2019-20" in n for n in page["notes"]))
        self.assertFalse(any("did not collect" in n for n in page["notes"]))

    # ---- field and award level combine
    def test_one_field_by_award_level(self):
        page = self.ask("economics degrees by award level",
                        req("breakdown", measures=[M("C_A.CTOTALT", [("CIPCODE", "S:Economics")])], breakdown=dict(set="Awards by level", fixed=[])))
        rows = {r[0]: number(r[1]) for r in page["table"]["rows"]}
        scope = "National universe"
        total = self.v("SELECT SUM(c.CTOTALT) FROM C_A c JOIN group_membership g ON g.unitid = c.UNITID AND g.year = c.year "
                       "WHERE c.year = ? AND c.CIPCODE = '45.06' AND c.AWLEVEL = 15 AND c.MAJORNUM = 1 AND g.group_name = ?",
                       self.latest, scope)
        self.assertEqual(rows["Total"], total)

    def test_a_series_breakdown_needs_a_field(self):
        page = self.ask("degrees by series within a field at Yale",
                        req("breakdown", measures=[M("C_A.CTOTALT")], schools=[dict(name="Yale", id=YALE)],
                            breakdown=dict(set="Degrees by series within a field", fixed=[])))
        self.assertEqual(page["kind"], "decline")
        self.assertIn("name the field", page["message"])

    # ---- doctorates (owner decision 2026-11-29)
    def test_phd_is_the_research_doctorate_and_doctorate_a_term(self):
        q = lambda sql: self.db.execute(sql).fetchall()
        self.assertEqual(q("SELECT synonyms FROM dict_category_codes WHERE \"table\"='C_A' AND \"column\"='AWLEVEL' AND code='17'"),
                         [("PhD; PhDs",)])
        self.assertEqual(q("SELECT reading, condition, is_default, always_ask FROM dict_terms WHERE term='doctorate' ORDER BY rowid"),
                         [("Research doctorates", "AWLEVEL = 17", "yes", "offer"),
                          ("Professional-practice doctorates", "AWLEVEL = 18", "no", "offer")])

    def test_economics_doctorates_default_and_offer(self):
        page = self.ask("how many economics doctorates were awarded at Yale?",
                        req("schools", measures=[M("C_A.CTOTALT", [("CIPCODE", "S:Economics")])], schools=[dict(name="Yale", id=YALE)],
                            readings=[dict(term="doctorate", reading="Research doctorates")]))
        expected = self.v("SELECT CTOTALT FROM C_A WHERE UNITID = ? AND year = ? AND CIPCODE = '45.06' AND AWLEVEL = 17 AND MAJORNUM = 1",
                          YALE, self.latest)
        self.assertEqual(number(page["table"]["rows"][0][1]), expected)
        self.assertIn("research/scholarship doctorates", page["interpreted"])
        self.assertEqual(page["offers"], ["Professional-practice doctorates"])
        state = {}
        answer.ask("how many economics doctorates were awarded at Yale?", state, self.log, call=lambda *a, **k: (json.dumps(dict(
            kind="request", request=req("schools", measures=[M("C_A.CTOTALT", [("CIPCODE", "S:Economics")])], schools=[dict(name="Yale", id=YALE)],
                                        readings=[dict(term="doctorate", reading="Research doctorates")]),
            edit=None, options=[], chosen=[], decline=None)), {"input_tokens": 1, "output_tokens": 1}))
        other = answer.take_offer(0, state, self.log)               # the other reading keeps the field
        self.assertIn("Economics (CIP 45.06)", other["interpreted"])
        self.assertIn("professional-practice doctorates", other["interpreted"])

    # ---- a measure choice that matches exactly one reading counts as that reading (owner decision 2026-11-30)
    def test_award_level_17_counts_as_the_research_doctorate_reading(self):
        page = self.ask("how many econ phds did Yale award?",
                        req("schools", measures=[M("C_A.CTOTALT", [("CIPCODE", "S:Economics"), ("AWLEVEL", "17")])],
                            schools=[dict(name="Yale", id=YALE)]))
        self.assertEqual(page["kind"], "answer")
        self.assertIn("Doctorates are read as research/scholarship doctorates", page["interpreted"])
        self.assertEqual(page["offers"], ["Professional-practice doctorates"])
        page = self.ask("how many econ bachelor's degrees did Yale award?",          # another award level: no reading
                        req("schools", measures=[M("C_A.CTOTALT", [("CIPCODE", "S:Economics"), ("AWLEVEL", "5")])],
                            schools=[dict(name="Yale", id=YALE)]))
        self.assertNotIn("doctorates", page["interpreted"])
        self.assertEqual(page.get("offers"),          # no reading offered; the second-majors offer (2026-12-08): 165 + 47
                         ["Including second majors would add 47 degrees (+28%). Show first and second majors?"])

    def test_instructional_staff_row_counts_as_the_faculty_reading(self):
        page = self.ask("How many instructional staff does Yale have?",
                        req("schools", measures=[M("EAP.EAPTOT", [("EAPCAT", "21000")])], schools=[dict(name="Yale", id=YALE)]))
        self.assertEqual(page["kind"], "answer")                                  # answered, not asked
        expected = self.v("SELECT EAPTOT FROM EAP WHERE UNITID = ? AND year = (SELECT MAX(year) FROM EAP) AND EAPCAT = 21000", YALE)
        self.assertEqual(number(page["table"]["rows"][0][1]), expected)
        self.assertIn("Counts include medical school staff", page["interpreted"])
        page = self.ask("How many faculty does Yale have?",                       # no row: still asks
                        req("schools", measures=[M("EAP.EAPTOT")], schools=[dict(name="Yale", id=YALE)]))
        self.assertEqual(page["kind"], "clarify")

    def test_the_cip_note_on_a_changed_family_not_on_the_total(self):
        page = self.ask("psychology degrees nationally 2018 to 2024",
                        req("group", measures=[M("C_A.CTOTALT", [("CIPCODE", "S:Psychology")])], year=years(2018, 2024)))
        self.assertTrue(any(CIP_NOTE in n for n in page["notes"]))    # psychology gained programs in 2020-21
        page = self.ask("degrees awarded nationally 2018 to 2024", req("group", measures=[M("C_A.CTOTALT")], year=years(2018, 2024)))
        self.assertFalse(any(CIP_NOTE in n or "Field-of-study codes changed" in n for n in page["notes"]))   # not the total


if __name__ == "__main__":
    unittest.main()
