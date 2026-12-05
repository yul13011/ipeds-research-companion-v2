# Plan: from lookup tool to conversation

Drafted Nov 29, 2026, with Claude in chat; reorganised Dec 1, 2026; updated Dec 4, 2026 · for owner review

**Status (Dec 4, 2026):** Part A's changes A, B and C, the stability work and the Stop button are built and live (Dec 3); step 5 (dictionary gaps) is about half done. Version 3 was decided on Dec 4 (Part B, the combined design), starting with a local MCP prototype (V3.0a) once the step 5 work in flight is deployed. Version 2 stays live and keeps improving until version 3 replaces it. Issues referred to are in `docs/reports/stage6/manual_testing_notes.md`.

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

Fixing each issue inside that structure would mean adding special cases one by one: the patch-by-patch growth version 2 was built to avoid. This plan has two parts. **Part A** makes three general changes to version 2 that address most of the issues without special cases; it is built and live. **Part B** describes version 3, a Claude conversation with IPEDS data built on version 2's tools, decided on Dec 4, 2026, because version 2's fixed menu of operations still needs a new operation for each new kind of question. Part A's changes and step 5's dictionary work carry into version 3, so nothing is wasted.

---

# PART A. IMPROVING VERSION 2 (BUILT AND LIVE)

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

**Scores (Haiku), before Part A and now:** the 31 conversations 44 → 52 of 83 turns (target 66 not reached); the held-back third 18 → about 21 of 27; questions about the answer 22 → 31–32 of 40; the question set 120 of 128 on the current grading, with no drop.

Not in scope: multi-step analyses, research planning and web search, which stay version 3 territory (Part B).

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

**Step 5 build plan, re-scoped for the MCP route** (owner, Dec 3, 2026). The diagnosis (`docs/reports/PART_A_STEP5_DIAGNOSIS.md`) found that the data step already answers the test-optional questions (1,058 test-optional schools; 7 of 8 Ivies, Harvard reporting "required" for fall 2024); the model fails because it never sees a coded measure's codes. With the MCP server and version 3 ahead (section 13.1), step 5 is sorted by one rule: **the LLM can solve vocabulary, but not definitions, calculations, or facts IPEDS doesn't hold.** Whatever involves a definition or a calculation must live in the shared tools, because on the MCP route Claude's reply never passes a grounding check.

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
6. **Decide:** **decided Dec 4, 2026: go to version 3** with the combined design (Part B), starting with the local MCP prototype (V3.0a, sections 13 and 13.1). Version 2 stays live meanwhile, with no new menu operations beyond the work in flight.

## 7. Decisions for the owner

1. Improve version 2 with A, B and C before any version 3 work: **decided, Nov 29, 2026; done.**
2. The seven conventions for the conversation set: **approved, Nov 29, 2026.**
3. Field-of-study codes and the subjects list: **done** (Nov 30 and P4).
4. The Stop button and progress panel, feedback and the tester link: **done** (P5).
5. Haiku stays the model for version 2: **decided** (step 2 baseline).
6. Step 5 pacing: pause 5.3 after Outcome Measures, then rebuild and deploy: **decided, Dec 4, 2026.**
7. Go to version 3 with the combined design: **decided, Dec 4, 2026** (Part B).

---

# PART B. VERSION 3: A CLAUDE CONVERSATION WITH IPEDS DATA

*Revised Dec 4, 2026, at the owner's request.* This combines the earlier Part B (a model that talks freely but touches IPEDS only through version 2's tested operations) with an open **query and analysis path**, so that new kinds of questions (shares of schools, correlations, regressions, vague exploratory questions) no longer each need a new operation. The earlier Part B is archived in `docs/archive/V3_PROPOSAL_2026-12-04.md`.

**Why the change.** Version 2 answers by choosing from a fixed menu of operations. Every new kind of question ("what percentage of schools…", "is there a relationship between…", "controlling for size") needs a new operation or rule, so the patching is built into the design. The earlier Part B fixed the conversation but kept the menu, so the patching would have continued behind a better conversation. The owner's goal: "a Claude chat, but using data from IPEDS".

## 8. What version 3 is

A conversation with Claude that answers IPEDS questions on **two paths**:

