# Architecture Documentation - Trivia Web App (Team 6)

Revision: TRIVIA-20/21 cumulative update 2026-11-14; earlier sections below retain historical context. The integrated diagram reflects the implemented frontend and APIs while distinguishing remaining core work and future extensions. Section 8 records the browser testing approach and results.

## 1. Scope and architectural decisions

The intended complete system retains the three tiers: HTML/CSS/JavaScript presentation, Python/Django application logic, and relational storage through Django ORM. No new product framework or service has been adopted by this documentation change. Django REST Framework provides category/quiz listing, quiz construction, playable questions and answer grading.

MySQL 8.4 is configured for normal operation in docker-compose.yml. SQLite is selected by backend/settings.py for the Django test command and by the isolated Playwright server settings; it is a separate test database, not a second production database. GitHub controls source versions. Django TestCase/unittest remains the backend test runner; Playwright Test is now used for browser UI regression. The older project description names pytest. Figma remains the documented design tool.

## 2. Main whole-system architecture diagram

![Whole-system architecture](architecture-whole-system.svg)

The SVG and Mermaid below are the current diagram. Architecture Diagram Guide.pdf retains the historical Sprint 2 diagram and is not the current implementation boundary. Read arrows as requests or data access unless explicitly labeled broadcast. Responses return along the same interaction. Proposed browser-to-service paths are dashed. Every application feature accesses persistent records through the shared ORM boundary.

Legend: green solid boxes/lines = present in the inspected source/configuration; blue dashed = intended core quiz flow still requiring integration/completion; amber dashed = future product-backlog extension or candidate mechanism. Present in source is not a claim of successful deployment, complete behavior, or passing runtime tests. Mixed-status boxes explicitly identify existing model definitions and proposed relationships.

```mermaid
flowchart TB
  B[HTML/CSS/JS: play, feedback, review, history, quiz leaderboard]
  A[Django sessions + existing auth.User to trivia.User profile]
  R[DRF: visibility, private ownership, bounded history/ranking]
  S[TRIVIA-30 attempt service: snapshot grading, atomic answer/finalize]
  O[Django ORM: row locks, unique attempt/question, ranking index]
  M[(MySQL 8.4 Docker retained volume)]
  T[(SQLite isolated regression only)]
  F[Proposed rooms/friends/WebSockets; no deployment claim]
  B -->|same-origin HTTP + CSRF| R
  R -->|authenticated identity| A
  A -->|account owner or guest capability| S
  R --> S
  R -->|best completed per content version; 20 rows/page| O
  S --> O
  O --> M
  O --> T
  F -. future integration .-> S
```

## 3. Current implementation boundary

The source snapshot is evidence of component presence only. It does not replace functional testing or the model/migration repair in TRIVIA-28.

- Presentation: implemented home, browse, create and quiz pages call the APIs. The browser displays feedback, progress and results and keeps current-run scores/review in memory. Countdown timing and saved attempts remain planned.
- Routing: category/quiz listing, quiz building, playable question retrieval and per-answer grading are implemented as described in section 8. They do not establish publication visibility controls, persistent guest attempts or multiplayer.
- Models: trivia/models.py defines User, Category, Quiz, Question, Choice, GameSession, Player, Answer, Leaderboard, LeaderboardEntry and GameResult, including question subclasses. Existing names differ from the old guide's PlayerAnswer. Model presence does not establish complete authentication, guest persistence, migrations, friendship, or room-code behavior.
- Serving: Django WSGI/ASGI entry-point files exist. Channels consumers, WebSocket routes, a channel layer, and a verified real-time deployment are not configured in the inspected files. An ASGI file alone is not multiplayer support.

## 4. Core flow and data ownership

The implemented core supports guest quiz creation with multiple-choice, true/false and fill-in-the-blank validation, category assignment/filtering, guest play, answer grading, feedback, progress and browser-memory score/review. Remaining core responsibilities include publication visibility, durable attempts/results and countdown deadlines. These interactions remain in the same application tier; no new frontend framework is prescribed.

Creator input travels from the browser to DRF serializers and the question factory, then ORM records. Listing and play requests retrieve saved quizzes/questions. Answer-check requests grade an answer and return awarded points and the correct answer; the browser accumulates the current run's score and review. This path does not persist a guest attempt or enforce a question deadline. Planned attempt-state validation must persist authoritative results, validate deadlines and accept at most one finalized answer per attempt/question before returning finalized progress/results. The remaining countdown UI will render that server timing policy.

Account links are optional for guest attempts. A future authenticated user may own quizzes and retain history; adding accounts must preserve SRS section 3 guest access. Completed attempts/results feed average-score, personal-best, ghost and leaderboard queries. The exact schema relationships and migration changes must be finalized with the model work; the diagram names responsibilities rather than claiming those relationships already exist.

