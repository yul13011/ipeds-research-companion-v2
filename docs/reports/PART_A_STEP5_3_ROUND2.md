# Step 5.3, one round of fixes before publishing

Date: 2026-12-04. Follows `PART_A_STEP5_3_FINISH.md` and the owner's review of it. Every decision is in `dictionary/DECISIONS.md`, under "2026-12-04: step 5.3, one round of fixes before publishing".

## 1. The four fixes

**1. The shortlist's per-table limit (general change; built).**
- **The rule:** each table still keeps its five best set-up measures. Then any further measure from that table that scores at least 0.8 of the fifth one's score is added on top, up to eight per table. It never takes another measure's place. The settings are `CLOSE` and `PER_TABLE_MOST` in `path/shortlist.py`.
- **Size effect** across the 394 evaluation questions:

| | Before | After |
| --- | --- | --- |
| Measures listed, mean | 38.2 | 40.0 |
| Measures listed, largest | 64 | 64 |
| Rendered shortlist, mean words | 2,338 | 2,379 |

- 241 questions gained about 3 measures each.
- **Smith:** all three student services are now listed (counselling, placement, childcare). In the question set, both Smith turns are right again (3 of 3 columns).
- **Net price bands:** the two totals are listed, and no band columns.

**2. Women's colleges (diagnosed and fixed; built).**
- **Diagnosis:** the group's shortlist line was unchanged since 5.2, and so was the request. The model's reply type had changed:
  - In 5.3, Haiku sent "decline, missing: group", together with the full request for Mount Holyoke with the group removed.
  - The app turned that into "not found".
- **The fix is general, in the decline step.** When the model declines for a missing group and its request names schools and measures, the app answers the named schools and adds a line. The line is a new terms.csv message, **drafted for your approval**: "The comparison group asked for has no list of schools in IPEDS, so only the schools named are shown."
- **Results:**
  - Trials: 2 of 2 answered (36%, with the line).
  - Conversation run: m01 turn 1 passes.
- **New side effect:** in turn 2 ("Compare to other women's colleges"), the app now repeats Mount Holyoke's rate with the line. The expectation is an offer: name the schools, or a related group. Turn 3 ("Yes") then has nothing to carry out. Before, turns 2 and 3 also failed, but by declining.

**3. Change order, OMCHRT 30–42 (built).**
- The first-year synonyms are removed.
- The "IPEDS counts first-time students" statement is replaced with: "Transfer-in (non-first-time) students: they entered this school with college credit earned elsewhere."
- Every label starts "Transfer-in (non-first-time)".

**4. DRVOM Pell columns renamed (built). The goal is not reached.**
- **What changed:**
  - The 18 first-time full-time Pell and non-Pell columns now end "(first-time full-time students only)".
  - I gave the other three cohorts' Pell columns the same pattern (54 in all): "first-time part-time students only", and "transfer-in (non-first-time) full-time / part-time students only". Without that, they would still read as all Pell students.
- **What the test question gives:** "8-year completion rate for Pell recipients at ASU" still doesn't reach the Outcome Measures Pell set. Haiku now answers 61%, labelled "first-time full-time students only". That figure is honest, but it is not the whole-cohort Pell rate (63.0%).
- **Why:** the award rate is not on that question's shortlist. It ranks 81st, because the 36 DRVOM Pell columns all match "Pell" and "8 years" in their names, and the rate's name has neither word.
- **Two tries, both taken back:**
  - "8-year" synonyms on the rate row;
  - searching the rate by its sets' names, at the code-label weight. That raised it only to 45.6 against the Pell columns' 65.
- **Proposal, not built:** let a DRVOM Pell column point to the Outcome Measures rate and set, the way `detailed_measure` already points summary counts to detailed ones. The shortlist would then offer the "By Pell status" set on the column Haiku picks.
  - Cost: one measures.csv column value for the 8 award columns, about 15 lines in the shortlist and resolve steps, and tests.
  - Alternatively, accept the labelled first-time full-time answer.

## 2. Tests, lines, prompt

