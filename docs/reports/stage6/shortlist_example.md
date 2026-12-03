# How the app reads a question: the shortlist and the request form (2026-12-01)

Read-only example for a document explaining the app. Two questions, each run once on the local database (the same as dataset revision 5713b16, now live) with one live model call. Nothing in the code, dictionary or data was changed.

The flow, as numbered in `docs/V2_PLAN.md` section 4: 1. the question arrives; 2. find candidates (code: the shortlist); 3. interpret (one AI call: the model fills in the request form, using only tags from the shortlist); 4. check and apply the rules (code); 5. get the numbers; 6. show the answer; 7. write a summary.

## In short

- **"CS":** the only field-of-study row on the shortlist is 11.07 Computer Science (R1, first of 29 rows), found through its synonyms "computer science; CS". 11.01 and family 11 are absent, so the model can only pick 11.07.
- **"computer science":** 11.07 is again first (R1). 11.01 is on the list, but last (R26 of 26), found by the words of its label; family 11 is absent. The model picks 11.07.
- **Both give "no value" for every year.** Yale reports its computer science degrees under 11.01 (222 bachelor's, master's and doctoral awards in 11.0101 in 2023-24), never under 11.07. The model filled in the form correctly for what it was shown; the shortlist steered it to a code Yale doesn't use.

## 1. "how many CS degrees does Yale award in the past 10 years"

### Step 2: the shortlist, exactly as the model sees it

The model gets two texts: the fixed instructions (1,713 words, the same for every question, not shown here) and the text below (2,634 words), built by `interpret.render` from the shortlist. This is the whole text, in the order sent. The model sees only the tags (M1, R1, ...); the code keeps the list of what each tag stands for.

