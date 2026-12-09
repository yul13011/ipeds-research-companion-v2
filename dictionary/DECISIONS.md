# Owner decisions

One dated line per decision, with its reason. Newest at the bottom. A change to any table in this folder adds a line here.

## 2026-11-15: working decisions

- **Workbook blanks.** A blank "Your decision" cell in the review workbook meant the draft was accepted. Reason: stated in the workbook's instructions.
- **National universe.** 50 states and DC, Title IV, excluding administrative offices (5,626 schools). Reason: it matches the NCES count for 2024-25. Not chosen: all 6,072 directory rows; 50 states and DC Title IV including administrative offices (5,692); Title IV primarily postsecondary only, excluding administrative offices (5,597); Title IV primarily postsecondary degree-granting (3,867).
- **Model.** A configuration setting; the key is read from `ANTHROPIC_API_KEY`. Stage 4 runs the question set once with Haiku and once with Sonnet and reports accuracy, time and cost. Reason: to choose the model on evidence.
- **Codebook tables.** The four codebook tables are loaded into the local database. Reason: definitions and value labels come from them.
- **Trend questions in Stage 4.** Scored in their own column, still recording the structured request and whether measure and schools were read correctly. Reason: the slice holds one year.
- **Question log.** Each distinct question is run once; test rows, greetings and chart edits are reported separately. The "37" in the plan is out of date.
- **Year.** `year` in every table is the release year. Every result must state the real period (fiscal year, aid year, entering cohort). Never show a bare release year for a table that reports an earlier period.
- **Raw question log.** `docs/question_log.csv` is not tracked. `docs/test_questions.csv` is tracked and holds question text with a conversation number and turn order, no session IDs or times. Reason: privacy, while keeping follow-ups replayable.
- **Local database.** Stays at `data/ipeds_v2.sqlite`.
- **Tables across years.** No table is kept for which table families exist in which releases. It can be regenerated from the cross-year index when more years are added.

## 2026-11-15: cleaning (`special_codes.csv`, build)

- **Numbers stored as text.** The codebook's `DataType` field (N = numeric) is the rule, not guesses from the values. A value that fails to convert is reported, not dropped.
- **Padded text.** Text is trimmed; a blank cell is missing.
- **Special codes.** A code becomes missing only by a row in `special_codes.csv`, either by codebook label or for one named table and column.
- **A1.** Carnegie "Not classified", "No research designation" and "Not in Carnegie universe" are kept. Reason: they are real categories; 5,530 schools have no research designation.
- **A2.** -9 "Not active" in the response-status columns is kept. Reason: it is a status.
- **A3.** -2 used as a row label in `EFFY`, `S_OC` and `S_NH` is kept. Reason: it describes the row, not a missing measurement.
- **A4, A5.** -1 and -2 in columns where the codebook lists no codes are set to missing through `table and column` rows. Reason: they are codes, and the system name matters for groups such as SUNY.
- **A6.** Small negative values in `GR200.BAAEXCL` and `GR200.L4AEXCL` are left as they are. Reason: they are adjustments, not codes.
- **A7.** The reason a value is missing is kept per school in a side table, for display only. It must never enter a calculation.
- **A8.** Code 0 "Implied no" reads as no.

## 2026-11-15: school groups (`school_groups.csv`, `group_members.csv`)

- **B1, B2.** Northeast, Midwest, South and West are the Census regions by state, and the definition is stated in "Interpreted as". The eight BEA regions are separate groups under their own names. "The South" has one definition, the Census one. Reason: Census regions are what users mean by these four words.
- **B3.** "Private" alone means private nonprofit, and the app states it.
- **B4.** "State schools" means public four-year, and the app states it.
- **B5.** Small is under 5,000 students; large is 10,000 and above; "big" is the same as large. The cut-off is always stated.
- **B6.** "Liberal arts colleges" is Carnegie 2021 Baccalaureate Colleges: Arts & Sciences Focus.
- **B7.** "Community colleges" is public two-year, with the caveat that community colleges awarding bachelor's degrees are classified as four-year.
- **B8.** R1 and R2 use the Carnegie 2025 research designation; the 2021 definition is used only when the user says so.
- **B9, B10, B11, B14.** Hispanic-serving institutions, other minority-serving institutions, women's colleges and named associations such as the AAU are declined for now, saying IPEDS has no flag for this group. No derived rule.
- **B12.** Flagships use version 1's list of 53 for now, under review. The app says flagship is not an IPEDS category.
- **B13.** "Selective" asks the user, offering admission rate under 10%, under 25% or under 50% (in `terms.csv`).
- **B15.** "Colleges" and "universities" both mean institutions and do not filter. The words "universities", "public universities" and "private colleges" were removed from the drafts for this reason.
- **B16.** A conference matches on any of the four conference columns (football, basketball, baseball, track).
- **B17.** All 63 religious affiliations are loaded.
- **Named groups.** Ivy League, Ivy Plus and Seven Sisters are carried over from version 1 as member lists. The Ivy League is the member list, not the conference code.
- **Nicknames.** The 22 nicknames from version 1 are carried over (`school_nicknames.csv`).

## 2026-11-15: other tables

- **C1.** `SAL_IS` and `SAL_NIS` are academic year 2024-25 (`year_meaning.csv`).
- **C2.** The two "faculty" definitions come from version 1's Yale faculty check and are loaded as `pending owner approval` until approved (`terms.csv`).
- **C3.** The eight-year award rate uses the Outcome Measures total row, OMCHRT 50 "Total entering, Total" (`rates.csv`).
- **C4.** Faculty salary by academic field has no pointer. The app says IPEDS has salaries by rank and gender, not by field (`outside_ipeds.csv`).
- **C5.** Enrollment by major is collected for nine selected fields (`EFCP`). The app answers yes for those fields and, for other majors, says degrees awarded by program is the nearest measure. The row moved from `outside_ipeds.csv` to `terms.csv`. Reason: correction to the workbook.
- **C6.** The IPEDS title is the plain name where none is given, and the IPEDS long description is searchable. Stage 4 reports separately how often the shortlist failed to include the right measure.
- **C7.** Priority 2 and 3 variables are "IPEDS collects it, but it is not set up in this app yet" (`measures.csv`, `in_first_version`).

## 2026-11-15: how conventions are organised

- **One home.** This folder is the only source of conventions. The review workbook was converted once and archived in `docs/archive`; nothing reads it.
- **Change orders.** A change to a convention comes from the owner as a change order: change the row, add a line here, rebuild, run the tests, report.
- **Folder contents.** `DECISIONS.md`, `README.md` and ten tables. Terms and their readings are one file; label rules and column rules for special codes are one file; the national universe is a row in `school_groups.csv`.

## 2026-11-15: change order after Stage 2

- **Column-keyed special codes.** The 19 `table and column` rows are approved as listed.
- **Flagships.** The list of 53 is approved for now; status is `in use`.
- **Faculty.** Both definitions are approved and in use, and the app always asks. Results show the total with the full-time and part-time split. Statement: "Counts include medical school staff."
- **Breakdown sets.** `category_codes.csv` gains `breakdown_set`, `set_total` and `set_fixed`; `measures.csv` gains `breakdown_set` and `set_total` for breakdowns stored as columns. A set names its total and, where a table is keyed by several category columns, the fixed values of the others. The build tests that each set adds up at every school; a set that fails is not loaded and is reported. A set can be additive (`sum of parts`) when the data has no total. The breakdown operation uses only named, tested sets; a breakdown with no set is declined and logged. Reason: a single total-or-part flag cannot say which codes form one clean breakdown.
- **Draft sets.** Nine row sets and three column sets are drafted in the tables and tested. They are pending owner approval and must not be used by Stage 3 until approved. See `docs/reports/BREAKDOWN_SETS.md`.
- **Lists in one cell.** `words` and `codes` stay as they are.
- **Correction to B15.** Bare "colleges" and "universities" do not filter. "Public universities" means public four-year and "private universities" means private nonprofit four-year, each stated. "Private colleges" means private nonprofit, all levels.
- **Faculty salary statement.** "Salary figures cover full-time instructional staff outside the medical school, equated to nine-month contracts."
- **Degrees.** All six levels are returned, including "Doctor's degree - other", as an additive set so the result shows a total.
- **Out-of-state tuition.** A second reading of "tuition" uses `COST1.chg3ay3`, published out-of-state tuition and fees 2024-25. Checked: the same schools report it and the default reading, and it is never lower.
- **Graduation rate for a group that mixes levels.** The app asks, with three options: four-year schools only, two-year schools only, or both shown separately.
- **City groups.** Fine as built: matched by name; naming the state too narrows it.
- **Nickname kinds.** Confirmed: direct, alias, picker.
- **Peers.** Default to the school's own IPEDS comparison group when it has one, and state it. Ask only when it has none. A new group, "Has an IPEDS comparison group", records which schools have one (2,326 schools in the 2024-25 directory).
- **Two-year graduation rate.** Added to `rates.csv`: `GRTYPE` 30 over 29. From counts 0.4267; NCES 0.427.
- **Rate statuses.** All thirteen rates are marked tested as of 2026-11-15.
- **Measure periods.** The `period` column in `measures.csv` is approved.

## 2026-11-16: breakdown sets approved

- **All twelve sets approved.** Nine stored as rows and three stored as columns; Stage 3 may use them.
- **Rows with no detail.** Rows where IPEDS collects no detail at all are not failures. A breakdown asked for on such a row shows the total and says the detail is not collected. Reason: graduation rate by race is needed, and the 100%-of-normal-time rows have no detail by design.
- **Gender.** The set is men and women. "Gender unknown" and "another gender" stay as their own measures. Reason: in the data, men plus women already equal the total.
- **One code, one set: limit lifted.** `set_fixed` names a default that the request may change. The build tests each set at every value of the other category columns and loads only the values that pass. Reason: "bachelor's degrees by field" and "undergraduates by age" must work.
- **Age caveat.** Enrollment by age is optional in even-numbered years; 2,576 of 5,842 schools reported it for fall 2024. `year_meaning.csv` gains a `caveat` column, shown whenever figures from that table are given for a group.
- **Less-than-two-year graduation rate.** Left out for now.

## 2026-11-16: Stage 3 design approved, with changes

- **Operations.** Lookup and compare are one operation (one or more schools). Group total and group rate are one group operation: code decides from the dictionary whether the measure is summed or computed from counts. The model never chooses between a total and a rate.
- **Units.** `measures.csv` gains `unit` for first-version measures: count, dollars, percent, average, ratio or coded. Only count and dollars may be summed across schools (the "summable units" setting in `terms.csv`). A percent, average or ratio with no row in `rates.csv` gets a decline for a group figure, with the per-school list offered. Blank is not summable. Pending owner approval of the list.
- **Shortlist only.** Resolve rejects any measure, school, group, category code or breakdown set that was not on the shortlist shown to the model for that question, and logs it as a wrong reading.
- **Edits.** A follow-up can change any field (schools, measures, groups, breakdown, condition, sort, year, operation), with add, remove and replace for list fields. "Now for Texas", "break that down by gender" and "rank them" must work as edits.
- **Pending options.** After a clarifying question, the next model call is shown the pending options, so "the first one" or "both" can be matched.
- **Logging the shortlist.** Each question's log row records the shortlist (IDs only).
- **Structured output.** The model reply uses the API's structured output. An invalid reply is retried once, then a plain failure message is shown and logged.
- **Tests and the API.** Tests never call the API; they use saved model replies. Live calls happen only in a smoke test the owner approves, and in Stage 4.
- **Default rows.** `category_codes.csv` gains `default`: the overall total where one exists, first major for completions. Pending owner approval of the list.
- **Applies-to.** `rates.csv` gains `applies_to`, the school group a rate row applies to.
- **Unstated things.** No year: the latest period. No group: the national universe. "Top" with no number: 10. Each is stated in "Interpreted as". Recorded as `setting` rows in `terms.csv`.
- **Ranking guard.** For rates, schools with fewer than 30 in the denominator are excluded; the number excluded is stated and the count is shown beside each value. The user can ask to include all. The threshold is a `setting` row in `terms.csv`.
- **Staff by race and gender.** No optional-year caveat for now.

## 2026-11-16: units and default rows approved

- **Units.** The `unit` column in `measures.csv` is approved as drafted, including published prices as `average` and SAT and ACT percentile scores left blank.
- **25 added measures.** The measures named by approved terms and the main count column of each approved breakdown set are in the first version.
- **Default rows.** The 19 defaults in `category_codes.csv` are approved. Three key columns have no default and the app asks: students receiving awards by level, enrollment by major, graduation-rate cohort rows.

## 2026-11-16: group averages and finance reporting forms

- **Group averages.** Averages are treated like rates: a row in `rates.csv` names the total and the count, both summed across schools before dividing. `rates.csv` gains `method`: `sum of counts`, or `weighted average` where IPEDS gives no total. An average with no row still gets a decline for a group figure.
- **Core expenses per FTE student.** One row per finance form: core expenses over 12-month FTE enrollment (`DRVEF12.FTE12MN`, the FTE IPEDS uses for its own per-FTE figures). Public and private nonprofit together give 38,376, matching NCES.
- **Average Pell grant.** Total Pell dollars over Pell recipients: 5,300, matching NCES.
- **Average salary.** Salary outlays equated to nine months over staff on 9-to-12-month contracts (`SAL_IS`), all ranks and each of six ranks. 100,254 with the app's national universe; NCES's 100,224 includes administrative offices, and the counts give exactly 100,224 when they are included. The universe is not changed.
- **Average net price.** Each school's average weighted by its cohort count (`GISTN2` for public in-state, `GRNTN2` for private). No NCES figure. Pending owner review; not used until approved.
- **Finance reporting forms.** `measures.csv` gains `reporting_form` (GASB, FASB, for-profit) for finance measures, and `school_groups.csv` three groups of schools by the form they report on. A group figure never combines forms; it is shown separately for each form, with the statement in the "different reporting forms" setting in `terms.csv`. The split is by form, not by control, because 18 public institutions report on the FASB form.
- **One name for the three per-FTE rows.** The three core-expenses-per-FTE rows share the name "Core expenses per FTE student" and differ by `applies_to`, so one request covers all three forms and a group mixing forms is split automatically. The build now requires rows sharing a name to say which schools each covers.
- **Split by.** "sector", "level" and "control" in a request map to `HD.SECTOR`, `HD.ICLEVEL` and `HD.CONTROL` through `setting` rows in `terms.csv`; sector is the default.
- **Finance form groups.** The three "Reports on the ... finance form" groups are schools with a core-expenses value on that form (`has value`, `DRVF.F1COREXP` and so on), not schools with a row in the form's table. Reason: 16 public schools have GASB-derived figures in `DRVF` but no row in `F_F1A`; the narrower definition gave $33,118 for GASB core expenses per FTE where the counts give $32,973.
- **Rates pending review are not used.** A `rates.csv` row whose status begins "Pending" is skipped by the question path until the owner approves it (the two net price rows).

## 2026-11-16: Stage 3 approved; change order

- **School beside its group.** The school is never hidden. Its counts are shown, and when the count behind its rate is under the ranking-guard threshold, a small-cohort warning is shown. The warning text is the "small cohort" setting in `terms.csv`.
- **Term statements.** Every term statement is a sentence for the user, not an instruction to the app. Nine were rewritten; the before-and-after list is in `docs/reports/STAGE_3_CHANGES.md`.
- **Word notes.** Sentences that explain which words a group stands for moved to a new `word_note` column in `school_groups.csv`, shown in "Definitions & sources". "Interpreted as" shows only the group's definition. Seven groups.
- **Plain names.** The 20 generic count columns ("Grand total" and similar) have plain names in `measures.csv`.
- **Graduation periods.** Results state the entering cohort and the status date: "students who entered in fall 2018, status as of August 31, 2024". Cohort years are offsets from the release year, in a new `entering_cohort` column in `measures.csv` (one cohort) and `year_meaning.csv` (by school level where a column covers more than one cohort). The sentence is the "cohort period" setting. The codebook's table titles give cohort years one year earlier than its variable descriptions; the variable descriptions are used, as they match the status date.
- **National universe on every group figure.** Counts, totals, rates, averages, rankings, lists, splits, group breakdowns and peers stay inside the national universe and say so. "All institutions" is a reading of the "national universe" setting that the user can ask for. Questions about named schools are not affected. Question (e) changes from 156,621 / 426,480 to 156,443 / 426,082 (both 36.72%); the national two-year rate stays 0.4267 against NCES 0.427.

## 2026-11-16: the handoff from the model to code (after the first live smoke test)

- **Tags instead of typed IDs.** Every shortlist item has a short tag: M measures, S schools, G groups, R category rows, B breakdown sets, T term readings, O outside-IPEDS topics. The model answers in tags only, and code maps them back to real IDs. The structured-output schema is built for each question: each field accepts only the tags on that question's shortlist, and unused fields are null or empty lists, never the word "none". Reason: in the first smoke test four of nine replies failed on typed text ("none", a reading with its ID attached, a column with its table name).
- **Breakdowns on the shortlist.** Each measure on the shortlist lists the breakdown sets it supports, its own and those through its detailed table.
- **Summary to detailed measures.** `measures.csv` gains `detailed_measure`, linking a summary measure to the same figure in a detailed table (for example `DRVEF.EFUG` to `EFA.EFTOTLT where EFALEVEL = 2`). 54 links for fall enrollment, 12-month enrollment and degrees. When a breakdown is asked for on a summary measure that has none of its own, resolve uses the detailed measure and "Interpreted as" says so (the "detailed measure" setting). The build tests every link at every school: a summary of 0 with no detailed row agrees. 11 schools that report together with a related campus differ; the page warns when one of them is shown (the "detail differs" setting).
- **The school picker for an ambiguous name** ("add Northeastern", three Northeastern campuses on the shortlist) is acceptable. No change.
- **Real replies as tests.** The nine replies from the first live smoke test are saved test cases (`tests/replies/real_*.json`), each with what the model wrote and, where tags now rule out what it typed, the tag equivalent.
- **Tokens logged.** Each question's log row holds input and output tokens, the raw reply in tags, and the size of each part of the prompt.

## 2026-11-21: precedence, link check, cost

- **One precedence rule.** Wherever a value can come from more than one place, the first that has it wins: what the user stated, then a reading the user chose, then values already decided (carried over when a summary measure switches to its detailed equivalent), then a dictionary default, which only fills what is still empty. It is applied in one function in resolve (`first_present`): for chosen readings, for the switch to a detailed measure, for a measure's category rows, and for a breakdown's fixed values. Questions (d) and (f) of the second smoke test are fixed through this rule, with tests from both live replies.
- **Summary-to-detailed links approved, with a build check.** A link loads only if the summary equals the detailed value at every school, except schools IPEDS flags as reporting together with a related campus for that survey (parent or child record). Any other difference fails the link: it is not loaded, and the build reports it. All 54 links load; their differences are at 11 flagged schools.
- **Where the parent/child rule lives.** `year_meaning.csv` gains `parent_child_flag`: for each table, the `FLAGS` columns that mark parent (1) and child (2) records for its survey, and the parent's ID. The note shown is the "related campus" setting in `terms.csv`.
- **Related-campus note in every answer.** When an answer shows a school IPEDS flags as a parent or child record for the measure's survey, it says which campus it reports with: a parent names its related campuses, a child names its parent.
- **Fixed reply shape and prompt caching.** The reply schema has the same tag ranges for every question (M1–M64, S1–S16, G1–G20, R1–R64, B1–B32, T1–T24, O1–O4). A shortlist longer than a range is cut to it. A tag not on the question's shortlist is rejected as a wrong reading. The instructions are marked for caching. Reason: cost; the per-question schema could not be cached.

