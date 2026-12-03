# Part A, P4: change C, the subjects list, the change B test set, and the "bachelor's degrees" diagnosis

Date: 2026-12-02. **Not committed. Not deployed** (the dictionary rows are in the end-of-Part-A batch). Stop for review.

Every decision below is also in `dictionary/DECISIONS.md` (two sections dated 2026-12-02).

## Your decisions on the before-P4 report (recorded)

- **Temperature:** the run-to-run variation is accepted. Builds are judged on two runs (their average) plus the held-back third. Effort settings are not tested.
- **The keep-scope offer and typed UNITIDs:** approved as built.
- **Outside-IPEDS rows:** approved, with your edits:
  - credit ratings name long-term debt and net position or total net assets;
  - indirect cost rates also name federal grants and contracts revenue;
  - LGBTQ points to "the school's own campus climate surveys".
- **"Another gender" in recent releases:** checked in the data. EFA, EFFY, C_B, ADM and GR_GENDER have counts of another gender and unknown gender from 2022-23, so the LGBTQ row mentions them.

## 1. Diagnosis: "bachelor's degrees" read as all degree levels

**The row was on the shortlist and chosen.** For C28.1 the model chose M1 (DRVC.BASDEG). It also gave the T tag of the term "degrees", whose default reading is "Degrees by level". A T tag brings in every measure of its reading; that is how "cost" gives the whole cost profile (your decision, 2026-11-25). So the code did what it should, and the tag was wrong.

**Fix:** one instruction line: "A question naming one measure of a reading ('bachelor's degrees') gives that measure only, with no T tag: a T tag brings in all of its reading's measures." Five trial readings of C28.1 then gave no T tag.

**Test:** `test_keep_scope.test_a_stated_measure_with_its_terms_reading_stays_alone`.

**Result:** C28.1-3 now pass in both runs; in P3 they failed in 5 of 6.

**Side effect, found in the first runs and fixed:** after this line the model sometimes sent a measure reading's T tag with no measure. Examples: the endowment reading for "Harvard's endowment over the last 5 years", the net price reading for "Average net price at Georgia Tech".
- The reading would have brought its measures in. But P3's check for a school or group named with no figure ran first, and asked "Which figure would you like to see over time?".
- This hit 7 to 14 turns per run, against none before P4.
- Now a reading that names measures counts as a figure (`resolve.has_figure`). Test: `test_keep_scope.test_a_reading_with_no_measure_is_a_figure`.
- **All P4 runs were repeated after the fix.** The first runs are kept as `*_bug` for comparison.

## 2. What was built

| Part | What |
| --- | --- |
| **Subjects list** (`dictionary/subjects.csv`, new) | 24 approved subjects, each a set of CIP codes added together. Computer science = 11.01 + 11.07; information technology = 11.02 to 11.06, 11.08, 11.09, 11.10 and 11.99; data science = 30.70 (2020 on); and so on. The build loads each one as a field-of-study row (level `subject`, the codes in `sum_of`) and refuses codes that overlap or don't exist (`build_dictionary.subject_problems`). Fetching sums the codes (`fetch.Data.parts_of`). "Interpreted as" names them: "Computer science (CIP 11.01 + 11.07)". |
| Words moved | A subject's words were taken off the series it replaces in `category_codes.csv`: 11.07 "computer science; CS", 51.38 "nursing", 26 "biology", 45.06 "econ". |
| **Change C** (`fetch.look_around`) | For a "schools" question on a field of study where every school's figure is empty. It runs at most three extra queries: (1) the family's other series and the family total, (2) the same field at other award levels, (3) the latest earlier year with a figure. It says what they hold, for example: "Yale University has no figure for Awards and degrees conferred under CIP 11.07 in 2023-24. It reports 161 under … (CIP 11); 150 under … (CIP 11.01) …". It then offers at most three of them, best first: "Show … (CIP 11.01)", "Show … (CIP 11)", "Show 2022-23". Each offer runs. Nothing is swapped in. Wording: `terms.csv` messages `look around …`. |
| **Change B test set** | `docs/evaluation/about_questions_draft.csv` (18 conversations, 40 turns) added to `questions.csv` as source "about" (`docs/evaluation/add_about_questions.py`). Corrections are below. |
| Grader (`scripts/conversation_grade.py`) | Several additions:<br>• `{new number}` in must_not: a number in the model's reply that is not in the previous answer or this one. A year label "2023-24" counts as 2023 and 2024.<br>• A reply about the last answer counts as kind "about".<br>• A `say` column (kept or dropped) in every scorecard, and a "reply (say) N kept, M dropped" line. |

