# Change order: fields of study (CIP). Draft for review

Nothing is loaded. The dictionary and the question path are unchanged. The draft rows are in `docs/reports/stage6/cip_series_draft.csv`, not in `dictionary/`. The only `dictionary` file changed is `DECISIONS.md`, with the defaults from item 4.

## In short

- **The data adds up exactly.** In every release, each four-digit row in C_A equals the sum of its six-digit rows, each family row equals the sum of its series, and each grand total (99) equals the sum of the families.
  - This holds at every school, award level and major, in all 30 count columns.
  - In programs offered (CDEP), the six-digit programs add up to each family row, and the families to the grand total.
- **The draft:** 411 series under the 38 families.
  - 368 series in CIP 2010 (2015-16 to 2019-20) and 405 in CIP 2020 (2020-21 to 2024-25).
  - 446 C_A rows and 545 CDEP rows, because a series gets a new row when its name or its program list changes.
- **CIP 2010 to 2020:** 43 series are new, 6 dropped and 35 renamed. Of the renames, 15 are only a cut-off name or punctuation; 20 are real.
  - Two of the dropped series moved into other series (osteopathic and podiatric medicine), and two moved to another family (veterinary).
  - Mapping those needs NCES's crosswalk, which isn't in `docs/sources`. **Please add it** (below).

## 1. Check results

**Degrees awarded (C_A)**
- Script: `scripts/cip_sum_check.py`; log: `logs/cip_sum_check.log`; differing rows: `docs/reports/stage6/cip_sum_check.csv` (empty).
- Each parent row is compared, column by column, with the sum of its children, by school, award level (AWLEVEL) and major (MAJORNUM).

| Release | Four-digit rows checked against their six-digit rows | Two-digit rows checked against their series | Grand totals checked against the families | Rows that differ |
| --- | --- | --- | --- | --- |
| 2015-16 | 566,454 | 287,056 | 42,652 | 0 |
| 2016-17 | 568,473 | 285,868 | 41,360 | 0 |
| 2017-18 | 578,200 | 288,462 | 40,979 | 0 |
| 2018-19 | 537,643 | 270,277 | 39,675 | 0 |
| 2019-20 | 538,100 | 267,747 | 38,292 | 0 |
| 2020-21 | 558,326 | 279,224 | 41,764 | 0 |
| 2021-22 | 570,724 | 283,453 | 41,827 | 0 |
| 2022-23 | 579,655 | 287,193 | 42,000 | 0 |
| 2023-24 | 584,167 | 288,132 | 41,890 | 0 |
| 2024-25 | 591,324 | 290,100 | 41,867 | 0 |

In every release and check, no child group lacks a parent row and no parent row lacks children.

**Programs offered (CDEP; log `logs/cdep_sum_check.log`)**
- In every release, each family row equals the sum of its six-digit programs in all 14 program-count columns, and the grand total equals the sum of the families: 0 differences, 0 orphans.
- So a series figure built with `sum_of` will agree with the family row the data already holds.

**The two "nine-digit" codes in the 2018-19 and 2019-20 CDEP value sets.**
- They are two ordinary six-digit programs, **05.0132 Ukraine Studies** and **29.0306 Operational Oceanography**, whose codes were typed into those two codebooks with a trailing line break (carriage return and newline). That makes them nine characters.
- The data itself holds them as normal seven-character codes (05.0132: 1 CDEP row in 2018-19; 29.0306: 1 row a year), and both codes appear normally in every other value set.
- **Nothing is wrong with the data.** The draft trims the codes.

## 2. The draft rows

- **File:** `docs/reports/stage6/cip_series_draft.csv`. It has the columns of `category_codes.csv` plus two new ones: `level` (`series`) and `parent` (the two-digit family code).
- **Script:** `scripts/cip_series_draft.py`.
- **Names:** from each release's CIPCODE value set, trimmed (C<year>_A for degrees; the CDEP rows take the same series name).
- **Years:** consecutive releases with the same name share one row, with `years`. A blank means all ten releases.
- **C_A:** direct rows (the series is its own row in the data).
- **CDEP:** `sum_of` lists that release's six-digit programs in the series. When the list changes (for example 45.10 Political Science gained 45.1003 in CIP 2020), a new row starts.
- **Synonyms:** 16 obvious ones, for your review:
  - 45.06 econ
  - 11.07 computer science; CS
  - 26.01 biology
  - 27.01 math; maths
  - 40.08 physics
  - 40.05 chemistry; chem
  - 45.10 political science; poli sci; government
  - 45.11 sociology
  - 54.01 history
  - 23.01 English
  - 51.38 nursing
  - 22.01 law
  - 51.12 medicine
  - 42.01 psychology, general
  - 38.01 philosophy
  - 45.02 anthropology

