# Step 5, first task: diagnosis "make the data reachable"

Date: 2026-12-02. The brief is in `docs/V3_PROPOSAL.md` section 4. **Diagnosis and proposal only: no fixes were made.** Stop for review.

**How it was checked:**
- Script `scripts/step5_reach.py` covers the 26 family questions from the brief plus the 3 test-optional questions.
  - **Level 1 (no model):** is each measure a question needs on the shortlist?
  - **Level 2:** one Haiku run, 29 calls, $0.05, 82 s. A trial call came first.
- Output is in `logs/step5/`.
- Search statistics come from `scripts/step5_search_stats.py`, over the 8 most recent runs (732 model turns).
- The data step was also checked directly, without the model: a coded filter run through the existing request.

## The short answer

1. **Coded answers (test optional): the data step already works.** A request written by code answers all three:
   - "How many schools are test optional?": 1,058 nationally.
   - "Which Ivies?": 7 of 8.
   - "Is Yale test optional?": yes, in fall 2024.

   The 2024 codebook labels even say "(Test Optional)" and "(Test Blind)". What fails is the model: it sees the measure "Admission test scores" but never its codes. So it decides IPEDS doesn't record test policy, or it lists every school with no filter.
2. **Measure families: two shortlist mechanisms hide the categories,** rather than the per-table cap alone:
   - Earlier-year copies of the same figure fill the five slots per table: net price for 2021-22, 2022-23 and 2023-24 take three of them.
   - The near-duplicate folding hides race and gender categories behind one representative. For graduation rate by race, that representative is "Race/ethnicity unknown", and the model's own search brings back the same folded entry.
3. **One general mechanism covers the failing families:** named category sets for families whose parts are **not** additive (income bands, percentiles, cohorts, residency × living arrangement, function × type). They work like today's breakdown sets, but shown side by side with no add-up test.

## A. Measure families where the category is in the variable name

- **Level 1, the shortlist.** Each measure the question needs is in one of four states:
  - **listed:** it has a tag the model can use;
  - **folded:** hidden behind a listed near-duplicate ("also by subgroup, not listed");
  - **cut:** matched by the search but dropped by the limits;
  - **no match:** it shares no word with the question.
- **Level 2, the live answer:** one Haiku run.