1. **The tested path (preferred):** version 2's operations as tools, for standard questions: lookups, trends, rankings, lists, breakdowns, group figures, counts and school-against-group comparisons, everything the evaluation sets cover. Figures are computed by tested code that applies the dictionary's conventions.
2. **The analysis path (for everything the menu can't do):** read-only SQL on a clean data layer, and a sandboxed Python environment, for shares, correlations, regressions, custom groupings and multi-step analysis. The model writes the query and the code; the conventions are provided as views and functions, so the correct path is the easy one.

**Principles:**
1. **Every number comes from executed code:** a tested operation, or a query or analysis the user can see. Never from the model's memory or from arithmetic in its prose. (This replaces version 2's "the AI never writes SQL".)
2. **Tested path first:** when a tested operation can answer, the model must use it. The analysis path is for what the menu can't do.
3. **Every answer says which path produced it.** Analysis-path answers are labelled "custom analysis" and show the query and code in "How I got this answer".
4. **Code decides facts about the data:** which years are held, whether IPEDS collects something, which schools are in a group, which schools answer a survey item. Tools return these facts; the model doesn't decide them.
5. **Conventions live in the dictionary and the data layer** (views and functions), not in the model's instructions. No rules for one phrasing.
6. **Every statement can be checked** (section 9.5).

| | Tested path only (earlier Part B) | Query only | **Both (this design)** |
| --- | --- | --- | --- |
| Conversation (memory, follow-ups, explaining answers) | Yes | Yes | Yes |
| A new kind of question | Needs a new operation | A new query | A new query |
| Standard questions | Tested, reliable | Model-written each time, so less reliable | Tested, reliable |
| How it fails | Declines | Plausible but wrong query | Declines rarely; analysis answers can be wrong, so they are labelled and shown |

## 9. How it works

### 9.1 The conversation loop

Each turn:
1. The model reads the conversation so far: questions, its replies, the tools it called and their results, and any open offers.
2. It decides what to do: answer, ask, call tools, or offer alternatives. For data, it tries the **tested path first**; it uses the analysis path only when no tested operation fits.
3. Each tool call goes through code, which checks it and returns a result with its source.
4. The model writes the reply around the results.
5. **The grounding check** (section 9.5) runs on the reply before the user sees it. A reply that fails is corrected or replaced by a plain version written by code.
6. The page shows tables and charts from the tool results, with the model's text around them, and "How I got this answer" lists the path, the tools called and, for analysis, the query and code.

### 9.2 Tested-path tools (version 2's workflow, wrapped)

| Tool | What it does | From version 2 |
| --- | --- | --- |
| **find_measures** | Searches the dictionary (with code labels) for measures that fit a description; returns tags, titles, years held, codes, notes | The shortlist search, improved in step 5 |
| **find_schools** | Finds schools, nicknames, main campuses and groups; returns IDs, official names, group definitions and sizes | The school directory, groups, the main-campus rule |
| **get_data** | Runs one structured request (look up, compare, trend, rank, list, breakdown, group figure, split, count, share of reporting schools, school against group), with schools shown and years shown | The request, resolve, fetch and show steps |
| **years_held** | Which years a measure is held, and the latest | Part 6.0 and the year rules |
| **explain** | A concept, glossary entry, measure definition or code label, labelled with its source | Part 5f, `value_labels` |
| **what_exists** | What IPEDS has on a topic, what it doesn't collect (`outside_ipeds`), and where to look instead | The "what data exists" step |
| **about_answer** | What an earlier result contains: group, filters, number of schools, years, how it was combined, source | Part A's memory of results |

### 9.3 Analysis-path tools (new)

| Tool | What it does | Safeguards |
| --- | --- | --- |
| **describe_data** | The clean data layer's views: columns in plain words, universe, years, codes, and which convention functions apply | Generated from the dictionary |
| **run_query** | Read-only SQL on the clean data layer; returns the rows and the SQL | Read-only connection; time limit (as Part A, 20 s); row cap; only the clean layer's views |
| **analyze** | Python in a sandbox (pandas, numpy, statsmodels, charts) on query results: shares, correlations, regressions, distributions | No network, no files beyond the session; time and memory limits; code and output returned |
| **examples** | Verified example queries from the evaluation sets, matched to the question | Each example's answer checked against a known figure |

### 9.4 The clean data layer (built on step 5)

The analysis path's accuracy depends mostly on how the data is presented, not on the model's SQL skill: most errors on realistic databases are knowledge errors (the wrong column, population or code), not syntax. So IPEDS's quirks are resolved once, in views and functions, instead of being left to the model:
- **Long format:** one row per school and year (and category where relevant), with plain column names; the year is a column, not part of a variable name; earlier-year copies resolved.
- **Public and private variants merged:** one column where IPEDS has a public and a private version with the same title (e.g. net price `NPIS…`/`NPT…`), with the form noted.
- **Codes labelled:** coded answers carry their IPEDS label (`value_labels`) and everyday words.
- **Category sets as columns:** income band, race/ethnicity, gender, cohort (step 5.3).
- **Universe flags:** reports admissions criteria, Title IV status, main campus, degree-granting, and so on, so a share uses the right base.
- **Convention functions:** latest year held; a rate pooled from counts; mean per school; weighted net price (same-population weights); share of reporting schools; main campus; group members.
- Built in stages, starting with the most-asked areas (admissions, enrollment, completions, graduation rates, net price and cost, finance core, staff).