```text
SHORTLIST
Measures (tag | name | period | unit):
  M1 | First-time degree/certificate-seeking undergraduate students who graduated from high school in the past 12 months | Fall 2024 | count | categories by EFCSTATE (default: All first-time degree/certificate seeking undergraduates, total): R24 | breakdowns: B14
  M2 | Transfer-in degree/certificate-seeking undergraduate 12-month unduplicated headcount | July 1, 2023 - June 30, 2024 | count | breakdowns through the detailed table, held at All students, Undergraduate, Other degree/certificate-seeking, Transfer-ins: B9, B11
  M3 | Years of college-level work required | Academic year 2024-25 | coded
  M4 | Full-time transfer-in degree/certificate-seeking undergraduate 12-month unduplicated headcount | July 1, 2023 - June 30, 2024 | count | breakdowns through the detailed table, held at Full-time students, Undergraduate, Other degree/certificate-seeking, Transfer-ins: B9, B11
  M5 | Part-time transfer-in degree/certificate-seeking undergraduate 12-month unduplicated headcount | July 1, 2023 - June 30, 2024 | count | breakdowns through the detailed table, held at Part-time students, Undergraduate, Other degree/certificate-seeking, Transfer-ins: B9, B11
  M6 | Completions (derived): Associate's degree | July 1, 2023 - June 30, 2024 | count | breakdowns through the detailed table, held at Associate's degree; Grand total; First major: B4, B2, B3, B5, B7
  M7 | Completions (derived): Bachelor's degree | July 1, 2023 - June 30, 2024 | count | breakdowns through the detailed table, held at Bachelor's degree; Grand total; First major: B4, B2, B3, B5, B7
  M8 | Completions (derived): Master's degree | July 1, 2023 - June 30, 2024 | count | breakdowns through the detailed table, held at Master's degree; Grand total; First major: B4, B2, B3, B5, B7
  M9 | Instructional staff on 10-month contract-total | Academic year 2024-25 | count | categories by ARANK (default: All instructional staff total): none shortlisted | breakdowns: B15 | also by subgroup, not listed (search for one if asked): women, men
  M10 | Awards and degrees conferred | July 1, 2023 - June 30, 2024 | count | categories by AWLEVEL (default: Degrees/certificates total): R9, R10, R11, R12, R16 | categories by MAJORNUM (default: First major): none shortlisted | categories by CIPCODE (default: Grand total): R1 | breakdowns: B4, B2, B3, B5, B7
  M11 | Change in net position during the year | Fiscal year 2024 | dollars
  M12 | Students receiving awards or degrees, by award level | July 1, 2023 - June 30, 2024 | count | categories by AWLEVELC (default: overall total): R13, R14, R15, R17 | breakdowns: B6, B8
  M13 | First-time degree/certificate-seeking undergraduate 12-month unduplicated headcount | July 1, 2023 - June 30, 2024 | count | breakdowns through the detailed table, held at All students, Undergraduate, Degree/certificate-seeking, First-time: B9, B11
  M14 | Percent full-time first-time receiving an award - 8 years | Status of student as of August 31, 2024 | percent
  M15 | Percent part-time first-time receiving an award - 8 years | Status of student as of August 31, 2024 | percent
  M16 | Staff headcount, all employees | Fall 2024 | count | categories by EAPCAT (default: All staff): R18, R19, R20, R21, R22 | breakdowns: B18
  M17 | Staff headcount, full-time employees | Fall 2024 | count | categories by EAPCAT (default: All staff): R18, R19, R20, R21, R22 | breakdowns: B18
  M18 | Staff headcount, part-time employees | Fall 2024 | count | categories by EAPCAT (default: All staff): R18, R19, R20, R21, R22 | breakdowns: B18
  M19 | Total price for in-state students living on campus 2024-25 | 2024-25 | average
  M20 | Total price for out-of-state students living on campus 2024-25 | 2024-25 | average
  M21 | Tuition and fees, 2024-25 | 2024-25 | average
  M22 | Net price: Average net price-students awarded grant or scholarship aid, 2023-24 (public, in-state) | 2023-24 | average
  M23 | Net price: Average net price-students awarded grant or scholarship aid, 2023-24 (private) | 2023-24 | average
  M24 | Completions (derived): Doctor's degree - research/scholarship | July 1, 2023 - June 30, 2024 | count | breakdowns through the detailed table, held at Doctor's degree - research/scholarship; Grand total; First major: B4, B2, B3, B5, B7
  M25 | Completions (derived): Doctor's degree - professional practice | July 1, 2023 - June 30, 2024 | count | breakdowns through the detailed table, held at Doctor's degree - professional practice; Grand total; First major: B4, B2, B3, B5, B7
  M26 | Completions (derived): Doctor's degree - other | July 1, 2023 - June 30, 2024 | count | breakdowns through the detailed table, held at Doctor's degree - other; Grand total; First major: B4, B2, B3, B5, B7
  M27 | Graduation rate status in cohort | Status of student as of August 31, 2024 | coded | categories by GRTYPE (default: overall total): R3, R4, R6
  M28 | Section of survey form | Status of student as of August 31, 2024 | coded | categories by GRTYPE (default: overall total): R3, R4, R6
  M29 | Cohort | Status of student as of August 31, 2024 | coded | categories by GRTYPE (default: overall total): R3, R4, R6
  M30 | Awards by program: Grand total men | July 1, 2023 - June 30, 2024 | count | categories by AWLEVEL (default: Degrees/certificates total): R9, R10, R11, R12, R16 | categories by MAJORNUM (default: First major): none shortlisted | categories by CIPCODE (default: Grand total): R1 | breakdowns: B4, B2, B3
  M31 | Awards by program: Grand total women | July 1, 2023 - June 30, 2024 | count | categories by AWLEVEL (default: Degrees/certificates total): R9, R10, R11, R12, R16 | categories by MAJORNUM (default: First major): none shortlisted | categories by CIPCODE (default: Grand total): R1 | breakdowns: B4, B2, B3
  M32 | All award levels - number of programs offered | July 1, 2023 - June 30, 2024 | count | categories by CIPCODE (default: Grand total): R2 | breakdowns: B16, B17
  M33 | All award levels - number of programs in a CIP code can be completed entirely via distance education | July 1, 2023 - June 30, 2024 | count | categories by CIPCODE (default: Grand total): R2 | breakdowns: B16, B17
  M34 | All award levels - number of programs with some programs in a CIP code can be completed entirely via distance education | July 1, 2023 - June 30, 2024 | count | categories by CIPCODE (default: Grand total): R2 | breakdowns: B16, B17
  M35 | 2016-17 cohort | Status of student as of August 31, 2024 | count | categories by OMCHRT (default: Total entering, Total): none shortlisted | breakdowns: B1
  M36 | Exclusions to 2016-17 cohort | Status of student as of August 31, 2024 | count | categories by OMCHRT (default: Total entering, Total): none shortlisted | breakdowns: B1
  M37 | Outcome Measures adjusted entering cohort | Status of student as of August 31, 2024 | count | categories by OMCHRT (default: Total entering, Total): none shortlisted | breakdowns: B1
  M38 | Award recipients by level: Grand total men | July 1, 2023 - June 30, 2024 | count | categories by AWLEVELC (default: overall total): R13, R14, R15, R17
  M39 | Award recipients by level: Grand total women | July 1, 2023 - June 30, 2024 | count | categories by AWLEVELC (default: overall total): R13, R14, R15, R17
  M40 | Graduation rates, Pell and Subsidized Stafford loan recipients: Pell Grant recipients - revised cohort | Status of student as of August 31, 2024 | count | categories by PSGRTYPE (default: Total 2018 cohort (Bachelor's and other degree/certificate seeking) - four-year institutions): R5, R7, R8, R23
  M41 | Graduation rates, Pell and Subsidized Stafford loan recipients: Pell Grant recipients - exclusions | Status of student as of August 31, 2024 | count | categories by PSGRTYPE (default: Total 2018 cohort (Bachelor's and other degree/certificate seeking) - four-year institutions): R5, R7, R8, R23
  M42 | Graduation rates, Pell and Subsidized Stafford loan recipients: Pell Grant recipients - adjusted  cohort (revised minus exclusions) | Status of student as of August 31, 2024 | count | categories by PSGRTYPE (default: Total 2018 cohort (Bachelor's and other degree/certificate seeking) - four-year institutions): R5, R7, R8, R23
  M43 | 12-month unduplicated headcount | July 1, 2023 - June 30, 2024 | count | categories by EFFYALEV (default: All students total): R25, R26, R27, R28, R29 | breakdowns: B9, B11
  M44 | Percent of full-time, first-time, degree/certificate-seeking undergraduates receiving an award - 6 years |  | percent | no longer collected: IPEDS collected it 2016-17 to 2016-17
  M45 | Percent of part-time, first-time, degree/certificate-seeking undergraduates receiving an award - 8 years |  | percent | no longer collected: IPEDS collected it 2016-17 to 2016-17
Terms (tag | reading):
  faculty (always ask)
    T1 | Instructional staff | M16, M17, M18
    T2 | All staff with faculty status | M16, M17, M18
  cost
    T3 | Cost profile | M19, M20, M21, M22, M23 | default
  degrees
    T4 | Degrees by level | M6, M7, M8, M24, M25, M26 | default
Schools (tag | name | city, state | also called):
  S1 | Yale University | New Haven, CT | 
  S2 | Circle in the Square Theatre School | New York, NY | 
  S3 | All In The Wrist Barber Academy | Smyrna, DE | 
  S4 | Award Beauty School | Hagerstown, MD | 
Groups (tag | name | definition):
  G1 | Degree-granting | Degree-granting
  G2 | Public, 2-year | Public, 2-year
  G3 | Four or more years | Four or more years
  G4 | Public, 4-year or above | Public, 4-year or above
  G5 | Less than 2 years (below associate) | Less than 2 years (below associate)
  G6 | At least 2 but less than 4 years | At least 2 but less than 4 years
  G7 | Nondegree-granting, primarily postsecondary | Nondegree-granting, primarily postsecondary
  G8 | Athletic conference: Atlantic 10 Conference | NCAA/NAIA athletic conference: Atlantic 10 Conference
  G9 | Athletic conference: Northeast 10 Conference | NCAA/NAIA athletic conference: Northeast 10 Conference
  G10 | State: Indiana | State: Indiana
  G11 | Large | 10,000 students or more (IPEDS size category, total enrollment)
  G12 | Religious affiliation: The Presbyterian Church in America | Religious affiliation: The Presbyterian Church in America
  G13 | Master's degree | Master's degree
  G14 | Bachelor's degree | Bachelor's degree
  G15 | Associate's degree | Associate's degree
Category rows (tag | label | for measures):
  R1 | Computer Science | M10, M30, M31
  R2 | Computer Science | M32, M33, M34
  R3 | Bachelor's or equiv subcohort (4-yr institution) Completers of bachelor's or equiv degrees in 5 years | M27, M28, M29
  R4 | Bachelor's or equiv subcohort (4-yr institution) Completers of bachelor's or equiv degrees in 6 years | M27, M28, M29
  R5 | Bachelor's degree seeking 2018 cohort - four-year institutions | M40, M41, M42
  R6 | Bachelor's or equiv subcohort (4-yr institution) Completers of bachelor's or equiv degrees in 4 years or less | M27, M28, M29
  R7 | Other degree/certificate seeking 2018 cohort - four-year institutions | M40, M41, M42
  R8 | Degree/certificate seeking 2021 cohort (less than four-year institutions) | M40, M41, M42
  R9 | Associate's degree | M10, M30, M31
  R10 | Bachelor's degree | M10, M30, M31
  R11 | Master's degree | M10, M30, M31
  R12 | Degrees total | M10, M30, M31
  R13 | Associate's degree | M12, M38, M39
  R14 | Bachelor's degree | M12, M38, M39
  R15 | Master's degree | M12, M38, M39
  R16 | Degrees/certificates total | M10, M30, M31
  R17 | Doctor's degree | M12, M38, M39
  R18 | Detailed library occupations not available for non-degree-granting institutions Multi-year contract | M16, M17, M18
  R19 | Detailed library occupations not available for non-degree-granting institutions Multi-year and indefinite contract | M16, M17, M18
  R20 | Research Multi-year contract | M16, M17, M18
  R21 | Librarians Multi-year contract | M16, M17, M18
  R22 | Management Multi-year contract | M16, M17, M18
  R23 | Total 2018 cohort (Bachelor's and other degree/certificate seeking) - four-year institutions | M40, M41, M42
  R24 | All first-time degree/certificate seeking undergraduates, total | M1
  R25 | All students, Undergraduate, Degree/certificate-seeking, First-time | M43
  R26 | Full-time students, Undergraduate, Degree/certificate-seeking, First-time | M43
  R27 | Part-time students, Undergraduate, Degree/certificate-seeking, First-time | M43
  R28 | Full-time students, Undergraduate, Degree/certificate-seeking, Other degree/certificate-seeking | M43
  R29 | Part-time students, Undergraduate, Degree/certificate-seeking, Other degree/certificate-seeking | M43
Breakdown sets (tag | set | for measures | held at):
  B1 | Outcome measures by Pell status | M35, M36, M37 | the measure's row (OMCHRT Total entering, Total unless `row` names another)
  B2 | Degrees by field of study | M6, M7, M8, M10, M24, M25, M26, M30, M31 | Degrees total; First major
  B3 | Degrees by series within a field | M6, M7, M8, M10, M24, M25, M26, M30, M31 | Degrees total; First major
  B4 | Awards by level | M6, M7, M8, M10, M24, M25, M26, M30, M31 | Grand total; First major
  B5 | By gender | M6, M7, M8, M10, M24, M25, M26 | the measure's row (AWLEVEL Degrees/certificates total; MAJORNUM First major; CIPCODE Grand total unless `row` names another)
  B6 | By gender | M12 | the measure's row (AWLEVELC overall total unless `row` names another)
  B7 | By race and ethnicity | M6, M7, M8, M10, M24, M25, M26 | the measure's row (AWLEVEL Degrees/certificates total; MAJORNUM First major; CIPCODE Grand total unless `row` names another)
  B8 | By race and ethnicity | M12 | the measure's row (AWLEVELC overall total unless `row` names another)
  B9 | By gender | M2, M4, M5, M13, M43 | the measure's row (EFFYALEV All students total unless `row` names another)
  B10 | By gender |  | the measure's row (GRTYPE overall total unless `row` names another)
  B11 | By race and ethnicity | M2, M4, M5, M13, M43 | the measure's row (EFFYALEV All students total unless `row` names another)
  B12 | By race and ethnicity |  | the measure's row (GRTYPE overall total unless `row` names another)
  B13 | Degrees by level |  | the measure row chosen
  B14 | First-time students by state of residence | M1 | the measure's row (EFCSTATE All first-time degree/certificate seeking undergraduates, total unless `row` names another)
  B15 | Full-time instructional staff by rank | M9 | the measure's row (ARANK All instructional staff total unless `row` names another)
  B16 | Programs by field of study | M32, M33, M34 | the measure's row (CIPCODE Grand total unless `row` names another)
  B17 | Programs by series within a field | M32, M33, M34 | the measure's row (CIPCODE Grand total unless `row` names another)
  B18 | Staff by occupation | M16, M17, M18 | All staff
Outside IPEDS (tag | topic):
  O1 | Student loan debt at graduation; loan repayment
Explanations, for define only (tag | concept or glossary term | start of the text):
  C1 | The national universe in this app | When no group is named, this app counts schools in the 50 states and DC that take part in Title IV f
  C2 | Degree-granting | A school that awards associate's or higher degrees. Many IPEDS statistics, such as the NCES tables, 
  C3 | Release year and data year | Each IPEDS release mixes periods. The 2024-25 release has fall 2024 enrollment, but completions, fin
  D1 | Awarded | Refers to institutional grants, state and local grants, or federal grants awarded to students. This 
  D2 | Degree | An award conferred by a college, university, or other postsecondary education institution as officia
  D3 | Transfers from the endowment fund to the current fund | The amount of the capital gains on the endowment fund that is allocated to be spent for current fund
PREVIOUS REQUEST: none
SEARCHES LEFT: 2
QUESTION: how many CS degrees does Yale award in the past 10 years
```

