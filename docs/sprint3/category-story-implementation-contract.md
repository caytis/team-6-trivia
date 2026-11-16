# Category organization: implementation contract and review checklist

**Story:** original Sprint 1 User Story 2 (TRIVIA-32); requested final Sprint 3 behavior. **Status:** Contract and tests drafted; code changes not made without current repository. No fixed category enum or new authentication provider.

## Domain decisions to record before implementation

| Concern | Proposed contract / pending approval |
|---|---|
| Source of categories | Database-backed `Category`; creator chooses existing ID or supplies `new_category_name` (the exact DTO field names must match the current serializer). |
| Category cardinality | Exactly one category per quiz. Decide whether unassigned category is disallowed for new published quizzes; existing rows may need a deliberate migration/backfill. |
| Difficulty | Question difficulty is separate from category; filter by category does not rewrite difficulty. |
| Names | Proposed canonical comparison: trim outer whitespace and casefold for duplicates; preserve display spelling after trim. Confirm DB uniqueness/collation before enforcing. |
| Missing/invalid existing ID | Server rejects malformed/nonexistent ID with 400 rather than raising 500; frontend shows validation detail. |
| Existing and new supplied together | Reject ambiguous input with a readable 400 (or team-approved explicit precedence); document final rule. |
| Deleted/missing category | Preserve database referential integrity; define migration/`PROTECT` vs `SET_NULL` behavior and controlled UI state before touching schema. |
| Public eligibility | Browse query must use *exactly* TRIVIA-33's approved publication/visibility predicate. Draft/private records never appear in public list/filter, independent of category. |
| URL filtering | Canonical form `?category=<id>` is a **proposal**, subject to current routing conventions. Keep selected ID visible across reload/history; reset removes category parameter. |

## Desired flow

Creator opens quiz builder → category options loaded from database → selects existing or enters validated new name → submits quiz → backend transaction resolves category and persists quiz FK → reload and details retain category. Guest opens browse → filter selects category → server queries published/public records only → cards match filter and show category → selected filter encoded in URL → reset returns all eligible records.

## Required controlled states

- Empty categories list: clear empty-state and new-category entry; no exception.
- Valid category with zero public quizzes: "No quizzes match this category"; reset remains available.
- Unknown/malformed filter ID: explicit 400 or documented empty-state behavior, consistently implemented and tested (do not silently show all quizzes under wrong filter).
- Category disappears between UI load and submit: server validates FK, UI recovers and allows reselect/retry.
- Category list fetch 503: labeled error/retry and accessible existing/new category fallback as approved.
- Blank or duplicate new name: server validation consistent with documented normalization; frontend shows actionable message.
- Loading, keyboard focus/tab order, accessible label, validation announcement and retry states are mandatory.

## Files to inspect/edit in the real repository (conditional)

- `src/backend/trivia/models.py` and migration only **if** category relationship/constraints differ from this contract.
- `src/backend/trivia/serializers.py`, views/API routing and transactional quiz build code for category creation/selection/validation and public filter predicate.
- Existing builder, browse and detail HTML/JS/CSS files (locate actual names in repo) for display, URL preservation, empty/loading/error states.
- Current Django tests (`src/backend/trivia/test*.py`) and Playwright tests (`tests/ui/*.spec.js`) for persisted behavior; add category-specific tests following existing helpers.
- Documentation: SRS and data-model/class diagram only where altered; README/manual and cumulative test register after verified behavior.

**Do not** create a second `User` implementation, replace Django ORM/MySQL, use mock-only assertions as backend proof, or force publication work into a circular dependency. TRIVIA-31/TRIVIA-16 links remain; coordinate TRIVIA-33 query contract using fixtures.

## Delivery gates

1. Backend model/serializer/API and browser changes demonstrated against real DB; select and create each category path.
2. API and Playwright tests execute in three engines; preserve evidence for invalid/missing/duplicate categories, missing category, no matches, public-only inclusion, URL persistence, error/retry and keyboard controls.
3. Record each browser/test environment, date, expected/actual, evidence, failures and retests. Link PR and team decisions to SRS IDs and diagrams.

**Unverified:** actual current routes/schema/field names, category deletion policy, duplicate normalization decision, public visibility predicate and production implementation. This contract is not a code implementation.