## 2026-11-21: after Stage 4

- **A measure per kind of school (defect A).** `terms.csv` gains `applies_to`: for a reading that names one measure per kind of school, the school group each measure applies to. Net price: public schools use the in-state measures (NPIST2, NPIS42); private nonprofit and for-profit schools use NPGRN2 and NPT42. A new group, "Private, nonprofit or for-profit" (HD.CONTROL 2 or 3), holds the private side. Each school takes the measure that applies to it in every operation. A group with more than one kind is shown separately for each, with the "kind of school" statement. An empty ranking says that no school in the group reports the measure (the "empty ranking" setting).
- **Net-price group averages approved.** Each school's average is weighted by its net-price cohort count: GISTN2 and GRNTN2 for grant-aided students, GIS4N2 and GRN4N2 for Title IV students. Rows for the Title IV readings were added. A group that mixes public and private schools is split by control automatically, as finance is by form. Rankings of net price now apply the ranking guard to the cohort count.
- **Statements out of code.** The "shown separately for each kind of school" wording moves from resolve to the "kind of school" setting in `terms.csv`.
- **Topics outside IPEDS (defect B).** The page already showed the outside-IPEDS message; Stage 4 graded three such answers as wrong by mistake (corrected in the Stage 4 report). The empty table drawn under the message is removed.
- **Level check (defect C).** When the question names schools and no group, the graduation-rate level default looks at the named schools, not the national universe.
- **Units of computed rates (defect D).** `rates.csv` gains `unit` (`percent` or `dollars`). A rate with no ready-made measure, such as the Outcome Measures award within eight years, is shown in that unit: 47.3%, not "$0".
- **Chosen reading over the level default (defect E).** The precedence rule already holds when the reply names the reading, which a test now confirms. The instructions now tell the model to always give the T tag when the user names a specific reading.
- **"Latest" year (defect F).** `year.kind` gains `latest`. "The most recent year" sets it and leaves `stated` empty, so it is not declined as an unknown year.
- **Category columns on the shortlist.** Each measure on the shortlist lists its category columns (such as staff category or student level), with the default row and the shortlisted row tags. The instructions say to list a measure once per category when the user asks for several (full-time and part-time), and to keep the asked-for category in `row` for a breakdown.
- **Default model: Haiku.** `IPEDS_MODEL` still overrides it, and Sonnet stays a choice on the page. Decline reasons and "closest" are capped at one short sentence each (at most 25 words), in the instructions.
- **Staff total including graduate assistants: not built; returned to the owner.** IPEDS stores graduate assistants as a separate staff category (S_OC STAFFCAT 4400). A total including them is the sum of two rows, which no field in the dictionary can express yet. The sum is 4,087,830 nationally against NCES's 4,114,069 (0.64% short), so it would not match NCES either. See the Stage 4 follow-up report.
- **Small differences from NCES.** The +0.03 to +0.05% differences in 12-month headcount, awards, FTE and students awarded (and −0.12% in full-time instructional staff) are recorded as known provisional-data differences. Recheck when the final 2024-25 release is out.
- **State or school.** When a new question's only group is a state and a school is called by the state's name, the app asks which. The name patterns are the condition of the "state or school" setting in `terms.csv` ("University of {state}; The University of {state}", with or without a campus after a hyphen). At most three schools are offered. Not asked when counting or listing schools, or for an edit.

## 2026-11-21: owner decisions on the Stage 4 follow-up

- **Staff total.** Keep the IPEDS grand total (S_OC STAFFCAT 1100, EAP EAPCAT 10000) as the default. Whenever it is shown, the page says it excludes graduate assistants, who can be asked for as their own figure (S_OC STAFFCAT 4400, EAP EAPCAT 40000). The note is a new `statement` column in `category_codes.csv`, shown whenever an answer uses that row. No sum-of-rows feature now; the planned formula field will cover it.
- **"Go back" restores the whole earlier request, operation included.** The path already did this for the `back` action. In the Stage 4 run the model rebuilt the request field by field instead. The instructions now name `back` for "go back", "as before" and "back to all eight", and say not to rebuild field by field. A test covers the three-turn case.
- **Haiku effort stays at its current setting.** Low effort is not tried; accuracy comes first at this stage.
- **Breakdown sets show where they are held.** Each set on the shortlist shows the values it is held at (for example "Grand total; First major"), or, for a set stored as columns, that it keeps the measure's own category row unless `row` names another. A measure broken down through its detailed table shows the level it carries over (for example "All students, Undergraduate total").

## 2026-11-21: shorthand synonyms, first set

- **"undergrad" and "grad".** "undergrad" is added to the synonyms of every measure whose name contains "undergraduate" (208 measures), and to every category row so labelled (220 rows). "grad" is added to every measure whose name contains "graduate" (not "undergraduate") or "graduation rate" (110 measures), and to every row labelled graduate (49 rows). "grad" is deliberately on both meanings ("grad students", "grad rate"); the model picks from context.
- **Synonyms for category rows.** `category_codes.csv` gains `synonyms`, used only to find a row for the shortlist, the same way measure synonyms are used.
- **Further shorthand** (first-year, FT/PT, admit rate, and others) is drafted for the owner's review and not yet added.

## 2026-11-21: shorthand synonyms, second set

- **Approved unmarked rows added:**
  - PT
  - applicants / apps / applications → ADM.APPLCN
  - admits / admitted students → ADM.ADMSSN
  - matriculants / enrollees / yield count → ADM.ENRLT
  - completers
  - net cost
  - Pell rate / percent Pell
  - endowment per student
  - census enrollment / fall census
  - SFR / S/F ratio / student faculty ratio
  - dual enrollment / dual credit / concurrent enrollment / early college
  - eight-year completion / 8-year award rate
- **first-year, freshman, freshmen.** Added to every first-version measure and category row labelled first-time (170 measures, 43 rows). Each carries the statement: "IPEDS counts first-time students (new to college); first-year transfer students are not included."
- **FT.** Added to full-time measures and rows only, not full-time equivalent.
- **selectivity.** Added to the admission rate and the SAT and ACT score measures.
- **persistence, persistence rate.** Added to both retention rates, with the statement "IPEDS calls this the retention rate; it is what is often called persistence." Also added to the Outcome Measures still-enrolled measures, with the statement "IPEDS reports this as students still enrolled (Outcome Measures); it is one meaning of persistence."
- **completions, awards conferred.** Added to the awards total and the degree-by-level counts.
- **FTE, FTE enrollment.** Added to 12-month FTE enrollment and to every staff FTE measure (not to "per FTE" ratios).
- **COA, cost of attendance, sticker price.** Added to all nine total-price measures.
- **low-income.** A term with one reading, the percent of undergraduates awarded Pell grants, and the statement "IPEDS does not measure income; the Pell share is a common proxy."
- **faculty.** No change; the existing term covers it.
- **professors, full professors.** Added to the instructional staff measures, salary by rank, and the Professor rank rows.
- **student body.** Added to total fall enrollment.
- **spending per student.** Added to instruction expenses per FTE, and to core expenses per FTE (a rate, so `rates.csv` gains `synonyms`).
- **tuition revenue.** Added to the tuition revenue per FTE measures.
- **URM, underrepresented minority.** A row in `outside_ipeds.csv`: IPEDS reports race categories, and combining them into a group is planned for a later stage.
- **Statements on measures.** `measures.csv` gains `statement`, shown whenever an answer uses the measure, the same way a category row's statement is. The first-time and persistence statements use it, so they show whenever those measures are used, not only when the user wrote the shorthand. The path does not read the user's wording.

## 2026-11-21: shortlist ranking and term statements

- **Field weights in the search.** A match in a measure's name or synonyms counts three times a match in its table's title or description. The constant is `NAME_WEIGHT` in `shortlist.py`; it is search tuning, not an IPEDS convention.
- **At most five of the fifteen main slots from one table** (`PER_TABLE`). The rest of a table stays reachable through its category rows and sets.
- **Grouping near-duplicates: not now.** It goes into the next stage, with meaning search.
- **A term's statement only when its reading was chosen, where the dictionary says so.** `terms.csv` gains `statement_when`: `chosen` shows the statement only when the model chose that term's reading; `always` shows it whenever one of the term's measures appears. "low-income" is `chosen`. The other terms stay `always`, because their statements carry caveats that apply to every use of the measure, such as the net-price lag and the graduation-rate levels. A row can be switched in the table. Measure statements (first-time, persistence) are unchanged.

## 2026-11-21: last changes to the text search for this slice

- **Word endings.** No English stemmer is installed, and the owner asked to be told before any package is installed. So the owner-approved fallback is used: hand rules that also trim "-ing" (more than five letters) and "-ment" (more than six), applied the same way to the question and the dictionary. "offering" now finds "offer", and "enrollment" finds "enroll".
- **Soft per-table cap.** At most five of the fifteen main slots from one table, unless a further measure from that table scores at least twice the next measure from another table (`SOFT_CAP` in `shortlist.py`).
- **The text search is frozen for this slice.** No further ranking changes. The remaining shortlist misses are listed in the Stage 4 follow-up report, as input for the next stage's meaning search.

## 2026-11-22: topics outside IPEDS, from the new logged questions

- **Three rows added to `outside_ipeds.csv`:** graduation rates by major, high school of graduation, and linking individual student records. Each says what IPEDS does report instead (degrees by field, first-time students by state of residence, school-level figures) and where the data can be found.
- **No more school nicknames.** The drafted "WSU Tech" nickname is not added. The directory already carries "WSU Tech" as that school's alias.

## 2026-11-22: Stage 5, part 5.0 (fixes from owner testing)

- **Misspelling tolerance in the search.** A question word the search does not know is matched to the index words it misspells. Words of four letters or fewer may only swap two neighbouring letters (Yael → Yale, tehc → tech). Five to seven letters may be one letter off; eight or more, two. The question's own word is kept beside the correction. The limits are search constants in `shortlist.py`. This is the agreed exception to the search freeze.
- **The four answers.**
  - "IPEDS does not collect this" comes only from a row in `outside_ipeds.csv`.
  - A model decline saying "not in IPEDS" without such a row, a "measure" decline, and a "what data exists" question with nothing matched all become "not found". That answer names the closest matches from the search and is logged as a search miss.
  - The instructions no longer let the model decide that IPEDS lacks something.
- **Messages written by code from the dictionary.** Every message shown when the app cannot answer, or answers in part, is a "message" row in `terms.csv`, by kind of decline. The rows are drafts, used while building and listed in the 5.0 report for owner review. The model's own explanation goes to the question log (`model_explanation`) only. No message contains internal words (shortlist, tag, dictionary, measure codes); a test checks this.
- **Declined, clarified and partly answered requests are kept as the previous request.** A follow-up such as "show 2023-24" edits it. The model's decline reply now carries the request it would have made. Choosing an option or a school clears the pending question.
- **Questions about a decline** (types 48 and 49). The decline's message, its outside-IPEDS source if any, and an alternative built from the request are stored with it. A new reply kind, `about_decline`, answers "why not?" (the message), "where can I find that?" (the source, or "I don't have another source to point you to for this.") and "what can you show instead?" (the alternative, run).
- **Answer what can be answered.**
  - When some of the years asked for are held, the held year is shown and the missing years are named.
  - When one of several measures is not set up, the others are answered and the missing one named.
  - When none of the years is held, the decline names all the measures asked for (or the reading chosen, such as "degrees by level"), not only the first.
- **Alternatives build on the request.** The alternative offered with a decline is made by code from the request in hand: the same request for the year held, without the unavailable group or breakdown, as a ranking of each school's figure, or the nearest set-up measure of the same table. It is never the model's own suggestion.
- **Fixes found in the 5.0 rerun.**
  - "ROI" is added to the example wording of the outside-IPEDS row on earnings and return on investment, so "What's the ROI for Yale?" reaches it.
  - An edit made while options are open ("show 2023-24" after "which Marian University?") is applied to every option, and the app asks again (message row "which did you mean").
  - When the model declines a group it named, the app's own check runs, so the group's own statement ("IPEDS has no flag for this group") is shown.
- **Further fixes found in the later 5.0 reruns.**
  - A school-against-group comparison shows every school named, not only the first.
  - Option labels written by the model have tag codes (S4, M7) removed before they are shown.
  - A school picker keeps its request as the previous request, so "show 2023-24" asks again with the change.
  - The instructions say to list every measure of a broad topic in "what data exists" answers (up to 15), and to copy a period or trend ("since 2015", "the last ten years") into the year as written.

## 2026-11-22: owner decisions on the part 5.0 report

- **Judging wrong readings.** A path defect must never appear. Model readings are tracked as a rate over two runs of the full set, must stay at or above 90% right or acceptable, and are reported with the range across the runs. A model misreading that recurs across runs is addressed through a synonym, a dictionary row or an instruction line, never a special-case patch.
- **Synonym approved:** "grant and scholarship percentage" and close variants (grant and scholarship percentages; percent receiving grants or scholarships; percent awarded grants or scholarships) on SFA.UAGRNTP.
- **Marian:** the question is kept as written. The expected outcome for turn 2 is that the app asks again which Marian, with 2023-24 applied.
- **Decline messages approved,** with three changes:
  - "not collected source": "You may find this in {pointer}."
  - "calculation average": "{what} is reported separately for each school, so I can't combine it into one figure for a group."
  - "breakdown does not add up": "The breakdown "{set}" isn't shown for {where}, because its parts don't add up to the total in the IPEDS data."
- **Short plain names** for first-version measures with long IPEDS titles are drafted for review in `docs/stage4/plain_names_draft.csv` (`scripts/plain_names_draft.py`). Not loaded until approved.
- **An outside-IPEDS row covers only the part of a question it matches.** When other parts can be answered, they are answered, and the part IPEDS lacks is named beside the answer (message row "not collected partly"). The instructions say to return a request for the part that can be answered, with the outside-IPEDS topic beside it.
- **Timing.** Reports give the slowest tenth of questions as well as the average time.

## 2026-11-22: plain names

- **No plain names for the 514 measures with long titles.** The official IPEDS titles stay as the names shown in answers and messages, because they match the codebook. The 20 plain names already approved (for the "Grand total" measures) are kept. The draft list, `docs/stage4/plain_names_draft.csv`, is set aside and not loaded. User vocabulary is handled by synonyms, and "what does this mean?" by the glossary in Part 5f.

## 2026-11-22: Stage 5, part 5a (ten releases stacked)

- **Ten releases loaded,** 2015-16 to 2024-25, read in place and cleaned with each year's own codebook. Each year is labelled provisional or final from its release folder name (table `_releases`). Answers show "Figures from the IPEDS 2024-25 release (provisional)", with the provisional warning as before.
- **The app still answers from the latest year only** until trend questions (part 5c). Every lookup the app makes is filtered by year.
- **Dictionary checks scoped to the latest year for now.** These run on the 2024 data only; part 5b extends them to every year:
  - the year_meaning coverage check;
  - the category-row, summary-to-detailed link and breakdown-set tests;
  - the groups made from every value of a column;
  - the group school counts.

  No dictionary row was changed in this part.
- **Build fix: a group defined by several conditions now narrows year by year.** Before, a school meeting a condition in any year could stay in another year's group. With ten years loaded, this would have changed the national universe for 2024; it is 5,626, as before.
- **One step to add or replace a release:** `python build/build_data.py --release <folder>`. It removes every row of that year first, so a replaced release leaves nothing behind. The runbook is `UPDATING.md`.

## 2026-11-22: owner decisions on the part 5a report

- **Part 5a approved.**
- **Cost and aid tables reorganised in 2024-25.** In part 5b, a variable-by-variable mapping of the old tables (IC_AY, IC_PY, SFA_P1, SFA_P2, DRVIC) to the new ones (COST1, COST2_FINANCIALAID, COST2_NETPRICE, SFA, DRVCOST) is proposed for review. Where an old and a new table report the same aid year, the same school must give the same value in both; any mismatches are reported.
- **The local database stays where it is,** in OneDrive (`data/ipeds_v2.sqlite`, untracked).

## 2026-11-22: owner decisions on the part 5b gap list

- **1a. Year rules as patterns.** Periods are written with pattern words counted from the release year: `{Y}` is the release year, `{Y-1}` and `{Y+1}` count from it, and `{Y:yy}` gives the last two digits. The 70 period cells are converted.
- **1b. Measure titles that contain a year.** For an earlier year, that year's own codebook title is shown. The dictionary title stays the 2024-25 one.
- **2a. The cost and aid mapping is approved.** Trends run 2015-16 to 2023-24 on the old tables (IC_AY, IC_PY, SFA_P1, SFA_P2, DRVIC, IC) and 2024-25 on the new ones. The 3 "check" variables and the 42 new ones are listed as they are, with no earlier years. For trends, the default net price is the measure with all ten years (average net price for students awarded grant or scholarship aid). The Title IV students reading is offered and labelled "2024-25 only".
- **2b. One release per aid year.** Each aid year's figure is the one first published, from the release in which it is the current year, not a later revision.
- **3. A year IPEDS did not collect.** It shows as a gap, never zero, with the message "IPEDS did not collect {what} in {year}." This is distinct from the per-school missing reasons: a school that did not report keeps its own "not reported" or "not applicable" wording.
- **4a. Category codes by year.** `category_codes.csv` gains a `years` column. A breakdown set or default row uses each year's own codes.
- **4b. Field of study across the CIP 2020 change.** The trend is shown with a break note, with no crosswalk for now. The note says the 2020 changes were mostly at the detailed six-digit level, and the broad two-digit fields used in the field-of-study breakdown changed much less.
- **5a. A comparability-breaks table** (`comparability_breaks.csv`), with a `kind` column: `definition change` or `context`. The rows are drafted with their sources and shown to the owner before they are used.
- **5b. The pandemic years.** One context row for 2020-21 and 2021-22, shown on enrollment, finance and retention trends crossing those years: "Figures for 2020-21 and 2021-22 cover the COVID-19 pandemic period." It is not a definition change.
- **6a. School names in a trend.** Today's name, with "(then: …)" for earlier years where the name differed. Stated in the answer.
- **6b. Closures and mergers.** The gap after a school left is shown, and the app says "merged into … in …" where the directory's NEWID says so.
- **6c. "Its peers" in a trend.** Today's comparison group for every year, stated in the answer.
- **6d. Carnegie groups in a trend.** The classification named in the group row, as of 2024-25, for every year, stated in the answer. This is an exception to the default of each year's own membership.
- **7. Year rules for the seven earlier-only tables** (DRVIC, IC_AY, IC_PY, SFA_P1, SFA_P2, IC_PCCAMPUSES, GR_GENDER), drafted in the pattern form, following the 2024-25 tables they correspond to.
- **8. Rates tested in every year** against the NCES trend files where they have figures. Also, where IPEDS provides a ready-made rate, it is checked each year against the rate computed from counts, and differences are reported.
- **The degree-seeking split in the student aid tables** (before the 2024-25 reorganisation): checked whether the all-undergraduate totals changed definition; a comparability-breaks row says when the split begins (2022-23 release for grant aid and the Pell and loan percents; 2023-24 release for Pell and loan counts and amounts). Years are worked out per variable, so each measure starts in its own first year; a group rate computed from counts does not start before its counts exist; one trend never mixes measures with different first years. For trends, the default Pell, grant and loan measures are the all-undergraduate ones (ten years); the degree-seeking split is offered from the year it starts.
- **Version 3 habit 5 now:** the question log records a conversation identifier with each turn. The other habits wait for the parts where those files are next changed.
- **9. The plan for the aid-table split is approved:** the context row with its first years; start years worked out per variable; group rates starting only once all their counts exist; no trend mixing measures with different first years; all-undergraduate measures as the trend default.
- **9a. Grant recipients 2021-22 and 2022-23.** A context note for grant-recipient trends crossing those years describes the rise and fall without naming a cause: "The number of students receiving grant aid rose in 2021-22 and fell in 2022-23 at many schools; IPEDS does not give a reason."

