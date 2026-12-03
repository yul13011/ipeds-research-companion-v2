# Part A, P2: change A (remembering the conversation) and the main-campus rule

Date: 2026-12-02. Built to the approved proposal and the owner's P1 review. **Not committed. Not deployed.** The dictionary changes wait for the single dataset revision at the end of Part A. Stop for review before P3.

## What was built

### P1 adjustments (owner decisions 2026-12-02)

- **Above 20 schools:** asking for each school over several years shows the school-by-year table without a chart. The page says so, and offers the total for the group as a button. It is no longer a decline.
- **Percent ratios with no counts behind them** (for example tuition share of revenue): "average" gives the unweighted mean of the schools' percentages. It is labelled "(unweighted average of N schools' percentages)" and offers "Each school's figure, ranked".
- **Offers made by different steps now add up.** Before, a later step overwrote an earlier step's offers.

### Change A

| Part | What changed |
| --- | --- |
| **What the model sees** (`path/interpret.py`, `conversation()`) | A CONVERSATION section: the last 5 turns in full (the user's words, the complete request behind the answer in this question's tags, and what the app did, with "Interpreted as" or its message cut to 200 characters). Older turns get one line each. Then OFFERS OPEN, numbered. This replaces PREVIOUS REQUEST, SCHOOLS NAMED EARLIER and PENDING OPTIONS. |
| **Memory** (`path/answer.py`, `remember()`) | Each turn is stored in `state["memory"]` in that short form, with the request **as the model wrote it**. When code changes the request (for example a group shown school by school, or a system answered through its parent record), the plan carries the change but the memory keeps the original. That way the next turn copies something sensible; this was found in the first P2 run (C02.2). |
| **Complete requests** (`path/request.py`, `path/resolve.py`) | The `edit` kind and its list of changes are gone from the reply format. `apply_edit`, the edit branches in resolve, and the "use the previous figure" half of `no_measure` are removed. A trend that names no figure, with none in the conversation, still asks which figure. |
| **Offers as one list** (`resolve.open_offers()`) | The options of a clarifying question, the buttons under an answer, and a decline's "instead", numbered in one list. "Yes", "do that" or "the second one" returns `choose` with the number, and code runs exactly that stored request. With nothing open, "yes" gets "what do you mean?". |
| **Instructions** | The edit, back, "SCHOOLS NAMED EARLIER" and pending-options rules are replaced by: write a follow-up in full, copying from the last REQUEST; scope kept or widened (conventions 4 and 7); choose from OFFERS OPEN; `schools_shown` and `years_shown` with their words. **1,690 words** (1,713 before; the limit is 2,500). |
| **Reply format** | 6,460 characters (6,680 before). Accepted by the API: `scripts/reply_format_size.py`, then a trial call on Haiku and on Sonnet. |
| **Kept until P3** | `about_decline` ("why not?", "where?", "instead?") stays until change B replaces it, so nothing is lost in between. |

### The main-campus rule (9.11)

- **The rule:** a school written as a name several campuses share resolves to its main campus.
  - "Interpreted as" says so: `"Rutgers" is read as Rutgers University-New Brunswick, the main campus; the other campuses are offered below.`
  - Up to 3 other campuses are offered as buttons, from the school search for the same name.
- **Where it lives:** `school_nicknames.csv`, new kind `main campus`, explained in `dictionary/README.md`, and `resolve.main_campus()`.
- **Existing behaviour unchanged:** the 9 "system or school" names (UNC, Texas A&M, University of Texas, Minnesota, Wisconsin, Colorado, Illinois, Tennessee) still ask "the system or the school?". The 4 ambiguous abbreviations (BU, U of M, WSU, OSU) still go to the picker.

**Mappings for your review: 40 rows.** Five existing rows changed kind: `penn state` (was alias), and `umich`, `uw madison`, `umass`, `georgia tech` (were picker phrases). Remove any row you don't want and the name goes back to the picker.

