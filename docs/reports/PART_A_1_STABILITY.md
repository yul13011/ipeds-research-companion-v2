# Part A, step 1: stability (Issue 9)

Date: 2026-12-01. Work order: `docs/V3_PROPOSAL.md` Part A, section 6, step 1; manual-testing Issue 9.
Status: built and tested locally. **Not deployed. Not committed.** Waiting for the owner's go before step 2 (the conversation test set).

## What was slow

The question: "number of computer science bachelor's degrees in the past 10 years in all universities". It was timed locally with a saved reply (no model call), so only the app's own steps count. The request was: total awards, CIP 11.07 and bachelor's, the national universe, the last 10 years.

| Step | Before | After |
| --- | --- | --- |
| Data queries (10 years of completions, C_A) | 89.5 s | 0.5 s |
| Shortlist search index (built once when the app starts; the host builds it before "index ready") | 3.5 s | same |
| Whole turn, without the model | 93 s | about 1 s once the app is running |

**Why:** completions (C_A) has 16.2 million rows, about 1.6 million a year. The only index was on school and year. A national query names no schools, so every year's query read the whole table: about 9 s a year locally. The hosted service has 0.5 CPU, so it was probably several minutes there. That matches the freeze in Issue 9.

The answer itself was right, just slow: 15,637 in 2015-16 rising to 44,376 in 2024-25. It still counts CIP 11.07 only (Issue 8; the subjects list and change C deal with that).

## What was built

1. **Indexes on the large tables** (`build/build_dictionary.py`, `build_query_indexes`, 25 lines). Every table with 2 million rows or more that has category rows in `category_codes.csv` gets an index on year plus its category columns. The column with the most codes comes first. The threshold is `config.INDEX_ROWS`.
   - Three tables qualify: completions (C_A: field, award level, first or second major), programs offered (CDEP: field) and employees by category (EAP).
   - The index uses exactly the expressions the fetch step filters on, so the queries didn't have to change. A test checks that the field query really uses the index.
   - The step runs at the end of every dictionary build, fast or full. If nothing changed it costs nothing. It rebuilds an index when a table's columns change and drops one when a table falls under the threshold.
2. **A time limit on data queries** (`path/answer.py`, `timed`, 14 lines): 20 s per answer, set by `config.QUERY_SECONDS` (environment variable `IPEDS_QUERY_SECONDS`).
   - SQLite checks the clock while a query runs and stops it once the limit has passed. The connection stays usable.
   - The user sees a new `terms.csv` message row, `too slow`: "This question needs more data than I can read in 20 seconds, so I stopped it. Try fewer years, a single year, or a smaller group of schools."
   - The request is kept in the conversation, so "just 2024-25" can narrow it. The log row's outcome is `too_slow`.
3. **Rates for named schools read only those schools** (`path/fetch.py`, 4 lines changed). I found this while checking which question-set turns might hit the new limit.
   - A computed rate, such as core expenses per FTE student, read every school's counts for each school and year, then kept the schools that were asked for.
   - It now asks only for those schools. The figures are the same, and a test checks this.
   - "Compare these same institutions on their ten-year trends for expenditure" (six schools, from the last question-set run) went from 13.3 s to 1.2 s. Without this fix, the time limit would probably have stopped that question on the host.

No convention is in code. The message wording is a dictionary row. The two settings are performance settings in `config.py`, next to the model-call limit. Decisions are logged in `dictionary/DECISIONS.md` (2026-12-01, stability).

## Does this need a new dataset revision? Yes.

The host reads the downloaded database as it is. Two things changed in it:
- the indexes;
- the new `terms.csv` row. Since 2026-12-01, `serve.py` refuses to start when the deployed dictionary doesn't match the one the database was built from.

So the code can't be deployed on the current revision (5713b16). Order:
1. Full rebuild (`build_dictionary.py --full`), which the cadence rule requires before a push anyway.
2. `scripts/publish_dataset.py`.
3. Set the new revision.
4. Deploy (owner).

**Disk space: please check before publishing.** The database grows from 3.27 GB to 3.75 GB (3.04 to 3.49 GiB). The Render disk is 4 GB and also holds the logs at `/var/data/v2/logs`.
- The download streams to a `.part` file and renames it, so it needs no second copy.
- But the old revision's folder must be removed first (`UPDATING.md`, switch steps).
- My estimate of each index's share: C_A about 360 MB, EAP about 70 MB, CDEP about 45 MB.
- If space is too tight, EAP's index can be left out by raising `INDEX_ROWS` to 3.1 million. That is a one-line change with no effect on the completions questions.
- Please check `df -h /var/data` in the Render shell.

## Index sizes and leaner options (owner request, 2026-12-01)