### 9.5 Grounding and checks, enforced by code

1. **Numbers:** every number in the reply must appear in a tool result from this conversation (tested or analysis), years, counts of schools and the user's own numbers excepted.
2. **Claims about IPEDS:** a statement that IPEDS does or doesn't collect something must come from what_exists or explain.
3. **Path and code shown:** analysis answers are labelled "custom analysis", with the query and code available in "How I got this answer".
4. **Automatic checks on analysis queries:** the universe and, for shares, the denominator are stated; years are not mixed within a figure; rates are pooled from counts, never averaged (an average over a rate column is flagged); small groups carry the small-cohort warning; regressions report n and fit, and use association language.
5. **No causal claims** from IPEDS data; correlation and regression results are described as associations.
6. **Every figure carries its source.**

### 9.6 Conversation memory

The model sees the full conversation, including its tool calls and results. So offers are remembered, it can answer about its own answers (about_answer), follow-ups need no merge rules, and long conversations are trimmed to the recent turns plus a summary.

### 9.7 The model

The loop and the analysis path need a capable model: **Sonnet** likely, **Opus** for complex analysis if measurements support it, and possibly Haiku for simple tested-path lookups. Chosen from measurements on the evaluation sets, not by assumption.

## 10. What it achieves

### 10.1 The issues, fixed by the structure

