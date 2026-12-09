# Version 3 proposal: a Claude conversation with IPEDS data

> **Backup, superseded on Dec 7, 2026** by `docs/V3_PROPOSAL.md`. Kept for reference only; do not build from this version.

Drafted Nov 29, 2026, with Claude in chat; revised Dec 4; **split from the version 2 improvement plan Dec 6, 2026** · for owner review

Version 2 is live and its improvements are in `V2_IMPROVEMENT_PLAN.md` (in version 2's `docs` folder). This document is the plan for version 3, to be built in its own folder and repository (`ipeds-research-companion-v3`).

**Note (Dec 6, 2026):** the architecture below is to be revised after the Dec 6 discussion (raw store, catalog, concept map, semantic layer, tools, agent, two front doors); the content of this proposal is the next topic.

---

*Revised Dec 4, 2026, at the owner's request.* This combines the earlier version 3 design (a model that talks freely but touches IPEDS only through version 2's tested operations) with an open **query and analysis path**, so that new kinds of questions (shares of schools, correlations, regressions, vague exploratory questions) no longer each need a new operation. The earlier Part B is archived in `docs/archive/V3_PROPOSAL_2026-12-04.md`.

**Why the change.** Version 2 answers by choosing from a fixed menu of operations. Every new kind of question ("what percentage of schools…", "is there a relationship between…", "controlling for size") needs a new operation or rule, so the patching is built into the design. The earlier Part B fixed the conversation but kept the menu, so the patching would have continued behind a better conversation. The owner's goal: "a Claude chat, but using data from IPEDS".

## 1. What version 3 is

A conversation with Claude that answers IPEDS questions on **two paths**:

1. **The tested path (preferred):** version 2's operations as tools, for standard questions: lookups, trends, rankings, lists, breakdowns, group figures, counts and school-against-group comparisons, everything the evaluation sets cover. Figures are computed by tested code that applies the dictionary's conventions.
2. **The analysis path (for everything the menu can't do):** read-only SQL on a clean data layer, and a sandboxed Python environment, for shares, correlations, regressions, custom groupings and multi-step analysis. The model writes the query and the code; the conventions are provided as views and functions, so the correct path is the easy one.

**Principles:**
1. **Every number comes from executed code:** a tested operation, or a query or analysis the user can see. Never from the model's memory or from arithmetic in its prose. (This replaces version 2's "the AI never writes SQL".)
2. **Tested path first:** when a tested operation can answer, the model must use it. The analysis path is for what the menu can't do.
3. **Every answer says which path produced it.** Analysis-path answers are labelled "custom analysis" and show the query and code in "How I got this answer".
4. **Code decides facts about the data:** which years are held, whether IPEDS collects something, which schools are in a group, which schools answer a survey item. Tools return these facts; the model doesn't decide them.
5. **Conventions live in the dictionary and the data layer** (views and functions), not in the model's instructions. No rules for one phrasing.
6. **Every statement can be checked** (section 2.5).

| | Tested path only (earlier design) | Query only | **Both (this design)** |
| --- | --- | --- | --- |
| Conversation (memory, follow-ups, explaining answers) | Yes | Yes | Yes |
| A new kind of question | Needs a new operation | A new query | A new query |
| Standard questions | Tested, reliable | Model-written each time, so less reliable | Tested, reliable |
| How it fails | Declines | Plausible but wrong query | Declines rarely; analysis answers can be wrong, so they are labelled and shown |

## 2. How it works

### 2.1 The conversation loop

Each turn:
1. The model reads the conversation so far: questions, its replies, the tools it called and their results, and any open offers.
2. It decides what to do: answer, ask, call tools, or offer alternatives. For data, it tries the **tested path first**; it uses the analysis path only when no tested operation fits.
3. Each tool call goes through code, which checks it and returns a result with its source.
4. The model writes the reply around the results.
5. **The grounding check** (section 2.5) runs on the reply before the user sees it. A reply that fails is corrected or replaced by a plain version written by code.
6. The page shows tables and charts from the tool results, with the model's text around them, and "How I got this answer" lists the path, the tools called and, for analysis, the query and code.

