# Part A, step 2: the conversation test set and its baseline

Date: 2026-12-01. Work order: `docs/V3_PROPOSAL.md` Part A, section 6, step 2. Status: built, run once on Haiku and once on Sonnet, and graded. **Not committed.** Waiting for the owner's go before step 3 (the proposal for changes A, B and C).

## What was built

- **The set** (`docs/conversations/conversation_set.csv`, written by `make_set.py`). It has 31 conversations and 83 turns.
  - 27 come from the owner's draft (C01 to C27). The owner's count of 27 is right: the notes said 26 before C27 was added.
  - 4 are new, for Issue 10 (C28 to C31):
    - C28: combined → each school → combined, for one year.
    - C29: combined, each year → summed → yearly average → each year.
    - C30: three schools, one year → each year → combined → summed over the period → each school's sum.
    - C31: national CS bachelor's degrees, one year → past 10 years → summed (the owner's own example).
  - **Held back for testing only:** 10 conversations (C03, C06, C09, C12, C15, C18, C21, C24, C27, C30). They hold 27 of the 83 turns.
  - Every turn is mapped to the request format: operation, measures with row codes, school UNITIDs and groups. The seven approved conventions are written into the expectations.
- **Expected figures** (`scripts/conversation_figures.py`): 46 turns carry figures, each from its own SQL query on the database, never from the app's code. Examples: Yale's 1,327 bachelor's in 2014-15; 2,815,840 dual-enrolled students nationally; 44,376 CS bachelor's degrees (CIP 11.07); Yale's 233 degrees under 11.01. A test reruns the queries and checks the recorded figures still match.
- **Runner** (`scripts/conversation_run.py`): runs each conversation in order with its history, 4 at a time, and saves every page in full. Output goes to `logs/conversations/<run>/`.
- **Grader** (`scripts/conversation_grade.py`): grades each turn on four checks.
  - **kind:** answer, ask or decline.
  - **request:** the full request: operation, measures, schools, groups.
  - **page:** must-show and must-not phrases, and every figure in the table.
  - **shape:** each school or combined, and one year, each year, or a sum or average.

  A conversation passes only if all its turns pass. The scorecards are `docs/reports/conversations/scorecard_<run>.csv`, one row per turn, with the reason for each failure.
- **Tests:** `tests/test_conversations.py`, 11 tests. They check:
  - the set's shape, and that every combination of the two dimensions is covered;
  - that every school, group and measure exists;
  - that the recorded figures match the database;
  - that the grader's checks work, including a right app answer, made with a saved reply, passing every check.

## Baseline scores

The trial call was fine on both models. Both runs used 4 workers.

| | Haiku | Sonnet |
| --- | --- | --- |
| Turns passed, whole set | 46 / 83 (55%) | 47 / 83 (57%) |
| Turns passed, dev | 28 / 56 | 29 / 56 |
| Turns passed, **test (held back)** | 18 / 27 | 18 / 27 |
| Conversations passed (every turn) | 14 / 31 | 14 / 31 |
| Conversations passed, test | 6 / 10 | 5 / 10 |
| kind / request / page / shape checks ok | 70/83, 35/55, 46/72, 36/55 | 68/83, 37/55, 43/72, 36/55 |
| Median turn (4 workers) | 9.9 s | 7.0 s |
| Cost of the run, with summaries | $0.11 | $1.45 |

**Sonnet is no better than Haiku on this set.** The failures come from what the request can express and from how follow-ups are merged, not from the model's reading. That supports building change A before considering Sonnet for follow-ups.

### Turns passed per conversation

| Conv | Split | Haiku | Sonnet | Conv | Split | Haiku | Sonnet |
| --- | --- | --- | --- | --- | --- | --- | --- |
| C01 | dev | 3/7 | 2/7 | C17 | dev | 1/2 | 1/2 |
| C02 | dev | 0/3 | 0/3 | C18 | test | 1/1 | 1/1 |
| C03 | test | 2/2 | 2/2 | C19 | dev | 1/1 | 1/1 |
| C04 | dev | 2/3 | 2/3 | C20 | dev | 1/1 | 1/1 |
| C05 | dev | 2/6 | 0/6 | C21 | test | 1/1 | 0/1 |
| C06 | test | 6/6 | 6/6 | C22 | dev | 2/2 | 2/2 |
| C07 | dev | 0/2 | 0/2 | C23 | dev | 1/1 | 1/1 |
| C08 | dev | 2/2 | 2/2 | C24 | test | 1/1 | 1/1 |
| C09 | test | 3/5 | 4/5 | C25 | dev | 0/2 | 0/2 |
| C10 | dev | 3/4 | 3/4 | C26 | dev | 1/2 | 1/2 |
| C11 | dev | 2/2 | 2/2 | C27 | test | 0/3 | 0/3 |
| C12 | test | 1/1 | 1/1 | C28 | dev | 0/3 | 1/3 |
| C13 | dev | 2/2 | 2/2 | C29 | dev | 0/4 | 2/4 |
| C14 | dev | 1/2 | 2/2 | C30 | test | 2/5 | 2/5 |
| C15 | test | 1/2 | 1/2 | C31 | dev | 2/3 | 2/3 |
| C16 | dev | 2/2 | 2/2 | | | | |