**Where the computer science rows are:**

| Item | Where it is on the shortlist |
| --- | --- |
| series 11.01 (Computer and Information Sciences, General), degrees table | absent |
| family 11 (Computer and Information Sciences and Support Services), degrees table | absent |
| series 11.07 (Computer Science), degrees table | **R1**, row 1 of 29 |
| series 11.01, programs table | absent |
| series 11.07, programs table | **R2**, row 2 of 29 |

### Step 3: the request form the model filled in

One live call to claude-haiku-5-5: 6,619 tokens in (plus 8,475 cached instruction tokens), 1,028 out, $0.0022, 9.6 s. Its reply, exactly as returned:

```json
{
 "kind": "request",
 "search_words": "",
 "requests": [
  {
   "label": "",
   "operation": "schools",
   "measures": [
    {
     "measure": "M10",
     "row": [
      "R1",
      "R16"
     ]
    }
   ],
   "schools": [
    {
     "name": "Yale",
     "school": "S1"
    }
   ],
   "groups": [],
   "plus_schools": [],
   "peers_of": "",
   "conditions": [],
   "breakdown": {
    "set": "",
    "fixed": []
   },
   "split_by": "",
   "sort": {
    "order": "",
    "limit": 0
   },
   "year": {
    "stated": "past 10 years",
    "kind": "",
    "span": "the last N years",
    "start": 0,
    "end": 0,
    "last": 10,
    "membership": "each year"
   },
   "topic": "",
   "outside": "",
   "readings": [],
   "explain": [],
   "general": ""
  }
 ],
 "changes": [],
 "chosen": [],
 "decline": {
  "reason": "",
  "wanted": "",
  "missing": "",
  "closest": "",
  "about": ""
 }
}
```

