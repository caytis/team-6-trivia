# Defects found during Sprint 4

| Bug | Summary | Status |
|---|---|---|
| BUG-S4-001 | Legacy leaderboard endpoints are public | Fixed (separate PR) |
| BUG-S4-002 | Quizzes with no owner can be changed or deleted by anyone | Fixed (separate PR) |
| BUG-S4-003 | No screen to edit a published quiz's questions | Limitation, not a bug; open |
| BUG-S4-004 | Leaderboard shows the current display name, not the name at play time | Design decision; open |
| BUG-S4-005 | TC-CAT-UI-004 fails on macOS | Fixed in PR #29 |

## BUG-S4-001: Legacy leaderboard API is public and exposes user ids and scores
- Steps: as a guest, GET `/api/leaderboards/` and `/api/leaderboard-entries/`.
- Expected: no unauthenticated access to user ids or scores.
- Actual: 200 with user ids and scores.
- Fix: both endpoints now require a staff account (`IsAdminUser`). Nothing in the app uses them. Tests: TC-S4-FIX-001 to 004.

## BUG-S4-002: Quizzes with no owner can be edited or deleted by anyone
- Steps: PATCH or DELETE a quiz made by a guest, from a different browser session or while signed out.
- Expected: refused. Actual: allowed, which could delete a quiz and its leaderboard.
- Fix: a quiz made by a guest now stores a creator token for the browser session that made it (`Quiz.creator_token`, migration 0012). Only that session, the owner of an owned quiz, or a staff user can change or delete it. The token is never returned by the API. Quizzes made before the fix have no token, so only staff can change them. Tests: TC-S4-FIX-005 to 012.
- Side effect: three browser cases that renamed or deleted quizzes as a stranger (TC-HIS-UI-006, TC-RT-UI-003, TC-RT-UI-004) now use a test-only route (`/__test__/quiz/<id>/`) that exists only on the disposable Playwright server.

## BUG-S4-003: No screen to edit a published quiz's questions
- A new quiz version, and so a new leaderboard, can only appear through the admin site. This is a missing feature and was not built in Sprint 4. The version rules are covered by backend cases TC-LB-API-016 to 018.

## BUG-S4-004: Leaderboard shows the current display name
- A player who renames their profile appears under the new name on old scores. The team has not decided whether this is wrong (SRS-G-041). Showing the name at play time would need the name to be stored on each attempt.

## BUG-S4-005: TC-CAT-UI-004 fails on macOS in all three browsers
- Steps: on macOS run `npx playwright test tests/ui/catalog-filters.spec.js -g "TC-CAT-UI-004"`.
- Expected: pass. Actual: fails at line 87; the grid shows "Symbols %_ & <b>Space</b>" instead of "No quizzes match", and the catalog request keeps `category=` and `difficulty=` empty.
- Cause: the case pressed ArrowDown and Enter on a `<select>`, which does not change the value on macOS.
- **Fixed in PR #29** (2026-12-06): the case now uses `selectOption`; 18 of 18 catalog cases passed in Chromium, Firefox and WebKit on macOS.
