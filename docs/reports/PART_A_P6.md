# Part A, end: the prompt audit, P6 measurement, full rebuild, dataset, deploy steps

Date: 2026-12-03. **Not committed. Not pushed. Not deployed.** Stop for review. The step 5 builds start only after the deploy (your decision, 2026-12-02).

## 1. Decisions recorded

`dictionary/DECISIONS.md` has two new sections:
- **"2026-12-02: step 5 diagnosis approved":**
  - the build order (2) → (1) → (3) → (4), with (2) including the value_labels indexing;
  - tables for review, one family at a time;
  - the weighted net price rule and its label;
  - everyday words for three families only;
  - aged 25 and older = 25-39 plus 40 and over;
  - "Interpreted as" names the exact IPEDS category and the year.
- **"2026-12-03: the prompt audit":** what was removed, what moved to code, and what stayed.

**Your question: which Ivy is not test optional in fall 2024?** **Harvard.** For `ADMCON7` (admission test scores), Harvard reported code **1, "Required to be considered for admission"**. The other seven reported code 5, "Considered but not required". Under step 5 (1), "Interpreted as" will name that category and the year.

## 2. The prompt audit

**What was removed:** rules that the code already enforces after the reply, or that the dictionary carries. Each was checked against the code that enforces it. The list is in DECISIONS.md.

**What moved to new code:**
- `resolve.py`: a UNITID the user types wins over the model's tag;
- `resolve.py`: a broad topic lists at most 15 measures (`TOPIC_MEASURES`);
- three new tests.

**What stayed:**
- **The T-tag rule** ("a question naming one measure of a reading gives that measure only"). I tried moving it to code, and four tests failed. After the reply, "bachelor's degrees" and "cost" look the same, so code can't tell them apart. The rule went back into the instructions.
- The years rule and `say_from` also stayed.

| | Before | After |
| --- | --- | --- |
| Instruction words | 1,560 | **1,396** (−164) |
| Prompt for the test question (`meta["prompt_words"]`) | 2,496 | **2,327** against the 2,500 limit |

### The score effect (two runs each, Haiku): **slightly worse, mainly more declines**

| Set | P4 (before the audit) | **P6 (after)** |
| --- | --- | --- |
| 31 conversations, turns | 53 / 52 of 83 | **49 / 52** |
| … conversations whole | 16 / 16 of 31 | **12 / 16** |
| … held back (third) | 22 / 23 of 27 | **19 / 21** |
| New rows (manual, finance, coverage), turns | 31 / 32 of 84 | **33 / 27** |
| "About" set, turns (one run) | 34 / 40 | **28 / 40**; inside the full conversation runs: 29 and 31 |
| Badly written set, by hand | 54 / 55 of 56 | **55 / 55** |
| Question set, scored and trend, by hand (stage 6) | 152 / 159 (haiku_reading, the last full review) | **151 / 147** |
| … real users' questions | 62 / 66 | **60 / 59** |
| Declines in the question set (246 turns) | 43 (reading), 38 (P2) | **51 / 51** |

**The declines are the clearest effect.** In each run, 11 or 12 questions were declined that neither earlier run declined. They fall into three groups:
- **Short replies to a question the app asked:**
  - "both", "yes", "yes please" and "1 ALL 2 trend 3 yes 4 broad" now get "I couldn't turn that into a question" or "no open offer".
  - The removed words "or chosen empty if none is open" are the likely cause.
- **"confirm 151786":** the model now declines instead of returning the number as a name. The new code handles a typed UNITID only when the model passes it on, so the removed UNITID line is still needed.
- **Definitions and broad requests:**
  - "What is a Title IV institution?", "sticker price vs net price" and "Total price or net price" are now declined, or answered as a decline.
  - "Does Smith offer counselling…", "connect enrollment and graduation in STEM", "FRCC against other Colorado community colleges" and "WSU Tech…" now get "couldn't find data".
  - The likely cause is the removed lines "never decide on your own that IPEDS lacks something" and "if only one part is outside IPEDS… do not decline". The code catches the "not in IPEDS" decline, but not the model giving up with "nothing found".

**My recommendation (your call):** put back four sentences, about 70 words, which the runs show code can't enforce:
1. "or chosen empty if none is open";
2. the UNITID line;
3. "never decide on your own that IPEDS lacks something";
4. "If only one part… return a request for the part that can be answered".

Keep the other removals. Then do one parallel run of the question set and the 31 conversations (about 25 minutes, about $0.50) before the push. The instructions would be about 1,466 words, still under the 1,560 they were before. This is a code change only: the dataset below doesn't change.

## 3. P6 runs (trial call first; parallel with 4 workers, then sequential)

Runs:
- `haiku_p6a` / `haiku_p6b`: the conversation runner's default source is now all 115 conversations (the 31, the new rows and the "about" set; 207 turns). The 31 are reported on their own above.
- `haiku_new_p6a` / `haiku_new_p6b`;
- `about_p6`;
- `haiku_bad_p6a` / `haiku_bad_p6b`;
- stage4 `haiku_p6a` / `haiku_p6b`.