### Summary by family

| Family | Name | Series, 2015-16 to 2019-20 (CIP 2010) | Series, 2020-21 to 2024-25 (CIP 2020) | Renamed | New | Dropped | C_A rows | CDEP rows |
|---|---|---|---|---|---|---|---|---|
| 01 | Agricultural/Animal/Plant/Veterinary Science and Related Fields | 14 | 19 | 1 | 5 | 0 | 20 | 26 |
| 03 | Natural Resources and Conservation | 6 | 6 | 1 | 0 | 0 | 7 | 7 |
| 04 | Architecture and Related Services | 9 | 9 | 2 | 0 | 0 | 11 | 13 |
| 05 | Area, Ethnic, Cultural, Gender, and Group Studies | 2 | 3 | 0 | 1 | 0 | 3 | 6 |
| 09 | Communication, Journalism, and Related Programs | 6 | 6 | 0 | 0 | 0 | 6 | 8 |
| 10 | Communications Technologies/Technicians and Support Services | 4 | 4 | 1 | 0 | 0 | 5 | 6 |
| 11 | Computer and Information Sciences and Support Services | 11 | 11 | 0 | 0 | 0 | 11 | 14 |
| 12 | Culinary, Entertainment, and Personal Services | 4 | 5 | 1 | 1 | 0 | 6 | 6 |
| 13 | Education | 15 | 15 | 0 | 0 | 0 | 15 | 19 |
| 14 | Engineering | 39 | 41 | 2 | 2 | 0 | 43 | 44 |
| 15 | Engineering/Engineering-related Technologies/Technicians | 18 | 19 | 7 | 1 | 0 | 26 | 31 |
| 16 | Foreign Languages, Literatures, and Linguistics | 17 | 19 | 1 | 2 | 0 | 20 | 28 |
| 19 | Family and Consumer Sciences/Human Sciences | 9 | 9 | 0 | 1 | 1 | 10 | 12 |
| 22 | Legal Professions and Studies | 5 | 5 | 1 | 0 | 0 | 6 | 8 |
| 23 | English Language and Literature/Letters | 4 | 4 | 0 | 0 | 0 | 4 | 5 |
| 24 | Liberal Arts and Sciences, General Studies and Humanities | 1 | 1 | 0 | 0 | 0 | 1 | 1 |
| 25 | Library Science | 3 | 3 | 0 | 0 | 0 | 3 | 4 |
| 26 | Biological and Biomedical Sciences | 15 | 15 | 0 | 0 | 0 | 15 | 21 |
| 27 | Mathematics and Statistics | 4 | 5 | 0 | 1 | 0 | 5 | 6 |
| 29 | Military Technologies and Applied Sciences | 4 | 5 | 0 | 1 | 0 | 5 | 9 |
| 30 | Multi/Interdisciplinary Studies | 29 | 51 | 1 | 22 | 0 | 52 | 55 |
| 31 | Parks, Recreation, Leisure, Fitness, and Kinesiology | 5 | 5 | 4 | 0 | 0 | 9 | 9 |
| 38 | Philosophy and Religious Studies | 4 | 4 | 0 | 0 | 0 | 4 | 6 |
| 39 | Theology and Religious Vocations | 7 | 8 | 1 | 1 | 0 | 9 | 12 |
| 40 | Physical Sciences | 8 | 9 | 1 | 1 | 0 | 10 | 13 |
| 41 | Science Technologies/Technicians | 5 | 5 | 1 | 0 | 0 | 6 | 6 |
| 42 | Psychology | 4 | 4 | 0 | 0 | 0 | 4 | 6 |
| 43 | Homeland Security, Law Enforcement, Firefighting and Related Protective Services | 4 | 5 | 0 | 1 | 0 | 5 | 6 |
| 44 | Public Administration and Social Service Professions | 6 | 6 | 0 | 0 | 0 | 6 | 8 |
| 45 | Social Sciences | 14 | 14 | 1 | 1 | 1 | 16 | 20 |
| 46 | Construction Trades | 7 | 7 | 0 | 0 | 0 | 7 | 7 |
| 47 | Mechanic and Repair Technologies/Technicians | 7 | 8 | 5 | 1 | 0 | 13 | 13 |
| 48 | Precision Production | 6 | 6 | 0 | 0 | 0 | 6 | 7 |
| 49 | Transportation and Materials Moving | 4 | 4 | 0 | 0 | 0 | 4 | 7 |
| 50 | Visual and Performing Arts | 10 | 11 | 1 | 1 | 0 | 12 | 15 |
| 51 | Health Professions and Related Programs | 35 | 31 | 2 | 0 | 4 | 37 | 48 |
| 52 | Business, Management, Marketing, and Related Support Services | 22 | 22 | 1 | 0 | 0 | 23 | 31 |
| 54 | History | 1 | 1 | 0 | 0 | 0 | 1 | 2 |
| **All 38** | | **368** | **405** | **35** | **43** | **6** | **446** | **545** |