- **Tests:** 557, all pass after the full rebuild (4 new: the transfer-in rows, the Pell names, Smith's three services, a group decline that answers the named schools).
- **Question path (`path/`):** 5,160 lines (+18 this round: shortlist +7, resolve +9, and small changes elsewhere).
- **Instruction prompt:** 1,497 words against the 1,520 cap, unchanged.

## 3. Measurement (one run each, as ordered)

**Question set, run haiku_step53h** (246 turns):
- 29 grades carried over; 50 reviewed by hand; stamped.
- Of the 50, 30 had the same measures, schools and figures as the last graded run, and 20 changed.

| | 5.2 | 5.3 g | **5.3 h (this round)** |
| --- | --- | --- | --- |
| Full set, right or acceptable | 121 of 128 | 119 | **122** |
| Real users' questions | 61 of 66 | 59 | **62** |
| Due by Part 5d | 101 of 108 | 100 | **103** |
| Trend: measure / schools read right | 18 / 19 | 18 / 19 | 18 / 19 |
| Median turn | 8.1 s | 9.0 s | 8.8 s |
| Cost | $0.32 | $0.32 | $0.32 |

Gains against 5.3 g:
- Smith's services, in both the log turn and the FAQ turn;
- WSU Tech's five-year trend against Kansas two-year schools;
- the two "example set" turns of conversation 58.

**Conversation run, haiku_step53e** (65 conversations):

| Run | Conversation turns | About | Manual | Step 5 rows |
| --- | --- | --- | --- | --- |
| 5.2 a / b / d | 50 / 53 / 52 of 83 | 26 / 30 / 29 of 40 | 5 / 6 / 7 of 11 | 7 of 8 |
| 5.3 c / d | 49 / 53 | 31 / 29 | 3 / 5 | 10 / 10 of 11 |
| **5.3 e (this round)** | **52** | **29** | **3** | **9 of 11** |

The conversation and about turns are within the usual range.

The step 5 rows lost one turn: the Harvard $30k–$110k range. **This exposes a general fault, which I have not fixed.**
- Haiku sent the request as operation "schools", with the family-income breakdown, its three bands and "combine" filled in.
- The app ignored the breakdown without a word, and showed the all-incomes figure ($19,066).
- With operation "breakdown", it answers $4,218, as in the last four runs.
- A breakdown carried in any operation should either be used or be named as left out. That is a fix in the resolve step, about 5 lines plus a test. **Proposed, not built.**

**Publishing condition met:** the question set is at least 121 (122), and the conversations are within range.

## 4. Publish, commit, deploy

**Done:**
- **Full rebuild** (`build_dictionary.py --full`): the set results match the fast path (372 loaded, 43 failed, 28 no data, 1 additive). `docs/DATABASE.md` was rewritten.
- **Tests after the full rebuild:** 557, all pass.
- **Published dataset revision `540550eceff053f13d8a76a0f7d2313639f2b4e8`** (3.60 GB; sha256 `c4cd934e…`). It is written to `dataset_revision.txt`, and `scripts/dataset_check.py` reports a match.
- **History check:**
  - no API or Hugging Face keys in the git history or in the files committed;
  - no `logs/`, `data/`, `.sqlite`, question log, secrets or `.env` file tracked.
- **Committed and pushed** to GitHub `main`.

**Deploy steps for you on Render:**
1. **Shell:**
   - Run `du -sh /var/data/v2/*`.
   - Remove the old copy: `rm -rf /var/data/v2/ee88da815f27b53ca3518db5ebfb44f076538c7b`.
   - Run `df -h /var/data`: at least 4G must be free.
   - Keep `739820f9…`: it is the running copy and the way back. Don't remove `/var/data/v2/logs`.
2. **Environment:** set `IPEDS_V2_DATASET_REVISION` = `540550eceff053f13d8a76a0f7d2313639f2b4e8`, with **Save only**.
3. **Manual Deploy → Deploy latest commit.**
4. **Logs:** expect `downloading …`, `downloaded 3.6 GB`, `dictionary check passed`, `index ready`, then Live.
5. **Check on the page:**
   - "net price at Harvard for families earning $30,000 to $110,000": combined $4,218, 252 students. If Haiku answers $19,066, that is the fault in section 3; ask again.
   - "graduation rate by race at Georgia State": 52.8% for all students.
   - "Outcome Measures award rate by entering cohort at Arizona State University Campus Immersion": 68.2% for all entering students.
   - "How does Mount Holyoke's admission rate compare with other women's colleges?": 36%, with the line about the group.

**Rollback:** set the revision back to `739820f9…` (Save only), then Events → Rollback to the previous deploy.

## 5. Open items, for your decision

1. Approve the wording of the "group not available, schools shown" message.
2. Women's colleges turn 2: should a repeated group request make an offer rather than repeat the school's figure?
3. Item 4: the link from DRVOM Pell columns to the Outcome Measures set (proposal above), or accept the labelled first-time full-time answer.
4. A breakdown ignored under another operation (section 3): build the general fix?
5. The DRVOM columns of the transfer-in cohorts (`OM3…`, `OM4…`) still carry the first-year synonyms and the "IPEDS counts first-time students" statement. This is the same error as the OMCHRT rows, but it was outside this change order.
