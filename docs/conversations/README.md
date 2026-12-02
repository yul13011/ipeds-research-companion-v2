# Conversation test set (Part A, step 2)

Built 2026-12-01 from the owner's draft (`docs/reports/stage6/conversation_set_draft.csv`, 27 conversations; the seven conventions in `conversation_set_notes.md` approved Nov 29). Four conversations were added for Issue 10 (C28 to C31). That makes **31 conversations and 83 turns**.

## Files

| File | What it is |
| --- | --- |
| `conversation_set.csv` | The test set, one row per turn. Written by `make_set.py`; the `figures` column is written by `scripts/conversation_figures.py`. |
| `make_set.py` | Where the rows are edited. Rerun it, then rerun the figures script. |
| `scripts/conversation_figures.py` | Records each expected figure from its own SQL query on the database, never from the app's code. |
| `scripts/conversation_run.py` | Runs the set through the live path: `--yes --model haiku` (4 workers), with `--name` and `--split test` as options. Output goes to `logs/conversations/<name>/`. |
| `scripts/conversation_grade.py` | Grades runs: `conversation_grade.py haiku sonnet`. Writes `docs/reports/conversations/scorecard_<run>.csv`. |

## Columns

| Column | Meaning |
| --- | --- |
| `conv`, `turn` | Conversation and turn order. Each conversation is run with its history. |
| `split` | `dev`, or `test`: held back for testing only (10 conversations: C03, C06, C09, C12, C15, C18, C21, C24, C27, C30). Don't tune instructions or dictionary rows on the test conversations. |
| `expect` | `answer`, `ask` (a clarifying question or a school picker), `decline` or `partial`. "a or b" accepts either. |
| `operation` | The request's operation; `a\|b` accepts either. If blank, the request isn't graded. |
| `measures` | One item per measure, separated by `;`. Alternatives inside an item are separated by `\|`. Row codes are written as `C_A.CTOTALT[CIPCODE=11.01]`. `id?phrase` accepts that measure only when the page names it with the phrase (owner decision 2026-12-01: the student count for a "degrees" question, only when the page says so). |
| `schools` | UNITIDs, named or added to a group (`plus_schools`), as an exact set. |
| `groups` | Group names, as an exact set. Blank means no group (the national universe). |
| `schools_shown` | `each` (each school shown) or `combined` (one figure for the group). Read from the table. |
| `years_shown` | `one`, `each` (one point per year), `sum` or `average` (a figure over the range). Read from the table. |
| `years` | Release years: `2024-25`, or a range `2015-16..2024-25`. Release 2024-25 holds degrees awarded from July 2023 to June 2024 and fall 2024 enrollment. |
| `must_show` / `must_not` | Phrases the page must or must not show, separated by `;`, in any case. The page means the table, "Interpreted as", the message, the summary, options and offers. |
| `figures` | `label=value` pairs. Each value must appear in the table; `a\|b` accepts either form. |
| `review` | What the owner's draft expects, in plain words, for manual review of what the automatic checks can't see. |

## Grading

A turn passes when each check that applies passes:
- **kind**;
- **request**: operation, measures, schools, groups;
- **page**: phrases and figures;
- **shape**: schools and years shown.

A conversation passes when all its turns pass.

The checks follow the current request format. Changes A, B and C will add `schools_shown` and `years_shown` to the request. When they do, the request check will also compare those two dimensions; the shape check on the page stays.

## Known gaps the set expects to fail until they are fixed

- **C01.4:** there is no group row for "universities that award research doctorates" (HDEGOFR1 = 11 or 12; convention 1). This needs a `school_groups.csv` row, a change order.
- **C27:** Yale's computer science awards are under 11.01, not 11.07. This needs change C or the subjects list.
- **C29, C30, C31:** a sum or average over years, and switching between combined and each school. This needs change A with the two dimensions.