### 2.2 Tested-path tools (version 2's workflow, wrapped)

| Tool | What it does | From version 2 |
| --- | --- | --- |
| **find_measures** | Searches the dictionary (with code labels) for measures that fit a description; returns tags, titles, years held, codes, notes | The shortlist search, improved in step 5 |
| **find_schools** | Finds schools, nicknames, main campuses and groups; returns IDs, official names, group definitions and sizes | The school directory, groups, the main-campus rule |
| **get_data** | Runs one structured request (look up, compare, trend, rank, list, breakdown, group figure, split, count, share of reporting schools, school against group), with schools shown and years shown | The request, resolve, fetch and show steps |
| **years_held** | Which years a measure is held, and the latest | Part 6.0 and the year rules |
| **explain** | A concept, glossary entry, measure definition or code label, labelled with its source | Part 5f, `value_labels` |
| **what_exists** | What IPEDS has on a topic, what it doesn't collect (`outside_ipeds`), and where to look instead | The "what data exists" step |
| **about_answer** | What an earlier result contains: group, filters, number of schools, years, how it was combined, source | Version 2's memory of results (change A) |

### 2.3 Analysis-path tools (new)

| Tool | What it does | Safeguards |
| --- | --- | --- |
| **describe_data** | The clean data layer's views: columns in plain words, universe, years, codes, and which convention functions apply | Generated from the dictionary |
| **run_query** | Read-only SQL on the clean data layer; returns the rows and the SQL | Read-only connection; time limit (as version 2, 20 s); row cap; only the clean layer's views |
| **analyze** | Python in a sandbox (pandas, numpy, statsmodels, charts) on query results: shares, correlations, regressions, distributions | No network, no files beyond the session; time and memory limits; code and output returned |
| **examples** | Verified example queries from the evaluation sets, matched to the question | Each example's answer checked against a known figure |

### 2.4 The clean data layer (built on version 2's step 5)

The analysis path's accuracy depends mostly on how the data is presented, not on the model's SQL skill: most errors on realistic databases are knowledge errors (the wrong column, population or code), not syntax. So IPEDS's quirks are resolved once, in views and functions, instead of being left to the model:
- **Long format:** one row per school and year (and category where relevant), with plain column names; the year is a column, not part of a variable name; earlier-year copies resolved.
- **Public and private variants merged:** one column where IPEDS has a public and a private version with the same title (e.g. net price `NPIS…`/`NPT…`), with the form noted.
- **Codes labelled:** coded answers carry their IPEDS label (`value_labels`) and everyday words.
- **Category sets as columns:** income band, race/ethnicity, gender, cohort (step 5.3).
- **Universe flags:** reports admissions criteria, Title IV status, main campus, degree-granting, and so on, so a share uses the right base.
- **Convention functions:** latest year held; a rate pooled from counts; mean per school; weighted net price (same-population weights); share of reporting schools; main campus; group members.
- Built in stages, starting with the most-asked areas (admissions, enrollment, completions, graduation rates, net price and cost, finance core, staff).

### 2.5 Grounding and checks, enforced by code

1. **Numbers:** every number in the reply must appear in a tool result from this conversation (tested or analysis), years, counts of schools and the user's own numbers excepted.
2. **Claims about IPEDS:** a statement that IPEDS does or doesn't collect something must come from what_exists or explain.
3. **Path and code shown:** analysis answers are labelled "custom analysis", with the query and code available in "How I got this answer".
4. **Automatic checks on analysis queries:** the universe and, for shares, the denominator are stated; years are not mixed within a figure; rates are pooled from counts, never averaged (an average over a rate column is flagged); small groups carry the small-cohort warning; regressions report n and fit, and use association language.
5. **No causal claims** from IPEDS data; correlation and regression results are described as associations.
6. **Every figure carries its source.**

