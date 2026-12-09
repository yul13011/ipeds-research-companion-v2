# Fields of study: findings and proposal (maintenance round, before building)

Date: 2026-12-08. Nothing is built yet. This round changed only two files:
- six new rows in `docs/evaluation/questions.csv` (status `new`, so no run uses them until you approve them);
- an untracked helper, `logs/st6_run.py`.

Data figures are from the local database (2024-25 release; completions are 2023-24).

## 0. The six manual-testing turns on the current build ("before"; two tries each, both the same)

| Turn | What it does now |
| --- | --- |
| Computer science enrollment, past 5 years | Declined with "not found". Haiku's own reply, not shown this time but shown in your session, said the enrollment-by-major measure "covers only biological sciences". |
| Yale's computer science degrees by level, 10 years | Declined: "The breakdown "Awards by level" isn't shown for CIPCODE = S:Computer science; MAJORNUM = 1, because its parts don't add up…" |
| MIT's computer science degrees by level | The same decline |
| MIT math degrees by level | Answered: bachelor's 98, research doctorates 26, total 124 (first majors) |
| Yale computer science bachelor's degrees | 150, with no first-majors label and no offer |
| … "include second majors" | 26, the **second majors alone**, not 150 + 26 |

## 1. Enrollment by major

### 1a. Why the wrong claim got through (diagnosed)

**Where "only biological sciences" came from.**
- Fall enrollment by major (`EFCP`) is laid out by `EFCIPLEV`: field and student level in one code, 180 codes in all. So no code list is shown for it.
- The shortlist's row search found one EFCP row: "26.0000-Biological Sciences/Life Sciences, Part-time students total". It matched the word "science".
- Haiku took that one row as the measure's whole coverage.

**The nine fields are already in the dictionary,** in the terms.csv row "enrollment by major". It never reached the shortlist:
- its words ("enrollment by major / program / field") don't occur in "computer science enrollment";
- EFCP's own `CIPCODE` column has no dictionary rows at all.

The data agrees with your list: nine codes (13, 14, 22.0101, 26, 27, 40, 51.0401, 51.1201, 52) in each even fall from 2016 to 2024, about 2,200 schools. The terms row lacks "four-year schools" and "even fall years".

**Why change B's check let it through.** The check drops a reply that contains a number not on the page, or the word "IPEDS" without a dictionary row. Haiku wrote "The shortlist has no measure… which has no computer science category". That has no number and no "IPEDS", so it passed.

**Proposed general fix:**
1. **The check:** on a turn with no answer (a decline, or a reply with no request), the reply is kept only if it cites a dictionary row (`say_from`): an outside-IPEDS row, a concept, a glossary entry, or a term row. Any claim about what the data covers must then come from a row, whatever its wording. This is structural: it reads the reply's kind, not its words. Cost: about 5 lines in `path/summary.py`, plus a test.
2. **The fields made visible:** add EFCP's nine `CIPCODE` codes as category_codes rows (9 rows), with clear labels. Show them on EFCP's measure line in the shortlist, as coded measures already show their codes when there are at most 15. This is a general rule for a many-row table's field column with 15 codes or fewer. Cost: about 5 lines in `path/shortlist.py`.
3. **The terms row:** add "four-year schools, even fall years" to its statement.

### 1b. A field outside the nine: one general rule, one message (proposal)

**The request:** Haiku names the field as it does for completions: a CIP code or a subject (dict_subjects), on EFCP's `CIPCODE` row.

**The rule, in the resolve step:**
- **Inside:** the field matches one of EFCP's codes at that code's own precision, for example engineering 14 ↔ 14.0000. Then it is EFCP at that code. EFCP has even falls only, so an odd year falls to the year rule (the nearest held year is offered).
- **Outside:** computer science 11.01 + 11.07, economics 45.06, nursing 51.38. The app declines with one message row, which names the nine fields from their dictionary labels. It offers, as the decline's runnable "instead", degrees awarded in that field: `C_A.CTOTALT` with the same field row, the same schools and the same years. "Yes" carries it out through the existing offer mechanism.
- No per-field rows.

**Cost:** about 30 lines in `path/resolve.py`, 1 terms.csv message, and the 9 rows from 1a. Tests for computer science, economics and nursing (outside) and engineering (inside, even years).

## 2. Degrees by level for a subject

### 2a. Diagnosed: confirmed specific to subjects

- **Why subjects fail:** a breakdown that holds another column fixed (here `CIPCODE` and `MAJORNUM`) is checked against a tested slice (`breakdown_slices`). The build tests a slice for **every single CIP code**: 3,247 slices for "Awards by level", all of them add up. A subject such as computer science (11.01 + 11.07) is not one code, so no slice is found, and the app declines with "parts don't add up".
- **The decline is false.** MIT computer science, first majors, 2023-24: bachelor's 342 + master's 261 + research doctorates 100 = 703, the total.
- **Why single codes work:** mathematics (27.01) has its own slice.

**Proposed fix (general):** a slice whose fixed value is a sum of codes counts as tested when every code in it has a tested slice. Sums of additive parts add up. The fetch step already sums a subject's codes, as the "schools" answer shows: MIT computer science 703.
- This covers every subject, every rows breakdown, and the trend path.
- Cost: about 10 lines in `path/resolve.py` (and the same check in `path/trend.py`).
- Tests: computer science, information technology and nursing (subjects), and economics and math (single codes), by level, at Yale, MIT and nationally.