| Name | Main campus (UNITID) |
| --- | --- |
| umich, university of michigan | University of Michigan-Ann Arbor (170976) |
| uw madison | University of Wisconsin-Madison (240444) |
| umass, university of massachusetts | University of Massachusetts-Amherst (166629) |
| georgia tech | Georgia Institute of Technology-Main Campus (139755) |
| penn state, pennsylvania state university | Pennsylvania State University-Main Campus (214777) |
| ohio state, ohio state university | Ohio State University-Main Campus (204796) |
| purdue, purdue university | Purdue University-Main Campus (243780) |
| uva, university of virginia | University of Virginia-Main Campus (234076) |
| rutgers, rutgers university | Rutgers University-New Brunswick (186380) |
| arizona state, arizona state university, asu | Arizona State University Campus Immersion (104151) |
| university of maryland | University of Maryland-College Park (163286) |
| indiana university | Indiana University-Bloomington (151351) |
| university of washington | University of Washington-Seattle Campus (236948) |
| university of missouri, mizzou | University of Missouri-Columbia (178396) |
| university of nebraska | University of Nebraska-Lincoln (181464) |
| university of south carolina | University of South Carolina-Columbia (218663) |
| university of hawaii | University of Hawaii at Manoa (141574) |
| university of pittsburgh, pitt | University of Pittsburgh-Pittsburgh Campus (215293) |
| university of cincinnati | University of Cincinnati-Main Campus (201885) |
| ohio university | Ohio University-Main Campus (204857) |
| oklahoma state university | Oklahoma State University-Main Campus (207388) |
| university of new mexico | University of New Mexico-Main Campus (187985) |
| new mexico state university | New Mexico State University-Main Campus (188030) |
| eastern new mexico university | Eastern New Mexico University-Main Campus (187648) |
| university of new hampshire | University of New Hampshire-Main Campus (183044) |
| university of akron | University of Akron Main Campus (200800) |
| bowling green state university | Bowling Green State University-Main Campus (201441) |
| wright state university | Wright State University-Main Campus (206604) |
| southern arkansas university | Southern Arkansas University Main Campus (107983) |

The rows from university of cincinnati down came from the directory: every "…-Main Campus" school whose base name other schools share.

## Dictionary rows added in P2 (in the batch for the end-of-Part-A revision)

- **`terms.csv`:**
  - "too many schools", reworded for the table without a chart;
  - "total offer";
  - "ranking offer";
  - "main campus";
  - "named schools label".
- **`school_nicknames.csv`:** 40 `main campus` rows.

## Tests

- **New:**
  - `tests/test_memory.py`, 8 tests: memory in short form; the prompt shows the conversation in tags and the offers open, with older turns on one line each; "yes" runs exactly the stored offer; "yes" with nothing open asks; a decline's "instead" is an offer; every main-campus row points to a school of that name; Rutgers reads as New Brunswick with Newark offered; the memory keeps the request as the model wrote it.
  - `tests/test_shown.py`, two tests: the over-20 table with no chart and the total offered; the unweighted average of a ratio.
- **Changed for change A:** the tests of the removed merge code (`apply_edit`, edit while options are open, edit while the picker is open, go back, "now for Texas", adding a school, a trend that takes the previous figure, the decline then follow-up). Each is now a complete request, or was removed where it only tested the merge.
  - The two saved replies for "add Northeastern" were rewritten as complete requests. The live one keeps what the model wrote then.
  - The Penn State test now expects the main campus with the others offered.
  - The AI-search test uses "Wazzu" (Washington State), because "Mizzou" now has a nickname row.
- **Full suite:** 461 tests, all pass. That run was before the last memory fix; `test_memory`, `test_shown` and `test_conversations` were rerun after it and pass.

## Measured (Haiku, 4 workers, trial call first)

