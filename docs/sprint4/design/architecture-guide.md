# Sprint 4 architecture and implementation

Reviewed 2026-12-05 against source revision `4196be80500312da27571f426f1254e812ff11a1` on branch `doc-updates`. The diagrams and descriptions represent this checkout. They do not establish which commit is currently hosted or replace acceptance and performance testing.

## Structure and stack

The application uses HTML/CSS/JavaScript pages, Django/DRF application logic and MySQL 8.4 relational persistence through Django ORM. Production Caddy serves frontend and static assets and proxies `/api`, `/admin` and `/healthz` to Gunicorn/Django. Gunicorn uses two workers in the production image. Framework inheritance, serializers and ORM managers are reused; a dedicated custom Repository class is not present.

![Three tier architecture](../diagrams/three-tier-architecture.png)

## Creation and discovery

`QuizViewSet.build` validates `QuizBuilderSerializer`, whose atomic `create` resolves/creates a category, saves the quiz and calls `QuestionFactory.create` for every MC, true/false or fill-in-the-blank question. Guest creation publishes publicly. Unlisted creation and sharing management require a signed-in owner. Quiz visibility and token checks govern listing/play access. Owners can list their quizzes, change visibility and regenerate share links.

`/api/quizzes/catalog/` applies public visibility and combined case-insensitive title/description search, category and difficulty predicates before pagination. Difficulty matches at least one question, and mixed cards list all available difficulty levels. Pages contain 24 results ordered by newest creation then ID. Browser loading, retry, empty and obsolete-response handling are implemented. The original list API retains its array shape.

## Attempt and scoring lifecycle

`QuizAttemptViewSet.create` stores question order, a browser-session owner capability, quiz-title snapshot and optional account link. Only attempts started while signed in are linked to that account. The optional quiz time limit creates a server-side whole-attempt deadline. The browser renders its whole-quiz countdown using a local deadline after attempt creation; this is not a per-question timer and does not prove a clock-synchronization tolerance.

`QuizResponseViewSet.create` calls transactional `attempt_service.submit_response`. The service locks the owning attempt, checks order/completion/deadlines, validates the answer and stores a response/snapshot. Identical retries reuse saved responses; conflicting answers are rejected. `grade` compares MC choices directly and delegates true/false and normalized blank evaluation to subtype methods. Scores are derived from persisted responses: one point for correct, zero otherwise, independent of the question's configured display points. Completion records remaining unanswered/timed-out responses and returns quiz-average comparison over completed attempts, including the current one. Standalone `QuestionViewSet.check` rejects grading.

## Identity history and quality data

Django auth owns credentials and sessions. `trivia.User.auth_user` is a nullable one-to-one identity link; the trivia profile owns the display name and preserves existing game foreign keys. Account/profile/history views enforce current-user ownership. History lists only the owner's completed linked attempts and renders saved title/prompt/correct-answer snapshots after quiz edits or deletion. The profile UI edits display name; no profile-statistics page is present here.

Staff QA uses Django admin, explicit view/add permissions and `QaImport` snapshots. Staff import CI/local test JSON and defect CSV; the page and JSON API summarize persisted imports and show failure/staleness. It does not fetch Jira, run tests on page load or stream live metrics. Default staleness is 72 hours.

![Whole system architecture](../diagrams/whole-system-architecture.png)

## Model scope and retained compatibility

The [model reference](model-reference.md) lists all 18 project-owned persistent model classes, fields, declared methods and foreign-key rules. The main diagrams show the active web workflow and auth/QA boundary. [Compatibility classes](../diagrams/legacy-class-diagram.png) retain GameSession, Player, Answer, UserAnswer, GameResult, Leaderboard and LeaderboardEntry. Their models and some read endpoints do not establish a full user-facing multiplayer or leaderboard feature.

## Hosting and release

![Hosting and deployment](../diagrams/hosting-and-deployment.png)

GitHub-hosted CI checks pull requests targeting main and pushes to main: Django on SQLite/MySQL, Playwright Chromium/Firefox/WebKit, configuration/migration checks, Terraform and production-image smoke checks. A passing main push publishes the tested immutable digest to GHCR. CD requires activation and successful same-repository main-push CI, verifies latest-main identity around a serialized queue, authenticates through GitHub OIDC, and uses Azure VM Run Command. The release script backs up locally/off-VM, migrates, replaces the application and checks health. Image rollback and explicit destructive database restore are separate operations. See the [operations runbook](../../deployment/README.md) for commands and recovery limits.

Production MySQL and certificate volumes persist; app/database ports are internal. SQLite is used for isolated local/backend/browser tests, with disposable MySQL also tested in CI. A single VM is not high availability. Existing NFR targets and dated runtime evidence remain in the cumulative submission and prototype records; these diagrams do not assert they were remeasured.

## Features absent from this checkout

There is no complete UI/route flow here for password reset/change, profile summary statistics, a dedicated per-quiz leaderboard, history-entry retake, ghost comparison, friends, room codes or WebSocket score updates. A legacy `User.change_password` helper, `get_stats` method or leaderboard model does not supply that end-user workflow. The current quiz-results page does offer Play Again, which starts a fresh attempt; this is distinct from a button on each history entry. Work on other branches can be added to this snapshot after source reconciliation.

## Source references

- [Models](../../../src/backend/trivia/models.py), [API routes](../../../src/backend/trivia/urls.py), [views](../../../src/backend/trivia/views.py) and [serializers](../../../src/backend/trivia/serializers.py).
- [Attempt service](../../../src/backend/trivia/attempt_service.py), [account views](../../../src/backend/trivia/auth_views.py) and [history views](../../../src/backend/trivia/history_views.py).
- [Frontend](../../../src/frontend), [QA dashboard service](../../../src/backend/trivia/qa_dashboard.py) and [admin](../../../src/backend/trivia/admin.py).
- [Production Compose](../../../deploy/compose.yml), [image](../../../deploy/Dockerfile), [Caddy routing](../../../deploy/Caddyfile), [CI](../../../.github/workflows/ci.yml) and [CD](../../../.github/workflows/deploy.yml).
