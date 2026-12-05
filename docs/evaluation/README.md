# Evaluation: one file, and its data dictionary

`questions.csv` holds every question the evaluation runs use, one row per turn (441 rows), with its expectation and its latest result (owner request, 2026-12-01). The run scripts and graders read only this file, through `scripts/evaluation.py`. Version 1's evaluation questions are copied in, so nothing reads `..\agent-redesign` any more.

The app being evaluated takes a question in plain English and answers it from federal IPEDS data. A model reads the question into a structured request; code builds the query and every figure. A turn is one question in a conversation; later turns can refer back to earlier ones.

## Sources

| `source` | What it is | Run by |
| --- | --- | --- |
| `log` | Real users' questions from version 1's question log, grouped by conversation | `scripts/stage4_run.py` (the "question set") |
| `eval` | Version 1's evaluation set (`eval_set.py`); its own expectation is kept as JSON in `v1_expect` | the question set |
| `owner` | The owner's questions for question types 44 to 49 (`item`) | the question set |
| `explore` | The page's example questions not asked elsewhere | the question set |
| `bad` | The badly written set: the same kinds of question with misspellings, shorthand and so on (`kind`) | the question set |
| `conversation` | The conversation test set (Part A step 2): 31 multi-turn conversations | `scripts/conversation_run.py` (the "conversation set") |
| `manual` | The owner's manual-testing questions (`docs/reports/stage6/manual_testing_notes.md`); expectations approved 2026-12-01 | the conversation set, from step 3 on |
| `finance`, `coverage` | 73 turns added 2026-12-01 (`new_questions_draft.csv`): finance questions on all three forms (GASB, FASB, for-profit), and survey areas not covered elsewhere (degrees and graduation rates by race, gender and Pell; residence; age; distance education; staff; admissions detail; credit hours; enrollment by major). Status `new`, checked against the codebook and the data (`add_finance_coverage.py`) | the conversation set, once approved |

## Columns

