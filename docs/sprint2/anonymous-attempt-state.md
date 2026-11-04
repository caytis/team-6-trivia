# Anonymous quiz-attempt state and answer persistence

**Story:** TRIVIA Sprint 2 — anonymous attempt state (planning remains unassigned)  
**Implementation snapshot:** 2026-10-26  
**Status:** Code and tests added; runtime verification blocked in this environment because Django and Django REST Framework are not installed and package network access was unavailable. Do not mark complete until the commands below pass.

## Implemented service contract

- `POST /api/quiz-attempts/` starts a guest attempt. A random owner capability is stored in the Django session and on the attempt; no registered `User` is required. The server snapshots question IDs in ID order and stores the current position and start/deadline fields.
- `POST /api/quiz-responses/` accepts only the attempt's current question. It validates option IDs against that question, normalizes true/false values, and normalizes free-response text by collapsing whitespace and applying Unicode case-folding. The server computes correctness and score; submitted `is_correct`, `points_awarded`, and similar client values are ignored.
- A unique database constraint protects each attempt/question pair. An exact retry returns the existing record without moving the position or scoring again; a different second answer conflicts.
- Attempts and result lookups are scoped to the owner capability in the browser's Django session. A different browser session receives not-found behavior for another guest's attempt, even if it guesses the numeric ID.
- `POST /api/quiz-attempts/{id}/complete/` is idempotent, persists one result row per quiz question, and records unanswered questions explicitly. `GET /api/quiz-attempts/{id}/result/` returns the ordered per-question summary only to the owning session.
- The public quiz-play payload and legacy question-check route no longer disclose correctness before submission. The legacy check route returns a validation error and directs callers to the attempt-backed response endpoint. The old public `/api/answers/` listing is disabled because its legacy serializer includes correctness flags.
- Score follows the existing Sprint 1 test-plan formula `correct - wrong`: submitted correct answers contribute `+1`, wrong answers `-1`; timeout and unanswered rows contribute `0`. Question `points` remains a question/display attribute, not a multiplier in this formula.
- The existing nullable `GameSession.host` remains optional. The guest attempt path does not create or require the custom `User`, `Player`, or multiplayer `GameSession` relationship.

## Timer and product decisions — do not infer approval

The attempt schema stores `question_started_at`, `question_deadline`, and `attempt_deadline`. Quiz-level `time_limit_seconds` creates a server-side attempt deadline. A submission received at or after an active deadline is deterministically recorded as `TIMED_OUT`, not graded, and receives zero points. When an attempt is completed before its deadline, missing answers are `UNANSWERED` and receive zero points. These are the current implementation defaults and need product-owner confirmation through TRIVIA-16/TRIVIA-17 before the story is considered fully accepted.

The prompt does not provide an approved SRS decision for session expiry or restart. Current technical behavior is:

- The owner capability lives in the Django session. If that session cookie/state expires or is cleared, the old attempt is no longer accessible through the public API; its ORM rows are retained rather than silently deleted.
- Starting again creates a separate attempt with its own order and response records. It does not resume or overwrite the old attempt.
- There is no automatic retention cleanup in this change. Retention duration, resume-vs-restart UX, whether expired attempts are marked abandoned, and timeout/unanswered scoring must be confirmed in TRIVIA-16/TRIVIA-17 and copied into the SRS by the requirements owner. No claim is made that these are already approved product requirements.

## Migration and data safety

Apply the additive migration using the normal deployment flow:

```bash
docker compose exec web python manage.py migrate
```

The migration adds attempt ownership/state/deadline fields and response status fields, and changes `points_awarded` to a signed integer so negative scores can be persisted. It does not drop existing tables or reset the database. Existing attempts created before this change have no owner token and will not be exposed through the new public API; their database rows are retained. Take a database backup before applying any schema migration to a non-disposable environment.

## Test register extension (TRIVIA-7)

These cases were added to `trivia.test_anonymous_attempt_state` and related tests. **Execution outcome is pending** until run against the current project environment; test IDs are not historical pass claims.

| Test ID | Type / stage | Inputs | Expected result | Current outcome |
|---|---|---|---|---|
| TC-S2-ATT-006 | Integration / authorization | Two independent API clients, each with a guest attempt; guest B requests guest A's ID | B cannot read or submit to A's attempt; A's rows remain unchanged | Not run — runtime dependencies unavailable |
| TC-S2-ATT-007 | Integration / state validation | Submit the second question before the first | HTTP 409; no response or position change | Not run — runtime dependencies unavailable |
| TC-S2-ATT-008 | Integration / idempotency | Submit a correct choice twice, including forged client score/correctness fields | One row, one position advance, server-derived score; retry returns saved result | Not run — runtime dependencies unavailable |
| TC-S2-ATT-009 | Integration / validation and scoring | Invalid option then valid wrong option | Invalid option rejected; wrong response contributes -1 | Not run — runtime dependencies unavailable |
| TC-S2-ATT-010 | Unit/integration / free response | Mixed-case accepted answer with extra internal and surrounding whitespace | Whitespace collapsed and case-folded; supported answer graded correctly | Not run — runtime dependencies unavailable |
| TC-S2-ATT-011 | Integration / completion | Answer one question and complete twice | Same completed attempt; each quiz question has a persisted summary row; later answer rejected | Not run — runtime dependencies unavailable |
| TC-S2-ATT-012 | Integration / timeout | Set server attempt deadline in the past, then submit | Stored `TIMED_OUT` response, zero score, no answer-key reveal | Not run — runtime dependencies unavailable |
| TC-S2-ATT-013 | Integration / disclosure | Request play payload and legacy check endpoint before submitting | Play payload contains no correctness fields; legacy check does not grade or reveal | Not run — runtime dependencies unavailable |
| TC-S2-ATT-014 | Integration / session expiry | Clear the session and request the previous attempt; start a new attempt | Old attempt inaccessible but retained; new attempt is distinct | Added; not run — runtime dependencies unavailable |
| TC-S2-ATT-015 | Integration / retry integrity | Submit one answer, then retry the same question with a different answer | HTTP 409; saved response, score, and position remain unchanged | Added; not run — runtime dependencies unavailable |

The executable free-response test uses `"  BLUE   "` and expects stored `"blue"`.

## Reproducible verification

Run from the repository root with Docker Compose up and the current dependency image built:

```bash
docker compose exec web python manage.py check
docker compose exec web python manage.py makemigrations --check --dry-run
docker compose exec web python manage.py migrate --check
docker compose exec web python manage.py test trivia.test_anonymous_attempt_state trivia.test_quiz_attempts trivia.test_sprint2 --verbosity=2
docker compose exec web python manage.py test trivia --verbosity=2
```

Record the execution date, Python/Django/DRF versions, database backend, command exit status, each test ID's actual result, and any defect/retest in `docs/sprint2/bugs.csv` following TRIVIA-11. Browser verification across Chrome, Firefox, and Edge is not part of this backend-only change and remains outstanding for the owning UI stories.