Filled in: operation `schools`; measure `M10` with rows ['R1', 'R16']; school `S1`; year "past 10 years" read as the last 10 years, each year. Everything else empty.

### What the code did with it

**Tags into IPEDS codes** (end of step 3, `request.from_wire`). Each tag is replaced by what it stands for on this question's shortlist; a tag that isn't on it is set aside, and step 4 then stops with "could not read" (`resolve`). Here all tags were known:

```json
{
 "operation": "schools",
 "measures": [
  {
   "id": "C_A.CTOTALT",
   "row": [
    {
     "column": "CIPCODE",
     "code": "11.07"
    },
    {
     "column": "AWLEVEL",
     "code": "15"
    }
   ]
  }
 ],
 "schools": [
  {
   "name": "Yale",
   "id": 130794
  }
 ],
 "plus_schools": [],
 "groups": [],
 "peers_of": null,
 "conditions": [],
 "breakdown": null,
 "split_by": null,
 "sort": null,
 "year": {
  "stated": "past 10 years",
  "kind": null,
  "span": "the last N years",
  "start": null,
  "end": null,
  "last": 10,
  "change": false,
  "membership": "each year"
 },
 "topic": null,
 "readings": [],
 "explain": [],
 "general": null
}
```

**Step 4, check and apply the rules** (`resolve`):
- **Rows:** R1 became CIPCODE 11.07 and R16 became AWLEVEL 15 (all degrees and certificates; the model named it although it is also the default). The other column of this table, MAJORNUM, takes its dictionary default, the first major.
- **Years:** "the last 10 years" became the releases 2015-16 to 2024-25, that is awards from July 2014 to June 2024. One school over several years is shown as one point per year (a line and a table).
- **Interpreted as** (written by code): Awards and degrees conferred, Computer Science (CIP 11.07) for Yale University (July 1, 2014 - June 30, 2015 to July 1, 2023 - June 30, 2024).

**Steps 5 and 6, the numbers and the page:** for each year, the value for Yale at those codes. Yale has no row in CIP 11.07 in any year, so every year shows "no value" (missing is never shown as zero), and the log records `had_value: false`. The page's two notes are about award levels (certificates split in 2020-21) and the COVID years; no CIP 2020 note, because 11.07's contents didn't change. No summary sentence was written in this run (the summary is step 7, run by the page).

| Year | Period | Yale University |
| --- | --- | --- |
| 2015-16 | July 1, 2014 - June 30, 2015 | no value |
| 2016-17 | July 1, 2015 - June 30, 2016 | no value |
| 2017-18 | July 1, 2016 - June 30, 2017 | no value |
| 2018-19 | July 1, 2017 - June 30, 2018 | no value |
| 2019-20 | July 1, 2018 - June 30, 2019 | no value |
| 2020-21 *1 *2 | July 1, 2019 - June 30, 2020 | no value |
| 2021-22 *2 | July 1, 2020 - June 30, 2021 | no value |
| 2022-23 *2 | July 1, 2021 - June 30, 2022 | no value |
| 2023-24 | July 1, 2022 - June 30, 2023 | no value |
| 2024-25 | July 1, 2023 - June 30, 2024 | no value |

