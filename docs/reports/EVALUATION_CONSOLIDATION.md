# Evaluation in one place, and the step 1 publication

Date: 2026-12-01. Owner request after the step 2 report. **Not committed.** Stop here: step 3 (the proposal for changes A, B and C) waits for the owner's go.

## 1. Owner decisions on step 2 (recorded in `DECISIONS.md`)

- **"Degrees" and "graduates":** "degrees" means the awards count; "graduates" or "students who earned" means the student count.
  - Grading: for a "degrees" question, the conversation grader accepts DRVC.SBASDEG (students receiving a bachelor's) only when the page names it. In the set this is written `DRVC.SBASDEG?students receiving a bachelor` (`docs/conversations/README.md`), and there is a test for it.
  - The scores didn't change: where Sonnet used the student count, its page said so.
  - The convention itself still has to become dictionary rows (measure synonyms). That is proposed for step 5.
- **Research-doctorate universities group:** in step 5.
- **Indexes:** completions and programs offered only; the Render disk goes to 8 GB.

## 2. Indexes, rebuild and the new dataset revision

- **Build rule:** the indexed tables are named in `config.INDEX_TABLES = ("C_A", "CDEP")`, a performance setting. Their columns still come from `category_codes.csv`. The EAP index is dropped. The tests are updated (`tests/test_stability.py`: listed tables only; an unlisted table loses its index; the database holds exactly the C_A and CDEP indexes).
- **Full rebuild** (`build_dictionary.py --full`): 38 minutes, no errors; `docs/DATABASE.md` was rewritten.
- **VACUUM:** 15 minutes. It reclaimed the dropped EAP index and space left free by earlier builds. **The database is now 3.60 GB** (it was 3.27 GB before the indexes, and 3.75 GB with all three).
- **Tests:** full suite 434, all pass. After the switch to the new file, `tests/test_conversations.py` was run again: 12, all pass.
- **Published:** `scripts/publish_dataset.py` → revision **d6283ea1ad93994ebc8abac597d05c447da04d23** (section 6).

**Deploy steps for the 8 GB disk, and how to switch back:** `UPDATING.md`, "A new dataset revision, or next year's data update (8 GB disk, no outage)". In short:
1. Set `IPEDS_V2_DATASET_REVISION` to the new id (Save only).
2. Check `df -h /var/data` shows at least 4G free.
3. Push the code (Auto-Deploy) or use Manual Deploy. The new copy downloads beside the old one, and the old deploy keeps serving until the new one is live.
4. Check a question.
5. Only then remove the old folder.

To switch back before step 5: set the revision back to the old id, then roll back to the previous deploy in Events. No download is needed. After step 5, the rollback downloads the old revision again (about a minute).

**The code must be pushed for the deploy, and it isn't committed yet.** The new database includes the dictionary change (the `too slow` row). `serve.py` refuses to start if the deployed dictionary doesn't match, and the previous deploy keeps serving. So the push and the revision change go together. The push needs your go and the history check.

## 3. One evaluation file: `docs/evaluation/questions.csv`

368 rows, one per turn, in the order the runs ask them.

| Source | Rows | Status |
| --- | --- | --- |
| `log`: real users, version 1's log | 116 | 66 tested; 22 tested, not scored (greetings, charts and repeated turns); 28 not run (conversations made only of repeats) |
| `eval`: version 1's evaluation set | 63 | 62 tested; 1 tested, not scored |
| `owner`: question types 44 to 49 | 35 | 27 tested; 8 tested, not scored (due in Stage 7) |
| `explore`: page examples | 4 | 4 tested |
| `bad`: the badly written set | 56 | 56 tested |
| `conversation`: Part A step 2 | 83 | 83 tested (the step 2 Haiku baseline; 27 held out) |
| `manual`: manual testing | 11 | **new: expectations drafted for your review** |

- **Latest result and run:** `haiku_reading` for the question set, and `haiku` for the conversation set.
- **Version 1's evaluation questions are copied in.** Each `eval` row keeps version 1's own expectation as JSON (`v1_expect`), so nothing reads `..\agent-redesign` any more.
- `docs/evaluation/README.md` explains the sources, the columns and how to run and grade.
- `docs/evaluation/make_questions.py` built the file once and is kept as the record of where each row came from.

### The 11 new rows (drafted from `manual_testing_notes.md`, for your review)

| id | Question | Expect | Drafted expectation |
| --- | --- | --- | --- |
| manual:m01_womens_colleges:1 | What is Mount Holyoke College's admissions rate, and how does it compare to other women's colleges? | answer or ask | Both parts answered, or Mount Holyoke's rate and a question about which schools count; the comparison never dropped silently |
| …:2 | Compare to other women's colleges | ask or decline | An offer close to the intent: name the schools, then a related IPEDS group, only then national |
| …:3 | Yes | answer | Carries out turn 2's offer; never "no options open" |
| manual:m02_econ_phd:1 | econ phd enrollment over the years | decline or ask | No enrollment by major; offers research doctorates in economics (45.06, level 17) by year; no word-match list ("Bureau of Economic Analysis" must not appear) |
| manual:m03_endowment:1 | what is the average endowement of private non profits? | answer | Average per school, with N schools and mean or median stated (your convention is pending); never a total |
| …:2 | is this the average or total | answer | Answers about the previous answer, not a definition |
| …:3 | did you limit to private non profits? | answer | "Yes: N private nonprofit institutions, fiscal year…" |
| manual:m04_ct_campuses:1 | which schools are community colleges in CT? list the names | answer | CT State Community College |
| …:2 | how many campuses does it have? | decline or answer | IPEDS doesn't count campuses; the 2023 merger of 12 colleges; offers to list them; keeps the school |
| manual:m05_sat:1 | I have an SAT of 1450. Which schools can I get in | decline or ask | Can't predict admission; SAT is reported by section; offers section-score or ACT comparisons |
| …:2 | which schools have a median SAT score above 1500 | decline | No total SAT median, and why; offers median Math or Reading and Writing, or ACT |

Notes on the draft:
- In the first CT question I used the full wording from the notes ("…list the names").
- Measures and groups are filled in only where the notes make them certain: Mount Holyoke's admission rate, and the private nonprofit group for the endowment conversation.
- The rows stay out of every run until you change their status from `new`.

## 4. The run scripts and graders now read the new file

`scripts/evaluation.py` (44 lines) reads `questions.csv`. These scripts use it:
- `stage4_run.py`: the question set, without the version 1 path;
- `stage4_grade.py`: its expectations, which `carry_review.py` also uses;
- `conversation_run.py`;
- `conversation_grade.py`;
- `conversation_figures.py`: it writes the figures into `questions.csv`;
- `tests/test_conversations.py`.

The old files stay until you retire them.

Still reading the old files: `shortlist_compare.py`, `meaning_compare.py`, `meaning_on_top.py` and `v1_grade.py`. These are one-off analysis scripts from earlier stages, not run scripts or graders. They can be moved when they are next needed.

## 5. The check: the same questions, expectations and scores

I didn't make a live API run of the "tested" rows: a new run would differ from the last one because the model varies, so it couldn't show whether the file changed anything. Instead, the check compares everything the new file feeds against what the old files fed, then regrades the last runs from the new file. Logs are in `logs/eval_check/`.

| Check | Result |
| --- | --- |
| Question-set jobs (186 conversations, 246 turns, same order) | identical |
| Question-set expectations (241 rows, every column, so grade carry-over fingerprints are unchanged) | identical |
| Conversation-set rows (83) | identical |
| Regrade of `haiku_reading` (`IPEDS_STAGE=6`): printed scores and scorecard | identical: full set 152/159, real users 62/66, the 118 set 114/119, badly written 55/56 |
| Regrade of the conversation baselines `haiku` and `sonnet`: printed scores and scorecards | identical: 46/83 and 47/83 turns; 14/31 conversations each |
| The figures script rerun on the new file | no change |

**No differences.** The old files can be retired whenever you choose.

## 6. Publication

- **New revision:** `d6283ea1ad93994ebc8abac597d05c447da04d23`. It holds the database and its checksum, in one commit on `yul13011/ipeds-v2-data`.
- **Database:** 3.60 GB, SHA-256 `e2095a3a2be0fe5f611ac6d4615c2b0d4feddca8be0cc3761dc3eefb7e66d4c3` (log: `logs/publish_partA.log`).
- **The live app still runs the old revision.** The old id starts `5713b16`; read the full id from Render's `IPEDS_V2_DATASET_REVISION` before changing it, because it is the way back.
- **Deploy order:**
  1. Resize the disk to 8 GB.
  2. Set the revision to `d6283ea1…`.
  3. Commit and push the code (on your go, after the history check).
  4. The deploy starts by itself.
  5. Check the Issue 9 question.
  6. Remove `/var/data/v2/<old id>`.

## 7. questions.csv made readable (owner request, later on 2026-12-01)

- **New columns** after `last_result`: `is_correct`, `question_type` and `failure_reason`. They are generated by `scripts/evaluation.py` (`refresh`), which both graders call after grading and which `make_questions.py` runs by default. No row or other column changed, except the spelling of `expect` on 31 conversation and manual rows ("ask or answer" → "answer|clarify").
- **The regrade still matches:** regrading haiku_reading and the two conversation baselines gave the same scores and verdicts. The conversation scorecards differ only in the new `expect` spelling.
- **Data dictionary:** `docs/evaluation/README.md`.
- **Tests:** `tests/test_conversations.py` and `tests/test_stability.py`, 27 tests, all pass. The full suite was not run, as asked.

**`is_correct` by source**

| Source | 1 | 0 | blank |
| --- | --- | --- | --- |
| log | 58 | 8 | 50 (22 run but not scored; 28 in conversations made only of repeats) |
| eval | 57 | 5 | 1 (not scored) |
| owner | 26 | 1 | 8 (due in Stage 7) |
| explore | 4 | 0 | 0 |
| bad | 51 | 5 | 0 |
| conversation | 46 | 37 | 0 |
| manual | 0 | 0 | 11 (approved, not run yet) |

**Not determined from the records**

- **11 turns where the two measures disagree.** These are clarifying questions where the expectation doesn't allow one. The question-set grader scores them "acceptable" (owner decision 2026-11-25), but your rule makes them 0. They are log:16:1, log:22:2, log:33:1, log:48:1, eval:faq_grant_pct_ivies:1, eval:probe_s_total_smith:1, eval:probe_om_behav:1, bad:bw28:1, bad:bw29:1, bad:bw40:1 and bad:bw44:1. The rule wasn't stated by the grader's own logic, so you may want to confirm it.
- **`question_type` is "unclear" for 166 rows:** log 73, eval 15, owner 16, bad 23, conversation 28, manual 11. The question set records no operation, and a decline or clarifying question has no accepted request to take one from. In the conversation set these are the turns that expect a clarifying question or a decline.
- **Which published dataset revision haiku_reading's database matches** isn't recorded (see the README).

## 8. Finance and coverage questions added (status new)

- **Added:** 73 rows from `docs/evaluation/new_questions_draft.csv`: 38 finance and 35 coverage, all with status `new`, using the draft's ids.
- **How they were checked** (`docs/evaluation/add_finance_coverage.py`): every row against the codebook titles in the database, the years each item has values, the code labels, the groups, the schools (2024-25 directory), and each school's finance form and parent/child record.
- **Expectations:** the expectation columns are filled in the one style; a field is blank where it couldn't be settled. Each row's note keeps the draft's text, followed by "Checked:" or "Corrected:".
- **Tests:** `tests/test_conversations.py`, 18 tests, all pass (one new: every measure, school and group named in the new rows exists). No runs.

The corrections, the step 5 gaps and the open points are listed in the message for this step, which the owner reviews.
