# Evaluation: one file

`questions.csv` holds every question the evaluation runs use, one row per turn, with its expectation and its latest result (owner request, 2026-12-01). The run scripts and graders read only this file, through `scripts/evaluation.py`. Version 1's evaluation questions are copied in, so nothing reads `..\agent-redesign` any more.

## Sources

| `source` | What it is | Run by |
| --- | --- | --- |
| `log` | Real users' questions from version 1's log, by conversation | `scripts/stage4_run.py` (the question set) |
| `eval` | Version 1's evaluation set (`eval_set.py`); its own expectation is kept as JSON in `v1_expect` | the question set |
| `owner` | The owner's questions for question types 44 to 49 (`item`) | the question set |
| `explore` | The page's example questions not asked elsewhere | the question set |
| `bad` | The badly written set (`kind`: misspelling, shorthand and so on) | the question set |
| `conversation` | The conversation test set (Part A step 2) | `scripts/conversation_run.py` |
| `manual` | The owner's manual-testing questions (`manual_testing_notes.md`); expectations approved 2026-12-01 | `scripts/conversation_run.py`, with the conversation set, from step 3 on |

## Columns

| Column | Meaning |
| --- | --- |
| `id` | `source:conversation:turn`. |
| `conversation`, `turn` | The conversation (or case) and its turn order. Turns run in order, with history. |
| `repeat` | `yes`: a repeated question, run for context but not scored. A conversation made only of repeats is skipped. |
| `held_out` | `yes`: for testing only. Don't tune instructions or dictionary rows on it. These are the 10 held-back conversations of the conversation set. |
| `status` | `tested`: scored in the latest run. `tested, not scored`: run, but not scored (greetings, questions due in Stage 7, repeated turns). `not run (all repeats)`. `approved`: expectation approved, not run yet. `new`: drafted, waiting for the owner's review, and left out of every run until the status changes. |
| `last_run`, `last_result` | The run that last graded the turn and its result. The question set's runs are under `logs/stage4/<run>`, with scores such as `correct answer` or `wrong reading`. Conversation runs are under `logs/conversations/<run>`, with `pass` or `fail`. |
| `category`, `stage`, `item`, `kind` | The question set's grading columns, as in the former `docs/stage4/expectations.csv`. |
| `expect`, `measures`, `schools`, `groups`, `note` | The expectation: what should come back, the measure IDs, school UNITIDs and groups. The note says what is right or acceptable. |
| `operation`, `schools_shown`, `years_shown`, `years`, `must_show`, `must_not`, `figures` | The conversation set's extra checks (see `docs/conversations/README.md`). |
| `v1_expect` | Version 1's own expectation for an `eval` row (JSON), kept for reference. |

## How to run and grade

```
.venv\Scripts\python.exe scripts/stage4_run.py --yes --model haiku           # the question set
IPEDS_STAGE=6 .venv\Scripts\python.exe scripts/stage4_grade.py <run>
.venv\Scripts\python.exe scripts/conversation_run.py --yes --model haiku     # the conversation set
.venv\Scripts\python.exe scripts/conversation_grade.py <run>
.venv\Scripts\python.exe scripts/conversation_figures.py                     # re-record the conversation set's figures
```

Make one trial call before each full run. After grading, update `last_run` and `last_result` for the rows the run scored.

## Where it came from

`make_questions.py` built the file once, from:
- `docs/test_questions.csv`;
- `docs/stage4/expectations.csv`;
- `docs/owner_questions.csv`;
- `page/explore.json`;
- `docs/stage5d/badly_written.csv`;
- `docs/conversations/conversation_set.csv`;
- version 1's `eval_set.py`.

Those files stay until the owner retires them. From now on, edit `questions.csv` itself. The check that the switch changed no score is in `docs/reports/EVALUATION_CONSOLIDATION.md`.