Each pair is parallel first, then sequential.

| Timing and cost | Parallel (4 workers) | **Sequential** |
| --- | --- | --- |
| Median turn, 31 conversations | 9.2 s | **8.3 s** (P4: 8.4 s) |
| Median turn, question set | 8.5 s | **8.0 s** |
| Cost per turn, 31 conversations | $0.00135 | $0.00141 (P4: $0.0014) |
| Question set, 246 turns | $0.30 | $0.31 |
| All P6 runs together | about $1.75 | |

**The hand review** (`docs/stage4/review.csv`, stamped):
- **Badly written runs:** 3 turns carried over and 13 reviewed by hand.
- **Question-set runs:** 29 carried over and 132 reviewed by hand (88 distinct readings).
  - Few were carried because most answers changed in small ways (order of columns, a year span), and the rule carries only identical answers.
  - Every turn was reviewed once, as the end-of-part rule asks.

Grades worth your eye:
- **bw38 "uiuc intl students":** answered in both badly written runs (U.S. Nonresident enrollment). It was declined in P4.
- **bw30 "is miami dade the biggest community college":** declined in one badly written run (wrong), ranked public two-year colleges in the other (right).
- **faq_ma_distance, second run:** "offer distance education to undergraduates" was read as "any undergraduates enrolled exclusively at a distance". That misses schools offering courses with no exclusively-distance students, so I graded it wrong.
- **o52_coa_trend_mit (first run) and log 11 (second run):** "how has the cost changed since 2015" now shows 2015-16 and 2024-25 with the change, where before it showed all ten years. I graded these **acceptable**.
- **o52_bigten_plus_nd:** now the Big Ten and Notre Dame together, as its expectation says. It was wrong before, so this is a gain.
- **The remaining wrong readings:**
  - fu_netprice_narrow.2 drops the Ivy League, but the page now offers to keep it.
  - log 24.6 lists alphabetically instead of ranking.
  - log 60.5 is declined.
  - The other new automatic wrong readings are the declines in section 2.

The recorded results in `questions.csv` were put back on the baseline runs after grading, as in P4.

## 4. Full rebuild and tests

- **Full rebuild:** `build_dictionary.py --full` finished with status "finished" after the P6 runs.
  - Every year from 2015 to 2024 was tested.
  - The dictionary tables loaded (3,073 measures, 987 terms, 24 subjects).
  - The directory has 6,072 schools.
  - Breakdown sets: 331 loaded, 1 additive, 16 no data, 29 failed (unchanged since Stage 5a).
  - `docs/DATABASE.md` was rewritten.
- **Full test suite:** **503 tests, all pass** (6 minutes). That is 500 after P5, plus the three audit tests.

## 5. The dataset

Published with `scripts/publish_dataset.py` to `yul13011/ipeds-v2-data`: the database and its sha256 in one commit.
- **New revision: `ee88da815f27b53ca3518db5ebfb44f076538c7b`**
- sha256 `610746ef0d098799ea30feb0900316aebd7081dde42ab146dff5bdd8a0ad327a`, 3.6 GB.
- The hosted app keeps using the old revision until you change `IPEDS_V2_DATASET_REVISION`.

## 6. Line counts

- **Question path** (`path/`): 4,807 lines (−2 since P5).
- **Page** (`page/ui.py`): 458 lines, unchanged.

## 7. Deploy steps (Render)

The end-of-Part-A dataset revision covers every dictionary change from P1 to P5.

1. **Decide on the four sentences** (section 2). If you want them back, I restore them and run the one parallel run first.
2. **Environment, Save only** (one Save):
   - set `IPEDS_V2_DATASET_REVISION` = **`ee88da815f27b53ca3518db5ebfb44f076538c7b`** (write down the old value first, for rollback);
   - set `IPEDS_V2_TESTER_CODE` = a code of your choosing, as a secret.
3. **Shell:** `df -h /var/data` should show at least 4G free. The new copy downloads next to the old one.
4. **Push the code** to `main`, only on your say-so and after the history check for keys, logs and data. Auto-Deploy starts the deploy.
5. **Logs:** expect `downloading …`, `downloaded 3.4x GB`, `index ready`, then Live.
   - If you see `NOT STARTING: the database does not match the dictionary`, the revision and the code don't match; the old deploy keeps serving.
6. **Check:**
   - Open `https://<the app's address>/?tester=<code>` and ask "Is Yale test optional?".
   - Expect the steps and a Stop button while it works, then "How I got this answer".
   - Click a thumb and send a comment.
   - In the sheet: the new row has `who` = owner and a `question_id`, and the feedback tab exists.
   - In a private window, ask one question without the code: `who` = user.
7. **After a few days,** remove the old revision's folder (`UPDATING.md`, step 7).