| Family | Breakdown question: result | Range question: result | Categories lost | Cause |
| --- | --- | --- | --- | --- |
| Net price by income (Harvard) | **Partial:** 2 of 5 bands (lowest and highest) | **Declined:** "no net price measure covers 30,000 to 110,000" | The 3 middle bands | Shortlist: the year copies (2021-22, 2022-23) and other net price measures fill the 5 slots for the table. The middle bands tie in score and are cut (ranked 18th to 31st). |
| Race/ethnicity, enrollment (UCLA) | **Right** (the race breakdown set) | **Wrong measure:** Hispanic from fall enrollment, Black from the 12-month headcount | none | Black fall enrollment is folded, so the model took a listed measure from another table. |
| Race/gender, degrees (Spelman, UTEP) | **Partial:** gender and race as two separate breakdowns, no race × gender | **Right** (Hispanic women, bachelor's) | The race × gender cross | No set for the cross; the race-by-gender columns are folded. |
| Graduation rates by race/Pell (Alabama, Georgia State) | **Declined:** "no breakdown by race for that rate" | **Right** (after the model's search) | All 9 race rates | The race rates fold into one entry, shown as "Race/ethnicity unknown". The model's search ("six-year graduation rate race ethnicity") returned the same folded entry. |
| Graduation time (Ohio State, Miami Dade) | **Right** | **Right** | none | (none) |
| Outcome Measures (Arizona State) | **Wrong set:** 8 measures from the main table (adjusted cohort, still enrolled…), not the four cohorts | **Right** (after search) | The 4 cohort rates | The cohort rates rank about 1,500th for "Outcome Measures"; their names don't say it. Six admin variables (response status, imputation method) take slots. |
| Cost of attendance (UCLA) | **Partial:** 5 of 6 combinations, with in-district rows in place of off campus not with family | **Asked:** with family or not with family (a fair question) | 2 | A 9-cell grid with no set; the per-table cap. |
| Aid by living arrangement (Purdue) | **Declined** | **Asked "which year?"** among three years of the same figure | All 4 | Year copies and the public/private columns fill the slots; only "unknown" was listed. |
| Finance by function and type (Michigan) | **School picker,** then "not a split by function or type" | **Right** | All 12 | "Instruction - Current year total" shares no word with "expenses by function"; the needed measures rank 50th to 1,100th. |
| Admissions by gender (MIT) | **Partial:** applicants men, applicants total, admissions total, enrolled men | **Right** (after search) | All women's columns, admits by gender | The admissions table's 5 slots went to "another gender" and "gender unknown"; men and women are folded. |
| SAT/ACT (Vanderbilt) | **Right** | **Right** | none | (none) |
| Age (WGU) | **Right** (the age breakdown set) | **Declined:** the model rejected "percent aged 25-64" for "25 and older" | none | Model strictness. A true "25 and older" share is the sum of the age set's bands, which needs the formula field. |
| Faculty rank (control, Penn State) | **Right** | **Right** | none | (none) |

**Totals:**
- **Breakdowns:** 5 of 13 right, 5 partial, 3 declined or wrong.
- **Range questions:** 9 of 13 right or a fair question back, 2 declined, 1 wrong measure, plus the year question at Purdue.
- **Shortlist (level 1):** of the 26 questions, 13 had every needed measure listed. In 8, needed measures were cut by limits, and in 6 they were folded (one question had both).

## B. Coded answers ("Is Yale test optional?" and the two others)

| Question | ADM.ADMCON7 on the shortlist? | The model's search | Result | Where it failed |
| --- | --- | --- | --- | --- |
| Is Yale test optional? | **Yes** | none | Declined: "IPEDS has no measure recording whether a school is test optional; the closest… reports admission test scores" | The model's choice: it saw only the name |
| How many schools are test optional? | **Yes** | "test optional admission policy" | Declined: "no listed measure records a test-optional policy" | The model's choice |
| Which schools make the SAT or ACT optional? | Cut (ranked 27th) | "test-optional SAT ACT admission policy": found it | Listed all 5,626 schools with their test policy, **with no filter** | The model didn't know which code means optional |

- **Search was not the cause** for the first two, and the model's search fixed the third.
- **A missing filter was not the cause either.** Run with the condition `ADM.ADMCON7 = 5`, the existing request counts and lists correctly and shows each school's label.
- **The cause is that the prompt shows a coded measure's name but never its codes.** One smaller gap: "Interpreted as" says "where Admission test scores = 5"; it should give the label.

**The model's "search" reply, across the 8 most recent runs:**
- **How often:** 78 of 732 model turns (11%) used it, with 91 searches in all.
- **How often it found what was needed:** in **21 turns (27% of those that searched)**, a measure the search added ended up in the answer.
- **The rest:**
  - about a dozen were searches for a school's name (they add nothing the school list didn't have);
  - 19 ended in a decline;
  - several brought back a folded family or a near miss, as at Alabama.

In this run, 11 of 29 questions searched. The search helped in 4: the Pell graduation rate, part-time Pell Outcome Measures, women admitted, and the SAT/ACT list.

## C. Designs, with cost, speed and expected effect

| # | Design | What changes | Cost to build | Run cost and speed | Expected effect (this diagnosis) |
| --- | --- | --- | --- | --- | --- |
| **D1** | **Coded answers:** show the codes | (a) Each coded measure on the shortlist shows its codes in the prompt, for example `M3 Admission test scores [1 required; 5 test optional; 3 test blind]`. The codes come from `value_labels`; everyday words come from a new `codes` column in `measures.csv`, only where IPEDS's wording isn't how people talk. (b) `value_labels` is indexed in the shortlist at low weight. (c) "Interpreted as" shows the label, as in "Test optional (IPEDS: not required for admission, but considered if submitted)". The filter itself exists already. | About 60 lines; `codes` rows for the first variables | No extra call; +10 to 25 prompt words per coded measure listed (capped). **Needs room under the 2,500 limit, so it follows the prompt audit.** | Fixes all three test-optional questions. The code-written check shows the data step answers them. The same goes for any coded item whose labels people would use: legacy, open admission, religious affiliation, calendar. |
| **D2** | **Year copies as one entry** | On the shortlist, earlier-year copies of a figure fold under the release's own column (the existing `own_column` field). The year is chosen by the request's year, as today. | About 20 lines | None; frees slots | Frees slots in 5 tables (295 copies). The Purdue "which year?" question goes away. Simulated on net price: 3 of 5 bands listed instead of 1 or 2. Not enough alone. |
| **D3** | **Named category sets for families whose parts don't add up** ("side by side") | One mechanism, in the dictionary: `breakdown_set` plus a part label on each column of a family (income bands; percentiles; cohorts; residency × living arrangement; function × type; race and gender rates). The build marks these sets "side by side": no add-up test, and parts may be rates or averages. The shortlist shows each set as **one entry** with its part labels. A whole set is a breakdown; a range is the parts named. Net price for chosen bands can also be combined **weighted by the aided students in each band**: the band counts exist (`GIS4N22` and others), labelled as such. Today's additive sets and the folding stay; folded families become named sets where a set is defined. | About 150 to 200 lines (build, shortlist, resolve, show), plus dictionary rows for the 9 failing families (about 200 cells; owner review) | No extra call. +30 to 50 instruction words; the per-question shortlist gets **shorter** (one entry replaces up to 18) | Covers 8 failing families: net price, race/gender degrees, graduation rates by race, Outcome Measures, cost of attendance, aid by living arrangement, finance by function and type, admissions by gender. It also fixes the UCLA mixed-table error (the Black and Hispanic parts of one set). |
| **D4** | **Admin variables off the shortlist** | The 134 set-up `FLAGS` measures (response status, imputation method, parent/child) are kept off the shortlist unless the question is about reporting itself. This is a dictionary setting, not code. | A few lines and one setting | None | Frees slots, for example for Outcome Measures. It also stops "Type of imputation method" appearing for finance questions. |
| **D5a** | Search: full descriptions and code labels indexed | Today only the first 300 characters of the description are indexed. | About 10 lines | None | Small; the code-label part is D1b. |
| **D5b** | Search: **reviewed vocabulary**, made once at build time | The model (and optionally the NCES documentation) proposes everyday words per variable, family or set; you approve them; they go in `synonyms` or the `codes` column. | One-off model cost of about $3 to $10. **Your review time is the real cost**, done family by family. | None at run time; consistent | Fixes the wording gaps: "expenses by function", "Outcome Measures" on the cohort rates, "scholarships". |
| **D5c** | Search: query translation when the shortlist is weak | One extra cheap call rewrites the question into IPEDS words, only when the best score is low. | About 60 lines | +1 call (about $0.0005, +1 to 2 s) on perhaps 10 to 20% of turns | Overlaps with the model's own search, which already does this inside the one call. |
| **D5d** | Search: strengthen the model's search | Search results unfold folded families and show sets (with D3), and record what was added; this is already shown in "How I got this answer". | About 30 lines | None | Fixes the Alabama case, where the search brought back the same folded entry. |
| **D5e** | Search: full descriptions for the top few candidates in the prompt | (as named) | About 30 lines | +100 to 300 prompt words | Doesn't fit under the limit. |
| (web) | A live web-search fallback | (as named) | (not costed) | 5 to 15 s and a few cents a turn; results vary from run to run; outside text enters the answer path | Not recommended. D5b gives the vocabulary once, reviewed, and repeatably. |

**Coded variables to include first (D1):** 345 coded columns are in the 2024 data, and 34 of them are used by school groups today. By likely user interest:
1. Test policy, ADM.ADMCON7.
2. Legacy status, ADM.ADMCON12.
3. The other admissions considerations, ADMCON1 to 11: GPA, class rank, essay, recommendations and so on.
4. Open admission, IC.OPENADMP. It is already a group; it would also be askable for a named school.
5. On-campus housing, IC.ROOM. It has no 2024 labels in `value_labels`; it needs its codes checked.
6. Religious affiliation, IC.RELAFFIL.
7. Calendar system, IC.CALSYS.

## D. Recommendation

**Order:**
1. **D1, coded answers,** right after the prompt audit (your decision 1, before P6), which makes the room. It is the smallest change with a certain effect, since the data step already answers.
2. **D2 and D4, shortlist hygiene.** These are cheap, with no prompt cost, and they help every family.
3. **D3, named category sets: the one general mechanism.**
   - Start with net price by income, including the weighted combined figure.
   - Then admissions by gender, graduation rates by race, cost of attendance, and Outcome Measures.
   - Then finance by function and type, aid by living arrangement, and race × gender degrees.
4. **D5b, reviewed vocabulary,** for the families whose wording people don't use: finance, Outcome Measures, scholarships. It runs alongside D3, family by family.
5. **D5d** comes with D3. **Not now:** D5c, D5e, and the web fallback.

**Each design tested on paper against the three named question groups:**

| Question group | D1 | D2 | D3 | D4 | D5b |
| --- | --- | --- | --- | --- | --- |
| Test optional (3 questions) | **Fixes all three.** The filter is shown working; the model needs to see the codes. | (no effect) | (no effect) | (no effect) | Optional: "SAT optional" and "test blind" wording |
| Net price by income (breakdown and range) | (no effect) | Helps: 3 of 5 bands listed (simulated) | **Fixes:** one entry with 5 bands; a range picks bands; weighted combination labelled | (no effect) | (no effect) |
| Coverage rows (g02, g04, g15, g27.2: four shares) | (no effect) | (no effect) | Makes the parts reachable, as named parts. For example, women among full professors is the rank row × the gender columns, and completers 25+ are age bands. | (no effect) | (no effect) |

The coverage rows still need the **formula field** (a share computed from two parts), which isn't in step 5. D3 is shaped so the formula field can name a set's parts later.

**Does one mechanism cover the families?** Yes: D3, with D2 and D4 so the sets aren't crowded out. Graduation time, SAT/ACT and faculty rank already work. The age share (25 and older) needs the formula field, not a set.

## For your review

1. **The order above,** and whether D1 waits for the prompt audit or goes first with a trim of its own.
2. **D3's dictionary work:** about 200 cells for the first 9 families. Do you want to review them family by family, starting with net price?
3. **D4:** keep the `FLAGS` admin variables off the shortlist unless a question is about reporting status. Is that your call to make as a dictionary setting?
4. **The weighted net price** for a range of bands, labelled "weighted by the aided students in each band": acceptable as a computed figure?
5. **D5b:** model-proposed everyday words, with your approval, family by family. Is the review effort acceptable?
6. **The Age range question:** the model declined to use "percent aged 25-64" for "25 and older". A dictionary statement ("IPEDS's adult share is 25-64; 65 and over is a separate band") would let it answer and say so. Should I add that to the list?

**Files:** `scripts/step5_reach.py` and `scripts/step5_search_stats.py` (diagnosis only; no app code changed). Logs are in `logs/step5/` (`level1.json`, `level2.json`). The run cost $0.0514, plus $0.0017 for the trial call.
