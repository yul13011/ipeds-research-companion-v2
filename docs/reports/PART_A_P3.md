# Part A, P3: change B, the listed schools in memory, and the P2-review items

Date: 2026-12-02. **Not committed. Not deployed** (the dictionary rows are in the end-of-Part-A batch). Stop for review before P4.

## Full test suite before P3 (owner request)

466 tests, 1 failure. A test checks the phrase "the app checks which years it holds", which my P2-guard trim had shortened. The wording was put back in P3.

## What was built

| Part | What |
| --- | --- |
| **Change B** | The reply format gains `say` (at most two sentences) and `say_from` (the O, C or D tags a claim rests on). `about_decline` is replaced by `answer_about`: a question about the last answer or decline ("is that a total?", "why not?", "where can I find that?"). |
| The check (`summary.check_say`) | Every number in `say` must be in the last answer or this one. A tag in `say_from` must be on the shortlist. A sentence mentioning IPEDS must name its dictionary row in `say_from`. |
| When it passes | For `answer_about`, the text is the reply. Otherwise it shows above the answer or decline, unlabelled (`page/components.py`). |
| When it fails | Dropped and logged (`say_dropped`, with the reason). The page shows the code's own message: the last decline's message, or "The last answer showed: …" with its "Interpreted as". "What can you show instead?" is `choose`, running the decline's offer. |
| **Listed schools** in memory | Each turn keeps the schools its answer listed (up to 25, `answer.LISTED`). The last turn's schools go on the shortlist, and the prompt shows them as `LISTED: S3 …` tags. The instructions point "those", "their average" and "which of those" at them. |
| **"Tell me about Stanford" asks** | A school or group named with no figure gets "which figure?", with the figures from `terms.csv` `figures to offer`. This happens whether the model writes a request with no measure or declines it as not a data question. An unclear school name still goes to the picker. |
| **School against a group, on a ratio** | For a percent with no counts behind it (Oberlin's tuition share against Ohio Arts & Sciences colleges), the group side shows the unweighted average of the schools' percentages, labelled, with the ranking offered (owner decision 2026-12-02). |
| **Georgia State** | Two IPEDS records (139940 and Perimeter College 244437), so "georgia state" and "georgia state university" were added to the main-campus list. The campuses offered beside a main campus are now the schools sharing its own name (so Georgia State offers Perimeter College, not other "Georgia … State" schools). |
| Dictionary rows (batch) | `terms.csv` message "about fallback"; `school_nicknames.csv` two Georgia State rows. |

## The instructions and the word limit

- **First attempt (`haiku_p3`): too aggressive.** To make room I rewrote the whole instruction text down to 1,202 words, and the 31 conversations fell from 51 to 42 of 83. The compression dropped guidance the model relied on. For example, "a trend with no figure: kind request, measures empty, with the years" lost its first and last parts, and C22 began to decline.
- **What was kept (`haiku_p3b`):** the P2-fix wording, plus only the P3 rules (`answer_about`, `say`, LISTED, a school with no figure). To make room I tightened three verbose passages without changing their meaning: the search rule, the define (C and D) rule, and the schools rule.
- **Instructions: 1,681 words.** The prompt-size test (instructions plus a shortlist, under 2,500) passes.

## Reruns (Haiku, 4 workers, trial call first)

| Set | Baseline | P2 (memory fix) | P2 guard fixes | **P3** |
| --- | --- | --- | --- | --- |
| 31 conversations, turns | 46 / 83 | 49 / 83 | 51 / 83 | **46 / 83** (15 / 31 conversations) |
| … held back | 18 / 27 | 18 / 27 | 20 / 27 | **21 / 27** (7 / 10) |
| New rows, turns | 31 / 84 | 31 / 84 | not rerun | **28 / 84** |
| Badly written set (right or acceptable, by hand) | 55 / 56 | 50 / 56 (first P2 run, ungraded) | 56 / 56 | **55 / 56** |
| Median turn (31 conversations) | 9.9 s | 8.4 s | 9.8 s | 10.0 s |
| Cost per turn (31 conversations) | $0.0013 | $0.0013 | $0.0013 | $0.0013 |

**What moved between the P2-guard run and P3:**
- **Lost:**
  - C28.1-3: "bachelor's degrees" read as all six degree levels.
  - C01.1: completions by level instead of DRVC.
  - C01.6-7: the Ivy-plus question asked "which group" and then declined.
  - C05.1: asked which graduation rate.
  - C14.1: a school picker for the women's colleges.
  - C15.1: a sum instead of each year.
- **Gained:** C06.2, C09.5, C10.2, C13.2, and two held-back conversations.
- **Run-to-run variation:** two runs of the same build differed by up to 5 turns in P2, and the held-back third moved the other way from the total here. On these numbers P3 neither helps nor hurts the 31 conversations measurably. Change B mainly affects the wording of answers about the last answer and of declines, and the grader checks few of those.
- **Badly written set:** bw42 "student loan default rate at usc" now answers with the share awarded federal loans instead of saying default rates aren't in IPEDS. That is a wrong reading; the model picked a nearby measure. The other four flagged turns show the baseline's page, or the same figures.

### Did the listed schools fix the five "scope dropped" turns?

**No.** None of the five is a "those" reference to listed schools:

| Turn | What still happens | Why the listed schools don't help |
| --- | --- | --- |
| C07.2 "All public 2-year colleges. Graduation rate." | FRCC dropped; a group figure only | The scope is FRCC beside a widened group. The model drops the school when it widens the group. |
| C26.2 grant-aided net price, 2023-24 | The Ivy League comparison dropped; two net-price measures | The model keeps only Yale. |
| C25.1-2 Big Ten plus Notre Dame | A group figure or ranking, with EFA instead of DRVEF | Operation and measure choice, not memory. |
| C15.2 "confirm 151786" | Declined | A UNITID typed by the user isn't read as a school. |

These are the model not copying the whole scope, and measure choice. Neither is fixed by more memory.

## Tests

- **New:** `tests/test_explain.py`, 7 tests:
  - the check (numbers, unknown tags, IPEDS claims);
  - `answer_about`, kept and dropped, with the fallback message and the log;
  - `say` shown above an answer;
  - listed schools kept as tags (the largest Ivy checked against SQL);
  - "tell me about Stanford" asks, by request and by decline;
  - Oberlin against Ohio Arts & Sciences colleges gives the unweighted average;
  - Georgia State reads as its main campus with Perimeter offered.
- **Updated:** the why/where/instead test (now `answer_about` and `choose`); the decline helper; an unclear school in a decline still goes to the picker.
- **Full suite:** 473 tests, all pass, with the final instructions.
- **Recorded results** in `questions.csv` were put back on the baseline runs after grading.

## Line counts

- Question path: 4,502 lines (+84 since P2): change B, listed schools, no figure, other campuses, the ratio against a group.
- Instructions: 1,681 words.

## For your review

1. **The overall picture after P3:** change A and B work as designed on the turns they target. The 31-conversation score is now limited mostly by two things:
   - (a) the model not copying the whole scope (C07.2, C26.2, C05.4-5);
   - (b) measure choice (C28 "bachelor's degrees" as all levels, C25, C26, finance forms).

   P4 (change C and the subjects list) addresses some measure-choice cases (CS, field codes). Scope copying may need a code check. For example: when a follow-up's request names fewer schools or groups than the last one and the user didn't say to drop them, keep them? That is a merge rule again, though. Your call.
2. **bw42:** a decline for something outside IPEDS became a nearby-measure answer. It's worth a dictionary row ("default rate" → outside IPEDS) in step 5, or now.
3. **Run-to-run variation (±5 turns on 83)** is now larger than most single changes. For the P6 decision, two runs per build (as the cadence rule has it) and the held-back third are the fairer measure.