## 5. Future components, rationale and requirements

The original guide names authentication, WebSockets and leaderboards. The full project backlog additionally requires history, ghost comparison, room invitations, friends and live group scores. All appear in the integrated architecture; none must be implemented merely to complete this design correction.

### 5.1 Accounts, authentication and history

Supports Project Description backlog stories 1 and 2: account creation and saved history/scores. Account screens submit HTTP requests to Django authentication/authorization logic. That logic resolves identity and permissions before linking an attempt/result or quiz owner via ORM. Existing User/GameResult definitions are starting points, not proof of a complete secure account flow. Django authentication or the previously suggested allauth/equivalent remains a candidate; no third-party auth package is selected or added here. This isolates identity policy while preserving guest gameplay.

### 5.2 Ghost comparison, averages and leaderboards

Supports backlog stories 3 and 7 and optional SRS section 3 average comparison. Comparison/aggregation logic reads completed results, selects a personal best for the same quiz, and returns the ghost target, history, ranking or average through HTTP views. Reuse relational records rather than requiring another database. Existing leaderboard/result classes require integration and query review. Deterministic ties, incomplete-attempt exclusion, quiz-version comparability and best-run criteria need detailed requirements before implementation. A cache is not assumed necessary without measurements.

### 5.3 Rooms and real-time group play

Supports backlog stories 4 and 6: host-created code/link invitations and live score updates, including local groups. HTTP creates/joins a room; proposed Django Channels WebSocket consumers receive room events, invoke the same authoritative quiz/scoring rules as solo play, persist changes through ORM, then broadcast accepted progress/scores to room clients. Room codes, membership, host permissions and reconnect handling are proposed responsibilities. Existing GameSession/Player/GameStatus definitions can inform this work but do not implement the complete room flow.

Channels remains the candidate already named in the original guide. An ASGI runtime and, if needed, a channel-layer backend are implementation/deployment choices still to validate. Redis, additional application servers, replicas and load balancers are not adopted or required by this diagram. If multiple processes are later needed, in-memory broadcasts alone will not provide cross-process room delivery; validate a shared channel layer then.

### 5.4 Friends

Supports backlog story 5. Authenticated friend screens call Django relationship/permission logic, which stores friendship relationships through ORM and returns permitted lists. Friends can help choose invitees, while the room-code/link flow must also support guests. Friendship is a proposed relation; do not infer it exists because User is defined. Request/accept/block semantics require detailed requirements before implementation.

## 6. Consistency with NFR work and validation

References use the existing SRS section numbers and story numbers, not invented approved requirement IDs. TRIVIA-18 owns clarified NFR wording/conditions; TRIVIA-20 owns the full NFR-to-architecture mapping; TRIVIA-23 owns prototype execution/evidence. The mechanisms below explain rationale for future components without claiming that numeric targets are already met.

- SRS 4 next-question latency (<1 second under normal load): keep answer processing and result queries bounded; avoid waiting on optional ranking/history work before returning the next question. Measure browser-to-server-to-browser latency with clarified load conditions, including WebSocket room updates when implemented.
- SRS 4 50 simultaneous players: room coordination separates broadcasts from durable relational records, while database writes remain authoritative. Prototype genuinely concurrent clients, database contention and reconnects. A sequential 50-record creation loop is insufficient evidence.
- SRS 4 browser compatibility and creation usability: retain HTML/CSS/JS and common HTTP interactions, and test the complete workflows in the agreed browsers. Accounts/social features must not interrupt the guest path. TRIVIA-18 must clarify versions, participants and timing conditions before sign-off.
- SRS 4 timer accuracy (within 1 second over 30 seconds): proposed server deadlines and browser elapsed-time rendering share an explicit question start/deadline. Test drift, background-tab behavior, latency and late/duplicate submissions; WebSocket broadcasts alone do not prove accuracy.
- Account/room/friend authorization and reconnect consistency are future design risks implied by these features, not additional approved numeric NFRs. Record explicit security/state rules and prototype them before deployment. No performance or security guarantee is asserted by this diagram.

## 7. Evidence and completion checklist

- TRIVIA-21 acceptance 1: section 2 integrates current/core/future components with HTTP, WebSocket, scoring, identity, ORM and database interactions.
- Acceptance 2: diagram text, color, solid/dashed borders and legend distinguish source presence from planned core and future extensions; section 3 records evidence boundaries.
- Acceptance 3: section 5 maps future components to all seven backlog stories plus average comparison, with rationale; section 6 aligns NFR assumptions and validation ownership with TRIVIA-20.
- Acceptance 4: the complete-system design includes future responsibilities without committing them to this sprint or requiring their implementation this semester.