## 2026-11-22: two additions to Stage 5, to build in part 5e

- **A staged status line while the app works.** Each step is shown in plain words as it runs, for example "Finding matching data…", "Reading your question…", "Getting the numbers…", "Writing the summary…". It includes the AI's own search once part 5d adds it. The wording will be message rows in `terms.csv`, like the other messages.
- **A single-number tile.** When the answer is one figure, it is shown large above the table, with its label, the school or group, and the period.

## 2026-11-22: owner decisions on earlier years stored differently

- **Same information, other column or code.** Where an earlier year stores the same information under a different column or different codes, the earlier row is mapped to the latest year's row through `category_codes.csv` (`years` and a new `same_as` column), so links and breakdowns are tested and usable in that year. Example: 12-month enrollment levels before 2020-21 are in `EFFYLEV` (1 all students, 2 undergraduate, 4 graduate = `EFFYALEV` 1, 2 and 12). Where both columns are filled (2020-21 to 2024-25), the build checks that they pick the same rows.
- **"Not in this year's data"** is kept only for years where the information truly does not exist. The report lists those links and years, and why.
- **A breakdown not usable in a year:** the total is still shown; only the breakdown is unavailable, and the message says why (message row "breakdown not this year").

## 2026-11-22: retired variables (addition to part 5b)

- **The measures table covers every variable from all ten releases,** not only 2024-25. Variables that exist only in earlier releases are added to `measures.csv`, marked not set up, with the title and description from the last year each appeared, and their years available.
- **Successors.** Where a retired variable has a successor (the same meaning under a new name or table, as in the finance and Outcome Measures redesigns), it is linked in `measure_history.csv` so a trend can continue, with a comparability break where the definition changed. Matches are made by name, title and the codebooks' lists of new variables; uncertain matches are marked for the owner's review, not guessed.
- **A message for retired data:** "IPEDS collected {what} from {first} to {last}." followed by "It was replaced by {successor}." or "It is no longer collected." The app never says "not found" for a variable that existed.
- **Retired variables do not crowd current measures off the shortlist:** they rank below current measures, and are used mainly when nothing current fits, or for "what data exists" questions.

## 2026-11-22: Part 5b approved; decisions on the Part 5b report

- **Part 5b is approved.**
- **Comparability breaks:** the drafted rows are approved, with these changes.
  - New hires: attached from 2016-17, with the note "IPEDS changed the hiring window for new hires; its documentation gives different first years, from 2016-17 to 2020-21."
  - Enrollment by major (EFCP): its field codes are compared in the releases before and after 2020-21; the CIP 2020 break is added to EFCP only if the codes changed.
  - Finance, fiscal 2020: the F1A scholarships row is approved. Check whether F2 and F3 changed the same year, and whether pandemic relief revenue appears as a new revenue line in fiscal 2020 or 2021; if so, add a context note for revenue trends.
  - Pandemic note: attached by the period a figure covers, not by release: any figure whose period overlaps March 2020 to June 2022 (fall 2020 and fall 2021; academic and fiscal years 2019-20, 2020-21 and 2021-22). Wording: "Figures covering 2020 to 2022 reflect the COVID-19 pandemic period."
  - Row 13 (finance salaries without benefits): approved, since its successors are approved.
- **Outcome Measures:** for 2015-16 and 2016-17, the total cohort is the sum of the four cohorts. The early cohorts stay mapped to the later ones, with the 2017-18 break note.
- **Completions by race, 2021-22:** the breakdown is offered, with the 4 schools whose parts don't add up treated as exceptions (their total shown, with a note), as with the parent and child campuses.
- **Successors approved:** the 24 DRVF salary percentages (...PS → ...SW..., with break row 13); F_F1A.F1C194 → F1C19DP, F1C196 → F1C19OM, F1C197 → F1C19IN; F_F1A.F1C195 → F1C19OT, with a note that the 2016-17 finance changes may have shifted what is counted as other expenses; IC.APPLFEEG → COST1.APPLFEEG, IC.APPLFEEU → COST1.APPLFEEU, IC.ROOM → COST1.ROOM.
- **Successors approved only if confirmed:** the eight DRVOM percents for 2015-16 and 2016-17, if the old codebook descriptions show the measures were taken at 8 years (then with break row 1); otherwise rejected and named in the report.
- **Successors rejected:** F_F1A.F1C144, F1C146, F1C147 (the "Other expenses" lines); DRVC.SCERT1 → SCERT1A (the old category was split in two); HD.CARNEGIE → CARNEGIEIC and HD.C21SZSET → CARNEGIESIZE (different classification schemes). Rejected retired variables have no successor, so their message says "It is no longer collected."
- **Build speed:** the dictionary build reruns only what a change affects. Wording-only tables (messages and term wording, statements, outside-IPEDS rows, nicknames) reload in seconds with no data checks; a synonym change also rebuilds the search index; a change to a measure rechecks only that measure; a change to category codes or breakdowns retests only that table, in the affected years; new or replaced data runs that year's full checks. There is an option to reload a single dictionary table. A full rebuild is still required before each part's final report and for every yearly update, and it must give the same results as the faster path, with a test. The next full rebuild must confirm that the 92 relabelled breakdown results come out the same.
- **Status line and number tile:** confirmed for part 5e (recorded above, 2026-11-22).
- **Unique names:** a build check that no two measures are shown with the same name; a clash is flagged for a plain name, as with the 20 "Grand total" measures.
- **Work order:** the owner's Part 5b2 (set up every measure) is committed. Do Part 5b2 and stop with its report, including the review list of measures the checks flag.

## 2026-11-23: Part 5b2 approved; decisions on the Part 5b2 report

- **Part 5b2 is approved.**
- **1. Category columns are row choices, never figures.** A coded category column (such as full-time or part-time status) selects rows and is never shown as the answer. A general rule, with a test from the instructional-staff question. Before Part 5c.
- **2. Kind-of-school pairing (`applies_to`)** for the earlier-year net prices and for program-year tuition, as for the current net price. Dictionary rows only. Before Part 5c.
- **3. Shared names.** A short subject for each table, drafted from IPEDS's own table titles (for example "Fall enrollment", "12-month headcount"), applied automatically wherever two or more measures share a name, so the shown name becomes "subject: title". The list of table subjects goes to the owner for review, not the individual names.
- **4. Review list:**
  - programs by field (CDEP): category rows, using the field-of-study codes as completions does;
  - custom comparison groups: per school only;
  - codes the codebook doesn't label: the raw code is shown with the note "IPEDS gives no label for this code";
  - measures that never have a value: the answer is "IPEDS has no values for this measure", never "not found" or zero;
  - the 6 undecided units: listed with a suggestion for each, for the owner's review.
- **5. Partial answers** (for example faculty salary by field) count as expected, in line with the Part 5.0 decision. The expectations are updated.
- **New test question, due at stage 5b2:** "How many schools have negative net worth and which are they?" Expected: an answer listing the schools that meet the condition, using each form's own measure: net position for public schools (F1A18), total net assets for private nonprofit schools (F2A06), total equity for for-profit schools (F3A03). The answer groups the schools by reporting form and names each form's measure, with the statement that the three are not strictly comparable; leaves out system offices by default (outside the national universe) and says so; notes on the public rows that net position often includes the school's share of state pension and retiree-health liabilities, so a negative figure does not by itself mean financial distress; and states the fiscal year. The pension note lives in the dictionary, not in code.
- **Push Parts 5b and 5b2 to GitHub.** Part 5c starts only on the owner's go.

## 2026-11-23: decisions on the Part 5b2 fixes report

- **1. Academic-year/program pairing extended** from tuition to the other charges that come in both versions: books and supplies, food and housing, and other expenses. Tested with the Mount Holyoke room-and-board question.
- **2. One measure per reporting form, as a general rule.** A term reading can name one measure per reporting form (net worth: net position F1A18, total net assets F2A06, total equity F3A03). Lists and conditions use each school's own form's measure, and the answer groups schools by form with the statement that the measures are not strictly comparable. Tested with the net-worth question.
- **3. Table subjects approved,** with two changes: GR_PELL_SSL = "Graduation rates, Pell and Subsidized Stafford loan recipients"; COST2_FINANCIALAID = "Financial aid, full-time first-time students". Applied. For the shared names the subjects do not resolve, a rule taking the distinguishing words from IPEDS's own long descriptions (for example academic year versus program) is proposed, with examples, before it is applied.
- **4. The 6 S_SIS rank headcounts:** unit `count`.
- **Built now:** category rows for programs by field (CDEP); the message "IPEDS gives no label for this code"; the message "IPEDS has no values for this measure".
- **Working cadence.** The fast build path is used for routine changes. A full rebuild runs only before a push to GitHub, at the end of each stage, and for yearly updates; its result must match the fast path, as tested. The question set runs once per change order, and twice only at the end of a part, when the scorecard is judged.

## 2026-11-23: decisions on the second change-order report; Part 5c begins

- **Shared names:** the distinguishing words come from the approved pairings ("by academic year", "by program", and the public/private pairing). The public/private pairing is added to the aid-by-income measures. Plain names for the roughly 10 left over are drafted for the owner's review in the next report.
- **Recurring wrong readings,** each fixed by a general instruction or dictionary line, never a special case:
  - "the example set" and similar references mean the schools in the previous request;
  - "both" after the app has offered options resolves against those options (the cause in the dual-enrollment follow-up is found and the general rule fixed);
  - "the universe with the lowest net cost": no reading is forced; the expectation accepts a clarifying question, since "universe" is also a dictionary term.
- **The review list is settled:** unlabelled codes shown raw with the note, empty measures with their message, comparison groups per school.
- **Go: Part 5c,** as the work order describes, including the trend rules recorded there. Stop after it with the report.

## 2026-11-23: Part 5c built (trends); drafts for the owner's review

