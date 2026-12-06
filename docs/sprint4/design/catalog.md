# Quiz catalog: Sprint 4 specification and API

TRIVIA-75 adds difficulty filtering to existing search/category discovery. It uses Django/DRF, ORM queries compatible with MySQL 8.4, and the existing HTML/CSS/JavaScript frontend. No new dependencies, database columns or migrations are required. Source reviewed 2026-12-05, revision `4196be80500312da27571f426f1254e812ff11a1`. The catalog is present in this checkout; this source review does not identify the currently hosted release.

## Requirements and difficulty rule

This is the Sprint 4 catalog addendum to the cumulative SRS, extending SRS-P-004/P-006 (category), P-007 (title/description search), P-008 (no matches), and the public visibility rules. Existing IDs and historical submissions remain unchanged.

- **CAT-01:** Guests and signed-in users can search public quizzes by partial title or description, ignoring case and surrounding whitespace, and combine search, category and difficulty with AND semantics.
- **CAT-02:** Difficulty is a question attribute. Use the ticket's proposed default: a quiz matches if it contains at least one question at the selected level. It does not mean every question has that level, nor does it remove other questions during play. Cards list Easy, Medium and/or Hard in that order; multiple levels are labeled **Mixed difficulty**. A quiz with no questions has no difficulty and cannot match a selected level. Quizzes published through the builder contain validated playable question types.
- **CAT-03:** All categories / All difficulties clear one selection; clearing search removes its constraint. Clear all filters resets all three. No-match output explains the reset control. All saved categories are available, including ones with no public results.
- **CAT-04:** Visibility and filters apply before pagination. Each page has up to 24 quizzes, newest first with descending ID breaking timestamp ties. Next/Previous retain filters; changing a filter resets to page 1. Counts describe the entire filtered result set. Ordering is deterministic for unchanged data; this is not a snapshot if quizzes are added/removed between requests.
- **CAT-05:** Inputs have visible associated labels and native keyboard interaction. Filters become available after category initialization, so a late category link cannot override a user's reset. Loading replaces old cards, catalog/category errors provide Retry, and older requests cannot overwrite newer filter results. User-entered text is escaped when rendered; special characters are literal search input, not query syntax.

## Design and compatibility

Client-only filtering was considered, but would require downloading the entire catalog. Replacing `/api/quizzes/` with pagination would break existing home-page and API consumers. The feature therefore adds `/api/quizzes/catalog/` using the existing QuizViewSet and serializer. The legacy list still returns an array; Browse uses the new paginated action. The serializer adds read-only `difficulties` metadata derived from question rows; related questions are prefetched to avoid a per-card difficulty query. This does not expose answers or unlisted share tokens.

The server combines ORM `icontains` search with category and question-difficulty predicates, deduplicates quizzes with multiple matching questions, then paginates. The browser sends current controls and page, renders cards, and ignores obsolete responses. No quiz-level difficulty is stored.

## API

`GET /api/quizzes/catalog/?search=space&category=4&difficulty=HARD&page=1`

| Parameter | Contract |
|---|---|
| `search` | Optional trimmed substring of title OR description, case-insensitive; blank clears it. |
| `category` | Optional positive integer ID (up to 2147483647); blank clears it. Unknown valid IDs return zero matches. |
| `difficulty` | Optional `EASY`, `MEDIUM` or `HARD`; blank clears it. |
| `page` | Optional 1-based page, default 1; fixed page size 24. |

Response: `{ "count": 26, "next": "...page=2", "previous": null, "results": [...] }`. Every quiz includes existing public metadata plus `"difficulties": ["EASY", "HARD"]`. No authentication is required; unlisted quizzes remain excluded even for their owner. Invalid category/difficulty returns HTTP 400; an invalid/out-of-range page returns HTTP 404. The existing list/detail/play endpoints and `browse.html?category=<id>` links remain supported.

## Reproducible demo

1. Start the application using the root README. Create two public quizzes in the same category: one with Easy and Hard questions, another with Easy only. Give the mixed quiz a distinctive title/description.
2. Open Browse. Select Hard: only the mixed quiz remains, labeled **Mixed difficulty: Easy, Hard**.
3. Search for a partial title using uppercase letters and surrounding spaces, then select its category. It still matches. Choose a different category to see no matches.
4. Choose Clear all filters. Both public quizzes return. Select All difficulties to clear difficulty independently while retaining any search/category.
5. With more than 24 matching public quizzes, use Next/Previous. Search for a title from another page: it appears immediately on page 1. Unlisted quizzes remain absent.

## Validation

Stable API IDs `TC-CAT-API-001` through `010` are in `src/backend/trivia/test_catalog.py`; UI IDs `TC-CAT-UI-001` through `006` are in `tests/ui/catalog-filters.spec.js`. They cover the requirements above; existing catalog regression cases retain their IDs and now intercept the catalog endpoint for empty/error injection.

Run backend: `.venv-ui/Scripts/python.exe src/backend/manage.py test trivia`.
Run UI after setting `UI_TEST_PYTHON` as in the testing guide: `npm run test:ui` (Chromium, Firefox and WebKit). These browser tests use a fresh temporary SQLite database, not the developer MySQL database. Only deliberate fault/loading/order tests intercept responses.

Dated outcomes and limitations are retained in [catalog validation](../catalog-validation.md) and the [cumulative test register](../test-case-register.xlsx). Original Sprint 2 and Sprint 3 registers remain historical. This task does not certify accessibility conformance, production performance or concurrent catalog edits.
