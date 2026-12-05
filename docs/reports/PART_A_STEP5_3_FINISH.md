# Step 5.3, finished: the two fixes, Outcome Measures, the measurement, and the path to deploy

Date: 2026-12-04. Follows `PART_A_STEP5_3.md` (approved). Every decision is in `dictionary/DECISIONS.md` (2026-12-04). Nothing is committed or pushed.

## 1. What was built

**Fix 1, the shortlist for side-by-side sets.**
- When a side-by-side set (net price by family income) is listed, its band columns are left off the measure list, and the two totals take the first band's place. The set's own line already lists every band.
- Harvard, $30k to $110k: before, 1 of 3 trials answered; now 3 of 3 trials, and both conversation runs that followed.

**Fix 2, the GR count columns are named as counts.**
- They now read "Graduation-rate cohort and completers (counts): Hispanic or Latino women", and so on.
- **The count was 29 columns, not the 47 my report said.** The Pell table's count columns already say "number" or "cohort", and `GRTOTLT` already had a count name.
- "Graduation rate for Hispanic women at Harvard": 2 of 2 trials now use the rate broken down by race and gender (100%, 84 students). In the two conversation runs it still declined, though: Haiku said it had only "the Hispanic rate". See section 3.

**The net price expectations** now accept one total, or both kinds' totals together.
- The conversation grader reads ` || ` in `measures` as whole alternative lists (documented in `docs/evaluation/README.md`).
- Both net price rows passed in both runs.

**Family 3, Outcome Measures, built to your five decisions:**

| | |
| --- | --- |
| Mechanism | No new one. `rate_breakdown` also takes a rows set of the rate's category column (`OMCHRT`): each part's rate is its awards over its adjusted cohort at that code. About 15 lines. |
| Sets | "By entering cohort" (10–40), "By entering cohort and Pell status" (11–42), and the existing Pell set, **renamed "By Pell status"** so "Interpreted as" reads "broken down by Pell status" (it read "broken down outcome measures by pell status"). All three add up at every school for every count the rates read. |
| 1. Labels | "First-time, full-time", "First-time, part-time", "Transfer-in (non-first-time), full-time", "Transfer-in, part-time", and "…, Pell recipients" / "…, not Pell recipients"; "Pell recipients", "Not Pell recipients" |
| 2. Window | 8 years by default; new `rates.csv` row "Award within six years (Outcome Measures)", used only when asked |
| 3. Cohort by Pell | included |
| 4. Second figure | "Still enrolled or enrolled elsewhere (no award here)" beside each part of the 8-year rate. It is a new `rates.csv` row, `OMENRYI + OMENRAI` over `OMACHRT`: a count may now add columns, and a school missing either is missing, never zero. It equals IPEDS's published `OMENRTP` on all 47,009 rows. It is not shown beside the 6-year rate, because IPEDS reports enrollment status only at 8 years. |
| 5. Conventions | as graduation rates: cohort beside every rate, small-cohort warning under 30, groups combined only when named, "no students in this cohort" for a blank |

**Answers (award within 8 years, entered 2016-17; all in the tests):**

| Entering students | Rate | Cohort | Still enrolled or elsewhere |
| --- | --- | --- | --- |
| ASU, first-time full-time | 68.5% | 11,795 | 20.6% |
| ASU, first-time part-time | 19.1% | 141 | 53.9% |
| ASU, transfer-in full-time | 73.0% | 6,207 | 16.7% |
| ASU, transfer-in part-time | 50.3% | 1,524 | 28.5% |
| ASU, all entering students | 68.2% | 19,667 | 20.2% |
| ASU, Pell / not Pell | 63.0% / 71.0% | 6,997 / 12,670 | 21.7% / 19.4% |
| Ivy League pooled, first-time full-time / all | 96.8% / 96.3% | 14,467 / 16,274 | 1.5% / 1.5% |
| Northern Virginia, first-time part-time Pell + transfer-in part-time Pell, combined | 22.9% | 1,876 | 19.2% |
| ASU, 6 years, first-time full-time (no second figure) | 66.8% | 11,795 | |

