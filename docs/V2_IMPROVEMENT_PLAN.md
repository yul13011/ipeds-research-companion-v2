# Version 2 improvement plan: from lookup tool to conversation

Drafted Nov 29, 2026, with Claude in chat; reorganised Dec 1; updated Dec 4; **split from the version 3 proposal Dec 6, 2026** · for owner review

This document covers the improvements to version 2 (the live app): changes A, B and C, the stability work and the dictionary work of step 5. The design of version 3 is in its own document, `V3_PROPOSAL.md`. Issues referred to are in `docs/reports/stage6/manual_testing_notes.md`.

**Status (Dec 6, 2026):** changes A, B and C, the stability work and the Stop button are built and live (Dec 3); steps 5.1 and 5.2 are live; step 5.3 (net price by income, graduation rates by student group, Outcome Measures) is being published; then version 2 moves to maintenance mode (no new kinds of operations; fixes for real problems only) while version 3 is built.

---

## 1. Why now

Version 2 went live on Nov 27. Owner testing since then found nine issues (`docs/reports/stage6/manual_testing_notes.md`). Most share one cause: **version 2 is built as a lookup tool, and people use it as a conversation partner.**

| What users do | What version 2 does | Issues |
| --- | --- | --- |
| Accept a suggestion ("yes") | Forgets the suggestion it made | 1 |
| Ask about the answer ("is this a total?", "did you limit to private nonprofits?") | Treats the question as a definition | 4 |
| Ask for something IPEDS lacks ("econ PhD enrollment", "how many campuses", "total SAT") | Says "can't" or "not found", without offering the nearest thing it can do | 2, 5, 6 |
| Ask two things at once | Answers one and drops the other | 1 |
| Ask for advice ("which schools can I get into?") | Fails as a data request | 6 |

Version 2's structure causes these:
- every turn must become one structured request: one form, one operation, one table;
- it remembers the previous request, not the conversation;
- the model's own understanding never reaches the user, because code writes every message.

Fixing each issue inside that structure would mean adding special cases one by one: the patch-by-patch growth version 2 was built to avoid. This plan makes three general changes to version 2 that address most of the issues without special cases; they are built and live. Version 3, a Claude conversation with IPEDS data built on version 2's tools, was decided on Dec 4, 2026, because version 2's fixed menu of operations still needs a new operation for each new kind of question; it is described in `V3_PROPOSAL.md`. These changes and step 5's dictionary work carry into version 3, so nothing is wasted.

---

## 2. Three changes to version 2

Three changes that address most of the issues at a fraction of version 3's cost and risk. All three are general (they apply to every question), and A removes special cases rather than adding them, so they are not patch-by-patch growth. Change C was added Dec 1, 2026. **Built in parts P1 to P6 and live since Dec 3, 2026** (`docs/reports/PART_A_P1.md` to `PART_A_P6.md`); the decisions made while building are in `dictionary/DECISIONS.md`.

### 2.1 Change A: remember the conversation, and write the complete request each turn

- **What the model sees:** the recent turns of the conversation: the user's questions, what the app answered, the offers it made, and the request behind each answer (trimmed to a set size, older turns summarised).
- **What it returns:** the complete new request, not only the changes. Code validates it as now.
- **Two dimensions stated every turn** (Issue 10): `schools_shown` (each school, a total, or an average, meaning the mean per school with the number of schools stated; rates stay pooled from counts) and `years_shown` (one year, each year, a sum, an average, or the change with the percent change). A follow-up such as "break it down by school" or "show each year" rewrites the request with only that dimension changed, and "Interpreted as" names both.
- **What it replaces:** the follow-up merge steps (no_measure, plus_schools, replace-or-add, kept-schools and similar).
- **Offers become choices:** every offer the app makes (in a decline, a partial answer or a clarifying question) is saved as a ready-to-run request, so "yes", "do that" or "the second one" picks it.

### 2.2 Change B: let the model's understanding reach the user, under the number check

- Version 2 already lets the model write text for the summary, with code rejecting any number not in the table. Extend this to short replies when there's nothing to look up: answers about the previous answer ("That's the total across N schools…"), why something isn't available, and offers of the nearest alternative.
- Grounding stays: numbers only from results; claims that IPEDS does or doesn't collect something only from the dictionary (outside_ipeds, concepts, glossary); general context labelled.
- Alternatives are offered as runnable requests that code has checked, never as free text.

### 2.3 Change C: look around in the data when an answer comes back empty

Added Dec 1, 2026 (owner), from manual-testing Issue 8.

