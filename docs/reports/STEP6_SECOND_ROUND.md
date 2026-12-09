# Step 6 maintenance, second and third rounds: report

Date: 2026-12-09. Nothing committed or pushed. Decisions are in `dictionary/DECISIONS.md` ("step 6 maintenance, second round" and "third round").

## 1. What was built

**Second round (the four fixes, before the question-set run):**
1. Enrollment by major for a field it doesn't count: CIP rows are now listed in the shortlist against measures that count only some fields. Computer science, economics and nursing give the nine-fields message with the degrees offer; engineering still answers.
2. One word, one meaning (`shortlist.one_meaning`). In the shortlist, a question word belongs to the category rows whose whole name or synonym containing it is longest. Exception: a row whose own term is said in full keeps the word. "math" now finds Mathematics (CIP 27.01) only. The word-overlap list is in `logs/st6_word_overlap.txt`:
   - CIP: 204 overlaps across 39 words;
   - ARANK ("professors"), LINE ("first-year"), and the others reported earlier: business, economics, engineering, math, nursing, psychology, statistics, stats.
3. Several measures with a breakdown: one page per measure. A measure with no value beside one with data becomes one line ("measure no value", new terms.csv message).
4. The chart:
   - it shows every figure column when the columns share a unit, and a row with no value keeps its place;
   - its title names the measure, its rows and fixed labels, the schools, and the period;
   - there's no chart with fewer than 2 figures or fewer than 2 years; one school stays a table.

**Third round (your order of 2026-12-09):**
- **Net price by income.** The band was already chosen correctly (6 of 6 tries). Now "Interpreted as", the table and the chart title name the band and the year.
  - Found in the st6 rerun: the Harvard follow-up showed the same table twice. Net price is held twice (private and public), and both broke down by income into identical pages.
  - Fixed generally: the per-measure split keeps one page when two measures' plans are the same.
  - The two st6 rows now use your wording and figures: Yale $17,633, Harvard $8,697, $0–30,000, 2023-24.
- **Feedback (a to e).**
  - A thumb click confirms ("Thanks, your rating was recorded."), and Send always confirms.
  - "No thanks" closes the box and keeps the rating. The box also closes at the next question, because it is shown only under the latest answer.
  - One rating is one record. A comment, or the other thumb, updates the saved record for the same question id:
    - on disk, an `update` line;
    - in the hosted sheet, the row's cells are updated, falling back to a new row if that row isn't found.
  - Tests cover each case: thumb only; empty Send; comment and Send; No thanks; a new question; the other thumb. They also cover the sheet update.
- **Duplicates so far:**
  - The local feedback file has 2 rows, with no duplicates.
  - I couldn't read the hosted sheet here (no credentials). Under the old code, every comment sent wrote a second row for the same question.

Line counts: the question path (`path/*.py`) is 5,560 lines. resolve.py is 1,779, shortlist.py 761, fetch.py 711, trend.py 702, answer.py 399, show.py 219, log.py 211.

Prompt: 1,509 words of 1,520 (unchanged).

## 2. Tests

616 tests, all pass (`logs/st6c_tests_full.log`).

## 3. The eight st6 turns (two tries each, Haiku)

| Turn | Before the third-round fixes (after3) | Final (after4) |
| --- | --- | --- |
| CS enrollment, 5 years | 2/2: nine-fields message, degrees offer | 2/2 |
| Yale CS degrees by level, 10 years | 1/2 (one "no tested breakdown" decline) | 1/2 (see note) |
| MIT CS degrees by level | 2/2 (342 / 261 / 100, total 703) | 2/2 |
| MIT math degrees by level | 2/2 (98 / 0 / 26, Mathematics 27.01) | 2/2 |
| Yale CS bachelor's | 2/2 (150, with the second-majors offer) | 1/2 (see note) |
| … include second majors | 2/2 (176) | 1/2 (follows the turn before) |
| Yale net price under $30k | 2/2 ($17,633, 2023-24) | 2/2 |
| … compare to Harvard | 1/2 (right figures, but the page twice) | 2/2 ($17,633 beside $8,697) |

Notes on the final misses (all Haiku readings, which vary from try to try):
- **Yale CS bachelor's, try 0:** Haiku chose CIP 11.07 alone instead of the reviewed combined row (11.01 + 11.07). Yale reports nothing under 11.07, so the page said "no value". Both rows are in the shortlist.
- **Yale by level, try 0:** Haiku asked for three degree levels as three measures rather than a breakdown. The answer is right: associate no value, bachelor's and master's by year.
- **Yale by level, try 1:** Haiku asked for all-fields degree measures with a field breakdown limited to computer science. Replaying that request showed a weakness in the new per-measure split, open point 1 below.

## 4. Question-set run (haiku_step6, graded by hand: 23 carried, 56 reviewed, stamped)

| Run | Full set | Real users' questions | Due by Part 5d | Median turn |
| --- | --- | --- | --- | --- |
| haiku_step53h | 150/159 (94.3%) | 62/66 | 114/119 | 8.84 s |
| haiku_step53i | 147/159 (92.5%) | 60/66 | 112/119 | 9.46 s |
| **haiku_step6** | **150/159 (94.3%)** | **62/66** | **114/119** | 9.06 s |

