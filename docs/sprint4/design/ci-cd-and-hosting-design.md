# Sprint 4 CI CD and hosting design

Reviewed 2026-12-05, revision `4196be80500312da27571f426f1254e812ff11a1`. This record supersedes the copied November 7 proposal for current deployment discussions. The historical original remains at docs/superpowers/specs/2026-11-07-ci-cd-pipeline-design.md.

![Hosting and gated release](../diagrams/hosting-and-deployment.png)

Production uses one Azure Linux VM with Docker Compose services Caddy, Gunicorn/Django and MySQL 8.4. The tested image contains the frontend, collected static assets and backend. Caddy publishes HTTP/HTTPS; internal application/database ports are not published. MySQL data and Caddy state persist in named volumes. Gunicorn starts two workers. This is classroom single-host deployment, not high availability.

Pull requests to main and pushes to main run GitHub-hosted CI. Checks include SQLite and disposable MySQL, migration consistency, browser projects Chromium/Firefox/WebKit, deployment/configuration checks, Terraform and production-image smoke tests. Report artifacts record their own commit and result; a diagram is not a passing-run record.

Only successful main-push CI publishes the exact tested image digest to GHCR. Deployment additionally requires DEPLOY_ENABLED=true, same-repository identity and current-main commit checks. CD runs serially and rechecks main after queuing/preparation. It authenticates using GitHub OIDC and Azure VM Run Command; it does not use an operator SSH secret for automated deployment. Existing access/branch-review policy is separate from these gates.

The VM release script backs up the database locally and to private Azure Blob storage before migrations, replaces the app and checks health. Image rollback does not reverse migrations. Database restore explicitly replaces data and stops app/Caddy for compatibility review; writes newer than the backup may be lost. No recovery-time/point objective is asserted by this source review.

The [architecture guide](architecture-guide.md) describes application boundaries. The [operations runbook](../../deployment/README.md) documents commands, identities, rollback/restore and semester-end cost controls. The public URL is [Team 6 Trivia](https://t6trivia.northcentralus.cloudapp.azure.com). Hosted release identity and cloud health were not revalidated in this documentation task.