All conversation runs below are graded with today's expectations and grader. That includes the two clarify allowances and the m04.1 correction from P1, and one grader change made in P2: a request that says `schools_shown` is graded on it, so `group` + each school is accepted where the set expected the `schools` operation. Before it, C02 and C28.2 failed on that alone. That is why the new rows' baseline reads 31 rather than 30.

| Set | Baseline | P2 first run | **P2 after the memory fix** |
| --- | --- | --- | --- |
| 31 conversations, turns | 46 / 83 | 46 / 83 | **49 / 83** (13 / 31 conversations) |
| … held back | 18 / 27 | 18 / 27 | 18 / 27 |
| New rows, turns | 31 / 84 | 29 / 84 | **31 / 84** (22 / 66 conversations) |
| Question set, right or acceptable (`IPEDS_STAGE=6`, first run) | 152 / 159 | 155 / 159, with 47 turns awaiting a manual grade | not rerun |
| Badly written set | 55 / 56 | 50 / 56 | not rerun |
| Median turn (31 conversations) | 9.9 s | 8.2 s | 8.4 s |
| Cost per turn | $0.0013 | $0.0016 | $0.0013 |

**After the fix:** C02 turns 1 to 3, C28 and C30 turns 3 and 4 pass on their requests and their pages. The remaining gains wait on P3 (explanations and offers), P4 (look-around and the subjects list) and the step 5 dictionary rows. Run-to-run variation is about ±3 turns on each set (C01, C06, C13, C21 moved both ways between the two P2 runs).

**What the first run showed** (and what was fixed before the second):
- **The model uses the new parts as intended.**
  - C28 now passes completely: combined → each school → combined.
  - C29 writes total + each year → sum → average → each year, exactly as the conversation asks.
  - C30 turn 5 (each school's five-year sum) passes.
- **C29 and C30 still fail on their figures.** The model reads "bachelor's degrees" as the student count (DRVC.SBASDEG) rather than the degrees count (BASDEG): for example 80,467 students summed against 81,442 degrees. That is your degrees/graduates convention, still to become dictionary rows in step 5. It isn't a change A problem.
- **C02.2-3 failed** because the memory held the code-changed request. Fixed: the memory keeps the model's own request.
- **C30.3 failed** because the figure for named schools taken together was labelled with their names, so the grader read it as each school. Fixed: it is labelled "The 3 schools named, taken together", with the names in the statement.
- **Lost turns:** C01.1, C01.3, C05.6, C10.4, C15.1 and C31.2-3 passed or failed differently from the baseline, through different measure choices, the kind of variation runs show. C31 splits "CS bachelor's" into two measures, as in step 2.
- **The question-set guard needs your manual review.**
  - 47 turns changed reading, so their grades couldn't be carried. 27 identical readings were carried (`scripts/carry_review.py`).
  - Of the badly written set's 6 wrong readings:
    - three are the main-campus rule answering directly where the app used to ask, with a different measure chosen (bw16 "penn state undergrads" read as total enrollment; bw23 "uw madison room and board" read as one room-and-board item instead of the on-campus price; bw29 "frcc how many students");
    - bw04 is the same reading as before, previously graded acceptable by hand;
    - bw30 and bw41 are a different kind of reply.
  - This is the full manual review planned for P6. I haven't done it now, to save tokens.
- **The recorded results** in `questions.csv` were put back to the baseline runs after grading (`haiku_reading`, `haiku`, `haiku_new`), so the "before" stays visible until P6.

## Line counts

- Question path (`path/`): about 4,420 lines.
  - Change A removed the merge code (about 80 lines) and added the conversation section, memory, open offers, the main-campus step and the "as written" memory.
- Instructions: 1,690 words.

## Open points for your review

1. **The 40 main-campus mappings** (table above).
2. **The question-set guard:** the 6 badly written wrong readings and 47 unreviewed turns need the manual review, planned for P6. Do you want it sooner?
3. **The degrees/graduates convention** (step 5) is now what keeps C29 and C30 from passing. Bringing it forward, as dictionary synonym rows, would let them pass.