| Issue | How version 3 handles it |
| --- | --- |
| Forgotten offers; half a question dropped; "is this a total?" | Memory and about_answer (Part A's changes, now natural) |
| No alternative offered (econ PhD enrollment) | what_exists, then the nearest measure offered and run on "yes" |
| "No data for 2025" when no year was asked | years_held returns the latest year; the model uses it and says so |
| "What percentage of schools are test optional?" | get_data's share of reporting schools, or a query using the universe flag, with the base stated |
| Correlations, regressions, "controlling for size" | The analysis path, labelled, with query and code shown |
| Vague, exploratory questions | The model asks what is meant, explains what IPEDS can show, and proposes measures |

### 10.2 New things users can do

1. **Explore without knowing the terms**, and have measures suggested for a goal.
2. **Multi-step questions**, with a short plan shown first when long.
3. **Ask about any answer:** what was included, how it was calculated, why a school is missing.
4. **Get the nearest answer, not a dead end.**
5. **Analyse:** shares, distributions, correlations, regressions and custom groupings, with the method shown.
6. **Plan research:** which measures fit a question, their limits, and which years are comparable.

### 10.3 Where the accuracy comes from

- **Tested path:** as version 2, measured by the existing evaluation sets.
- **Analysis path:** the clean data layer, the convention functions, verified examples, the automatic checks and visible code; measured by a new **analysis set** (shares, correlations, regressions, custom groups) with answers computed independently and checked by the owner.
- The realistic ceiling for the analysis path is a capable analyst who is usually right and shows the work, not a vetted report. Answers are labelled accordingly.

## 11. What stays, what changes, what goes

**Stays:**
- the database, the dictionary and DECISIONS.md, now also feeding the clean data layer;
- version 2's operations, resolve rules and year rules, as the tested path;
- the page, tables, charts and downloads; the question log, the feedback tab and the tester link; the spending guard; hosting on Render;
- the code tests and the evaluation sets.

**Changes:**
- the interpret step becomes the conversation loop;
- the principle "the AI never writes SQL" becomes "every number comes from executed code, tested path preferred";
- user messages are written by the model under the grounding check; code still writes the facts.

**Goes:**
- the follow-up merge rules, the "closest matches" word list and the instruction lines that steer form-filling;
- **new menu operations:** after Part A and step 5, new kinds of questions go to the analysis path instead of new operations.

## 12. Risks and safeguards

| Risk | Safeguard |
| --- | --- |
| A plausible but wrong analysis query (wrong denominator, mixed years, averaged rates) | The clean data layer and convention functions; verified examples; automatic checks (section 9.5); query and code shown; labelled "custom analysis"; the analysis set run regularly |
| The model uses the analysis path when a tested operation fits | Instruction plus a check: questions the tested path covers are flagged if answered by a query; measured on the evaluation sets |
| Fluent but wrong text | The grounding check on every reply; numbers only from tools; coverage claims only from knowledge tools |
| Associations read as causes | Association language required; general context labelled; review in testing |
| Unsafe queries or code | Read-only database; views only; time and row limits; Python sandbox with no network |
| Cost per question rises | Sonnet costs roughly 10 to 20 times Haiku per call, and analysis turns call several tools: perhaps a few cents a turn, to be measured. The spending guard caps the day; prompt caching cuts repeated context |
| Slower turns | Probably 5 to 20 seconds for analysis; the progress steps and Stop button (Part A) show and control it |
| Harder testing | The conversation set, the question set and the new analysis set, graded on the full exchange |

Costs and times are estimates; the prototype measures them first.

## 13. How to build it, in stages

Version 2 stays live throughout. Each stage ends with a measurement, and the owner decides whether to continue.

| Stage | What | Gate |
| --- | --- | --- |
| **V3.0a MCP prototype** (small) | The shared tools module: find_measures, find_schools, get_data (tested path), plus describe_data and run_query on a first slice of the clean data layer (admissions, enrollment, graduation rates, net price); a local MCP server connected to the owner's Claude Desktop. The owner tries it, including correlation and vague questions; the conversation set and a first analysis set are run through it | Tested-path questions at least as good as version 2; analysis answers mostly right, with errors visible in the shown query; the owner's judgment |
| **V3.0 App prototype** | The conversation loop with the Claude Agent SDK; the analyze sandbox; the grounding check and the analysis checks; locally, on Sonnet (and Opus for analysis) | Clearly better than version 2 on conversations; analysis set accuracy acceptable; cost and speed acceptable |
| **V3.1 Clean data layer, full** | All most-asked areas as views; convention functions complete; verified examples from the evaluation sets | Analysis set passes at the agreed level; no tested-path regression |
| **V3.2 Knowledge and page** | what_exists, years_held, about_answer; tables and charts from tool results; "How I got this answer" with path, query and code | The issues in section 10.1 and their variants pass |
| **V3.3 Stage 7 as tools** | web_search with confirmed lists; comparing and suggesting measures | The Stage 7 questions pass |
| **V3.4 Switch** | Hosting; the switch test (all evaluation sets, real users' questions, speed and cost on the host, owner test) | Switch the live link; version 2's code remains as the way back |

### 13.1 Two front doors on one set of tools (owner decision, Dec 2, 2026)

The owner wants both an **MCP server** (IPEDS tools that Claude itself calls, inside the Claude app) and the **version 3 app** (her own page, open to anyone with the link). Both use the same tools and the same clean data layer, built once:

```
        version 2's code + the clean data layer (dictionary, schools, conventions)
                                  |
            the tools: tested path (find_measures, find_schools, get_data, ...)
                       analysis path (describe_data, run_query, analyze, examples)
                        /                                   \
              MCP server                               version 3 app
        (Claude's app is the chat)             (Agent SDK loop + the owner's page)
```

Every fix to the tools or the data layer improves both, and one set of evaluations tests both. Definitions and calculations live in the tools and the data layer, never in Claude's memory or prose arithmetic; vocabulary can be left to Claude (step 5 was re-scoped on this rule, section 4).

| | MCP server | Version 3 app |
| --- | --- | --- |
| The tools and data layer | Shared | Shared |
| Conversation loop, memory, offers | Claude's app | Built with the Claude Agent SDK |
| Page: chat, tables, charts, Stop, feedback | Claude's app | Built; much reused from version 2 |
| **Grounding check on every reply** | **Not possible:** the reply is written inside Claude's app. Tools guarantee what they return, and tool descriptions instruct Claude to state only returned figures and to show queries, but a stray number can't be blocked | Built (section 9.5) |
| Cost guard, question log, tester link | Not needed: users use their own Claude | Built; reused from version 2 |
| Who it suits | The owner and expert users (IR staff) who can judge answers and read a query; needs a Claude plan with custom connectors (check current plans) | The public, where the checks matter |
| Rough effort | Days for the prototype | Weeks |

**Hosting the MCP server:** locally first, on the owner's PC beside the database, connected to Claude Desktop or Claude Code (the official MCP package for Python, installed in `.venv` with her approval). Online later, on Render, inside the existing service (a Render disk attaches to one service only) or as its own service with its own disk; users add its address as a custom connector. Read-only public data, so no logins; the same safeguards as the app.

## 14. Decisions for the owner

1. **The combined design** (tested path preferred, analysis path for the rest): decided Dec 4, 2026.
2. **Two front doors** (MCP server and app on shared tools): decided Dec 2, 2026.
3. **Pause new menu operations** in version 2 after the work in flight (Outcome Measures, the year and share fixes, and step 5.5 as shared tool logic): **decided, Dec 4, 2026.**
4. **Go ahead with V3.0a**, the MCP prototype with the query tool on a first slice of the clean data layer: recommended, after the step 5.3 deploy. How the clean data layer is built (views over the raw tables, generated from the dictionary) is to be revisited with a worked example before V3.0a starts.
5. **The analysis set:** about 30 questions (shares, correlations, regressions, custom groups) with answers computed independently and reviewed by the owner, as the measure for the analysis path.
6. **Model and cost ceiling:** let the prototypes measure Sonnet and Opus; then set the cost per turn and per day (the guard is $2 a day now).
7. **Stage 7:** fold its items into V3.3 as tools. Recommended: yes.
