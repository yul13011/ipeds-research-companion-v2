# Part A, step 3: proposal for changes A, B and C, the Stop button and progress panel, and the subjects list

Date: 2026-12-01. **Proposal only: nothing is built.** Waiting for the owner's review and decisions (section 9).

## 0. Baseline: the "before"

Both runs used the current app (commit `2c6aa02`, dataset revision `d6283ea1…`) on Haiku, with 4 workers and one trial call first.

| Set | Run | Turns passed | Conversations passed | Median turn | Cost per turn |
| --- | --- | --- | --- | --- | --- |
| 31 conversations (step 2) | `haiku` | 46 / 83 (55%) | 14 / 31 | 9.9 s | $0.0013 |
| … of which held back | | 18 / 27 | 6 / 10 | | |
| **New rows** (finance 38, coverage 35, manual 11) | `haiku_new` | **30 / 84 (36%)** | **22 / 66** | 9.5 s | $0.0017 |
| … finance | | 10 / 38 | 7 / 31 | | |
| … coverage | | 16 / 35 | 15 / 30 | | |
| … manual testing | | 4 / 11 | 0 / 5 | | |
| Question set (last run) | `haiku_reading` | 152 / 159 right or acceptable; `is_correct` 145 / 159 | | 6.2 s | $0.0011 |

The scorecards are in `docs/reports/conversations/scorecard_haiku_new.csv` and `scorecard_haiku.csv`. Section 6 says what fixes each failing turn.

**Two findings from the new rows, outside A, B and C:**
- **f24: a likely bug in the years-held check.** The app says Stanford's endowment net investment return (F_F2.F2H03B) is held "for Fiscal year 2024 only". But `measure_years` has values for FY2020 to FY2024. To investigate in part P1 below.
- **Grader strictness:** about 8 finance turns fail only because the app names the same item on both forms (for example F1H02 for public schools, F2H02 for private ones). That is the app's normal handling of a measure by kind of school. Recommendation 9.9: accept a form pair as one measure.

---

## 1. Change A: remembering the conversation

### What the model receives each turn

| Part | Content | Size (tokens) |
| --- | --- | --- |
| Instructions | As now, minus the follow-up merge rules, plus the rules below | about 1,700 words, cached as now |
| Shortlist | As now, plus the items named in the turns shown | as now |
| **CONVERSATION** (new) | For each of the last 5 turns, oldest first: the user's words; the complete request (wire form, tags); a short form of the answer (kind, plus "Interpreted as" cut to 200 characters, with no figures); and the offers made (label and number) | about 250 per turn, about 1,250 for 5 |
| Older turns | One line each: the question and "answered / declined / asked" | about 15 per turn |
| Question | As now | |

- **Cost:** about 1,300 more uncached input tokens and about 120 more output tokens (a complete request instead of an edit). At Haiku's price that is about **+$0.0002 per turn**, so $0.0013 becomes about $0.0015, about +15%.
- **Speed:** about +0.5 to 1 s per turn, from the longer output.
- Why no figures in the short form: the model never needs a number from the data, and leaving figures out keeps it from repeating one.

### The model writes the complete request every turn

- **Kind values:** `request`, `options`, `choose` (picks an offer), `decline`, `several`, `search`, plus `answer_about` (Change B). `edit` and `about_decline` go.
- **Two new fields** in the request:

| Field | Values | Meaning |
| --- | --- | --- |
| `schools_shown` | `each`, `combined`, "" | Each school in the group or list, or one figure for the whole group. "" means the code default: convention 3, below. |
| `years_shown` | `one`, `each`, `sum`, `average`, `change`, "" | One year; one point per year; the total over the range; the yearly mean over the range; or the first and last year with the change between them. "" means `one`, or `each` for a range. |

- **Example:** "add those years up", after "Ivy League bachelor's degrees combined, each of the last 5 years". The model rewrites the whole request with only `years_shown` changed from `each` to `sum`:

