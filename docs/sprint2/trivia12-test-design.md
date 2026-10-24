# TRIVIA-12 test-design strategy and traceability

Review date: 2026-10-24. This document explains existing case selection; it does not claim to finish the separately owned TRIVIA-8 or TRIVIA-10 deliverables. Cases without current evidence remain gaps.

## Requirement and function traceability

The [function inventory](function-test-map.csv) lists explicitly declared methods/functions in the five selected backend files and six frontend JavaScript files, including the API wrapper methods. Generate it with `python tools/sprint2/testing_inventory.py` after reviewing its mappings. It excludes framework-inherited methods, declarative serializer fields, anonymous callbacks and test helpers. Line numbers are source locators, not execution measurements.

The inventory distinguishes reviewed backend case links, indirect frontend workflow associations, and unmapped gaps. An indirect association does not establish an isolated unit test or full function coverage. Model convenience methods, legacy scoring, account/session/player/leaderboard behavior and other unmapped functions must receive current cases or a documented team-approved scope decision. No silent exclusion is used to satisfy the “every in-scope function” criterion.

| Sprint 1 story / current requirement | Selected current cases | Limits |
|---|---|---|
| 1: Create MC/free-response quiz | RF-001..003; UI-007..014, 022..024; BVA title/points/index cases | Free response is current fill-in-the-blank implementation; not proof of arbitrary essay grading |
| 2: Categories/discovery | UI-002/003/007 | Category discovery/creation, not full category administration |
| 3: Publish/share | UI-007 redirect/reload; UI-001 card navigation | No dedicated publication controls or external link-sharing acceptance test |
| 4: Guest play | UI-001/015/021 | Anonymous browser flow, not persisted guest attempts |
| 5: Timer/progress | UI-015 progress assertions | Countdown/deadline accuracy untested |
| 6: Immediate feedback | RF-003; UI-015/016 | Selected correct/wrong cases, not every invalid API request |
| 7: Final score/review | UI-015, including replay | Browser-memory totals only |
| 8: Average comparison | None | Feature/coverage gap; no passing case claimed |

IDs in tables omit the common `TC-S2-` prefix where unambiguous. Backlog account/history/ghost/multiplayer/friend/leaderboard stories have no completed acceptance claim in this report.

## Equivalence partition selection

Partition by expected processing behavior, choose a representative from each group, and keep other fields valid where possible. Combining invalid fields in a UI test is useful for error display but does not isolate each validator. This table explains selected existing examples, not exhaustive Cartesian-product coverage.

| Input | Partitions and representatives | Evidence / gap |
|---|---|---|
| Quiz title | Blank `''`; valid nonblank `x`; overlong 256 `x` | BVA-T1/T2/T6; UI-008. Whitespace-only title is a separate unisolated backend gap |
| Search | Match by description/title `'  CAPITALS  '`; no match `'no-such-quiz'`; empty reset | UI-002; case/space normalization exercised |
| Category | Existing Science/Geography; new category; missing selection | UI-002/003/007/008; nonexistent category ID API case not covered |
| Question type | MC; true/false; fill-in-the-blank | RF-001; UI-007. Unknown type rejection is not isolated |
| MC options | At least two with valid chosen answer; one remaining nonblank; selected answer blank; index outside range | RF-001; UI-009; BVA-I1/I5. Wrong data types/foreign choice IDs remain gaps |
| TF answer | Boolean true, boolean false, case-insensitive string true; missing builder selection | RF-001; UI-015/022. Malformed submitted strings not systematically partitioned |
| Typed answer | Accepted exact/alternate/case-space-normalized; wrong `'100'`; whitespace-only | RF-001; UI-015/020. Internal whitespace/Unicode variants not exhaustively partitioned |
| Quiz identifier | Missing; known existing; nonexistent 2147483647 | UI-001/017. Malformed and negative IDs not individually covered |
| Catalog/result | Nonempty; empty; API failure | UI-001/002/004/005. Fault injection tests UI handling, not backend fault generation |