Sources: docs/Project Description.pdf (backlog stories 1-7 and technology stack); docs/SRS.pdf (sections 1-4); the prior Architecture Diagram Guide.md section 7; sprint-1-grade.docx Design feedback item 3 and Sprint-1-transcript.docx 18:39-19:55 (LocalUVU parent folder); current source/configuration paths cited above. The professor requested future considerations in the main diagram. Current implementation inventory reviewed 2026-10-24. Runtime evidence is linked in section 8; milestone compilation remains separate work.

## 8. Integrated UI and Playwright testing addendum (2026-10-24)

The newer frontend has working home, browse, create and quiz pages. JavaScript calls Django REST Framework on the same origin: quiz/category listing, `POST /api/quizzes/build/`, `GET /api/quizzes/<id>/play/`, and `POST /api/questions/<id>/check/`. The builder supports multiple-choice, true/false and fill-in-the-blank questions. Browser play presents per-question feedback, progress and a final review. The server grades each answer, while the browser accumulates score and answer history in memory. This does not implement durable guest attempts, a countdown deadline, accounts or multiplayer.

The diagram, Mermaid source and PDF reflect this implementation boundary as of 2026-10-24. Current UI/API interactions are solid green; remaining core responsibilities and future extension flows retain their separate dashed styles.

Playwright Test is a development dependency, outside the deployed application tiers. It drives real browsers through the frontend, Django HTTP APIs and ORM using a dedicated temporary SQLite database. The test launcher applies migrations and refuses to reuse a running app, protecting the normal MySQL database. Backend unit/integration tests still use Django TestCase/unittest. The MySQL architecture-concurrency prototype remains a separate validation activity.

See docs/sprint2/ui-testing.md for setup, case mapping, deliberate API fault injection and limits; docs/sprint2/ui-test-results.md records observed results. The initial run passed 24 cases per engine in Chromium and WebKit, totaling 48 passing executions; all 24 Firefox executions were blocked by a local runtime error. The later user run at 18:51 UTC on 2026-10-24 passed all 72 executions across Chromium, Firefox and WebKit. This resolves the Firefox environment blocker, not all NFRs or branded Chrome/Edge/Safari compatibility. The interim plan/report is docs/sprint2/trivia12-testing-report.md. Historical Sprint 1 results are unchanged.

## 9. Maintaining the diagram

Use architecture-whole-system.svg for insertion into the cumulative document and the Mermaid source in section 2 for editable relationships. Keep the PDF, SVG and guide consistent after implementation changes. Update status using source and execution evidence rather than Jira status alone. Figma/draw.io versions should retain the same legend and flows if the team recreates the diagram there.

## 10. Deployment configuration addendum (2026-11-07)

The CI/CD branch adds a proposed single-VM runtime: public HTTPS enters Caddy, which serves baked frontend/collected static assets and proxies API/admin/readiness to Gunicorn/Django. MySQL 8.4 stays internal with a persistent volume; Caddy certificate storage also persists. GitHub-hosted runners run tests/builds separately from the VM. Passing main CI publishes the exact tested image; a protected deployment workflow sends its immutable digest and commit over verified SSH. Backup/upload precedes migration, health checks follow replacement, and rollback does not reverse schema changes.

This is configuration prepared for review, not proof of a deployed service or achieved NFR. The production image and disposable MySQL/Caddy smoke tests now pass locally, including persistence, clean backup/restore and outage handling. Activation remains blocked by existing product tests, owner settings and confirmed Azure resources/cost. The current architecture diagram's deployment status is unchanged until live evidence exists. See [the deployment runbook](deployment/README.md) and [dated verification](deployment/evidence/2026-11-07.md).


## 10. 2026-11-14 implementation and NFR reconciliation (TRIVIA-20/21, parent TRIVIA-45)

This dated section supersedes the implementation-status statements in sections 1–9. Historical evidence and the older PDF are retained. Current accounts use Django session authentication and the existing `trivia.User.auth_user` one-to-one relation. Browser play uses QuizAttempt/QuizResponse from TRIVIA-30, not GameSession/Answer or a new result table. A completed QuizAttempt is the one result; nullable completed_at distinguishes unfinished runs. Migrations 0009–0010 add account ownership, immutable ordered content/answer-key snapshot, SHA-256 content version, possible points and ranking index. No guest history is attached at login. Existing unsnapshotted results are retained as legacy and excluded from version rankings.