**Two smaller general fixes found on the way:**
- **The build now removes a renamed or removed set of either kind** (before, only sets stored as columns). The old Pell set name had been left behind.
- **A group shown school by school under the "schools" operation** used to decline with "Which school do you mean?". It now lists each school, as the group, rank and list operations already did. The measurement found this: "Compare Ivy League admission rates in fall 2024" came back in that form, which also failed its follow-up turn.

**In trials, Outcome Measures questions don't yet reach the new sets on their own.**
- "8-year completion rate for Pell recipients at ASU" chose `DRVOM`'s first-time full-time Pell column (61%), a narrower reading.
- "Part-time transfer students at Northern Virginia…" chose the cohort's row of the award percent (15%), which is right.
- The breakdowns work when the request names the set.

**Tests: 553, all pass** (11 new: 8 Outcome Measures, the count names, the grader's alternatives, schools shown under "schools"; one shortlist test rewritten for fix 1).

**Lines:**
- Question path (`path/`): 5,142 lines, +248 for all of 5.3 (resolve +96, fetch +82, shortlist +64, request +6).
- `build/build_dictionary.py`: +50.
- `scripts/dataset_check.py`: 151.

**Instruction prompt: 1,497 words, against the 1,520 cap** (and the 2,500 limit). The instructions are unchanged.

## 2. Measurement

**Conversation runs** (65 conversations each):

| Run | Conversation turns | About | Manual | Step 5 rows |
| --- | --- | --- | --- | --- |
| 5.2 a / b / d | 50 / 53 / 52 of 83 | 26 / 30 / 29 of 40 | 5 / 6 / 7 of 11 | 7 of 8 |
| 5.3 a / b (before the fixes) | 52 / 52 | 31 / 32 | 4 / 5 | 10 / 9 of 11 |
| **5.3 c / d (with the fixes)** | **49 / 53** | **31 / 29** | **3 / 5** | **10 / 10 of 11** |

The conversation and about turns are level with 5.2. The manual turns are lower; most of the gap is women's colleges (below).

**Question set** (246 turns, each run reviewed by hand and stamped):

| | 5.2 | 5.3 (before the fixes) | 5.3 f (with the fixes) | **5.3 g (with the "schools" fix too)** |
| --- | --- | --- | --- | --- |
| Full set, right or acceptable | 121 of 128 | 120 | 118 | **119** |
| Real users' questions | 61 of 66 | 61 | 59 | **59** |
| Due by Part 5d | 101 of 108 | 100 | 100 | 100 |
| Trend: measure / schools read right | 18 / 19 | 17 / 19 | 18 / 19 | 18 / 19 |
| Median turn | 8.1 s | 9.4 s | 9.0 s | 9.0 s |
| Cost | $0.32 | $0.31 | $0.32 | $0.32 |

**There is a small drop against 5.2: 119 against 121, and 59 against 61 for real users.** Turn by turn, the turns wrong in the last run that were right in 5.2:

| Turn | 5.2 → 5.3, 5.3 f, 5.3 g | What happened | Caused by 5.3? |
| --- | --- | --- | --- |
| Smith: counselling, placement **and on-campus childcare** | right → wrong in all three | The day-care column (`IC.STUSRV8`) now ranks sixth among the institutional-characteristics measures, and the shortlist keeps five per table. Small shifts in search scores from the new dictionary text pushed it off; the answer leaves childcare out without a word. | **Yes, indirectly** (shortlist ranking) |
| "What is the universe with the lowest net cost?" | asked → wrong, right, wrong | answered with a definition | no: Haiku's choice; it moves between runs |
| WSU Tech against Kansas community colleges | asked → asked, wrong, wrong | Haiku said there is no group for Kansas community colleges | no: no change touches it |
| STEM enrollment and graduation | wrong → asked, asked, wrong | Haiku's choice | no |

Women's colleges (conversation set, m01 turn 1) declined in all four 5.3 runs, after passing all three 5.2 runs. The group was already marked "not available" in 5.2. Then, Haiku answered the part it could (Mount Holyoke's rate alone). Now it writes "I can show Mount Holyoke's rate on its own" but sends no request, so the app declines. The 5.3 changes don't touch this path, but the change has lasted across four runs.