TRIVIA-8 should extend/refine this into its agreed complete partitions and execute missing representatives. No new case is invented as an executed result.

## Boundary selection

The [boundary analysis](boundary-testing.md) derives title inputs 0,1,2,254,255,256 from a 1..255 contract; points 0,1,2 from minimum 1; and MC index -1,0,1,2,3 for three choices. BVA-M1/M2 distinguish model validation from SQLite storage. All 16 current backend cases passed in the new report run.

UI-011 checks controls at 2 and 6 MC options; UI-023 checks 1 and 5 accepted answers; UI-012 checks invalid marker counts 0 and 2; UI-019 covers zero questions; UI-022 covers zero points. These are selected UI limits, not complete boundary matrices. CLI selection BVA-Q1 remains blocked by BUG-S2-001. No arbitrary upper limit is invented for points or database IDs.

## State/event/transition selection

Model observable states rather than equating a page load with state coverage. Browser player states: Loading, Intro, AwaitingAnswer, Checking, Feedback, Results, Error. Builder states: Editing, ValidationError, Publishing, SaveError, Redirected.

| Source state | Event / condition | Expected destination / invariant | Existing evidence |
|---|---|---|---|
| Loading | Successful quiz response | Intro; correct metadata | UI-001/015 |
| Loading | Request pending | Remain Loading | UI-018 gated response |
| Loading | HTTP 503 / missing or unknown ID | Error; useful recovery | UI-017/018 |
| Intro | Start, questions present | AwaitingAnswer; submit disabled | UI-015 |
| Intro | Zero questions | Stay Intro; start disabled | UI-019 |
| AwaitingAnswer | Select nonblank answer | Submission enabled | UI-015 |
| AwaitingAnswer | Whitespace-only typed answer | Remain awaiting; submit disabled | UI-020 |
| AwaitingAnswer | Submit | Checking; controls disabled while request pending | Pending-state interval not explicitly asserted: GAP |
| Checking | Successful correct/wrong response | Feedback; locked input; next enabled | UI-015 verifies post-response lock/feedback |
| Checking | Failed response | Editable selection/retry | UI-016 |
| Feedback | Next, more questions | Next AwaitingAnswer; progress advances | UI-015 |
| Feedback | Next, final question | Results with score/review | UI-015 |
| Results | Play Again | First AwaitingAnswer; score/history reset | UI-015 all-wrong replay confirms 0/60 |
| Editing | Invalid publish | ValidationError; no request for blank form | UI-008/009/012/022 |
| Editing | Valid publish succeeds | Redirected; persisted quiz intro | UI-007 |
| Publishing | HTTP 400 / network failure | SaveError; input retained; retry enabled | UI-013/024 |
| SaveError | Retry succeeds | Redirected | UI-013/024 |

Not asserted: rapid double-submit while checking, backward navigation/refresh during play, server-persisted attempt state, reconnect, timeout/deadline, unauthorized state transitions, every question-editor action (e.g. move-down/insert-blank). TRIVIA-10 owns completing the formal transition model and tests; this evidence must not be represented as that ticket's completion.

## Independent paths and exclusions

RF-001 exercises factory construction for MC, TF and fill-in-the-blank. RF-002 forces child persistence failure and asserts transaction rollback. These are selected control-flow/exception-path regressions. Measured factory branch coverage is 4/4 in this run, but that is not a computed cyclomatic complexity or a formal independent basis-path suite.

No complete control-flow graph/independent-path derivation was supplied for serializers, grading or gameplay. A full basis-path claim is therefore excluded; the uncovered branches in the coverage JSON remain follow-up work. Backend code coverage excludes frontend JavaScript and the Playwright server process. Generated migrations, test code and framework code are outside the five-file metric denominator. Future feature functions stay visible in the inventory even where they lack current tests.