## 2. "how many computer science degrees does Yale award in the past 10 years"

### Step 2: the shortlist, exactly as the model sees it

The model gets two texts: the fixed instructions (1,713 words, the same for every question, not shown here) and the text below (2,722 words), built by `interpret.render` from the shortlist. This is the whole text, in the order sent. The model sees only the tags (M1, R1, ...); the code keeps the list of what each tag stands for.

```text
SHORTLIST
Measures (tag | name | period | unit):
  M1 | Computer, Engineering, and Science - number | Academic year 2024-25 | count
  M2 | Computer, Engineering, and Science - outlays | Academic year 2024-25 | dollars
  M3 | First-time degree/certificate-seeking undergraduate students who graduated from high school in the past 12 months | Fall 2024 | count | categories by EFCSTATE (default: All first-time degree/certificate seeking undergraduates, total): none shortlisted | breakdowns: B16
  M4 | Computer, Engineering, and Science FTE | Fall 2024 | count
  M5 | Transfer-in degree/certificate-seeking undergraduate 12-month unduplicated headcount | July 1, 2023 - June 30, 2024 | count | breakdowns through the detailed table, held at All students, Undergraduate, Other degree/certificate-seeking, Transfer-ins: B9, B12
  M6 | Years of college-level work required | Academic year 2024-25 | coded
  M7 | Full-time transfer-in degree/certificate-seeking undergraduate 12-month unduplicated headcount | July 1, 2023 - June 30, 2024 | count | breakdowns through the detailed table, held at Full-time students, Undergraduate, Other degree/certificate-seeking, Transfer-ins: B9, B12
  M8 | Part-time transfer-in degree/certificate-seeking undergraduate 12-month unduplicated headcount | July 1, 2023 - June 30, 2024 | count | breakdowns through the detailed table, held at Part-time students, Undergraduate, Other degree/certificate-seeking, Transfer-ins: B9, B12
  M9 | Completions (derived): Bachelor's degree | July 1, 2023 - June 30, 2024 | count | breakdowns through the detailed table, held at Bachelor's degree; Grand total; First major: B4, B2, B3, B5, B7
  M10 | Completions (derived): Associate's degree | July 1, 2023 - June 30, 2024 | count | breakdowns through the detailed table, held at Associate's degree; Grand total; First major: B4, B2, B3, B5, B7
  M11 | Completions (derived): Master's degree | July 1, 2023 - June 30, 2024 | count | breakdowns through the detailed table, held at Master's degree; Grand total; First major: B4, B2, B3, B5, B7
  M12 | Instructional staff on 10-month contract-total | Academic year 2024-25 | count | categories by ARANK (default: All instructional staff total): none shortlisted | breakdowns: B17 | also by subgroup, not listed (search for one if asked): women, men
  M13 | Awards and degrees conferred | July 1, 2023 - June 30, 2024 | count | categories by AWLEVEL (default: Degrees/certificates total): none shortlisted | categories by MAJORNUM (default: First major): none shortlisted | categories by CIPCODE (default: Grand total): R1, R7, R8, R9, R10, R26 | breakdowns: B4, B2, B3, B5, B7
  M14 | Change in net position during the year | Fiscal year 2024 | dollars
  M15 | Students receiving awards or degrees, by award level | July 1, 2023 - June 30, 2024 | count | categories by AWLEVELC (default: overall total): R16, R17, R18, R19 | breakdowns: B6, B8
  M16 | Staff headcount, all employees | Fall 2024 | count | categories by EAPCAT (default: All staff): R3, R4, R15, R20, R21, R22 | breakdowns: B20
  M17 | Staff headcount, full-time employees | Fall 2024 | count | categories by EAPCAT (default: All staff): R3, R4, R15, R20, R21, R22 | breakdowns: B20
  M18 | Staff headcount, part-time employees | Fall 2024 | count | categories by EAPCAT (default: All staff): R3, R4, R15, R20, R21, R22 | breakdowns: B20
  M19 | Total price for in-state students living on campus 2024-25 | 2024-25 | average
  M20 | Total price for out-of-state students living on campus 2024-25 | 2024-25 | average
  M21 | Tuition and fees, 2024-25 | 2024-25 | average
  M22 | Net price: Average net price-students awarded grant or scholarship aid, 2023-24 (public, in-state) | 2023-24 | average
  M23 | Net price: Average net price-students awarded grant or scholarship aid, 2023-24 (private) | 2023-24 | average
  M24 | Completions (derived): Doctor's degree - research/scholarship | July 1, 2023 - June 30, 2024 | count | breakdowns through the detailed table, held at Doctor's degree - research/scholarship; Grand total; First major: B4, B2, B3, B5, B7
  M25 | Completions (derived): Doctor's degree - professional practice | July 1, 2023 - June 30, 2024 | count | breakdowns through the detailed table, held at Doctor's degree - professional practice; Grand total; First major: B4, B2, B3, B5, B7
  M26 | Completions (derived): Doctor's degree - other | July 1, 2023 - June 30, 2024 | count | breakdowns through the detailed table, held at Doctor's degree - other; Grand total; First major: B4, B2, B3, B5, B7
  M27 | Institution employees (excluding medical school) | Fall 2024 | count | categories by EAPCAT (default: All staff): R3, R4, R15, R20, R21, R22 | breakdowns: B20
  M28 | Medical school employees | Fall 2024 | count | categories by EAPCAT (default: All staff): R3, R4, R15, R20, R21, R22 | breakdowns: B20
  M29 | Award recipients by level: Grand total men | July 1, 2023 - June 30, 2024 | count | categories by AWLEVELC (default: overall total): R16, R17, R18, R19
  M30 | Award recipients by level: Grand total women | July 1, 2023 - June 30, 2024 | count | categories by AWLEVELC (default: overall total): R16, R17, R18, R19
  M31 | Full-time new hires | Fall 2024 | count | categories by SNHCAT (default: All full-time new hires): R5 | breakdowns: B10, B13
  M32 | New hires: Grand total men | Fall 2024 | count | categories by SNHCAT (default: All full-time new hires): R5
  M33 | New hires: Grand total women | Fall 2024 | count | categories by SNHCAT (default: All full-time new hires): R5
  M34 | All award levels - number of programs offered | July 1, 2023 - June 30, 2024 | count | categories by CIPCODE (default: Grand total): R2, R11, R12, R13, R14, R23 | breakdowns: B18, B19
  M35 | All award levels - number of programs in a CIP code can be completed entirely via distance education | July 1, 2023 - June 30, 2024 | count | categories by CIPCODE (default: Grand total): R2, R11, R12, R13, R14, R23 | breakdowns: B18, B19
  M36 | All award levels - number of programs with some programs in a CIP code can be completed entirely via distance education | July 1, 2023 - June 30, 2024 | count | categories by CIPCODE (default: Grand total): R2, R11, R12, R13, R14, R23 | breakdowns: B18, B19
  M37 | 2016-17 cohort | Status of student as of August 31, 2024 | count | categories by OMCHRT (default: Total entering, Total): none shortlisted | breakdowns: B1
  M38 | Exclusions to 2016-17 cohort | Status of student as of August 31, 2024 | count | categories by OMCHRT (default: Total entering, Total): none shortlisted | breakdowns: B1
  M39 | Outcome Measures adjusted entering cohort | Status of student as of August 31, 2024 | count | categories by OMCHRT (default: Total entering, Total): none shortlisted | breakdowns: B1
  M40 | Staff headcount, from the occupation table | Fall 2024 | count | categories by STAFFCAT (default: Grand Total): R6, R24, R25 | breakdowns: B11, B14
  M41 | Staff by occupation: Grand total men | Fall 2024 | count | categories by STAFFCAT (default: Grand Total): R6, R24, R25
  M42 | Staff by occupation: Grand total women | Fall 2024 | count | categories by STAFFCAT (default: Grand Total): R6, R24, R25
  M43 | Awards by program: Grand total men | July 1, 2023 - June 30, 2024 | count | categories by AWLEVEL (default: Degrees/certificates total): none shortlisted | categories by MAJORNUM (default: First major): none shortlisted | categories by CIPCODE (default: Grand total): R1, R7, R8, R9, R10, R26 | breakdowns: B4, B2, B3
  M44 | Awards by program: Grand total women | July 1, 2023 - June 30, 2024 | count | categories by AWLEVEL (default: Degrees/certificates total): none shortlisted | categories by MAJORNUM (default: First major): none shortlisted | categories by CIPCODE (default: Grand total): R1, R7, R8, R9, R10, R26 | breakdowns: B4, B2, B3
  M45 | 12-month unduplicated headcount | July 1, 2023 - June 30, 2024 | count | categories by EFFYALEV (default: All students total): none shortlisted | breakdowns: B9, B12
  M46 | Percent of part-time, first-time, degree/certificate-seeking undergraduates receiving an award - 6 years |  | percent | no longer collected: IPEDS collected it 2016-17 to 2016-17
  M47 | Percent of full-time, first-time, degree/certificate-seeking undergraduates receiving an award - 6 years |  | percent | no longer collected: IPEDS collected it 2016-17 to 2016-17
Terms (tag | reading):
  faculty (always ask)
    T1 | Instructional staff | M16, M17, M18
    T2 | All staff with faculty status | M16, M17, M18
  cost
    T3 | Cost profile | M19, M20, M21, M22, M23 | default
  degrees
    T4 | Degrees by level | M10, M9, M11, M24, M25, M26 | default
Schools (tag | name | city, state | also called):
  S1 | Yale University | New Haven, CT | 
  S2 | Neumont College of Computer Science | Salt Lake City, UT | 
  S3 | Manhattan School of Computer Technology | Brooklyn, NY | 
  S4 | Omega Graduate School | Dayton, TN | American Centre for Research in the Social Sciences
  S5 | Louisiana State University Health Sciences Center-Shreveport | Shreveport, LA | LSUHSC-S|LSU Health Sciences Center-Shreveport|LSU Health Sciences Center - Shreveport|LSU Health Sciences Center in Shreveport|LSU Health Sciences Center at Shreveport|Louisiana State University Health Sciences Center at Shreveport|Louisiana State University Health Sciences Center in Shreveport|LSU Health Shreveport
  S6 | The Christ College of Nursing and Health Sciences | Cincinnati, OH | 
  S7 | The University of Tennessee Health Science Center | Memphis, TN | UTHSC
  S8 | Skin Science Institute | Sandy, UT | 
  S9 | Aesthetic Science Institute | Latham, NY | 
  S10 | The Cooper Union for the Advancement of Science and Art | New York, NY | The Cooper Union
Groups (tag | name | definition):
  G1 | Degree-granting | Degree-granting
  G2 | Four or more years | Four or more years
  G3 | Public, 4-year or above | Public, 4-year or above
  G4 | Less than 2 years (below associate) | Less than 2 years (below associate)
  G5 | At least 2 but less than 4 years | At least 2 but less than 4 years
  G6 | Nondegree-granting, primarily postsecondary | Nondegree-granting, primarily postsecondary
  G7 | Athletic conference: Atlantic 10 Conference | NCAA/NAIA athletic conference: Atlantic 10 Conference
  G8 | Athletic conference: Northeast 10 Conference | NCAA/NAIA athletic conference: Northeast 10 Conference
  G9 | State: Indiana | State: Indiana
  G10 | Large | 10,000 students or more (IPEDS size category, total enrollment)
  G11 | Religious affiliation: The Presbyterian Church in America | Religious affiliation: The Presbyterian Church in America
  G12 | Special Focus: Arts and Sciences | Special Focus: Arts and Sciences (Carnegie 2025)
  G13 | Baccalaureate Colleges: Arts & Sciences Focus | Baccalaureate Colleges: Arts & Sciences Focus (Carnegie 2021 basic classification)
  G14 | Special Focus: Technology, Engineering, and Sciences | Special Focus: Technology, Engineering, and Sciences (Carnegie 2025)
  G15 | Master's degree | Master's degree
Category rows (tag | label | for measures):
  R1 | Computer Science | M13, M43, M44
  R2 | Computer Science | M34, M35, M36
  R3 | Computer, Engineering, and Science Multi-year contract | M16, M17, M18, M27, M28
  R4 | Computer, Engineering, and Science | M16, M17, M18, M27, M28
  R5 | Computer, Engineering, and Science | M31, M32, M33
  R6 | Computer, Engineering, and Science | M40, M41, M42
  R7 | Mathematics and Computer Science | M13, M43, M44
  R8 | Accounting and Computer Science | M13, M43, M44
  R9 | Economics and Computer Science | M13, M43, M44
  R10 | Linguistics and Computer Science | M13, M43, M44
  R11 | Mathematics and Computer Science | M34, M35, M36
  R12 | Accounting and Computer Science | M34, M35, M36
  R13 | Economics and Computer Science | M34, M35, M36
  R14 | Linguistics and Computer Science | M34, M35, M36
  R15 | Computer, Engineering, and Science Tenured | M16, M17, M18, M27, M28
  R16 | Associate's degree | M15, M29, M30
  R17 | Bachelor's degree | M15, M29, M30
  R18 | Master's degree | M15, M29, M30
  R19 | Doctor's degree | M15, M29, M30
  R20 | Computer, Engineering, and Science Multi-year and indefinite contract | M16, M17, M18, M27, M28
  R21 | Computer, Engineering, and Science Annual contract | M16, M17, M18, M27, M28
  R22 | Computer, Engineering, and Science Indefinite contract | M16, M17, M18, M27, M28
  R23 | Computer and Information Sciences, General | M34, M35, M36
  R24 | Full-time, Computer, Engineering, and Science | M40, M41, M42
  R25 | Part-time, Computer, Engineering, and Science | M40, M41, M42
  R26 | Computer and Information Sciences, General | M13, M43, M44
Breakdown sets (tag | set | for measures | held at):
  B1 | Outcome measures by Pell status | M37, M38, M39 | the measure's row (OMCHRT Total entering, Total unless `row` names another)
  B2 | Degrees by field of study | M9, M10, M11, M13, M24, M25, M26, M43, M44 | Degrees total; First major
  B3 | Degrees by series within a field | M9, M10, M11, M13, M24, M25, M26, M43, M44 | Degrees total; First major
  B4 | Awards by level | M9, M10, M11, M13, M24, M25, M26, M43, M44 | Grand total; First major
  B5 | By gender | M9, M10, M11, M13, M24, M25, M26 | the measure's row (AWLEVEL Degrees/certificates total; MAJORNUM First major; CIPCODE Grand total unless `row` names another)
  B6 | By gender | M15 | the measure's row (AWLEVELC overall total unless `row` names another)
  B7 | By race and ethnicity | M9, M10, M11, M13, M24, M25, M26 | the measure's row (AWLEVEL Degrees/certificates total; MAJORNUM First major; CIPCODE Grand total unless `row` names another)
  B8 | By race and ethnicity | M15 | the measure's row (AWLEVELC overall total unless `row` names another)
  B9 | By gender | M5, M7, M8, M45 | the measure's row (EFFYALEV All students total unless `row` names another)
  B10 | By gender | M31 | the measure's row (SNHCAT All full-time new hires unless `row` names another)
  B11 | By gender | M40 | the measure's row (STAFFCAT Grand Total unless `row` names another)
  B12 | By race and ethnicity | M5, M7, M8, M45 | the measure's row (EFFYALEV All students total unless `row` names another)
  B13 | By race and ethnicity | M31 | the measure's row (SNHCAT All full-time new hires unless `row` names another)
  B14 | By race and ethnicity | M40 | the measure's row (STAFFCAT Grand Total unless `row` names another)
  B15 | Degrees by level |  | the measure row chosen
  B16 | First-time students by state of residence | M3 | the measure's row (EFCSTATE All first-time degree/certificate seeking undergraduates, total unless `row` names another)
  B17 | Full-time instructional staff by rank | M12 | the measure's row (ARANK All instructional staff total unless `row` names another)
  B18 | Programs by field of study | M34, M35, M36 | the measure's row (CIPCODE Grand total unless `row` names another)
  B19 | Programs by series within a field | M34, M35, M36 | the measure's row (CIPCODE Grand total unless `row` names another)
  B20 | Staff by occupation | M16, M17, M18, M27, M28 | All staff
Outside IPEDS (tag | topic):
  O1 | Student loan debt at graduation; loan repayment
Explanations, for define only (tag | concept or glossary term | start of the text):
  C1 | The national universe in this app | When no group is named, this app counts schools in the 50 states and DC that take part in Title IV f
  C2 | Degree-granting | A school that awards associate's or higher degrees. Many IPEDS statistics, such as the NCES tables, 
  C3 | Release year and data year | Each IPEDS release mixes periods. The 2024-25 release has fall 2024 enrollment, but completions, fin
  D1 | Computer, Engineering, and Science Occupations | An occupational category based on the following three major groups in the 2018 Standard Occupational
  D2 | Awarded | Refers to institutional grants, state and local grants, or federal grants awarded to students. This 
  D3 | Degree | An award conferred by a college, university, or other postsecondary education institution as officia
PREVIOUS REQUEST: none
SEARCHES LEFT: 2
QUESTION: how many computer science degrees does Yale award in the past 10 years
```