Against haiku_step53i: 6 gained, 5 lost.
- **Gained:** bw16, bw29, log 60.4, log 60.5, o45 transfers, o45 sticker vs net.
- **Lost:** all five are Haiku readings, and none is on a turn this round touched:
  - bw19: only the SAT medians;
  - bw21: read "tamu" as the A&M system;
  - bw38: declined international students;
  - bw53: dropped the private nonprofit filter;
  - o45 net price lag: a correct explanation, but given as a decline.

Turns this round touched:
- Marian degrees, ten years, by level: answered.
- ASU Pell: answered.
- Smith housing: answered.
- Big Ten plus Notre Dame: now answers, but as a top-10 ranking that leaves Notre Dame out (graded wrong; it was wrong before too).

## 5. Conversation run (haiku_step6c, 71 conversations)

| Set | haiku_step53f | haiku_step6c |
| --- | --- | --- |
| About | 31/40 | **33/40** |
| Conversation | 53/83 | 49/83 |
| Manual | 4/11 | 14/19 (8 new rows, all pass) |
| Step 5 rows | 10/11 | 11/11 |
| Whole set, turns | 98/145 | 107/153 |

The about set did not drop. Conversation turns: 12 gained, 7 lost. I checked all seven losses: each is a Haiku reading or follow-up wording, not a change from this round.
- C30.5: "and by school" dropped the total over the period.
- C15.2: summed ten years into one total instead of a row per year.
- C13.2: declined instead of asking.
- C10.2 and C10.3: a question in place of a picker or a decline.
- C09.3: "What is college scorecard" declined without a request.
- b04.1: a school picker for "Ohio State".
- b01: dropped the private nonprofit group.

## 6. Dataset revision

One revision was published (`scripts/publish_dataset.py`): `d8af35770c8eed862eba44e54126a40a29bd0977`, written to `dataset_revision.txt`. `dataset_check.py` confirms the dictionary matches it. Render's `IPEDS_V2_DATASET_REVISION` must be set to this id when the code is pushed.

## 7. Open points

1. **The per-measure split with an all-fields reading.** I replayed the Yale try-1 request (degree levels on all fields, field breakdown limited to computer science, ten years). It showed three things:
   - every page's "Interpreted as" names all the measures;
   - the breakdown shows every field instead of computer science alone;
   - the first page hit the 20-second limit.

   The model reading was wrong in the first place, but the page should say what it shows. I suggest fixing it next round, in the split step (resolve) and the breakdown's named parts.
2. **No chart for the net-price-by-income table.** It mixes dollars and counts, so by the chart rule only the table is shown.
3. **"nursing degrees" synonym:** it contains the generic word "degrees" (noted earlier).
4. **Shortlist row order** can vary between runs (set iteration). It doesn't change which rows are listed.
5. **Big Ten plus Notre Dame** is read as a top-10 ranking. A group plus named schools needs every member shown, not a top 10.
6. **The post-master's case** from your session wasn't reproduced.

---

# Fourth round (owner order 2026-12-09, before the push)

## 1. The per-measure split (open point 1, fixed)

- **Cause.** Haiku stated the degree levels on the detailed completions table and also chose the reading "degrees: Degrees by level". The reading added each level again as a summary measure, which then switched to the same detailed table. So every level was there twice, and each split page carried all of them. The 20-second limit came from the same thing: seven measures × 38 fields × ten years on one page.
- **Fixes, all general:**
  - A reading adds no copy of a measure stated in its detailed form (`fill_reading`, through `detail_links`).
  - A rows breakdown keeps only the set's own parts that are named.
  - A named field that isn't one of the set's parts (a subject or a series) becomes the measure's row, and the breakdown is dropped (`parts_as_rows`).
  - Trend columns of one measure at several rows name their row (`trend.py`).
- **Replayed request** (levels on all fields, field breakdown = computer science, ten years): one page, 3.4 s. Each column names its level; the 2023-24 figures are bachelor's 150, master's 77, research doctorates 6. No other field appears.
- **Normal cases tested:** one named part of the set; no part named, so every field; split pages that each name only their own measure.

## 2. Subject over code

- **The rule:** where a subject and a single code share a name, the shortlist offers the subject, unless the question names the code ("CIP 11.07"). It applies within the subject's own table, so the programs table is unaffected.
- **The 12 clashes,** all on completions CIPCODE: computer science 11.07, data science 30.70, economics 45.06, education 13, engineering 14, journalism 09.04 (against "Communication and journalism"), mathematics and statistics 27, physical sciences 40, psychology 42, public health 51.22, social work 44.07, statistics 27.05.
  - 11 of these subjects are exactly one code, so only computer science changes the figures.
  - A one-code subject is read as its code (`one_code_subjects`), so series within a family still work.
