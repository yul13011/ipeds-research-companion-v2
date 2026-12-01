# Change order: fields of study (CIP). Built (2026-11-29)

Not pushed. The review draft and check results are in `CIP_CHANGE_ORDER_REVIEW.md`; every decision is in `dictionary/DECISIONS.md`.

## What was built

- **Rows** (`category_codes.csv`, via `scripts/cip_series_rows.py`): 411 four-digit series under the 38 families.
  - 431 C_A rows (direct rows) and 534 CDEP rows (each the sum of its six-digit programs, `sum_of`).
  - New columns: `level` (total, family, series) and `parent`.
  - "biology" is on family 26; the 15 cut-off or punctuation-only names use the CIP 2020 name.
- **Field and award level combine.** The build already tested both sets at every value of the other column. They only needed the series rows to reach the shortlist.
  - Example: economics by award level nationally; research doctorates by field.
  - First majors are the default. A figure always uses exactly one CIP level.
- **A family's series breakdown from `parent`:** one generic set per table, "Degrees by series within a field" and "Programs by series within a field".
  - The build tests that each family's series add up to the family row at every school: loaded for all 30 degree count columns and all 750 award-level and major slices, and for 39 program columns (2 have no data).
- **Programs offered in a series** are summed from its six-digit programs at each school (`fetch.Data.column`). A school with none of them has no value, not zero.
- **"Interpreted as"** names a field "Economics (CIP 45.06)" (terms.csv message `field of study`).
- **Doctorates:**
  - "PhD" and "PhDs" are synonyms of the research-doctorate award level.
  - "doctorate", "doctorates" and "doctoral" are a term: research doctorates by default (stated), with professional-practice doctorates offered as a button.
  - New `always_ask` value: `offer`. The offered reading keeps the field named in the question.
- **The CIP 2020 note:** decision 4b is retired. One row (with the new `rows` column in `comparability_breaks.csv`) shows the note on the 31 families and 133 series whose six-digit programs changed in 2020-21. It doesn't show on unchanged fields or on the all-fields total.
- **A trend year before a category existed** (Data Science before 2020-21) says "not a separate category then", with the approved note, instead of "IPEDS did not collect".
- **The build and README** know `level`, `parent`, `rows`, series `sum_of` and parent sets.

## Tests

- 403 tests before the last decisions. After them, the full suite: 406 tests, all passing.
- **`tests/test_fields.py`** (12 tests). Each expected figure has its own query:
  - economics PhDs nationally;
  - economics bachelor's at Yale by year (2016-17 to 2024-25, no CIP note);
  - psychology degrees by series at UCLA (the series add up to the family);
  - economics programs at Yale (the sum of the six-digit programs);
  - Data Science across 2020-21;
  - economics by award level;
  - the no-field decline;
  - doctorates by default and the offered reading;
  - the note on a changed family and not on the total;
  - the dictionary rows.
- **Live trial call:** "how many econ phds are awarded?" gives 1,399 research doctorates in Economics (CIP 45.06), nationally, 2023-24 (manual-testing Issue 3).

## The question-set run (`haiku_cip`, 4 workers, IPEDS_STAGE=6)

The run was made after the rows, the breakdown and the first CIP note were loaded, and before today's doctorate term and the one-rule CIP note (no second run, as asked).

| Row | `haiku_cip` | Part 6b run 2 (`haiku_6b_second`, regraded now) |
| --- | --- | --- |
| Full set | 154 of 159 (96.9%) | 153 of 159 (96.2%) |
| Real users' questions | 63 of 66 (95.5%) | 60 of 66 (90.9%) |
| The same 118 as Part 5e | 116 of 119 (97.5%) | 114 of 119 (95.8%) |
| Badly written set | 54 of 56 (96.4%) | 55 of 56 (98.2%) |
| Median turn | 5.99 s | 5.91 s |
| Cost | $0.28 for 246 turns | $0.27 |
| Shortlist misses | 0 of 27 | 0 of 27 |

