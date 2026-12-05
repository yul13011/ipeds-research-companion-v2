# Plan: from lookup tool to conversation

Drafted Nov 29, 2026, with Claude in chat; reorganised Dec 1, 2026 · for owner review

**Order:** Part A first: three general changes to version 2 (changes A, B and C), with the stability and dictionary work alongside, measured on the conversation test set. Part B, version 3, only if Part A isn't good enough. Issues referred to are in `docs/reports/stage6/manual_testing_notes.md`.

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

Fixing each issue inside that structure would mean adding special cases one by one: the patch-by-patch growth version 2 was built to avoid. This plan has two parts. **Part A** (now) makes three general changes to version 2 that address most of the issues without special cases. **Part B** describes version 3, the conversational research companion in V2_PLAN.md section 12.1, built on version 2; it is only needed if Part A isn't enough. Part A's changes are also the first steps of version 3, so nothing is wasted either way.

---

# PART A. IMPROVING VERSION 2 (NOW)

## 2. Three changes to version 2

Three changes that address most of the issues at a fraction of version 3's cost and risk. All three are general (they apply to every question), and A removes special cases rather than adding them, so they are not patch-by-patch growth. Change C was added Dec 1, 2026.

### 2.1 Change A: remember the conversation, and write the complete request each turn

- **What the model sees:** the recent turns of the conversation: the user's questions, what the app answered, the offers it made, and the request behind each answer (trimmed to a set size, older turns summarised).
- **What it returns:** the complete new request, not only the changes. Code validates it as now.
- **Two dimensions stated every turn** (Issue 10): `schools_shown` (one combined figure, or each school) and `years_shown` (one year, a sum or average over the range, or one point per year). A follow-up such as "break it down by school" or "show each year" rewrites the request with only that dimension changed, and "Interpreted as" names both.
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

| Issue (manual_testing_notes.md) | With A, B and C |
| --- | --- |
| 1. Offer forgotten; half a question dropped | Fixed: the offer is visible and saved; the model answers what it can and asks about the rest |
| 2. No alternative (econ PhD enrollment) | Fixed: the model offers economics doctorates as a checked, runnable request |
| 3. Degrees by field of study | Not fixed by A or B: needs the field-of-study codes (section 4) |
| 4. "Is this a total?" | Fixed: the model sees what was done and says so |
| 5. How many campuses | Mostly fixed: an honest answer and an offer; mergers need dictionary work (section 4) |
| 6. SAT 1450 | Mostly fixed: explanation and offer; needs the "no total SAT" dictionary row (section 4) |
| 7. Group trend shows only two years | To check: may also need the request form to express "trend, each school, every year" clearly |
| 8. A field shows no value (Yale CS under 11.01, not 11.07) | Fixed by C: the empty answer says where the school does report and offers it; the reviewed subjects list makes the first answer right for common subjects |

| 10. Can't reshape an answer (combined or each school; one year, sum or trend) | Fixed by A with the two dimensions stated in the request (section 2.1); large national trends also need the stability work |
| 9. A slow question freezes the app; no Stop, little visibility | Not by A, B or C alone: needs the stability work and the Stop button and progress panel (section 4) |

Not in scope: multi-step analyses, research planning and web search, which stay version 3 territory (Part B).

## 4. Work needed alongside, whichever way the app goes

These gaps exist whatever the architecture, and the issues showed them:
1. **Field-of-study codes (CIP):** the four-digit series were loaded Nov 30, 2026, with the CIP 2010-to-2020 change handled. Still to do: a **reviewed subjects list** (everyday subjects as lists of codes, e.g. computer science = 11.01 + 11.07; Issue 8) and the NCES crosswalk in docs/sources.
2. **Women's colleges and similar groups** IPEDS doesn't flag: reviewed lists, then confirmed web lists in Stage 7.
3. **Mergers and related campuses** as askable facts, and their effect on trends.
4. **SAT:** the "no total score" row, and admission chances.
5. **How group figures are combined,** stated every time (total, mean per school, pooled rate), and what "average" means for dollar amounts.
6. **Stability and visibility (Issue 9):** indexes and a time limit for data queries; a Stop button; a progress panel and a collapsible "How I got this answer" under each reply.

**Step 5 gap list from the finance and coverage questions** (added Dec 1, 2026; `docs/evaluation/questions.csv`, rows `finance:` and `coverage:`). Nothing in the app covers these today:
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