```
{"operation": "group", "measures": [{"id": "M3", "row": []}], "groups": ["G1"], "schools": [], "plus_schools": [],
 "year": {"span": "the last N years", "last": 5, ...}, "schools_shown": "combined", "years_shown": "sum", ...}
```

- **What the two fields replace:**

| Today | After |
| --- | --- |
| `year.change` (true for "the change between two years") | `years_shown: change` |
| The operation doing double duty: `group` meant combined, `schools`/`rank` with a group meant each school | The operation says what to do; `schools_shown` says combined or each |
| No way to ask for a sum or average over years (C29, C30, C31 fail) | `years_shown: sum` and `average`. Code adds the yearly figures, or averages them, with missing years named and never counted as zero |
| A group trend falls back to the first and last year (Issue 7, C02) | `years_shown: each` always gives every year |

- **Follow-up merge code removed:**

| Code | Where | Lines |
| --- | --- | --- |
| `apply_edit` (add, remove, replace, back) | `path/request.py` | 25 |
| The edit branches, including "an edit while options are open" | `path/resolve.py`, `resolve` | about 20 |
| `no_measure` (a trend naming no figure takes the previous one) | `path/resolve.py` | 26 |
| `about_decline` (why not, where, instead) | `path/resolve.py` | 19, replaced by Change B |
| The SCHOOLS NAMED EARLIER section, and the edit, back and "the example set" instruction lines | `path/interpret.py` | about 10 code, about 25 instruction lines |

  About 100 lines go and about 60 are added (the conversation section, the two fields, sums and averages over years). The question path ends about 40 lines shorter. Code still checks every tag against the shortlist, as now.
- **Instruction prompt:** today about 1,713 words. About 300 go and about 350 come in, giving about 1,760, within the 2,500 limit.
- **Reply-format check:** the schema gains two enum fields and one short text field. Before the first run: check the size with `scripts/reply_format_size.py`, then make one trial call.

### Offers saved as runnable requests

- **What counts as an offer:** every offer the app makes — a button under an answer, a decline's "instead", a clarifying question's options, Change C's look-around. Each is stored in `state["offers"]` as a complete, already-checked request with its label.
- **Choosing one:** the model sees them numbered under CONVERSATION. "Yes", "do that" or "the second one" returns `choose` with the number, and code runs exactly that stored request, with no new reading.
- **No offer open:** "yes" gets "what would you like me to do?", as now for C06.3 and C16.2.

### How the seven conversation conventions are applied

| # | Convention | Where it lives after A |
| --- | --- | --- |
| 1 | "PhD-granting" = highest degree includes a research doctorate | A `school_groups.csv` row (step 5); A doesn't change it |
| 2 | A group "average" rate is pooled from summed counts | `rates.csv` as now; "Interpreted as" says "pooled" |
| 3 | A small named group in a trend shows each school | Code default when `schools_shown` is "": `each` when the group has 12 schools or fewer and the years are a range. The 12 comes from a new `terms.csv` setting row. The instructions say "combined only if the user says combined, total, overall or average." |
| 4 | A follow-up keeps the earlier scope ("2-year colleges in New York" stays public) | The model copies the scope from the previous complete request; one instruction example |
| 5 | "Expenditures per FTE": ask, offering both | A `terms.csv` term with `always_ask` (step 5); the options become stored offers |
| 6 | No place given: national, latest year, stated | Code, as now |
| 7 | "All public 2-year colleges" after Colorado widens to national | The model writes the new scope in the complete request; one instruction example |

## 2. Change B: the model's explanations reach the user

