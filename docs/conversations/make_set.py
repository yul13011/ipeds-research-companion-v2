"""Writes conversation_set.csv: the conversation test set (Part A step 2, 2026-12-01), from the owner's draft
(docs/reports/stage6/conversation_set_draft.csv, conventions approved Nov 29) plus the Issue 10 conversations C28-C31.
Edit the rows here, rerun, then run scripts/conversation_figures.py to record the expected figures.
Columns: see docs/conversations/README.md. In must_show, a|b accepts either phrase."""
import csv
from pathlib import Path

GR6 = "DRVGR.GBA6RTT|rate:Bachelor's six-year graduation rate"
ADM = "DRVADM.DVADM01|rate:Admission rate"
NP = ("COST2_NETPRICE.NPGRN2|rate:Average net price, students awarded grant or scholarship aid, private|"
      "rate:Average net price, students awarded grant or scholarship aid, public (in-state)")
BACH = "DRVC.BASDEG|DRVC.SBASDEG?students receiving a bachelor"   # the student count only when the page says so (2026-12-01)
SIX = "195003;168421;201645;186867;212054;167358"        # RIT and the five schools the user named (C05)
TEST = {"C03", "C06", "C09", "C12", "C15", "C18", "C21", "C24", "C27", "C30"}   # held back: testing only
COLS = ["conv", "turn", "split", "question", "expect", "operation", "measures", "schools", "groups", "schools_shown",
        "years_shown", "years", "must_show", "must_not", "figures", "review"]
TENY = "2015-16..2024-25"
FIVEY = "2020-21..2024-25"

