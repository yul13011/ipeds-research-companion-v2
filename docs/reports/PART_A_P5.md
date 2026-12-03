# Part A, P5: the Stop button, "How I got this answer", the tester link, the log columns, and feedback

Date: 2026-12-02. **Not committed. Not deployed** (the new `terms.csv` rows are in the end-of-Part-A batch). Stop for review.

## Decisions from the P4 review (recorded in `dictionary/DECISIONS.md`)

1. **Prompt size:** the 2,500-word limit stays. The audit (rules that code or the dictionary can enforce after the model replies) happens **before P6**, with two runs. It isn't done yet.
2. **bw42:** graded "acceptable answer" (not right) in `docs/stage4/review.csv`.
3. **b13.2:** "simple average" and "mean of the schools' percentages" are accepted (`docs/evaluation/add_about_questions.py`, in must_show).
4. **The baseline worktree** and its database copy are removed, including `.git/worktrees/baseline`.

## What was built

| Part | What | Where |
| --- | --- | --- |
| **Worker thread** | A question or button runs on its own thread, on a **copy** of the conversation. The page checks every 0.25 s and draws the steps with their timings in an `st.status` panel. The thread never calls Streamlit. A rerun while it runs (any click) finds the same job and carries on. | `page/ui.py` `start_job`, `run_pending`, `draw_steps` |
| **Stop** | The Stop button sets the job's stop event. A data query stops within milliseconds: the SQLite progress handler that enforces the time limit also checks the event (`answer.stop_on`). A model call in flight finishes; its result is dropped and the log line says `stopped`. | `path/answer.py` `stop_on`, `timed`; `path/log.py` `Log(stop=…)` |
| **A stopped turn** | Shows one line ("Stopped. Nothing from that question was kept…") and leaves the conversation memory as it was: the job's copy is never adopted. | `page/ui.py` `finish_job` |
| **"How I got this answer"** | When the answer comes, the steps fold into an expander under it, kept in the transcript. It lists, in plain words and labels only: what the search found (counts and the three closest figures); any search the model made; how the question was read (operation, figure, schools or group, year, schools shown, years shown); the data read (table title and period); whether every year asked for is in the data; the rows found; look-around; the time limit; the number check on the model's short note; and the time. A decline gets the same trace, plus "Not answered from the data". A button gets it without the search line. | `path/answer.py` `trace`; `terms.csv` messages `trace …`; `page/ui.py` `render_trace` |
| **(a) Tester link** | `?tester=<code>` matching `IPEDS_V2_TESTER_CODE` makes the session "owner" for the whole session; otherwise "user". Locally every session is "owner". The code is compared in constant time, removed from the address bar on the first run, and never logged or shown. | `page/ui.py` `who_for`, `set_who`; `config.TESTER_CODE`, `config.HOSTED` |
| **(b) Question log** | Every log line carries `question_id` (8 characters) and `who`. In the sheet, columns are **matched by name**. Your "who" column is used where it is, the missing columns are added at the far right, only the new header cells are written, and filled rows never change. `interpreted_as`, `n_rows`, `had_value` and `app_version` were already in the row (since 2026-11-27); they now land under their own names wherever they sit. | `path/log.py` `sheet_values`, `extended`, `open_sheet`, `to_sheet` |
| **(c) Feedback** | Thumbs up or down under each answer (`st.feedback`), then an optional comment box. "Send feedback about the app" sits in an expander at the bottom of every page. Rows go to a new **feedback** tab (made on its first row): time, question id, who, question, interpreted_as, rating, comment, app_version. They are also kept on disk in `feedback.jsonl`. No name or email is asked. The limit is **20 rows per session** (provisional; see below). | `page/ui.py` `render_feedback`, `send_feedback`, `render_app_feedback`; `path/log.py` `Log.feedback` |

Page wording is in `page/wording.json`: Working…, Stop, the trace title, and the feedback prompts. The path's messages are in `terms.csv`: the 18 `trace …` rows and `stopped`. The terms table was reloaded with the fast build (`--table terms`).

### What your sheet's current header means

The old code wrote rows by position and refused a header that wasn't exactly its 12 or 16 columns. Your header has "who" after them, so the old code would have refused it. The new code reads the header by name:

| Your header | What P5 writes into row 1 | Where the values go |
| --- | --- | --- |
| first 12 + `who` | `interpreted_as`, `n_rows`, `had_value`, `app_version`, `question_id`, from column N | each under its own name |
| all 16 + `who` | `question_id` in column R | each under its own name |

## Tests