**Issue: coded answers can't be found or filtered** (added Dec 2, 2026, from manual testing). "Is Yale test optional?", "How many schools are test optional?" and "Which schools make the SAT or ACT optional?" all fail, though IPEDS has the answer: the admissions survey's test-scores item (ADM.ADMCON7), coded 1 = required, 5 = not required but considered if submitted ("test optional institutions"), 3 = not considered ("test blind institutions").
- **Cause:**
  - *Search:* the shortlist reads a measure's name and synonyms, its table title and only the first 300 characters of the long description. It never reads code labels. "Test optional" appears only in a code label, so the search can't find it.
  - *No filter on a coded value:* the database already holds the codebook labels (`value_labels`), but they are used only to show a school's answer ("Does Mount Holyoke provide on-campus housing?" works). Schools can be counted, listed or grouped only by the ~160 characteristics in `school_groups.csv`; the other ~440 coded variables (admissions considerations, most institutional characteristics, flags) can't be used that way.
- **Fix (step 5):**
  1. Index `value_labels` in the shortlist at low weight, so code labels are searchable.
  2. A filter on a coded value: count, list or group schools where a variable has a given code, through the existing operations ("How many schools are test optional?", "Which Ivies are test optional?", "Graduation rates at test-optional schools").
  3. Everyday words per code where IPEDS's wording isn't how people talk: a `codes` column in `measures.csv` holding only the words (e.g. `5 [test optional]; 3 [test blind]`), with the IPEDS wording taken from `value_labels`. Owner preference over a separate file.
  4. Show the IPEDS wording in "Interpreted as" ("Test optional (IPEDS: not required for admission, but considered if submitted), fall 2024").