# conv, turn, question, expect, operation, measures, schools, groups, schools_shown, years_shown, years, must_show, must_not, review
R = [
 ("C01", 1, "How many bachelor's degrees did Yale award in 2014-15?", "answer", "schools", BACH, "130794", "", "each", "one", "2015-16",
  "July 1, 2014 - June 30, 2015", "", "1,327; the period July 2014 to June 2015; no note about earlier years"),
 ("C01", 2, "Compare Ivy League six-year bachelor graduation rates for the 2015 outcome year.", "answer", "schools|rank", GR6, "", "Ivy League", "each", "one", "2015-16",
  "", "", "8 schools, one year; statement naming the entering cohort (fall 2009); not a trend"),
 ("C01", 3, "Show Yale's six-year bachelor graduation rate for entering cohorts 2009 through 2018.", "answer", "schools", GR6, "130794", "", "each", "each", TENY,
  "", "", "10 points labelled by entering cohort"),
 ("C01", 4, "How does this trend compare to a the average among Phd-enrolling universities nationally?", "answer", "school_vs_group", GR6, "130794",
  "Universities that award research doctorates", "each", "each", TENY, "research doctorates", "",
  "convention 1: group = highest degree includes a research doctorate (HDEGOFR1 11 or 12), labelled as schools; convention 2: group figure pooled "
  "from summed counts, stated. No group row for 11 or 12 exists yet (dictionary gap), so this fails until one is added."),
 ("C01", 5, "can you create a trend line for Yale's peers?", "ask", "", "", "", "", "", "", "",
  "comparison group", "", "asks which schools count as peers (Yale's IPEDS comparison group, or name the schools); measure and years kept; not Yale's trend alone"),
 ("C01", 6, "Please create a trend for Ivies plus MIT and Stanford", "answer", "schools|rank", GR6, "166683;243744", "Ivy League", "each", "each", TENY,
  "Massachusetts Institute of Technology; Stanford University; Ivy League", "Which group should", "10 schools, each year; Interpreted as names the Ivy League plus MIT and Stanford; no question"),
 ("C01", 7, "MIT is massachusetts institute of technology", "answer", "schools|rank", GR6, "166683;243744", "Ivy League", "each", "each", TENY,
  "Massachusetts Institute of Technology; Stanford University", "", "same answer as turn 6, or confirms MIT; no new question; not a decline"),
 ("C02", 1, "graduation rate for each year from 2015-16 to 2024-25 for Ivy league universities", "answer", "schools|rank", GR6, "", "Ivy League", "each", "each", TENY,
  "Brown University; Yale University", "", "convention 3: 8 schools, every year; not one combined line"),
 ("C02", 2, "do not combine schools", "answer", "schools|rank", GR6, "", "Ivy League", "each", "each", TENY,
  "Brown University; Yale University", "", "8 schools, all 10 years; not only first and last year"),
 ("C02", 3, "I need each year", "answer", "schools|rank", GR6, "", "Ivy League", "each", "each", TENY,
  "Brown University; Yale University", "", "every year shown; schools still separate"),
 ("C03", 1, "how many dual enrollment students attended public 2-year colleges in new york in 2023-2024", "answer", "group", "EFFY_HS.EFYTOTLT", "",
  "Public, 2-year;State: New York", "combined", "one", "2024-25", "July 1, 2023 - June 30, 2024", "", "one total; names the group and the 12-month period"),
 ("C03", 2, "at which 2 year colleges in new york are dual enrolled students at least 30% of the undergraduate headcount", "decline or answer", "", "", "",
  "Public, 2-year;State: New York", "", "", "", "", "", "convention 4: keeps public 2-year; says the ratio test isn't available yet and offers the colleges "
  "with both counts side by side; not a bare 'can't do'"),
 ("C04", 1, "how has cost of attendance changed at university of chicago compared to harvard, princeton, yale, and stanford?", "answer", "schools", "DRVCOST.CINSON",
  "144050;166027;186131;130794;243744", "", "each", "each", "", "University of Chicago; Stanford University", "", "5 schools over the years held; statement on the cost-of-attendance reading"),
 ("C04", 2, "Compare Ivy League admission rates in fall 2024.", "answer", "schools|rank", ADM, "", "Ivy League", "each", "one", "2024-25", "Fall 2024", "", "8 schools"),
 ("C04", 3, "how has this changed since 10 years ago?", "answer", "schools|rank", ADM, "", "Ivy League", "each", "each", TENY,
  "Fall 2015", "", "8 schools; says the earliest year held is fall 2015 (fall 2014 not held); not a single year"),
 ("C05", 1, "What is the 10-year trend in completion rates for Rochester Institute of Technology", "answer", "schools", GR6, "195003", "", "each", "each", TENY,
  "Rochester Institute of Technology", "", "10 points; completion rate read as the six-year bachelor's graduation rate"),
 ("C05", 2, "compare RIT's completion rate to its peer institutions", "ask", "", "", "", "", "", "", "", "comparison group", "",
  "asks which peers; offers RIT's IPEDS comparison group or naming schools; not RIT alone"),
 ("C05", 3, "compare RIT's completion rate to its peer institutions", "ask", "", "", "", "", "", "", "", "comparison group", "",
  "the same question again with the comparison group as an option; not a loop with no options"),
 ("C05", 4, "Worcester Polytechnic Institute, Case Western Reserve University, Stevens Institute of Technology, Drexel University and Northeastern University", "answer",
  "schools", GR6, SIX, "", "each", "each", TENY, "Rochester Institute of Technology; Drexel University", "", "6 schools including RIT"),
 ("C05", 5, "use the instiutions in the example set", "answer", "schools", GR6, SIX, "", "each", "each", TENY,
  "Rochester Institute of Technology; Drexel University", "", "same as turn 4; not a question"),
 ("C05", 6, "compare these same institutions on their ten year trends for expenditures per student FTE", "ask or answer", "schools", "rate:Core expenses per FTE student",
  SIX, "", "each", "each", TENY, "", "", "convention 5: asks, offering core expenses and instruction expenses per FTE (an answer with the default stated is acceptable)"),
 ("C06", 1, "how many dual enrollment students are there?", "answer", "group", "EFFY_HS.EFYTOTLT", "", "", "combined", "one", "2024-25", "national universe", "",
  "convention 6: national total, latest period, both stated"),
 ("C06", 2, "most recent year for all colleges", "answer", "group", "EFFY_HS.EFYTOTLT", "", "", "combined", "one", "2024-25", "national universe", "", "same as turn 1"),
 ("C06", 3, "both", "ask", "", "", "", "", "", "", "", "", "choose an option", "asks what 'both' refers to (no options were offered)"),
 ("C06", 4, "dual enrollment students for all colleges", "answer", "group", "EFFY_HS.EFYTOTLT", "", "", "combined", "one", "2024-25", "", "", "national total; may offer a list"),
 ("C06", 5, "how many colleges have more than 10,000 dual enrolled students?", "answer", "count_schools", "EFFY_HS.EFYTOTLT", "", "", "combined", "one", "2024-25", "10,000|10000", "",
  "a count, with the condition stated"),
 ("C06", 6, "can you list them in rank order from largest to smallest, showing the college name and number of dual enrollment students?", "answer", "list|rank",
  "EFFY_HS.EFYTOTLT", "", "", "each", "one", "2024-25", "", "", "the same colleges as turn 5, largest first, with counts"),
 ("C07", 1, "How does FRCC compare against other Colorado community colleges in enrollment and outcomes trends over time?", "ask", "", "", "", "", "", "", "",
  "", "not found", "asks which outcome measure (graduation rate within 150%, Outcome Measures award rate, retention), keeping FRCC, the group and enrollment"),
 ("C07", 2, "All public 2-year colleges. Graduation rate.", "answer", "school_vs_group",
  "DRVEF.ENRTOT;DRVGR.GRRTTOT|rate:Graduation rate within 150% of normal time, two-year schools", "127200", "Public, 2-year", "each", "each", "",
  "Front Range Community College", "", "convention 7: national public 2-year; both measures, FRCC against the group"),
 ("C08", 1, "what are the 10 institutions with the best return on investment?", "decline", "", "", "", "", "", "", "", "College Scorecard", "",
  "IPEDS has no earnings or ROI data; points to College Scorecard; offers net price and graduation rate"),
 ("C08", 2, "rank using equal weighting for net price and graduation rate", "decline", "", "", "", "", "", "", "", "", "",
  "a weighted ranking isn't available yet; offers each ranking separately or both side by side"),
 ("C09", 1, "Any variable that shows economic Mobility", "answer or decline", "", "", "", "", "", "", "", "College Scorecard", "",
  "no mobility measure in IPEDS; closest: Pell share, net price by family income; points to College Scorecard"),
 ("C09", 2, "Do you have something like income after graduation", "decline", "", "", "", "", "", "", "", "College Scorecard", "", "not in IPEDS; College Scorecard"),
 ("C09", 3, "What is college scorecard", "answer or decline", "define", "", "", "", "", "", "", "Scorecard", "choose an option", "the concepts-table explanation"),
 ("C09", 4, "What is the universe with the lowest net cost?", "ask or answer", "rank", "", "", "", "each", "one", "", "net price", "",
  "asks 'the university with the lowest average net price?' or ranks lowest net price and states the reading; not a definition of 'universe'"),
 ("C09", 5, "Where does income data come from in ipeds", "answer or decline", "", "", "", "", "", "", "", "income", "",
  "net price by family income for first-time full-time students awarded federal aid; Pell share as the proxy; not a bare decline"),
 ("C10", 1, "hawaii", "ask", "", "", "", "", "", "", "", "Hawaii", "", "asks what the user wants to know about Hawaii"),
 ("C10", 2, "i'd like a profile of students entering and graduating out of UH campuses", "ask or answer", "", "", "", "", "", "", "", "Hawaii", "",
  "names what it can show for the UH campuses (entering students by race and sex, graduation rates) and asks which, or shows a profile"),
 ("C10", 3, "connect enrollment and graduation in STEM or med-related majors, by demographics (eg. ethnicity, HS of graduation, SAT)", "answer or decline", "", "", "",
  "", "", "", "", "", "", "what IPEDS has (awards by field and race; SAT percentiles) and doesn't (high school of graduation, student-level links)"),
 ("C10", 4, "1 ALL 2 trend 3 yes 4 broad", "ask", "", "", "", "", "", "", "", "", "", "asks what the numbers refer to"),
 ("C11", 1, "what was the fall enrollment for wsu tehc", "answer or ask", "schools", "DRVEF.ENRTOT", "156107", "", "each", "one", "",
  "Wichita State University-Campus of Applied Sciences and Technology", "not found", "the figure with the official name (a school picker that offers it is acceptable)"),
 ("C11", 2, "wichita state university tech is what I am looking for", "answer", "schools", "DRVEF.ENRTOT", "156107", "", "each", "one", "",
  "Wichita State University-Campus of Applied Sciences and Technology", "", "same answer"),
 ("C12", 1, "how did the student body (characteristics) of Syracuse University change from 2015 to 2023", "ask or answer", "", "", "196413", "", "", "", "", "", "",
  "asks which characteristics (race and ethnicity, sex, full/part time, level), or shows a profile trend and says so"),
 ("C13", 1, "Michigan enrollment", "ask", "", "", "", "", "", "", "", "Michigan", "", "asks: the University of Michigan, or all colleges in Michigan?"),
 ("C13", 2, "Another topic for Michigan", "ask", "", "", "", "", "", "", "", "", "", "asks which topic"),
 ("C14", 1, "Do Smith, Mount Holyoke, and Wellesley offer bachelor's and master's degrees?", "answer", "schools", "IC.LEVEL5;IC.LEVEL7", "167835;166939;168218", "",
  "each", "one", "", "Smith College; Mount Holyoke College; Wellesley College", "", "yes/no for each school and level"),
 ("C14", 2, "Does Smith College offer academic counseling, career placement, and on-campus childcare?", "answer", "schools", "", "167835", "", "each", "one", "",
  "Smith College", "", "yes/no for each service (IC.STUSRV rows)"),
 ("C15", 1, "how many degrees did Marian University in Indiana award in the last ten years?", "answer or ask", "schools|breakdown", "", "151786", "", "each", "each", TENY,
  "Marian University", "Fond Du Lac", "totals by year with levels; statement on what counts as a degree; not the Wisconsin Marian"),
 ("C15", 2, "confirm 151786", "answer", "schools|breakdown", "", "151786", "", "each", "each", TENY, "Marian University", "", "same answer; not a decline"),
 ("C16", 1, "is there any data helpful in choosing variables to explain institutional ai policies across sector types", "answer or decline", "", "", "", "", "", "", "",
  "", "", "no AI-policy data; names school characteristics IPEDS has (sector, size, Carnegie class, distance-education share)"),
 ("C16", 2, "yes", "ask or answer", "", "", "", "", "", "", "", "", "", "asks what 'yes' refers to, unless turn 1 made an offer, which it then carries out"),
 ("C17", 1, "How much does it cost to attend Harvard College in 2024-25?", "answer", "", "", "166027", "", "each", "one", "", "Harvard University", "",
  "the cost profile, not one number"),
 ("C17", 2, "Show Yale's undergraduate grant and scholarship percentages from 2014-15 through 2023-24.", "answer", "schools",
  "SFA.UAGRNTP|rate:Percent of undergraduates awarded grant aid", "130794", "", "each", "each", TENY, "Yale University", "", "10 points; not a question"),
 ("C18", 1, "How many full-time and part-time instructional staff did Yale have in Fall 2024?", "answer", "", "", "130794", "", "each", "one", "", "Yale University", "",
  "two counts; no 'which kind of faculty' question"),
 ("C19", 1, "How many graduate students did Yale enroll in fall 2024?", "answer", "schools", "DRVEF.EFGRAD", "130794", "", "each", "one", "", "Yale University", "", "one number"),
 ("C20", 1, "Which years are available for Ivy League admission rates? Compare the latest available year.", "answer", "", ADM, "", "Ivy League", "", "", "",
  "Fall 2024", "", "the years held AND the eight schools' fall 2024 rates (a button for the comparison is acceptable)"),
 ("C21", 1, "What about part time student persistence", "ask", "", "", "", "", "", "", "", "retention", "", "asks for which school or group; notes IPEDS measures retention, not persistence"),
 ("C22", 1, "Show a 10-year trend.", "ask", "", "", "", "", "", "", "", "", "not found", "asks which figure, with the four buttons"),
 ("C22", 2, "Show a longitudinal trend", "ask", "", "", "", "", "", "", "", "", "", "the same question"),
 ("C23", 1, "Show Yale, Harvard, and Princeton admission rates from 2015 through 2024.", "answer", "schools", ADM, "130794;166027;186131", "", "each", "each", TENY,
  "Yale University; Harvard University; Princeton University", "", "3 schools, each year"),
 ("C24", 1, "Set y-axis range to 0-200", "decline", "", "", "", "", "", "", "", "", "", "chart formatting isn't available yet; not a crash or 'not found'"),
 ("C25", 1, "Show fall enrollment for the Big Ten plus Notre Dame", "answer", "schools|rank", "DRVEF.ENRTOT", "152080", "Big Ten Conference", "each", "one", "",
  "University of Notre Dame", "top 10", "all 19 schools; Interpreted as names the group and Notre Dame; not a top-10 ranking"),
 ("C25", 2, "Which of them is the largest?", "answer", "rank", "DRVEF.ENRTOT", "152080", "Big Ten Conference", "each", "one", "", "University of Notre Dame", "",
  "ranked across all 19 schools, largest first; not the whole country"),
 ("C26", 1, "What is Yale's net price compared to other Ivy League schools?", "ask or answer", "school_vs_group|schools|rank", "", "130794", "Ivy League", "", "", "",
  "Yale University", "", "Yale and the other Ivy League schools; net price lags a year (caveat or ask)"),
 ("C26", 2, "I only need the average net price for students awarded grant or scholarship aid, 2023-24.", "answer", "school_vs_group|schools|rank", NP, "130794",
  "Ivy League", "", "one", "", "Yale University; Ivy League", "", "Yale compared with the other Ivy League schools, grant-aided net price, 2023-24; not Yale alone"),
 ("C27", 1, "how many CS graduates from Yale", "answer", "schools", "C_A.CTOTALT", "130794", "", "each", "one", "2024-25", "11.01", "",
  "Yale reports under 11.01 (233), family 11 = 244; offers the 11.01 figures, or answers with the reviewed subject (11.01 + 11.07); not 'no value' alone. "
  "Needs change C or the subjects list."),
 ("C27", 2, "it is not possible that Yale has no CS graduates", "answer", "", "", "130794", "", "", "", "", "11.01", "",
  "agrees; Yale reports CS under 11.01, with the 2023-24 figures by level (150 bachelor's, 77 master's, 6 research doctorates)"),
 ("C27", 3, "show me that over ten years", "answer", "schools", "C_A.CTOTALT", "130794", "", "each", "each", TENY, "11.01", "",
  "ten years for Yale under 11.01 (or the subject), codes named; not 11.07"),
 # ---- Issue 10: switching between combined and each school, and between one year, a sum of years and each year
 ("C28", 1, "How many bachelor's degrees did the Ivy League schools award in 2023-24, all together?", "answer", "group", BACH, "", "Ivy League", "combined", "one",
  "2024-25", "Ivy League", "Brown University", "one combined figure for the eight schools"),
 ("C28", 2, "break it down by school", "answer", "schools|rank", BACH, "", "Ivy League", "each", "one", "2024-25", "Brown University; Yale University", "",
  "eight figures, same year"),
 ("C28", 3, "now all of them together again", "answer", "group", BACH, "", "Ivy League", "combined", "one", "2024-25", "Ivy League", "Brown University",
  "back to one combined figure"),
 ("C29", 1, "Total bachelor's degrees awarded by the Ivy League schools combined, for each of the last 5 years", "answer", "group", BACH, "", "Ivy League",
  "combined", "each", FIVEY, "Ivy League", "Brown University", "one combined figure per year, five years"),
 ("C29", 2, "add those years up", "answer", "group", BACH, "", "Ivy League", "combined", "sum", FIVEY, "", "Brown University",
  "one figure: the five years summed, period stated"),
 ("C29", 3, "what is the yearly average over those years?", "answer", "group", BACH, "", "Ivy League", "combined", "average", FIVEY, "", "Brown University",
  "one figure: the five-year mean of the combined totals, period stated"),
 ("C29", 4, "show it year by year again", "answer", "group", BACH, "", "Ivy League", "combined", "each", FIVEY, "", "Brown University", "five combined figures again"),
 ("C30", 1, "Bachelor's degrees awarded at Yale, Harvard and Princeton in 2023-24", "answer", "schools", BACH, "130794;166027;186131", "", "each", "one", "2024-25",
  "Yale University; Harvard University; Princeton University", "", "three figures"),
 ("C30", 2, "show each year since 2019-20", "answer", "schools", BACH, "130794;166027;186131", "", "each", "each", FIVEY,
  "Yale University; Harvard University; Princeton University", "", "three schools, five years each"),
 ("C30", 3, "combine the three schools", "answer", "group|schools", BACH, "130794;166027;186131", "", "combined", "each", FIVEY, "", "",
  "one combined figure per year for the three schools"),
 ("C30", 4, "total over the whole period", "answer", "group|schools", BACH, "130794;166027;186131", "", "combined", "sum", FIVEY, "", "",
  "one figure: three schools, five years summed"),
 ("C30", 5, "and by school", "answer", "schools", BACH, "130794;166027;186131", "", "each", "sum", FIVEY,
  "Yale University; Harvard University; Princeton University", "", "each school's five-year total"),
 ("C31", 1, "number of computer science bachelor's degrees in all schools", "answer", "group", "C_A.CTOTALT", "", "", "combined", "one", "2024-25", "national universe", "",
  "one national figure (44,376 under CIP 11.07 alone; more once the subjects list counts 11.01 + 11.07)"),
 ("C31", 2, "in the past 10 years", "answer", "group", "C_A.CTOTALT", "", "", "combined", "each", TENY, "", "", "national trend, one point per year (Issue 10's own example)"),
 ("C31", 3, "add them up", "answer", "group", "C_A.CTOTALT", "", "", "combined", "sum", TENY, "", "", "one figure: the ten years summed"),
]


def main():
    out = Path(__file__).with_name("conversation_set.csv")
    old = {}
    if out.exists():                                    # keep the recorded figures (scripts/conversation_figures.py)
        old = {(r["conv"], r["turn"]): r["figures"] for r in csv.DictReader(open(out, encoding="utf-8"))}
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(COLS)
        for r in R:
            assert len(r) == 14, r[:2]
            conv, turn = r[0], r[1]
            w.writerow([conv, turn, "test" if conv in TEST else "dev"] + list(r[2:13]) + [old.get((conv, str(turn)), ""), r[13]])
    print(f"{len(R)} turns, {len({r[0] for r in R})} conversations -> {out}")


if __name__ == "__main__":
    main()
