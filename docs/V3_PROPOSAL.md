# Proposal: from lookup tool to conversation (version 2 first, then version 3 if needed)

Drafted Nov 29, 2026, with Claude in chat · for owner review · nothing is decided or built

**Recommended order (owner, Nov 29, 2026):** first two structural changes to version 2 (section 10), measured on the conversation test set. Go on to version 3 (sections 2 to 9) only if version 2 with those changes isn't good enough. The two changes are also the first steps of version 3, so nothing is wasted either way.

---

## 1. Why now

Version 2 went live on Nov 27. Owner testing since then found six issues (`docs/reports/stage6/manual_testing_notes.md`). They share one cause: **version 2 is built as a lookup tool, and people use it as a conversation partner.**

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

Fixing each issue inside that structure would mean adding special cases one by one: the patch-by-patch growth version 2 was built to avoid. The plan already describes the alternative as version 3 (V2_PLAN.md, section 12.1). This proposal is to build it now, on top of version 2, and to make Stage 7's items tools inside it rather than more fields in version 2's form.

## 2. What version 3 is

A conversation with a capable model that **can talk freely but can only touch IPEDS through version 2's tested tools.** The model decides what to look up, in what order, and how to explain it. The code decides every number and every fact about the data.

What stays exactly as in version 2:
1. **The AI never produces a number or writes SQL.** Every figure comes from a version 2 operation.
2. **Code decides facts about the data:** which years are held, whether IPEDS collects something, which schools are in a group.
3. **Conventions live only in the dictionary.**
4. **No rules for one phrasing.**
5. **Every statement can be checked**, now enforced on the whole reply, not just a template.

## 3. How it works

### 3.1 The conversation loop

Each turn:
1. The model reads the whole conversation so far: questions, its own earlier replies, the tools it called and their results, and any offers still open.
2. It decides what to do: answer, ask, call one or more tools, or offer alternatives.
3. Each tool call goes through version 2's code, which checks it and returns a result with its source.
4. The model writes the reply around the results.
5. **A grounding check** runs on the reply before the user sees it (section 3.3). A reply that fails is corrected or replaced by a plain version written by code.
6. The page shows the tables and charts exactly as version 2 draws them, from the tool results, with the model's text around them.

### 3.2 The tools: version 2's workflow, wrapped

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

### 3.3 Grounding, enforced by code

