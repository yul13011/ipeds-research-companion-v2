# Step 5.3: the deploy fix, net price by family income and graduation rates by student group (both built and measured), Outcome Measures (for review)

Date: 2026-12-04. Nothing is committed or pushed. Family 1's reviewed tables are in `PART_A_STEP5_3_NETPRICE.md`; family 2's decisions are in DECISIONS.md (2026-12-04).

## 1. The failed deploy of b677fe9 (fixed on this side; your steps on Render below)

**1. What differs from ee88da.** I read this from the published database itself: its `_dictionary_state` fingerprints, fetched from Hugging Face by range requests, without the 3.6 GB download.

| Dictionary file | Against ee88da815f… |
| --- | --- |
| `terms.csv` | **differs**: the 5.1 row "tables kept off the shortlist" |
| the other 16 tables | the same |

**2. New revision: `739820f9423c9599885c4a047ce7d87d65528a5a`** (sha256 `d3be9aaf0d4c…`, 3.60 GB).
- The build code hadn't changed since ee88da, and the local database already matched the dictionary, so the fast dictionary build was enough.
- Full tests before publishing: **520, all pass**.
- After publishing, the new check confirmed the dictionary matches 739820f9.
- It contains 5.1 and 5.2 only. Nothing from 5.3 is in it: the 5.3 dictionary changes came after the publish.

**3. On Render.**
- **The folder to delete is `/var/data/v2/d6283ea1ad93994ebc8abac597d05c447da04d23`.** It is the revision before ee88da, and nothing uses it. Keep ee88da: the running deploy uses it, and it is the way back.

Steps:
1. **Shell:** `du -sh /var/data/v2/*`, then `rm -rf /var/data/v2/d6283ea1ad93994ebc8abac597d05c447da04d23`, then `df -h /var/data`. At least 4G should now be free. Don't remove `/var/data/v2/logs` or the ee88da folder.
2. **Environment:** set `IPEDS_V2_DATASET_REVISION` = `739820f9423c9599885c4a047ce7d87d65528a5a`, with **Save only**.
3. **Manual Deploy → Deploy latest commit** (b677fe9; nothing newer is pushed).
4. **Logs:** `downloading …`, `downloaded 3.4x GB`, then `dictionary check passed`, `index ready`, and Live.
5. **Check** a question on the page. Then, after a few days, remove the ee88da folder (UPDATING.md, step 7).

Rollback: set the revision back to ee88da (Save only), then Events → Rollback to the previous deploy. Its data is still on the disk.

**4. The pre-push check.**
- **`dataset_revision.txt`** holds the revision the code runs with. `scripts/publish_dataset.py` now writes it; commit it with the code.
- **`scripts/dataset_check.py`** compares the `dictionary` folder with that revision, using `serve.py`'s own comparison. It reads the fingerprints by range requests: a few small reads, no download.
- **It runs as a git pre-push hook** (installed here with `--install`). On a difference it names the files and stops the push.
- Tested against the real revisions: ee88da reports `terms.csv: differs`, and 739820f9 matches.
- Two new tests: the page reader against a local file with interior and overflow pages, and the stop on a difference.
- Recorded in DECISIONS.md and UPDATING.md.
- **Because of this check, the 5.3 build can't be pushed until a new revision with its dictionary is published.** That is the check doing its job.

## 2. Family 1, net price by family income: built to your five decisions

**The mechanism: "side by side" sets.** The same code will serve the later families.
- **Build:**
  - `measures.csv` gets two new columns, `set_kind` and `part_label`.
  - The build test: the parts weighted by their `rates.csv` counts (the same students) must give the total, to within 1. A set that fails is not loaded.
  - A set can be held once per kind of school, with one total per kind.
  - The build now also removes a set whose name has left the dictionary.
- **Request:** the breakdown gets `parts` (the labels asked for) and `combine`. These are two fields in the reply format, not in the instructions. **The instruction prompt is unchanged at 1,497 words, against the 1,520 cap.**
- **Shortlist:** the set's line lists its parts and the range rule, both from a `terms.csv` message row (29 words, only when the set is shortlisted).
- **Resolve:** each part becomes a measure, paired by kind of school as its total is. In a trend, each part is its own series.
- **Fetch:** each part with its aided students beside it, then the combined row (when asked), then all incomes last.
- **Dictionary:**
  - `measures.csv`: 10 rows (set "By family income").
  - `rates.csv`: 10 weighted rows.
  - `terms.csv`: 9 message rows.
  - The set is named "By family income", like "By race and ethnicity", so "Interpreted as" reads "broken down by family income".

