# Quiz history and profile (Backlog User Stories 2 and profile)

Status: implemented (Nov 13, 2026). Builds on the single identity from `docs/accounts.md`. Guest browsing and play are unchanged.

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
| GET | `/api/auth/profile/` | `{user}` for the signed-in user (401 for guests) |
| PATCH | `/api/auth/profile/` | Update `display_name`; 400 `{errors:{display_name:[msg]}}`; requires `X-CSRFToken` |

**Approved fields and visibility**

| Field | Editable | Visible to |
|---|---|---|
| username | no | owner (and as the public name in existing quiz-owner displays, and on leaderboards when no display name is saved) |
| email | no | owner only |
| display name | yes | owner (nav and Profile page) **and everyone who can open a quiz leaderboard** (public since Sprint 4; see [leaderboard-and-play-again.md](leaderboard-and-play-again.md)). When blank, the username is shown there instead |
| password data | never returned | nobody |

* Display name rules: NFKC, trimmed, internal whitespace collapsed, 2-40 characters, no control characters. Blank stored value falls back to the username (`shown_name`), which covers all existing accounts.
* The server always acts on the signed-in profile; no id is accepted from the client. Text is rendered with `textContent`. Saving an unchanged value writes nothing, so retries create no duplicates.
* Sprint 4: the display name (or the username when blank) is now shown publicly on quiz leaderboards. Email, credentials, answers and history stay private. Players who do not want to be recognised should pick a display name that is not their real name.

UI: `profile.html`. Readable field errors, preserved input, a "Saved." confirmation, and a double-submit guard.

## Out of scope
Avatars, password change, email change, public profiles, deleting history. Per-quiz leaderboards and Play again on History entries were added in Sprint 4: see [leaderboard-and-play-again.md](leaderboard-and-play-again.md).

## Tests
Django: `python src/backend/manage.py test trivia.test_history trivia.test_profile` (36 tests; full suite 197). Playwright: `tests/ui/history-profile.spec.js`, IDs `TC-HIS-UI-001`..`007` and `TC-PRO-UI-001`..`006` (described in `tests/ui/cases.json`).
