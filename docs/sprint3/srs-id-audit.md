# SRS requirement-ID audit (Sprint 3)

Correction for Sprint 2 feedback "SRS numbering" (Grade 2-5, -5; parent TRIVIA-45).

- Source (unchanged, as submitted): `docs/sprint2/Trivia_Game_Document_Updated.docx`
- Corrected copy: `docs/sprint3/Trivia_Game_Document_Updated.docx`, section 4 (Software requirements specification)

## What changed

- Each requirement now starts with its ID in bold: `SRS-C-001 [essential][build] statement`
  (was `[essential] statement [build][SRS-C-001]`). Each ID is also a Word bookmark (`SRS_C_001`) for Ctrl+G navigation.
- Requirements are ordered numerically within each family. Sections 4.1 to 4.3 stay functional and 4.4 nonfunctional.
- The format description in section 4 and the intro to section 4.5 were updated, and two rows were added to the 4.5 change table.
- No requirement text, priority, build status or ID changed (verified by script: all 71 statements identical before and after).
  IDs are stable, so no old-to-new mapping is needed and no test, diagram, backlog or traceability reference needed updating.

## Audit results

| Family | Section | Requirements | Highest ID | Duplicates | Gaps | Order as submitted |
|---|---|---|---|---|---|---|
| SRS-C | 4.1 Quiz Creation | 23 | 023 | none | none | 1, 9, 8, 11, 10, 7, 19, 23, 20, 14, 2, 3, 16, 4, 12, 21, 5, 15, 6, 22, 13, 17, 18 |
| SRS-P | 4.2 Quiz Publishing | 11 | 011 | none | none | 5, 1, 11, 2, 3, 4, 6, 7, 8, 9, 10 |
| SRS-G | 4.3 Gameplay | 25 | 025 | none | none | 1, 13, 2, 3, 4, 5, 18, 6, 14, 17, 19, 20, 7, 25, 8, 9, 15, 10, 16, 11, 21, 22, 23, 24, 12 |
| SRS-Q | 4.4 System Qualities (nonfunctional) | 12 | 012 | none | none | 1, 2, 3, 4, 5, 8, 6, 7, 9, 10, 12, 11 |

- Total requirement IDs: 71. References to IDs elsewhere in the document: 116; references to undefined IDs: none.
- Intentional gaps: none.
- Retired IDs: `SRS-1` to `SRS-4`, the Sprint 1 section-level labels used by TC-S1-028 to TC-S1-037
  (SRS-1 → SRS-C, SRS-2 → SRS-P, SRS-3 → SRS-G, SRS-4 → SRS-Q). `docs/sprint1_testing_plan.md` keeps them as
  dated history; the live test docstring in `src/backend/trivia/tests.py` now cites the current IDs.

## Old Sprint 1 test labels → current requirement IDs

| Test case | Sprint 1 label | Current IDs |
|---|---|---|
| TC-S1-028 Title is mandatory and validated | SRS-1 | SRS-C-001, SRS-C-008 |
| TC-S1-029 Title max length enforced | SRS-1 | SRS-C-008, SRS-C-011 |
| TC-S1-030 Multiple choice: >= 2 options, 1 correct | SRS-1 | SRS-C-003, SRS-C-004 |
| TC-S1-031 Appears in list of playable quizzes | SRS-2 | SRS-P-005 |
| TC-S1-032 Guest can play without an account | SRS-3 | SRS-G-001 |
| TC-S1-033 Accepts submitted answer | SRS-3 | SRS-G-006 |
| TC-S1-034 Reveals correct answer after submit | SRS-3 | SRS-G-007 |
| TC-S1-035 Calculates and displays final score | SRS-3 | SRS-G-009, SRS-G-010 |
| TC-S1-036 Question transition under 1 second | SRS-4 | SRS-Q-001 |
| TC-S1-037 50 concurrent sessions without lag | SRS-4 | SRS-Q-005, SRS-Q-008 |