- **New:** `tests/test_p5.py`, 12 tests:
  - **The tester link:** local sessions, a wrong code, the right code, no code set.
  - **The log:** question id and who in every line; a question finished after Stop is logged as `stopped`; feedback rows, their columns, and the limit per session.
  - **Stop:**
    - the stop event stops a never-ending query within 1 s, and the connection still works;
    - Stop during the model call leaves the conversation unchanged, and the late result is logged `stopped` and not adopted;
    - a finished turn keeps its id, steps and trace.
  - **The trace:**
    - an answer shows the search, the reading, the data read, the years, the rows and the time, with no table or variable names;
    - a decline gets its own trace;
    - a button gets one without the search line.
  - **The page** (Streamlit's test runner):
    - an answer has its trace expander and the app feedback box, and no Stop button is left behind;
    - on the "host", the right tester code makes the session owner, a guessed one makes it user, the code leaves the address and never appears in any log.
- **Updated:** `tests/test_launch.py` sheet tests, for name-matched headers. Your two header shapes are tested (12 + who, 16 + who), as are a full header (nothing written), an empty one, and a foreign one (refused). Also tested: values landing under their own names, and the feedback tab being made with its columns.
- **Full suite:** 500 tests, all pass (486 after P4, plus 12 in `test_p5.py` and 2 sheet tests; 7.5 minutes).
- **In the browser:** the page loads with no errors. `?tester=abc` is cleared from the address bar. The "Send feedback about the app" box opens at the bottom. I didn't ask a live question, which would cost an API call; the page tests run the question flow with saved replies.

## Line counts and prompt size

- **Question path** (`path/`): 4,809 lines (+136 since P4): `stop_on`, `trace`, `message`.
- **Page** (`page/ui.py`): 458 lines (+135): the worker thread, Stop, the trace, feedback, the tester link. `path/log.py` gains the feedback tab and name matching.
- **Instructions:** 1,560 words, unchanged. **Prompt for the test question** (`meta["prompt_words"]`): **2,496 against the 2,500 limit**, unchanged; P5 adds nothing to the prompt.

## Render steps

**The setting** (Environment, **Save only**):
- `IPEDS_V2_TESTER_CODE` = a code of your choosing, as a secret. Your tester link is then `https://<the app's address>/?tester=<code>`. Bookmark it. The code disappears from the address bar once the page opens.
- Optional settings, with defaults if not set:
  - `IPEDS_V2_FEEDBACK_WORKSHEET`, default `feedback`;
  - `IPEDS_V2_FEEDBACK_PER_SESSION`, default `20`.
- Nothing to do for the feedback tab. The service account already edits the sheet, so the tab is made on the first feedback row.

**The deploy order, with the end-of-Part-A dataset revision** (all dictionary changes from P1 to P5 in one revision, before P6's runs; `UPDATING.md` has the details):
1. **Here:** a full rebuild, `.venv\Scripts\python.exe build/build_dictionary.py --full` (about 30 minutes), then the full test suite.
2. **Publish:** `.venv\Scripts\python.exe scripts/publish_dataset.py`. Write down the new commit id, and the old one (the current `IPEDS_V2_DATASET_REVISION`).
3. **Environment, Save only:** set `IPEDS_V2_DATASET_REVISION` to the new id, and `IPEDS_V2_TESTER_CODE` (both in one Save).
4. **Shell:** `df -h /var/data` should show at least 4G free.
5. **Push the code** to `main`, on your say-so and after the history check for keys, logs and data. Auto-Deploy starts the deploy.
6. **Logs:** `downloading …`, `downloaded 3.4x GB`, `index ready`, then Live. If you see `NOT STARTING: the database does not match the dictionary`, the revision and the code don't match; the old deploy keeps serving.
7. **Check:**
   - Open the tester link and ask one question. Expect the steps and a Stop button while it works, then "How I got this answer" under the answer.
   - Click a thumb and send a short comment.
   - In the sheet: the questions tab has the new row with `who` = owner and a `question_id`; the feedback tab exists with your rows and the same `question_id`.
   - Open the plain address in a private window and ask one question: `who` = user.
8. **After a few days,** remove the old revision's folder (`UPDATING.md`, step 7 there).

`UPDATING.md`'s settings table and hosted-log section now list the three P5 settings and the feedback tab.

## For your review

1. **The feedback limit:** 20 rows per session (thumbs and comments count the same). You asked for a limit without a number. Change it with `IPEDS_V2_FEEDBACK_PER_SESSION`, or tell me a number for the default.
2. **Thumbs under declines:** they show under every turn with a question id, declines included, but not under a stopped turn. Say if you want them under answers only.
3. **A stopped turn in the transcript:** it shows a one-line "Stopped" message. The alternative is to show nothing.
4. **Before P6:** the prompt audit (decision 1), with two runs. After that, the end-of-Part-A dataset revision and the deploy above.
