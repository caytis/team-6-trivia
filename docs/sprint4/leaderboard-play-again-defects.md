# Defects found during Sprint 4 (one Jira Bug each; Bug 5 is fixed in PR #29)

Jira tickets could not be created from the sandbox. Paste each block into a new Bug.

## Bug 1: Legacy leaderboard API is public and exposes user ids and scores
- Steps: as a guest, GET `/api/leaderboards/` and `/api/leaderboard-entries/`.
- Expected: no unauthenticated access to user ids or scores.
- Actual: 200 with user ids and scores.
- Note: the new quiz leaderboard does not use these endpoints.

## Bug 2: Quizzes with no owner can be edited or deleted by anyone
- Steps: PATCH or DELETE an ownerless quiz while signed out.
- Expected: 401/403. Actual: allowed.

## Bug 3: No UI to edit questions
- New quiz versions (and so new leaderboards) can only come from the admin site.

## Bug 4: Leaderboard shows the player's current display name
- A renamed player appears under the new name on old scores. Not decided whether this is wrong; confirm the intent.

## Bug 5: TC-CAT-UI-004 fails on macOS in all three browsers
- Steps: on macOS run `npx playwright test tests/ui/catalog-filters.spec.js -g "TC-CAT-UI-004"`.
- Expected: pass. Actual: fails at line 87; the grid shows "Symbols %_ & <b>Space</b>" instead of "No quizzes match", and the catalog request keeps `category=` and `difficulty=` empty.
- Likely cause (unconfirmed): the case uses ArrowDown + Enter on a `<select>`, which does not change the value on macOS.
- Also fails with the Sprint 4 changes stashed. It passed in Chromium on Linux on 2026-12-04.
- **Fixed in PR #29** (2026-12-06): the case now uses `selectOption`; 18 of 18 catalog cases passed in Chromium, Firefox and WebKit on macOS.