Measured on the local database (log: `logs/issue9_index_sizes.log`).
- **Size:** each index was dropped and the space it freed was counted.
- **Variants:** each leaner completions index was built on its own and then removed. All three original indexes were restored afterwards.
- **Timings:** best of two, warm cache. A cold first read is much slower: the same question took 89 s cold without an index, against 20 s warm. The host also has 0.5 CPU, so the gaps there are larger.

| Index | Size |
| --- | --- |
| Completions, C_A (year, field, award level, major) | 366 MB |
| Employees, EAP (year, three category columns) | 72 MB |
| Programs offered, CDEP (year, field) | 43 MB |
| **All three** | **481 MB** (database 3.27 → 3.75 GB) |

Speed of each option on the two questions. "Slow question" is CS bachelor's degrees, 10 years, national. The six-school trend is core expenses per FTE.

| Option | Extra size | Database | Slow question | Six-school trend |
| --- | --- | --- | --- | --- |
| No indexes | 0 | 3.27 GB | 20.2 s warm (89 s cold) | 0.56 s |
| All three, as built | 481 MB | 3.75 GB | 0.40 s | 0.54 s |
| C_A and CDEP only (no EAP) | 409 MB | 3.68 GB | 0.40 s | 0.54 s |
| C_A on year, field, award level; CDEP | 376 MB | 3.65 GB | 0.49 s | 0.69 s |
| C_A on year and field only; CDEP | 333 MB | 3.60 GB | 0.77 s | 0.73 s |
| C_A on field only (no year); CDEP | 284 MB | 3.55 GB | 1.02 s | 0.83 s |

What this shows:
- **The six-school trend doesn't depend on any index.** Its speed-up came from the code fix: a rate now reads only the schools asked for. It stays fast with every option, including no indexes.
- **EAP's index isn't needed for speed.** A national employee query takes 0.12 s a year without it. Leaving it out saves 72 MB at no cost to either question.
- **Every leaner C_A index keeps the slow question to about 1 s or less.** The smallest, on field only, saves another 125 MB against the full C_A index.
- CDEP's index matters for program questions: 1.19 s a year without it, 0.17 s with it.
- **Even the leanest set adds 284 MB.** That uses most of the low end of the 0.4 to 0.9 GB margin measured at 3.27 GB.

**My recommendation:** C_A and CDEP only, plus a bigger disk if Render allows it cheaply. If the disk stays at 4 GB, use the leanest set (C_A on field only, plus CDEP: 3.55 GB). Either option is a small change to the build rule: the size threshold for EAP, and the index's column list for the leanest set. That change goes in when you decide, with a test, before the full rebuild.

## Tests

- New file `tests/test_stability.py`, 10 tests:
  - the time limit stops a never-ending query, and the connection still works;
  - a fast step returns its result, and other database errors are still raised;
  - indexes go to large tables only, with the most varied column first, and are rebuilt or dropped as the dictionary changes;
  - C_A and CDEP are indexed, and the field query's plan uses the index;
  - **the Issue 9 question with a 10-second budget**, with the 2024-25 figure checked against an independent query;
  - past the limit, the user gets the narrowing message, the request is kept, and the log says `too_slow`;
  - a rate for two named schools gives the same figures as reading every school.
- Full suite: see "Test results" below.
- No test calls the API or writes to a shared log.

## Test results

- Full suite: **422 tests, all passed** (360 s; log in `logs/issue9_tests2.log`).
- The dictionary build was run on the fast path (`build_dictionary.py`, 48 s, which included building the indexes). The full rebuild (`--full`) hasn't been run yet. It is required before the dataset is published.
- No question-set run: the instruction prompt and the model's part didn't change. Instead, the slowest data steps from the last run (`haiku_reading`) were timed again without the model. All are now under 3 s locally.

## Line counts

- Question path (`path/`): 4,259 lines (+18: `timed` and the slow-answer branch in `answer.py`; `fetch.py` changed lines only).
- Build: +32 in `build/build_dictionary.py`.
- Instruction prompt: unchanged (no prompt change in this step).

## Not done in this step (planned for step 3, the proposal)

- **The Stop button and progress panel.** The time limit is the safety net. Stopping a model call or a query from the page needs the page to run the question in the background. That design goes in step 3.
- **Not measured on the host.** Local timings only. Once the new revision is deployed, the Issue 9 question should be tried on the live app. Expect a few seconds: the 0.5-CPU host has been about 2 to 4 times slower than this computer.

## Owner decisions (2026-12-01, recorded in `DECISIONS.md`)

1. The 20 s limit: approved.
2. 3.75 GB is too tight. The owner chooses between a bigger disk and smaller indexes, using the table above. **Still open.**
3. The message wording: approved.
4. Publish before step 4, once the disk question is settled. No full rebuild until then.
