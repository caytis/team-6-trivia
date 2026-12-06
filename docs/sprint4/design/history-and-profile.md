# Quiz history and profile (Backlog User Stories 2 and profile)

Source reviewed 2026-12-05, revision `4196be80500312da27571f426f1254e812ff11a1`. History and display-name profile editing are implemented in this checkout. Builds on the single identity from `docs/accounts.md`. Guest browsing and play are unchanged.

## Quiz history
* **Linking policy.** An attempt is linked to an account (`QuizAttempt.user`) only when it is started while signed in. Guest attempts, attempts started as a guest and finished after sign-in, and attempts that existed before migration `0009` stay unlinked and never appear in anyone's history.
* **Listed:** only the signed-in user's *completed* attempts. In-progress and abandoned attempts are never shown.
* **Ordering:** `-completed_at, -id` (stable for tied timestamps). Default page size 20, bounded 1-50 (`?page=`, `?page_size=`). Bad values return 400, an out-of-range page 404.
* **Points:** earned = attempt score (+1 per correct answer); possible = number of questions in the attempt; percent = rounded earned/possible, or null when possible is 0.
* **Snapshots (edit/delete policy).** The attempt stores `quiz_title`; each response stores `question_text`, `question_type` and `correct_answer_text` when it is recorded. Migration `0009` backfills these for existing rows. `QuizAttempt.quiz` and `QuizResponse.question` are now `SET_NULL`, so deleting a quiz no longer fails and the saved result remains. Deleted items show "(quiz deleted)" or "Question text is no longer available." instead of blank or wrong data.
* **Privacy:** another user's, incomplete or missing attempt id returns 404; guests get 401.

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/history/` | Paged list: `count, page, page_size, total_pages, next_page, previous_page, results[]` |
| GET | `/api/history/<id>/` | Read-only summary with `responses[]` (position, prompt, your answer, status, correct answer, points) |

UI: `history.html` (`?attempt=ID&page=N`). Loading, error and "Try again" states; empty state links to Browse; the pager is keyboard operable.

## Profile
| Method | Path | Purpose |
|---|---|---|
| GET | `/api/auth/profile/` | `{user, statistics}` for the signed-in user (401 for guests) |
| PATCH | `/api/auth/profile/` | Update `display_name`; 400 `{errors:{display_name:[msg]}}`; requires `X-CSRFToken` |

**Approved fields and visibility**

| Field | Editable | Visible to |
|---|---|---|
| username | no | owner (and as the public name in existing quiz-owner displays) |
| email | no | owner only |
| display name | yes | owner only (nav and Profile page) |
| password data | never returned | nobody |

* Display name rules: NFKC, trimmed, internal whitespace collapsed, 2-40 characters, no control characters. Blank stored value falls back to the username (`shown_name`), which covers all existing accounts.
* The server always acts on the signed-in profile; no id is accepted from the client. Text is rendered with `textContent`. Saving an unchanged value writes nothing, so retries create no duplicates.
* Team to confirm: whether display name should later replace the username in public displays.

UI: `profile.html`. Readable field errors, preserved input, a "Saved." confirmation, and a double-submit guard.

## Out of scope
Avatars, password-change UI, email change, public profiles, deleting history, profile-statistics UI and retake controls on history entries are absent from this checkout. Play Again exists on the current quiz-results page and starts a fresh attempt; it is not a history-entry control.

## Tests
Django: `python src/backend/manage.py test trivia.test_history trivia.test_profile` (historical count: 36 tests; full suite then 197; not rerun for this documentation update). Playwright: `tests/ui/history-profile.spec.js`, IDs `TC-HIS-UI-001`..`007` and `TC-PRO-UI-001`..`006` (described in `tests/ui/cases.json`).

## Saved-history statistics (Sprint 4)

`GET /api/auth/profile/` now returns `{user, statistics}`; `PATCH` still returns `{user}`. `statistics` contains `attempt_count`, `scored_attempt_count`, `average_percent` (integer or null), and `best_categories` (array of `{id, name, attempt_count, average_percent}`). The authenticated session selects the profile; query parameters do not select a user or page, and the response is private/no-store.

- All account-linked completed attempts count, including retakes; guests and incomplete attempts do not. Percentage = 100 × saved score / possible, where possible is the saved question-order length or, for legacy empty orders, saved response count. One point per correct answer (not configured question point weights). Zero possible counts toward attempts only. Average is the arithmetic mean of unrounded attempt percentages, rounded to the nearest whole percent (ties to even).
- `QuizAttemptViewSet.create` saves `category_snapshot` (category ID and name at start). Migration `0012` deliberately leaves earlier snapshots null; no reconstruction from current quiz category. Deleted or moved quizzes and deleted categories retain known snapshots. Null/unknown/uncategorized snapshots never enter category ranking, but eligible attempts remain in overall totals. The schema supports one category per quiz, not multiple. Categories group by saved ID; label is the latest scored attempt's saved name, so a later rename without a new completed attempt does not change history. Ties are determined by exact unrounded means; all tied categories and their scored attempt counts are returned.
- New users get 0, null, and an empty category array. The Profile UI shows unavailable values and Browse quizzes, hides statistics during loading or failures, and offers the existing retry. Reload reflects new completed attempts. Text uses `textContent`.

Implementation: `src/backend/trivia/profile_stats.py::profile_statistics`, `auth_views.py::profile_view`, `views.py::QuizAttemptViewSet.create`, `models.py::QuizAttempt`, and `src/frontend/js/profile.js`. Tests: `trivia.test_profile_statistics`, `tests/ui/history-profile.spec.js` (TC-STAT-UI-001..003). See `docs/sprint4/profile-patterns-verification.md` for run status and demo.