**Two shortlist fixes, found while trying the subjects:**
- **"Bachelor's" was pushed off the shortlist.** A category row had to score a quarter of the best row in the table. The subject row "Computer science" scores so high that "Bachelor's degree" (AWLEVEL 5) fell below that bar. Now each column is judged against its own best row, and each column's best row is always kept. Test: `test_look_around.test_a_strong_subject_keeps_the_award_level_on_the_shortlist`.
- **The subject and its series looked the same.** The model saw two rows, both "Computer science", and chose the series 11.07 in 3 of 3 trial readings.
  - A field of study now shows its CIP codes on the shortlist, using the existing `field of study` message: "Computer science (CIP 11.01 + 11.07)", "Computer Science (CIP 11.07)".
  - A subject is listed before the series it adds up.
  - After this, the model chose the subject in 3 of 3. Test: `test_look_around.test_a_subject_is_listed_before_its_series_with_its_codes`.

**One fix to the reply check (`summary.numbers_check`):** "2023-24" counts as the years 2023 and 2024. Before, a correct reply naming "the 2023-24 award year" was dropped when the answer showed "July 1, 2023 - June 30, 2024".

## 3. The "about" set: checks and corrections

Each row was checked against the data and the dictionary. The must_show and must_not columns test the reply's wording:
- "mean|average" must appear (b01.2) and "median is the" must not;
- "8|eight" (b02.2), "unweighted|equally" (b13.2), "nominal|not adjusted|as reported" (b18.2);
- `{new number}` on every reply turn.

First turns name their operation, measure and schools, so the request is checked too.

**Corrections to the draft:**

| Turn | Draft said | Corrected to |
| --- | --- | --- |
| b01 | "universities" | No such group; the closest is Private not-for-profit, 4-year or above. Endowment is GASB and FASB together (F1H02 + F2H02). |
| b03 | Big Ten | The "Big Ten Conference" group, together with Public, 4-year or above. Net price is the reading's two measures. |
| b04 | Ohio State | 204796 (Main Campus). |
| b06 | "cost" | The cost profile (your decision 2026-11-25), not cost of attendance alone. Options or the profile are both right. |
| b10.3 | "instead" | The earnings row has no "instead" request, so a list or a question is acceptable. |
| b13 | public flagships | F1TUFEPC, Flagship universities group. |
| b14 | CS at Yale | The subject, 11.01 + 11.07. |
| b15 | liberal arts colleges in New England | Baccalaureate Colleges: Arts & Sciences Focus together with New England; F1ENDMFT and F2ENDMFT. |
| b17 | Georgia Tech | Main campus 139755; net price, the reading's two measures. |
| b18 | Harvard endowment | Harvard is FASB (F2H02); the reading gives both forms. |
| Follow-ups ("is that…?", "which year?") | "answer" | "about\|answer": the app's reply about the last answer, or a request showing what was asked. |

**Kept or dropped, per turn:** every scorecard now has a `say` column. In the final "about" run, 18 replies were kept and 3 dropped by the check:
- b05.2: "6-year" when the answer says "six years";
- b10.2: a sentence about IPEDS with no dictionary row named;
- b16.1: "50th percentile" with no earlier answer.

When a reply is dropped, the page shows the code's own message.

## 4. Runs (Haiku, trial call first)

Every run was graded with the current grader, so the columns compare like with like. C31's expected figures moved from 11.07 alone to the subject (88,834; 38,422; 661,631, each checked by SQL; the row's note had expected this). So the baseline, P2 and P3 were regraded on the same expectations, and some figures differ slightly from earlier reports: the baseline was 46/83 and is now 44/83, and P3 was 46/83 and is now 43/83.

| Set | Baseline (2c6aa02) | P2 (runs a / b / guard fixes) | P3 (two runs) | **P4 (two runs)** |
| --- | --- | --- | --- | --- |
| 31 conversations, turns | 44 / 83 | 45 / 48 / 48 | 40 / 43 | **53 / 52** |
| … conversations whole | 14 / 31 | 15 / 13 / 14 | 13 / 14 | **16 / 16** |
| … held back (third) | 18 / 27 | 18 / 18 / 20 | 19 / 21 | **22 / 23** |
| New rows (finance, coverage, manual), turns | 31 / 84 | 29 / 31 / not run | 33 / 29 | **31 / 32** |
| Badly written set (right or acceptable, by hand) | 55 / 56 | 56 / 56 (guard fixes) | 55 / 56 | **54 / 55** |
| "About" set, turns (run once each) | **22 / 40** (7 / 18 conversations) | — | — | **33 / 40** (12 / 18) |
| Median turn, 31 conversations | 9.9 s | 8.4 s | 10.0 s | 11.2 s (4 workers) / **8.4 s (sequential)** |
| Cost per turn, 31 conversations | $0.0013 | $0.0013 | $0.0013 | $0.0014 |

**The buggy first P4 runs, for comparison** (graded before C31 was updated): 31 conversations 44 / 45; new rows 23 / 28; "about" 24 / 40.

