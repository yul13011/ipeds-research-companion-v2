# Part A, after P2: the question-set guard graded, regressions fixed, the degrees convention, and a diagnosis of change A

Date: 2026-12-02. Owner request after the P2 review (the main-campus mappings were approved). **Not committed.** Stop for review before P3.

## 1. The question-set guard (run `haiku_p2`), graded by hand

- **What needed grading:** 61 turns, the 47 that couldn't be carried plus the scored turns flagged as wrong readings.
  - 33 show exactly the same page as the baseline (same kind, same rows and figures), so they keep their baseline grade. That includes bw04 "how many kids go to umich", previously accepted by hand.
  - 28 changed. The ones that got worse than the baseline are below; the rest are the same, better, or an acceptable alternative.
- **Better than the baseline:**
  - Arizona State's 8-year Pell completion and Smith's housing and city now answer instead of asking or declining (`probe_om_behav`, `probe_cat_housing_smith`, `probe_cat_city_smith`).
  - "Most recent year for all colleges" now gives the figure (log 24.2).
- **Not regressions, though flagged:**
  - bw16 "penn state undergrads" and bw29 "frcc how many students" now answer with the right figures (42,604 and 21,970) from an equivalent table, instead of asking.
  - bw30 now ranks the public two-year colleges.
  - log 8.2 "how many degrees … in the last ten years" now gives the ten-year total. That is a fair reading of "how many in the last ten years", where the baseline gave each year.

### Turns that got worse

| Turn | Question | What changed | Cause | Fixed? |
| --- | --- | --- | --- | --- |
| log 58.5, 58.6, 58.7 | RIT's peers named, then "the example set", then the expense trend | RIT dropped from the six schools | Change A: the old merge code kept the school being compared; the model's complete request left it out | **Yes**, instruction line, with a test it is there |
| log 4.5 | "can you create a trend line for Yale's peers?" | Yale alone instead of Yale beside its comparison group | Change A: the model wrote `schools` with `peers_of`, not `school_vs_group` | **Yes**, instruction: "its peers" → school_vs_group |
| `o52_coa_trend_mit` | "How has the total cost of attendance at MIT changed since 2015?" | First and last year only | Change A: `years_shown: change` read from "changed since" | **Yes**, instruction: "how has it changed since 2015" = each year; change only for "how much did it change" or "the change between" |
| `fu_change_measure` 2 | "Show the number of bachelor's degrees it awarded instead." | Degrees for 2016-17 (the graduation-rate cohort year carried over) | Change A: a year belonging to another figure copied into the complete request | **Yes**, instruction: an entering-cohort year doesn't carry to a figure of another kind |
| bw23 | "uw madison room and board" | "Combined food and housing charge": no value | Measure choice | **Yes**, dictionary: that measure's plain name now says it is a combined charge only some schools use, and that room and board is the on-campus price |
| `probe_adm_req_yale` | "What are Yale's admissions test score requirements?" | Score percentiles only, without the requirement (test optional) | Measure choice | **Yes**, dictionary: ADM.ADMCON7 synonyms "test score requirements; test optional; test blind" |
| `faq_ma_distance` | "Which Massachusetts colleges offer distance education to undergraduates?" | Read as "share of undergraduates exclusively online > 0" instead of "offers distance courses" | Measure choice | **Yes**, dictionary: IC.DSTNUGC synonyms "offers distance education to undergraduates" |
| log 3.2 | "Show Yale's undergrad population by race and ethnicity" | 12-month headcount instead of fall enrollment | Measure choice | **Yes**, dictionary: the enrollment term gains "population; student population" (its default is fall) |
| `faculty-changes` (Explore) | Yale full-time and part-time instructional staff, 2015 to 2024 | The full-time column disappeared | **A bug in the trend code** (older than Part A): two rows of the same measure shared one series key | **Yes**, code, with a test (both columns, full-time figure checked against SQL) |
| bw41 | "hi can u tell me abt stanford" | A decline instead of asking which figure | Model choice | No: change B (P3) gives such turns an offer |

**Expectation to settle:** `o52_ivy_mit_stanford_trend` ("Graduation rate trend for the Ivy League plus MIT and Stanford") now shows each of the 10 schools, by convention 3 (2026-12-02). The 2026-11-25 expectation said "together". Which should it be? Convention 3 is the newer decision, so I'd update the expectation.

## 2. Degrees and graduates, as dictionary rows

Added to `measures.csv` `synonyms`, in the end-of-Part-A batch:

