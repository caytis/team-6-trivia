# CI/CD and Azure hosting design

## Intent and decisions

Give Team 6 reproducible feedback on pull requests and automatically deploy each passing push to `main`. The user selected automatic deployment instead of manually triggered releases. Work belongs on `codex/ci-cd-pipeline` in `caytis/team-6-trivia`.

Use the existing Django/DRF, HTML/CSS/JavaScript, MySQL 8.4 and Docker stack. Target one small Azure Linux VM for classroom use. The Azure Education page shows $100 available through September 1, 2027, but the subscription carrying that credit and the exact resource prices must be verified before provisioning. This design does not select a paid plan or authorize resource creation.

## Approaches

- **Selected:** GitHub Actions tests and builds on pull requests and main; successful main builds deploy automatically. This matches the user's desired behavior and removes a routine release action.
- **Alternative:** identical CI with manually triggered deployment. This gives release timing control but was declined by the user.

Proposed implementation choices: GitHub Container Registry stores images; a production Docker Compose stack runs on the VM; Gunicorn runs Django, and Caddy handles HTTPS and frontend/static files. These are builder recommendations, not decisions attributed to the user.

## CI and artifact flow

Version workflows under `.github/workflows/`. Run CI on pull requests targeting main and pushes to main, with minimum permissions and no deployment credentials on pull requests. Use supported, pinned Python/Node/dependency versions after checking package availability and compatibility; retain `npm ci` and the committed lockfile.

Required jobs cover Django tests, migration consistency, a separate MySQL 8.4 integration check, all existing Playwright browser projects, and a production-image startup smoke check without developer mounts. The current Django test command selects SQLite automatically, so MySQL checks need explicit settings. The Playwright harness intentionally uses disposable SQLite. Do not present either as evidence of the other. Preserve failing product checks and report defects rather than disabling them.

Build the deployable image once per commit, including backend and frontend assets. Smoke-test that image; after all required checks pass on main, publish that same image and record its immutable digest. Deploy the digest, not a mutable `latest` tag or a new build on the VM. Retain sanitized reports and traces for a documented period (proposed: seven days) and retain the current and previous release images for rollback.

## Automatic deployment

Use a `production` GitHub environment restricted to main, without a required manual reviewer. CI gates remain mandatory. Couple deployment to the successful main run and verify the exact commit/artifact; no deployment occurs from a PR, failed run, or arbitrary dispatch input.

Serialize deployments using GitHub concurrency plus a VM-side lock. Do not cancel a running migration/deployment. Proposed builder policy: re-check the main revision before starting a queued deployment; deploy only if that run's commit is still the main head. Intermediate commits superseded before deployment are skipped. If a newer main commit fails CI, leave the existing hosted release in place rather than deploying an older queued commit. A new push during an already-started release does not interrupt that release; its passing run can deploy afterward.

Proposed transport: SSH from GitHub-hosted runners to a dedicated deployment account, with a verified host key and narrowly scoped deployment command. Credential creation and access grants are separate setup steps for the user. Never paste private keys into chat. Registry access follows package visibility: prefer a public image only if repository/package publication is appropriate; otherwise configure a protected read credential on the VM. Confirm visibility and admin access during setup.

Keep application/database secrets in protected VM configuration outside Git. Production settings disable debug, require real secrets/hosts/origins, configure secure sessions, and remove default admin credentials and credential logging. Keep MySQL internal to the Compose network. Include persistent database storage, persistent Caddy certificate storage, sanitized logs, and a documented health endpoint.

## Release safety and operations

Before migrations, take a consistent MySQL logical backup to protected storage outside the database container; keep a separate off-VM backup copy and demonstrate restore with test data. Migrations run as a release step and must succeed before replacing the app. Use backward-compatible migrations where possible. Single-VM deployment can have brief downtime; no high-availability guarantee is made.

After release, check public HTTPS, home/frontend/static assets, API/database readiness, and deployed commit. Save release results and the previous digest. On failure, mark the workflow failed and follow the documented rollback procedure; do not automatically reverse database migrations. Demonstrate redeployment of the previous digest in a safe test deployment and state database compatibility limits.

## Delivery order and evidence

1. Implement and verify CI locally; produce GitHub passing and intentional-failure run evidence after the branch is pushed.
2. Prepare the production image, Compose files, health checks and deployment/backup scripts.
3. Walk the user through GitHub environment/secrets and Azure subscription, VM, DNS/HTTPS and access setup. Verify costs before provisioning.
4. Enable automatic main deployment only after hosting and CI prerequisites are verified. Demonstrate persistence, backup/restore, release checks and rollback.

Update README/runbooks and relevant architecture and test evidence for TRIVIA-58, TRIVIA-59 and TRIVIA-60. Document GitHub plan/permission limitations and known product failures. Completion requires real GitHub/Azure evidence, not just authored workflow files. No unrelated feature changes, managed database, Kubernetes, separate CI VM, or custom domain purchase is included.

## Choices left to implementation

Exact filenames, compatible action/dependency versions, region/VM size within confirmed budget, hostname, backup retention/storage within the credit budget, and detailed command structure may be settled during implementation. Any unavailable account permissions or secrets remain explicit setup prerequisites, not reasons to bypass checks.