- **What it is:** a plain code step, no AI. Given a school (or group) and the category that came back empty, it returns the school's figures for every related code: the other series in the same family and the family total (for fields of study), and the equivalent neighbours for other categories (award levels, staff categories).
- **Example:** "how many CS graduates from Yale" selects CIP 11.07, where Yale has no rows. The step finds 11.01 = 233, 11.02 = 11 and family 11 = 244, so the first reply says "Yale reports no awards under Computer Science (CIP 11.07); it reports 233 under Computer and Information Sciences, General (11.01), and 244 across the family. Would you like the 11.01 figures?", never "no value" alone.
- **When it runs:** automatically whenever a figure comes back empty for a school or group that has figures elsewhere in the same family; and on request, when the user pushes back ("it's not possible Yale has no CS graduates") or asks where else.
- **Grounding:** every number in the explanation comes from this step; the offers it produces are saved as runnable requests (change A), and the wording goes through the number check (change B).
- **Works with the reviewed subjects list** (proposed Dec 1): the list makes the first answer right for common subjects ("computer science" = 11.01 + 11.07); change C covers whatever the list doesn't anticipate.
- **In version 3** the same step becomes a tool the model calls when it needs to.


## 3. What the changes fix, and what they don't

| Issue (manual_testing_notes.md) | With A, B and C | Status, Dec 4, 2026 |
| --- | --- | --- |
| 1. Offer forgotten; half a question dropped | Fixed: the offer is visible and saved; the model answers what it can and asks about the rest | Offers fixed; women's colleges wait for step 5.5 |
| 2. No alternative (econ PhD enrollment) | Fixed: the model offers economics doctorates as a checked, runnable request | Fixed, live |
| 3. Degrees by field of study | Not fixed by A or B: needs the field-of-study codes (section 4) | Fixed Nov 30 (four-digit CIP series), live |
| 4. "Is this a total?" | Fixed: the model sees what was done and says so | Fixed, live (each / total / average) |
| 5. How many campuses | Mostly fixed: an honest answer and an offer; mergers need dictionary work (section 4) | Mergers wait for step 5.5 |
| 6. SAT 1450 | Mostly fixed: explanation and offer; needs the "no total SAT" dictionary row (section 4) | The "no total" rule waits for step 5.5 |
| 7. Group trend shows only two years | Needs the request form to express "trend, each school, every year" | Fixed, live (convention 3 and `years_shown`) |
| 8. A field shows no value (Yale CS under 11.01, not 11.07) | Fixed by C, and the reviewed subjects list makes the first answer right for common subjects | Fixed, live (computer science = 11.01 + 11.07) |
| 9. A slow question freezes the app; no Stop, little visibility | Not by A, B or C alone: needs the stability work and the Stop button and progress panel (section 4) | Fixed, live (indexes, 20-second limit, Stop, "How I got this answer") |
| 10. Can't reshape an answer (combined or each school; one year, sum or trend) | Fixed by A with the two dimensions stated in the request (section 2.1) | Fixed, live |
| Net price by family income shows only two bands | Not by A, B or C: a dictionary gap | Step 5.3: built, deploy pending |
| Test optional, legacy, calendar can't be found or filtered | Not by A, B or C: a dictionary gap | Fixed by steps 5.1 and 5.2, live |
| "No data for 2025" when no year is asked; "what percentage of schools…" | Bugs found Dec 4 | Fix requested |

**Scores (Haiku), before these changes and now:** the 31 conversations 44 → 52 of 83 turns (target 66 not reached); the held-back third 18 → about 21 of 27; questions about the answer 22 → 31–32 of 40; the question set 120 of 128 on the current grading, with no drop.

Not in scope: multi-step analyses, research planning and web search, which are version 3 territory (`V3_PROPOSAL.md`).

## 4. Work needed alongside, whichever way the app goes

These gaps exist whatever the architecture, and the issues showed them:
1. **Field-of-study codes (CIP):** the four-digit series loaded Nov 30, 2026, and the **reviewed subjects list** (24 subjects, e.g. computer science = 11.01 + 11.07) built in P4: **done, live.** Still to do: the NCES crosswalk in docs/sources (owner).
2. **Women's colleges and similar groups** IPEDS doesn't flag: step 5.5.
3. **Mergers and related campuses** as askable facts, and their effect on trends: step 5.5.
4. **SAT:** the "no total score" rule: step 5.5. Admission chances stay outside IPEDS.
5. **How group figures are combined,** stated every time: **done, live** (each / total / average; rates pooled from counts; net price pooled across students).
6. **Stability and visibility (Issue 9):** **done, live.**