**Manual review:** 38 grades carried over from `haiku_6b_second` and 46 turns read by hand. The run is stamped.

**Wrong readings (7):**
- **Known from Part 6b:**
  - log 4.6 (moved to Stage 7);
  - log 24.6 (listed, not ranked);
  - log 60.5 (income data source);
  - bw30 and bw41 (vary between runs).
- **New, both the model:**
  - **o52 Big Ten plus Notre Dame** was read as a ranking with the default top 10, so 10 of the 19 schools were shown (all 19 in Part 6b).
  - **fu_netprice_narrow.2** gave Yale's grant-aided net price but dropped the Ivy League comparison from the turn before.
- No wrong reading touches fields of study; none of the run's questions asks for a series.

**Speed:** slowest tenth 9.5 to 54.9 s. The slowest are each worker's first question (the search index loading), as before.

## Line counts

- **The question path:** 4,223 lines (+113 since the sheet columns):
  - `resolve.py`: the series breakdown, field labels, the offered reading;
  - `fetch.py`: series sums;
  - `trend.py`: notes limited to rows, categories not held.
- **`build/build_dictionary.py`:** 1,105 lines (the parent-set test and checks).
- **The instruction prompt:** 2,496 words against the 2,500 limit (unchanged).

## Open

1. **NCES's CIP 2010 to 2020 crosswalk** isn't in `docs/sources`, so where the six dropped series went isn't stated yet.
2. **The two doctorate statements** are drafted wording, for your review.
3. **Eleven series renamed with the same programs** carry no CIP note under the one rule (listed in DECISIONS.md). Say if they should.
4. **A term reading only counts when the model names it.** A question the model reads straight to the award level (without choosing the doctorate reading) gets no statement and no offered button. This is the same pattern as the faculty fix in Stage 7.

## Approved, 2026-11-30

- Approved by the owner. The research-doctorate statement is reworded; the 11 renamed-only series keep no note.
- **A measure that matches exactly one reading counts as that reading** (`resolve.match_readings`, 13 lines). Faculty: a row of instructional staff is answered instead of asking. Doctorates: award level 17 (for example from "PhD") gets the statement and the professional-practice button. Two tests in `tests/test_fields.py`.
- **Conversation set:** C25 and C26 added (the two new wrong readings, each with a follow-up turn).
- **Tests:** 408, all passing. **Full rebuild** (`--full`): no warnings; 331 breakdown sets loaded, 29 failed and unused, as before.
- No question-set run was made after these changes.

## Run after the reading fix (`haiku_reading`, 4 workers, 2026-12-01)

| Row | `haiku_reading` | `haiku_cip` |
| --- | --- | --- |
| Full set | 152 of 159 (95.6%) | 154 of 159 (96.9%) |
| Real users' questions | 62 of 66 (93.9%) | 63 of 66 (95.5%) |
| The same 118 as Part 5e | 114 of 119 (95.8%) | 116 of 119 (97.5%) |
| Badly written set | 55 of 56 (98.2%) | 54 of 56 (96.4%) |

- 35 grades carried over, 46 turns read by hand; stamped. Median turn 6.18 s; $0.28.
- **The reading fix:** "instructional staff" questions are answered (Yale 2,995 full-time, 805 part-time); research doctorates show the statement and button. o47 (low-income students) now explains the Pell share instead of ranking.
- **Wrong this time but not last time (3), all from the model, and each has gone wrong in earlier runs:** log 14.3 (a composite ranking answered instead of declined; 16 earlier runs), probe_adm_act_yale (declined; 5 earlier runs), bw38 (declined "intl students"; 3 earlier runs). None involves a term reading.
- Right this time: bw30 and bw41. Still wrong: logs 4.6, 24.6, 60.5, Big Ten plus Notre Dame, the grant-aided net-price follow-up.