**Where the computer science rows are:**

| Item | Where it is on the shortlist |
| --- | --- |
| series 11.01 (Computer and Information Sciences, General), degrees table | **R26**, row 26 of 26 |
| family 11 (Computer and Information Sciences and Support Services), degrees table | absent |
| series 11.07 (Computer Science), degrees table | **R1**, row 1 of 26 |
| series 11.01, programs table | **R23**, row 23 of 26 |
| series 11.07, programs table | **R2**, row 2 of 26 |

### Step 3: the request form the model filled in

One live call to claude-haiku-5-5: 6,825 tokens in (plus 8,475 cached instruction tokens), 768 out, $0.0012, 6.2 s. Its reply, exactly as returned:

```json
{
 "kind": "request",
 "search_words": "",
 "requests": [
  {
   "label": "",
   "operation": "schools",
   "measures": [
    {
     "measure": "M13",
     "row": [
      "R1"
     ]
    }
   ],
   "schools": [
    {
     "name": "Yale",
     "school": "S1"
    }
   ],
   "groups": [],
   "plus_schools": [],
   "peers_of": "",
   "conditions": [],
   "breakdown": {
    "set": "",
    "fixed": []
   },
   "split_by": "",
   "sort": {
    "order": "",
    "limit": 0
   },
   "year": {
    "stated": "past 10 years",
    "kind": "",
    "span": "the last N years",
    "start": 0,
    "end": 0,
    "last": 10,
    "membership": "each year"
   },
   "topic": "",
   "outside": "",
   "readings": [],
   "explain": [],
   "general": ""
  }
 ],
 "changes": [],
 "chosen": [],
 "decline": {
  "reason": "",
  "wanted": "",
  "missing": "",
  "closest": "",
  "about": ""
 }
}
```