### 2.6 Conversation memory

The model sees the full conversation, including its tool calls and results. So offers are remembered, it can answer about its own answers (about_answer), follow-ups need no merge rules, and long conversations are trimmed to the recent turns plus a summary.

### 2.7 The model

The loop and the analysis path need a capable model: **Sonnet** likely, **Opus** for complex analysis if measurements support it, and possibly Haiku for simple tested-path lookups. Chosen from measurements on the evaluation sets, not by assumption.

## 3. What it achieves

### 3.1 The issues, fixed by the structure

| Issue | How version 3 handles it |
| --- | --- |
| Forgotten offers; half a question dropped; "is this a total?" | Memory and about_answer (version 2's changes A and B, now natural) |
| No alternative offered (econ PhD enrollment) | what_exists, then the nearest measure offered and run on "yes" |
| "No data for 2025" when no year was asked | years_held returns the latest year; the model uses it and says so |
| "What percentage of schools are test optional?" | get_data's share of reporting schools, or a query using the universe flag, with the base stated |
| Correlations, regressions, "controlling for size" | The analysis path, labelled, with query and code shown |
| Vague, exploratory questions | The model asks what is meant, explains what IPEDS can show, and proposes measures |

### 3.2 New things users can do

1. **Explore without knowing the terms**, and have measures suggested for a goal.
2. **Multi-step questions**, with a short plan shown first when long.
3. **Ask about any answer:** what was included, how it was calculated, why a school is missing.
4. **Get the nearest answer, not a dead end.**
5. **Analyse:** shares, distributions, correlations, regressions and custom groupings, with the method shown.
6. **Plan research:** which measures fit a question, their limits, and which years are comparable.

### 3.3 Where the accuracy comes from

- **Tested path:** as version 2, measured by the existing evaluation sets.
- **Analysis path:** the clean data layer, the convention functions, verified examples, the automatic checks and visible code; measured by a new **analysis set** (shares, correlations, regressions, custom groups) with answers computed independently and checked by the owner.
- The realistic ceiling for the analysis path is a capable analyst who is usually right and shows the work, not a vetted report. Answers are labelled accordingly.

## 4. What stays, what changes, what goes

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
- **new menu operations:** after version 2's improvements and step 5, new kinds of questions go to the analysis path instead of new operations.

## 5. Risks and safeguards

| Risk | Safeguard |
| --- | --- |
| A plausible but wrong analysis query (wrong denominator, mixed years, averaged rates) | The clean data layer and convention functions; verified examples; automatic checks (section 2.5); query and code shown; labelled "custom analysis"; the analysis set run regularly |
| The model uses the analysis path when a tested operation fits | Instruction plus a check: questions the tested path covers are flagged if answered by a query; measured on the evaluation sets |
| Fluent but wrong text | The grounding check on every reply; numbers only from tools; coverage claims only from knowledge tools |
| Associations read as causes | Association language required; general context labelled; review in testing |
| Unsafe queries or code | Read-only database; views only; time and row limits; Python sandbox with no network |
| Cost per question rises | Sonnet costs roughly 10 to 20 times Haiku per call, and analysis turns call several tools: perhaps a few cents a turn, to be measured. The spending guard caps the day; prompt caching cuts repeated context |
| Slower turns | Probably 5 to 20 seconds for analysis; the progress steps and Stop button (from version 2) show and control it |
| Harder testing | The conversation set, the question set and the new analysis set, graded on the full exchange |

Costs and times are estimates; the prototype measures them first.

## 6. How to build it, in stages

Version 2 stays live throughout. Each stage ends with a measurement, and the owner decides whether to continue.

| Stage | What | Gate |
| --- | --- | --- |
| **V3.0a MCP prototype** (small) | The shared tools module: find_measures, find_schools, get_data (tested path), plus describe_data and run_query on a first slice of the clean data layer (admissions, enrollment, graduation rates, net price); a local MCP server connected to the owner's Claude Desktop. The owner tries it, including correlation and vague questions; the conversation set and a first analysis set are run through it | Tested-path questions at least as good as version 2; analysis answers mostly right, with errors visible in the shown query; the owner's judgment |
| **V3.0 App prototype** | The conversation loop with the Claude Agent SDK; the analyze sandbox; the grounding check and the analysis checks; locally, on Sonnet (and Opus for analysis) | Clearly better than version 2 on conversations; analysis set accuracy acceptable; cost and speed acceptable |
| **V3.1 Clean data layer, full** | All most-asked areas as views; convention functions complete; verified examples from the evaluation sets | Analysis set passes at the agreed level; no tested-path regression |
| **V3.2 Knowledge and page** | what_exists, years_held, about_answer; tables and charts from tool results; "How I got this answer" with path, query and code | The issues in section 3.1 and their variants pass |
| **V3.3 Stage 7 as tools** | web_search with confirmed lists; comparing and suggesting measures | The Stage 7 questions pass |
| **V3.4 Switch** | Hosting; the switch test (all evaluation sets, real users' questions, speed and cost on the host, owner test) | Switch the live link; version 2's code remains as the way back |

### 6.1 Two front doors on one set of tools (owner decision, Dec 2, 2026)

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

Every fix to the tools or the data layer improves both, and one set of evaluations tests both. Definitions and calculations live in the tools and the data layer, never in Claude's memory or prose arithmetic; vocabulary can be left to Claude (step 5 was re-scoped on this rule, `V2_IMPROVEMENT_PLAN.md` section 4).

| | MCP server | Version 3 app |
| --- | --- | --- |
| The tools and data layer | Shared | Shared |
| Conversation loop, memory, offers | Claude's app | Built with the Claude Agent SDK |
| Page: chat, tables, charts, Stop, feedback | Claude's app | Built; much reused from version 2 |
| **Grounding check on every reply** | **Not possible:** the reply is written inside Claude's app. Tools guarantee what they return, and tool descriptions instruct Claude to state only returned figures and to show queries, but a stray number can't be blocked | Built (section 2.5) |
| Cost guard, question log, tester link | Not needed: users use their own Claude | Built; reused from version 2 |
| Who it suits | The owner and expert users (IR staff) who can judge answers and read a query; needs a Claude plan with custom connectors (check current plans) | The public, where the checks matter |
| Rough effort | Days for the prototype | Weeks |

**Hosting the MCP server:** locally first, on the owner's PC beside the database, connected to Claude Desktop or Claude Code (the official MCP package for Python, installed in `.venv` with her approval). Online later, on Render, inside the existing service (a Render disk attaches to one service only) or as its own service with its own disk; users add its address as a custom connector. Read-only public data, so no logins; the same safeguards as the app.

## 7. Decisions for the owner

1. **The combined design** (tested path preferred, analysis path for the rest): decided Dec 4, 2026.
2. **Two front doors** (MCP server and app on shared tools): decided Dec 2, 2026.
3. **Pause new menu operations** in version 2 after the work in flight (Outcome Measures, the year and share fixes, and step 5.5 as shared tool logic): **decided, Dec 4, 2026.**
4. **Go ahead with V3.0a**, the MCP prototype with the query tool on a first slice of the clean data layer: recommended, after the step 5.3 deploy. How the clean data layer is built (views over the raw tables, generated from the dictionary) is to be revisited with a worked example before V3.0a starts.
5. **The analysis set:** about 30 questions (shares, correlations, regressions, custom groups) with answers computed independently and reviewed by the owner, as the measure for the analysis path.
6. **Model and cost ceiling:** let the prototypes measure Sonnet and Opus; then set the cost per turn and per day (the guard is $2 a day now).
7. **Stage 7:** fold its items into V3.3 as tools. Recommended: yes.
