# Manual testing notes (live version 2)

Owner's manual testing of the live app, from Nov 28, 2026. Issues are noted as found and compiled for fixes later. Proposed fixes fit the follow-up redesign (complete request each turn, account for every part, clear rule for asking, example bank); none is a rule for one phrasing.

## Issue 1. An offer made in a decline isn't remembered; part of a question dropped

**Conversation**
1. "What is Mount Holyoke College's admissions rate, and how does it compare to other women's colleges?"
2. "Compare to other women's colleges"
3. "Yes"

**What happened**
- Turn 1: only Mount Holyoke's rate; the comparison half was dropped silently.
- Turn 2: "IPEDS has no flag for this group. Instead, I can show the same figure for all U.S. schools."
- Turn 3: "I'm not sure what you mean: there are no options open to choose from…"

**Expected**
- Turn 1: answer both parts, or answer Mount Holyoke's rate and ask which schools count as women's colleges.
- Turn 2: an offer that stays close to the user's intent.
- Turn 3: "yes" accepts the offer from turn 2.

**Proposed fix**
1. Every offer the app makes (in a decline, a partial answer or a clarifying question) is saved as a ready-to-run request, like a button. The next turn sees the pending offers with the previous request; "yes", "do that" or "the second one" picks one, and code runs it.
2. No part of a question is dropped silently: the model lists what it couldn't place; code answers what it can and asks about the rest in the same reply.
3. A reviewed list of women's colleges as a dictionary group (IPEDS has no flag). Fallback offers for an unknown group, in this order: name the schools; a related group IPEDS has; only then the national figure.
4. Tests: this conversation plus variants ("yes" after a decline, "the second one" after an offer, an unknown group in a first question).

## Issue 2. No useful alternative when the exact data isn't in IPEDS

**Question:** "econ phd enrollment over the years"

**What happened:** "I couldn't find data matching that. Try rephrasing it, or ask what data there is on a topic. The closest matches I found: CIP Code for major field of study; Directory: Bureau of Economic Analysis (BEA) regions; Fall enrollment, summary by level."

**Expected:** "IPEDS doesn't have enrollment by major for economics, but I can show research doctorates awarded in economics each year. Would you like that?" It sometimes does this, but not consistently.

**Why (current design)**
- The "closest matches" are the top word matches from the search ("econ" matched "Economic Analysis"), not related answers.
- A good alternative appears only when a dictionary row supplies it, or when the model happens to choose a measure close enough. The model's own reasoning about alternatives goes to the log, not to the user, because user messages are written by code from the dictionary.

**Proposed fix**
1. When the model can't answer, it proposes up to two alternative requests that it can answer (for example research doctorates awarded in economics, CIP 45.06, by year). Code checks each is a real, runnable request and writes the offer from it; offers are saved as pending choices (Issue 1).
2. Dictionary rows for common gaps, written once and reviewed: enrollment by major → degrees awarded by field (and the nine fields IPEDS does collect enrollment for, in even years); earnings → College Scorecard; and so on.
3. Replace the word-match "closest matches" list with these offers, or show it only when there are no offers.
4. Tests: questions about data IPEDS lacks where a near alternative exists, each expecting the alternative as an offer.

## Issue 3. Degrees by field of study (CIP) aren't set up — FIXED Nov 30, 2026 (confirmed on the live app Dec 1)

**Status:** fixed. The four-digit CIP series are loaded for degrees (C_A) and programs (CDEP), field and award level combine, and the CIP 2020 change is handled. On the live app (database 5713b16), "how many econ phd graduates" answers correctly (1,399 research doctorates in Economics, CIP 45.06, 2023-24). Remaining work is tracked in Issue 8 (everyday subject words spanning several codes) and the NCES crosswalk still to add to docs/sources.

**Question:** "how many econ phds are awarded?"

**What happened:** "That breakdown isn't available for this figure. Instead, I can show the figure without the breakdown."

**Expected:** research doctorates awarded in economics (CIP 45.06), nationally, latest year (or by year, with a follow-up).