Filled in: operation `schools`; measure `M13` with rows ['R1']; school `S1`; year "past 10 years" read as the last 10 years, each year. Everything else empty.

### What the code did with it

**Tags into IPEDS codes** (end of step 3, `request.from_wire`). Each tag is replaced by what it stands for on this question's shortlist; a tag that isn't on it is set aside, and step 4 then stops with "could not read" (`resolve`). Here all tags were known:

```json
{
 "operation": "schools",
 "measures": [
  {
   "id": "C_A.CTOTALT",
   "row": [
    {
     "column": "CIPCODE",
     "code": "11.07"
    }
   ]
  }
 ],
 "schools": [
  {
   "name": "Yale",
   "id": 130794
  }
 ],
 "plus_schools": [],
 "groups": [],
 "peers_of": null,
 "conditions": [],
 "breakdown": null,
 "split_by": null,
 "sort": null,
 "year": {
  "stated": "past 10 years",
  "kind": null,
  "span": "the last N years",
  "start": null,
  "end": null,
  "last": 10,
  "change": false,
  "membership": "each year"
 },
 "topic": null,
 "readings": [],
 "explain": [],
 "general": null
}
```

**Step 4, check and apply the rules** (`resolve`):
- **Rows:** R1 became CIPCODE 11.07. The model named no award level, so AWLEVEL takes its dictionary default, 15 (all degrees and certificates), and MAJORNUM its default, the first major. The result is the same request as for "CS".
- **Years:** "the last 10 years" became the releases 2015-16 to 2024-25, that is awards from July 2014 to June 2024. One school over several years is shown as one point per year (a line and a table).
- **Interpreted as** (written by code): Awards and degrees conferred, Computer Science (CIP 11.07) for Yale University (July 1, 2014 - June 30, 2015 to July 1, 2023 - June 30, 2024).