**Step 5 gap list from the finance and coverage questions** (added Dec 1, 2026; `docs/evaluation/questions.csv`, rows `finance:` and `coverage:`). Status Dec 4: the outside-IPEDS rows are done (added before P4, with student loan default rates); the measures and shares are step 5.5; the "scholarships" term is step 5.4 (deferred).
- **Measures:**
  - a tuition discount rate (f15);
  - a federal-only grant share of revenue: today's ratio covers federal, state and local together (f04);
  - a non-Pell graduation rate, pooled from the GR_PELL_SSL cohort counts (g06, g26.2).
- **Four shares that need the formula field:**
  - Hispanic share of bachelor's degrees (g02);
  - tenured share of full-time instructional staff (g15);
  - women's share of full professors (g27.2);
  - completers aged 25 and older, that is 25-39 plus 40 and above (g04).
- **A "scholarships" term:** today the word appears only in glossary definitions.
- **Five outside-IPEDS rows:** credit ratings (f23), indirect cost rates (f25), deferred maintenance (f26), first-generation status (g28), LGBTQ status (g29).

**Issue: coded answers can't be found or filtered** (added Dec 2, 2026, from manual testing; **fixed by steps 5.1 and 5.2, live Dec 4**: 1,058 test-optional schools, the 7 test-optional Ivies, legacy, test blind and the quarter system all answer). "Is Yale test optional?", "How many schools are test optional?" and "Which schools make the SAT or ACT optional?" all fail, though IPEDS has the answer: the admissions survey's test-scores item (ADM.ADMCON7), coded 1 = required, 5 = not required but considered if submitted ("test optional institutions"), 3 = not considered ("test blind institutions").
- **Cause:**
  - *Search:* the shortlist reads a measure's name and synonyms, its table title and only the first 300 characters of the long description. It never reads code labels. "Test optional" appears only in a code label, so the search can't find it.
  - *No filter on a coded value:* the database already holds the codebook labels (`value_labels`), but they are used only to show a school's answer ("Does Mount Holyoke provide on-campus housing?" works). Schools can be counted, listed or grouped only by the ~160 characteristics in `school_groups.csv`; the other ~440 coded variables (admissions considerations, most institutional characteristics, flags) can't be used that way.
- **Fix (step 5):**
  1. Index `value_labels` in the shortlist at low weight, so code labels are searchable.
  2. A filter on a coded value: count, list or group schools where a variable has a given code, through the existing operations ("How many schools are test optional?", "Which Ivies are test optional?", "Graduation rates at test-optional schools").
  3. Everyday words per code where IPEDS's wording isn't how people talk: a `codes` column in `measures.csv` holding only the words (e.g. `5 [test optional]; 3 [test blind]`), with the IPEDS wording taken from `value_labels`. Owner preference over a separate file.
  4. Show the IPEDS wording in "Interpreted as" ("Test optional (IPEDS: not required for admission, but considered if submitted), fall 2024").