**The build test passes:** 1,800 public and 3,322 private schools, every one agrees to the dollar.

**Answers (real 2023-24 figures, all in the tests):**

| Question | Result |
| --- | --- |
| Harvard, all bands | $8,697 (49) · $2,991 (81) · $2,091 (112) · $9,941 (59) · $53,337 (124) · **All incomes $19,066 (425)** last |
| Harvard, $30k to $110k (whole bands) | the three bands, then "Combined: $30,001–48,000, $48,001–75,000, $75,001–110,000 (weighted by the number of aided first-time full-time students in each band)": **$4,218 (252)** |
| Harvard, $50k to $100k (cuts bands) | $48,001–75,000 and $75,001–110,000, not combined, with the note that IPEDS's bands are fixed and the range doesn't start and end on band edges |
| UCLA (public, in-state), $30k to $110k | combined **$9,613 (1,100)**; all incomes $12,548 (2,290) |
| Ivy League (pooled across students) | $3,287 (658) · $3,653 (724) · $7,177 (915) · $15,183 (558) · $50,528 (1,969) · all incomes $24,738 (4,824) |
| Rhode Island (both kinds of school) | each band shown and pooled separately for public and private |
| Alaska Career College (2 bands reported) | blanks read "no aided students in this band" (0). The combined $0–110,000 figure, $20,150 (67), names the two bands it leaves out |
| Harvard, lowest band, 2019-20 to 2023-24 | a trend over each release's own band column, ending at $8,697 |

**Live trial on Haiku** (two calls, about $0.004): "net price at Harvard for families earning $30k to $110k" came back combined over the three whole bands ($4,218). "Net price by family income at UCLA" gave all five bands. The API accepts the new reply format.

**Tests:**
- **534, all pass**, including 13 new net price tests and the 2 pre-push tests.
- One older test (`test_net_price_weights_line_up_and_are_approved`) counted exactly four net price rows in `rates.csv`. It now also counts the 10 band rows and still checks that every weight lines up.

**Line counts:**
- For both families together, see section 3.

**Not yet done for this family:** the full rebuild (`--full`) and a 5.3 dataset revision, before any push. The measurement is in section 4.

## 3. Family 2, graduation rates by race/ethnicity, gender, and race by gender: built to your five decisions

**Race by gender was not in the reviewed proposal; it is now included.** IPEDS publishes no graduation *rate* columns for race by gender. It publishes only the counts in `GR` (completers and cohort for, say, Hispanic women, as `GRHISPW` at different `GRTYPE` codes). So I built every group's rate from its own counts rather than from `DRVGR`'s published rates.

