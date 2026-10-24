# Sprint 2 boundary value analysis

Planned sprint: 2. Owner: **unassigned until team planning**. Request source: transcript 27:12–28:14, as supplied in the task. The named LocalUVU feedback/milestone documents and appendices are not available here; no independently verified quotation or additional limit is inferred from them.

Only tests and reporting artifacts were added for this correction; application code, schema and validation rules were not changed.

## Confirmed limits before expectations

| Selected limit | Supported boundary and source | Cases / inputs |
|---|---|---|
| Quiz title length | 1–255 characters for non-whitespace input: `QuizBuilderSerializer.title` disallows blank and sets max_length=255; `Quiz.title` has max_length=255 and blank=False. Existing QA cases TC-S1-028/029 document mandatory title and maximum length. | TC-S2-BVA-T1–T6: 0, 1, 2, 254, 255, 256 characters |
| Question points in quiz builder | Minimum 1: `NewQuestionSerializer.points(min_value=1)`. No explicit application maximum is specified there; do not turn a database integer capacity into an invented product maximum. | TC-S2-BVA-P1–P3: 0, 1, 2 |
| Correct option index | 0 through N−1: `NewQuestionSerializer.correct_index(min_value=0)` and `validate` rejects index >= option count. Fixture uses exactly three nonblank options, so maximum is 2. | TC-S2-BVA-I1–I5: −1, 0, 1, 2, 3 |
| CLI quiz selection (blocked candidate) | 1 through N inclusive: `Command.choose_quiz`. Fixture planned for N=4. The command cannot import because it references removed `UserAnswer`. | TC-S2-BVA-Q1: 0, 1, 2, 3, 4, 5; all inputs remain unexecuted |

The title's lower outside value is length 0; negative string length is not applicable. ASCII non-whitespace characters isolate length from trimming/blank validation. Numeric points has no selected maximum, so upper-bound cases are N/A rather than guessed. For the three-option index range, 1 is immediately inside both endpoints. These are selected limits, not an exhaustive inventory of all fields/UI controls. CLI selection limits do not apply to current HTTP quiz IDs.

## Application validation versus database constraints

T/P/I cases call real serializer validation without persistence (stage: Unit). They establish application validation only. In particular, the points minimum is a serializer rule, not a declared database CHECK constraint.

TC-S2-BVA-M1 calls `Quiz.full_clean()` at title length 256 and confirms a title validation error. TC-S2-BVA-M2 directly saves and reloads a 256-character title on SQLite and confirms it is retained. Both are classified Integration because their fixtures interact with the real ORM/database. Django's ordinary save does not call full_clean automatically. Thus a model max_length declaration must not be reported as proof of database rejection. The SQLite result is characterization, not a newly discovered violation of a documented database requirement. MySQL behavior was not measured and may depend on SQL mode; these results make no MySQL enforcement claim.

## Execution and reporting

The existing [test register](../sprint-2-test-case-register.xlsx) now has a **Boundary cases** sheet with the same 15-column reporting structure: individual IDs, descriptions, requirement/source, date, inputs, expected and actual outputs, result, technique, stage, execution method, classification basis, original classification, notes/linked defects, and source location. Historical sheets and shared strings were preserved byte-for-byte. New rows use current execution labels rather than calling these historical results.

Execution date: 2026-10-24 (Asia/Manila). Environment: Python 3.14.5, Django 5.2.18, DRF 3.18.3, disposable in-memory SQLite database. No hosted service or production data used.

```sh
.venv/bin/python src/backend/manage.py test trivia.test_boundaries --verbosity=2
```

Result: **16 tests passed** (14 serializer boundary inputs and 2 model/database cases). Technique: boundary value analysis. [Raw execution evidence](evidence/boundaries.txt) records each ID and result. [Test source](../../src/backend/trivia/test_boundaries.py) contains independently executed parameter cases; rerun with the same command.

CLI blocker reproduction:

```sh
.venv/bin/python src/backend/manage.py test trivia.management.commands.play_quiz --verbosity=2
```

Result: import error before boundary inputs could execute; [evidence](evidence/quiz-selection-blocker.txt). Q1 is **Blocked**, not Passed or an executed boundary failure. Linked defect: existing **BUG-S2-001**, the removed-UserAnswer schema/legacy-code incompatibility already tracked in [bugs.csv](bugs.csv). No duplicate defect was created. No new defects were identified by the executed cases, so no defect counts or historical metrics were changed. CLI repair and production-MySQL boundary checks remain unperformed; neither was required to change application behavior for this task.