**Why (rechecked in the dictionary, Nov 29; corrects the Nov 28 note):** the dictionary has field-of-study rows, but only partly:
- only the **38 two-digit families** (for example 45 Social Sciences, 52 Business), plus 99 (all fields); no four-digit series (45.06 Economics) or six-digit programs (45.0601 Economics, General);
- and only as one breakdown, "Degrees by field of study", **fixed to all degree levels combined** (AWLEVEL = 12) and first majors (MAJORNUM = 1). Degree levels, in turn, are set up only for all fields (CIPCODE = 99).
So "economics" can't be found, and research doctorates can't be broken down by field: hence "That breakdown isn't available for this figure". The data itself holds every field at every level. Awards by field are one of the most-used parts of IPEDS, so this is a coverage gap, not a phrasing problem.

**Owner decision (Nov 29, 2026):** add the **four-digit CIP series** (for example 45.06 Economics, 42.28 Clinical, Counseling and Applied Psychology) under the 38 families already in the dictionary, for both C_A (degrees awarded) and CDEP (programs offered). Six-digit programs are not added for now.

Points for Claude Code to check when building:
- **What the data holds (verified Nov 29 from the IPEDS codebooks, `IPEDS201516TablesDoc.xlsx` and `IPEDS202425Tablesdoc.xlsx`, value sets for CIPCODE):**
  - **Degrees awarded (C_A) already carries all three levels:** 2015-16 (CIP 2010) has 39 two-digit, 368 four-digit and 1,485 six-digit codes; 2024-25 (CIP 2020) has 39, 405 and 1,710. For example 45.06 Economics is its own row, alongside 45.0601 to 45.0699. So no summing is needed for degrees; the four-digit rows can be used directly, as the family rows are now.
  - **Programs offered (CDEP) has only two-digit and six-digit codes** (39 and 1,429 in 2015-16; 39 and 1,710 in 2024-25). For programs, a series figure must be the sum of its six-digit programs, computed by code (the `sum_of` mechanism), never by the model.
  - **Because C_A holds totals at several levels, the code must always select exactly one level** for a figure; adding rows across levels would double or triple count.
- The series names come from the codebook's value labels; the 2010 and 2020 classifications have different lists, so `years` must be right for each series, with the 2020 change as a comparability break.
- Default for a plain field name: the series when one matches (economics = 45.06); the family when the name is a family (psychology = 42, with its series offered).
- Field and degree level must combine (step 1b below), or "economics PhDs" will still fail.

