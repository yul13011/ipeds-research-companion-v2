# Conversation test set: draft for owner review

Drafted by Claude in chat, Nov 27, 2026, from the owner's six problem conversations and 18 conversations from version 1's question log. 24 conversations, 61 turns. File: `conversation_set_draft.csv`.

## How to read it

Each row is one turn. The expected request is written in plain words with IPEDS codes where known; Claude Code maps it to the request format and fills in school IDs that are given only as names.

- **expect:** answer, ask, decline with offer, decline with pointer, partial answer, or "ask or answer" where either is acceptable.
- **kept:** the part stays as it was in the previous turn.
- **must_show / must_not:** what the page must and must not show. Graded on the page, not only on codes.
- **owner_check:** a convention the owner must decide before the row is final.

## Conventions (all seven approved by the owner as recommended, Nov 29, 2026)

1. **"PhD-granting / PhD-enrolling universities" (C01 turn 4):** highest degree offered includes a research doctorate (HD.HDEGOFR1 = 11 or 12), or Carnegie R1 and R2? Recommended: the highest-degree definition, labelled "Universities that award research doctorates (N schools)".
2. **A national or group "average" rate (C01 turn 4):** pooled from summed counts, as NCES does, rather than a mean of school rates. Recommended: pooled, stated in the answer.
3. **A small named group in a trend (C02):** a member-list group of up to about 12 schools shows each school; a combined figure only when the user says average, overall, combined or total. Recommended: yes.
4. **Scope after a follow-up (C03 turn 2):** "2 year colleges in New York" after a question about public 2-year colleges keeps public 2-year. Recommended: keep the previous scope and state it.
5. **"Expenditures per student FTE" (C05 turn 6):** default to core expenses per FTE, or instruction expenses per FTE, or ask. Recommended: ask, offering both.
6. **A question with no place (C06 turn 1):** national universe, latest year, stated. Recommended: yes.
7. **"All public 2-year colleges" after "other Colorado community colleges" (C07 turn 2):** Colorado, or national? Recommended: national, since the user widened it, stated.

## Not in this set

Chart formatting beyond one decline (Stage 7), data extracts (Stage 7). About a third of these conversations should be held back from the example bank and used only for testing.

## Added 2026-11-30 (owner decision)

C25 and C26 come from two wrong readings in the CIP run (`haiku_cip`): the Big Ten plus Notre Dame read as a top-10 ranking (10 of 19 schools shown), and the grant-aided net-price follow-up dropping the Ivy League comparison. Each has a follow-up turn. No instruction lines were added for them. 26 conversations, 65 turns.
