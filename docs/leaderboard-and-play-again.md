# Leaderboard and Play again (Sprint 4)

Two features that build on saved results, history and profiles (TRIVIA-40, TRIVIA-41, TRIVIA-61):

* **Leaderboard** (follow-up to TRIVIA-43): the top scores for one quiz, using players' display names.
* **Play again** on each History entry: start a fresh attempt of a past quiz.

Neither feature adds a second history system. Both read the existing `QuizAttempt` records.

## Rules

### Leaderboard
| Rule | Behavior |
|---|---|
| Who is listed | Players with at least one **completed** attempt that was **started while signed in**, on an active account. Guest, unfinished and invalid attempts are left out. *Invalid* means a stored score below 0 or above the points possible for that quiz version. |
| One row per player | The player's **best** score for the version. A lower later score never replaces it; a better one does. |
| Quiz version | The ordered list of question IDs an attempt was played against, stored as `QuizAttempt.quiz_version` (a 12-character key). Adding or removing a question starts a new board; renaming the quiz does not. Old versions stay readable with `?version=<key>`. |
| Score shown | `best / possible`. `possible` is the number of questions in that version. Scores are always the server's saved scores (+1 per correct answer, 0 otherwise); the request cannot supply one. |
| Order | Highest score first. Equal scores share a competition rank (1, 1, 3). Ties are listed by display name (case-insensitive), then account id, so paging is stable. |
| Paging | 20 players per page by default, 50 at most (`page_size`). A tie that crosses a page boundary keeps its rank. |
| Name shown | The profile display name, or the username when it is blank (`User.shown_name`, same rules as the nav). Names are rendered with `textContent`. |
| Who may view | Anyone who may open the quiz: public quizzes, the owner's own unlisted quizzes, or an unlisted quiz opened with its share token (`share_token`). Anything else looks like a missing quiz (404). Deleted quizzes have no board; their attempts stay in History. |
| Current player | Rows for the signed-in player are flagged `is_you` and highlighted with a visible "(you)" label. The response also carries `you` (rank and score) so the player's position is known when they are on another page. |

### Display names are now public
A display name (or the username when none is saved) appears on every leaderboard of every quiz you have finished while signed in. Email addresses, credentials, answers and history are never returned. This replaces the earlier "owner only" visibility in [history-and-profile.md](history-and-profile.md). Players who do not want to be recognised should choose a display name that is not their real name before finishing a quiz.