- **Messages drafted** in `terms.csv` (kind `message`, note "Part 5c (trends), drafted 2026-11-23"): how a group counts schools in a trend (each year's own, today's only, peers), the "Today's schools only" button, earlier names "(then: …)", mergers, the detailed-table note for graduate 12-month headcount, the decline for trend questions not yet supported (ranking, lists and counts over several years), and the three reasons a breakdown is missing in one year. Wording to review.
- **Which years "since 2015" covers (draft, from the owner's expectation for the Yale Pell question):** a trend takes every release whose figure's period reaches the years asked. So "since 2015" for Pell includes the 2015-16 release (aid year 2014-15), giving all ten releases, as the expectation says. To confirm.
- **Trend operations:** a school, several schools, a group, a school beside a group, a group split by sector, level or control, and a breakdown for one school or one group. Ranking, lists and counts over several years are declined with the latest year offered.
- **The chart's palette, font and axis colours** are taken from version 1 (read only) and kept in `config.py`, since they are presentation, not an IPEDS convention.

## 2026-11-23: Part 5c approved; decisions on its report

- **1. Which periods a trend covers.** "Since 2015" means periods that start in 2015 or later (fall 2015, aid year 2015-16, fiscal year 2015). The answer states the first and last periods shown. The Yale Pell expectation is nine years (aid years 2015-16 to 2023-24).
- **2. Trend expectations.** The 17 trend expectations marked "acceptable until trends exist", and log 4.5, now expect a trend.
- **3. A single earlier year** ("Yale's enrollment in 2018") is answered as a one-year table.
- **4. The 13 Part 5c messages** are approved as written.
- **5. Ranking and listing by the change between two years** ("which schools grew enrollment the most since 2015?"), built from the trend pieces, with the same rules: each year's own schools by default, gaps never zero, notes on breaks, and the ranking guard. Ranking by a single earlier year comes with it. Counts over several years wait.
- **6. Plain names.**
  - The six finance pairs: the second of each pair is named "(financial health section)", the codebook's own section name.
  - F1C19IN and F1C197 are one series (F1C197 is the approved predecessor): they keep the same name, and the retired one shows its years, "(until 2015-16)".
  - The GR200 still-enrolled pair and the EFA level pair are approved as drafted.
  - IC TUITVRY1-3 stay unnamed and not set up.
- **7. Questions wholly outside IPEDS.** When the question as a whole is about a topic in `outside_ipeds.csv`, the request names no measure. When only part of a question is outside IPEDS, the rest is still answered, as decided in Part 5.0.
- **Standing rule:** before every full question-set run, one cheap trial call confirms the API accepts the reply format.
- **Push:** Part 5c is pushed to GitHub (the full rebuild has run).

## 2026-11-24: decisions on the Part 5c decisions report; Part 5d begins

- **1. F3B01 / F3D09:** named by the codebook's section names, as with the financial-health pairs: F3B01 "(summary of changes in equity)", F3D09 "(revenues section)".
- **2. 45.1 and 45.2** ("Show a 10-year trend", "Show a longitudinal trend"): expect a clarifying question (which measure, and which school or group), not a decline.
- **3. Note wordings for rankings and lists by change:** the guard note and the list note are approved as written. The first note is split: "{left} left out because a value is missing in one of the years." and, only for a percent change, "{left} left out because the starting value is zero or below, so a percent change can't be computed." A change in counts keeps schools whose values are zero.
- **4. No re-run now;** Part 5d will measure the fixes.
- **Database inventory:** `docs/DATABASE.md`, written by `scripts/database_inventory.py` after each full rebuild (committed 2026-11-24).
- **Go: Part 5d,** starting with the badly written test set for the owner's review before it is used.

## 2026-11-24: the Part 5d badly written test set is approved

- **RTI:** as proposed. For "is rti a real college", a good answer says RTI International is a research organisation, not a college, and asks whether RIT was meant; a clarifying question is acceptable.
- **BU** is truly ambiguous (Boston, Binghamton, Baylor): the picker only. **ASU** as proposed, but if Arizona State is chosen, "Interpreted as" names it.
- **Questions with several readings:** an answer is acceptable when the chosen reading is stated.
- **WSU Tech:** the IPEDS directory lists "WSU Tech" as the alias of Wichita State University Campus of Applied Sciences and Technology from 2018-19 on (the earlier report was wrong to say it had no entry).
- **Ten questions added:** systems as groups (CUNY, SUNY, Cal State, UC), ambiguous system or campus names (UNC, U of M) and misspelled groups. 55 questions in all (`docs/stage5d/badly_written.csv`).

## 2026-11-24: decisions on the meaning-search comparison

- **1. fastembed** is the library to use if meaning search goes into the app, but it is not added yet: meaning search helped groups but not measures on real questions, so it waits until the AI's own search is built and measured.
- **2. Next in Part 5d: the AI's own search.** When nothing on the shortlist fits, the model calls the app's search with its own words, at most twice; every call is logged; code still rejects anything not returned by a search shown to the model. Measured on the badly written set and the full question set: shortlist hits and wrong readings before and after, time added and cost.
- **3. Then the meaning-search comparison again,** in the throwaway environment, on top of the AI's own search, in two variants: on the raw question, and on the model's own search words. The report says whether either still adds right measures or groups the AI's own search misses; the owner decides on fastembed from that.
- **4. The version 2 environment:** a `.venv` folder in the project, ignored by git; `requirements.txt` with exact versions of the app's current packages (no fastembed yet); the run commands in `CLAUDE.md` use it; the tests pass in it.

## 2026-11-24: decisions on the AI's own search report

- **1. fastembed: not yet.** First a dictionary fix for the group misses: common system abbreviations as synonyms on the system groups (`school_groups.csv` kind `synonyms`: CUNY, SUNY, UNC, UC, Cal State, UT System, Texas A&M System and others), and, when a name matches both a system group and a school, both on the shortlist and the app asks, as with the state-or-school rule (`school_nicknames.csv` kind `system or school`). Why "comunity colleges in texs" missed is found and fixed. The group misses are measured again; the owner decides on fastembed from that.
- **2. Time limits:** a turn where the AI searches may take up to 20 seconds; other turns keep the 10-second limit. The Part 5e status line shows the search step.
- **3. The grader checks groups** as well as measures and schools (`expectations.csv` column `groups`).
- **4. School names:** when the name the user wrote does not clearly identify one school, another school is never substituted silently; the school picker offers the nearest names and asks. Nicknames that clearly identify one school (Mizzou, UMich) are unaffected. Abbreviations several schools share are listed in `school_nicknames.csv` kind `ambiguous` (BU, U of M, WSU, OSU). Tested with RTI, "is rti a real college" and U of M.
- **Then:** near-duplicate measures are grouped on the shortlist (the work order's Part 5d item); the question set runs twice at the end of the part, after the trial call; then the Part 5d report.
- **Found while fixing item 1:** four-letter misspellings were only matched when two letters were swapped, so "texs" was never read as "texas"; a four-letter word may now also have lost one letter. And a group's own dictionary words now count three times a word that happens to be in a group's name, with no penalty for a group having several words: "community colleges" (the public two-year group) had ranked 108th among groups, behind dozens of systems whose names contain "Community College".
- **Near-duplicates (drafted for review):** in one table, measures whose names are the same once the words of the person-subgroup labels (terms.csv "near-duplicate subgroups": By gender, By race and ethnicity, Outcome measures by Pell status) and the total words ("subgroup total words") are taken out. The shortlist lists the best one and names the others beside it; the model can search for one.
- **Two misreadings that recurred across runs, fixed generally (Part 5d, before the end-of-part runs):** "revenue from tuition and fees" was read as the per-student figure in three runs, because the synonym "tuition revenue" was on the per-FTE measure (DRVF.F2TUFEFT) and the three totals had none; the totals (F1B01, F2D01, F3D01) now carry "tuition revenue; revenue from tuition and fees" and the per-FTE measure "tuition revenue per student". And "2023-24" was written as 2022 to 2023 for net price in three runs; one instruction line says the years are copied as the user named them, never shifted for a measure reported a year behind.
- **The school-name instruction was first worded too strongly:** in the first end-of-part run Haiku left clear nicknames (UConn, UMich, Purdue) without a school, and the picker had nothing to offer. That run was set aside (`haiku_5d_overcautious`); the line now says a nickname that means one school is that school, and the picker uses the nickname table's phrases.

## 2026-11-24: Part 5d approved; decisions on its report

- **1. fastembed: closed.** Meaning search is not added to the app; word search plus the dictionary covers the group cases.
- **2. Word abbreviations for the school search:** a dictionary table (`word_abbreviations.csv`): "st" = state or saint, "u" and "univ" = university, "coll" = college, and others. An ambiguous abbreviation produces every candidate, and the picker or the model chooses. Tested with "wayne st", "penn st" and "st. olaf".
- **3. Finance measures by form:** tuition and fees revenue, total expenses and total revenues are paired by finance form, as net worth is. Other finance concepts reported on more than one form are listed, each with a proposed pairing, for the owner's review.
- **4. EFA "Level of student" (LSTUDY)** gets its category rows, so it is a row choice, never a figure.
- **5. The outside-IPEDS row for years outside 2015-16 to 2024-25** offers the same figure for the years held.
- **6. The near-duplicate subgroup sets** (gender, race and ethnicity, Pell status) are approved.
- **Push:** Part 5d is pushed to GitHub after the full rebuild.
- **Go: Part 5e** (written summary, status line, single-number tile), with its report. In Part 5g, report which modules of the question path grew most during Stage 5.

## 2026-11-24: Part 5e approved; decisions on its report

- **1. Finance pairings:** the 129 drafted pairings are approved and applied (terms.csv rows "finance by form: …", pairing only, no search words), except total assets on the for-profit form, which uses the balance-sheet line (F3A01), not the financial-health-section line (F3G04). A second pass for concepts worded differently on each form (for example public total expenses, and state and federal appropriations on the private nonprofit form) is drafted in `docs/reports/stage5e/finance_pairing_check.csv`: 61 matches marked "check" (42 that would complete an approved pair, 19 new pairs; the financial-health-section lines are matched only with each other). They are not paired until the owner approves.
- **2. "penn state"** is an alias row for the main campus (214777): suggested first, with the other campuses still in the picker.
- **3. The year instruction** has the worked example ("2023-24" means start 2023, end 2024). If the misreading still recurs, the owner is told rather than more lines added.
- **4. No summary** for "what data exists" answers, definitions, declines or clarifying questions.
- **5. Push:** Part 5e after the full rebuild and history check, with the owner's note on the outcome of Part 5d in `docs/STAGE_5_WORK_ORDER.md`.
- **Go: Part 5f** (explaining terms and concepts), stopping at its review points: the glossary parse (number of terms, entries not separated cleanly) and the draft concepts table, before the app uses it.

## 2026-11-24: Part 5f review approved, with fixes

- **Glossary:** the 13 proposed fixes are applied, with corrections: the three Carnegie terms are "Other specialized institutions (Carnegie)", "Schools of law (Carnegie)" and "Teachers colleges (Carnegie)"; the 13th term is "Postsecondary education institution"; a 14th, "Postsecondary education" (parsed as "Postsecondary" with a definition starting "education"), is fixed too. A random sample of 60 entries is compared against the PDF; any errors are fixed, the pattern looked for across all entries, and the sample repeated. The glossary's Carnegie entries describe the 2000 and 2005 editions: they are labelled historical and never shown as the definition of the app's 2021 Carnegie groups.
- **Net price period:** the concepts, `year_meaning.csv` and the terms.csv statement disagree. The COST2_NETPRICE and SFA variable titles in VARTABLE are checked for each release, and the finding is reported before the period the app shows is changed; then the four places are made to agree.
- **Concepts wording** (from the glossary): retention counts completers at schools other than four-year ones and is reported separately for full-time and part-time students; net price is the cost of attendance minus average grant and scholarship aid (loans not subtracted), with the in-state or in-district price for public schools, never "what students paid"; first-time students include those who started in the prior summer and those with college credit earned before finishing high school; for-profit schools also follow FASB standards, on a form of their own; IPEDS reports a transfer-out rate for schools whose mission includes preparing students to transfer; IPEDS reports net price by family income for students awarded federal aid; imputation states the app's own rule.
- **Concepts sources:** the comparison group cites the Data Feedback Report and CUSTOMCGIDS; the adjusted-cohort exclusions cite the Graduation Rates instructions; the Carnegie row does not cite the glossary. The six rows in Claude's own wording are approved as written.
- **Finance check list:** the similarity-1.0 rows are approved, except "Independent operations" (F1B07 is revenue; F2E101 is an expense) and "Other revenues and additions" (the public line includes additions the private lines do not). Rejected: "other expenses benefits" (F1M05 is the OPEB expense), "operation and maintenance of plant benefits" (F2E113's title does not match), and the two crossed "all other" rows (F1C195 with F3E067; F1C145 with F3E077), which are re-paired the right way round. Not paired: private "Institutional grants (funded)" alone with for-profit "Institutional grants" (it needs funded plus unfunded); public operating grants with private total grants unless a note says the public line excludes nonoperating grants such as Pell. The remaining rows below 1.0 are checked against the reported amounts (each line plays the same part in its form's totals): those that do are paired; the rest are shown to the owner.
- **Then:** load the glossary and concepts, check the dictionary's statements against the glossary, and build the explanation questions as planned.

## 2026-11-24: Part 5f built (glossary, concepts, explanation questions)

- **glossary.csv** loaded: 612 entries, edition 2025-26, read by `scripts/parse_glossary.py`. Terms come from the parse plus `docs/sources/glossary_corrections.csv` (26 corrections: your 14, and 12 more of the same two kinds found by searching every entry for the pattern); each definition is cut from the PDF's own text between its term and the next, so none is typed in. A word broken at a line end after its hyphen is joined without a space ("for-profit"). The stray "22" printed at the end of "3/2 program" is kept, as printed, with a note. The 27 Carnegie entries are marked historical and never offered.
- **concepts.csv** loaded: the 26 reviewed concepts with your wording and source fixes. The Carnegie concept now names the classifications the app's groups use (2021 basic; 2025 institutional, research and access), since R1 and R2 use the 2025 designation (B8). The imputation concept states the app's present rule: imputed figures are included as IPEDS publishes them, and not labelled.
- **Explanation questions:** four message rows in terms.csv ("explanation concept", "explanation glossary", "explanation convention", "explanation general"). Order of sources: concepts, then the glossary (with its edition, then the convention in terms.csv for the same word), then measures (definition, period, year caveat, comparability notes); a general explanation only when none of these explains the word, labelled and logged, and never shown if it holds a number.
- **Finance pairs** added to terms.csv: 32 lines completing approved pairs and 9 new pairs (item 8), 5 lines and 2 new pairs that passed the amount check (item 11), and the "all other" rows re-paired (item 9). Held for you: see the Part 5f report.

## 2026-11-24: Part 5f decisions (after the Part 5f report)

1. **Net price period:** year_meaning.csv gives COST2_NETPRICE the period "Academic year {Y-1}-{Y:yy}", to match the codebook (VARTABLE titles in all ten releases).
2. **Low-income statement:** "IPEDS reports family income only for first-time, full-time students awarded federal aid (net price by income band). For all students, the Pell share is the usual proxy." ACTS is not mentioned: its data is not in the app's releases.
3. **Finance:** F1C086 is paired for "O&M - O&M" and F1C083 for "O&M benefits"; F1C19OM is added to "Total expenses - O&M". The F2E111 + F3E111 pair is removed, and those two measures carry a note that the cost is spread to the other functions, so the line is zero. The 'different reporting forms' statement adds "which also follows FASB standards" after "for-profit institutions".
4. **Imputed figures:** a proposal for labelling them in school-level answers (where the flag comes from, the wording, how many answers would be affected, the lines it would add). Proposal only; the owner decides whether it is built in Stage 5 or 6.

## 2026-11-24: imputation labels and the reply format

- **Imputed figures:** not labelled; the proposal stays in `docs/reports/STAGE_5F_PROPOSAL_IMPUTATION.md` as a record. Imputed figures are shown as IPEDS publishes them, without a label; the imputation concept explains this. Revisit if the question log shows users confused by it.
- **Reply format:** the workaround is accepted for now: concept and glossary tags go in `topic`, the general explanation in `label`, both read only for definition questions. In Part 5g, as part of measuring, report what takes up the reply format's size (which fields, unions or lists, with numbers), and propose one restructure that frees enough room for the explanation to have its own fields and for the planned formula field. Proposal only: the format is not changed until the owner approves.

## 2026-11-25: Part 5f approved

- **Push** Part 5f after the history check.
- **Income question** (log 60.5, "Where does income data come from in IPEDS?"): the expectation is now an answer. IPEDS reports net price by family income for students awarded federal aid; the Pell share is the proxy for all students.
- **Convention sentences** in concepts.csv: approved, provided each describes what the app actually does; each is checked against a test or a dictionary row, any that does not hold is fixed, and the Carnegie sentence gets its full stop.
- **Dashes:** before a question reaches the model, en and em dashes are replaced with ordinary hyphens. This is a character cleanup, not a wording rule.
- **Then Part 5g,** with the reply-format measuring and restructure proposal. The end-of-stage runs compare the same 118 questions with Part 5e; if they stay clearly below, investigate before reporting.

## 2026-11-25: Part 5g decisions

1. **Reply-format restructure, built in Stage 5:** every "value or null" field in the reply shape is written as a value that means "none". For each of the 12 fields, "" or 0 is first confirmed never to be a real value; where it can be, a different "none" value is used. The explanation tags and the general explanation move into their own fields, out of `topic` and `label`.
2. **Years held:** only the code decides whether years are held; the model must not decline, or add notes, on that basis. Tests include the Yale "2014–15" bachelor's degrees question.
3. **Speed:** the plan's "typical questions under 5 seconds" is replaced by the owner's limits: 10 seconds a turn, 20 seconds when the AI searches. Each run reports the median turn time.
4. **Then:** explain version 2's handling of the 12 trend questions it did not answer right, build 1 and 2, run the question set twice and report. Stage 5 is pushed after the owner's review.

## 2026-11-25: Stage 5 approved

- **Push** Stage 5 after the history check.
- **Six test questions** are added, two for each thin trend gap (which years are held; earlier years kept as columns in one table; a group plus named schools), with expectations. They count from the next run.
- **Two proposals,** to be the first change order of Stage 6, before the beta: (a) listing the years a measure is held in "what data exists" answers, and answering "which years do you have?"; (b) trends from the ten releases, using earlier-year columns in one table only for years the releases do not cover. Proposals only.
- **Every scorecard** reports the score on real users' questions (those taken from version 1's log) as its own row, beside the full set, the same-118 comparison and the badly written set.
- **Then stop:** the owner reorganises the plan before Stage 6 starts.

## 2026-11-25: Stage 6 begins (Part 6.0)

- **Work order:** `docs/STAGE_6_WORK_ORDER.md`, part by part; each part stops with a report and waits.
- **Part 6.0** builds change order 1 as proposed: (a) the years held in "what data exists" answers, with figures asked for alongside offered as a button (this also covers follow-up item 31); (b) a trend reads each release's own column; earlier-year columns are used only for years before the ten releases, labelled "as reported in the 2015-16 release"; a year inside the ten releases is the figure its own release published, with no note about later revisions.
- **Review point:** the draft of the two new measures.csv columns for the earlier-year measures is shown to the owner before the build uses it.
- **"The four new trend-gap questions"** are the two on which years are held and the two on earlier-year columns; the two group-plus-schools questions wait for Part 6a.
- **Grader stages:** "6.0" is added between 5g and 6. The owner questions for items 46 and 47 (comparing and suggesting measures) are re-marked stage 7, so they count nowhere in Stage 6, including Part 6g.

## 2026-11-25: Part 6.0 draft approved

- **Earlier-year columns:** the draft is approved as it is: 430 measures in 135 families, with the new measures.csv columns `own_column` and `years_back`. A trend reads each release's own column; a year inside the ten releases is the figure its own release published.
- **GRN4G0 (grant aid recipients, all income levels, three years back):** the IPEDS codebook titles in the 2018-19 to 2021-22 releases give it the year of GRN4G1. The figures match the own column published three years earlier for 95-96% of schools (4-5% match GRN4G1), so the titles are a codebook error and the period is three years back. Noted on its row (new measures.csv column `note`, never shown to users).
- **Years no loaded release covers:** filled from the earlier-year columns of the earliest release that holds the figure, labelled "as reported in the … release": tuition and charges 2012-13 to 2014-15, net price and grant aid 2012-13 and 2013-14 (2015-16 release); other-campus charges 2018-19 and 2019-20 (2021-22 release). The "Years held" column shows those years with the same label.

## 2026-11-25: log 1.1 and follow-up item 31

- **Log 1.1** ("Which years are available for Ivy League admission rates? Compare the latest available year"): "compare the latest available year" asks for one year across the Ivies, not a trend. Its expectation becomes a scored answer. Right: the years held and the Ivy League admission rates for the latest year, both shown. Acceptable: the years held, with the latest-year comparison offered as a button (the behaviour built in Part 6.0).
- **Part 6a's proposal** adds follow-up item 31 (two requests in one message, answered together) to its three gaps: a group plus named schools, a trend that names no measure, and follow-ups that refer to schools named several turns earlier.

## 2026-11-25: Part 6.0 approved; cost of attendance

- **Part 6.0** is approved.
- **"Cost of attendance" (and "cost", "COA")** defaults to the published total price for full-time, first-time undergraduates, which all ten releases hold: the total price for in-state students living on campus (DRVCOST.CINSON; for private schools the in-state and out-of-state prices are the same). terms.csv term `cost`: a new default reading "Published total price (on campus, in-state)", with a statement saying so; the cost profile stays as a reading, no longer the default; "COA" added to the words.
- **The cost of attendance in the net price table** (COAISGS2 for public schools, COAGS2 for private, students awarded grant or scholarship aid) is a reading of its own, never the default, used only when the question asks for it specifically ("the cost used to calculate net price").
- **Then:** run the question set once (IPEDS_STAGE=6.0) and report the MIT question and any other cost question that changes; if nothing else changes, push Part 6.0 after the history check, and write Part 6a's proposal, with item 31.

## 2026-11-25: cost corrections; Part 6a proposal approved

- **The cost term is split.** "cost" keeps the cost profile (total price, tuition, net price) as its default, as before. "cost of attendance" and "COA" are their own term, defaulting to the published total price (DRVCOST.CINSON, in-state, on campus), with the two net-price-table readings used only when asked.
- **The shortlist marks a reading used only when asked** ("used only when the question asks for it specifically"), so the model sees the convention.
- **Whenever the app asks which reading of a term is meant, the term's default is always one of the options.**
- **Part 6a, approved:**
  1. A group plus named schools: a new request field, `plus_schools`; the added schools join the list even if they are outside the group or the national universe, and "Interpreted as" names them.
  2. A trend that names no measure: the previous request's measure, schools and group; with no previous measure, the app asks which figure, offering four (terms.csv `figures to offer`, approved as drafted): fall enrollment, admission rate, the bachelor's six-year graduation rate and net price.
  3. Schools named several turns earlier: the shortlist carries the last five requests, with what they carry placed first so the shortlist's limits never drop it; the prompt lists the schools named earlier; an ID kept from an earlier request by an edit is not rejected.
  4. Two requests in one message, answered together: a new reply kind, `several`.
  5. The app never says "choose an option" when no options are pending: a reply that only makes sense as an answer to options ("both", "the second") gets a short question asking what the user means (log 24.3, and the College Scorecard failure).

## 2026-11-25: Part 6a decisions after the first run; Stage 6 work order changes

- **A trend that names no figure:** the model sends it as a request with no measures and the years (one instruction line). The code decides: the previous request's figure if there is one, otherwise the four buttons. The route that read the model's decline is removed, so a decline for a figure IPEDS does not have stays a decline (log 23.1).
- **A trend with no years named** covers every release the measure is held in (the ten releases). Years from a later release's earlier-year columns are included only when the user asks for those years. terms.csv setting `trend with no years stated` (condition `releases held`, with its statement); one instruction line so a trend with no years is still read as a trend (a range of years, start 0 and end 0).
- **Replacing the comparison schools:** the school being compared (the school whose peers are used, as RIT in log 58.5) stays unless the user removes it.
- **The group's label when the schools compared are in the group** shows both counts: "{group}: 11 schools in the group; 6 reported this figure (the schools compared are not counted in the group figure)". In a trend: "{group} (the schools compared are not counted in the group figure)". Two message rows in terms.csv.
- **Data extracts move to Stage 7.** Version 1's extract builder is not carried over to version 2 in Stage 6; its absence is an approved difference from version 1. The definitions browser moves into Part 6b. (Work order and plan updated by the owner.)
- **The summary switch is removed from the sidebar** in Part 6b: the written summary is always on, as in version 1. An internal setting can turn it off for testing only, not shown to users.

## 2026-11-26: Part 6a approved; standing rules for token use

- **Added schools with nothing to add them to** (schools added, but no group, or a list of schools with none named): the app asks "Which group should {schools} be added to?", offering the shortlist's groups as buttons, instead of "Which school do you mean?". terms.csv message `add to which group`. A button lists the chosen group plus the added schools.
- **A question naming its own schools or group replaces the previous ones**, unless the user says to add them (one instruction line, for log 4.6). If it still recurs, report it to the owner rather than adding more.
- **Column headings:** when one measure is asked for at several category rows, every column names its row, the first one included (log 7.1).
- **Push Part 6a** after the full rebuild and the history check. No question-set run now; Part 6b's runs check these three changes.
- **Standing rules for token use** (added to CLAUDE.md): grades carried over only for identical answers; long jobs started, reported, and left until the owner says to continue; full logs to the untracked logs folder; read only the standing rules and the current part; one-line progress messages; each part's report written so a fresh session can start from it, with every decision in DECISIONS.md or the report.
- **Running questions in parallel:** a proposal only (`docs/reports/STAGE_6_PARALLEL_RUNS_PROPOSAL.md`).

## 2026-11-26: parallel runs; grades tied to their expectation; prompt size in reports

- **Parallel runs, approved:** the question set runs with 4 workers (conversations side by side, turns within a conversation in order, merged into one run). A call the API refuses for rate limits is retried after the wait the API gives, and each wait is recorded with the turn (`rate_waits`). `scripts/stage4_run.py --workers 4` (the default); `--workers 1` asks one question at a time.
- **At the end of each part, one of the two runs is sequential** (`--workers 1`, for the timing figures) **and the other parallel.** Each report says which run its timings come from.
- **Carry-over of grades:** each grade in `docs/stage4/review.csv` stores a fingerprint of the expectation it was judged against (`expect_fp`, every column of the expectation row). A grade is carried over only while the fingerprint still matches, as well as the answer being identical. After reviewing a run by hand: `scripts/carry_review.py --stamp <run>`. The two end-of-part runs of Part 6a (`haiku_6a_second`, `haiku_6a_third`) are stamped; expectations have not changed since they were graded.
- **Every report gives the instruction prompt's word count against the 2,500 limit** (the test `test_prompt_shows_the_shortlist_only`).

## 2026-11-26: Part 6b review point approved (the page)

- **No sidebar, as in version 1:** the model selector is on the About page and "Clear conversation" sits beside the chat box. In the Part 6b check, "sidebar open and closed" becomes "menu expanded and hidden" and "side panels open and collapsed".
- **No AI switch** (approved difference from version 1). Version 1's off mode answers with a keyword parser, which version 2 forbids.
- **The definitions browser is shown to everyone** in the "Analysis tools" panel: no extract card (Stage 7), no "Developer settings" on About. Its checkbox reads "Also search coded categories" (version 2 holds no release documentation).
- **Example questions** (Explore and "Need ideas?") are sent to the chat as if typed, through the question path. The six not yet in the question set are added. Any that fail are reported; no rules are added for them.
- **New captions and error messages** are drafted for the owner's approval before they are final.
- **A 30-second limit on each model call**, with a friendly message when it is passed.
- **"Display table"** is off by default when a chart is shown and on when there is none. The "Verified summary" popover is left out (approved difference). The topic cards and example questions live in a page content file, not in the dictionary.
- **The written summary is always on.** The page has no switch; `IPEDS_SUMMARY=0` turns it off for testing only.
- **Streamlit 1.66.0**, as in version 1, pinned in requirements.txt. **Playwright** is installed in .venv only as a development tool, listed in `requirements-dev.txt` and kept out of the hosting requirements.

## 2026-11-26: Part 6b decisions after the screenshot comparison

- **The chart takes version 1's default style** (not its formatting panel, Stage 7): a scale focused on the data, axis titles, a dash pattern per series, slanted year labels, and version 1's caption under the chart. **Bars always start at zero.** Long school names in bar charts are shown in full, not cut off.
- **Wording drafts W1 to W9 and E1 to E6 approved**, with three edits: W3 "Sonnet is slower and costs more."; W4 says questions are logged to improve the app (Part 6f makes this true on the host) and "Queries and calculations are run by the app, not by the AI"; W5 drops "not arbitrary errors".
- **Version 2's own elements approved:** the provisional warning, the data-release line, years held, statements.
- **"Average starting salary of graduates"** points to the College Scorecard through synonyms on the earnings row of `outside_ipeds.csv`. No new rule.
- **The note about counting men and women** is shown only on measures it applies to (the row that produces it, fixed in the dictionary).
- **Retries:** after a busy or failed API call, the single retry waits about 2 seconds, within the 30-second limit.
- **Checkpoint commit** before these changes.

## 2026-11-26: end of Part 6b; Stage 6 order and switch test changed

- **The gender row in comparability_breaks.csv also names the derived men's and women's measures** (DRVADM percent admitted and yield by men and women; DRVEF percent of enrollment that are women, undergraduate and graduate). A row's `tables` may name single measures (`TABLE.COLUMN`), so a total is never marked.
- **The admissions card's scope note states the test scores exactly:** SAT and ACT 25th and 75th percentile scores are held for fall 2015 to 2024, and the medians (50th percentile) from fall 2022 (checked against the ADM table in every release).
- **Part 6e (the self-contained data pipeline) moves to Stage 7.** It must be done before the next IPEDS release is added and before version 1's folder is removed. (Work order and plan updated by the owner.)
- **New order for Stage 6, to publish sooner:** after Part 6b, the Part 6f proposal; then Part 6c, built while the owner does the account steps for 6f; then the rest of 6f; then 6g.
- **The switch test also requires:** the speed limits met on the host, including the first answer after the app has been idle; the owner's own test of the hosted app, with a checklist from Claude; and a review of the hosted question log a few days after the switch.
- **Before the Part 6b push (owner's checks, 2026-11-26):** the carry-over script sends a turn whose earlier hand grade overrode the automatic grade back to a person when its answer changes (`scripts/carry_review.py`). The instructional-staff Explore example names the staff it asks for ("full-time and part-time instructional staff counts"); page wording only.

## 2026-11-26: owner's decisions on the end of Part 6b (proposals in `docs/reports/STAGE_6_B_DECISIONS.md`)

- **The faculty term's `always_ask` set to `no`: decided by the owner, not applied.** The build refuses a term that neither asks nor has a default, and no code asks for such a term. So a bare "faculty" would no longer ask. `terms.csv` is unchanged (`always_ask = yes`). The live call showed the real cause: the model picked the instructional-staff row but named no reading. A fix in the resolve step is proposed instead, awaiting the owner.
- **Log 4.6: no more instruction lines.** The model's reply was right. The code's trend-with-no-figure step (`no_measure`) kept the previous request's school and operation. A fix in that step is proposed; no change to the request's shape.
- **Expectations that name no schools or no measure:** listed with proposed values for the owner's review (`docs/reports/STAGE_6_EXPECTATION_GAPS.csv`), alongside Part 6c.

## 2026-11-26: launch first; Part 6f approved

- **Publish version 2 as soon as possible.** Everything not needed for launch moves to Stage 7 (plan section 10.4):
  - the faculty fix;
  - the log 4.6 fix;
  - the 73 expectations that name no schools or no measure;
  - the instruction review;
  - extra question-set runs;
  - the technical audit file (Part 6c builds the CSV and Excel downloads only).
- **Part 6f, approved:**
  - **Dataset:** `yul13011/ipeds-v2-data`, uploaded with `huggingface_hub` installed in `.venv` only, not in `requirements.txt`. The owner signs in.
  - **Render:** Starter instance; the disk grown to 10 GB.
  - **Spending guard:** $2 of API spend a day and 40 questions per conversation, with the two proposed messages.
  - **The log:** downloadable from About by the owner only.
- **No separate test service.** The live service is switched directly and tested straight after, with one full question-set run against the live app, the speed (including the first answer after idle) and the owner's checklist. It is switched back if needed; version 1's data stays on the disk.
- **Before the switch:** tests passing, the history check, and the push.

## 2026-11-27: the question log in a Google Sheet; the analysis tools panel hidden

- **The hosted question log is version 2's own Google Sheet**, like version 1's. It replaces the owner-only log download in About, which is removed.
  - Version 1's sheet is never touched. Version 2 reads its own setting names (`IPEDS_V2_QUESTIONS_SHEET`, `IPEDS_V2_GSHEETS_CREDENTIALS`, optional `IPEDS_V2_QUESTIONS_WORKSHEET`), never version 1's, which stay on the same Render service.
  - One row per turn: time (Eastern), conversation code, turn number, question, outcome, decline reason, operation, measures, schools or group, model, seconds, cost (the reading call; the written summary's cost, about 6% more, is in the disk log).
  - Written only when both values are set on the host, and only by the app's own log. Local runs, tests and question-set runs never write to it.
  - A failed write is noted in the host's log and the answer still shows. The disk log, written first, keeps every turn as the backup.
  - Version 1's method (`question_log.py`, background thread, quiet failure) is copied and adapted. It needs the `gspread` package: 6.2.1 and its nine supporting packages, approved by the owner on 2026-11-27 and pinned in `requirements.txt`.
  - The sheet uses version 1's service account (owner decision, 2026-11-27). The new sheet is shared with that account, and the same key goes into version 2's own setting, `IPEDS_V2_GSHEETS_CREDENTIALS`.
- **The analysis tools panel, the definitions browser included, is hidden until Stage 7.** The code is kept and turned on with `config.TOOLS_PANEL = True`. Its absence is an approved difference from version 1.

## 2026-11-27: the Render disk stays at 4 GB

- **The disk is not grown to 10 GB** (replaces that part of the 2026-11-26 Part 6f approval). The 4 GB disk holds one version's data at a time:
  - version 2: 3.27 GB;
  - version 1: 3.13 GB in 70 files.
- **At the switch,** version 1's data folder is removed through Render's Shell, after the settings are changed and before the deploy. The app is down for a few minutes until version 2 has downloaded its data (about 1 minute) and started.
- **Switching back** removes version 2's data folder (its logs are kept) and redeploys version 1.
  - Version 1 downloads its data again by itself on its first page view (`prototype/data_bootstrap.py`, from `yul13011/ipeds-data`), about 5 to 10 minutes in all.
- **`serve.py` needs no room for a second copy:** it writes the download to a `.part` file and renames it.
- **The one shared variable is `PYTHON_VERSION`:** version 2 sets 3.12.10, and switching back restores version 1's value.
- **Each later data update** (a new year, or the 2024-25 final release) removes the old copy first, with an outage of a few minutes. Steps are in `UPDATING.md`.

## 2026-11-27: four more columns in version 2's question sheet

- **Added after the first twelve, whose names and order are unchanged:**
  - `interpreted_as`: the "Interpreted as" text shown; several answers are joined with " | ";
  - `n_rows`: the rows in the answer's table;
  - `had_value`: TRUE when the table holds at least one figure, not only labels or blanks;
  - `app_version`: the deployed commit, from Render's `RENDER_GIT_COMMIT`, or `IPEDS_APP_VERSION` if set.
- **When the answer isn't a table** (a clarifying question, a decline), the three answer columns are blank.
- **A sheet whose header is the earlier twelve columns** is extended in place on first use. Its rows are kept, and a sheet with any other first row is never written over.

## 2026-11-29: change order, fields of study (CIP): defaults

Owner decisions. The four-digit series are drafted for review and not loaded yet (`docs/reports/stage6/CIP_CHANGE_ORDER_REVIEW.md`).
- **The levels added:** the four-digit CIP series, under the 38 families already in the dictionary, for degrees awarded (C_A, direct rows) and programs offered (CDEP, the sum of each series' six-digit programs, computed by code). Six-digit programs are not added for now.
- **A plain field name** means the four-digit series when one matches (economics = 45.06). A family name means the family (psychology = 42), with its series offered.
- **First majors only** (MAJORNUM = 1) by default; second majors only when asked.
- **One CIP level per figure:** the code always selects exactly one level and never adds across levels. C_A holds family, series and program rows for the same awards. Checked: in every release each level adds up exactly to the one above it, so selecting one level is all that's needed.
- **Field and award level combine:** a field breakdown at any award level, and an award-level breakdown for any field, instead of each fixed to the other's total. To be built after the draft is reviewed.
- **"Interpreted as"** names the series or family and its code, for example "Economics (CIP 45.06)".
- **CIP 2010 to 2020:** a comparability break at the 2020-21 release, so a trend across the change notes it. The row is drafted; the series that changed are listed; the crosswalk is to be added to `docs/sources`.

## 2026-11-29: CIP review approved; fields of study loaded

- **The draft series rows and synonyms are approved,** with two exceptions:
  - "biology" maps to family 26 (Biological and Biomedical Sciences), not 26.01;
  - "psychology" stays the family (42).
- **Names:**
  - The 15 series whose CIP 2010 codebook names are cut off at 80 characters, or differ only in punctuation, take the full CIP 2020 name and keep one row across the change (15.11, 16.15, 40.01, 45.05, 47.02, 47.03, 47.04, 47.06, 51.38; 04.03, 14.10, 31.01, 31.03, 50.10, 52.19).
  - The 20 real renames keep each era's own name.
- **A family's series breakdown is built from `parent` in the general breakdown step,** not from 38 named sets.
  - There is one set per table: "Degrees by series within a field" (C_A; award level and major held at their defaults, any tested value allowed) and "Programs by series within a field" (CDEP).
  - Each has `set_total = parent`. The build tests at every school that a family's series add up to the family row, at every award level and major (`breakdown_slices`).
- **New columns in `category_codes.csv`:**
  - `level` (total, family, series) and `parent` on CIPCODE rows;
  - `sum_of` on a CDEP series lists its six-digit programs, which have no rows of their own.
- **New column in `comparability_breaks.csv`:** `rows`. The CIP 2010 to 2020 break (2020-21, approved) is shown only on trends for the 69 series added, dropped or really renamed, not on unchanged series or families.
- **The crosswalk:** NCES's CIP 2010 to 2020 crosswalk is not yet in `docs/sources`. Where the six dropped series went is still to be added from it.
- **"Interpreted as"** names a field as "{label} (CIP {code})" (terms.csv message `field of study`).
- **Draft wording for approval:** "To break degrees or programs down by series, name the field, such as psychology or engineering." (terms.csv message `series needs a field`).

## 2026-11-29: doctorates, the two messages, one CIP 2020 note

- **"PhD" and "PhDs" are synonyms of the research-doctorate award level** (C_A AWLEVEL 17).
- **"doctorate", "doctorates" and "doctoral" are a term with two readings** (terms.csv `doctorate`):
  - research doctorates: the default, stated in Interpreted as;
  - professional-practice doctorates: offered as the other reading.
  - The new `always_ask` value `offer` means: use the reading chosen (or the default), and offer each other reading as a button under the answer.
  - The other reading replaces only the award level; a field of study named in the question is kept.
  - The two statements ("Doctorates here are research/scholarship doctorates, such as the PhD." and "...professional-practice doctorates, such as the MD, JD or PharmD.") are drafted wording, for review.
- **Messages approved, with "separate":**
  - "{row} was not a separate category in {year}, so there is no figure for those years."
  - the cell: "not a separate category then".
  - The "by series" message is approved as written.
- **Decision 4b is retired** (its break row set to draft, marked retired). One rule replaces it: the CIP 2020 note shows on any field, family or series, whose contents changed in 2020-21. Not on unchanged fields, and not on the all-fields total.
  - **"Contents"** are the six-digit programs a field holds (2019-20 against 2020-21 value sets): 31 of the 38 families and 133 series, counting series added or removed.
  - **11 series renamed with the same programs** carry no note under this rule: 01.99, 10.01, 12.99, 15.10, 15.14, 15.99, 30.20, 31.05, 31.99, 41.01, 47.01.

## 2026-11-30: CIP change order approved; a measure that matches one reading

- **The CIP change order is approved** as built (2026-11-29 entries above).
- **The research-doctorate statement** is now: "Doctorates are read as research/scholarship doctorates, such as the PhD. Professional-practice doctorates (MD, JD, PharmD) are offered below." The professional-practice statement is approved as written.
- **The 11 renamed-only series** carry no CIP note, as built.
- **A measure choice that matches exactly one reading of a term counts as that reading chosen** (`resolve.match_readings`, the general fix proposed for faculty in `STAGE_6_B_DECISIONS.md`): its statement and its offered readings appear.
  - Matching means the reading's measure and every part of its condition are in the measure's row. A row that matches no reading, or more than one, leaves the term as before (a bare "faculty" with no row still asks).
  - Faculty: a row of EAPCAT = 21000 is answered as instructional staff instead of asking.
  - Doctorates: a row of AWLEVEL = 17 (for example from "PhD") gets the research-doctorate statement and the professional-practice button.
  - This replaces the faculty fix listed for Stage 7.
- **Two wrong readings from the CIP run become follow-up cases** in the conversation set (`docs/reports/stage6/conversation_set_draft.csv`, C25 and C26): Big Ten plus Notre Dame read as a top-10 ranking, and the grant-aided net-price follow-up dropping the Ivy League. No instruction lines.

## 2026-12-01: the hosted database must match the deployed dictionary

- **Cause of the failed deploy:** the host reads the dictionary inside the downloaded database; it doesn't rebuild it. The fields-of-study code ran on the Nov 27 database (dataset revision b97be26), whose dictionary had no CIP series rows and no `level` column. "econ phd" was declined (no row for 45.06), and any question with a category row, such as instructional staff, crashed on the missing column.
- **Start-up check (owner decision):** `serve.py` compares each dictionary file deployed with the code (line endings ignored) with the copy the database was built from, recorded by the build in `_dictionary_state` (`text:` fingerprints). On any difference it logs the files and refuses to start.
- **Any dictionary change needs a new dataset revision before deploying** (`UPDATING.md`). New revision: 5713b16 (database and checksum in one commit; `publish_dataset.py` now retries when the connection drops).

## 2026-12-01: stability, part A step 1 (Issue 9)

- **Indexes on the large tables:** the build adds an index on year and the table's category columns (category_codes.csv) to every table of 2 million rows or more (`config.INDEX_ROWS`): completions (C_A), programs offered (CDEP) and employees by category (EAP). "CS bachelor's degrees in the past 10 years, all schools" took 93 s locally, 89 s of it reading C_A; now 0.5 s. The database grows from 3.27 GB to 3.75 GB.
- **Time limit on data queries:** 20 s per answer (`config.QUERY_SECONDS`, `IPEDS_QUERY_SECONDS`; proposed, the owner may change it). Past it the query is stopped and the user sees the terms.csv message `too slow` ("Try fewer years, a single year, or a smaller group of schools."); the request is kept, so a narrower follow-up can edit it. Logged as outcome `too_slow`.
- **Rates for named schools read only those schools:** a computed rate (for example core expenses per FTE student) read every school's counts and kept the ones asked for; it now asks only for those schools. Same figures; a six-school ten-year trend went from 13 s to 1.2 s.
- **Needs a new dataset revision** (new terms.csv row and the indexes).
- **Owner decisions on step 1 (2026-12-01):** the 20 s limit and the `too slow` wording are approved. 3.75 GB is too tight for the 4 GB disk (0.4 to 0.9 GB of margin was measured at 3.27 GB); the owner chooses between a bigger disk and smaller indexes once each index's size and a leaner set's speed are known. No full rebuild until then. The step 1 changes are published as a new dataset revision before step 4, once the disk question is settled.

## 2026-12-01: Part A step 2 decisions; indexes and disk

- **Degrees and graduates (owner convention):** "degrees" means the awards count (DRVC.BASDEG and the other award counts); "graduates" or "students who earned" means the student count (DRVC.SBASDEG and the other student counts). In grading the conversation set, the student count is accepted for a "degrees" question only when the page names the measure it used. The convention itself still has to reach the dictionary as rows (measure synonyms in `measures.csv`): proposed for step 5 with the other dictionary gaps.
- **"Universities that award research doctorates"** (convention 1, C01.4): a `school_groups.csv` row for highest degree offered including a research doctorate (HDEGOFR1 = 11 or 12), in step 5.
- **Indexes: completions (C_A) and programs offered (CDEP) only** (owner decision). EAP's index is dropped: it saved 0.1 s a year and cost 72 MB. The database is 3.60 GB. The tables are named in `config.INDEX_TABLES`, a performance setting; the columns still come from `category_codes.csv`.
- **The Render disk goes to 8 GB** (owner, 2026-12-01). With room for two copies, a new dataset revision downloads beside the old one, and the old copy is removed afterwards (`UPDATING.md`).
- **New dataset revision d6283ea1ad93994ebc8abac597d05c447da04d23** (2026-12-01): the full rebuild with the C_A and CDEP indexes, VACUUMed, 3.60 GB. Not deployed yet: it goes live with the matching code (the `too slow` message row), on the owner's push.
- **Evaluation in one file** (owner request 2026-12-01): `docs/evaluation/questions.csv`, read by every run script and grader through `scripts/evaluation.py`. Version 1's evaluation questions are copied in. The old files stay until the owner retires them; the check found no difference in questions, expectations or scores (`docs/reports/EVALUATION_CONSOLIDATION.md`).

## 2026-12-01: manual-testing questions approved; "average" of a dollar amount

- **"Average" of a dollar amount across schools (owner decision, Issue 4):** the mean per school, that is the total divided by the number of schools reporting, with N schools stated. Not the median, never a total. This is the expectation for manual:m03_endowment:1; the app's own convention still has to reach the dictionary (how group figures are combined, V3_PROPOSAL section 4.5), in step 5.
- **The 11 manual-testing rows are approved** (status `approved` in `docs/evaluation/questions.csv`) and run with the conversation set from step 3 on.
- **An old dataset revision folder is removed only after a few days of normal use** of the new one (owner), not right after the first check (`UPDATING.md`).

## 2026-12-01: questions.csv made readable (owner request)

- **Three derived columns**, refreshed by the graders after each run (`scripts/evaluation.py`, `refresh`), never edited by hand:
  - `is_correct`: 1, 0, or blank if not scored. A clarifying question is correct only where the expectation allows `clarify` (owner rule). This differs from the question-set scorecard's "right or acceptable" line, which counts every clarifying question: 145 of 159 against 152 of 159 on haiku_reading's full set.
  - `question_type`: the app's operation names, plus "+ trend"; "unclear" where no record says.
  - `failure_reason`: the reviewer's note, or the grader's findings.
- **Expected kinds in one style:** `answer|clarify|decline`, with "ask" written as "clarify", on the conversation and manual rows. The 31 question-set rows listing the kinds in another order were left as they were, to keep their grade fingerprints for carry-over.
- **The conversation grader skips conversations a run didn't include** (the approved manual rows before step 3, or a `--split` run), instead of failing them as "not run".

## 2026-12-01: the 73 finance and coverage questions approved

The owner approved the rows (status `approved` in `docs/evaluation/questions.csv`), with these decisions:
- **f17 (University of Phoenix):** cost of attendance means the total price living off campus, not with family (DRVCOST.CINSOFF). Any arrangement the page names is accepted.
- **f20 (Rutgers, then Penn State):**
  - Turn 1: asks which Rutgers campus, or states New Brunswick (186380).
  - Turn 4: the tuition share of revenue for each school, one point per year. Total revenue is acceptable if labelled.
- **f21.3:** the mean of the specific schools from turn 2, not of the whole Midwest group.
- **g17 (Ohio State new hires):** the latest release's hiring period, named on the page.
- **g22 (Valencia):** the 12-month headcount for 2023-24 beside fall 2023 enrollment.
- **g06:** Arizona State means Arizona State University Campus Immersion (104151).
- **g06 and g26.2 (non-Pell):** accepted either way:
  - the Pell rate beside the "neither" and "subsidized loan, no Pell" rates;
  - or one non-Pell rate pooled from cohort counts, if the page says how it was combined.
- **Step 5 gap list:** added to `docs/V3_PROPOSAL.md` section 4.
- **Baseline for the new rows (owner):** at the start of step 3, before anything is built, the approved new rows (finance, coverage and the 11 manual rows) are run once on the current app. The result is reported apart from the 31-conversation baseline:
  - the new rows: `scripts/conversation_run.py --name haiku_new --source finance coverage manual`;
  - a run of the 31 alone: `--source conversation`.
- **Grading a run that holds only some sources** keeps the earlier results of the rows it didn't include (`scripts/evaluation.py`, `refresh`).

## 2026-12-02: Part A step 3 proposal approved (owner), with changes

- **schools_shown = each, total or average** (owner design change). "average" is the mean per school (the total divided by the number of schools reporting), with N stated. Rates stay pooled from summed counts, as now. This replaces the proposal's "combined" and brings the mean-per-school convention (m03.1, f13, f21.3) into part P1 instead of step 5.
- **Convention 3, reworded:** a small named group in a trend shows each school; a total or average only when the user says total, overall, combined or average.
- **9.1 to 9.6 and 9.8: as recommended.**
  - The last 5 turns are shown in full and older turns one line each.
  - `edit` and `about_decline` are removed.
  - `years_shown` = one, each, sum, average or change. "Change" shows the percent change as well as the difference (9.3).
  - The convention 3 threshold is a `terms.csv` setting of 12 schools.
  - Change B's text appears under the heading, unlabelled, and is dropped if the check fails.
  - Change C runs automatically, with at most 3 extra queries, as offers only.
  - A Stop during a model call lets the call finish and discards the result.
- **9.7 subjects list:**
  - **Computer science** = 11.01 + 11.07, and "Interpreted as" names both codes. "computer science; CS" moves off 11.07.
  - **Economics** = 45.06 only. Add **"business economics"** = 52.06.
  - **Nursing** = 51.38 only. Add **"practical nursing; LPN"** = 51.39.
  - **Information technology** = family 11 minus 11.01 and 11.07 (no overlap with CS). Add **"computing; computer and information sciences"** = family 11.
  - **Finance (the major):** words "finance major; finance degrees" only.
  - No STEM row in Part A. The other draft rows are approved. Built in part P4.
- **9.9: the grader accepts the same item on another form (F1, F2, F3) as one measure,** dictionary-driven. Built before the measuring runs (P6).
- **9.10:** `clarify` is allowed for g06 and g26.2, not for f04 and f22.3.
- **9.11, in P2, as a general rule:** a multi-campus name resolves to the main campus, stated in "Interpreted as", with the other campuses offered. The main-campus mapping lives in the dictionary, listed for the owner's review.
- **9.12, in P1, each with a test:**
  - the f24 years-held bug;
  - f29 and f30, where a university system was chosen over the school;
  - m04.1, CT State missing from the Connecticut list.

## 2026-12-02: P1 approved (owner); decisions for P2

- **Chart limit: 20 schools.** Above 20, "each school" over several years shows the school-by-year table without a chart, with the total offered. The 12-school default (convention 3) stays.
- **Group membership over several years:** the latest year's members, stated on the page. Mergers stay a step 5 item.
- **Percent ratios with no counts behind them:** "average" gives the unweighted mean of the schools' percentages, labelled "unweighted average of N schools' percentages", with the school-by-school ranking offered. A pooled ratio waits for the step 5 formula field.
- **Dataset revisions:** all dictionary changes from P1 to P5 go into one new dataset revision at the end of Part A, before P6's runs.
- **P2 grading (2026-12-02):** the conversation grader compares `schools_shown` when the request gives it. A request with `group` + each school passes where the set expected the `schools` operation, as the conversation README said it would once change A added the field.

## 2026-12-02: question-set guard after P2; degrees and graduates as dictionary rows

- **Degrees and graduates** (owner decision, brought forward from step 5, in the end-of-Part-A batch): "degrees", "bachelor's degrees", "awarded" mean the awards count; "graduates", "students who earned", "completers" mean the student count. These are rows in `measures.csv` `synonyms`: DRVC.ASCDEG, BASDEG, MASDEG and the doctor's degrees for awards; DRVC.SASCDEG, SBASDEG, SMASDEG, SDOCDEG and C_C.CSTOTLT for students.
- **Regressions fixed** (P2 guard, graded by hand):
  - **Measure choice, through dictionary rows:**
    - ADM.ADMCON7 gains "test score requirements; test optional; test blind";
    - IC.DSTNUGC gains "offers distance education to undergraduates";
    - COST1.RMBRDAMT gets a plain name saying it is a combined charge only some schools use (room and board is the on-campus price);
    - the enrollment term gains "population; student population".
  - **A trend bug:** two category rows of one measure (full-time and part-time staff from one table) shared a series key, so one column was lost.
  - **Change A instruction lines,** for what the merge code used to do:
    - the school being compared stays when comparison schools are named;
    - "its peers" means school_vs_group;
    - "how has it changed since 2015" means each year;
    - a year given as an entering cohort does not carry to a figure of another kind.

## 2026-12-02: P2 guard approved (owner); decisions for P3

- **Ivy League plus MIT and Stanford trend** (`owner:o52_ivy_mit_stanford_trend`): the expectation follows convention 3, each school.
- **A school against a group on a percent with no counts behind it** (Oberlin, Howard): the group side shows the unweighted average of the schools' percentages, labelled. Built in P3.
- **P3 also covers:**
  - the conversation memory keeps the schools each answer listed (up to 25, with their tags);
  - "tell me about Stanford" asks rather than declines;
  - Georgia State joins the main-campus list if it has more than one IPEDS record;
  - the instructions stay within the 2,500-word limit by tightening existing wording.
- **P3 built (2026-12-02):** change B (`say`, `answer_about`, checked by `summary.check_say`); listed schools kept in memory (up to 25); "tell me about Stanford" asks which figure; a school against a group on a ratio uses the unweighted average; Georgia State added to the main-campus list (two IPEDS records), with the campuses offered being the schools that share the main campus's name. Instructions: 1,681 words, after a first, too-aggressive rewrite (1,202 words) lowered the 31-conversation score and was undone.

## 2026-12-02: P3 approved (owner); decisions before P4

- **Temperature:** the owner asked for temperature 0 on the reading call. Neither call sets one, so both run at the API default (1.0). Claude Haiku 5.5 and Sonnet 5.5 reject any temperature setting ("`temperature` is deprecated for this model"; trial call 2026-12-02, with and without the effort setting), so it cannot be set. No change made; run-to-run variation stays as measured. Open for the owner: lower effort, or accept the variation.
- **Dictionary rows since P1** were checked active in the local database (the fast build reported nothing changed). Not published; still in the end-of-Part-A batch.
- **Dropped scope, no merging:** when a follow-up's request drops schools of the last request, or all of its groups, and the two share a school, group or figure, the model's reading stands and the app offers to put them back ("Keep Front Range Community College in the comparison"; `terms.csv` message `keep in comparison`). A group replaced by another group is not offered (groups narrow each other). The offer is made whatever the user's words say: reading the words to decide whether the user meant to drop them would be a wording rule, and the offer costs nothing when unwanted.
- **A UNITID the user types** means that school: a school name that is a UNITID in the directory resolves to it (`resolve.typed_unitid`); the instructions tell the model to pass such a number as the school name.
- **Outside-IPEDS rows brought forward** (`outside_ipeds.csv`): student loan default rates (the existing row, with more wording and a note that the federal-loan share is not defaults), credit ratings, indirect cost rates, deferred maintenance, first-generation students, LGBTQ students. Wording and pointers drafted by Claude, for the owner to check.
- **Judging a build** (owner decision): from now on, on two runs (their average) plus the held-back third.

## 2026-12-02: before-P4 report reviewed (owner); decisions for P4

- **Temperature:** accept the run-to-run variation. Builds are judged on two runs (their average) plus the held-back third. Effort settings are not tested.
- **The keep-scope offer and typed UNITIDs:** approved as built.
- **Outside-IPEDS rows:** approved, with edits:
  - credit ratings name long-term debt and net position or total net assets as what can be shown;
  - indirect cost rates also name federal grants and contracts revenue;
  - LGBTQ points to the school's own campus climate surveys and mentions IPEDS's counts of another gender and unknown gender. These were checked in the data: EFA, EFFY, C_B, ADM and GR_GENDER have them from 2022-23.
- **P4 scope:**
  - diagnose why "bachelor's degrees" was read as all degree levels;
  - change C and the subjects list, as approved in 9.7;
  - the change B test set (`docs/evaluation/about_questions_draft.csv`) joins questions.csv as source "about";
  - runs: the "about" set on the baseline (2c6aa02) and on the current build, then two runs each of the other sets plus the held-back third.
- **Diagnosis: "bachelor's degrees" read as all six levels.** The row was on the shortlist and chosen (M1, DRVC.BASDEG), but the model also gave the T tag of the term "degrees" (reading "Degrees by level", the default). A T tag brings in every measure of its reading: that is how "cost" gives the whole cost profile (owner decision 2026-11-25), so the code is right and the tag was wrong. Fix: one instruction line, "A question naming one measure of a reading ('bachelor's degrees') gives that measure only, with no T tag". Five trial readings of C28.1 then gave no T tag (four chose BASDEG and one SBASDEG). Test: `test_keep_scope.test_a_stated_measure_with_its_terms_reading_stays_alone`.
- **Subjects (P4, as approved in 9.7):** `dictionary/subjects.csv` holds 24 approved subjects, each a set of CIP codes added together (computer science = 11.01 + 11.07). The build loads each one as a field-of-study row (level `subject`) and refuses codes that overlap or don't exist. A subject's words were taken off the series it replaces (11.07 "computer science; CS", 51.38 "nursing", 26 "biology", 45.06 "econ").
- **Change C (P4):** a "schools" question on a field of study where every school's figure is empty now looks around with at most three queries. It checks the same family's other series and family total, the other award levels, and the latest earlier year. It says what it found (wording in `terms.csv`, messages `look around …`) and offers at most three, best first. Nothing is swapped in.
- **Shortlist, found while building P4 (general step, no new convention):**
  - Category rows are judged within their own column. Before, a row had to score a quarter of the best row in the table. The subject row "Computer science" scores high enough that "Bachelor's degree" (AWLEVEL 5) fell below that bar, and the question was read as all degree levels. Now each column's best row is always kept. Test: `test_look_around.test_a_strong_subject_keeps_the_award_level_on_the_shortlist`.
  - A field of study shows its CIP codes on the shortlist, using the existing `field of study` message: "Computer science (CIP 11.01 + 11.07)" and "Computer Science (CIP 11.07)". A subject is listed before the series it adds up. Before this, the model saw two rows both named "Computer science" and chose the series 11.07 in 3 of 3 trial readings; afterwards it chose the subject in 3 of 3. Test: `test_look_around.test_a_subject_is_listed_before_its_series_with_its_codes`.
- **Instructions trimmed** to stay under 2,500 words: the year rule and the "several" rule were reworded, with no change in meaning.
- **A reading alone counts as a figure (found in the first P4 runs, general step):** after the new instruction line, the model sometimes sent a measure reading's T tag with no measure: the endowment reading for "Harvard's endowment over the last 5 years", the net price reading for "Average net price at Georgia Tech". That happened in 7 to 14 turns per run, and never before P4. The reading brings its measures in (`fill_reading`), but P3's "no figure: ask which" check ran first and asked "Which figure would you like to see over time?". Now a reading that names measures counts as a figure (`resolve.has_figure`). Test: `test_keep_scope.test_a_reading_with_no_measure_is_a_figure`. Every P4 run was repeated after this fix.
- **The reply's number check reads a year label as its two years:** "2023-24" counts as 2023 and 2024, in the reply and in the answer alike (`summary.years_spelled`). Before, a reply naming "the 2023-24 award year" was dropped when the answer showed "July 1, 2023 - June 30, 2024". Test: `test_path.Summary.test_the_number_check`.
- **Grading the "about" set (scripts only, not the app):**
  - A reply about the last answer (change B) is shown as a decline marked `about`. The grader now also counts it as kind "about".
  - The about-type follow-ups expect "about|answer": a reply, or a request that shows what was asked.
  - `{new number}` reads only the model's reply, not dictionary text on a define page.
  - The first turns now name an operation, so their measures, schools and groups are checked.
  - The grader marks graded rows "tested" (as in P3), so a later run with no `--source` includes them. P4's runs therefore name their sources.
- **C31's expected figures follow the subject:** national computer science bachelor's degrees are now 11.01 + 11.07: 88,834 in 2024-25, 38,422 in 2015-16, and 661,631 over ten years, each checked by SQL (`scripts/conversation_figures.py`). The row's note had expected this change. For a like-for-like comparison, the baseline, P2 and P3 runs were regraded on the same expectations.

## 2026-12-02: P4 approved (owner); decisions for P5

- **Prompt size:** the 2,500-word limit stays. Before P6, audit the instructions for rules that code or the dictionary can enforce after the model replies (for example, no default T reading alongside a specific row), move those out, and report the word count and any score effect (two runs).
- **bw42** ("student loan default rate at usc", answered with the federal-loan share and a note that IPEDS doesn't collect default rates): **acceptable, not right**. The better reply leads with "IPEDS doesn't collect default rates" and offers the federal-loan share.
- **b13.2:** "simple average" and "mean of the schools' percentages" are accepted wordings for an unweighted average.
- **The baseline worktree** and its database copy are removed (done 2026-12-02).
- **P5 scope:** the Stop button and the "How I got this answer" panel (as approved), plus:
  - (a) a tester link: `?tester=<code>` matching the Render setting `IPEDS_V2_TESTER_CODE` makes the session "owner" for the whole session; otherwise "user"; local sessions count as owner. The code is never logged or shown.
  - (b) question log: a short question id and a who value in each row, using the existing "who" column at the far right of the questions tab (no second column; filled rows unchanged); interpreted_as, n_rows, had_value and app_version appended at the far right.
  - (c) feedback: thumbs up/down under each answer (`st.feedback`) with an optional comment, and a "Send feedback about the app" box at the bottom of the page. Rows go to a new "feedback" tab: time, question id, who, question, interpreted_as, rating, comment, app_version. No name or email asked. Feedback rows are limited per session. Tests never write to the real sheet.

## 2026-12-02: P5 built (choices made while building, for the owner's review)

- **The question id** is 8 characters (hex), made by the page when a question or button starts, and written in every log line for that turn (`question_id`). Feedback rows carry the same id.
- **A stopped turn** shows one line in the transcript ("Stopped. Nothing from that question was kept…", `terms.csv` message `stopped`) and leaves the conversation memory as it was. Its log line has outcome `stopped`, with `outcome_before_stop` (for example `ready` when the model call finished, or `too_slow` when Stop also cut the data query that followed). A turn that ends with an error message (usage limit, model timeout) keeps the memory changes, as before P5.
- **"How I got this answer"** lines are `terms.csv` messages `trace …` (18 rows, end-of-Part-A batch). They show labels only, never table or variable names: what the search found (counts and the three closest figures), any search the model made, the reading (operation, figure, schools or group, year, schools shown, years shown), the data read (the table's title and period), whether every year asked for is in the data, the rows found, look-around, the time limit, whether the model's short note passed the number check, and the time. A decline adds "Not answered from the data: the message above says why." The page adds the steps' timings under the list.
- **Feedback limit: 20 rows per session** (`IPEDS_V2_FEEDBACK_PER_SESSION`, PROVISIONAL: the owner asked for a limit without a number). Thumbs and comments count the same. After the limit the page says thanks and sends nothing more.
- **Feedback rows:** a thumbs click sends one row (rating `up` or `down`, empty comment); a comment sends a second row with the same rating. Thumbs show under every turn that has a question id (answers and declines), not under a stopped turn. "Send feedback about the app" sends a row with an empty question id, question and rating.
- **The sheet's columns are matched by name** (both tabs). Columns a tab lacks are added at the far right, writing only the new header cells; filled cells never change. A tab whose first cell isn't `time` (or, for the questions tab, whose second isn't `conversation`) is refused, and nothing is written. The feedback tab is made on its first row if it doesn't exist.
- **The tester code** is compared in constant time, removed from the address bar on the session's first run, and never logged or shown. With no code set on the host, every session is "user".

## 2026-12-02: step 5 diagnosis approved (owner); decisions for the step 5 builds (after the end-of-Part-A deploy)

- **Order:** (2) shortlist tidying first, then (1) the codes of coded measures in the prompt and the label in "Interpreted as" (once the prompt audit has made room), then (3) named category sets, then (4) everyday words.
- **(2) Shortlist tidying:**
  - fold earlier-year copies into one entry (the release's own column);
  - keep the 134 set-up `FLAGS` admin variables off the shortlist;
  - **index the code labels (`value_labels`) in the shortlist at low weight**, so a measure is found when the user's words appear only in a code label ("test blind", "Jesuit", "quarter system"). Test it with those three and a few others, and confirm the question set doesn't drop.
- **(1) "Interpreted as"** names the exact IPEDS category and the year, for example "Test optional (IPEDS: not required for admission, but considered if submitted), fall 2024".
- **(3) Dictionary rows** for the category sets are presented one family at a time, as tables, for review before building.
- **Weighted net price:** allowed only if the weights count the same population as the net price: first-time full-time Title IV aided students, in the same band and the same year. Otherwise there is no combined figure. The label is "weighted by the number of aided first-time full-time students in each band".
- **(4) Everyday words:** only finance by function, Outcome Measures and scholarships for now. I draft them; the owner reviews them.
- **"Aged 25 and older"** = 25-39 plus 40 and over, labelled as that sum.
- **For the record (owner question):** in fall 2024 (the 2024-25 release), 7 of the 8 Ivies reported ADM.ADMCON7 = 5, "Not required for admission, but considered if submitted (Test Optional)". **Harvard reported 1, "Required to be considered for admission".**
- **Sequence:** finish Part A first (prompt audit, P6, full rebuild, publish, deploy steps), stop for review, then the step 5 builds.

## 2026-12-03: the prompt audit (owner decision 1 of the P4 review), before P6

Rules that code already enforces after the model replies, or now does, were moved out of the instructions. **1,560 → 1,396 words.** The prompt for the test question ("What was Yale's admission rate?") is **2,327**, against 2,500 (it was 2,496).

**Removed, already enforced by code:**
- "Never write SQL and never state a number from the data." The reply format has no place for either, and the check on `say` drops any number not in the last answer.
- "Only numbers from the last answer" (`say`): the check on `say` drops the note otherwise.
- "Use 'not in IPEDS' only with an O tag; never decide on your own that IPEDS lacks something." `model_decline` turns any other "not in IPEDS" into "not found". The kept line is "If nothing listed fits, use measure."
- "If only one part is outside IPEDS… return a request for the part that can be answered." `model_decline` answers the measures of a decline that names an outside topic.
- "reason and closest are for the app's log only: one short sentence each." These are log-only fields.
- "Only while SEARCHES LEFT is above 0… otherwise search_words is empty." The search loop stops at the limit and declines.
- "or chosen empty if none is open" (choose): `resolve` asks "what do you mean" when no offer is open.
- "A school must be in every group named." Group intersection is done in code.
- "comparison is one of …" (conditions): the reply format's list of allowed values.
- "Write 0 for any of start, end and last the span does not use." `year_from_wire` clears what the span doesn't use.
- "never for a question asking for figures" (C and D tags): `from_wire` keeps C and D tags for define only.

**Moved to new code:**
- **A typed UNITID wins over any tag** (`resolve_request`); before, only when the tag was empty.
- **A broad topic lists at most 15 measures** (`resolve.TOPIC_MEASURES`, define and data_exists).

**Kept, because code can't enforce it:**
- **The owner's example, "a question naming one measure of a reading gives that measure only, with no T tag".** After the reply, "bachelor's degrees" (BASDEG plus the "Degrees by level" tag; the measure alone is wanted) and "cost" (one cost measure plus the "cost profile" tag; the whole profile is wanted, an owner decision) look the same. Only the user's words tell them apart, and code doesn't read the user's words. The first attempt to move it broke four tests (the cost profile, "go back", a decline's offer), so it stays in the instructions.
- "Never decline… for the years asked; the app checks which years it holds": the model must not write a note about years.
- The `say_from` rule: code can check say_from but can't fill it.

The score effect is in the P6 runs (both runs use the audited instructions; P5 changed nothing on the question path).

## 2026-12-03: after the P6 runs, four audit removals put back (owner review of PART_A_P6.md)

- The P6 runs showed more declines after the prompt audit (51 against 38-43 in the question set). The owner put back
  the four sentences that the runs showed code cannot enforce:
  - "or chosen empty if none is open";
  - the typed UNITID line;
  - "never decide on your own that IPEDS lacks something";
  - "If only one part of the question is outside IPEDS… return a request for the part that can be answered".
  The other removals stay. The code checks added by the audit (a typed UNITID wins over a tag, a broad topic gets at
  most 15 measures, a decline with an answerable part answers it) stay as a backstop.
- "How has it changed since <year>" means every year from that year on (the P2 guard decision), never only the first
  and last year. The instructions now say so in the span list as well as under years_shown. A turn showing only the
  two end years is graded wrong (o52_coa_trend_mit in haiku_p6a and log 11 in haiku_p6b were regraded wrong).
- "Offer distance education to undergraduates" read as "undergraduates enrolled exclusively in distance education"
  stays graded wrong.
- Then one parallel run of the question set and the 31 conversations (haiku_p6r), compared with P4. If back at
  P4's level: the history check, then wait for the owner's go to push.
- Owner go, 2026-12-03: commit and push Part A. The three remaining new declines go into step 5: "confirm 151786"
  (the typed UNITID finds the school but the request has no figure), "both" (read as a question about the last answer
  instead of taking the options), and "WSU Tech…" (the search fails). `docs/outreach/` stays local (in .gitignore).

## 2026-12-03: step 5.1 built, shortlist tidying (owner order of 2026-12-02)

- **Earlier-year copies are one entry.** A measure whose `own_column` names another column (295 set-up copies: net price, tuition, aid for the two or three years before) is never listed itself; when the search finds it, or a term or table brings it, its own column is listed instead, at the better of the two scores. The request's year picks the column, as before (`resolve.own_columns`, `trend`).
- **The tables kept off the shortlist** are a `terms.csv` setting, "tables kept off the shortlist" (condition `FLAGS`): their 134 set-up measures (response status, imputation method, parent/child records) are never listed. Code still reads them where the dictionary says (the related-campus note, `parent_child_flag`).
- **Code labels are searched at low weight.** Each coded measure's codebook labels for the latest release (`value_labels`) are a third search field, counted at half a description match (`shortlist.LABEL_WEIGHT` 0.5; a name match counts 3). Missing-value codes (`special_codes.csv`) are left out, and so are columns with more than 100 labels (`LABELS_UP_TO`: counties, metro areas, systems, conferences, CIP codes), which would otherwise match every school's name.
- **"Jesuit" is not an IPEDS label.** The religious affiliation codes say "Roman Catholic" (already a school group); no label, measure or group says "Jesuit". Indexing labels cannot find it; it is a candidate for the everyday words (part 4), for the owner to decide. No rule was added.
- **Test rows:** eight one-turn conversations (`manual:st5_*`, status `approved`, expectations drafted from the owner's step 5 tests and the fall 2024 data, for the owner's review).
- **Owner review of 5.1 (2026-12-03):** approved, with the 8 st5 rows.

## 2026-12-03: step 5.2 built, codes in the prompt (owner order of 2026-12-03)

- **Two prompt limits replace the one 2,500-word limit** (owner decision 1, 2026-12-03): the instructions, strictly, at most `interpret.INSTRUCTION_WORDS` = 1,520 words (1,499 now, counted as the reports always have, on the instruction text before the operation list is filled in; 1,632 as sent), checked by `test_prompt_shows_the_shortlist_only`. The shortlist has no test on a single question: `scripts/prompt_size.py` reports, for each run, the median and 90th percentile shortlist words per model call, and flags a run whose 90th percentile passes `interpret.SHORTLIST_FLAG_90TH` = 4,000. Neither limit cuts anything while the app runs.
- **A coded school characteristic on the shortlist shows its codes** (owner decision 2, 2026-12-03: only measures with one row per school in `measures.csv` `rows_per_school`; the 49 coded columns of many-row tables, such as cohort status, survey section and line numbers, lay out the table's rows and show none) (`unit` = coded, codebook labels of the latest release, missing-value codes left out): `codes: 5 Not required for admission, but considered if submitted (Test Optional); 3 …; 1 …`. Past 15 codes (`shortlist.CODES_SHOWN`), the first 15 and "(and N more)". Codes whose labels share a word with the question come first, then the codebook's order.
- **One instruction line changed, then put back (2026-12-04):** "conditions: value is a number or one of the measure's codes" was tried in place of "a category code". In the confirming run, "Ohio State enrollment" asked which campus instead of reading the main campus; re-asked 20 times each, it answered 14 times with the new line and 19 with the old. The old line is back (the instructions are 1,497 words again), and the coded questions still answer with it.
- **"Interpreted as" names a code's IPEDS category and the year:** `where Admission test scores is "Not required for admission, but considered if submitted (Test Optional)" (IPEDS code 5, Academic year Fall 2024)`. Comparisons other than = and != are shown as before. IPEDS's wording for now (owner decision 3, 2026-12-03); everyday words first ("Test optional (IPEDS: …)") would come from part 4.
- **Grades, step 5.2 review (2026-12-03):** "How many students at Harvard are legacies?" (coverage g30) declined because IPEDS records only whether legacy status is considered, not a count: right by its note, though the conversation grader marks it a fail (it expects the policy measure on a decline). The "test blind" and legacy counts (742 and 497) count Title IV participating schools as the national universe defines them (`PSET4FLG` 1 or 3), so they are 10 and 2 higher than a count with `PSET4FLG` = 1 alone.

## 2026-12-04: PART_A_STEP5_2.md approved (owner); three decisions

1. **Codes are shown only for coded school characteristics with 15 codes or fewer** (`shortlist.CODES_UP_TO`). Longer lists (state, Carnegie classification, athletic conference, system and the like) are handled by places and groups, as before. The "(and N more)" case is dropped, and with it the ordering of codes by the question's words: codes are shown in the codebook's order.
2. **Counts keep the app's national universe:** Title IV participating means `PSET4FLG` 1 or 3 (both Title IV statuses), as the "National universe" group already defines it.
3. **"How many students at Harvard are legacies?"** (coverage g30) now expects a decline: IPEDS records whether legacy status is considered in admission (ADM.ADMCON12), not a count of legacies.
4. **Confirming run (2026-12-04, `haiku_step52d`, the final code):** the 31 conversations 52 of 83 turns (15 whole); "about" 29 of 40; the step 5 rows 7 of 8 (Harvard's middle net price bands still missing, part 3); "Ohio State enrollment" answers, and its two follow-ups pass. The first confirming run (`haiku_step52c`, with the changed instruction line) had 50, 28 and 7.

## 2026-12-04: before the step 5.1 and 5.2 commit (owner)

- **Change B's check drops a reply that names an internal shortlist tag** (G1, M3, S2, T4 and the like, as `shortlist.tag` writes them), as it drops one with a number not in the answer; the reason is logged ("internal tags in the reply: …"). Test in `tests/test_explain.py`.
- **"Did you use the main campuses?"** (about b12.2): the expectation already accepts a reply naming the campus records ("Ann Arbor|Madison|main campus"). The failing reply in the confirming runs named none of them (it said the groups were whole states, since no figure had been run), so no grading change was needed.
- **The commit includes `docs/V3_PROPOSAL.md`** (owner).

## 2026-12-04: the failed deploy of b677fe9, and a pre-push check (owner)

- **What happened:** b677fe9 (steps 5.1 and 5.2) was pushed as "code only", but 5.1 had added the "tables kept off the shortlist" row to `terms.csv`. Render's start-up check refused it (`terms.csv: differs from the copy the database was built from`); the previous deploy kept serving. Read from the published database itself (its `_dictionary_state`, by range requests): `terms.csv` is the only dictionary file that differs from revision `ee88da815f27b53ca3518db5ebfb44f076538c7b`.
- **A new dataset revision for 5.1 and 5.2:** the fast dictionary build (the build code hadn't changed since ee88da, and the local database already matched the dictionary), the full test suite, then `scripts/publish_dataset.py`: **revision `739820f9423c9599885c4a047ce7d87d65528a5a`** (sha256 d3be9aaf…), also in `dataset_revision.txt`. On Render, folder `d6283ea1…` (the revision before ee88da, not in use) is the one to remove; ee88da stays as the way back until the new one has run a few days.
- **The pre-push check (owner decision 4):** `scripts/dataset_check.py` compares the `dictionary` folder with the revision in `dataset_revision.txt`, using `serve.py`'s own comparison. It stops the push on a difference and is installed as a git pre-push hook (`--install`). See UPDATING.md, "Any dictionary change needs a new dataset revision".

## 2026-12-04: step 5.3, family 1, net price by family income (owner approval and decisions; built)

- **The set "By family income"** (`measures.csv`, `breakdown_set`; `set_kind` = `side by side`; `part_label`): the five 2023-24 bands, public (in-state) `COST2_NETPRICE.NPIS412`–`NPIS452` with total `NPIS42`, private `NPT412`–`NPT452` with total `NPT42`. Each school takes its kind's columns, as "net price" does.
- **Weights: the same students only** (decision of 2026-12-02): each band's own count of aided first-time full-time students, `COST2_FINANCIALAID.GIS4N12`–`GIS4N52` (public) and `GRN4N12`–`GRN4N52` (private), as 10 `rates.csv` weighted-average rows. The build loads a side-by-side set only if, at every school, the parts weighted by these counts give the total to the dollar: 1,800 public and 3,322 private schools, all agree.
- **1. Labels:** the exact edges in plain form: "$0–30,000", "$30,001–48,000", "$48,001–75,000", "$75,001–110,000", "over $110,000".
- **2. Ranges:** whole bands only are combined, and named; a range that cuts a band shows the overlapping bands separately, not combined, with the reason (`terms.csv` message "By family income: not combined"). The model names the parts in the request's new `breakdown.parts` and sets `breakdown.combine`; the set's shortlist line lists the parts and the rule (message "By family income: parts").
- **3. The all-incomes row is shown last.**
- **4. Partial reporting:** a blank band shows "no aided students in this band" (a band's net price is blank exactly when its count is 0); a combined figure uses reported bands only and names the ones left out.
- **5. Group figures are pooled across students** (owner convention): for each band, each school's net price weighted by its aided students in that band (the rates rows), never the mean per school, since net price is itself a per-student average. A group with both kinds of school is pooled separately for each kind (in-state public and private are different populations).
- **The number of aided students is shown beside each band** (and beside the combined and all-incomes figures).
- The set's wording (column heading, count heading, labels, notes) is in `terms.csv` message rows named "By family income: …".

## 2026-12-04: step 5.3, family 2, graduation rates by race/ethnicity, gender, and race by gender (owner approval and decisions; built)

- **How it is built (a change from the reviewed rows, for race by gender):** IPEDS publishes no graduation rate columns for race by gender, only the counts in `GR` (`GRHISPW` and the like). So every group's rate is computed from its own counts: its completers over its own adjusted cohort, at the same `GRTYPE` codes as the tested rate rows (bachelor's in 6 years 12 over 8; 150% four-year 3 over 2; two-year 30 over 29). A rate from counts whose numerator and denominator are one count column at two codes is broken down by any tested count set of that column (`resolve.rate_breakdown`). Before the build, the data check found these equal to IPEDS's published group rates (`DRVGR`) at every school (0 differences in 48,185 race and gender rates). This replaces the 22 `measures.csv` rows on `DRVGR` and the 33 `rates.csv` rows proposed: no new `rates.csv` rows are needed.
- **The sets** are the count sets of `GR`: "By race and ethnicity" (9 groups) and "By gender" (2), both already tested, and a new **"By race, ethnicity and gender"** (18 groups, `GRAIANM` … `GRNRALW`, total `GRTOTLT`), which adds up on all 47,388 rows.
- **1. Labels:** IPEDS's current category names, in `measures.csv` `part_label` on the `GR` columns ("Black or African American", "Hispanic or Latino", "Hispanic or Latino women" …).
- **2. Combining groups:** only groups the user names, pooled from counts (their completers over their cohorts) and named in the row label. For "underrepresented minorities" or a similar collective term, the set's shortlist line tells the model to ask which groups; any combined row names the groups it used.
- **3. The cohort size is shown beside every rate**, and each part below the guard (the ranking guard, 30) carries the small-cohort warning (message "GR rates: small").
- **4. The rate as today:** bachelor's in 6 years at four-year schools, 150% at two-year schools; 150% at four-year schools only when asked (the "graduation rate" readings are unchanged).
- **5. Blank part:** "no students in this group's cohort".
- The total row ("All students") is computed from the same counts as its parts, so parts and total agree (Georgia State 52.8%, where `DRVGR` rounds to 53%).
- Wording: `terms.csv` message rows "GR rates: …".

## 2026-12-04: step 5.3 report approved; two fixes; family 3, Outcome Measures by entering cohort and Pell status (owner approval and decisions; built)

- **`docs/reports/PART_A_STEP5_3.md` is approved** (families 1 and 2 as built, the measurement against 5.2).
- **Fix 1, the shortlist (side-by-side sets):** when a side-by-side set is listed, its part columns are left off the measure list (the set's line lists every part) and its totals take the first part's place (`shortlist.shortlist`). A part a conversation already uses is kept. Before: "net price at Harvard for families earning $30,000 to $110,000" showed only some private bands and the model concluded the others didn't exist (1 of 3 trials answered); after: 3 of 3.
- **Fix 2, the GR count columns are named as counts:** `measures.csv` `plain_name` "Graduation-rate cohort and completers (counts): {part_label}" on the 29 `GR` count columns that read "Graduation rates (150%): …" (the report said 47; the Pell table's counts already say "number" or "cohort", and `GRTOTLT` already had a count name). "Graduation rate for Hispanic women at Harvard": 2 of 2 trials now use the rate broken down by race and gender.
- **The net price expectations** (`st5_np_income`, `st5_np_range`) accept one total or both kinds' totals together. The conversation grader reads ` || ` in `measures` as whole alternative lists (docs/evaluation/README.md).
- **Women's colleges** (m01, turn 1): watched in the next run, no change.
- **Family 3, Outcome Measures, as built:**
  - **No new mechanism:** `resolve.rate_breakdown` also takes a rows set of the rate's category column whose total is the rate's code and which is loaded for every count the rate reads. Each part's rate is its awards over its adjusted cohort at that `OMCHRT` code (`dictionary/README.md`, rates).
  - **Sets** (`category_codes.csv`, `OM.OMCHRT`, total 50): **"By entering cohort"** (10, 20, 30, 40), **"By entering cohort and Pell status"** (11 … 42), and the existing Pell set, **renamed "By Pell status"** so "Interpreted as" reads "broken down by Pell status" (it read "broken down outcome measures by pell status"); terms.csv "near-duplicate subgroups" and a test follow the name. All three add up for every count the rates read (`OMACHRT`, `OMAWDN8`, `OMAWDN6`, `OMENRYI`, `OMENRAI`) at every school.
  - **1. Labels** (`category_codes.csv` `label`): "First-time, full-time", "First-time, part-time", "Transfer-in (non-first-time), full-time", "Transfer-in, part-time"; with Pell status: "…, Pell recipients" / "…, not Pell recipients" (the first transfer row of each set says "(non-first-time)"); "Pell recipients", "Not Pell recipients".
  - **2. Eight years by default, six only when asked:** a new `rates.csv` row "Award within six years (Outcome Measures)" (`OMAWDN6` over `OMACHRT`, code 50); the eight-year rate is unchanged.
  - **3. The cohort-by-Pell set is included.**
  - **4. "Still enrolled or enrolled elsewhere" beside each part, labelled:** a new `rates.csv` row "Still enrolled or enrolled elsewhere at eight years (Outcome Measures)", `OM.OMENRYI + OM.OMENRAI` over `OMACHRT` (students with no award from the school who are still enrolled there or enrolled at another institution). A rates.csv count may now add columns with ` + `; a school missing any of them is missing, never zero. A terms.csv message "<rate>: shown beside" names it for the eight-year rate only (IPEDS reports enrollment status at eight years), under the heading "Still enrolled or enrolled elsewhere (no award here)" ("OM rates: beside heading"). It equals IPEDS's published `OMENRTP` (rounded) on all 47,009 rows.
  - **5. The same conventions as graduation rates:** the cohort beside every rate, the small-cohort warning below the ranking guard (30), groups combined only when named (pooled from counts), "no students in this cohort" for a blank; wording in terms.csv message rows "OM rates: …".
- **The build** now removes any set (rows or columns) whose name has left the dictionary, with its tests and slices.
- **A general fix found by the measurement:** a request for a group's schools shown one by one (`schools_shown` each) under the "schools" operation declined ("Which school do you mean?") instead of listing each school of the group, as it does under group, rank and list (`resolve.schools_shown`). Seen when "Compare Ivy League admission rates in fall 2024" came back in that form, which also failed its follow-up turn. Test: `test_shown.test_one_year_each_school_of_a_group_under_the_schools_operation`.

## 2026-12-04: step 5.3, one round of fixes before publishing (owner review of PART_A_STEP5_3_FINISH.md)
- **The shortlist's per-table limit (owner order, general change):** a set-up measure scoring at least 0.8 of its table's fifth kept measure is added on top of the list, up to eight from one table (`CLOSE`, `PER_TABLE_MOST` in `path/shortlist.py`); it never takes another measure's place. Size effect over the 394 evaluation questions: measures listed 38.2 → 40.0 on average (largest unchanged at 64), rendered shortlist 2,338 → 2,379 words on average; 241 questions gained about 3 measures each. Smith's three student services are all listed; net price questions list the two totals and no band columns.
- **Women's colleges (owner order: diagnose and fix generally):** in all four 5.3 runs Haiku declined with `missing: group` and sent the full request for Mount Holyoke with the group dropped; the app turned that into "not found". The group's shortlist line and the request were the same as in 5.2. Fix in the general decline step: when the model declines for a missing group and its request names schools and measures, the app answers the named schools (operation "schools") and adds the terms.csv message "group not available, schools shown" (drafted wording, for the owner's approval).
- **Change order, OMCHRT 30–42 (transfer-in cohorts):** the first-year synonyms ("first-year; freshman; freshmen") and the statement "IPEDS counts first-time students…" are removed; each row's label starts "Transfer-in (non-first-time)"; the statement is now "Transfer-in (non-first-time) students: they entered this school with college credit earned elsewhere."
- **DRVOM Pell columns renamed (owner order):** the first-time full-time Pell and non-Pell columns (`OM1Pell…`, `OM1nPel…`, 18) have plain names ending "(first-time full-time students only)"; the same pattern was applied to the other three cohorts' Pell columns (`OM2…` "first-time part-time students only", `OM3…`/`OM4…` "transfer-in (non-first-time) full-time / part-time students only"; 54 in all), so no Pell column reads as all students. **The rename does not bring "8-year completion rate for Pell recipients at ASU" to the Outcome Measures Pell set:** the award rate is not on that question's shortlist (it ranks 81st; the 36 DRVOM Pell columns match "Pell" and "8 years" in their names). Haiku now answers 61% labelled as first-time full-time students only. Two further tries (synonyms on the rate row; the rate's set names searched as labels) did not reach it either and were taken back. Open for the owner (see the report).

## 2026-12-05: step 5.3, round 3 (owner orders after the 540550ec deploy)
- **Nothing in a request is dropped silently (owner order, general):**
  - A breakdown under the "schools" or "group" operation is applied (the operation becomes "breakdown").
  - Under an operation that shows one figure per school (rank, list, split, school beside group, count), the breakdown is named as not applied: terms.csv message "breakdown not applied".
  - Conditions now hold for every operation, not only list and count. A group is narrowed to the schools that meet them, with "{met} of {schools} schools meet the conditions." (message "conditions applied"). Named schools that don't meet them are named as left out (message "conditions left out schools").
  - Before this, a ranking with a condition ignored it, while "Interpreted as" still named it.
  - Year ranges were already declined with a reason when the operation can't show them.
- **A group with no list (owner order; wording for the owner):**
  - First time, the named schools are answered with: "IPEDS has no list of {group}, so only the schools you named are shown. To compare, name the other schools you'd like to see beside them."
  - Asked again once those schools were shown (same measures and schools as the previous answer), the offer alone, with no figure repeated: "IPEDS has no list of {group}. Name the schools you'd like to compare with {schools}, and I'll show them side by side." (message "group not available, name the schools").
  - Schools are never listed from memory.
- **Summary-to-detail link to a rate (owner order):** `detailed_measure` may name a rates.csv rate at one category code (`rate:<rate> where OMCHRT = 11`).
  - The build checks that the percent is the rate rounded to a whole number at every school.
  - A breakdown asked for on the percent uses the rate, and the set chooses the cohort.
  - The shortlist brings the rate and its sets along with the percent.
  - Linked: the Pell and non-Pell award percents at 6 and 8 years for all four entering cohorts (16 columns; the owner named the first-time full-time ones, and the other cohorts follow the same pattern). All 16 agree at every school.
  - ASU, Pell recipients, whole cohort: 63.0% (6,997).
- **Change order, the 54 transfer-in DRVOM columns (`OM3…`, `OM4…`):**
  - The first-year synonyms are removed.
  - The first-time statement is replaced with "Transfer-in (non-first-time) students: they entered this school with college credit earned elsewhere."
  - The 18 without a plain name now read "Percent of transfer-in (non-first-time) full-time / part-time students …".
- **Year rule (owner request of 2026-12-04, built now):**
  - A year that is not held is declined with an offer of the held year nearest the one asked. Before, the offer was always the latest year.
  - With no year asked, a measure IPEDS no longer collects is answered for the last year it was collected, with "{what} was last collected in {period}, so that is the latest year shown." (message "latest year held"). Before, it was declined.
  - A measure still collected already used the latest release.
- **Share of schools with a value (owner request of 2026-12-04, built now):** a count with conditions also shows "Schools that reported" and "Share of those reporting".
  - The base is the group's schools with a value for every variable the conditions read.
  - The note states the base and how many schools reported no value. Those schools are left out of the share, never counted as "no".

## 2026-12-06: step 5.3 round 3 approved and published (owner)
- **Round 3 approved: publish.** The four question-set turns lost in haiku_step53i (log 14.3, 62.3, 64.1; owner o47) are untouched by the round's changes and have varied before.
- **The measurement rule (owner decision, replaces "no drop"):** no drop on the turns a change touches; the overall score within the usual range, judged on two runs when in doubt.
- **Both women's-colleges lines approved as worded** ("group not available, schools shown" and "group not available, name the schools").
- **Turn 3 expectation changed (m01_womens_colleges turn 3):** after an offer that asks the user to name schools, "yes" gets a short question asking which schools, not an action.
  - Built to match: the offer marks itself as asking for schools.
  - A "yes" with no offer open after it gets "Which schools would you like to compare with {schools}?" (new terms.csv message "which schools").
  - Before, it got the generic "no options open" question.
- **"that group" (found in the round 3 run, fixed before publishing):** when the model's decline names no group, the two group lines say "that group" (terms.csv message).

## 2026-12-08: step 6 maintenance, fields of study (owner)
Approved from `docs/reports/STEP6_FIELDS_FINDINGS.md`, with three adjustments (owner review, 2026-12-08).
- **Change B, claims about coverage (adjustment 1):** a reply on a decline, or a reply explaining the last decline, is a claim about what IPEDS has or doesn't. It is kept only if it names its dictionary row (`say_from`), whatever its wording. Before, only a reply containing the word "IPEDS" needed one.
  - Not applied to clarifying questions.
  - Not applied to a reply about the figures of the last answer (the "about" set): those keep the number and tag checks. The rule reads which kind of reply it is, not its words.
- **Enrollment by major (item 1):**
  - New category_codes.csv column `field`: on a table that counts only some fields of study, the CIP family or series each row counts. Filled on the nine all-students rows of `EFCP` `EFCIPLEV`: 101 = 13, 201 = 14, 301 = 26, 401 = 27, 501 = 40, 601 = 52, 716 = 22.01, 816 = 51.04, 916 = 51.12. The build checks that each value is a CIP family or series row.
  - A field named on such a measure is read at its row: engineering (14, or the subject Engineering) is `EFCIPLEV` 201.
  - Any other field is declined with the new message "field not collected", which names the nine from their dictionary labels. It offers the same field, schools and years as degrees awarded (`C_A.CTOTALT`, the message row's `measure`), which "yes" carries out. This is one general rule, with no per-field rows.
  - The shortlist line of such a measure lists the fields it counts.
  - The model's request may carry a field row from another table; it is kept for this rule and otherwise dropped, as before.
  - The terms.csv statement "enrollment by major" now says four-year schools and even-numbered fall terms (checked: every EFCP school in 2024 is four-year).
- **Degrees by level for a subject (item 2):**
  - A breakdown held at a value that adds up codes (a subject; first and second majors) counts as tested when the set is tested at each of its codes.
  - A breakdown at values the build did not test is no longer declined. It is shown, with the message "breakdown parts differ" only where the parts and the total truly differ (school, year, the size and direction of the difference). The old message "breakdown does not add up", which printed `CIPCODE = S:…; MAJORNUM = 1`, is removed.
  - **Guard (adjustment 3):** the app never selects an award level the user didn't ask for. The set's own column is never held at one value: a fixed value or row on it is dropped, so the breakdown shows every level. A breakdown that can't be shown is explained, and its offer is the figure without the breakdown, never one level.
  - The look-around lists only award levels whose role is `part`, never a total ("Degrees total" and "Degrees/certificates total").
- **First and second majors (item 3):**
  - New request field `majors`: first (the default), second or both. terms.csv `majors` names the row each reads (`MAJORNUM = 1`, `2`, `1+2`). The prompt gained one line; it is 1,509 of 1,520 words.
  - New category row `C_A` `MAJORNUM` `1+2`, "First and second majors", `sum_of` 1, 2, with the new `level` value `sum`: a row the app adds up when it reads the data.
  - Labels, from the rows' statements:
    - first: "First majors only: a student's second major is not counted." (shown on every completions answer);
    - second: "Second majors only: degrees counted where this field was the student's second major.";
    - both (adjustment 2): "First and second majors: counts majors in this field, so a student with both majors in it is counted twice (rare)."
  - **The offer:** under an answer that counts first majors in one field or subject, when second majors for the same schools, years and rows would add at least 2%, the app shows "Including second majors would add N degrees (+p%). Show first and second majors?" "Yes" runs it with `majors` = both. The 2% is the terms.csv setting "second majors offer" (`added >= 2`), confirmed by the owner. There is no offer on a breakdown by field or for all fields.
  - **Guardrail:**
    - "Both" applies only within one field or subject.
    - All fields (CIP level `total`), or parts combined into one figure: first majors are kept, with "majors kept first".
    - A breakdown by field of study shows each field with both and no total, with "majors no total".
- **Second majors in C_A (verified):** in every release from 2015 to 2024; at degree levels only (associate's to doctorates), never certificates. Nationally in 2023-24 they add 4.6% to bachelor's degrees and 0.3% or less at other levels; at Yale, MIT, Harvard and UNC they add 15% to 28% to bachelor's degrees.
- **The six st6 rows in docs/evaluation/questions.csv are approved** (status `approved`).

## 2026-12-09: step 6 maintenance, second round (owner)

The owner held the runs until four fixes were in, so one run cycle measures the finished round.

- **Enrollment by major for a field it does not count (fix 1).**
  - Why it failed: the model declined on its own. It left the field out of its request, because the shortlist listed each CIP row only against the degree measures. So the app's "field not collected" check never ran, and the model's reply was dropped under Change B.
  - Fix, in the shortlist: a CIP row is also listed against any measure that counts only some fields (category_codes.csv `field`). That measure's line adds: "another field: put its R row anyway; the app explains".
  - That line is shortlist text, outside the 1,520-word instruction limit. The prompt stays at 1,509.
  - Live checks: computer science, economics and nursing each give the nine-fields message with the degrees offer (2 tries each). Engineering still answers.
- **One word, one meaning (fix 2).**
  - A question word that is part of a category row's whole name or synonym belongs to the rows whose such term is longest in that column. The column's other rows do not score on that word in the shortlist.
  - Example: "math" finds Mathematics (CIP 27.01, the reviewed choice). It no longer finds the subject "Mathematics and statistics", whose words are "math and stats". "math and stats" finds the subject.
  - Exception: a row keeps the word when the question says one of its terms in full, outside the longer term. So "full-time and part-time instructional staff" keeps both rows.
  - The rule lives in `shortlist.one_meaning`, a general step with no word list. The words themselves stay in the dictionary.
  - The conflicting rows and the other words with the same overlap are listed in the round's report.
- **Several measures with a breakdown (fix 3).**
  - Such a request is answered one page per measure, through the existing several-answers path. Before, it was answered on the first measure alone.
  - A measure with no value at all, beside one with data, becomes one line on the first page instead of a table of "no value". New terms.csv message: "measure no value".
- **The chart (fix 4).**
  - A bar chart shows every column of figures in its table, when the columns share a unit. Mixed units get no chart; the table alone is shown.
  - A row with no value keeps its place in the chart, labelled "no value".
  - Every chart has a title giving the measure, the schools or group (more than three are counted) and the period.
  - There is no chart with fewer than two figures, or for a trend with fewer than two years held.
  - One school's figures stay a table, as before.
  - Tests check the chart's points against the table's rows.
- **Two st6 rows added** (`manual:st6_net_price:1` and `:2`, status `approved`, by this owner order). Corrected the same day to the owner's own wording and figures:
  - turn 1: "Yale's net price for families earning under $30k": the $0–30,000 band, $17,633 (2023-24); the all-students $22,408 must not be shown;
  - turn 2: "how does that compare to Harvard?": Yale $17,633 beside Harvard $8,697, $0–30,000, 2023-24; the all-students $17,525 and $22,408 must not be shown.
- **The chart title (owner, same day):** the title names the measure with the rows it shows (for example the field and the major) and any fixed labels, the schools, and the period; a trend's period is its own year labels.

## 2026-12-09: step 6 maintenance, third round (owner)

- **A stated income range picks its band (the 5.3 rule).** The code already did this (6 of 6 tries). Now "Interpreted as", the table and the chart title name the band and the year whenever fewer than all bands are asked (`place_parts` puts the named bands among the fixed labels).
- **Two measures that one breakdown already covers make one page.** Net price is held twice, for private and public schools; asked by income, both give the same page. The several-measures split (fix 3) now keeps one page for measures whose plans are the same (same measure and row, breakdown and schools). Found in the st6 rerun, where the Harvard turn showed the same table twice.
- **Feedback (owner a to e):**
  - a thumb click confirms at once: "Thanks, your rating was recorded." (wording.json `feedback_rated`);
  - Send always confirms;
  - "No thanks" beside Send closes the box and keeps the rating; the box also closes when the next question is asked (it is shown only under the latest answer);
  - one rating is one record: a comment, or a changed thumb, updates the saved rating for the same question id (`Log.feedback_update`: on disk a line marked `update`, in the hosted sheet the row's cells, falling back to a new row if the row is not found);
  - duplicates so far: the local feedback file holds 2 rows, none duplicated; the hosted sheet could not be read here, but by the old code every comment sent added a second row for its question.

## 2026-12-09: step 6 maintenance, fourth round (owner, before the push)

- **A reading adds no copy of a stated measure.** A measure the user stated on a detailed table (degrees on the completions table, `C_A`) counts as the term's own summary measure (`DRVC`) stated, through `detail_links`. So a chosen reading such as "degrees: Degrees by level" adds no second copy of each level. This was the cause of every split page naming all the measures, and of the 20-second limit: seven measures × 38 fields × ten years on each page.
- **A breakdown keeps the parts asked for, never all of them.**
  - A rows breakdown (degrees by field of study) is limited to the set's own parts that the request names.
  - A named field that is not one of the set's parts (a subject or a series, such as computer science) is read as that row of each measure, and the breakdown is dropped. Computer science within degrees by field is computer science's own figures. A summary measure moves to its detailed equivalent to carry the field.
  - Two or more such fields are left as asked for now.
- **Trend columns of one measure at several rows** name their rows (the level), as one-year tables already did.
- **A subject and a single code with the same name: the subject wins, unless the question names the code** (for example "CIP 11.07").
  - Applied in the shortlist's one-word-one-meaning step, so it covers every clash without a word list.
  - The 12 clashes, all on the completions table's CIPCODE: computer science (11.07), data science (30.70), economics (45.06), education (13), engineering (14), journalism (09.04, against the subject "Communication and journalism"), mathematics and statistics (27), physical sciences (40), psychology (42), public health (51.22), social work (44.07), statistics (27.05).
  - Live check: "How many computer science bachelor's degrees did Yale award?" gave the subject (11.01 + 11.07), 150, in 5 of 5 tries.
  - The rule applies within the subject's own table only. The programs table (`CDEP`) has no subjects, so its rows are unaffected.
  - 11 of the 12 subjects are exactly one code (Economics = 45.06, Psychology = 42 …); only computer science adds two. A subject made of one code is read as that code (`resolve.one_code_subjects`), so the code's own rules, such as series within a family, still apply when the shortlist offers the subject.
  - Tests that sent the single code for a question naming the field only in words now send the subject, which is what the model is shown. The P4 test that listed 11.07 beside the subject now checks that it is not listed.
- **Yale's $0–30,000 net price confirmed by a direct query:** $17,633. It is `NPT412` (private schools; average net price, income $0–30,000, students awarded Title IV aid, 2023-24), UNITID 130794, in the 2024-25 release's `COST2_2024_NetPrice` and the slice's `COST2_NETPRICE` (year 2024). Harvard (166027) is $8,697.
- **`manual:st6_yale_cs_levels` accepts either form (owner, 2026-12-09):** operation "breakdown" (awards by level), or one column per degree level (operation "schools", six `C_A.CTOTALT` measures). The expectation lists both, as `breakdown|schools` and with the measures alternative `||`.
