# Step 5, parts 5.1 and 5.2: shortlist tidying, codes in the prompt, two prompt limits

Date: 2026-12-03. **Not committed. Not pushed. Not deployed.** Stop for review. No dataset revision is needed: the changes are in code and one `terms.csv` row.

Read with CLAUDE.md, `docs/reports/PART_A_STEP5_DIAGNOSIS.md` and `dictionary/DECISIONS.md` (sections "step 5.1 built" and "step 5.2 built", 2026-12-03).

## 1. What was built

**5.1, shortlist tidying (approved 2026-12-03, with the 8 st5 rows).** All in `path/shortlist.py`; no prompt words.
- **Earlier-year copies are one entry.** A copy (`own_column` names another column; 295 copies) is never listed. When the search, a term or a table brings one, its own column is listed instead. The request's year still picks the column.
- **The FLAGS admin variables stay off the shortlist.** This is a new `terms.csv` setting, "tables kept off the shortlist". It covers 134 measures.
- **Code labels are a third search field.** They count half as much as a description match. Missing-value codes are left out. So are columns with more than 100 labels (counties, metro areas, systems, conferences, CIP codes).
- **Results on the owner's test words:**
  - "test blind", "quarter system", "legacy" and the test-optional questions now list the right measure in the top five.
  - "Jesuit" is not an IPEDS label, so the search can't find it. Roman Catholic is already a school group.

**5.2, codes in the prompt.**
- **Codes on the shortlist.** A coded school characteristic on the shortlist shows its codes, for example `codes: 1 Required to be considered for admission; 5 Not required for admission, but considered if submitted (Test Optional); 3 … (Test Blind)`.
  - Past 15 codes, it shows 15 and "(and N more)".
  - Codes whose labels share a word with the question come first.
  - Only measures with one row per school show codes. The 49 coded columns of many-row tables, such as cohort status, survey section and line numbers, lay out the table's rows and show none (your decision 2).
- **"Interpreted as" uses IPEDS's own wording** (your decision 3), for example `where Admission test scores is "Not required for admission, but considered if submitted (Test Optional)" (IPEDS code 5, Academic year Fall 2024)`.
- **One instruction line changed:** "value is a number or one of the measure's codes" (+2 words).

**The two prompt limits (your decision 1).**
- **Instructions:** a strict cap of 1,520 words, checked by a test. They are 1,499 words now, or 1,632 as sent with the operation list.
- **Shortlist:** no test on a single question. `scripts/prompt_size.py` reports the median and 90th percentile of shortlist words per model call for each run. It flags a run whose 90th percentile goes over 4,000 words.
- Neither limit cuts anything while the app runs.

## 2. Prompt size, cost and speed (Haiku)

From `scripts/prompt_size.py` (question set, 246 calls each):

