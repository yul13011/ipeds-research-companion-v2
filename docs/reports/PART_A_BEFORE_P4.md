# Part A: the five items before P4

Date: 2026-12-02. **Not committed. Not deployed.** P4 has not been started yet (see the last section).

| Item | Result |
| --- | --- |
| 1. Temperature | Neither the reading call nor the summary call sets a temperature, so both run at the API default (1.0). **It can't be set to 0:** Claude Haiku 5.5 and Sonnet 5.5 refuse any temperature value ("`temperature` is deprecated for this model"). A trial call checked this with and without the effort setting, at a fraction of a cent. No code was changed and no variation runs were made. Your call: accept the run-to-run variation (now judged on two runs plus the held-back third), or try a lower effort setting. |
| 2. Dictionary rows since P1 | Active locally. The fast build reported "nothing changed", and the database holds 42 main-campus rows, both Georgia State rows and the P2/P3 message rows. Not published. |
| 3. Dropped scope | No merging. When a follow-up's request drops schools of the last request, or all of its groups, and the two turns share a school, a group or a figure, the model's reading stands. The app adds an offer to put them back: "Keep Ivy League in the comparison" (`terms.csv` message `keep in comparison`). A group replaced by a different group is not offered, because groups narrow each other. **The offer is made whatever the user's words say:** reading the words to tell whether the user meant to drop them would be a wording rule, and an unwanted offer costs nothing. |
| 3. Typed UNITID | A school name that is a UNITID in the directory resolves to that school (`resolve.typed_unitid`). One instruction line tells the model to pass a typed six-digit number as the school name. A number that is not a UNITID goes to the picker, as any name does. |
| 4. Outside-IPEDS rows | `outside_ipeds.csv`: the loan default row is widened ("student loan default rate", "cohort default rate"; it now notes that the federal-loan share is not defaults). New rows: credit ratings, indirect cost rates, deferred maintenance, first-generation students, LGBTQ students. **I drafted the wording and pointers; please check them.** The LGBTQ row has no pointer. |
| 5. Judging rule | Recorded in `DECISIONS.md`: each build is judged on two runs (the average) plus the held-back third. |

## Tests

- New: `tests/test_keep_scope.py`, 4 tests, all passing: a dropped group offered back and taking the offer; a dropped school offered back; no offer on an unrelated question; a typed UNITID, valid and not valid.
- Full suite after these changes: 477 tests, all pass (`logs/tests_prep4.log`).

## P4: not started

The work stopped at the usage limit, after reading the dictionary build (`build/build_dictionary.py`, `build/changes.py`) and `fetch.Data.parts_of`. The planned design:

- **The subjects table.** `dictionary/subjects.csv` joins `TABLES`. The build adds each approved row to `dict_category_codes` as table C_A, column CIPCODE, level `subject`, with `sum_of` holding its codes, and `in_latest` set.
  - `LEVELS` gains `subject`.
  - `fetch.Data.parts_of` also reads level `subject`.
  - The build refuses a code nested in another code of the same row.
  - A change to `subjects.csv` must also mark the C_A rows as changed in `changes.update`.
- **Change C**, then the runs: two runs of each set plus the held-back third, then the P4 report.
