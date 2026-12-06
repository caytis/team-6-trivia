# Architecture Documentation - Trivia Web App (Team 6)

Hosting revision: 2026-11-15 / TRIVIA-58. [Section 10](#10-current-hosting-and-deployment-2026-11-15) describes the current deployment and feature inventory. Sections 2–8 retain the dated Sprint 2 / TRIVIA-21 design snapshot (2026-10-24), including then-planned features and historical test counts; they are not the current implementation inventory. The existing whole-system SVG/PDF are retained as that historical snapshot. The current deployment diagram is a separate, dated artifact below.

## 1. Scope and architectural decisions

The intended complete system retains the three tiers: HTML/CSS/JavaScript presentation, Python/Django application logic, and relational storage through Django ORM. No new product framework or service has been adopted by this documentation change. Django REST Framework provides category/quiz listing, quiz construction, playable questions and answer grading.

MySQL 8.4 is configured for normal operation in docker-compose.yml. SQLite is selected by backend/settings.py for the Django test command and by the isolated Playwright server settings; it is a separate test database, not a second production database. GitHub controls source versions. Django TestCase/unittest remains the backend test runner; Playwright Test is now used for browser UI regression. The older project description names pytest. Figma remains the documented design tool.

## 2. Historical whole-system architecture diagram (2026-10-24)

![Whole-system architecture](architecture-whole-system.svg)

The same integrated diagram appears on page 1 of Architecture Diagram Guide.pdf. Read arrows as requests or data access unless explicitly labeled broadcast. Responses return along the same interaction. Proposed browser-to-service paths are dashed. Every application feature accesses persistent records through the shared ORM boundary.

Legend: green solid boxes/lines = present in the inspected source/configuration; blue dashed = intended core quiz flow still requiring integration/completion; amber dashed = future product-backlog extension or candidate mechanism. Present in source is not a claim of successful deployment, complete behavior, or passing runtime tests. Mixed-status boxes explicitly identify existing model definitions and proposed relationships.

```mermaid
flowchart TB
  subgraph P[Presentation tier - HTML / CSS / JavaScript]
    B[Implemented home / browse / creator / guest play / feedback / progress / results; browser-memory score and review]
    C[Remaining countdown / publication visibility / saved-attempt UI]
    U[Future account / history / ghost / friends / room / leaderboard screens]
  end
  subgraph A[Application tier - Python / Django]
    R[Existing router / admin / DRF category and quiz APIs; validation / factory / answer grading]
    Q[Planned publication policy / persistent attempts / authoritative scores and deadlines]
    H[Future account authentication / ownership / history]
    W[Future room coordination / WebSocket consumers]
    G[Future friends / ghost comparison / leaderboard aggregation]
    O[Existing Django ORM model boundary]
  end
  subgraph D[Data tier]
    M[(Configured MySQL 8.4)]
    T[(SQLite - isolated Django and Playwright tests)]
    F[Existing model definitions plus proposed account-attempt / room-code / friendship / best-run relationships]
  end
  B -->|HTTP: list / build / play / check| R
  C -. HTTP .-> R
  U -. HTTP .-> R
  U -. WebSocket proposed .-> W
  R -.-> Q
  R -.-> H
  R -.-> G
  R --> O
  Q -.-> O
  H -. identity / permissions .-> Q
  H -.-> O
  W -. shared scoring / attempt rules .-> Q
  W -.-> O
  W -. score broadcasts .-> U
  G -.-> O
  O --> M
  O --> T
  F -. logical records through ORM .-> M
  classDef current fill:#e5f2e9,stroke:#285943;
  classDef core fill:#e8effa,stroke:#315e9c,stroke-dasharray:5 3;
  classDef future fill:#fff1d6,stroke:#9a6a1b,stroke-dasharray:5 3;
  class B,R,O,M,T current;
  class C,Q core;
  class U,H,W,G,F future;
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

The October whole-system SVG, PDF and Mermaid in section 2 remain a dated design snapshot. Use the current deployment SVG and Mermaid in section 10 for hosting discussions and the cumulative document's current hosting section; label the October diagram by date wherever it is retained. Future whole-system feature redraws must update the matching SVG/PDF/Mermaid together. Update status using source and execution evidence rather than Jira status alone.

## 10. Current hosting and deployment (2026-11-15)

Public URL: [Team 6 Trivia](https://t6trivia.northcentralus.cloudapp.azure.com). Jordan reported a successful public home/create/play/results/styling walkthrough on [November 14](deployment/evidence/2026-11-14.md). This user report does not establish every optional feature or any load/security target.

![Current Azure hosting and deployment layout](architecture-deployment.svg)

```mermaid
flowchart TB
  Browser[Browser] -->|HTTPS| Caddy
  subgraph Azure[Azure VM - North Central US]
    Caddy[Caddy: TLS, frontend and collected static assets]
    App[Gunicorn / Django / DRF]
    DB[(Internal MySQL 8.4)]
    Volumes[(Persistent MySQL and certificate volumes)]
    Agent[Azure VM agent / reviewed release script]
    Caddy -->|API / admin / health| App
    App -->|Django ORM| DB
    DB --> Volumes
    Caddy --> Volumes
    Agent -->|Backup, migrate, replace, health-check| App
  end
  GitHub[PR or push to main] --> CI[GitHub-hosted CI runners]
  CI -->|Passing main push only| GHCR[GHCR: exact tested image digest]
  GHCR --> CD[CD: enabled and latest-main checks]
  CD -->|OIDC authentication and Azure Run Command| Agent
  Agent -->|Pre-migration backup upload| Blob[(Private Azure Blob backups)]
```

Only Caddy publishes HTTP/HTTPS. Django and MySQL stay on the internal Compose network. The image contains the frontend, collected static assets and application code; production does not use developer bind mounts. Gunicorn serves Django with production settings, environment-managed secrets, DEBUG disabled, allowed-host/origin restrictions and secure cookies. MySQL data and Caddy certificates persist across application replacement.

CI runs on GitHub-hosted runners, not the VM. PRs targeting `main` and pushes to `main` run checks. A successful main push publishes the tested image, then CD verifies activation and current-main identity before using short-lived GitHub OIDC credentials and Azure VM Run Command. Operator SSH remains available for maintenance; automated CD does not use repository SSH secrets. The main branch is not assumed to have enforced review protection; CI/deployment gates and team review policy are distinct.

The release script makes a local/off-VM backup before migrations, starts the replacement application and checks health. Image rollback does not reverse migrations. Database restore is a separate explicit operation with downtime and possible loss of data newer than the selected backup. Single-VM hosting is not high availability. See the [runbook](deployment/README.md) for exact commands, identities, health checks, recovery limits, cost/deadline context and evidence links.

### Current source inventory and limits

The following updates supersede the October feature-status claims above. They are source/configuration observations, not additional November 14 browser checks:

| Area | Current implementation / boundary |
| --- | --- |
| Guest gameplay | Session-bound `QuizAttempt` and `QuizResponse` records, stored question order/progress, server-side grading and duplicate-response handling. Current awards are 1 for correct and 0 otherwise; results can include completed-attempt averages. The old standalone check action rejects grading without an attempt. |
| Timing | Attempt deadline fields and late-response handling exist. This is not evidence of the specified browser countdown accuracy or load targets. |
| Accounts | Django built-in authentication linked to trivia profiles; registration, login/logout and session/CSRF handling. See [accounts](accounts.md). |
| History/profile | Completed attempts started while signed in are linked to the account; snapshots support history after quiz edits/deletion. Display-name editing is implemented. Guests are not retroactively linked. See [history/profile](history-and-profile.md). |
| Future work | Separate publication visibility, friends, ghost comparison and complete real-time room/WebSocket flows are not established by this hosting work. |

Source references: `trivia/urls.py`, `views.py`, `attempt_service.py`, `auth_views.py`, `history_views.py` and `models.py` under `src/backend`; `deploy/compose.yml`, `deploy/Caddyfile`, `deploy/release.sh`; `.github/workflows/ci.yml`, `deploy.yml`; `tools/ci/azure_release.py`. Historical verification remains in [the November 7 record](deployment/evidence/2026-11-07.md); current closeout and known evidence gaps are listed in the runbook.

## Account password management · 2026-12-03

The profile UI calls the same-origin Django auth API to change the current user's password. Recovery starts from sign-in, reads the linked profile's saved email, and sends a Django reset token through SMTP. The reset UI takes the credential from the email link's fragment and posts it to the token check and reset endpoints. Password mutation locks the authoritative Django auth row and saves the new hash. A separate MySQL table stores recovery request counters. See the [account API and session rules](accounts.md) and [deployment configuration](deployment/README.md#password-recovery-email).
