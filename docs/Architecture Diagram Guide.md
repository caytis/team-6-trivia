# Architecture Documentation - Trivia Web App (Team 6)

Revision: Sprint 2 / TRIVIA-21, 2026-10-20. This guide and its PDF replace the earlier diagram that kept future components in a separate table. The team confirmed that its architecture decisions remain unchanged.

## 1. Scope and architectural decisions

The intended complete system retains the three tiers: HTML/CSS/JavaScript presentation, Python/Django application logic, and relational storage through Django ORM. No new product framework or service has been adopted by this documentation change. The current repository also includes Django REST Framework for quiz listing; that existing endpoint is shown rather than removed or described as a newly approved architecture.

MySQL 8.4 is configured for normal operation in docker-compose.yml. SQLite is selected by backend/settings.py for the Django test command; it is a separate test database, not a second production database. GitHub controls source versions. Django TestCase/unittest is the existing test runner. The older project description names pytest; this guide does not change test tooling. Figma remains the documented design tool.

## 2. Main whole-system architecture diagram

![Whole-system architecture](architecture-whole-system.svg)

The same integrated diagram appears on page 1 of Architecture Diagram Guide.pdf. Read arrows as requests or data access unless explicitly labeled broadcast. Responses return along the same interaction. Proposed browser-to-service paths are dashed. Every application feature accesses persistent records through the shared ORM boundary.

Legend: green solid boxes/lines = present in the inspected source/configuration; blue dashed = intended core quiz flow still requiring integration/completion; amber dashed = future product-backlog extension or candidate mechanism. Present in source is not a claim of successful deployment, complete behavior, or passing runtime tests. Mixed-status boxes explicitly identify existing model definitions and proposed relationships.

```mermaid
flowchart TB
  subgraph P[Presentation tier - HTML / CSS / JavaScript]
    B[Existing static home and quiz mockups]
    C[Planned creator / catalogue / guest play / results / timer]
    U[Future account / history / ghost / friends / room / leaderboard screens]
  end
  subgraph A[Application tier - Python / Django]
    R[Existing URL router / admin / DRF quiz-list endpoint]
    Q[Planned quiz validation / publication / attempts / scoring]
    H[Future account authentication / ownership / history]
    W[Future room coordination / WebSocket consumers]
    G[Future friends / ghost comparison / leaderboard aggregation]
    O[Existing Django ORM model boundary]
  end
  subgraph D[Data tier]
    M[(Configured MySQL 8.4)]
    T[(SQLite - Django tests only)]
    F[Existing model definitions plus proposed account-attempt / room-code / friendship / best-run relationships]
  end
  B -. HTTP integration planned .-> R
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

- Presentation: src/frontend/index.html and quiz.html provide static mockups; css/theme.css and js files exist. The API and main JS files are currently empty. Browser/API integration, complete creator/results pages, and authoritative gameplay timing remain planned in this diagram.
- Routing: backend/urls.py exposes admin/ and api/. trivia/urls.py exposes quizzes/; QuizListView and QuizSerializer list quiz metadata through Django REST Framework. This is a listing endpoint, not evidence of public publishing, sharing, answer submission, or multiplayer.
- Models: trivia/models.py defines User, Category, Quiz, Question, Choice, GameSession, Player, Answer, Leaderboard, LeaderboardEntry and GameResult, including question subclasses. Existing names differ from the old guide's PlayerAnswer. Model presence does not establish complete authentication, guest persistence, migrations, friendship, or room-code behavior.
- Serving: Django WSGI/ASGI entry-point files exist. Channels consumers, WebSocket routes, a channel layer, and a verified real-time deployment are not configured in the inspected files. An ASGI file alone is not multiplayer support.

## 4. Core flow and data ownership

The planned core is guest quiz creation with multiple-choice/free-response validation, category assignment and filtering, publication/share links, guest play, answer evaluation, feedback, score/summary, and configurable timer/progress. These interactions remain in the same application tier; the diagram does not prescribe replacing the current REST listing or introducing a new frontend framework.

Creator input travels from browser to Django routing, forms/validators or equivalent request validation, then ORM records. Listing/share requests return playable published quizzes. Guest answer submissions pass through attempt-state validation and scoring before persistence. Only then should the server reveal feedback and return progress/results. The browser displays countdown/progress; the intended server validates deadlines and accepts at most one finalized answer per attempt/question. These are planned responsibilities, not implemented guarantees.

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

Sources: docs/Project Description.pdf (backlog stories 1-7 and technology stack); docs/SRS.pdf (sections 1-4); the prior Architecture Diagram Guide.md section 7; sprint-1-grade.docx Design feedback item 3 and Sprint-1-transcript.docx 18:39-19:55 (LocalUVU parent folder); current source/configuration paths cited above. The professor requested future considerations in the main diagram. Source review date: 2026-10-20. Runtime verification and milestone compilation are separate work.

## 8. Maintaining the diagram

Use architecture-whole-system.svg for insertion into the cumulative document and the Mermaid source in section 2 for editable relationships. Keep the PDF, SVG and guide consistent after implementation changes. Update status using source and execution evidence rather than Jira status alone. Figma/draw.io versions should retain the same legend and flows if the team recreates the diagram there.