Conversations failing on both models: C01, C02, C04, C05, C07, C09, C10, C15, C17, C25, C26, C27, C28, C29, C30, C31. Haiku alone also fails C14; Sonnet alone also fails C21.

## Why conversations fail (both models unless stated)

| Cause | Turns | What changes A, B and C, or the dictionary, would do |
| --- | --- | --- |
| **A group trend shows one combined line, or only the first and last year** (Issues 7 and 10) | C02.1 to C02.3, C04.3, C01.2 (Sonnet), C05.4 and C05.5 (Haiku: the trend dropped to one year) | Change A: `schools_shown` and `years_shown` in every request |
| **A sum or average over years, and switching combined ↔ each school** | C28.2 (Haiku declined), C29.2 and C29.3, C30.3 to C30.5, C31.3 (shows each year, not the sum) | Change A: the two dimensions. The current request can't express a sum or an average over years |
| **The follow-up loses context** | C02.3 and C17.2 (asks again), C15.2 ("confirm 151786" declined), C07.2 (FRCC dropped), C26.2 (Haiku: the Ivy League comparison dropped), C01.7 (Sonnet asks again) | Change A: the full conversation, and the complete request written each turn |
| **Peers: the comparison group isn't offered** | C01.5, C05.2 and C05.3 (Haiku answers RIT alone; Sonnet asks without offering the comparison group) | Changes A and B: offers saved as runnable requests |
| **A group plus named schools** | C01.6 (Yale kept as a named school; Stanford missing from the table), C25.1 and C25.2 (Big Ten plus Notre Dame read as one combined figure, or a question) | Change A, and a review of the group-plus-schools step |
| **Dictionary gaps** | C01.4 (no group for "universities that award research doctorates", HDEGOFR1 = 11 or 12: convention 1); C27.1 to C27.3 (Yale's CS degrees are under 11.01) | Step 5: a `school_groups.csv` row; change C and the subjects list |
| **Ask versus answer** | C07.1 (answers instead of asking which outcome), C10.3 (Haiku), C14.1 (Haiku: a school picker), C05.6 and C21.1 (Sonnet declines) | Change B, partly |
| **Measure choice** | C28.1 and C28.3 (Haiku: all six degree levels for "bachelor's degrees"), C26.2 (two net-price measures), C31.3 (CS split into two measures) | Instruction review, after A |

## Decisions made during this step (also in the README)

- **Grading follows the current request format.** When change A adds `schools_shown` and `years_shown`, the request check will also compare them; the shape check on the page stays.
- **Either bachelor's measure is accepted.** "Bachelor's degrees" can be read as DRVC.BASDEG (degrees) or DRVC.SBASDEG (students receiving one), so the request check accepts both. The two give the same figure at most schools, and the figures are checked against BASDEG.
- **Three phrase checks were loosened** after reading the pages, where the app's reply was acceptable: C06.5 (the condition shown as "> 10000"), C12.1 (a good clarifying question that doesn't repeat "Syracuse"), C26.2 (a group figure for the Ivy League counts as the comparison).
- **A count's condition counts as its measure** (C06.5, Sonnet): `count_schools` may carry the measure only in its condition.
- **Grades come from the automatic checks, not a manual review.** The `review` column holds the owner's plain-word expectation for anyone checking by hand.

## Line counts

- New scripts: `conversation_run.py` 104, `conversation_grade.py` 223, `conversation_figures.py` 142.
- The set's source, `make_set.py`: 193.
- Tests: 141.
- No change to the question path or the instruction prompt in this step (prompt words unchanged).

## Test results

- `tests/test_conversations.py`: 11 tests, all pass.
- Full suite: 433 tests, all pass (`logs/step2_tests.log`). After later grader edits, `tests/test_conversations.py` was rerun on its own: it passes.

## How to repeat

```
.venv\Scripts\python.exe scripts/conversation_run.py --yes --model haiku
.venv\Scripts\python.exe scripts/conversation_run.py --yes --model sonnet
.venv\Scripts\python.exe scripts/conversation_grade.py haiku sonnet
```

Make one trial call before each run.

## Open questions for the owner

1. Is accepting DRVC.SBASDEG beside BASDEG for "bachelor's degrees" all right, or should students and degrees be held apart?
2. Convention 1 needs a group row: "universities that award research doctorates" = HDEGOFR1 11 or 12. Add it in step 5 with the other dictionary gaps?
3. Step 1's disk decision is still open: which index option?
