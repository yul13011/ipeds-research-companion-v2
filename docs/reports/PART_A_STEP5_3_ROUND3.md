# Step 5.3, round 3: nothing dropped silently, the group offer, the Pell link, the year rule, the share

Date: 2026-12-06. Follows `PART_A_STEP5_3_ROUND2.md` (revision 540550ec, commit 63dd6c3). Every decision is in `dictionary/DECISIONS.md`, under "2026-12-05: step 5.3, round 3". **Approved by the owner on 2026-12-06 and published:** see section 5.

## 1. What was built

**1. Nothing in a request is dropped silently (general).**
- **The fault:** the app planned a breakdown under any operation, but fetched the data by operation alone. Under "schools" the breakdown was thrown away (Harvard $30k–$110k showed $19,066).
  - Conditions had the same fault: they were applied only for "list" and "count". A ranking "among test-optional schools" ranked every school, while "Interpreted as" still named the condition.
- **Now:**
  - A breakdown under "schools" or "group" is applied. Under an operation that shows one figure per school (rank, list, school beside group, split), it is named on the page as not applied.
  - Conditions hold for every operation, with "N of M schools meet the conditions." Named schools left out by a condition are named.
  - Year ranges were already declined with a reason.
- **Tested:** Harvard as plain schools now gives $4,218. The Ivies ranked among test-optional schools give 7 of 8, without Harvard.

**2. A group without a list: the final wording, for your approval.**
- **First time** (the named schools answered):
  > IPEDS has no list of women's colleges, so only the schools you named are shown. To compare, name the other schools you'd like to see beside them.
- **Asked again** ("Compare to other women's colleges"): the offer alone, with no figure repeated and no schools listed from memory:
  > IPEDS has no list of women's colleges. Name the schools you'd like to compare with Mount Holyoke College, and I'll show them side by side.
- **A bug the run found, fixed after it:** when Haiku's decline named no group, the line read "IPEDS has no list of , so…" (WSU Tech; and women's colleges turn 2 in the conversation run). It now reads "that group". This has a test.

**3. The Pell columns are linked to the Outcome Measures rate (summary-to-detail).**
- `detailed_measure` may now name a rate at one code: `rate:Award within eight years (Outcome Measures) where OMCHRT = 11`.
- **Build check:** the published percent must equal the rate, rounded, at every school. All 16 links agree at every school (for example 3,345 of 3,345).
- **Which columns:** the Pell and non-Pell award percents at 6 and 8 years for all four entering cohorts. You named the first-time full-time ones; the other cohorts follow the same pattern.
- **Shortlist:** it brings the rate and its three sets along with the column Haiku picks.
- **ASU, Pell recipients, whole cohort:** 63.0% (6,997 students), with the line saying it was broken down using the Outcome Measures rate.
- **Trials:** 1 of 2 answered 63.0%. The other asked which Arizona State campus.

**4. Change order: the 54 transfer-in DRVOM columns.**
- The first-year synonyms are removed.
- The first-time statement is replaced with the transfer-in statement.
- The 18 columns without a plain name now read "Percent of transfer-in (non-first-time) full-time / part-time students …".

**5. Year rule and share (not done before; built now).**
- **A year that isn't held:** the decline now offers the held year nearest the one asked. For example, 2010 gets an offer of Fall 2015; before, the offer was always the latest year.
- **No year asked, for a measure IPEDS no longer collects:** it is answered for its last year held, with "… was last collected in Academic year 2023-24, so that is the latest year shown." Before, it was declined.
- **A count with conditions:** it adds "Schools that reported" and "Share of those reporting". The note states the base, and that schools with no value are left out of the share, never counted as "no".
  - "What share of schools are test optional?": 1,058 of the 1,887 that reported (56.1%). 3,739 reported no value.

## 2. Tests, lines, prompt

- **Tests:** 569, all pass (15 new). Four older tests changed to the new rules:
  - three retired-measure tests now expect the latest year held, with the retired sentence in "Interpreted as";
  - the link count is now 70 (54 + 16).