**Proposed fix**
1. Add the four-digit series (names from the codebooks' value sets) to the 38 families already there, with a level and parent for each, all searchable. (Six-digit programs: later, if needed.)
1b. Let field and degree level combine: a field-of-study breakdown for any award level, and a level breakdown for any field, instead of each being fixed to the other's total.
2. Owner conventions to decide: which level a plain field name means (series, e.g. "economics" = 45.06, by default); first majors only (MAJORNUM = 1) by default, second majors only when asked; how to name a field in "Interpreted as".
3. Comparability: the change from CIP 2010 to CIP 2020 (from the 2020-21 release) as a comparability-break row, with a crosswalk for codes that changed.
4. Fields of study for fall enrollment (the nine fields IPEDS collects in even years) follow the same pattern.
5. Tests: degrees by field for a school, a group and the nation; by field over time; a field plus award level; a field across the CIP change.

## Issue 4. Questions about the app's own answer aren't understood; "average" may have been answered with a total

**Conversation**
1. "what is the average endowement of private non profits?"
2. "is this the average or total"
3. "did you limit to private non profits?"

**What happened**
- Turn 1: a very large number that looks like the total endowment across schools, not an average.
- Turn 2: an explanation of what "Value of endowment assets at the end of the fiscal year" means.
- Turn 3: an explanation of what "private" means.

**Expected**
- Turn 1: the average endowment per private nonprofit school (stating how many schools, and whether it's the mean or the median), or a clear statement that it's a total, if that's the app's convention.
- Turns 2-3: direct answers about what the app did: "That's the total across N private nonprofit schools; the average per school is $X." / "Yes: N private nonprofit institutions, fiscal year 20XX."

**Why**
- There's no operation for "a question about the last answer", so the model files these as definitions of the words they contain.
- "Interpreted as" may not say plainly whether a group figure is a total, a mean or a pooled rate, so the user can't tell.
- For turn 1, the group figure for a dollar amount needs checking: an "average" of a dollar measure across schools should be a per-school mean (or median), not a sum. To confirm from the log which it was.

**Proposed fix**
1. A new kind of turn, "about the answer": the model recognises a question about the previous answer, and code answers it from the previous request and result (the group and its filters, the number of schools, the years, how the figure was combined, the source). Grounded, because every part comes from the stored request, not from the model.
2. "Interpreted as" always states how a group figure was combined: "Total across N schools", "Average per school (mean) across N schools", or "Pooled rate from summed counts".
3. Owner convention: what "average" means for a dollar amount across schools (mean per school, with the median offered?), and check that the app never answers "average" with a total.
4. Tests: "is this the average or total?", "which schools did you include?", "what year is this?", "how did you calculate that?", "did you include for-profits?", each after a group answer. Add "ask about the answer" to the follow-up kinds in the conversation set.

## Issue 5. A follow-up about campuses gets a flat "can't answer", with no useful alternative

**Conversation**
1. "which schools are community colleges in CT? list the names" → one school, correctly (CT State Community College).
2. "how many campuses does it have?" → the app says it can't answer.

**What's true in IPEDS**
- IPEDS has no count of campuses. A campus appears only if it reports as its own institution.
- CT State Community College was formed in 2023 by merging Connecticut's twelve community colleges (to confirm from the data). The directory records mergers: closed institutions carry the ID of the institution they merged into. Related campuses that report together are recorded in the parent/child flags.

**Expected:** "IPEDS doesn't count campuses. CT State Community College was formed in 2023 from 12 colleges that IPEDS used to list separately; I can list them, or show their figures before the merger." The follow-up should keep the school from turn 1.

**Why:** the same gap as Issue 2: no near alternative is offered when the exact figure isn't in IPEDS. And mergers and related campuses aren't set up as something users can ask about.

**Proposed fix**
1. Covered by Issue 2's fix: when the exact figure isn't collected, the model proposes runnable alternatives, and code checks them.
2. Set up the directory's merger and related-campus fields as askable facts ("which colleges merged into X?", "does X have branch campuses that report separately?"), with an outside_ipeds row for "number of campuses" saying IPEDS doesn't count them.
3. Mergers also matter for trends: a trend for CT State before 2023 should say the school didn't exist yet and offer the predecessor colleges' combined figures. Owner convention to decide.
4. Tests: this conversation; "which colleges merged into …"; a trend across a merger.

## Issue 6. SAT questions: total SAT scores and "can I get in?"

**Conversation**
1. "I have an SAT of 1450. Which schools can I get in" → "I couldn't find data matching that… The closest matches I found: ACT Composite 25th percentile score; ACT Math…; ACT English…"
2. "which schools have a median SAT score above 1500" → "That needs a kind of calculation the app can't do yet."

**What's true in IPEDS**
- IPEDS reports SAT scores **by section** (Evidence-Based Reading and Writing, and Math), at the 25th and 75th percentiles since 2015, and the 50th since fall 2022. It reports **no total (composite) SAT**. ACT has a composite.
- A total can't be built exactly from the sections: the sum of two sections' medians isn't the median of students' totals (and likewise for the 25th and 75th percentiles). So turn 2's "can't do" is right in substance, but it doesn't explain why or offer anything.
- IPEDS can't say whether someone will be admitted. It can show where a score falls against a school's admitted students.

**Expected**
- Turn 1: "IPEDS can't predict admission, and it reports SAT by section, not as a total. I can list schools where your section scores fall within their middle 50%, or show schools' ACT composite ranges." Possibly ask for the section scores.
- Turn 2: explain that IPEDS has no total SAT median; offer schools by median Math or median Reading and Writing above a level, or by ACT composite median.

**Why**
- Turn 1: advice and prediction questions have no matching measure, and no near alternative is offered (the Issue 2 gap). The "closest matches" are word matches.
- Turn 2: the model tried to add the two section medians, which needs a formula; the decline doesn't say why that wouldn't be valid anyway.

**Proposed fix**
1. A dictionary row for "total SAT score": IPEDS reports sections only; a sum of section percentiles is not the percentile of totals. Offer the section measures and the ACT composite instead.
2. Owner convention: whether the app may ever show summed section percentiles as a clearly labelled approximation, or never.
3. An outside_ipeds-style row for admission chances: IPEDS can't predict admission; offer the "where a score falls" comparison.
4. Issue 2's fix (runnable alternatives) covers the general case.
5. Tests: these two questions, "ACT 33, where do I fit?", "schools with median SAT math above 750".

## Issue 7. A trend for each school in a group is hard to get (only the first and last year appear)

**Attempts (Nov 29)**
1. "Compare Ivy League six-year bachelor graduation rates for the 2015 outcome year." then "show a longitudinal version of the previous chart" → not a trend.
2. "ivy league graduation rate from 2015-16 through 2024-25" → one combined rate for the group.
3. "do not combine schools" → a table of the 8 schools with only 2015-16 and 2024-25.
4. "ivy league graduation rate from 2015-16 through 2024-25, show every year, every school, do a longitudinal plot" → still only 2015-16 and 2024-25.

**Expected:** a line chart with 8 lines, one per Ivy League school, for every year 2015-16 to 2024-25, from attempt 2 at the latest, and certainly from attempts 3 and 4.

**This is the same failure as owner conversation 5 (C02 in the conversation set), still present after Part 6a.** It fails even when the request spells out every part, so it isn't only a follow-up problem.

**Likely cause (to confirm from the log):** for a group with several schools, "from X through Y" is being read as a comparison of the two end years (a "change between" period), not a trend, and the group defaults to a combined figure. Words like "longitudinal", "every year" and "every school" don't change either choice. The request shape may not let the model express "trend, each school separately, for a group" clearly, so it falls back.

**Proposed fix**
1. Confirm from the logged requests which operation and period kind were chosen in attempts 2 to 4.
2. Owner convention 3 from the conversation set: a member-list group of up to about 12 schools in a trend shows each school; combined only when the user says average, overall, combined or total.
3. "From X through Y" means every year in the range unless the user asks for the change between two years. Make sure the request shape can say "trend, each school, group" directly.
4. In version 3 this is a single get_data call (trend, Ivy League, each school, every year), and the model can see from the result whether it matches what was asked.
5. Tests: all four attempts above, plus "Big Ten enrollment every year since 2015", "chart the trend for each Ivy", "change in Ivy graduation rates from 2015-16 to 2024-25" (this one should give the two end years).

---

**Plan for these issues (Nov 29, 2026):** see `docs/V3_PROPOSAL.md`, Part A: first add conversation memory, the model's grounded voice and looking around on empty answers to version 2 (changes A, B and C), with the dictionary gaps (field-of-study codes, groups, mergers, SAT) in parallel; measure on the conversation test set; go to version 3 only if needed.

## Issue 8. A field with no degree level named shows no value (Dec 1, after the fields-of-study deploy)

**Question:** "how many CS graduates from Yale"

**What happened:** "The table reports awards and degrees conferred in Computer Science (CIP 11.07) for Yale University for July 1, 2023 to June 30, 2024. The table lists no value for Yale University in that category."

**Expected:** Yale's computer science awards for 2023-24 (Yale awards CS degrees every year), with the degree levels it used stated.

**Possible causes (to explain before fixing):**
1. With no degree level named, the app uses the all-levels total; the completions file may carry that total only for the all-fields row (CIP 99), not for each field.
2. Yale may report some CS under another code (for example a joint program).
3. The wording makes a blank caused by the app's own selection read like "no awards".

**Explanation (Claude Code, Dec 1):** the data is right. Yale reports computer science under CIP 11.01 (233 awards, all levels, 2023-24; 244 across family 11) and has no rows under 11.07 in any year. The approved synonyms "computer science; CS" sit on 11.07 alone, so the shortlist offered only 11.07. All-levels totals exist on field rows at every CIP level. The same risk applies to everyday words that span several series (computer science, medicine, nursing, economics, law); families aren't affected.

**Plan (Dec 1):** (1) a reviewed subjects list (proposal requested from Claude Code), e.g. computer science = 11.01 + 11.07; (2) change C in `docs/V3_PROPOSAL.md` section 2.3: when an answer comes back empty, look around the family and say where the school does report; (3) "Interpreted as" always lists the codes. Conversation C27 added to the conversation set.

## Issue 9. A slow question freezes the app; no way to stop it, and little visibility into what it's doing

**Question (live app, Dec 1):** "number of computer science bachelor's degrees in the past 10 years in all universities"

**What happened:** the app spun for several minutes and froze. There was no way to cancel, and no sign of which step was slow or whether anything had gone wrong.

**Expected**
1. A **Stop** button while a question is running, which cancels it cleanly and leaves the conversation usable.
2. **Visible, informative progress,** like Claude and Claude Code show their work: which step is running, what it found, and what isn't working. For example: "Reading your question… Matched Computer Science (CIP 11.07) and bachelor's degrees… Group: all universities (2,4xx schools)… Fetching 10 years of completions… still running after 20 s: this is a large national query…". Errors say what failed, in plain words.
3. Over time, users **learn how the app works** from what it shows: the search, how it read the question, the query, the checks. For example, a collapsible "How I got this answer" under each reply.

**Likely causes (to confirm):**
- The data query has no time limit (only model calls have one, 30 s). A national ten-year query on field rows across about 6,000 schools may be slow on the hosted Starter instance (0.5 CPU), especially without an index on the columns it filters (CIPCODE, AWLEVEL, MAJORNUM).
- The progress shown is only the short status line from Part 5e.

**Proposed fix**
1. **Speed first:** measure this query locally and on the host; add the indexes the completions queries need; set a time limit on data queries with a friendly message ("This national query is taking too long; try fewer years or a group").
2. **A Stop button** that cancels the running question (model call and query) and keeps the conversation.
3. **A progress panel** that lists each step as it happens, with what it found and how long it's taking, and says plainly what failed. It stays as a collapsible "How I got this answer" trace under each reply (search results, how the question was read, the request, the query summary, the checks), with no internal file names.
4. In version 3, the same panel shows the model's tool calls and results, as Claude Code does.
5. Tests: this question (with a time budget); cancelling mid-question; the trace shown for a normal answer and for a decline.

## Issue 10. Users can't reshape an answer: combined or each school, one year, a sum of years, or a trend

**Attempts (live app, Dec 1)**
- "number of computer science bachelor's degrees in all schools" → 44,376 (one year, all schools combined).
- The same with "in the past 10 years" → spins indefinitely (see Issue 9).
- What was wanted: a national trend, one point per year.

**The general need (owner):** the app may give a first answer the user didn't want, but it must be able to revise it on request, along two dimensions:
- **Schools:** one combined figure for the group, or broken down by school.
- **Years:** one year, a total or average over several years, or a trend with one point per year.

**Related:** Issue 7 (a group trend shows only the first and last year) is one case of this. The 44,376 is probably also low, because "computer science" maps only to CIP 11.07 (Issue 8); family 11 or the subjects list would count more.

**Proposed fix (Part A of `docs/V3_PROPOSAL.md`, section 2.1)**
1. The request states both dimensions explicitly every turn: `schools_shown` (combined or each school) and `years_shown` (one year, sum or average over the range, or one point per year). Defaults follow the conventions (a small named group in a trend shows each school; "from X through Y" or "past 10 years" means one point per year unless the user asks for a total or the change).
2. With change A, a follow-up ("break it down by school", "show each year", "add them up", "average over those years") rewrites the complete request with only that dimension changed.
3. "Interpreted as" names both, e.g. "All schools combined, one point per year, 2015-16 to 2024-25".
4. Large national trends depend on the Issue 9 stability work (indexes, time limit).
5. Tests: every combination of the two dimensions for one group, and the follow-ups that switch between them, in the conversation set.