### 2b. A fallback to one arbitrary level, and the duplicate totals

- **The fallback:** I could not reproduce MIT getting post-master's certificates in two tries; both declined. It most likely came from Haiku's next try after the false decline. With 2a fixed, that path goes away.
- **A general guard:** the "can't be shown" decline will offer the figure without the breakdown (the total) as its "instead", never a single level.
- **The duplicate totals:** the look-around lists every other award level, including the four total codes. "Degrees total" (12) and "Degrees/certificates total" (15) are both 703 at MIT. The dictionary already marks those four codes as `total`, so the look-around should list only `part` codes. Cost: 1 line.

### 2c. Internal notation in messages

- **The leak:** "breakdown does not add up" prints the slice itself: `CIPCODE = S:Computer science; MAJORNUM = 1`.
- **The fix:** build that text from labels, for example "Computer science (CIP 11.01 + 11.07), first majors".
- **Same risk elsewhere:** the look-around ("under CIP {row}") and "row not held" print a code when given a subject. They should use the subject's name too.
- **Left as it is:** the trace panel ("Rows found: …") is technical on purpose.
- Cost: about 10 lines, plus a check across all messages in a test.

### 2d. "Parts don't add up" only when they truly differ

- **The proposal:** never decline for this. When a slice failed the build's test, the parts are still shown. A note follows only when they differ for the schools and year asked. It names the year and the size: for example, "In 2019-20 the levels add up to 1,212, 14 fewer than the total of 1,226 that IPEDS reports."
- Cost: about 20 lines in `path/fetch.py`, plus 1 message row.

## 3. First and second majors

### 3a. Verified in C_A

- **Releases:** second majors (`MAJORNUM` = 2) are in every release from 2015 to 2024 (2024: 94,349 awards against 5,459,862 first majors, +1.7%).
- **Levels:** degree levels only (associate's, bachelor's, master's, the three doctorates), never certificates.
- **Nationally, 2023-24:**

| Level | First majors | Second majors | Added |
| --- | --- | --- | --- |
| Bachelor's | 1,974,834 | 90,242 | +4.6% |
| Master's | 948,532 | 3,009 | +0.3% |
| Associate's | 998,920 | 880 | +0.1% |
| Doctorates (research, professional, other) | 215,814 | 218 | +0.1% |

- **Schools, bachelor's, all fields:**

| School | First majors | Second majors | Added |
| --- | --- | --- | --- |
| Yale | 1,665 | 331 | +20% |
| MIT | 1,099 | 287 | +26% |
| Harvard | 1,912 | 278 | +15% |
| UNC Chapel Hill | 5,328 | 1,510 | +28% |
| Arizona State | 14,745 | 24 | +0.2% |

- **By field, bachelor's:**
  - Yale: computer science 150 + 26 (+17%), economics 165 + 47 (+28%).
  - MIT: math 98 + 75 (+77%).
  - Nationally: economics +13%, computer science (11.01 + 11.07) +3.4%, nursing +0.04%.

So the ~2% threshold matters at selective schools, and in fields often taken as a second major, but rarely at large public schools or in nursing.

### 3b–e. Proposal

- **The field:** a request field `majors` = first (the default), second, or both. It is described in the reply schema only, so the instruction prompt stays at 1,497 of the 1,520 words; the schema is not counted in that limit.
- **How "both" works:**
  - A new category_codes row, MAJORNUM "First and second majors", `sum_of` 1, 2. This is the same summing mechanism the 2015-16 Outcome Measures cohorts use.
  - So "both" works with every operation, breakdown, schools_shown and years_shown with no new fetch code.
  - The slice rule in 2a covers its breakdowns.
- **Labels:** from the MAJORNUM rows' `statement` column.
  - First: "First majors only: a student's second major is not counted."
  - Both: "First and second majors: a double major in this field is counted once here."
- **The offer:** when the answer uses first majors, its field has second majors for the schools and years shown, and they add at least 2%, the app computes them. It adds "Including second majors would add N degrees (+p%). Show first and second majors?" as a runnable offer. Yale computer science: "would add 26 degrees (+17%)".
- **The guardrail:**
  - "both" is used only within one field or subject.
  - For the all-fields total (CIP 99), or several fields summed into one figure, first majors are kept, and the page says why: adding second majors would count a double major twice.
  - Each field shown separately with second majors is allowed.
- **Cost:**
  - Dictionary: 1 category row, 2 statements, 2 message rows (the offer and the guardrail).
  - About 45 lines across `path/request.py`, `path/resolve.py` and `path/fetch.py`.
  - Tests for each operation with `both`, the guardrail, and the offer at Yale (shown) and Arizona State (not shown, +0.2%).
- **Settings for you to confirm:** the threshold, 2%, would be a terms.csv setting.

## 4. Summary of cost, if all is approved

- **Code:** about 140 lines across `path/` (summary, shortlist, resolve, trend, fetch, request).
- **Dictionary:** 10 category rows, about 6 message rows, 1 setting, the terms statement. All in one dataset revision.
- **Prompt:** no change to the instruction prompt.
- **Measurement:** one question-set run and one conversation run after building. The six st6 turns are run before and after.

**For your decision:** approve all three items as proposed, or any part.