- **"How many computer science bachelor's degrees did Yale award?":** 5 of 5 tries gave the subject, 150.
- **Tests changed:** they now send what the model is shown. The P4 look-around test now checks that 11.07 is not listed beside the subject.

## 3. Yale's $0–30,000 net price, direct query

$17,633, from table `COST2_2024_NetPrice` (2024-25 release) and `COST2_NETPRICE` in the slice (year 2024):
- variable `NPT412`: average net price, income $0–30,000, students awarded Title IV aid, 2023-24, private schools;
- row UNITID 130794.

Harvard (166027) is $8,697. All incomes (`NPT42`): Yale $23,777, Harvard $19,066.

## 4. Runs on the final code

st6, eight turns, two tries: **16 of 16.** Yale by level shows 150 / 77 / 6. Net price shows $17,633 beside $8,697 on one page.

Conversation runs (6d was before the last two fixes, 6e on the final code):

| Set | 5.2c to 5.3f (8 runs) | haiku_step6c | haiku_step6d | **haiku_step6e** |
| --- | --- | --- | --- | --- |
| Conversation | 49 to 53 | 49 | 55 | **55** |
| About | 28 to 32 | 33 | 30 | **27** |
| Manual | 3 to 8 of 11 | 14/19 | 14/19 | **15/19** |
| Step 5 rows | 7/8 to 10/11 | 11/11 | 9/11 | **10/11** |

- **The conversation set** is back in range: 55, above the usual 49 to 53.
- **The about set** is at 27, one below its usual range. Its losses are all replies about the last answer, cut by the reply check:
  - b03.2 and b03.3 quoted option numbers, which aren't in the answer;
  - b04.2 followed a school picker;
  - b08.2 talked about IPEDS without naming its row.

  The check is the same across 6c, 6d and 6e. The decline rule (owner order 2026-12-08) cuts 7 replies in every run, and 6c scored 33 under it. So this is Haiku varying, not this round's code. The three runs average 30.
- **Touched turns:** all eight st6 rows and the step 5 net-price rows pass in 6e.
  - C31.2 and C31.3 (computer science nationally, ten years) asked "first majors or first and second?" this time. That was Haiku's choice; the subject row is read the same way.
  - st5_gr_hisp_women was declined by Haiku in 6d and 6e; it passed in 6c.
- **One expectation needs your decision:** `manual:st6_yale_cs_levels` expects operation "breakdown".
  - When Haiku asks for degree measures with computer science as a field breakdown, the request now becomes one column per level. The page meets the row's must-show and must-not checks, but the request check fails (6d).
  - In 6e Haiku chose the "awards by level" breakdown, and the row passed.
  - Options: accept "schools" for that row as well, or keep it as it is.

## 5. Dataset, history and push steps

- **Dataset:** no dictionary file changed in this round, and `dataset_check.py` confirms the dictionary matches revision `d8af35770c8eed862eba44e54126a40a29bd0977`. No republish is needed.
- **History check:**
  - no keys in any commit or in the changes;
  - no log, data, database, secrets or question-log file has ever been committed, and the ignore rules cover them;
  - the new scorecards hold no session ids.
  - Nothing is waiting to be pushed: every change is uncommitted.
- **Not included without your say:** `1793981630272.jpg` (an image in the folder root) and the planning files `docs/README.md`, `docs/V2_IMPROVEMENT_PLAN.md`, `docs/archive/V3_PROPOSAL_2026-12-06_backup.md`.
- **Push steps, on your go:**
  1. `git add` the changed code, tests, dictionary, DECISIONS, docs and reports, and `dataset_revision.txt`.
  2. One commit for step 6.
  3. `git push origin main`; the pre-push hook runs `dataset_check.py`.
  4. In Render, set `IPEDS_V2_DATASET_REVISION` to `d8af35770c8eed862eba44e54126a40a29bd0977` and redeploy.
  5. Smoke-check the hosted app: net price for Yale and Harvard, and the feedback buttons.

Tests: 622, all pass (`logs/st6g_tests_full.log`).

Line counts: the question path is 5,638 lines; resolve.py is 1,845.

## 6. Owner decisions at the push (2026-12-09)

- **`manual:st6_yale_cs_levels` accepts either form:** operation `breakdown|schools`, with measures `C_A.CTOTALT || C_A.CTOTALT` (×6). It now passes in both 6d and 6e.
- The conversation test that checks the row's measures now strips the spaces around `||` alternatives.
- **Committed:** `docs/V2_IMPROVEMENT_PLAN.md`, `docs/V3_PROPOSAL.md` and `docs/archive/V3_PROPOSAL_2026-12-06_backup.md`.
- **Left out:** the image `1793981630272.jpg`, and `docs/README.md`, which wasn't named. `docs/V3_PROPOSAL_NEW.md` no longer existed.
- Render's `IPEDS_V2_DATASET_REVISION` was set by the owner.

## 7. Next round, first item (owner)

The reply check removes replies about the answer that mention option or offer numbers ("option 2"), because those numbers aren't in the answer. The about set went 33 → 30 → 27 over the last three runs. Diagnose this, and exempt offer and option numbers from the number check.