- **Related, same family of gaps:** net price by family income (the five bands are separate variables, and the shortlist's five-per-table cap cuts the middle ones), and other measures where IPEDS puts a category in the variable name. The first task of step 5 is the diagnosis brief below; its result is one "make the data reachable" design covering all of these.

**Step 5, first task: diagnosis brief "make the data reachable"** (owner, Dec 2, 2026; **done**, `docs/reports/PART_A_STEP5_DIAGNOSIS.md`). Kept here as the record of what was asked.

*Known facts (don't rediscover):* the shortlist reads a measure's name and synonyms (weight 3), its table title and the first 300 characters of the description (weight 1), and no code labels; at most 5 measures per table (`PER_TABLE`). The database holds the codebook labels in `value_labels`, used only for display. Groups come from ~160 of the 440 coded variables. The model can ask for up to 2 searches of its own ("search" reply).

*A. Measure families where IPEDS puts a category into the variable name.* For each, one breakdown and one range question, checked at two levels: (1) the shortlist, with no model call: is every needed category there, or did the per-table cap cut some? (2) the live answer, one Haiku run: categories lost, one shown instead of all, a decline, or a wrong measure.

| Family | Breakdown question | Range / subset question |
|---|---|---|
| Net price by income | Net price by family income at Harvard | Net price for families earning $30k to $110k at Harvard |
| Race/ethnicity (enrollment) | Undergraduate enrollment by race and ethnicity at UCLA | How many Black and Hispanic undergraduates at UCLA? |
| Race/gender (degrees) | Bachelor's degrees by race and gender at Spelman | Bachelor's degrees awarded to Hispanic women at UT El Paso |
| Graduation rates by race/Pell | Six-year graduation rate by race at the University of Alabama | Graduation rate for Pell and subsidized-loan students at Georgia State |
| Graduation time | 4-, 6- and 8-year graduation rates at Ohio State | Graduation rate within 150% and 200% of normal time at Miami Dade College |
| Outcome Measures | Outcome Measures for all cohorts at Arizona State | 8-year completion for part-time Pell students at Arizona State |
| Cost of attendance | Cost of attendance by residency and living arrangement at UCLA | Out-of-state cost of attendance living off campus at UCLA |
| Aid by living arrangement | Students awarded aid by living arrangement at Purdue | How many aid recipients live on campus at Purdue? |
| Finance by function and type | Expenses by function and type at the University of Michigan | Instruction salaries vs research salaries at the University of Michigan |
| Admissions by gender | Applicants, admits and enrolled by gender at MIT | How many women were admitted to MIT? |
| SAT/ACT | SAT and ACT score ranges at Vanderbilt | SAT Math 25th and 75th percentile at Vanderbilt |
| Age | Undergraduates by age group at Western Governors University | Share of undergraduates aged 25 and older at Western Governors University |
| Faculty rank (control: expected fine) | Average faculty salary by rank at Penn State | Average salary of full and associate professors at Penn State |

*B. Coded answers.* For "Is Yale test optional?", "How many schools are test optional?" and "Which schools make the SAT or ACT optional?": from the traces, did the model use its "search" reply, with what words, and was ADM.ADMCON7 ever on the shortlist? Was the failure the search, the model's choice, or the missing filter? Also: how often "search" replies occur across the question set and conversation runs, and how often they find what was needed.

*C. Designs to propose, with cost, speed and expected effect:*
1. Categories of one measure for the families in A that fail (e.g. "average net price" with five income bands and "all"), so "by income" is a breakdown and a range selects the bands within it; whether a combined figure weighted by students per band is feasible, labelled.
2. Coded filters: index `value_labels` in the shortlist at low weight; a filter on a coded value (count, list, or group schools where variable = code); everyday words in a `codes` column of `measures.csv` holding only the words per code (e.g. `5 [test optional]; 3 [test blind]`), with the IPEDS wording from `value_labels` (owner preference). List the coded variables to include first, by likely user interest (test policy, legacy, open admission, on-campus housing, religious affiliation, calendar).
3. Search layers: (a) index code labels and plain-language notes in descriptions; (b) one-time, reviewed vocabulary enrichment at build time (the model, and optionally NCES documentation, proposes everyday words per variable; the owner approves); (c) query translation when the shortlist is weak (one extra call, only then); (d) strengthen the model's own "search" reply (one retry, shown in "How I got this answer"); (e) full descriptions and code labels for the top few candidates. Compare (b) with a live web-search fallback (speed, cost, consistency, safety).

*D. Report:* a table for A (family; breakdown result; range result; categories lost; cause), the findings for B, and a recommendation: which designs go into step 5, in what order, and whether one general mechanism covers the families. Test each proposed design against the test-optional, net-price-by-income and coverage questions. Stop for review.

**Step 5 build plan, re-scoped for the MCP route** (owner, Dec 3, 2026). The diagnosis (`docs/reports/PART_A_STEP5_DIAGNOSIS.md`) found that the data step already answers the test-optional questions (1,058 test-optional schools; 7 of 8 Ivies, Harvard reporting "required" for fall 2024); the model fails because it never sees a coded measure's codes. With the MCP server and version 3 ahead (`V3_PROPOSAL.md`), step 5 is sorted by one rule: **the LLM can solve vocabulary, but not definitions, calculations, or facts IPEDS doesn't hold.** Whatever involves a definition or a calculation must live in the shared tools, because on the MCP route Claude's reply never passes a grounding check.

| Part | What | Status |
| --- | --- | --- |
| **5.1** Shortlist tidying | Fold earlier-year copies of a measure into one entry; keep the 134 admin variables (response status, imputation method) off the shortlist; index code labels (`value_labels`) at low weight | **Done, live** (dataset revision 739820f9) |
| **5.2** Codes to the model | Show the codes of school characteristics with 15 codes or fewer when shortlisted; "Interpreted as" names the exact IPEDS category and the year | **Done, live** (fixes test optional, legacy, test blind, calendar) |
| **5.3** Named category sets | Income bands, graduation rates by race, gender and race by gender (computed from counts), Outcome Measures by entering cohort and Pell status; the weighted net price (same-population weights only) | **Net price and graduation rates built; Outcome Measures being built; deploy pending.** The other families (cost by residency and housing, finance by function, admissions by gender, age) are deferred to version 3 (owner, Dec 4) |
| **5.4** Everyday words | Reviewed words for finance by function, Outcome Measures, scholarships | **Deferred:** Claude knows this vocabulary and can search several times. Test first whether it finds these through the MCP prototype; build only if it doesn't, or for version 2's single-shortlist model |
| **5.5** Remaining gaps | See below | **Keep, built as shared tool logic** |

**5.5, item by item:**

| Item | Why Claude alone isn't enough | Where it goes |
| --- | --- | --- |
| Tuition discount rate | A convention (institutional grant aid ÷ gross tuition and fees); runs could pick different numerators; the division would be unchecked arithmetic in Claude's reply | A `calculate` step with the owner's definition |
| Non-Pell graduation rate; shares needing the formula field (Hispanic share of bachelor's, tenured share, women's share of full professors, completers 25 and older) | Must be pooled from counts; averaging rates is the classic error | `calculate`, pooled from counts by code |
| Women's colleges and similar groups | Not flagged in IPEDS; a list from memory may be incomplete or outdated | A curated, dated group, or a web search the owner confirms (Stage 7) |
| Mergers | IPEDS records successors in the directory, but Claude doesn't reliably know them | A tool reading the directory's merger fields |
| SAT "total" | The sum of section medians isn't the median total score | A rule in the tools: no total; sections shown, with the reason |
| The three leftover declines ("confirm 151786", "both", "WSU Tech") | Specific to version 2's form-filling | Fix in version 2 if cheap; they largely disappear with Claude as the front end |

Step 5.1 turned out to need a dataset revision after all, because its setting lives in `terms.csv`; the start-up guard stopped the mismatched deploy, and a pre-push check (`scripts/dataset_check.py`) now blocks any push whose dictionary differs from the published revision. Each part that changes the dictionary ships with a new revision.

**Also requested, Dec 4:** no year asked = the latest year held, and an offer of the nearest year held when the year asked isn't held; and a share of schools with a coded value (count ÷ the schools that reported that variable, base stated).

## 5. Trade-offs

- **Cost and speed:** longer calls because of the conversation history; a modest increase, softened by prompt caching. Still far cheaper than version 3 on Sonnet.
- **Haiku's ability:** the baseline (step 2) showed Sonnet no better than Haiku on version 2's form-filling (47 against 46 of 83 turns, at 13 times the cost), so Haiku stays for version 2. The limits that remain are structural, which is part of why version 3 was decided.
- **The prompt limit:** the single 2,500-word limit was found to be measured on one question only (real prompts averaged about 3,900 words). It was replaced by two limits: a strict cap of 1,520 instruction words, and the shortlist's 90th percentile tracked across runs, flagged above 4,000 words.

## 6. Steps

Each step ends with a stop for owner review.

1. **Stability (Issue 9):** indexes and a time limit for data queries. **Done, live.**
2. **Measure first:** the conversation test set (31 conversations, 83 turns, 10 held back) as tests; baseline on Haiku and on Sonnet; all evaluation questions in `docs/evaluation/questions.csv`. **Done.**
3. **Propose A, B and C** together with the Stop button and progress panel. **Done** (`PART_A_3_PROPOSAL.md`).
4. **Build A, B and C** in parts P1 to P6, each measured. **Done, live Dec 3.**
5. **Dictionary gaps (section 4):** 5.1 and 5.2 **done, live**; 5.3 net price and graduation rates built, Outcome Measures being built, then a rebuild and deploy, after which 5.3 pauses; 5.4 deferred; 5.5 to be built as shared tool logic for both versions.
6. **Decide:** **decided Dec 4, 2026: go to version 3** with the combined design (`V3_PROPOSAL.md`), starting with the local MCP prototype (V3.0a). Version 2 stays live meanwhile, with no new menu operations beyond the work in flight.

## 7. Decisions for the owner

1. Improve version 2 with A, B and C before any version 3 work: **decided, Nov 29, 2026; done.**
2. The seven conventions for the conversation set: **approved, Nov 29, 2026.**
3. Field-of-study codes and the subjects list: **done** (Nov 30 and P4).
4. The Stop button and progress panel, feedback and the tester link: **done** (P5).
5. Haiku stays the model for version 2: **decided** (step 2 baseline).
6. Step 5 pacing: pause 5.3 after Outcome Measures, then rebuild and deploy: **decided, Dec 4, 2026.**
7. Go to version 3 with the combined design: **decided, Dec 4, 2026** (`V3_PROPOSAL.md`).