**Steps 5 and 6, the numbers and the page:** for each year, the value for Yale at those codes. Yale has no row in CIP 11.07 in any year, so every year shows "no value" (missing is never shown as zero), and the log records `had_value: false`. The page's two notes are about award levels (certificates split in 2020-21) and the COVID years; no CIP 2020 note, because 11.07's contents didn't change. No summary sentence was written in this run (the summary is step 7, run by the page).

| Year | Period | Yale University |
| --- | --- | --- |
| 2015-16 | July 1, 2014 - June 30, 2015 | no value |
| 2016-17 | July 1, 2015 - June 30, 2016 | no value |
| 2017-18 | July 1, 2016 - June 30, 2017 | no value |
| 2018-19 | July 1, 2017 - June 30, 2018 | no value |
| 2019-20 | July 1, 2018 - June 30, 2019 | no value |
| 2020-21 *1 *2 | July 1, 2019 - June 30, 2020 | no value |
| 2021-22 *2 | July 1, 2020 - June 30, 2021 | no value |
| 2022-23 *2 | July 1, 2021 - June 30, 2022 | no value |
| 2023-24 | July 1, 2022 - June 30, 2023 | no value |
| 2024-25 | July 1, 2023 - June 30, 2024 | no value |

## What differs between the two shortlists

- The measure list is searched again for each question, so the same measure gets a different tag: Awards and degrees conferred (C_A.CTOTALT) is M10 for "CS" and M13 for "computer science".
- "computer science" also matches labels containing "Computer" and "Science": staff occupations ("Computer, Engineering, and Science"), new hires, and four interdisciplinary series (30.08 Mathematics and Computer Science, 30.16 Accounting and Computer Science, 30.39 Economics and Computer Science, 30.48 Linguistics and Computer Science). These push 11.01 to the last place on the row list.
- "CS" matches only the synonym, so its row list is short on fields of study and filled with other tables' rows (graduation-rate cohorts, staff contracts, enrollment levels).