| Column | Meaning |
| --- | --- |
| `id` | `source:conversation:turn`, unique. |
| `source` | Where the question comes from (table above). |
| `conversation`, `turn` | The conversation (or case) and the turn's order in it. A run asks the turns in order, with the earlier turns as history. |
| `question` | What the user typed, as they typed it (misspellings kept). |
| `repeat` | `yes`: a question repeated within a conversation. It is run for context but never scored. |
| `held_out` | `yes`: for testing only. Don't tune instructions or dictionary rows on it. These are the 10 held-back conversations of the conversation set (27 turns). |
| `status` | `tested`: scored in the run named in `last_run`. `tested, not scored`: run but not scored (greetings, chart or display requests, questions due in Stage 7, repeated turns). `not run (all repeats)`: the conversation consists only of repeats, so the runner skips it. `approved`: the owner approved the expectation, but it hasn't been run yet; these rows are included from the next conversation run (step 3) on. `new`: drafted, waiting for review, and left out of every run. |
| `last_run`, `last_result` | The run that last graded the turn, and the grader's verdict. Question-set verdicts: `correct answer`, `correct decline`, `clarifying question`, `wrong reading`, or for unscored turns the kind that came back. Conversation-set verdicts: `pass` or `fail`. The runs are described below. |
| `is_correct` | **1** if the turn met its expectation, **0** if it didn't, **blank** if not scored. Derived from the grader's verdict: a correct answer or correct decline is 1; a wrong reading is 0; **a clarifying question is 1 only where `expect` allows `clarify`**, otherwise 0 (owner rule, 2026-12-01); a conversation turn is 1 on `pass`, 0 on `fail`. |
| `question_type` | The kind of question, using the app's operation names: `schools`, `rank`, `list`, `breakdown`, `group`, `split`, `count_schools`, `school_vs_group`, `define`, `data_exists`. `+ trend` is added when the question asks about several years. `a\|b` means either operation is acceptable. **`unclear`** where no record says what kind it is. Taken only from records, never guessed: the conversation set's `operation` and `years`; for the question set, `category` = trend; and the operation of the request behind a turn the grader marked correct. |
| `failure_reason` | For a turn with `is_correct` = 0, the reason recorded by grading: the reviewer's note (`docs/stage4/review.csv`, `why`), or the grader's own findings (the kind that came back against the kind expected, measure or schools not the expected ones; for a conversation turn, the failing checks). Blank where no reason is recorded. |
| `category` | Question set: `scored`, `trend` or `badly written` count in the score. `greeting`, `test`, `chart`, `context` and `display` are run but not scored. For `finance` and `coverage` rows: the topic (revenue sources, endowment, residence and so on), which doesn't affect grading. |
| `stage` | Question set only: the stage a question is due in. A question due after the stage being measured (`IPEDS_STAGE`, 6 for these runs) is reported but not scored. |
| `item` | Owner questions: the question-type number (44 to 49) from the plan. |
| `kind` | Badly written set: what makes the question badly written (misspelling, shorthand and so on). |
| `expect` | The kinds of reply that are right: `answer`, `clarify` (a clarifying question or a school picker), `decline`; `trend` means an answer over several years. Several kinds are joined with `\|`. Blank where none was recorded (unscored rows). On 31 question-set rows the kinds are listed in a different order, for example `decline\|answer`; the order has no meaning. It was left as it was, because rewriting it would break the carry-over of earlier manual grades (`scripts/carry_review.py` fingerprints every expectation). |
| `measures` | The measure IDs the request should use (`TABLE.VARIABLE`, or `rate:<name>`). `a\|b` means either; `;` separates measures that are all needed. Conversation set: `ID[COLUMN=code]` names a category row, and `ID?phrase` accepts that measure only when the page names it; ` || ` separates whole alternative lists (step 5.3: one net price total, or both kinds' totals together). A leading `*` (question set) describes a concept that a person judges. |
| `schools` | The UNITIDs the request should name (`;`-separated). |
| `groups` | The school groups the request should use (`;`-separated). Blank means no group: the national universe. |
| `note` | What is right or acceptable, in plain words. For the conversation set, this is the owner's draft expectation. |
| `operation` | Conversation set: the expected operation (`a\|b` either). |
| `schools_shown`, `years_shown`, `years` | Conversation set: each school or one combined figure; one year, each year, or a sum or average; and the release years (`2024-25`, or a range `2015-16..2024-25`). |
| `must_show`, `must_not` | Conversation set: phrases the page must or must not show (`;`-separated, any case; `a\|b` either). |
| `figures` | Conversation set: `label=value` figures that must appear in the table, each recorded from its own SQL query on the database (`scripts/conversation_figures.py`), not from the app's code. |
| `v1_expect` | Version 1's own expectation for an `eval` row (JSON), kept for reference. The version 2 graders don't read it. |

## The two runs whose results are recorded

| | `haiku_reading` | `haiku` |
| --- | --- | --- |
| What it evaluates | The question set: the `log`, `eval`, `owner`, `explore` and `bad` rows (246 turns run, 215 scored) | The conversation set: the 31 `conversation` conversations (83 turns, all scored) |
| When, model | 2026-12-01, morning; Claude Haiku (the app's default model), 4 workers, `IPEDS_STAGE=6` | 2026-12-01, evening; Claude Haiku, 4 workers |
| Where | `logs/stage4/haiku_reading/` (local, untracked); scorecard `docs/reports/stage4/scorecard_haiku_reading.csv` | `logs/conversations/haiku/` (local, untracked); scorecard `docs/reports/conversations/scorecard_haiku.csv` |
| How turns were scored | `scripts/stage4_grade.py`. The kind of reply is compared with `expect`. The measure and school IDs in the request are compared with `measures`, `schools` and `groups`, and a person's review in `docs/stage4/review.csv` overrides them (81 of its rows are for this run). **Figures were not checked** by this grader: neither against the database nor against NCES. The NCES and Yale benchmarks are separate scripts (`scripts/benchmarks.py`, `benchmarks_trend.py`) and are not reflected in these columns. | `scripts/conversation_grade.py`. Four checks: kind; the full request (operation, measures, schools, groups); the page (phrases, and **figures checked against the local database** through independent SQL queries, not against NCES); the table's shape. A turn passes when every check that applies passes. |
| Code it ran on | After the fields-of-study (CIP) change order (commit `d9c7806`) and the reading fix (recorded in commit `17c4ad7`). **Before** the start-up dictionary check (`b4a4c58`) and **before** the Issue 9 changes (indexes, the 20 s time limit, rates reading only the schools asked for: `2c6aa02`). Those later changes don't alter which figure an answer shows: the indexes and the rate change only speed it up, and the time limit stops only very slow queries. But no run on the current code has confirmed that. | The code committed as `2c6aa02`: it includes the fields-of-study change and the Issue 9 changes, but not the later grading changes, which are scoring only. |
| Database it ran on | The local database of that morning, built after the fields-of-study change. **The records don't say which published dataset revision it matches.** Revision `5713b16` was published the same day; whether before or after this run isn't recorded. It predates the Issue 9 indexes. | The local database with the dictionary of revision `d6283ea1…` (the `too slow` row included), before the full rebuild. It still had three indexes (completions, programs offered, employees); the published revision has two. Indexes don't change figures. |

## Which rows count when calculating accuracy

- **Count:** rows with `is_correct` = 0 or 1. Accuracy = the number of 1s ÷ the number of 0s and 1s.
- **Excluded** (`is_correct` blank):
  - not run: `not run (all repeats)`, `approved`, `new`;
  - not scored: `tested, not scored` (greetings, chart, display, context and test requests, questions due in Stage 7, repeated turns).
- **Held out** (`held_out` = yes): report these separately, as the test score. Leave them out of any figure used while tuning the app (the dev score). The 10 held-out conversations hold 27 turns.
- **Report the two runs separately:** they evaluate different things (single questions and short conversations, against long conversations), on different code.
- **Not the scorecard's own line.** The question-set scorecard's "right or acceptable" line counts every clarifying question as acceptable (owner decision 2026-11-25). `is_correct` counts one as correct only where the expectation allowed it (owner rule, 2026-12-01). So `is_correct` gives 145 of 159 on the full set where the scorecard gives 152 of 159. The 11 turns that differ in the question set (7 in the full set, 4 in the badly written set) are clarifying questions where `expect` doesn't list `clarify`.

## How to run and grade

```
.venv\Scripts\python.exe scripts/stage4_run.py --yes --model haiku           # the question set
IPEDS_STAGE=6 .venv\Scripts\python.exe scripts/stage4_grade.py <run>
.venv\Scripts\python.exe scripts/conversation_run.py --yes --model haiku     # the conversation set
.venv\Scripts\python.exe scripts/conversation_grade.py <run>
.venv\Scripts\python.exe scripts/conversation_figures.py                     # re-record the conversation set's figures
.venv\Scripts\python.exe docs/evaluation/make_questions.py                   # refresh the result columns by hand
```

Make one trial call before each full run.

**Result columns update themselves.** Each grader refreshes `status`, `last_run`, `last_result`, `is_correct`, `question_type` and `failure_reason` from the scorecard of the last run named on its command line (`scripts/evaluation.py`, `refresh`). So grade the run you want recorded last. Don't edit those columns by hand.

## Where it came from

`make_questions.py --rebuild-from-old-files` built the file once, from:
- `docs/test_questions.csv`;
- `docs/stage4/expectations.csv`;
- `docs/owner_questions.csv`;
- `page/explore.json`;
- `docs/stage5d/badly_written.csv`;
- `docs/conversations/conversation_set.csv`;
- version 1's `eval_set.py`.

A rebuild would lose later edits (the approved manual rows, the m03 expectation), so the script is kept only as a record. Those files stay until the owner retires them. From now on, edit the expectation columns of `questions.csv` itself. The check that the switch changed no score is in `docs/reports/EVALUATION_CONSOLIDATION.md`.