### Play again
| Rule | Behavior |
|---|---|
| Where | A **Play again** button on each History entry and on the saved summary page. |
| What it does | Checks the quiz with `GET /api/history/<id>/play-again/` (read-only, creates nothing), then opens `quiz.html?id=<quiz>&retake=<result>`. The player presses **Start Quiz**, which uses the normal `POST /api/quiz-attempts/`. A retake is therefore a brand new attempt with fresh answers, score, timer and progress. The saved result is never reopened, changed or overwritten. |
| Current version | The retake plays the quiz as it is now. If the title or the questions changed since the saved result, the quiz page says what changed. The old result and its snapshot are unchanged. |
| Unavailable quizzes | A deleted quiz, a quiz that is no longer public (and not the player's own), or a quiz with no questions shows "Quiz deleted", "No longer published" or "No questions right now" in place of the button. If the quiz becomes unavailable while the page is open, clicking explains it (409) and keeps the list. Starting an attempt directly is refused by the server as well: unlisted quizzes need their share link and deleted quizzes do not exist. |
| Completion | Starting a retake does not add anything to History or the leaderboard. Only a **completed** retake does, as its own History entry, and it counts for the leaderboard by the rules above. |
| Repeated clicks / failures | The button is disabled while the check runs, so a double click sends one request. A failed check shows "Couldn't start the quiz. Your history is unchanged." and leaves the list and the button usable. |
| Privacy | A result that is not yours (or is unfinished) returns 404; guests get 401. |

## API

| Request | Result |
|---|---|
| `GET /api/quizzes/<id>/leaderboard/?page=&page_size=&version=&share_token=` | `{quiz:{id,title}, version, is_current_version, possible, count, page, page_size, total_pages, next_page, previous_page, results:[{rank, display_name, score, possible, is_you}], you:{rank,score,possible}\|null}`. 404 for a quiz the viewer may not open, an unknown version or a page past the end; 400 for a malformed parameter. |
| `GET /api/history/<id>/play-again/` | 200 `{playable, attempt_id, quiz_id, quiz_title, previous_title, previous_score, previous_total, current_total, quiz_changed, changes:["title"\|"questions"]}`. 409 `{detail, reason, playable:false}` when the quiz is deleted (`deleted`), not public (`not_public`) or empty (`empty`). 401 guest, 404 not your finished result. |
| `GET /api/history/` and `/api/history/<id>/` | Unchanged, plus `playable` and `unavailable_reason` on each result. |

Data change: migration `0011_quiz_attempt_version` adds `QuizAttempt.quiz_version` and backfills it from each attempt's saved question order. `POST /api/quiz-attempts/` now sets it when an attempt starts.

Code: `trivia/leaderboard_views.py`, `trivia/history_views.py` (`history_play_again`), `trivia/models.py` (`quiz_version_key`, `Quiz.version_key`). Frontend: `leaderboard.html`, `js/leaderboard.js`, `js/history.js`, `js/quiz.js`, `js/api.js`.

## TRIVIA-43: already implemented versus completed in Sprint 4

TRIVIA-43 ("View a per-quiz leaderboard based on each player's best score") is marked Done in Jira. Its status is not changed here. The audit of the repository before this work found:

**Already present**
* Models `Leaderboard` and `LeaderboardEntry` (`get_top_players`, `update_rank`), the read-only endpoints `/api/leaderboards/` and `/api/leaderboard-entries/`, serializers and admin pages. They belong to the old game-session design (`GameSession`/`Player`), which the current attempt flow does not use. Nothing writes to them, nothing in the frontend reads them, and no test covered them. They were not reused for the leaderboard.
* Reusable inputs: completed, account-linked attempts with server-calculated scores (TRIVIA-40), the display-name rules and `shown_name` fallback (TRIVIA-41), quiz visibility and share tokens, and the History paging helper.

**Completed in Sprint 4**
| Acceptance criterion | Status |
|---|---|
| 1. Reachable from a published quiz; rank, public display name, best score; back to play | Completed: `leaderboard.html`, links on the quiz page and results |
| 2. Eligible completed account-linked attempts only; one best per player per version; no abandoned or invalid; lower scores never replace | Completed: `leaderboard_views.py`, `quiz_version` (the attempt data itself already existed) |
| 3. Highest first; ties share rank; stable order; bounded server-side paging of 20 | Completed (History's paging helper reused) |
| 4. Reuse normalized display name and fallback; document it as public; update visibility docs; never expose email, credentials or answers | Completed: name rules reused, docs updated here and in `history-and-profile.md` |
| 5. Highlight current player; loading, empty, unavailable and failed states; respect visibility; server scores | Completed (server scoring and visibility rules reused) |
| 6. Tests for ties, repeats, better/worse retakes, versions, paging, names, permissions, navigation | Completed: `test_leaderboard.py` (33), `tests/ui/leaderboard-play-again.spec.js` `TC-LB-UI-001`..`007` |
| 7. Record implemented versus completed | This section |

## Tests

* Django: `python src/backend/manage.py test trivia.test_leaderboard trivia.test_play_again` (33 + 20 tests). Full backend suite: `python src/backend/manage.py test trivia` (275 tests on 2026-12-04).
* Playwright: `npx playwright test tests/ui/leaderboard-play-again.spec.js` (`TC-LB-UI-001`..`007`, `TC-RT-UI-001`..`006`, described in `tests/ui/cases.json`). Dated results are in [sprint4/evidence/leaderboard-play-again-2026-12-04.md](sprint4/evidence/leaderboard-play-again-2026-12-04.md).
* Cumulative register: `docs/sprint4/test-case-register.xlsx` (`TC-LB-API-*`, `TC-RT-API-*`, `TC-LB-UI-*`, `TC-RT-UI-*`).

## Known limits and defects found (not fixed here)

See [sprint4/leaderboard-play-again-defects.md](sprint4/leaderboard-play-again-defects.md) for the write-up of each defect.

* The old `/api/leaderboards/` and `/api/leaderboard-entries/` endpoints were readable by anyone (BUG-S4-001). They are now limited to staff.
* A quiz created by a guest could be renamed or deleted by anyone with its id (BUG-S4-002). It now belongs to the browser session that made it (`Quiz.creator_token`). Guest quizzes made before this fix can only be changed by staff.
* There is no screen for editing a published quiz's questions, so a new quiz version can only appear through the admin site. The version rules are covered by the Django tests, not by a browser test.
* A player's name appears under the display name they have **now**, not the one they had when they played.

## Reproducible demo
1. Register two accounts in two browsers (or one normal and one private window). Give the first a display name on **Profile**.
2. Both play **UI Mixed Trivia** (or any quiz) to the end; let the second answer fewer questions correctly.
3. On the quiz page choose **View leaderboard**: ranks, display names and `score / possible` appear; the signed-in player's row says "(you)".
4. Finish the quiz again with a worse score, then a better one, and reload the leaderboard: the best score stays, then updates.
5. Open **History**, choose **Play again** on an entry, press **Start Quiz**, finish it, and check that History now has two entries and the first one is unchanged.
6. As the quiz owner set the quiz to **Unlisted** (My Quizzes) and reload History in the other account: the entry says "No longer published".
