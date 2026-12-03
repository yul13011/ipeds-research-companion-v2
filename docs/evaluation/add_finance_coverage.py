"""Adds the finance and coverage questions (docs/evaluation/new_questions_draft.csv, 73 turns) to questions.csv with
status "new" (owner request 2026-12-01). Each row was checked against the codebook titles in the database
(dict_measures, measure_years for the years each item has values, value_labels for codes), the groups (group_list),
the schools (directory, 2024-25) and each school's finance form (F_F1A GASB, F_F2 FASB, F_F3 for-profit) and parent or
child reporting (FLAGS.PRCH_F). Where the data said otherwise than the draft, the expectation follows the data and the
note says "Corrected:". A field is left blank where it couldn't be settled. Run once; rerunning replaces these rows.

    .venv\\Scripts\\python.exe docs/evaluation/add_finance_coverage.py
"""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import evaluation

TENY = "2015-16..2024-25"
NE_AS = "Baccalaureate Colleges: Arts & Sciences Focus"
R1 = "Research 1: Very High Spending and Doctorate Production"

# id: (operation, measures, schools, groups, schools_shown, years_shown, years, must_show, must_not, correction or check note, expect override)
ROWS = {
 "finance:f01:1": ("school_vs_group", "DRVF.F2TUFEPC", "204501", f"{NE_AS};State: Ohio", "each", "one", "2023-24", "Oberlin College", "",
                   "Checked: Oberlin (204501) reports on the FASB form; tuition and fees as a percent of core revenues is DRVF.F2TUFEPC; Oberlin is in the Arts & Sciences Focus group. FY2023 is the 2023-24 release.", None),
 "finance:f02:1": ("schools", "F_F1A.F1B11", "170976", "", "each", "each", TENY, "University of Michigan-Ann Arbor", "",
                   "Checked: GASB state appropriations F_F1A.F1B11, held 2015-16 to 2024-25.", None),
 "finance:f03:1": ("schools", "DRVF.F1STAPPC;DRVF.F1LCAPPC;DRVF.F1TUFEPC", "135717", "", "each", "one", "", "Miami Dade College", "",
                   "Checked: GASB shares of core revenues (state, local appropriations, tuition and fees) exist as ready-made ratios.", None),
 "finance:f04:1": ("rank", "", "", "HBCUs", "each", "one", "", "", "",
                   "Corrected: there is no ready-made federal-only share. DRVF.F1GVGCPC / F2GVGCPC are government (federal, state and local) grants and contracts as a percent of core revenues; federal grants alone (F_F1A.F1B02, F_F2.F2D05) have no share. Measure left blank: step 5 gap (a federal share, or the formula field).", None),
 "finance:f05:1": ("schools", "F_F2.F2D08A", "152080", "", "each", "each", TENY, "University of Notre Dame", "",
                   "Corrected: FASB reports private gifts on their own (F_F2.F2D08A, Private gifts - Total) besides gifts, grants and contracts combined (F2D08), so gifts alone can be shown.", None),
 "finance:f06:1": ("schools", "DRVF.F1INSTPC;DRVF.F1RSRCPC", "228778", "", "each", "one", "", "The University of Texas at Austin", "",
                   "Checked: GASB instruction and research as percents of core expenses.", None),
 "finance:f07:1": ("schools", "DRVF.F1INSTFT", "110583;122409;110565", "", "each", "one", "",
                   "California State University-Long Beach; San Diego State University; California State University-Fullerton", "",
                   "Checked: instruction expenses per FTE (GASB), three schools.", None),
 "finance:f08:1": ("school_vs_group", "DRVF.F2INSUPC", "131520", "HBCUs;Private not-for-profit", "each", "one", "", "Howard University", "",
                   "Checked: Howard reports on the FASB form. The ready-made ratio is institutional support as a percent of core expenses (not total expenses): the answer should name that base.", None),
 "finance:f09:1": ("schools", "F_F1A.F1C192;F_F1A.F1C193;F_F1A.F1D02", "104151", "", "each", "each", TENY, "Arizona State University", "",
                   "Corrected: Arizona State has two IPEDS records; finance is reported by Arizona State University Campus Immersion (104151, the parent record including Digital Immersion). Salaries and wages F1C192, benefits F1C193, total expenses F1D02.", None),
 "finance:f10:1": ("rank", "DRVF.F1STSVFT", "", "Public, 2-year;State: California", "each", "one", "", "", "",
                   "Checked: student services expenses per FTE (GASB). Public 2-year in California has 98 schools; the group 'System: California Community College System' (96) is also acceptable.", None),
 "finance:f11:1": ("schools", "F_F2.F2H02", "168342", "", "each", "each", TENY, "Williams College", "",
                   "Checked: FASB value of endowment assets at the end of the fiscal year, held 2015-16 to 2024-25 (FY2023 = 2023-24).", None),
 "finance:f12:1": ("rank", "DRVF.F2ENDMFT|DRVF.F1ENDMFT", "141060", "HBCUs", "each", "one", "", "Spelman College", "",
                   "Checked: endowment assets (year end) per FTE: FASB for private HBCUs, GASB for public ones.", None),
 "finance:f13:1": ("group", "F_F1A.F1H02", "", "Flagship universities", "combined", "one", "", "mean|average", "",
                   "Checked: the group exists; flagships are public (GASB F1H02). Mean per school (total / N), N stated (owner decision 2026-12-01).", None),
 "finance:f14:1": ("schools", "F_F1A.F1H02", "138187", "", "each", "one", "", "Valencia College", "",
                   "Corrected: Valencia reports endowment assets every year (about $92.6 million at the end of FY2024), so the expected reply is an answer.", "answer"),
 "finance:f15:1": ("schools", "F_F2.F2C08;F_F2.F2D01", "184348", "", "each", "one", "", "Drew University", "",
                   "Checked: Drew reports on the FASB form: allowances applied to tuition and fees (F2C08) and tuition and fees (F2D01). No ready-made discount rate: step 5 gap.", None),
 "finance:f16:1": ("school_vs_group", "COST2_NETPRICE.NPIS412", "204796", "Big Ten Conference;Public", "each", "one", "", "Ohio State University-Main Campus", "",
                   "Corrected: Ohio State has six IPEDS records; the question means Ohio State University-Main Campus (204796). Net price for income $0-30,000 (public, in-state) is NPIS412; the Big Ten has 16 public members.", None),
 "finance:f17:1": ("schools", "DRVCOST.CINSOFF|DRVCOST.COTSOFF|DRVCOST.CINSFAM?with family|DRVCOST.COTSFAM?with family|DRVCOST.CINSON?on campus|DRVCOST.COTSON?on campus;COST2_NETPRICE.NPGRN2|rate:Average net price, students awarded grant or scholarship aid, private", "484613", "", "each", "one", "", "University of Phoenix", "",
                   "Corrected: University of Phoenix-Arizona (484613) is the parent record; the state units are child records reporting with it. Cost of attendance = total price living off campus, not with family (DRVCOST.CINSOFF, $20,728 in 2024-25; Phoenix has no on-campus price); any arrangement the page names is accepted (owner decision 2026-12-01).", None),
 "finance:f18:1": ("schools", "F_F2.F2A06", "221999", "", "each", "each", TENY, "Vanderbilt University", "",
                   "Checked: FASB total net assets (F2A06).", None),
 "finance:f19:1": ("schools", "F_F1A.F1A06;F_F1A.F1A13", "234076;199120", "", "each", "one", "",
                   "University of Virginia-Main Campus; University of North Carolina at Chapel Hill", "",
                   "Corrected: the University of Virginia is University of Virginia-Main Campus (234076). GASB total assets and total liabilities.", None),
 "finance:f20:1": ("schools", "F_F1A.F1D01", "186380", "", "each", "one", "2023-24", "Rutgers", "",
                   "Checked: each Rutgers campus reports its own finance (FY2023 total revenues: New Brunswick $4.16 billion, Newark $0.46 billion, Camden $0.21 billion). Asks which campus, or states New Brunswick (186380) (owner decision 2026-12-01).", None),
 "finance:f20:2": ("schools", "DRVF.F1TUFEPC", "", "", "each", "one", "2023-24", "", "",
                   "Checked: the ready-made share is tuition and fees as a percent of core revenues, not of total revenues: the answer should name the base.", None),
 "finance:f20:3": ("schools", "F_F2.F2B01", "214777", "", "each", "one", "2023-24", "Pennsylvania State University", "",
                   "Corrected: Penn State reports on the FASB form (state-related), through Pennsylvania State University-Main Campus (214777), the parent record for its campuses. Total revenues and investment return F2B01.", None),
 "finance:f20:4": ("schools", "DRVF.F1TUFEPC|DRVF.F2TUFEPC|F_F1A.F1D01?total revenue|F_F2.F2B01?total revenue", "186380;214777", "", "each", "each", TENY, "Rutgers; Pennsylvania State University", "",
                   "Tuition share of revenue for each school, one point per year; total revenue acceptable if labelled (owner decision 2026-12-01). The two schools use different forms (Rutgers GASB F1TUFEPC, Penn State FASB F2TUFEPC).", None),
 "finance:f21:1": ("rank", "F_F1A.F1C021", "", "Public|Public, 4-year or above", "each", "one", "", "", "",
                   "Checked: GASB research expenses (F1C021).", None),
 "finance:f21:2": ("rank|list", "F_F1A.F1C021", "", "Public|Public, 4-year or above;Midwest", "each", "one", "", "", "",
                   "Checked: the group 'Midwest' exists. Keeps the previous ten schools, filtered.", None),
 "finance:f21:3": ("group|schools", "F_F1A.F1C021", "", "", "combined", "one", "", "mean|average", "",
                   "The mean per school of the specific schools from turn 2 (the top-10 public schools in the Midwest), not the whole Midwest group, N stated (owner decision 2026-12-01). Schools left blank: they are known only from turn 2's answer.", None),
 "finance:f22:1": ("rank|schools", "DRVF.F2ENDMFT|DRVF.F1ENDMFT", "", f"{NE_AS};New England", "each", "one", "", "", "",
                   "Checked: 28 Arts & Sciences Focus colleges in New England.", None),
 "finance:f22:2": ("", "", "", "", "", "", "", "end", "",
                   "Checked: the measure is year-end endowment per FTE.", None),
 "finance:f22:3": ("", "", "164465", "", "", "", "", "Amherst College", "", "", None),
 "finance:f23:1": ("", "", "214777", "", "", "", "", "", "",
                   "Corrected: Penn State reports on the FASB form, so the offer is debt related to property, plant and equipment (F_F2.F2A03A) or total net assets (F2A06), not GASB net position. Step 5 gap: an outside_ipeds row for credit ratings.", None),
 "finance:f24:1": ("schools", "F_F2.F2H03B;F_F2.F2H01;F_F2.F2H02", "243744", "", "each", "one", "2024-25", "Stanford University", "",
                   "Checked: endowment net investment return in dollars (F2H03B) is collected from FY2020 on; beginning and end values every year.", None),
 "finance:f25:1": ("", "", "162928", "", "", "", "", "", "",
                   "Corrected: Johns Hopkins reports on the FASB form: the offers are federal grants and contracts (F_F2.F2D05) or research expenses (F_F2.F2E021). Step 5 gap: an outside_ipeds row for indirect cost rates.", None),
 "finance:f26:1": ("", "", "", "", "", "", "", "", "",
                   "Checked: each University of Illinois campus (Urbana-Champaign, Chicago, Springfield) and the system office report their own finance. The offer is total plant, property and equipment (F_F1A.F1A27T4). Step 5 gap: an outside_ipeds row for deferred maintenance.", None),
 "finance:f27:1": ("", "", "135717", "", "", "", "", "", "",
                   "Offer: the tuition revenue trend (GASB F_F1A.F1B01).", None),
 "finance:f28:1": ("schools", "DRVF.F1INSTFT|DRVF.F2INSTFT", "170976;147767", "", "each", "one", "",
                   "University of Michigan-Ann Arbor; Northwestern University", "",
                   "Checked: Michigan GASB, Northwestern FASB; instruction expenses per FTE exist on both forms.", None),
 "finance:f29:1": ("schools", "DRVF.F3INSTFT;DRVF.F3RSRCFT", "484613", "", "each", "one", "", "University of Phoenix", "",
                   "Corrected: the for-profit form does report instruction and research expenses (DRVF.F3INSTFT, F3RSRCFT; F_F3.F3E011, F3E02A1), so the expected reply is an answer.", "answer"),
 "finance:f30:1": ("schools", "F_F1A.F1D01", "", "", "", "one", "", "University of California", "",
                   "Corrected: IPEDS has a system record, University of California-System Administration Central Office (124557): it reports total revenues for the system ($55.7 billion, FY2023), and the campuses are partial child records. Answering from it, named, is acceptable, as is asking.", None),
 "finance:f31:1": ("schools", "rate:Core expenses per FTE student|DRVF.F1INSTFT", "104151", "", "each", "one", "", "Arizona State University", "",
                   "Corrected: finance is reported by Arizona State University Campus Immersion (104151).", None),
 "coverage:g01:1": ("schools", "C_A.CTOTALW[CIPCODE=14,AWLEVEL=5]", "139755", "", "each", "one", "2024-25", "Georgia Institute of Technology", "",
                    "Checked: Georgia Tech is Georgia Institute of Technology-Main Campus (139755); 2023-24 awards are in the 2024-25 release.", None),
 "coverage:g02:1": ("schools", "", "110635", "", "each", "each", "", "University of California-Berkeley", "",
                    "Checked: C_A.CHISPT and C_A.CTOTALT (CIP 99, bachelor's) give the counts; the share needs a formula. Measures left blank. Step 5 gap: shares by race (the formula field, Stage 7).", None),
 "coverage:g03:1": ("rank", "C_A.CBKAAM[CIPCODE=26,AWLEVEL=5]", "", "HBCUs", "each", "one", "", "", "", "Checked: C_A has Black men (CBKAAM) by field.", None),
 "coverage:g04:1": ("schools", "", "135717", "", "each", "one", "", "Miami Dade College", "",
                    "Checked (verify resolved): completers by age are in C_C, by award level (associate = AWLEVELC 3), as a student count, with ages under 18, 18-24, 25-39, 40 and above, unknown. There is no 25-and-older column: it is 25-39 plus 40 and above. Measures left blank: one figure needs two columns added.", None),
 "coverage:g05:1": ("schools", "DRVGR.GBA6RTBK;DRVGR.GBA6RTWH", "100751", "", "each", "one", "", "The University of Alabama", "", "Checked.", None),
 "coverage:g06:1": ("schools", "", "104151;204796;170976", "", "each", "one", "", "Pell", "",
                    "Corrected (verify resolved): IPEDS reports no non-Pell rate directly. Accepted (owner decision 2026-12-01): the Pell rate (DRVGR.PGBA6RT) beside the 'neither' (NRBA6RT) and 'subsidized loan, no Pell' (SSBA6RT) rates, or one non-Pell rate pooled from the GR_PELL_SSL cohort counts if the page says how it was combined. Measures left blank: either reading passes. Arizona State = Campus Immersion (104151, confirmed); Ohio State = Main Campus. Clarifying question allowed (owner decision 2026-12-02, 9.10).", "answer|clarify"),
 "coverage:g07:1": ("rank", "DRVGR.GBA6RTW;DRVGR.GBA6RTM", "", R1, "each", "one", "", "", "", "Checked.", None),
 "coverage:g08:1": ("schools", "DRVGR.GBA6RTHS", "228796", "", "each", "each", TENY, "The University of Texas at El Paso", "", "Checked.", None),
 "coverage:g09:1": ("schools", "DRVEF.RMOUSTTP", "170976", "", "each", "one", "2024-25", "University of Michigan-Ann Arbor", "",
                    "Checked (verify resolved): fall 2024 is a required (even) year for residence; a ready-made percent out-of-state of first-time undergraduates exists (DRVEF.RMOUSTTP).", None),
 "coverage:g10:1": ("breakdown", "EFC.EFRES01", "100751", "", "each", "one", "2024-25", "The University of Alabama", "",
                    "Checked: breakdown set 'First-time students by state of residence'; the latest required year is fall 2024.", None),
 "coverage:g11:1": ("schools", "EFA.EFNRALT|DRVEF.PctEnrNr", "193900", "", "each", "each", TENY, "New York University", "",
                    "Checked: IPEDS's term is U.S. Nonresident.", None),
 "coverage:g12:1": ("breakdown", "", "433387", "", "each", "one", "", "Western Governors University", "",
                    "Checked (verify resolved): age is required in odd years (fall 2023 is the latest required year), but Western Governors University reports it every year, fall 2024 included. Breakdown set 'Fall enrollment by age' (code 7 = 25 and over). Measures left blank.", None),
 "coverage:g13:1": ("schools", "DRVEF.PCTDEEXC", "183026", "", "each", "one", "", "Southern New Hampshire University", "", "Checked.", None),
 "coverage:g14:1": ("group", "", "", "Public, 2-year", "combined", "each", "2019-20..2021-22", "", "",
                    "Checked: fall counts by distance education are in EFA_DIST (exclusively, some, none), held every year. 'At least one' = exclusively plus some, pooled from counts. Measures left blank: no single item.", None),
 "coverage:g15:1": ("schools", "", "240444", "", "each", "one", "2024-25", "University of Wisconsin-Madison", "",
                    "Checked: EAP code EAPCAT 21020 = instructional staff, tenured (full-time count EAPFT). The share needs a formula. Measures left blank.", None),
 "coverage:g16:1": ("breakdown", "EAP.EAPTOT", "198419", "", "each", "one", "", "Duke University", "", "Checked: breakdown set 'Staff by occupation'.", None),
 "coverage:g17:1": ("schools", "S_NH.HRTOTLT[SNHCAT=21000]", "204796", "", "each", "one", "2024-25", "Ohio State University-Main Campus", "",
                    "Checked: full-time new hires, instructional staff (SNHCAT 21000), from the latest release, with its hiring period named on the page (owner decision 2026-12-01).", None),
 "coverage:g18:1": ("schools", "rate:Average salary equated to nine months, full-time instructional staff, professors|SAL_IS.SAEQ9AT[ARANK=1]",
                    "214777;186380;163286", "", "each", "one", "", "Pennsylvania State University-Main Campus; Rutgers University-New Brunswick; University of Maryland-College Park", "",
                    "Checked: Penn State = Main Campus.", None),
 "coverage:g19:1": ("schools", "ADM.APPLCN;ADM.APPLCNW", "110662", "", "each", "one", "2024-25", "University of California-Los Angeles", "", "Checked.", None),
 "coverage:g20:1": ("schools|list", "ADM.ADMCON7", "", "Ivy League", "each", "one", "2023-24", "", "",
                    "Checked (verify resolved): ADMCON7 'Admission test scores': 1 = required, 3 = not considered (test blind), 5 = not required but considered (test optional).", None),
 "coverage:g21:1": ("schools", "ADM.ACTCM25;ADM.ACTCM75", "221999", "", "each", "one", "", "Vanderbilt University", "", "Checked.", None),
 "coverage:g22:1": ("schools", "DRVEF12.UNDUP;DRVEF.ENRTOT", "138187", "", "each", "one", "", "Valencia College", "",
                    "The 12-month headcount for 2023-24 (2024-25 release) beside fall 2023 enrollment (2023-24 release) (owner decision 2026-12-01).", None),
 "coverage:g23:1": ("schools", "EFIA.CDACTUA", "150987", "", "each", "one", "2024-25", "Ivy Tech Community College", "", "Checked.", None),
 "coverage:g24:1": ("schools", "EFCP.EFTOTLT", "243780", "", "each", "one", "2024-25", "Purdue University-Main Campus", "",
                    "Checked (verify resolved): enrollment by major is collected in even years only (fall 2024 is one), for CIP 13, 14, 22, 26, 27, 40, 51 and 52. Purdue = Main Campus.", None),
 "coverage:g25:1": ("", "", "166027", "", "", "", "", "45.06|economics", "",
                    "Checked (verify resolved): economics (45) is not among the fields collected in enrollment by major. Offer: economics degrees awarded (C_A.CTOTALT, CIP 45.06).", None),
 "coverage:g26:1": ("schools", "DRVGR.PGBA6RT", "139940", "", "each", "one", "", "Georgia State University", "",
                    "Checked: Georgia State University (139940); its Perimeter College is a separate record.", None),
 "coverage:g26:2": ("schools", "", "139940", "", "each", "one", "", "Pell", "",
                    "Corrected: no non-Pell rate is reported directly. Accepted (owner decision 2026-12-01): the 'neither' and 'subsidized loan, no Pell' rates beside the Pell rate, or a pooled non-Pell rate if the page says how it was combined. Measures left blank. Step 5 gap. Clarifying question allowed (owner decision 2026-12-02, 9.10).", "answer|clarify"),
 "coverage:g26:3": ("schools", "", "139940", "", "each", "each", "2017-18..2024-25", "", "", "Pell rate held from the 2016-17 release on.", None),
 "coverage:g26:4": ("rank", "", "", "State: Georgia;Public, 4-year or above", "each", "one", "", "", "", "", None),
 "coverage:g27:1": ("schools", "", "166683", "", "each", "one", "", "Massachusetts Institute of Technology", "",
                    "Checked: full-time instructional staff by gender is S_IS (HRTOTLW), breakdown sets 'Full-time instructional staff by rank' and 'By gender'. Measures left blank.", None),
 "coverage:g27:2": ("schools", "", "166683", "", "each", "one", "", "", "", "The share (women / all professors, S_IS ARANK 1) needs a formula. Step 5 gap.", None),
 "coverage:g27:3": ("schools", "", "166683;110404", "", "each", "one", "", "California Institute of Technology", "", "", None),
 "coverage:g28:1": ("", "", "243744", "", "", "", "", "Pell", "", "Step 5 gap: an outside_ipeds row for first-generation status; the Pell concept row exists.", None),
 "coverage:g29:1": ("", "", "170976", "", "", "", "", "", "", "Step 5 gap: an outside_ipeds row for LGBTQ status.", None),
 "coverage:g30:1": ("schools", "ADM.ADMCON12", "166027", "", "each", "one", "", "legacy", "",
                    "Corrected (verify resolved): IPEDS records whether legacy status is considered in admission (ADM.ADMCON12, fall 2022 on; 3 = not considered, 5 = considered); there is no count of legacies.", "answer|decline"),
}


def main():
    draft = list(csv.DictReader(open(ROOT / "docs" / "evaluation" / "new_questions_draft.csv", encoding="utf-8")))
    assert len(draft) == 73 and {d["id"] for d in draft} == set(ROWS), "draft and checked rows differ"
    table = evaluation.rows()
    cols = list(table[0])
    table = [r for r in table if r["source"] not in ("finance", "coverage")]
    for d in draft:
        op, ms, ss, gs, sshown, yshown, years, show, never, check, expect = ROWS[d["id"]]
        note = d["expectation_note"] + (f" | {check}" if check else "")
        table.append({c: "" for c in cols} | dict(id=d["id"], source=d["set"], conversation=d["conversation"], turn=d["turn"],
                     question=d["question"], repeat="no", held_out="no", status="approved", category=d["domain"],
                     expect=evaluation.kind_style(expect or d["expect"]), operation=op, measures=ms, schools=ss, groups=gs,
                     schools_shown=sshown, years_shown=yshown, years=years, must_show=show, must_not=never, note=note))
    with open(evaluation.FILE, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(table)
    print(f"{len(draft)} rows added; {sum('Corrected' in v[9] for v in ROWS.values())} corrected")


if __name__ == "__main__":
    main()