**How it is built (a change from the reviewed rows; recorded in DECISIONS.md):**
- **One general step instead of 55 rows.** A rate that is computed from counts, whose numerator and denominator are one count column at two codes (all of the app's graduation rates), can be broken down by any tested count set of that column (`resolve.rate_breakdown`). Each part's rate is that group's completers over that group's adjusted cohort, at the same codes as the tested rate rows:
  - bachelor's in 6 years: 12 over 8;
  - 150%, four-year: 3 over 2;
  - 150%, two-year: 30 over 29.
- **Checked before building:** these equal IPEDS's published group rates in `DRVGR` at every school: **0 differences in 48,185 race and gender rates** (2024-25 release).
- **So no new `rates.csv` rows and no `DRVGR` rows.** The proposed 22 `measures.csv` rows and 33 `rates.csv` rows are replaced by labels on the `GR` count columns.
- **The sets** are the count sets of `GR`:
  - "By race and ethnicity" (9 groups) and "By gender" (2), both already tested;
  - **new: "By race, ethnicity and gender"** (18 groups, `GRAIANM` … `GRNRALW`, total `GRTOTLT`). It adds up on all 47,388 rows.
- **The total row ("All students")** is computed from the same counts as its parts, so the parts and the total agree. Georgia State shows 52.8%, where `DRVGR` rounds to 53%.

**Your decisions, as built:**
1. **Labels:** IPEDS's current category names (`part_label` on the `GR` columns: "Black or African American", "Hispanic or Latino women" …).
2. **Combining:**
   - Only groups the user names are combined, pooled from counts and named in the row label.
   - For "underrepresented minorities" and the like, the set's shortlist line tells the model to ask which groups. In a trial, "underrepresented minorities at Alabama" asked.
3. **The cohort size is shown beside every rate**, and each part with fewer than 30 students (the ranking guard) carries the small-cohort warning: "{group} at {school}: the rate rests on {n} students, fewer than 30, …".
4. **The rate is the same as today.** The "graduation rate" readings are unchanged; 150% at a four-year school is used only when asked.
5. **A blank part** reads "no students in this group's cohort".

**Answers (2024-25 release, all in the tests):**

| Question | Result |
| --- | --- |
| Georgia State by race (bachelor's in 6 years) | each group with its cohort; Black 52.3% (1,749), Hispanic 53.9% (666) …; small-cohort warnings on American Indian (6), Native Hawaiian (3), unknown (14); All students 52.8% (4,862) |
| Georgia State, Black and Hispanic combined | **52.8% (2,415)**, pooled from counts, the groups named |
| Harvard, Hispanic men / Hispanic women | 94.6% (93) / 100% (84) |
| Ivy League by gender (pooled) | men 95.3%, women 97.0%, all 96.2% |
| Northern Virginia CC (150%, two-year) by race | Asian 41.8% (831) … All students 33.1% (4,729) |

**Tests:** **542, all pass** (8 new graduation tests, 13 net price, 2 pre-push).

**Line counts:**
- Question path (`path/`): **5,072 lines, +178 for all of 5.3** (resolve +81, fetch +68, shortlist +23, request +6).
- `build/build_dictionary.py`: +36.
- `serve.py`: +6.
- `scripts/dataset_check.py`: 151 (new).

**Instruction prompt: 1,497 words, against the 1,520 cap** (and the 2,500 limit). The prompt is unchanged in 5.3; the new guidance rides on the set's shortlist line, shown only when the set is shortlisted.

## 4. Measurement: both families against 5.2

Total cost about **$0.74** (two conversation runs $0.20 each, the question set $0.31, and seven trial calls).

**Conversation runs** (65 conversations each; grades by `conversation_grade.py`):

| Run | Conversation turns | About | Manual | Step 5 rows |
| --- | --- | --- | --- | --- |
| 5.2 a | 50 of 83 | 26 of 40 | 5 of 11 | 7 of 8 |
| 5.2 b | 53 of 83 | 30 of 40 | 6 of 11 | 7 of 8 |
| 5.2 d | 52 of 83 | 29 of 40 | 7 of 11 | 7 of 8 |
| **5.3 a** | **52 of 83** (18 of 31 whole conversations) | **31 of 40** | 4 of 11 | **10 of 11** |
| **5.3 b** | **52 of 83** (16 of 31 whole) | **32 of 40** | 5 of 11 | 8 of 11 (9 by hand, below) |

The step 5 rows now number 11: the three new rows are the Harvard income range, Georgia State by race, and Hispanic women at Harvard.

**Question set** (246 turns; 26 grades carried over, 50 reviewed by hand, stamped):

| | 5.2 | **5.3** |
| --- | --- | --- |
| Full set, right or acceptable | 121 of 128 (94.5%) | **120 of 128 (93.8%)** |
| Real users' questions | 61 of 66 | **61 of 66** |
| Due by Part 5d | 101 of 108 | 100 of 108 |
| Trend: measure / schools read right | 18 / 19 of 20 | 17 / 19 of 20 |
| Median turn | 8.13 s | 9.38 s |
| Cost | $0.32 | $0.31 |

**What changed, turn by turn.** Nothing new in 5.3 touches these questions. The prompt is unchanged; only the shortlist lines of the new sets differ.
- **5.3 lost:**
  - Smith's three student services: on-campus childcare left out without a word;
  - "Big Ten plus Notre Dame": ranked as top 10 instead of showing all 19;
  - Yale's ACT submitters: declined;
  - "universe with the lowest net cost": declined as a calculation.
- **5.3 gained:**
  - "rank using equal weighting…": now a correct decline;
  - STEM enrollment and graduation: now asks;
  - Smith/Mount Holyoke/Wellesley degree levels, faculty data, part-time persistence, ASU's Pell rate, Smith housing: now answered.
- **I read all of these as Haiku's usual run-to-run variation.** The same questions have moved both ways between earlier runs.
- **Hand review:**
  - 37 of the 50 were the same page as 5.2. The request differed only in the year's "membership" field (today / each year), which doesn't change a one-school answer.
  - One (Yale beside its peers, a trend) was marked wrong by the grader only because Yale now travels as "peers of Yale" rather than as a named school. The page is identical to 5.2's, so I graded it right.

**The step 5 failures, read:**

| Row | 5.3 a | 5.3 b | What happened |
| --- | --- | --- | --- |
| Harvard net price by income | right | page right; grader says wrong | The model put both kinds' totals (public in-state and private) in the request, the normal pairing. The page shows Harvard's five bands correctly. **The expectation should accept both totals together**; today it accepts either one alone. I haven't changed it without your say. |
| Harvard, $30k to $110k | right | asked | **A real shortlist problem, general to side-by-side sets.** The separate band columns rank above the set's total. The shortlist then shows only some private bands (0–30k, 75–110k, over 110k), so the model concludes Harvard has no others. Three trials: 1 answered, 2 declined. |
| Georgia State by race | right | right | |
| Hispanic women at Harvard | asked | asked | **A dictionary wording problem.** The model picks the `GR` count column, whose plain name reads "Graduation rates (150%): Hispanic women" though it holds counts. The app then asks which `GRTYPE` category. |
| Women's colleges (m01, turn 1) | declined | declined | It passed all three 5.2 runs. The group and the admission rate are both on the shortlist. Haiku says "IPEDS has no flag for women's colleges" (three trials: 1 answered, 2 declined). |

**Proposed fixes** (not built; each general, with a test):
1. **Shortlist (side-by-side sets):**
   - When a side-by-side set is shortlisted with its total, leave its part columns off the measure list; the set's line already lists every part.
   - Touches `path/shortlist.py` (about 10 lines) and no table.
   - Test: the Harvard range question's shortlist carries the set and no band columns.
2. **Dictionary (`measures.csv` `plain_name`):**
   - Name the `GR` count columns as counts, for example "Graduation-rate cohort and completers (counts): Hispanic women", so the model reaches for the graduation rate and its set.
   - 47 rows of wording; a fast rebuild.
   - Test: the Hispanic women question resolves to the rate broken down by race and gender (one trial call).
3. **Women's colleges:** no fix proposed yet. One more run will show whether it is a lasting change. If it is, I'd look at how the group's shortlist line reads.

## 5. Family 3, Outcome Measures by entering cohort and Pell status: for your review (nothing built)

**Why.** Outcome Measures (`OM`) covers every entering student, not only first-time full-time students. The coverage questions ask "8-year completion rate for Pell recipients" and "for part-time or transfer students". Today the app answers only the total (`rates.csv` "Award within eight years (Outcome Measures)"). It also answers the Pell subgroup only through `DRVOM`'s narrower first-time full-time bachelor's column, as it did for ASU in this run.

**How `OM` is stored.** One row per school per cohort, keyed by `OMCHRT`. The counts are the same columns in every row: the adjusted cohort `OMACHRT`, award within 8 years `OMAWDN8`, within 6 years `OMAWDN6`, and still enrolled or enrolled elsewhere `OMENRYI`, etc.

| `OMCHRT` | Cohort | Schools reporting (2024-25) |
| --- | --- | --- |
| 10 | First-time, full-time | 3,452 |
| 20 | First-time, part-time | 2,616 |
| 30 | Non-first-time (transfer-in), full-time | 3,499 |
| 40 | Non-first-time, part-time | 2,897 |
| 50 | All entering students (the total) | 3,588 |
| 51 / 52 | Pell recipients / not Pell recipients | 3,477 / 3,582 |
| 11, 12 … 41, 42 | each cohort by Pell / not Pell | |

**Checked against the data (2024-25 release, students who entered in 2016-17):**
- 10 + 20 + 30 + 40 = 50, and 51 + 52 = 50. Each cohort's Pell plus not-Pell rows equal that cohort.
- All of these hold exactly at all 3,590 schools, for `OMACHRT`, `OMAWDN8`, `OMAWDN6` and `OMENRYI`.
- The published percent `OMAWDP8` equals `OMAWDN8 / OMACHRT` on all 47,009 rows.

**The design: no new mechanism.**
- `rate_breakdown` (family 2) already breaks a counts rate down by groups. Here the groups are *rows* (codes of `OMCHRT`), not columns.
- So the change is to let it use a tested **rows** set on the rate's own category column. Each part's rate is the award count at that code over the cohort at that code.
- About 15 lines in `resolve.py`.
- `DRVOM`'s per-cohort percent columns (`OM1TotlAwdp8` …) duplicate these and stay as they are.

**Proposed dictionary rows:**

| Table | Rows |
| --- | --- |
| `category_codes.csv` | two new tested rows sets on `OM.OMCHRT`: **"By entering cohort"** (10, 20, 30, 40; total 50) and **"By entering cohort and Pell status"** (11 … 42; total 50). The existing "Outcome measures by Pell status" (51, 52) is reused. |
| `measures.csv` / `rates.csv` | none: the existing 8-year rate is the total. The 6-year award rate (`OMAWDN6`), if wanted, would be one new `rates.csv` row like the 8-year one. |
| `terms.csv` | about 8 message rows ("OM rates: …"): heading "Entering students", count "Students in the cohort", total "All entering students", blank, combined, small, parts |

**What answers would look like (award within 8 years, adjusted cohort, entered 2016-17):**

| Entering students | ASU Campus Immersion | Northern Virginia CC | Ivy League, pooled |
| --- | --- | --- | --- |
| First-time, full-time | 68.5% (11,795) | 40.8% (6,470) | 96.8% (14,467) |
| First-time, part-time | 19.1% (141) | 21.0% (4,310) | 85.5% (83) |
| Transfer-in, full-time | 73.0% (6,207) | 31.1% (1,459) | 95.0% (1,519) |
| Transfer-in, part-time | 50.3% (1,524) | 15.4% (2,802) | 78.5% (205) |
| Pell recipients | 63.0% (6,997) | 34.1% (4,916) | 94.0% (2,578) |
| Not Pell recipients | 71.0% (12,670) | 27.2% (10,125) | 96.8% (13,696) |
| **All entering students** | **68.2% (19,667)** | **29.5% (15,041)** | **96.3% (16,274)** |

At ASU, a further 20.2% were still enrolled or had enrolled elsewhere.

**Questions for you:**
1. **Labels:** "First-time, full-time", "First-time, part-time", "Transfer-in, full-time", "Transfer-in, part-time", "Pell recipients", "Not Pell recipients"? IPEDS says "Non-first-time"; "transfer-in" is plainer.
2. **Which award window by default:** 8 years (today's rate), with 6 years only when asked? That would need the one `rates.csv` row.
3. **Pell by cohort** ("Pell recipients who started part-time"): include the cohort-by-Pell set now, or only the two simple sets?
4. **"Still enrolled or enrolled elsewhere":** show it as a second figure beside each part, or leave it for a later family?
5. **Same conventions as family 2?** Cohort size beside every rate, the small-cohort warning under 30, groups combined only when named, and a blank reading "no students in this cohort".

**Cost:**
- Code: about 15 lines.
- Dictionary: 2 sets (12 code rows) and about 8 message rows.
- No extra model call.
- Tests: ASU, Northern Virginia, Ivy pooled, the cohort set adding up, and a combined pair.

## 6. Open items

- **Before any push of 5.3:**
  - the full rebuild (`--full`);
  - then a 5.3 dataset revision (the pre-push check will stop the push until it exists);
  - then the Render steps, as for 739820f9.
  - The full rebuild also refreshes the `breakdown_parts` labels of the `GR` count sets, which the fast build left unchanged.
- **The two proposed fixes in section 4** (side-by-side shortlist; the `GR` count columns' names) and the net price expectation, for your decision.
- **Women's colleges** (m01, turn 1): to watch in the next run.
- **The earlier-years check:** for a side-by-side set it reads "no data" in the nine earlier releases, because `COST2_NETPRICE` holds only this release's columns. Trends don't use the set: they read each release's own band column, so nothing is lost.
- **Nothing is committed or pushed.** Files changed in 5.3:
  - code: `path/` resolve, fetch, shortlist, request, interpret; `build/build_dictionary.py`; `serve.py`; `scripts/publish_dataset.py`; new `scripts/dataset_check.py`;
  - dictionary: `measures.csv`, `rates.csv`, `terms.csv`, README, DECISIONS;
  - `UPDATING.md`; tests; `docs/evaluation/questions.csv`; `docs/stage4/review.csv`; the scorecards; new `dataset_revision.txt`.