**Read:** two of the three lost question-set turns move between runs. One (the childcare service) is a real knock-on effect of 5.3, through the shortlist's per-table limit.

## 3. Open items, for your decision

1. **The drop.** I have not published the 5.3 dataset revision, because your condition was "no drop" and the question set is 2 below 5.2. Options:
   - accept the drop as run-to-run variation plus one shortlist knock-on, and publish now;
   - or first fix the childcare ranking. A general change to the shortlist's per-table limit is a proposal, not a patch: about 5 lines in `path/shortlist.py`, plus one question-set run.
2. **Hispanic women in the conversation runs:** the rename fixed the trials but not the runs. A further general step would show the race-by-gender set's parts on the rate's own line. That is a shortlist change; I propose rather than build it.
3. **Women's colleges:** lasting across four runs. To look at next with the "say but no request" path, where Haiku says what it can show but sends nothing. That path is general and would also cover other half-answerable questions.
4. **A pre-existing dictionary error found:** the `OMCHRT` rows for transfer-in cohorts (30–42) carry first-time synonyms ("first-year; freshman") and the statement "IPEDS counts first-time students (new to college)". Both are wrong for transfer students. They are not used by the new breakdowns, but they appear when such a row is chosen. A change order would clear them.
5. **Deploy:** see section 4.

## 4. Full rebuild, dataset revision, history check, deploy steps

**Done:**
- **Full rebuild** (`build_dictionary.py --full`): no problems. The set results match the fast path exactly (372 loaded, 43 failed, 28 no data, 1 additive). `docs/DATABASE.md` was rewritten.
- **Tests after the full rebuild:** 553, all pass.
- **History check:**
  - no API or Hugging Face keys anywhere in the git history or in the files to be committed;
  - no `logs/`, `data/`, `.sqlite`, question log, secrets or `.env` file tracked or waiting to be added.
  - The files to be added are the reports, scorecards, `scripts/dataset_check.py` and `dataset_revision.txt`.
- **The pre-push check** reports `category_codes.csv`, `measures.csv`, `rates.csv` and `terms.csv` as different from revision 739820f9, and stops the push. That is correct until a 5.3 revision is published.

**Held for your word (section 3, item 1):** publishing the 5.3 revision. Once you say go:
1. `scripts/publish_dataset.py`: uploads the rebuilt database (about 3.6 GB) as a new revision and writes `dataset_revision.txt`. Then `scripts/dataset_check.py` must report a match.
2. Commit (on your say-so) the 5.3 code, dictionary, tests, reports and `dataset_revision.txt`, then push. The pre-push hook rechecks the revision.

**Deploy steps for you on Render** (the same as for 739820f9; I'll give the new id):
1. **Shell:** `du -sh /var/data/v2/*`, then remove the **ee88da…** folder (`rm -rf /var/data/v2/ee88da815f27b53ca3518db5ebfb44f076538c7b`), then `df -h /var/data` (at least 4G free). Keep 739820f9: it is the running copy and the way back. Don't remove `/var/data/v2/logs`.
2. **Environment:** set `IPEDS_V2_DATASET_REVISION` to the new id, with **Save only**.
3. **Manual Deploy → Deploy latest commit** (the 5.3 commit).
4. **Logs:** `downloading …`, `downloaded 3.x GB`, `dictionary check passed`, `index ready`, then Live.
5. **Check on the page:** "net price at Harvard for families earning $30,000 to $110,000" (combined $4,218, 252 students), "graduation rate by race at Georgia State" (52.8% for all students), and "Outcome Measures award rate by entering cohort at Arizona State University Campus Immersion" (68.2% for all entering students).

**Rollback:** set the revision back to 739820f9 (Save only), then Events → Rollback to the previous deploy.