### A sample of 30 draft rows

Chosen at random, plus economics, clinical psychology, nursing, political science, data science (new in 2020) and osteopathic medicine (dropped in 2020).

| table | code | label | synonyms | years | level | parent | sum_of (CDEP only) |
|---|---|---|---|---|---|---|---|
| C_A | 10.02 | Audiovisual Communications Technologies/Technicians |  | all | series | 10 |  |
| C_A | 11.08 | Computer Software and Media Applications |  | all | series | 11 |  |
| C_A | 13.06 | Educational Assessment, Evaluation, and Research |  | all | series | 13 |  |
| CDEP | 14.03 | Agricultural Engineering |  | all | series | 14 | 14.0301 |
| C_A | 14.11 | Engineering Mechanics |  | all | series | 14 |  |
| CDEP | 15.05 | Environmental Control Technologies/Technicians |  | 2015-2019 | series | 15 | 15.0501, 15.0503, 15.0505, 15.0506, 15.0507, 15.0508, 15.0... |
| C_A | 16.02 | African Languages, Literatures, and Linguistics |  | all | series | 16 |  |
| CDEP | 22.99 | Legal Professions and Studies, Other |  | all | series | 22 | 22.9999 |
| CDEP | 30.70 | Data Science |  | 2020-2024 | series | 30 | 30.7001, 30.7099 |
| C_A | 30.70 | Data Science |  | 2020-2024 | series | 30 |  |
| CDEP | 42.28 | Clinical, Counseling and Applied Psychology |  | 2015-2019 | series | 42 | 42.2801, 42.2802, 42.2803, 42.2804, 42.2805, 42.2806, 42.2... |
| CDEP | 42.28 | Clinical, Counseling and Applied Psychology |  | 2020-2024 | series | 42 | 42.2801, 42.2802, 42.2803, 42.2804, 42.2805, 42.2806, 42.2... |
| C_A | 42.28 | Clinical, Counseling and Applied Psychology |  | all | series | 42 |  |
| CDEP | 45.06 | Economics | econ | all | series | 45 | 45.0601, 45.0602, 45.0603, 45.0604, 45.0605, 45.0699 |
| C_A | 45.06 | Economics | econ | all | series | 45 |  |
| C_A | 45.07 | Geography and Cartography |  | all | series | 45 |  |
| CDEP | 45.09 | International Relations and National Security Studies |  | all | series | 45 | 45.0901, 45.0902, 45.0999 |
| CDEP | 45.10 | Political Science and Government | political science; poli sci; government | 2015-2019 | series | 45 | 45.1001, 45.1002, 45.1004, 45.1099 |
| CDEP | 45.10 | Political Science and Government | political science; poli sci; government | 2020-2024 | series | 45 | 45.1001, 45.1002, 45.1003, 45.1004, 45.1099 |
| C_A | 45.10 | Political Science and Government | political science; poli sci; government | all | series | 45 |  |
| C_A | 50.06 | Film/Video and Photographic Arts |  | all | series | 50 |  |
| CDEP | 51.19 | Osteopathic Medicine/Osteopathy |  | 2015-2019 | series | 51 | 51.1901 |
| C_A | 51.19 | Osteopathic Medicine/Osteopathy |  | 2015-2019 | series | 51 |  |
| CDEP | 51.27 | Medical Illustration and Informatics |  | all | series | 51 | 51.2703, 51.2706, 51.2799 |
| C_A | 51.27 | Medical Illustration and Informatics |  | all | series | 51 |  |
| CDEP | 51.38 | Registered Nursing, Nursing Administration, Nursing Research and Clinical Nursin | nursing | 2015-2019 | series | 51 | 51.3801, 51.3802, 51.3803, 51.3804, 51.3805, 51.3806, 51.3... |
| CDEP | 51.38 | Registered Nursing, Nursing Administration, Nursing Research and Clinical Nursing | nursing | 2020-2024 | series | 51 | 51.3801, 51.3802, 51.3803, 51.3804, 51.3805, 51.3806, 51.3... |
| C_A | 51.38 | Registered Nursing, Nursing Administration, Nursing Research and Clinical Nursin | nursing | 2015-2019 | series | 51 |  |
| C_A | 51.38 | Registered Nursing, Nursing Administration, Nursing Research and Clinical Nursing | nursing | 2020-2024 | series | 51 |  |
| CDEP | 52.20 | Construction Management |  | 2020-2024 | series | 52 | 52.2001, 52.2002, 52.2099 |

