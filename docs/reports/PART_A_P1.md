# Part A, P1: how schools and years are shown, and the bugs found in the baseline

Date: 2026-12-02. Built to the approved proposal (`PART_A_3_PROPOSAL.md`), with the owner's changes of 2026-12-02 (in `DECISIONS.md`). **Not committed. Not deployed.** Stop for review before P2.

## What was built

### 1. Two new parts of the request (`path/request.py`)

| Field | Values | Meaning |
| --- | --- | --- |
| `schools_shown` | `each`, `total`, `average`, or empty | Each school; the total; or the mean per school (the total divided by the schools reporting, N shown in the table). Rates stay pooled from summed counts. |
| `years_shown` | `one`, `each`, `sum`, `average`, `change`, or empty | One year; one point per year; the total over the years; the yearly average; or the first and last year with the change. The change shows the difference and the percent change, for percents too: "+6.0 points (+42.9%)". |

- Both are in the reply format (schema 6,680 → 6,915 characters), in the wire form and in the empty request. The model isn't told about them until P2, which rewrites the instructions. The reply-format check and the trial call come then.

### 2. How resolve uses them (`path/resolve.py`)

| Step | What it does |
| --- | --- |
| `years_shown()` | `change` turns a period into its first and last year plus the change. `each`, `sum` and `average` keep every year. |
| `schools_shown()`, each | A group shown school by school: the group's schools in the latest year, named in "Interpreted as". Over several years, a group larger than the limit is declined, with "the total for the group" offered. For one year, a large group becomes a ranking. |
| `schools_shown()`, total or average | A ranking or list, or several named schools, taken together as one group figure. Named schools are said to be taken together. |
| `schools_shown()`, average | Counts and dollar amounts become the mean per school, labelled "(mean per school)"; the table shows the number of schools reporting. Rates stay pooled, and the page says so. This settles m03.1, f13 and f21.3. |
| **Convention 3** (nothing said) | A group of 12 schools or fewer over several years is shown school by school. "Total", "overall", "combined" or "average" (from P2 on, through `schools_shown`) gives one figure. |

### 3. Sums and averages over years (`path/trend.py`, `over_years`)

- One row for the whole period, per school or group: "Total over the years" or "Yearly average".
- A note names the period ("Summed over 5 years, 2020-21 to 2024-25").
- A year with no value is left out and named, never counted as zero.
- Rates and percents are never added up. The cell says "not added up (a rate)", with a note suggesting the yearly average.
- Only counts and dollar amounts that aren't rates are summed, decided from the measure's own unit.

### 4. Bugs (9.12), each with a test

| Bug | Cause | Fix |
| --- | --- | --- |
| **f24**: "Endowment return for FY2024 only, so I can't show last year" | A year written in words ("last year") has no year digits, so the years-held check found no overlap and declined. | A year in words isn't checked. The latest year is shown, and its period is stated in "Interpreted as". |
| **f29, f30**: a system chosen over the school | A "System:" group was answered as a sum over its campuses. The campuses report through one parent record (FLAGS), which is either outside the group's universe (UC's system office is an administrative office) or makes every other campus "no value". | New step `system_parent()`: when every school in the group is one parent record or reports through it, by the measure's own parent/child columns, the answer is for that record. It is named ("IPEDS reports these figures for … through one record, …"). UC gives the System Administration Central Office's total revenues; Phoenix gives University of Phoenix-Arizona. |
| **m04.1**: CT State missing from the Connecticut list | **Not an app bug.** The app lists "Connecticut State Community College", IPEDS's own name. The expectation had the short name. | Expectation corrected in `questions.csv` and `make_questions.py`. |

### 5. Dictionary rows (`dictionary/terms.csv`)

- **Two settings:**
  - `schools shown each by default`: 12 schools (convention 3).
  - `schools shown at most`: **20, provisional.** This is the largest group shown school by school over several years. It is a new convention: please decide (below).
- **Thirteen message rows:** each school of a group; the mean per school; rates pooled; named schools taken together; too many schools; the two period rows; summed and averaged notes; years left out; the rate-not-summed cell and note; the system-parent note.

### 6. Expectations updated (9.10)

g06 and g26.2 now allow a clarifying question (`answer|clarify`), in `questions.csv` and in `add_finance_coverage.py`.

## Tests

- New file `tests/test_shown.py`, 14 tests, saved requests only, each figure checked against its own SQL:
  - one-year each, total, and mean per school;
  - named schools taken together;
  - a rate pooled under average;
  - a group total each year, then summed (81,442 for the Ivy League's bachelor's degrees 2020-21 to 2024-25), then the yearly average;
  - each school summed;
  - a rate never added up;
  - the change with its percent change;
  - convention 3, and asking for the total instead;
  - too many schools;
  - f24, f30, f29, and an ordinary group left alone.
- **Six existing tests were updated to the approved changes:**
  - the percent change on a change, two tests (the regex now expects "points (±x%)");
  - an Ivy League plus MIT and Stanford trend now asks for the total explicitly, since convention 3 shows each school by default;
  - a decline test used a year in words as its "year not held", now "2005", because of the f24 fix;
  - the new rows' status is "tested" since the baseline run, two tests.
- **Full suite:** 454 tests, all pass (`logs/p1_tests2.log`). Before the six updates, those six failed, all from the changes above.

## Line counts

- Question path (`path/`): 4,394 lines (+135).
  - `resolve.py` +94: the years and schools steps, the system-parent step, the f24 fix.
  - `trend.py` +36.
  - `request.py` +13.
  - `fetch.py` +3.
- No change to the instructions or the page.

## Not done in P1

- **The dataset:** the `terms.csv` rows need a new dataset revision before deploying, after P2 or whenever you choose.
- **The model:** it doesn't yet set `schools_shown` or `years_shown`. That is P2: the instructions, the conversation section, and complete requests.
- **Not measured:** no question-set or conversation-set run in P1. The changes are tested with saved requests.
- **The grader's form-pair rule (9.9)** comes before the P6 runs.
- **The main-campus mapping for review (9.11)** comes with P2.

## Decisions needed

1. **`schools shown at most`:** how many schools may be shown one by one over several years? I set 20 provisionally. The Big Ten (18) fits; larger groups get the total, or a ranking for one year.
2. **Each school "in the latest year":** over several years, each school means the group's schools in the latest year. Earlier members that later left aren't shown, and the statement says so. Is that right, or should it be every school that was in the group in any of the years?
3. **Mean per school for percents that aren't rates:** ratios such as tuition share of revenue have no counts behind them. They still can't be combined for a group (the decline offers each school, ranked). A mean of school percents was not added. Keep it that way?
