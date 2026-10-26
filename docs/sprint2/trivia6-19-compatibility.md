# TRIVIA-6 / TRIVIA-19 schema compatibility recovery

## Scope

This change restores the legacy `UserAnswer` import and the fields required by the terminal gameplay flow while preserving the current quiz-builder model hierarchy. It adds `QuizAttempt` and `QuizResponse` for anonymous gameplay, a forward-only migration, admin views, and API endpoints used by the browser quiz flow.

## Schema changes

- `Quiz.category` is nullable and uses `SET_NULL`, so legacy quiz records without categories can load and deleting a category does not delete its quizzes.
- `Question` gets safe defaults for question type and difficulty.
- `Choice.question` points to the base `Question` model and has an `is_correct` flag. A data migration backfills the flag from existing `MultipleChoiceQuestion.correct_option` references, and current quiz creation keeps the flag aligned going forward.
- `GameSession` has optional `host` and `quiz`, plus `player_name` and `score`, for anonymous/legacy session compatibility.
- `UserAnswer` restores the legacy session/question/choice record.
- `QuizAttempt` and `QuizResponse` persist browser and CLI attempts, submitted answers, grading results, and points. One response per attempt/question is enforced by a database constraint.
- Quiz attempts protect their quiz and responses protect their question, avoiding silent deletion of recorded attempts when deleting source quiz data.

## API contract

- `POST /api/quiz-attempts/` with `quiz` and optional `player_name` starts an anonymous attempt.
- `POST /api/quiz-responses/` with `attempt`, `question`, and `answer_text` validates that the question belongs to the attempt's quiz, grades the answer server-side, and persists it. Duplicate answers and cross-quiz question IDs are rejected.
- `POST /api/quiz-attempts/<id>/complete/` marks the attempt complete and persists the total awarded points.
- Anonymous attempt endpoints accept writes only; they do not expose list/retrieve endpoints for other players' attempts.

## Migration and data safety

Apply the migration with `python src/backend/manage.py migrate` or `docker compose exec web python manage.py migrate`. This is an additive/altering migration and does not drop tables or intentionally delete existing rows. Back up a non-disposable database before applying schema migrations. Do **not** use `docker compose down -v` unless you explicitly intend to delete the Docker database volume.

The new `QuizResponse` and `QuizAttempt` tables start empty; old records are not fabricated or automatically backfilled into them. Existing `Choice` rows remain linked to the same question IDs when their foreign key is moved from the subtype table to the base `Question` table.

## Verification record

Test IDs added in `src/backend/trivia/test_quiz_attempts.py`:

- `TC-S2-ATT-001` — anonymous attempt creation and persisted correct multiple-choice response.
- `TC-S2-ATT-002` — rejects a question belonging to another quiz.
- `TC-S2-ATT-003` — rejects duplicate answers to one question in the same attempt.
- `TC-S2-ATT-004` — CLI gameplay persists a completed attempt, response, and compatibility session answer.
- `TC-S2-ATT-005` — public choice listing does not expose the correctness flag.

The IDs are recorded in the test method docstrings, this report, and the `Regression cases` sheet of `docs/sprint-2-test-case-register.xlsx`. The cases are marked Blocked rather than Pass because runtime execution has not occurred. Runtime verification is **blocked in the current execution environment** because Django/DRF are not installed and package installation failed due to unavailable network/DNS. Environment observed: Python 3.13.5, Node.js 22.16.0 (confirm exact values in the execution logs before publishing if the runtime reports otherwise). `python -m compileall -q src/backend` and `node --check src/frontend/js/api.js && node --check src/frontend/js/quiz.js` passed; these are syntax-only checks, not substitutes for Django checks, migration checks, tests, MySQL execution, or browser tests.

Required next verification after dependencies are available:

```bash
python src/backend/manage.py check
python src/backend/manage.py makemigrations --check --dry-run
python src/backend/manage.py migrate --plan
python src/backend/manage.py test trivia.test_quiz_attempts trivia.test_sprint2 trivia.test_boundaries --verbosity=2
python src/backend/manage.py test trivia --verbosity=2
```

Then run the Docker/MySQL migration and browser Playwright suite. Record exact versions and outputs in dated evidence. `BUG-S2-001` in `docs/sprint2/bugs.csv` should remain open until the full legacy suite is executed; do not treat syntax compilation as a retest pass. Browser and accessibility stories are not marked complete by this change alone.