| | Design |
| --- | --- |
| **What** | A short reply field `say` (at most two sentences, about 50 tokens) in the same model call, used for: answers about the previous answer ("That's the total across 79 private nonprofit schools…"); why something isn't available; and the wording of offers. |
| **Where on the page** | Directly under the answer's heading, above "Interpreted as". For an `answer_about` turn it is the reply itself. For a decline, it comes before the decline message, with the offers as buttons. |
| **Number check** | Every number in `say` must appear in the previous result's table or notes (or in Change C's figures). This reuses `summary.numbers_check`. A claim that IPEDS does or doesn't collect something must come from a shortlist outside-IPEDS row, concept or glossary row. The model gives the tag; code checks it was on the shortlist. |
| **When a check fails** | The text is dropped and logged (`say_dropped`, with the number or tag that failed). The page shows the code-written message instead: the decline message, "Interpreted as", or for `answer_about` a code summary of the previous request (its group and N schools, years, how combined). The user never sees an unchecked number. |
| **Not changed** | The written summary of a table (Part 5e) stays as it is. |

**Cost:** about +50 output tokens on the turns that use it: under $0.00003.

## 3. Change C: looking around when an answer comes back empty

| | Design |
| --- | --- |
| **When** | Automatically, when a figure comes back empty on a category row for a school (or for every school in a group). Also when the user pushes back on an empty answer ("it's not possible Yale has no CS graduates"), read by the model as `answer_about`. |
| **Relations** (all from the dictionary, none from the user's words) | 1. **CIP family:** the other series in the same family (`category_codes.csv` `parent`) and the family total. 2. **Award levels:** the all-degrees total (AWLEVEL 12) and the other levels, for the same field. 3. **Other years:** the latest year with a value, for the same measure and row. Related measures: only the detail or summary pair already in `detail_links` (for example DRVC.BASDEG and C_A.CTOTALT). |
| **Extra queries** | At most 3: one `IN (…)` query per relation, for the same schools. All run under the 20 s time limit. |
| **Shown as** | A message, never a silent swap. For example: "Yale reports no awards under Computer Science (CIP 11.07). It reports 233 under Computer and Information Sciences, General (11.01) and 244 across the family (11)." Then one offer button per non-empty relation, best first (at most 3): "Show 11.01", "Show the family total". The figures come from the look-around query and carry the same number check. |
| **When nothing is found** | The message says the school has no figures anywhere in the family for that year, and makes no offer. |
| **Cost** | No model call. A few tens of milliseconds locally. |

## 4. The Stop button and the "How I got this answer" panel

What Streamlit 1.66 allows:

| Need | Feasible? | How |
| --- | --- | --- |
| Show steps as they happen | Yes | Run the question in a worker thread. The script loops every 0.25 s, drawing an `st.status` panel from a queue the worker fills ("Reading your question…", "Matched…", "Fetching 10 years…", with timings). The worker never calls Streamlit itself. |
| A Stop button while it runs | Yes | A button in the panel sets a cancel event in the session. A click makes Streamlit rerun the script; the loop sees the event and shows "Stopped". |
| Stop a running SQLite query | Yes | The time-limit progress handler (step 1) also checks the cancel event, so the query stops within a few milliseconds. `sqlite3.Connection.interrupt()` from the main thread is the fallback. |
| Stop a model call in flight | **Not cleanly** | The SDK call can't be aborted from another thread. The worker finishes the call (paid, about $0.001), throws the result away and logs `stopped`. Model calls already time out at 30 s. |
| Keep the conversation usable | Yes | A stopped turn changes nothing in the conversation state, and is logged as `stopped`. |
| "How I got this answer" | Yes | When the answer comes, the panel collapses into an expander under it, kept in the transcript. It shows: what the search found (labels, no file names), how the question was read (the request in plain words, with the two dimensions), the query (table and years, in plain words), and the checks (years held, look-around, number check). A decline shows the same trace. |

**Simplest design:** the worker thread plus the polling loop, with Stop setting the event. No new package.

**Risk:** worker threads in Streamlit can leave a run behind if the browser closes. The worker ends on its own, at the 20 s query limit or the 30 s model limit.

**Size:** about 80 lines in `page/ui.py`, plus a `progress` hook already passed through `answer.ask`.

## 5. The subjects list

- **File:** `dictionary/subjects.csv`.

| Column | Meaning |
| --- | --- |
| `subject` | The everyday name ("computer science") |
| `words` | Synonyms the search matches ("CS; comp sci") |
| `table` | `C_A` (awards); `CDEP` (programs offered) can reuse the same row |
| `codes` | CIP codes added together, `;`-separated. Disjoint: the build refuses a code nested inside another code in the same row |
| `years` | Blank, or the years every code exists (a code added in CIP 2020 limits it) |
| `status` | `draft` or `approved`; only approved rows are used |
| `note` | Why these codes |

- **How it is used:**
  - The build loads each approved row as a category row (level `subject`) whose parts are its codes. This reuses the existing `sum_of` summing in `fetch.Data.column`, which today serves series made of six-digit programs.
  - The search shortlists it as an R row beside the series. Its words take priority over a series synonym ("computer science" would leave 11.07: decision 9.7).
  - The request names it like any row. "Interpreted as" lists the codes: "Computer science (CIP 11.01 + 11.07)".
- **First draft, for review.** All codes are checked as existing CIP rows in the database.

| # | Subject | Words | Codes | Today | Note |
| --- | --- | --- | --- | --- | --- |
| 1 | Computer science | computer science; CS; comp sci | 11.01; 11.07 | 11.07 only | Yale and others report under 11.01 |
| 2 | Economics | economics; econ | 45.06; 52.06 | 45.06 only | Adds business/managerial economics; or keep 45.06 alone? |
| 3 | Nursing (all) | nursing degrees, all levels | 51.38; 51.39 | 51.38 ("nursing") | 51.39 is mainly practical nursing certificates |
| 4 | Engineering | engineering | 14 | family, no synonym | |
| 5 | Engineering and engineering technology | engineering technology | 14; 15 | none | |
| 6 | Business | business | 52 | family, no synonym | |
| 7 | Mathematics and statistics | math and stats | 27 | family | "math" stays on 27.01 |
| 8 | Statistics | statistics; stats | 27.05 | none | |
| 9 | Data science | data science | 30.70 | none | Exists from CIP 2020 (2020-21) |
| 10 | Psychology | psychology; psych | 42 | family, no synonym | |
| 11 | Education | education; teaching | 13 | family, no synonym | |
| 12 | Communication and journalism | communications; journalism | 09 | family, no synonym | |
| 13 | Public health | public health | 51.22 | none | |
| 14 | Social work | social work | 44.07 | none | |
| 15 | Accounting | accounting | 52.03 | none | |
| 16 | Finance | finance (the major) | 52.08 | none | Clashes with "finance" the survey: words need care |
| 17 | Pharmacy | pharmacy | 51.20 | none | |
| 18 | Physical sciences | physical sciences | 40 | family | Chemistry and physics keep their own series |
| 19 | Kinesiology | kinesiology; exercise science | 31.05 | none | Renamed in CIP 2020; same code |
| 20 | Information technology | IT; information technology | 11.01; 11.02; 11.03; 11.04; 11.08; 11.09; 11.10 | none | Overlaps "computer science" through 11.01: one or the other? |
| 21 | Biology | biology | 26 | family ("biology") | Already right; listed for completeness |

## 6. What fixes each failing turn

Key: **A** = Change A (memory, complete request, the two dimensions, offers); **B** = Change B; **C** = Change C; **S5** = a step 5 dictionary gap; **G** = a grader or expectation question; **Bug** = a defect to fix; **None** = none of these.

### The 31 conversations (37 failing turns)

| Cause | Turns | Fix |
| --- | --- | --- |
| A group trend shows one line, or only the first and last year | C02.1-3, C04.3, C01.2 (Sonnet), C05.4-5 | A (`years_shown: each`, `schools_shown`) |
| Sum or average over years; switching combined and each | C28.2, C29.2-3, C30.3-5, C31.3 | A |
| The follow-up loses context | C02.3, C17.2, C15.2, C07.2, C26.2, C01.7 | A |
| Peers: the comparison group isn't offered | C01.5, C05.2-3 | A + B (offers) |
| A group plus named schools | C01.6, C25.1-2 | A |
| Ask versus answer | C07.1, C10.3, C14.1, C05.6, C21.1 | B partly; C07.1 and C14.1: None |
| Measure choice ("bachelor's" read as all levels; two net-price measures; CS split in two) | C28.1, C28.3, C26.2, C31.3 | A (the complete request carries the measure) + instruction review |
| Research-doctorate group | C01.4 | S5 |
| Yale CS under 11.01 | C27.1-3 | C + subjects list |

### The new rows (54 failing turns)

| Cause | Turns | Fix |
| --- | --- | --- |
| A ratio can't be combined for a group, so the app declines with an "each school" offer | f01, f08, f17, g14 | A (`schools_shown: each`) and offers |
| A trend shows only two years | f18, g26.3 | A |
| A follow-up loses schools or scope | f20.2-4, f21.3, g27.2-3 | A |
| "Yes" after an offer | m01.3 | A (offers) |
| A question about the previous answer | m03.2 | B |
| A no-match decline with word matches instead of an alternative | m02, g25, m05.2, g28 (no Pell offer), m04.2 (campuses) | B (offers checked by code) + S5 rows (outside-IPEDS, SAT, mergers) |
| A difference of two rates (gender gap, Pell gap) | g07, g26.4 | None in Part A (formula field). B offers both rates instead |
| Average endowment is a total, not a mean | m03.1, f13, f21.3 | S5 (how group figures are combined: the owner's mean-per-school decision as code and dictionary) |
| Multi-campus names give a school picker | f02, f09, f16, f20.1, f23, f28, f31, g09, g17, g18 | S5 (nickname rows: "University of Michigan", "Ohio State", "Penn State", "Rutgers", "Arizona State") |
| The search misses an existing measure | g12 (age), g16 (staff by occupation) | S5 (synonyms) |
| The wrong form or a sibling measure chosen | f03, f15, f19, f29, f30, g03, g08, g23, g26.1 | Partly A (the complete request); f29 and f30 (a system group chosen): Bug in system-or-school; others need an instruction review |
| The same item named on both forms | f11, f12, f14, f22 | G (accept a form pair) |
| Years held wrong for endowment return | f24 | Bug |
| A clarifying question the expectation didn't allow | f04, g06, g26.2, f22.3 | G (owner: allow `clarify`?) |
| CT list missing "CT State Community College" | m04.1 | To check (the name, or the list's group) |

### Manual-testing issues

| Issue | Fix |
| --- | --- |
| 1 An offer forgotten; half a question dropped | A (offers) + B |
| 2 No useful alternative | B + S5 |
| 4 Questions about the answer; average vs total | B; S5 (mean per school) |
| 7 A group trend shows two years | A |
| 8 A field shows no value | C + subjects list |
| 9 Slow question; no Stop | Step 1 (done) + section 4 |
| 10 Reshaping an answer | A |

## 7. Tests and targets

**New tests**, all with saved replies, no API:
- **The two fields:** every combination of `schools_shown` × `years_shown` for a group and for named schools. Sums and averages over years with a missing year, checked against SQL, with missing never counted as zero. Convention 3's default.
- **Complete requests:** the C28 to C31 follow-ups as saved complete requests. "yes" runs the stored offer exactly. "yes" with no offer.
- **Change B:** `say` kept when every number is in the table; dropped and logged when one isn't; a collection claim without a tag is dropped.
- **Change C:** Yale CS 11.07 gives 11.01 = 233 and family = 244, with the offers; nothing found gives no offer; at most 3 extra queries.
- **Subjects:** the build refuses overlapping codes; computer science = 11.01 + 11.07 = SQL sum.
- **Stop:** a cancel event stops a never-ending query within 1 s and leaves the state unchanged; the trace is shown for an answer and for a decline.

**Targets** (Haiku, the end-of-part runs: one sequential, one parallel):

| Set | Before | Target | Why that target |
| --- | --- | --- | --- |
| 31 conversations, turns | 46 / 83 | **≥ 66 / 83** | about 25 turns are fixable by A, B and C |
| … held back, turns | 18 / 27 | **≥ 22 / 27**, never below 18 | tests generalisation; nothing is tuned on it |
| New rows, turns | 30 / 84 | **≥ 48 / 84** before step 5; ≥ 65 / 84 after step 5 | about 18 fixable by A, B and C and the grader fix; about 20 are step 5 gaps |
| Question set, right or acceptable | 152 / 159 | **≥ 152 / 159** (no drop); `is_correct` ≥ 145 | the guard |
| Badly written set | 55 / 56 | ≥ 55 / 56 | guard |
| Median turn | 9.9 s | ≤ 11 s | +1 s budget for the longer reply |

## 8. Risks, cost and build order

| Risk | What could get worse | Safeguard |
| --- | --- | --- |
| Haiku rewrites a complete request worse than code merged it | Single follow-ups that pass today ("now for Texas") | The question set and the 31-conversation set must not drop; the rewritten request is checked against the shortlist as now |
| The longer prompt confuses first questions | Question-set reading | Instructions stay under 1,800 words; the conversation section is empty on a first turn |
| `say` text adds noise | Wordy pages | Two sentences at most; shown only for the three uses; the number check |
| The look-around offers a wrong neighbour | Misleading offers | Only dictionary relations; offers, never swaps |
| Streamlit threads | A stuck run | The worker ends at the 20 s and 30 s limits; a test |

**Cost per question:** before $0.0013 (31 conversations) and $0.0017 (new rows). After, about **$0.0015 to $0.0019 (+15%)**. Sonnet would be about $0.018, and isn't proposed: the baseline showed no gain.

**Build order**, each part a stop for review:

| Part | What | Testable without the model? |
| --- | --- | --- |
| P1 | The two request fields in resolve, fetch, trend and show (sums, averages, each school in a group trend); the f24 years-held bug | Yes (saved requests) |
| P2 | Change A: the conversation section, complete requests, offers as stored requests; remove the merge code; prompt; reply-format check; trial call; run the conversation sets | Partly |
| P3 | Change B | Yes, plus one run |
| P4 | Change C and the subjects list (after your review of section 5) | Yes |
| P5 | Stop button and panel | Page test |
| P6 | Measure: the 31 conversations and the new rows (Haiku, sequential and parallel), the question set twice; report | |

## 9. Decisions needed

| # | Decision | Recommendation |
| --- | --- | --- |
| 9.1 | How many earlier turns go to the model in full | 5, as the current five-request rule; older turns one line each |
| 9.2 | Remove `edit` and `about_decline` entirely | Yes: one way to write a follow-up is easier to check |
| 9.3 | `years_shown` values | Five: one, each, sum, average, change |
| 9.4 | Convention 3 threshold as a `terms.csv` setting | Yes, 12 schools |
| 9.5 | Where Change B's text appears | Under the heading, above "Interpreted as", unlabelled; dropped if the check fails |
| 9.6 | Change C runs automatically on empty answers | Yes, at most 3 extra queries, offers only |
| 9.7 | Subjects list | Review the 21 draft rows. Move "computer science; CS" from 11.07 to the subject. Settle economics (with or without 52.06), nursing (with or without 51.39), and IT against CS |
| 9.8 | Stop during a model call | Let the call finish, discard the result, log it |
| 9.9 | Grader: accept the same item on its other form (F1/F2/F3) as one measure | Yes (a dictionary-driven equivalence, not a list in the grader) |
| 9.10 | f04, g06, g26.2, f22.3: allow `clarify` in the expectation | Yes for g06 and g26.2 (a real choice: 150% vs six-year); no for f04 and f22.3 |
| 9.11 | Nickname rows for multi-campus flagships (10 turns) | Bring them forward from step 5 into P2: dictionary rows only, and the biggest single gain |
| 9.12 | Bugs found: f24 years held; f29 and f30 system chosen over the school | Fix in P1 as bugs, each with a test |

Tests run for this proposal: none beyond the baseline run. No code changed.