The server grades recorded scalar answers against its private snapshot. Submitted owner, correctness, points and completion fields are ignored. Atomic per-attempt row locking and the unique (attempt, question) constraint serialize answer/finalization retries; completion is an idempotent state transition on the same row. History retrieves 20 rows, and ranking groups completed account attempts for one quiz/hash, takes Max(score) per owner and returns 20 rows plus a has-next probe. Shared rank counts distinct owners with a higher best score; stable owner ID orders tied rows without breaking ties. The composite quiz/version/owner/completed/score index supports filtering/grouping. Rank calculation currently uses up to 20 additional count queries per page: bounded round trips, but work still grows with eligible attempts. EXPLAIN and realistic fixtures are required before claiming scale; a window-query or cached projection is an alternative if measurements justify it.

| Current NFR | Architectural decision and measurable objective | Tradeoff / verification |
|---|---|---|
| SRS-Q-001: next question <1 s, one active session | Same-origin DRF; answer transaction touches one attempt and response; optional ranking/history stays off answer path | UI deliberately shows feedback until Next is clicked. Literal Submit-to-next includes human dwell and conflicts with the requirement; record as defect NFR-DEF-001, clarify metric rather than claiming pass. Measure request/feedback and Next/render separately. |
| SRS-Q-005/Q-008: 50 active sessions, every transition <1 s, zero errors | Independent attempt row locks permit unrelated users to progress; MySQL transactions protect results; bounded response/history/ranking payloads | Durable writes cost more than old browser-only scoring. One application service and database remain failure points. Existing TRIVIA-23 only probes a legacy backend route, not real browser transitions; repeat on product paths. |
| SRS-Q-006: 3 new users each publish mixed quiz in <=300 s without help | Existing plain HTML builder, labels, validation and guest access preserved | No new SPA/auth gate to creation; observation with three independent people required. Automation cannot establish usability. |
| SRS-Q-007: timer error <=1 s | Approved whole-quiz policy: server absolute deadline; browser renders remaining elapsed time; reload retains deadline | Network/clock skew and throttling affect rendering; browser countdown alone is not authoritative. Test foreground/background and delayed requests. No per-question resets. |
| SRS-Q-009: Docker-only one-command startup | Existing Compose health/migration/startup and MySQL 8.4 volume | Startup can fail on migration/database readiness; execute clean-checkout Docker test. Docker unavailable on this host. |
| SRS-Q-010/Q-012: quiz reload/restart durability; saved-result story extends review durability | Existing ORM/MySQL retained volume plus server snapshot; URL attempt ID and account history reopen durable review | Volume deletion loses data; browser harness SQLite proves frontend integration only. Verify restart on Compose and restore separately; no HA guarantee. |
| SRS-Q-011: HTML text remains text | textContent for history/ranking names; existing escapeHtml for review | Exercise stored markup in names/content, all affected views, and browser regression. |
| SRS-Q-013: latest branded Chrome/Firefox/Edge on Windows 11 | Standard HTML/JS/HTTP and existing responsive styles | Three Playwright engines are regression evidence only; retain branded-browser checklist and historical Edge record. Q-002/003/004 remain retired. |

Availability/recovery has no approved uptime/RTO/RPO number in the inspected SRS. Proposed engineering recovery gate: restart with volume retained, no acknowledged-answer/result loss or duplicates; service ready within 60 s (team approval pending). A single Django process/host and single MySQL instance cannot guarantee continuous availability. Backup/restore configuration in deployment docs is prepared evidence, not verified production recovery. See the cumulative [NFR strategy](prototypes/trivia23/README.md#8-product-nfr-verification-addendum-2026-11-14).

Alternatives considered: (1) browser-only scoring is cheap but cannot provide durable trusted history; rejected for saved results. (2) Persisting every answer through existing ORM chosen for integrity, at write/lock cost. (3) Additional workers may improve CPU concurrency but increase connections and do not survive a host/database outage; measure before changing runtime. (4) Caches/materialized best-result tables speed reads but introduce stale-result invalidation and another write path; defer until query measurements justify them. (5) Replicas, parallel servers, backup databases, managed cloud services and WebSockets introduce cost/operational complexity and are not adopted for this correction. Existing deployment proposals remain proposed until independently verified.

Performance/capacity verification must collect browser end-to-end timing, request latency distribution, throughput, error rates, actual handler overlap, SQL timings/query counts/EXPLAIN, CPU/RSS and MySQL connections/locks. SQLite does not verify MySQL row-lock concurrency. The test strategy defines repeatable load/stress/recovery and acceptance gates; no numeric performance or uptime claim is made here. Completion evidence lives in `docs/sprint3/evidence/saved-results/` and `WORK_COMPLETED.txt`; team points/owner/sprint commitment are unassigned.
