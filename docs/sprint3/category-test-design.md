# Category story test design — Sprint 3

Each case below is **Not run** until executed. Backend and browser tests should share fixture IDs; do not assert currently unknown route names or selectors. See `category-story-implementation-contract.md` for proposed rules awaiting team approval.

| ID | Focus | Representative data | Expected / technique rationale |
|---|---|---|---|
| TC-S3-CAT-001 | Existing category | Existing category A + valid quiz | Created quiz FK equals A after reload; valid category class |
| TC-S3-CAT-002 | New category | Unique name `Astronomy` | New category persisted with quiz; new-name valid class |
| TC-S3-CAT-003 | Blank new name | `''`, `'   '` | Server field-level 400; blank/whitespace invalid class |
| TC-S3-CAT-004 | Duplicate names | `astronomy` vs ` Astronomy ` | Server follows *approved* normalization rule; equivalence class same canonical name |
| TC-S3-CAT-005 | Invalid ID | malformed `abc`, unknown integer | Controlled validation 400; malformed vs well-formed/nonexistent partitions |
| TC-S3-CAT-006 | Category filter | public A, public B | A only in A filtered list; inclusion/exclusion partitions |
| TC-S3-CAT-007 | Visibility | public A, draft A, private A | Public A only; three publication-state partitions per TRIVIA-33 |
| TC-S3-CAT-008 | URL persistence | filter A then reload/back/reset | Selection retained, reset all; selected UI navigation transitions |
| TC-S3-CAT-009 | Empty category | Category C with no public quizzes | Readable no-results; empty result partition |
| TC-S3-CAT-010 | Deleted/stale category | Selected category removed after list load | Documented controlled outcome; missing-FK state |
| TC-S3-CAT-011 | Network error and retry | Category GET 503 then successful GET | Error and retry; error→loading→success transition, mock only the 503 |
| TC-S3-CAT-012 | Keyboard and labels | Tab/Enter/Space to select and reset | Focus/labels and action work; requirement-based accessibility scenario |
| TC-S3-CAT-013 | MySQL persistence | Create category/quiz; restart with same volume | Same category FK/name and visible eligible quiz; restart transition |
| TC-S3-CAT-014 | No auth guest browsing | Anonymous request/filter | Allowed public content, unpublished excluded; guest vs authenticated partitions |

Evidence format: case ID, commit, SRS/story link, fixture/inputs, command/browser/version, date, expected, actual, status, bug link and retest. Execute Django integration tests for the API contract and Playwright end-to-end against real backend. Record defects separately from test-authoring.