## 8. For your review

1. **The prompt audit:** keep it as is, or put back the four sentences (recommended) with one confirming run before the push?
2. **The grades** in section 3: are you content with "acceptable" for the cost change shown as two years, and "wrong" for distance education as exclusively distance?
3. **The deploy:** go ahead with the steps above once 1 is settled.

---

## 9. After your review (2026-12-03): four sentences put back, one confirming run

**What changed:**
- **Put back in the instructions:**
  - "or chosen empty if none is open";
  - the typed UNITID line;
  - "never decide on your own that IPEDS lacks something";
  - "If only one part of the question is outside IPEDS… return a request for the part that can be answered".
- **The since-year rule:** the span list now also says "How has it changed since 2015" is every year from 2015 on (years_shown each), never only the first and last year. The rule was already under years_shown; the P6 runs show Haiku still read it as the change.
- **Instructions:** 1,497 words (1,560 before the audit, 1,396 after it).
- **Tests:**
  - `test_path` now checks that all five sentences are present.
  - The audit's code checks stay as a backstop.
  - **Full suite: 503 tests, all pass.**
- **Regrades:**
  - o52_coa_trend_mit (haiku_p6a) and log 11 (haiku_p6b) are now graded **wrong**: they showed two years only.
  - Corrected P6 question set: **150 / 146**.
  - Distance education read as exclusively distance stays wrong.
- **Recorded:** `dictionary/DECISIONS.md`, "2026-12-03: after the P6 runs, four audit removals put back".

**The run** (`haiku_p6r`, parallel, 4 workers, trial call first; cost $0.42):

| | Before P1 (reading / P2) | P4 | P6 (audit) | **P6r (sentences back)** |
| --- | --- | --- | --- | --- |
| 31 conversations, turns of 83 | 44 (baseline) | 53 / 52 | 49 / 52 | **51** |
| … conversations whole | 14 | 16 / 16 | 12 / 16 | **15** |
| … held back, of 27 | 18 | 22 / 23 | 19 / 21 | **21** |
| Question set, right of 159 | 152 / 152 | not run | 150 / 146 | **150** |
| … real users', of 66 | 62 | not run | 60 / 58 | **59** |
| Badly written, in the question-set run, of 56 | 55 | 54 / 55 (own runs) | 54 / 54 | **53** |
| Declines in the question set (246 turns) | 43 / 38 | not run | 51 / 51 | **46** |
| Median turn (parallel), question set | | | 8.5 s | 8.6 s |

The hand review: 46 grades carried over (identical answers) and 34 turns read by hand.
- **Fixed:**
  - "how has cost of attendance changed…" (log 11) now shows every release;
  - "Where does income data come from" is now answered (Pell as the proxy, net price by income) instead of declined;
  - distance education is read from the institutional characteristics;
  - Ivy plus MIT and Stanford is right.
- **Still wrong:**
  - log 60.4 "the universe with the lowest net cost" (wrong before P1 too);
  - fu_netprice_narrow.2 (the Ivy League dropped, with the offer to keep it);
  - log 24.6 (listed, not ranked).

**Is it back to P4's level?**
- **Close, but not all the way.**
  - The 31 conversations are within the spread of the runs: 51 against P4's 52 and 53, and P6's two runs differed by 3. Two turns that passed in both P4 runs failed here: C09.3 and C10.1.
  - Declines fell from 51 to 46, still above 43 and 38.
- **Three of the remaining new declines are not the audit:**
  - "confirm 151786" now finds the school (the typed UNITID works) but has no figure to show, so the app declines. In P2 the model declined and the app showed a picker.
  - "both" is now read as a question about the last answer, where P2 read it as taking the options.
  - "WSU Tech…" fails its search.

  These come from the changes in P1 to P5 (whole requests, replies about the last answer). The question set wasn't run between P2 and now, so there is no P4 figure to compare with. I'll take them up as step 5 work if you agree; they are not reasons to hold the audit back.

**History check** (read-only, done):
- **Commits:** none waiting; `main` matches `origin/main`.
- **Keys:** no key patterns (Anthropic, Hugging Face, private keys) in the history, the pending diff or the untracked files.
- **Files:** the database, `logs/`, `docs/question_log.csv` and the secrets file are all ignored, and no untracked file is over 2 MB or is data.
- **The tester code** appears nowhere, only the `?tester=<code>` placeholder in the reports.
- **One file to decide on:** `docs/outreach/IPEDS_Research_Companion_overview_2026-12-01.docx` is untracked. It is a Word file, so the text scan can't see inside it. Leave it out of the commit unless you want it in the public repository.

**Waiting for your go** to commit and push. The deploy steps in section 7 still apply; the dataset revision is unchanged (`ee88da815f27b53ca3518db5ebfb44f076538c7b`), because the change is in code only.
Line count after: question path 4,813 lines (+6 for the restored sentences).