- **Related, same family of gaps:** net price by family income (the five bands are separate variables, and the shortlist's five-per-table cap cuts the middle ones), and other measures where IPEDS puts a category in the variable name. The first task of step 5 is the diagnosis brief below; its result is one "make the data reachable" design covering all of these.

**Step 5, first task: diagnosis brief "make the data reachable"** (owner, Dec 2, 2026). Diagnose and propose only; no fixes until the owner approves.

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
| **5.1** Shortlist tidying (code only) | Fold earlier-year copies of a measure into one entry; keep the 134 admin variables (response status, imputation method) off the shortlist; index code labels (`value_labels`) at low weight | **Keep:** the tools must return the right data for both front doors |
| **5.2** Codes to the model (code only) | Show each coded measure's codes when it is shortlisted; "Interpreted as" names the exact IPEDS category and the year | **Keep:** fixes test optional, legacy, open admission, housing, calendar |
| **5.3** Named category sets | Income bands, cohorts, residency × living arrangement, function × type, race and gender rates; the weighted net price (same-population weights only) | **Keep:** shared tool logic |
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

Parts 5.1 and 5.2 are code only and can be deployed without a new dataset revision; 5.3 and 5.5 share one revision at the end.

## 5. Trade-offs

- **Cost and speed:** longer calls because of the conversation history; a modest increase, softened by prompt caching. Still far cheaper than version 3 on Sonnet.
- **Haiku's ability:** whether Haiku uses a whole conversation well is the main unknown. The conversation test set measures it; if it falls short, Sonnet for follow-up turns only is the fallback.
- **The prompt limit:** the conversation history isn't part of the 2,500-word instruction limit, but the instructions for A and B must fit within it. Removing the merge-related lines should make room.

## 6. Steps

Each step ends with a stop for owner review.

1. **Stability (Issue 9):** indexes and a time limit for data queries.
2. **Measure first:** turn the conversation test set (`docs/reports/stage6/conversation_set_draft.csv`, 27 conversations, conventions approved Nov 29) into tests; baseline run on Haiku and on Sonnet.
3. **Propose A, B and C** together with the Stop button and progress panel: what changes, which merge steps are removed, the reply-format check, line counts, cost and speed.
4. **Build A, B and C** as one change order; measure on the conversation set and the full question set, with cost and speed.
5. **Dictionary gaps (section 4):** the subjects list, women's colleges and similar groups, mergers, SAT rows, how group figures are combined.
6. **Decide:** if conversations are handled well, carry on with version 2 (Stage 7 items next, as tools where possible). If not, go to the version 3 prototype (Part B, section 13), starting with the local MCP server (section 13.1), with A, B and C already built.

## 7. Decisions for the owner

1. Improve version 2 with A, B and C before any version 3 work: **decided, Nov 29, 2026.**
2. The seven conventions for the conversation set: **approved, Nov 29, 2026.**
3. Field-of-study codes in parallel: **done** (four-digit series, Nov 30, 2026); the subjects list is next.
4. Still open: the subjects list (proposal requested), the Stop button and progress panel design (in step 3), and the cost limit if Sonnet turns out to be needed for follow-ups.

---

# PART B. VERSION 3 (ONLY IF PART A ISN'T ENOUGH)

The design below is kept for the decision in step 6. Its tools reuse version 2's operations, and Part A's changes become parts of it.

## 8. What version 3 is

A conversation with a capable model that **can talk freely but can only touch IPEDS through version 2's tested tools.** The model decides what to look up, in what order, and how to explain it. The code decides every number and every fact about the data.

What stays exactly as in version 2:
1. **The AI never produces a number or writes SQL.** Every figure comes from a version 2 operation.
2. **Code decides facts about the data:** which years are held, whether IPEDS collects something, which schools are in a group.
3. **Conventions live only in the dictionary.**
4. **No rules for one phrasing.**
5. **Every statement can be checked**, now enforced on the whole reply, not just a template.

## 9. How it works

### 9.1 The conversation loop

Each turn:
1. The model reads the whole conversation so far: questions, its own earlier replies, the tools it called and their results, and any offers still open.
2. It decides what to do: answer, ask, call one or more tools, or offer alternatives.
3. Each tool call goes through version 2's code, which checks it and returns a result with its source.
4. The model writes the reply around the results.
5. **A grounding check** runs on the reply before the user sees it (section 9.3). A reply that fails is corrected or replaced by a plain version written by code.
6. The page shows the tables and charts exactly as version 2 draws them, from the tool results, with the model's text around them.

### 9.2 The tools: version 2's workflow, wrapped

| Tool | What it does | From version 2 |
| --- | --- | --- |
| **find_measures** | Searches the dictionary for measures that fit a description; returns tags, titles, years held, notes | The shortlist search, misspellings, synonyms |
| **find_schools** | Finds schools, nicknames and groups; returns IDs, official names, group definitions and sizes | The school directory, groups, comparison groups |
| **get_data** | Runs one structured request (look up, compare, trend, rank, list, breakdown, group figure, split, count, school against group) and returns the table, how it was combined, how many schools, the years, notes and sources | The request, resolve, fetch and show steps |
| **years_held** | Which years a measure is held, including earlier-year columns | Part 6.0 |
| **explain** | A concept, glossary entry or measure definition, labelled with its source | Part 5f |
| **what_exists** | What IPEDS has on a topic, what it doesn't collect (outside_ipeds), and where to look instead | The "what data exists" step, outside_ipeds.csv |
| **about_answer** | What an earlier result contains: group, filters, number of schools, years, how it was combined, source | New, read from the stored result |
| **web_search** (later) | Learns what an unfamiliar term means; proposes a list of schools for the user to confirm | Stage 7 |
| **calculate** (later) | Ratios, differences, percent change and shares of measures, built and checked by code | Stage 7's formula field |

Every tool runs version 2's existing checks: only real measures and schools, the dictionary's conventions applied in the usual order, years decided by code. The tools can't do anything version 2 can't already do safely. They make it available to a model that can use it flexibly.

### 9.3 Grounding, enforced by code

1. **Numbers:** every number in the reply must appear in a tool result from this conversation (years, counts of schools and the user's own numbers excepted). This extends version 2's summary check to the whole reply.
2. **Claims about IPEDS:** a statement that IPEDS does or doesn't collect something must come from what_exists or explain. The model can't decide that on its own.
3. **Three kinds of statement, visibly distinct:** IPEDS data (from get_data), IPEDS documentation (from explain and what_exists), and general context (the model's own knowledge, labelled as such, never containing a number).
4. **No causal claims from IPEDS data:** the model describes; it doesn't explain why rates differ unless a source says so.
5. **Every figure carries its source,** shown under the table as now.

### 9.4 Conversation memory

The model sees the full conversation, including its own tool calls and results. So:
- **Offers are remembered:** "yes" or "the second one" refers back to what it said.
- **It can answer about its own answers:** about_answer reads the stored result.
- **Follow-ups need no merge rules:** the model writes a new complete request, informed by everything before. Version 2's merge steps (no_measure, plus_schools, replace-or-add, kept-schools) go away.
- Long conversations are trimmed to the most recent turns plus a summary of earlier ones, within a set size.

### 9.5 The model

Version 3 needs a model that's good at conversation and at choosing tools. That's likely **Sonnet**, with Haiku kept for simple single lookups if the measurements support it. The choice is made from the conversation test set, not by assumption (section 13).

## 10. What it achieves

### 10.1 The issues, fixed by the structure rather than case by case

| Issue | How version 3 handles it |
| --- | --- |
| 1. A forgotten offer; half a question dropped | The model sees its own offer; it answers Mount Holyoke's rate and asks which schools count as women's colleges, in one reply |
| 2. No alternative for econ PhD enrollment | what_exists says enrollment by major isn't collected; the model offers research doctorates in economics and runs it on "yes" |
| 3. Degrees by field of study | A dictionary gap: the field-of-study codes must be set up either way (section 4); then find_measures and get_data handle it |
| 4. "Is this a total?" | about_answer: "That's the total across 1,6xx private nonprofit schools; the average per school is $X" |
| 5. How many campuses | what_exists: IPEDS doesn't count campuses; the model offers the colleges that merged into CT State |
| 6. SAT 1450, "can I get in?" | The model explains that IPEDS can't predict admission and has no total SAT, and offers where the user's section scores fall at each school |

### 10.2 New things users can do

1. **Explore without knowing the terms:** "I'm interested in how well colleges serve first-generation students." The model asks what they mean, explains what IPEDS can and can't show, and proposes measures.
2. **Multi-part and multi-step questions:** "Compare Smith's graduation rate and net price with other women's colleges, then show which improved most since 2015": several tool calls, shown as a short plan first when it's long.
3. **Ask about any answer:** what was included, how it was calculated, why a school is missing, what a footnote means.
4. **Get the nearest answer, not a dead end:** when the exact figure isn't in IPEDS, the closest figure IPEDS has, with what's different about it.
5. **Have results explained:** what a measure does and doesn't capture, comparability breaks, provisional data, all from documentation.
6. **Plan research:** which IPEDS measures fit a research question, their limits, and which years are comparable (items 46 and 47 of the plan, now natural).

## 11. What stays, what changes, what goes

**Stays (most of version 2):**
- the database, the dictionary and DECISIONS.md;
- the operations, the resolve rules and the year rules;
- the page, the tables, the charts and the downloads;
- the question log and the Google Sheet;
- the spending guard;
- hosting on Render;
- the 390 code tests.

**Changes:**
- **the interpret step** becomes the conversation loop;
- **the reply format** becomes the tool definitions;
- **user messages** are written by the model under the grounding check, instead of only by code templates. Code still writes the facts: a decline reason, a years-held statement, a convention statement.

**Goes:**
- the follow-up merge rules;
- the "closest matches" word list;
- the instruction lines added to steer Haiku's form-filling (the prompt at 2,496 of 2,500 words).

## 12. Risks and safeguards

| Risk | Safeguard |
| --- | --- |
| Fluent but wrong answers | The grounding check on every reply; numbers only from tools; IPEDS coverage claims only from knowledge tools |
| Descriptive results read as causal | An instruction, plus review in testing; general context labelled |
| Harder testing | The conversation set becomes the main measure, graded on the full exchange: right tools, right figures, right statements, and the page. The existing question set and code tests stay |
| Cost per question rises | Sonnet costs roughly 10 to 20 times Haiku per call, and a turn may call several tools. Estimate: about 2 to 6 cents a turn, to be measured. The spending guard caps the day; prompt caching cuts repeated context |
| Slower turns | Several tool calls per turn: probably 5 to 15 seconds. The status line shows progress; limits to be set from measurements |
| The model wanders | Tools are the only way to data; a cap on tool calls per turn; the loop ends with an answer or a question |

Costs and times above are estimates. The prototype (section 13) measures them before anything is decided.

## 13. How to build it, in stages

Version 2 stays live throughout. Each stage ends with a measurement against version 2, and the owner decides whether to continue.

| Stage | What | Gate |
| --- | --- | --- |
| **V3.0 Prototype** (small) | The loop; four tools wrapped (find_measures, find_schools, get_data, explain); the number check; run locally on the conversation test set, on Sonnet and Haiku | Clearly better than version 2 on conversations, at an acceptable cost and speed. If not, stop and fix version 2 within its design instead |
| **V3.1 Grounding and memory** | All five grounding rules; offers and about_answer; the page integration (tables and charts from tool results, text around them) | Grounding check passes on every turn of the conversation set; no number without a source |
| **V3.2 Knowledge tools** | what_exists and years_held; the section 4 dictionary work (CIP, groups, mergers, SAT, how figures are combined) | The six issues and their variants pass |
| **V3.3 Stage 7 as tools** | web_search with confirmed lists; calculate; comparing and suggesting measures | The Stage 7 questions pass |
| **V3.4 Switch** | Hosting the new version; the switch test (conversation set, success test, real users' questions, speed and cost on the host, owner test) | Switch the live link; version 2's code remains as the way back |

The prototype is the decision point. It costs a fraction of a stage and answers the real question: does a conversational model with version 2's tools handle your conversations well enough to justify the change?

### 13.1 Two front doors on one set of tools: an MCP server first, then the app (owner decision, Dec 2, 2026)

The owner wants both: an **MCP server** (IPEDS tools that Claude itself calls, inside the Claude app) and the **version 3 app** (her own page, open to anyone with the link). Both use the same tools, built once:

```
        version 2's code (dictionary, schools, get figures, conventions)
                                 |
                      the tools (one module): find_measures,
                  find_schools, get_data, explain, what_exists, ...
                       /                              \
             MCP server                           version 3 app
       (Claude's app is the chat)         (Agent SDK loop + the owner's page)
```

Every fix to the tools (step 5's code labels and income bands, for example) improves both, and one evaluation set tests both. Because the MCP route has no grounding check on Claude's reply, **definitions and calculations must live in the tools**, never left to Claude's arithmetic or memory; vocabulary can be left to Claude. Step 5 was re-scoped on that rule (section 4).

| | MCP server | Version 3 app |
| --- | --- | --- |
| The tools | Built (shared) | The same tools |
| Conversation loop, memory, offers | Claude's app does it | Built, with the Claude Agent SDK providing the loop |
| Page: chat, tables, charts, Stop, feedback | Claude's app | Built; much reused from version 2 |
| **Grounding check on every reply** | **Not possible:** the reply is written inside Claude's app, out of reach of the code. Tools guarantee what they return, and tool descriptions instruct Claude to state only returned figures, but a stray number can't be blocked | Built (section 9.3): every reply passes the check before the user sees it |
| Cost guard, question log, tester link | Not needed: users use their own Claude | Built; reused from version 2 |
| Who it suits | The owner and expert users (IR staff) who can judge answers; needs a Claude plan with custom connectors (check current plans) | The public, where the guarantee matters |
| Rough effort | Days | Weeks |

**Hosting the MCP server:**
1. **Locally first:** runs on the owner's PC beside the database, connected to Claude Desktop or Claude Code by a configuration entry. Only the owner uses it; no extra cost beyond her Claude plan. Needs the official MCP package for Python, installed in `.venv` with her approval.
2. **Online later:** on Render, either inside the existing service (sharing its disk and database, since a Render disk attaches to one service only) or as its own service with its own disk and database copy. Users add its web address as a custom connector in Claude. Read-only public data, so no logins; the same safeguards as the app (time limit per query, cap on requests).

**Order:**
1. Finish Part A and step 5 (the "make the data reachable" work is needed under every design).
2. **V3.0a, the MCP prototype:** the shared tools module with three tools (find_measures, find_schools, get_data), a local MCP server, connected to the owner's Claude Desktop. The owner tries it for a few days, and the conversation test set is run through it.
3. If it beats version 2 on the owner's questions: host the MCP server online, and build the version 3 app (V3.0 onwards) on the same tools.

## 14. Decisions for the owner

1. **Go ahead with the V3.0 prototype?** Recommended: yes. It's small, and version 2 stays live.
2. **Model:** let the prototype measure Sonnet against Haiku, then decide. Recommended: yes.
3. **Cost ceiling:** what's acceptable per turn and per day? The spending guard is $2 a day now. With Sonnet, that's about 40 to 100 turns a day.
4. **Section 4 dictionary work:** start it now, in parallel, since it's needed either way? Recommended: yes, starting with field-of-study codes.
5. **The conversation test set:** answer the seven conventions in `conversation_set_notes.md`, and extend the set with the six issues and their variants, as the measure for the prototype.
6. **Stage 7:** fold its items into V3.3 as tools, instead of building them into version 2. Recommended: yes.
7. **Two front doors (decided Dec 2, 2026):** build both an MCP server and the version 3 app on one shared tools module, starting with the local MCP prototype (V3.0a, section 13.1).
