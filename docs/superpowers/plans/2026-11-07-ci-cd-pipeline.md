# Automatic CI/CD Pipeline Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Test repository changes and automatically deploy the tested main container to a single Azure VM.

**Architecture:** GitHub Actions validates pull requests and main, smoke-tests a production image, and publishes successful main images to GHCR. Deployment uses the immutable image digest, a protected production environment, and serialized SSH releases to Docker Compose on Azure.

**Tech Stack:** Django/DRF, MySQL 8.4, Python, Node, Playwright, Docker Compose, Gunicorn, Caddy, GitHub Actions, Azure Linux VM.

**Spec:** `docs/superpowers/specs/2026-11-07-ci-cd-pipeline-design.md` (approved).

## Global Constraints

- Use the existing Django/DRF, HTML/CSS/JavaScript, MySQL 8.4 and Docker stack.
- Run CI on pull requests targeting main and pushes to main, with minimum permissions and no deployment credentials on pull requests.
- Deploy the digest, not a mutable `latest` tag or a new build on the VM.
- Do not cancel a running migration/deployment.
- Keep application/database secrets in protected VM configuration outside Git.
- Do not automatically reverse database migrations.
- No unrelated feature changes, managed database, Kubernetes, separate CI VM, or custom domain purchase is included.

## Review Focus

- A push superseded before deployment must not replace a newer release: exercise stale-SHA rejection before SSH mutation.
- Missing secrets, invalid hosts, and unavailable MySQL must fail safely: test production configuration and readiness responses.
- A failed backup or migration must stop release before application replacement: exercise script ordering with command doubles, then a disposable stack.
- A digest mismatch or PR-origin run must never deploy: verify workflow conditions and exact artifact/image identity through a controlled GitHub run.
- Rollback must preserve data and expose incompatible migrations: test previous-image redeployment and a test-data restore separately.

## Baseline and constraints observed November 7, 2026

- Current branch: `codex/ci-cd-pipeline`; design committed as `c8e219c`.
- No existing `.github/workflows` directory in this checkout. Docker Compose currently mounts frontend/backend files, starts `runserver`, and uses development credentials.
- `manage.py test trivia` from `src/backend`, using `.venv-ui/Scripts/python.exe`, runs 106 tests and fails 12 before implementation. Failures include the Sprint 2 answer-check contract, session cascading deletion, and legacy command gameplay assertions. These remain blocking and need defect triage separately; do not change assertions or skip modules to get green CI.
- Running `manage.py test` from the repository root discovers zero tests. CI must use the backend working directory and explicit `trivia` label.
- Python 3.13.1, Node 22.11.0, Docker CLI and GitHub CLI are installed. Docker engine is stopped and GitHub CLI cannot connect in the current sandbox. Record verification limits until those are resolved.
- Normal backend dependencies are unpinned; the UI harness pins Django/DRF separately. Verify package availability and select one compatible production/CI set without silently upgrading the UI harness. Start with Python 3.12 and Node 22; lock compatible dependency versions after resolving from official registries.

### Task 1: Reproducible CI and database coverage

**Files:** Create `.github/workflows/ci.yml`, `src/backend/backend/ci_mysql_settings.py`, and `docs/deployment/README.md`; modify backend dependency constraints only as needed for reproducibility. Preserve `package-lock.json` unless registry verification proves a change necessary.

**Interfaces:** CI exposes a stable aggregate job named `CI / required`; database settings explicitly select MySQL from `DB_*` variables even when invoked through `manage.py test`. The UI harness continues to create disposable SQLite databases.

- [ ] Resolve and record supported dependency/action versions; pin external actions to verified commit SHAs and dependency versions to available releases.
- [ ] Add explicit MySQL CI settings and verify the selected database vendor is MySQL with the test command, not the settings module's existing SQLite shortcut.
- [ ] Add Ubuntu jobs for SQLite `test trivia`, MySQL 8.4 `test trivia`, `makemigrations --check --dry-run`, and `npm ci` / `npx playwright install --with-deps` / all browser projects. Use isolated service credentials, finite timeouts, and read-only permissions by default.
- [ ] Upload backend logs and Playwright reports on failure with seven-day retention; aggregate required checks must fail on failed/cancelled/skipped required jobs. Never use `continue-on-error` to conceal required failures.
- [ ] Validate workflow syntax using actionlint and dependency installs; run test commands from their documented working directories. Record the known baseline failures as failing evidence, not a successful check.
- [ ] Commit CI and local reproduction instructions. Later verify a real passing run and controlled intentional failure after product failures are resolved.

### Task 2: Deployable production container

**Files:** Create `src/backend/backend/production_settings.py`, `src/backend/backend/production_urls.py`, `src/backend/backend/health.py`, `src/backend/trivia/test_deployment.py`, `deploy/Dockerfile`, `deploy/compose.yml`, `deploy/Caddyfile`, `deploy/.env.example`, `.dockerignore`, and `tools/ci/smoke_image.sh`. Extend `ci.yml` for image build/smoke checks.