### Points in the draft for your decision

1. **Cut-off names.** Nine CIP 2010 names are cut off at 80 characters in the 2015-16 to 2019-20 codebooks: 15.11, 16.15, 40.01, 45.05, 47.02, 47.03, 47.04, 47.06 and 51.38 ("...Clinical Nursin"). Six differ from CIP 2020 only in punctuation.
   - **Proposal:** use the full CIP 2020 name for those 15 and keep a single row.
   - The draft keeps the codebook text as it is, so you can see it.
2. **How a family's series are offered** (needed for "psychology degrees by series"). Breakdown sets name one total row, so a "by series" breakdown would mean 38 new named sets, one per family, each with its family row as the total.
   - **Proposal:** the general step builds the series breakdown of any family from `parent`. The sum check above is the test that they add up.
   - That's a change to the breakdown step, not a dictionary convention, and I'd build it after your review.
3. **CDEP series.** Programs offered counts programs, so a series figure is the number of six-digit programs a school offers in that series, summed by code from `sum_of`. "Interpreted as" would say so ("programs offered in 45.06 Economics: the count of its six-digit programs").
4. **The new columns `level` and `parent`** need the build and README to learn them. That's part of loading, after your review.

## 4. Defaults (recorded in DECISIONS.md)

- A plain field name means the four-digit series when one matches (economics = 45.06).
- A family name means the family (psychology = 42), with its series offered.
- First majors only (MAJORNUM = 1) by default; second majors only when asked.
- The code always selects exactly one CIP level for a figure and never adds across levels.
- "Interpreted as" names the series or family and its code, for example "Economics (CIP 45.06)".

## 5. CIP 2010 to CIP 2020

- **The full list:** `docs/reports/stage6/cip_2010_2020_changes.csv`, comparing the 2019-20 and 2020-21 value sets.
  - 43 new series, for example 30.70 Data Science and 30.71 Data Analytics, and 20 others in family 30 (Multi/Interdisciplinary).
  - 6 dropped: 19.00 Work and Family Studies, 45.14 Rural Sociology, 51.19 Osteopathic Medicine/Osteopathy, 51.21 Podiatric Medicine/Podiatry, 51.24 Veterinary Medicine and 51.25 Veterinary Biomedical and Clinical Sciences.
  - 20 real renames, for example 31.05 Health and Physical Education/Fitness to Sports, Kinesiology, and Physical Education/Fitness, and 51.32 Bioethics/Medical Ethics to Health Professions Education, Ethics, and Humanities.
  - 15 cut-off or punctuation differences.
- **Where the dropped series went:** in CIP 2020 the medical series moved into others, and veterinary medicine moved to family 01. Saying so precisely needs NCES's crosswalk. **Please add it to `docs/sources`:** the "CIP 2010 to CIP 2020 crosswalk" from the NCES CIP site (nces.ed.gov/ipeds/cipcode, Resources).
  - Until then, a trend across 2020-21 for a series that changed carries only the general note below.
- **Draft comparability row** (not loaded; status `draft`):

| kind | tables | applies_to | first_release | what_changed | note_shown | source | status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| definition change | C_A, CDEP | Fields of study (CIP codes) | 2020-21 | From the 2020-21 release, fields of study are coded with CIP 2020 instead of CIP 2010: 43 four-digit series added, 6 removed (some moved into other series or families), 20 renamed. | Fields of study are classified with CIP 2020 from 2020-21 (CIP 2010 before). Some fields were added, moved or renamed, so figures for a field may not be comparable across the change. | CIPCODE value sets in the 2019-20 and 2020-21 codebooks; NCES CIP 2010 to 2020 crosswalk (to add) | draft |

## 3 and 6. Not built yet

Combining field and award level (item 3) and the tests (item 6) wait for your review of the draft, as asked. The tests planned:
- economics PhDs nationally;
- economics bachelor's at Yale over ten years;
- psychology degrees by series at one school;
- programs offered in economics;
- a series that changed in 2020 (51.38 Nursing for a renamed series; 30.70 Data Science, which starts in 2020-21).

## Your decisions

1. The draft rows and the synonyms.
2. Full CIP 2020 names for the 15 cut-off or punctuation-only names.
3. A family's series breakdown built from `parent` by the general step (instead of 38 named sets).
4. Add NCES's CIP 2010 to 2020 crosswalk to `docs/sources`.
5. The comparability row's wording.
