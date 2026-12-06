# Password workflow review findings · 2026-12-03

## BUG-PW-001 · Registration returns HTTP 500 for non-text identity fields

- Jira project `TRIVIA`, issue type Bug. The external ticket is pending workspace connection.
- Reproduction. Obtain a CSRF token from `GET /api/auth/csrf/`. Post valid registration JSON to `/api/auth/register/` with numeric `username: 42`. Repeat with a valid username and numeric `email: 42`.
- Actual. Both requests return HTTP 500. Registration calls Unicode normalization before checking the identity fields' types.
- Expected. Both requests return HTTP 400 with validation on the corresponding field. No account should be created.
- Affected code. `src/backend/trivia/accounts.py`, registration identity validation.
- Scope. Existing registration defect. This password-workflow change leaves the identity validation behavior intact.

## BUG-PW-002 · Catalog difficulty filter does not update with keyboard selection

- Jira project `TRIVIA`, issue type Bug. The external ticket is pending workspace connection.
- Reproduction. Run `npm run test:ui -- catalog-filters.spec.js --grep TC-CAT-UI-004`. The test finds a Medium quiz by its literal title, focuses **Difficulty**, then presses Home, ArrowDown and Enter.
- Actual. Chromium, Firefox and WebKit on the unmodified base `3252c91` continue to show the Medium quiz.
- Expected. The keyboard sequence selects Easy and the catalog shows **No quizzes match**.
- Affected feature. Catalog difficulty filtering and keyboard interaction.
- Scope. Reproduced with and without this branch. Catalog code and the test are unchanged. Verify the keyboard behavior against the native select in each affected browser before choosing a product or test fix.