| Run | Shortlist words, median / 90th | Input tokens, median | Cost per question, median | Model seconds, median / 90th |
| --- | --- | --- | --- | --- |
| P6r | 2,227 / 3,194 | 5,625 | $0.00119 | 6.3 / 9.7 |
| 5.1 | 2,224 / 3,219 | 5,521 | $0.00121 | 6.4 / 10.5 |
| 5.2, as run (every coded measure's codes) | 2,445 / 3,493 | 6,301 | $0.00126 | 6.1 / 9.6 |

- **No run was flagged.** The highest 90th percentile was 3,493, against the 4,000 limit.
- **The conversation runs** were 2,666 and 2,679 words at the median, and 3,436 and 3,492 at the 90th percentile.
- **Speed did not change.**
- **Cost rose about 4%** with every code shown.

**Your decision 2, applied after the runs** (measured on the 390 distinct questions of the 5.1 runs, no model call):
- Codes add a median of **12 words** per question, down from 221. At the 90th percentile they add 83, down from 370.
- That saves about 210 words per question at the median.
- Cost goes back to 5.1's level.
- For the old test question ("What was Yale's admission rate?"), the shortlist is 895 words: 815 before 5.2, and 1,116 with every code.
- Its whole prompt is 2,540 words. That was over the old single limit; under the two new limits it is within both.

**Prompt word count for the test question (`meta["prompt_words"]`):** 2,540. The old single 2,500 limit is gone (your decision 1). The instructions are 1,499 words, against the 1,520 cap.

## 3. Scores

Every turn that couldn't be carried over was reviewed by hand. That covered 100 question-set turns: 48 from 5.1, including the 37 marked "needs review", and 52 from 5.2. 23 turns of 5.2 were identical to 5.1 and took its grade; 53 more grades were carried from P6r. Both runs are stamped.

| Set | P6r | 5.1 (two runs) | **5.2 (two runs)** |
| --- | --- | --- | --- |
| Question set, scored and trend, right of 128 | 119 | 115 (one run) | **121** (one run) |
| … real users', of 66 | 59 | 58 | **61** |
| Declines in the question set (246 turns) | 46 | 42 | **41** |
| 31 conversations, turns of 83 | 51 | 56 / 53 | **50 / 53** |
| … conversations whole, of 31 | 15 | 16 / 18 | **15 / 17** |
| … held back, of 27 | 21 | 22 / 22 | **20 / 22** |
| "About" rows, turns of 40 | (not in P6r) | 31 / 30 | **26 / 30** |
| New rows (manual, finance, coverage), turns of 84 | (not in P6r) | 28 / 33 | **27 / 29** |
| Step 5 rows, turns of 8 | | 5 / 3 | **7 / 7** |
| Median turn, question set | 8.6 s | 8.6 s | **8.1 s** |

**Is there a drop?**
- **Question set: no.** 5.2 is the best of the three runs.
- **The 31 conversations:** 50 and 53, against 5.1's 56 and 53. P6r had 51, and the earlier pairs were 53 / 52 (P4) and 49 / 52 (P6).
  - 5.2's second run equals 5.1's second run. The first run is 3 below P4's lower figure and within P6's spread.
  - No turn of the 31 failed in both 5.2 runs after passing in both 5.1 runs.
- **"About":** −5 in the first run. Three of those turns are one conversation, b04 ("Ohio State enrollment", then "Which year?" and "part-time?").
  - In both 5.2 runs the model asked which Ohio State instead of reading the main campus, and the two follow-ups failed with it.
  - The likely cause was a state-of-residence code list with "39 Ohio" first. That is a layout column, and decision 2 removes its codes.
  - Re-asked three times after decision 2: answered twice, the school picker once. The shortlist still lists the state abbreviation's codes ("OH Ohio" first), and that measure is a school characteristic. **This is the one place 5.2 may still cost a turn.** If you want, codes that only repeat a school's own location could be left out; that would be a dictionary setting, not a rule here.
- **New rows:** slightly lower, 27 and 29 against 28 and 33. The turns that changed went both ways between runs, and none failed in both 5.2 runs after passing in both 5.1 runs.
- **One grader false fail:** "How many students at Harvard are legacies?" (g30). Both 5.2 runs declined, saying IPEDS records only whether legacy status is considered. That is right by the row's note, but the grader expects a request. It is recorded in DECISIONS.md, and the expectation was left as it is.

**The runs were made before decision 2.** Its change only removes codes from the 49 layout columns, and no turn's measure is one of them. **I didn't rerun after it,** to save cost; the next change order's run will measure it.

## 4. The 8 step 5 rows: figures and filters

Checked against the raw 2024-25 IPEDS file (`IPEDS202425.sqlite`), with my own SQL:

| Row | App (both runs) | Check |
| --- | --- | --- |
| Is Yale test optional? | Test Optional, fall 2024 | ADM2024 ADMCON7 = 5 ✓ |
| How many schools are test optional? | **1,058**, condition named in "Interpreted as" | 1,058 ✓ |
| Which Ivies are test optional? | **7**, Harvard not listed | Harvard reported 1 (Required); the other 7 reported 5 ✓ |
| Which schools consider legacy? | **497** (ADMCON12 = 5) | 497 in the app's national universe; 495 if counting `PSET4FLG` = 1 only (see below) |
| Which schools are test blind? | **742** (ADMCON7 = 3) | 742 in the app's universe; 732 with `PSET4FLG` = 1 only |
| Which schools use the quarter system? | **301** (CALSYS = 2) | 301 ✓ |
| Which colleges are Jesuit? | Declined, offering the Roman Catholic group | IPEDS has no Jesuit label: right |
| Net price by income, Harvard | **3 of 5 bands** ($8,697; $9,941; $53,337) | Figures ✓; the two middle bands ($2,991; $2,091) are missing (graded fail) |

- **The universe:** the app's national universe counts schools with `PSET4FLG` 1 or 3 as Title IV participating. Ten vocational centres with test-blind admission and two with legacy considered fall in that difference.
- **Harvard's middle bands:** the per-table limit still cuts them. That is for the named category sets (part 3), as the diagnosis found.

## 5. Line counts and tests

- **Question path:** 4,891 lines (4,813 at the end of Part A; +78, mostly in the shortlist).
- **Tests:** 520, all pass.
  - New in `tests/test_step5.py` (17 tests): year copies, FLAGS kept off, code labels, codes in the prompt, layout columns without codes, coded conditions in "Interpreted as", and the run-level size measure.
  - Two counts in `test_conversations.py` were updated for the 8 st5 rows.
- **New scripts:**
  - `scripts/prompt_size.py`: the run-level shortlist measure.
  - `scripts/step5_scores.py`: conversation scores by source.
  - `scripts/step5_code_words.py`: words added by codes.
- **Logs:** `logs/step51/` and `logs/step52/`. These hold the runs' console logs, the grading output, the hand-review sheet and the code-words figures.
- **Run cost:** about $0.95 for each part (two conversation runs at about $0.32 each and the question set at about $0.30), plus trial calls.

## 6. For your review

1. **The state-abbreviation codes** (Ohio State): leave them, or keep codes off measures that only repeat a school's location (a dictionary setting)?
2. **The g30 expectation:** "How many students at Harvard are legacies?" expects `answer|decline` with the legacy measure, and the grader fails a decline that names no request. Change the expectation to `decline`, with the note kept?
3. **Next:** part 3, the named category sets, starting with net price by income, with tables for your review before building. Also, from Part A's end: "confirm 151786", "both", and the "WSU Tech" search.

---

## 7. After your review (2026-12-04): three decisions, one confirming run

**Applied** (recorded in DECISIONS.md, "2026-12-04"):
1. **Codes only for school characteristics with 15 codes or fewer.** The "(and N more)" case is gone, and codes are shown in the codebook's order. Codes now add a median of **8 words** per question, and 76 at the 90th percentile.
2. **Counts keep the app's national universe** (both Title IV statuses). No code change was needed.
3. **g30, "How many students at Harvard are legacies?"** now expects a decline.

**One more change, found by the confirming run.** The instruction line I had reworded for 5.2 ("value is a number or one of the measure's codes") made "Ohio State enrollment" ask which campus instead of reading the main campus.
- This was the first confirming run, `haiku_step52c`, which had no codes on that question's shortlist.
- I re-asked the question 20 times with each wording: the new line answered 14 times and the old line 19.
- **The old line is back.** The instructions are 1,497 words again, against the 1,520 cap.

**The confirming runs** (31 conversations, the "about" set and the manual rows; one parallel run each):

| | 5.1 (two runs) | 5.2 as reviewed (two runs) | 52c (new line) | **52d (final code)** |
| --- | --- | --- | --- | --- |
| 31 conversations, turns of 83 | 56 / 53 | 50 / 53 | 50 | **52** |
| … whole, of 31 | 16 / 18 | 15 / 17 | 15 | **15** |
| "About", turns of 40 | 31 / 30 | 26 / 30 | 28 | **29** |
| Step 5 rows, of 8 | 5 / 3 | 7 / 7 | 7 | **7** |
| "Ohio State enrollment" (b04, 3 turns) | pass | fail / fail | fail | **pass, all 3** |

**Does it hold?** Mostly, but your review is needed.
- The 31 conversations are at 52. Earlier runs were 53 / 52 (P4), 49 / 52 (P6), 51 (P6r) and 56 / 53 (5.1), so 52 is within the spread, though below 5.1's best.
- Of the turns that passed in both 5.1 runs, the turns that failed in 52d passed in 52c, with two exceptions, b03.2 and b12.2. Both are follow-ups about the last answer:
  - b12.2 gave the right reply ("the groups are whole states, not main campuses") without the phrase "main campus" that the grader looks for;
  - b03.2 named a tag ("group G1") in its reply.
  - Neither involves codes.
- The 8 step 5 rows hold: test optional 1,058, 7 Ivies without Harvard, legacy 497. Net price is still 3 of 5 bands.

**History check** (read-only):
- `main` matches `origin/main`, and no commits are waiting.
- No key patterns are in the pending diff or the untracked files.
- No tester code is in them either.
- The database, `logs/` and the question log are ignored, and no untracked file is over 2 MB.
- **One file is not mine:** `docs/V3_PROPOSAL.md` was already modified before step 5 began. I'll leave it out of the commit unless you say otherwise.

**The commit would hold:**
- **Code:** `path/` (shortlist, resolve, show, interpret).
- **Tests:** `tests/test_step5.py`, `tests/test_path.py`, `tests/test_conversations.py`.
- **Dictionary:** `dictionary/terms.csv` (one row), `dictionary/DECISIONS.md`.
- **Scripts:** `scripts/prompt_size.py`, `scripts/step5_scores.py`, `scripts/step5_code_words.py`.
- **Evaluation:** `docs/evaluation/questions.csv` (8 rows, g30, refreshed results), `docs/stage4/review.csv`.
- **Reports and scorecards:** this report and the run scorecards under `docs/reports/`.

There is no dataset revision.