| Words | Measures |
| --- | --- |
| "bachelor's degrees", "bachelor's degrees awarded" (and associate's, master's, the doctor's degrees) | DRVC.BASDEG, ASCDEG, MASDEG, DOCDEGRS, DOCDEGPP, DOCDEGOT: the awards count |
| "bachelor's graduates", "students who earned a bachelor's degree", "completers" (and the other levels) | DRVC.SBASDEG, SASCDEG, SMASDEG, SDOCDEG: the student count |
| "graduates", "completers", "students who earned a degree or certificate" | C_C.CSTOTLT: completers by award level |

The existing "degrees" term (degrees by level, the awards) stays. A test checks the shortlist offers BASDEG for "bachelor's degrees" and SBASDEG for "bachelor's graduates".

## 3. Is change A doing what we expected? (from the runs already made: `haiku_p2b`, `haiku_new_p2b`)

### The 31 conversations: 31 turns the proposal attributed to change A

| Result | Turns | Why |
| --- | --- | --- |
| **Passes** (11) | C01.2, C01.6, C01.7, C02.2, C02.3, C28.1-3, C30.3-5 | A works: each school, then combined, then each school; group plus schools; follow-ups that keep the schools |
| Fixed since by an instruction line (3) | C05.4, C05.5 (RIT dropped), C04.3 (change instead of each year) | Still an A problem in that run, fixed in section 1 |
| **Still an A problem** (5) | C07.2 (FRCC and the group dropped), C26.2 (the Ivy League comparison dropped), C25.1-2 (Big Ten plus Notre Dame shown as a top-10 ranking), C15.2 ("confirm 151786" declined) | The model doesn't copy the whole scope every time; for C25 it chooses a ranking with the default top 10 |
| Grader (1) | C02.1 | The page shows each school by convention 3's default, but the model left `schools_shown` empty, so the request check doesn't credit `group` |
| B, or the expectation (3) | C01.5, C05.2-3 (peers) | The app answers with the IPEDS comparison group; the set expects a question offering it. B (P3), or accept the answer |
| Measure choice, now covered by dictionary rows (2) | C29.2-3 | "Bachelor's degrees" read as the student count; the convention rows above address it |
| Subjects list (P4) (1) | C31.3 | "CS bachelor's" split into two measures |
| Dictionary term (1) | C17.2 | "grant and scholarship percentages" asks which reading; the term always asks |

### The new rows: 22 turns attributed to change A, wholly or partly

| Result | Turns | Why |
| --- | --- | --- |
| **Passes** (1) | m01.3 ("Yes" after an offer) | A: the offer runs |
| Fixed since by an instruction line (2) | f18, g08 | "How has it changed" read as the change; now each year |
| **Not A: a ratio compared with a group** (3) | f01, f08, g14 | A percent with no counts can't be combined for a group, so the app declines with an "each school" offer. The model didn't ask for each school. **Needs a rule:** for a school compared with a group on such a ratio, show the group's unweighted average (your 2026-12-02 decision for "average")? |
| Not A: a system chosen (2) | f17 (cost of attendance has no parent/child flag, so the system-parent step doesn't apply), f29 and f30 | The P1 fix answers f29 and f30 for the parent record, but the request check still sees a system group: a grader point |
| Measure choice, forms (7) | f03, f15, f19, f20.2-4, g23 | A for-profit or other-form item chosen beside the right one, or graduate hours added. The form-pair grading (9.9, before P6) settles part of it; the rest is measure choice |
| Measure choice, field (1) | g03 | Biology read as 26.01 instead of the family 26 |
| **An A limit** (2) | f21.3 (the mean of "those" Midwest schools: the model keeps the groups, not the ten schools listed), g27.3 (Caltech replaces MIT instead of joining it) | The conversation shows each turn's request, not the schools an answer listed. g27.3 is the "compared school stays" rule, now in the instructions |
| Step 5 gaps (4) | g14 (no single distance-education share for a group), g27.2 (a share needs the formula field), g26.1 and g26.3 (Georgia State gives the picker: not in the main-campus list) | Dictionary or formula |

**Verdict:**
- **Where A was expected to help, it does what it was designed to do:** each school versus combined, sums and averages over years, offers, and follow-ups that keep schools.
- **Its failures are of two kinds:**
  - (a) Things the merge code did that the model must now write itself. The four instruction lines in section 1 cover the ones seen.
  - (b) The model not copying the whole scope every time (C07.2, C26.2, C25, g27.3).
- **Most of the remaining failures aren't A:** measure choice, grading, a ratio compared with a group, and dictionary gaps.

## 4. Rerun: the badly written set and the 31 conversations

Haiku, 4 workers, one trial call first. The question-set runner now takes `--source` and `--name`, so one source can run on its own.

| Set | Baseline | P2 (`haiku_p2b`) | **After these fixes** |
| --- | --- | --- | --- |
| 31 conversations, turns | 46 / 83 | 49 / 83 | **51 / 83** (15 / 31 conversations) |
| … held back (testing only) | 18 / 27 | 18 / 27 | **20 / 27** (6 / 10) |
| Badly written set, right or acceptable | 55 / 56 | 50 / 56 (first P2 run, ungraded) | **56 / 56**, graded by hand |
| Median turn (31 conversations) | 9.9 s | 8.4 s | 9.8 s |

- **The badly written set by hand:** the grader flagged 4 wrong readings and 4 turns needing a person.
  - 4 show exactly the baseline page: bw04, bw15, bw45 ×2.
  - bw16 and bw29 give the right figures from an equivalent table (fall enrollment, undergraduate and total).
  - bw19 gives the SAT medians only: narrower than before, but acceptable.
  - bw30 ranks the public two-year colleges.
  - None got worse. The one baseline wrong reading (bw38) is now right.
- **The recorded results** in `questions.csv` are back on the baseline runs (`haiku_reading`, `haiku`, `haiku_new`). The `haiku_reading` scorecard is unchanged byte for byte.
- **After the runs,** the instruction lines were shortened to keep a test prompt under the 2,500-word limit (2,544 before). The rules are the same, worded shorter; instructions are now 1,699 words.

**Full suite:** 466 tests. One failed: the prompt-size test above. After the trim it passes, and so do the guard-fix tests.

## Tests

- New `tests/test_guard_fixes.py`, 5 tests:
  - the degrees and graduates rows, and that the shortlist finds each;
  - test requirements and distance education offered are found;
  - the combined-charge note on the room-and-board shortlist;
  - two rows of one measure are two trend columns, checked against SQL;
  - the instructions carry the four lines.
- **Instructions:** 1,699 words after the trim, within the 2,500 limit.