**What moved in the 31 conversations (P3 against P4, of two runs each):**
- **Gained:**
  - C27.1 "how many CS graduates from Yale" (0 → 2), the subject;
  - C28.1-3 "bachelor's degrees", all levels no longer (0/1 → 2);
  - C01.1-2, C01.6, C05.1, C09.3, C09.5, C10.1, C15.1-2, C17.1, C22.1-2.
- **Lost:**
  - C02.1 (1 → 0): operation group where the row expects each school;
  - C14.2 (2 → 1).
- C31 now passes with the subject's figures. Under the old expectations it would have failed, because the figure is now 11.01 + 11.07 by design.

**Badly written set:**
- bw38 "uiuc intl students" is declined in both runs. The baseline declined it too: "intl" doesn't reach the U.S. Nonresident measure.
- bw42 "student loan default rate at usc" (first run) answers with the share awarded federal loans, saying that IPEDS does not collect default rates. P3 graded this wrong; I graded it the same way. With the approved outside row, the page now says plainly what it shows. **Your call** whether that counts as acceptable.
- 13 turns were reviewed by hand, plus one carried over. Two more (bw16 Penn State undergraduates from EF, bw30 a ranking of public two-year colleges) were graded right by hand under their expectation notes. The grades are stamped in `docs/stage4/review.csv`.

**The "about" set: what still fails (7 turns):**
- b03.3 "Which ones?" after a group average: the reply says the answer did not list the schools. A group answer has no list to refer to.
- b06.2 "before or after financial aid?" while options are open: the model gives the options again.
- b10.3 "What can you show instead?" after the earnings decline: no offer is open, so the app asks.
- b11.1-2 history majors at Brown: a picker for "Brown", then "ok, do that" has nothing to take.
- b12.2 "Did you use the main campuses?" while options are open: the reply doesn't say.
- b13.2 "weighted?": the reply says "simple average", which the check (unweighted|equally) doesn't accept. The reply is right; the check is strict.

## 5. Tests

- **New:**
  - `tests/test_look_around.py` (7 tests: overlap refusal, CS = 11.01 + 11.07 against SQL, the family look-around and its offer, the earlier-year offer, nothing found, and the two shortlist tests);
  - `tests/test_keep_scope.py` (now 6, with the reading-as-figure test);
  - the year label in `test_path.Summary.test_the_number_check`.
- **Updated:**
  - "econ" and "biology" now find the subjects;
  - the economics PhD tests use `S:Economics`;
  - the national CS trend tests use the subject, with SQL over 11.01 and 11.07;
  - the dictionary fixture and copy check know `subjects.csv`;
  - `dict_subjects` has an inventory description;
  - the set-shape test counts the "about" rows (115 conversations, 207 turns).
- **Recorded results** in `questions.csv` were put back on the baseline runs after grading (haiku_reading 55/56, haiku_new 31/84, haiku 44/83 on the updated C31).

**Full suite: 486 tests, all pass.** After the last two grader edits (the year label in `{new number}`, and C31's figures), `test_conversations` was rerun on its own and passes. The script that works out the expected figures (`scripts/conversation_figures.py`) now counts computer science as 11.01 + 11.07.

## 6. Line counts and prompt size

- **Question path:** 4,673 lines (+171 since P3):
  - `resolve` 1,516 (has_figure, keep_scope, typed UNITID, subject labels);
  - `fetch` 533 (change C);
  - `shortlist` 581 (rows by column, CIP codes shown, subjects first);
  - `summary` 124;
  - `answer` 307.
- **Instructions:** 1,560 words, counted as plain words of the template. Two lines were reworded to make room, with no change in meaning.
- **Prompt for the test question** (`meta["prompt_words"]`, "What was Yale's admission rate?"): **2,496 against the 2,500 limit.** That leaves 4 words. Any further instruction line needs a trim first.

## For your review

1. **P4 is the first change since the baseline that clearly moves the 31 conversations:** 52.5 turns on average against 41.5 in P3 and 44 on the baseline, and 22.5 of 27 held back against 18. Most of the gain is measure choice: the subjects, "bachelor's degrees" alone, and the reading fix.
2. **The "about" set:** 33 of 40 against 22 on the baseline, with 18 of 21 replies kept by the check. Three of the 7 failures are follow-ups while options are open, or with no offer open, rather than wording.
3. **bw42:** acceptable now that the page states that default rates are not collected? (Graded wrong for now.)
4. **The prompt is at 2,496 of 2,500 words.** Before more instruction lines, either raise the limit or trim harder. P3 showed that a heavy trim costs turns.
5. **The b13.2 check is too strict:** should "simple average" be added as an accepted wording?
6. **The baseline worktree** (detached at 2c6aa02, with its own 3.6 GB database copy) is in Claude's scratch folder, outside the project. I'll remove it after your review unless you want more baseline runs.