1. **Numbers:** every number in the reply must appear in a tool result from this conversation (years, counts of schools and the user's own numbers excepted). This extends version 2's summary check to the whole reply.
2. **Claims about IPEDS:** a statement that IPEDS does or doesn't collect something must come from what_exists or explain. The model can't decide that on its own.
3. **Three kinds of statement, visibly distinct:** IPEDS data (from get_data), IPEDS documentation (from explain and what_exists), and general context (the model's own knowledge, labelled as such, never containing a number).
4. **No causal claims from IPEDS data:** the model describes; it doesn't explain why rates differ unless a source says so.
5. **Every figure carries its source,** shown under the table as now.

### 3.4 Conversation memory

The model sees the full conversation, including its own tool calls and results. So:
- **Offers are remembered:** "yes" or "the second one" refers back to what it said.
- **It can answer about its own answers:** about_answer reads the stored result.
- **Follow-ups need no merge rules:** the model writes a new complete request, informed by everything before. Version 2's merge steps (no_measure, plus_schools, replace-or-add, kept-schools) go away.
- Long conversations are trimmed to the most recent turns plus a summary of earlier ones, within a set size.

### 3.5 The model

Version 3 needs a model that's good at conversation and at choosing tools. That's likely **Sonnet**, with Haiku kept for simple single lookups if the measurements support it. The choice is made from the conversation test set, not by assumption (section 6).

## 4. What it achieves

### 4.1 The six issues, fixed by the structure rather than case by case

| Issue | How version 3 handles it |
| --- | --- |
| 1. A forgotten offer; half a question dropped | The model sees its own offer; it answers Mount Holyoke's rate and asks which schools count as women's colleges, in one reply |
| 2. No alternative for econ PhD enrollment | what_exists says enrollment by major isn't collected; the model offers research doctorates in economics and runs it on "yes" |
| 3. Degrees by field of study | A dictionary gap: the field-of-study codes must be set up either way (section 7); then find_measures and get_data handle it |
| 4. "Is this a total?" | about_answer: "That's the total across 1,6xx private nonprofit schools; the average per school is $X" |
| 5. How many campuses | what_exists: IPEDS doesn't count campuses; the model offers the colleges that merged into CT State |
| 6. SAT 1450, "can I get in?" | The model explains that IPEDS can't predict admission and has no total SAT, and offers where the user's section scores fall at each school |

### 4.2 New things users can do

1. **Explore without knowing the terms:** "I'm interested in how well colleges serve first-generation students." The model asks what they mean, explains what IPEDS can and can't show, and proposes measures.
2. **Multi-part and multi-step questions:** "Compare Smith's graduation rate and net price with other women's colleges, then show which improved most since 2015": several tool calls, shown as a short plan first when it's long.
3. **Ask about any answer:** what was included, how it was calculated, why a school is missing, what a footnote means.
4. **Get the nearest answer, not a dead end:** when the exact figure isn't in IPEDS, the closest figure IPEDS has, with what's different about it.
5. **Have results explained:** what a measure does and doesn't capture, comparability breaks, provisional data, all from documentation.
6. **Plan research:** which IPEDS measures fit a research question, their limits, and which years are comparable (items 46 and 47 of the plan, now natural).

## 5. What stays, what changes, what goes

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

## 6. Risks and safeguards

| Risk | Safeguard |
| --- | --- |
| Fluent but wrong answers | The grounding check on every reply; numbers only from tools; IPEDS coverage claims only from knowledge tools |
| Descriptive results read as causal | An instruction, plus review in testing; general context labelled |
| Harder testing | The conversation set becomes the main measure, graded on the full exchange: right tools, right figures, right statements, and the page. The existing question set and code tests stay |
| Cost per question rises | Sonnet costs roughly 10 to 20 times Haiku per call, and a turn may call several tools. Estimate: about 2 to 6 cents a turn, to be measured. The spending guard caps the day; prompt caching cuts repeated context |
| Slower turns | Several tool calls per turn: probably 5 to 15 seconds. The status line shows progress; limits to be set from measurements |
| The model wanders | Tools are the only way to data; a cap on tool calls per turn; the loop ends with an answer or a question |

Costs and times above are estimates. The prototype (section 8) measures them before anything is decided.

## 7. Work needed either way

These gaps exist whatever the architecture, and the six issues showed them:
1. **Field-of-study codes (CIP)** for degrees and enrollment by field, with the 2010-to-2020 code change.
2. **Women's colleges and similar groups** IPEDS doesn't flag: reviewed lists, then confirmed web lists in Stage 7.
3. **Mergers and related campuses** as askable facts, and their effect on trends.
4. **SAT:** the "no total score" row, and admission chances.
5. **How group figures are combined,** stated every time (total, mean per school, pooled rate), and what "average" means for dollar amounts.

## 8. How to build it, in stages

Version 2 stays live throughout. Each stage ends with a measurement against version 2, and the owner decides whether to continue.

| Stage | What | Gate |
| --- | --- | --- |
| **V3.0 Prototype** (small) | The loop; four tools wrapped (find_measures, find_schools, get_data, explain); the number check; run locally on the conversation test set, on Sonnet and Haiku | Clearly better than version 2 on conversations, at an acceptable cost and speed. If not, stop and fix version 2 within its design instead |
| **V3.1 Grounding and memory** | All five grounding rules; offers and about_answer; the page integration (tables and charts from tool results, text around them) | Grounding check passes on every turn of the conversation set; no number without a source |
| **V3.2 Knowledge tools** | what_exists and years_held; the section 7 dictionary work (CIP, groups, mergers, SAT, how figures are combined) | The six issues and their variants pass |
| **V3.3 Stage 7 as tools** | web_search with confirmed lists; calculate; comparing and suggesting measures | The Stage 7 questions pass |
| **V3.4 Switch** | Hosting the new version; the switch test (conversation set, success test, real users' questions, speed and cost on the host, owner test) | Switch the live link; version 2's code remains as the way back |

The prototype is the decision point. It costs a fraction of a stage and answers the real question: does a conversational model with version 2's tools handle your conversations well enough to justify the change?

## 9. Decisions for the owner

1. **Go ahead with the V3.0 prototype?** Recommended: yes. It's small, and version 2 stays live.
2. **Model:** let the prototype measure Sonnet against Haiku, then decide. Recommended: yes.
3. **Cost ceiling:** what's acceptable per turn and per day? The spending guard is $2 a day now. With Sonnet, that's about 40 to 100 turns a day.
4. **Section 7 dictionary work:** start it now, in parallel, since it's needed either way? Recommended: yes, starting with field-of-study codes.
5. **The conversation test set:** answer the seven conventions in `conversation_set_notes.md`, and extend the set with the six issues and their variants, as the measure for the prototype.
6. **Stage 7:** fold its items into V3.3 as tools, instead of building them into version 2. Recommended: yes.

---

## 10. The first step: conversation memory in version 2

Two changes to version 2 that address most of the seven issues at a fraction of version 3's cost and risk. Both are general (they apply to every question) and both **remove** special cases rather than adding them, so they are not patch-by-patch growth.

### 10.1 Change A: remember the conversation, and write the complete request each turn

- **What the model sees:** the recent turns of the conversation: the user's questions, what the app answered, the offers it made, and the request behind each answer (trimmed to a set size, older turns summarised).
- **What it returns:** the complete new request, not only the changes. Code validates it as now.
- **What it replaces:** the follow-up merge steps (no_measure, plus_schools, replace-or-add, kept-schools and similar).
- **Offers become choices:** every offer the app makes (in a decline, a partial answer or a clarifying question) is saved as a ready-to-run request, so "yes", "do that" or "the second one" picks it.

### 10.2 Change B: let the model's understanding reach the user, under the number check

- Version 2 already lets the model write text for the summary, with code rejecting any number not in the table. Extend this to short replies when there's nothing to look up: answers about the previous answer ("That's the total across N schools…"), why something isn't available, and offers of the nearest alternative.
- Grounding stays: numbers only from results; claims that IPEDS does or doesn't collect something only from the dictionary (outside_ipeds, concepts, glossary); general context labelled.
- Alternatives are offered as runnable requests that code has checked, never as free text.

### 10.3 What it fixes, and what it doesn't

| Issue (manual_testing_notes.md) | With A and B |
| --- | --- |
| 1. Offer forgotten; half a question dropped | Fixed: the offer is visible and saved; the model answers what it can and asks about the rest |
| 2. No alternative (econ PhD enrollment) | Fixed: the model offers economics doctorates as a checked, runnable request |
| 3. Degrees by field of study | Not fixed by A or B: needs the field-of-study codes (section 7) |
| 4. "Is this a total?" | Fixed: the model sees what was done and says so |
| 5. How many campuses | Mostly fixed: an honest answer and an offer; mergers need dictionary work (section 7) |
| 6. SAT 1450 | Mostly fixed: explanation and offer; needs the "no total SAT" dictionary row (section 7) |
| 7. Group trend shows only two years | To check: may also need the request form to express "trend, each school, every year" clearly |

Not in scope: multi-step analyses, research planning and web search, which stay version 3 territory.

### 10.4 Trade-offs

- **Cost and speed:** longer calls because of the conversation history; a modest increase, softened by prompt caching. Still far cheaper than version 3 on Sonnet.
- **Haiku's ability:** whether Haiku uses a whole conversation well is the main unknown. The conversation test set measures it; if it falls short, Sonnet for follow-up turns only is the fallback.
- **The prompt limit:** the conversation history isn't part of the 2,500-word instruction limit, but the instructions for A and B must fit within it. Removing the merge-related lines should make room.

### 10.5 Steps

1. **Conversation test set:** answer the seven conventions in `docs/reports/stage6/conversation_set_notes.md`; add the seven issues and their variants; rewrite each turn as before, message and after, with a follow-up kind; hold back a third for testing. Baseline run on version 2 as it is.
2. **Section 7 dictionary work,** in parallel: field-of-study codes first, then groups, mergers, SAT, and how group figures are combined.
3. **Propose, then build A and B** as one change order (reply-format check, line counts, which merge steps are removed).
4. **Measure:** the conversation set (Haiku, and Sonnet for comparison), the full question set, cost and speed.
5. **Decide:** if conversations are handled well, carry on with version 2 (Stage 7 items next). If not, go to the version 3 prototype (section 8), with A and B already built.

### 10.6 Decisions for the owner (replacing section 9's first two for now)

1. Build A and B first, before any version 3 work? Recommended: yes.
2. Answer the seven conventions so the conversation set can be finished.
3. Start the field-of-study codes in parallel? Recommended: yes.