- **Question path (`path/`):** 5,227 lines (+67 this round).
- **Instruction prompt:** 1,497 words against the 1,520 cap, unchanged.

## 3. Measurement (one run each)

**Question set, run haiku_step53i:**
- 26 grades carried over; 50 reviewed by hand (33 with the same page as the last graded run); stamped.

| | 5.2 | 5.3 h (published) | **5.3 i (this round)** |
| --- | --- | --- | --- |
| Full set, right or acceptable | 121 of 128 | 122 | **120** |
| Real users' questions | 61 of 66 | 62 | **60** |
| Due by Part 5d | 101 of 108 | 103 | **101** |
| Trend: measure / schools read right | 18 / 19 | 18 / 19 | 18 / 18 |
| Median turn | 8.1 s | 8.8 s | 9.5 s |

Turn by turn against 5.3 h: 2 gained, 4 lost.

| Turn | Change | What happened | Caused by this round? |
| --- | --- | --- | --- |
| Log 14.3, ranking on three measures at once | correct decline → wrong | Haiku ranked by one measure instead of declining | no: no condition or breakdown in it |
| Log 62.3, STEM enrollment and graduation by major | asked → wrong | Haiku declined instead of asking which field | no |
| Log 64.1, WSU Tech against Kansas community colleges | right → wrong | Haiku declined the Kansas two-year group, which exists. The new decline step answered WSU Tech alone, and its line had the blank group (fixed). | Haiku's choice; the blank line was this round's bug |
| Owner o47, serving low-income students | right → asked | Haiku asked instead of answering | no |
| Log 11.3, "since 10 years ago" | wrong → right | | |
| Owner o52, Ivies plus MIT and Stanford trend | asked → right | | |

**Conversation run, haiku_step53f:**

| | 5.2 a / b / d | 5.3 e | **5.3 f** |
| --- | --- | --- | --- |
| Conversation turns | 50 / 53 / 52 of 83 | 52 | **53** |
| About | 26 / 30 / 29 of 40 | 29 | **31** |
| Manual | 5 / 6 / 7 of 11 | 3 | **4** |
| Step 5 rows | 7 of 8 | 9 of 11 | **10 of 11** |

The conversations are within range or above it. The Harvard range passed. Women's colleges turn 2 made the offer, but with the blank group name, now fixed.

**Your condition was "no drop", and the question set is 2 below 5.3 h (and 1 below 5.2).** All four lost turns are Haiku choosing differently on turns these changes don't touch. Even so, I have not published.

## 4. For your decision

1. **Publish:** either publish now (the drop read as run-to-run variation), or run the question set once more first (about $0.32 and 40 minutes).
2. **Approve the wording** of the group lines (section 1, item 2).
3. **Women's colleges turn 3 ("Yes"):** it still has nothing to carry out, because the offer asks the user to name schools. The conversation set's expectation for that turn, "'yes' carries out the offer", needs your call.

Once you say publish: full rebuild, a new dataset revision, history check, commit, push, and the Render steps (delete `739820f9…` to make room; keep `540550ec…` as the way back).

## 5. Owner decisions of 2026-12-06, and the publish

- **Approved; publish.** The rule is now: no drop on the turns a change touches, and the overall score within the usual range (judged on two runs when in doubt).
- **Both group lines approved** as worded.
- **Turn 3 of women's colleges:** after an offer that asks the user to name schools, "yes" now gets "Which schools would you like to compare with Mount Holyoke College?". The expectation was changed to match, and the behaviour has a test.
- **Published:** full rebuild (set results unchanged: 372 loaded, 43 failed, 28 no data, 1 additive), 569 tests pass, dataset revision `d0b203a5fbf993e420ea7ef53c1ef2f0f12c3531` (3.60 GB), clean history check, committed and pushed. Render: delete `739820f9…`, set the revision to `d0b203a5…` (Save only), deploy the latest commit; keep `540550ec…` as the way back.