**Interfaces:** Image runs Gunicorn on port 8000, with `/healthz/` returning 200 plus `APP_COMMIT` only when MySQL is reachable, otherwise sanitized 503. `production_settings` requires `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`, trusted HTTPS origins and explicit database credentials; `DJANGO_SETTINGS_MODULE` selects it only for deployment. Compose consumes `APP_IMAGE` as a validated immutable digest, `SITE_HOST`, and protected secret variables.

- [ ] Write failing Django tests for missing required production settings, debug/secure cookie policy, health success, and database-unavailable 503 with no secret leakage. Run targeted tests to establish failure before implementation.
- [ ] Implement production settings/URLs/health response, preserving development behavior. Use Caddy for known frontend files, collected admin static assets, HTTPS and reverse proxy; ensure API/admin routes always reach Gunicorn and unknown assets do not expose other image files.
- [ ] Build from repository root, copy backend/frontend into image, collect static assets, run as an unprivileged app user, and use Gunicorn without automatic migrations or admin creation. Exclude VCS data, local environments, credentials and reports from build context.
- [ ] Add Compose services for MySQL 8.4, app and Caddy, with persistent data/certificate volumes, database readiness checks, no published database port and no developer mounts. Store runtime environment files outside the checkout.
- [ ] Run targeted tests; validate `docker compose config --quiet` with disposable values. Build image, start it with disposable MySQL, and check health, home, representative frontend assets, API and admin assets without bind mounts. Check a database outage returns 503.
- [ ] Add container smoke job to `CI / required`; retain and publish the exact tested image only after all main CI gates pass. Record registry digest as deployment input. Commit image/configuration and instructions.

### Task 3: Serialized release and rollback

**Files:** Create `.github/workflows/deploy.yml`, `deploy/release.sh`, `deploy/backup.sh`, `deploy/restore.sh`, `deploy/rollback.sh`, and `tools/ci/test_release.py`; extend deployment documentation.

**Interfaces:** `release.sh <ghcr-image@sha256:digest> <40-character-commit>` validates both arguments, acquires a host lock, records previous/current release metadata, backs up MySQL, migrates with the new image, replaces the app, and checks health. `rollback.sh` redeploys the recorded prior digest without reversing schema migrations. Backup/restore scripts require explicit paths and use protected credentials without printing them.

- [ ] Write meaningful failure-path tests around the release script with controlled command doubles: reject invalid image/commit, fail backup/migration before app replacement, fail health honestly, retain previous digest, and serialize conflicting releases. Run them and observe expected failures before adding scripts.
- [ ] Implement finite-timeout release, backup, explicit restore and rollback commands. Preserve data/certificate volumes; no destructive Compose volume deletion. Record release metadata without secrets and document database compatibility requirements.
- [ ] Trigger deployment only from a successful trusted main CI workflow; check repository, event, branch, run SHA and required artifact identity. Treat artifact metadata as untrusted input and validate before shell use. Re-check current main head before mutation, skipping stale queued releases.
- [ ] Use `production` environment restricted to main, minimum workflow permissions, deployment concurrency with cancellation disabled, verified SSH host key, dedicated deployment account and restricted command. Fetch exact image digest from the originating CI run; do not rebuild.
- [ ] Run release failure-path tests and shell/workflow lint. In a disposable stack, demonstrate persistence across app replacement, logical backup/restore and previous-image redeployment. Record any Docker engine limitations honestly. Commit release code.

### Task 4: Account setup, live verification and team handoff

**Files:** Update `docs/deployment/README.md`, `docs/README.md`, `docs/Architecture Diagram Guide.md`, and add dated verification evidence under `docs/deployment/evidence/`. Update affected design/manual/test register documents as applicable while retaining history.

**Interfaces:** User provides GitHub admin configuration and Azure access, without sharing private keys in chat. No live deployment is enabled until CI and hosting prerequisites pass.

- [ ] Inspect repository visibility, default branch, Actions permissions, environment feature availability and user admin access. Confirm GHCR package access policy and required branch check configuration without weakening existing protection.
- [ ] Verify the Azure subscription actually carrying student credit, VM availability and full compute/disk/IP/backup estimate. Present the exact configuration and cost before resource creation; leave account setup pending where authorization or credentials are needed.
- [ ] Walk user through Linux VM setup, Docker, DNS hostname, verified host key, protected VM configuration, off-VM backup storage and GitHub environment credentials/variables. Keep MySQL internal, and limit management access appropriately.
- [ ] Push branch/run CI when authorized and supported. Diagnose pipeline failures, preserve baseline product failures, duplicate-check defect tickets before creating any requested Jira bugs, and keep production deployment disabled while CI is red.
- [ ] After prerequisites pass and merge is authorized, demonstrate passing-main automatic release and a controlled failing-check run which cannot deploy; remove deliberate failure. Verify HTTPS from a separate client, release SHA, quiz flow, assets, data persistence, backup/restore and safe rollback. Link GitHub run evidence.
- [ ] Run a whole-branch review, address findings, and record precisely which Jira acceptance criteria are verified or remain pending. Commit documentation and report outstanding external setup rather than claiming live completion.

## Self-review

All design sections map to the four tasks above. Artifact identity is shared by CI and deployment; production Compose is shared by smoke tests and release scripts. The five review risks each have an owning verification step. External account/resource work is explicitly separated from reviewable repository work; existing product failures remain a hard deployment blocker.
