# CI/CD and Azure deployment

Repository configuration for TRIVIA-58 (hosting), TRIVIA-59 (CI), and TRIVIA-60 (CD).
The school deployment is active at [https://t6trivia.northcentralus.cloudapp.azure.com](https://t6trivia.northcentralus.cloudapp.azure.com), with automatic CD enabled in the recorded setup. Jordan reported successful public user-flow checks on [November 14, 2026](evidence/2026-11-14.md). This documentation update does not re-query live Azure/GitHub settings or billing. See the closeout evidence below and [the November 7 record](evidence/2026-11-07.md) for historical checks.

## Recorded hosting handoff (updated 2026-11-15)

| Item | Recorded setup |
| --- | --- |
| Operator / access | Jordan accepted hosting ownership on November 15, 2026, including operation through the semester deadline and shutdown/cleanup afterward. Jordan operates the Azure subscription and operator SSH key; repository owner is `caytis`. CD uses a dedicated federated Azure identity, not the operator key. |
| Azure layout | Subscription `b5352350-3f6f-4580-8b5b-c228a662df25`; application resource group `team6-trivia-rg`; VM `team6-trivia-vm`, North Central US, Ubuntu 24.04, Standard_B2as_v2 (2 vCPUs / 8 GiB), approximately 32 GiB OS disk. Terraform state storage is separate. |
| Persistence / backups | Persistent MySQL and certificate volumes. Pre-migration logical backups on the VM and in private Blob storage `t6triviabackupb5352350`. Jordan's November 15 decision: keep backups during hosting, then delete local and off-VM copies at shutdown; no retention afterward. Restore rehearsals use disposable data; do not replace the live database for acceptance testing. |
| Budget | The approved setup used student credit, with $99.98 remaining when planned. The earlier estimate was approximately $80–85 for the planned hosting period, including VM/disk/IP/storage. This is a historical estimate, not a current balance or a hard cap; Azure usage must be checked for actual spend. |
| Alerts / deadline | Recorded $90 quarterly budget alerts notify Jordan's UVU account; alerts do not stop spending. The VM deadline is **2026-12-13 07:00 UTC**, midnight December 13 in Denver. The deadline service checks the date before deallocating. Disk, IP and storage charges can continue after VM deallocation; resource cleanup is a separate operator task. |
| Recovery limits | Single VM, no high availability. Image rollback preserves the database/schema. Database restore requires explicit approval of data replacement, downtime and compatibility review, and loses writes newer than the selected backup. No measured recovery-time or recovery-point target is claimed. |

These are the recorded hosting decisions, including Jordan's ownership and backup-lifetime confirmation, not proof of completed team review or a fresh resource inventory. Do not publish private keys, protected environment files, Docker credentials, database dumps or Terraform state as evidence.

### Semester-end cleanup responsibility

Jordan will shut down the project at the agreed December 13 deadline. Backups
remain available during hosting and have no retention requirement after shutdown.
The existing expiry timer only deallocates the VM; it does not delete backups or
stop all resource charges. No automatic backup deletion was added by this policy
update.

At shutdown, disable CD (`DEPLOY_ENABLED=false`) and let active deployment work
finish. Review the Terraform destruction plan and Azure inventory before removing
the project VM/disks, public IP and backup storage, including any retained backup
versions or soft-deleted copies under the actual storage configuration. Confirm
local backup copies are also removed with the project disk. Keep Terraform state
available until application cleanup is complete, then separately review removal
of the dedicated state resources. Verify that no billable project resources
remain. Deleting the data/backups ends recovery; no post-semester recovery is
promised. This checklist records future operator work, not a completed teardown.

## What runs where

```
PR to main ──> Django SQLite + MySQL tests, migrations, three Playwright engines,
               production image smoke and release regression tests
push to main ──> same checks ──> publish the tested image to private GHCR
                └─ any failure: no publication or deployment
successful main CI ──> deployment enabled? ──> latest main commit? ──> Azure VM
Azure VM: Caddy HTTPS/static files ──> Gunicorn/Django ──> internal MySQL 8.4
Before migrations: logical backup ──> protected local disk + private Azure Blob
```

GitHub-hosted runners execute CI; the VM runs the application, not a CI runner.
The same image contains Caddy, Django, frontend and collected admin static files.
App and Caddy run as uid 10001 without published application/database ports.
Production database and certificate volumes persist across application replacement.
Development `docker-compose.yml` remains for local use; never use its default
credentials or `runserver` on the public VM.

## 1. Check repository access and billing

The source repository is public as verified December 2, 2026. The current collaborator has Write access, including
repository secrets/variables. The approved school setup uses GitHub OIDC and Azure
VM Run Command, with no GitHub environment requirement. Main is currently
unprotected; all collaborators who can change its workflows must be trusted.
Owner-only branch protection and policy/billing changes still require the owner
if they become necessary. Deployment remains gated by successful main CI and the
repository activation variable. PR-origin CI cannot trigger a deployment.

Use standard Ubuntu runners. Private Actions minutes and Actions/GHCR storage
have plan limits; monitor the owner's usage. Image artifacts expire after two
days, reports after seven. Keep at least the current and previous GHCR images
for rollback; remove older images only after checking running release metadata.
Do not assume private container storage is unlimited or free.

## 2. Verify CI on a pull request

Workflows live in `.github/workflows/ci.yml` and `deploy.yml`. Actions are pinned
to verified upstream commit SHAs. Runtime: Python 3.12, Node 22, MySQL 8.4;
Python dependencies are pinned in `src/backend/requirements.txt`, production
Gunicorn in `deploy/requirements.txt`, and npm uses the committed lockfile.
OS/base-image patches still follow their upstream tags; rebuild and smoke-test
when updating these. Do not reuse images across changed dependency resolutions.

Open a PR from a feature branch to main. CI must finish before the owner
makes `CI / required` a required branch check. Require PR review for main changes
so deploying automatically does not bypass team review. Fork/PR jobs receive no
deployment secrets and cannot publish images. The aggregate check fails closed
if a required job fails, is cancelled, or is skipped.

The initial backend baseline had 12 failures. The November 7 follow-up updated
gameplay fixtures/API expectations, tested session retention, fixed CLI fallback
grading and blocked generic admin question creation. That recorded snapshot
passed 143 Django tests on SQLite and 138 browser executions (46 per engine),
with explicit IDs reconciling migration `0004`. These are historical counts;
later history/profile work expanded the suite. Use the current commit's required
CI result rather than treating an earlier pass count as today's total.

Local Linux reproduction (repository root unless noted):

```bash
python3.12 -m venv .venv-ci
.venv-ci/bin/pip install -r src/backend/requirements.txt
.venv-ci/bin/python -m unittest tools.ci.test_settings tools.ci.test_release_metadata tools.ci.test_release -v
cd src/backend
../../.venv-ci/bin/python manage.py test trivia --verbosity 2
../../.venv-ci/bin/python manage.py makemigrations --check --dry-run
cd ../..
python3.12 -m venv .venv-ui
.venv-ui/bin/pip install -r tools/ui_tests/requirements.txt
npm ci
npx playwright install --with-deps chromium firefox webkit
UI_TEST_PYTHON="$PWD/.venv-ui/bin/python" npm run test:ui
docker build -f deploy/Dockerfile --build-arg APP_COMMIT="$(git rev-parse HEAD)" -t trivia-ci:tested .
bash tools/ci/smoke_image.sh trivia-ci:tested
```

On Windows, use the virtual environment's `Scripts/python.exe`; shell scripts
require Git Bash or Linux. The `flock` regression runs only on Linux. MySQL tests
require an isolated MySQL 8.4 service and explicit `DB_*` values, then
`DJANGO_SETTINGS_MODULE=backend.ci_mysql_settings ... manage.py test trivia`.
Never use a shared development/production database for this command.
The Playwright harness deliberately uses disposable SQLite; it is separate
from MySQL test evidence. Reports may contain test inputs; keep data synthetic
and do not upload production databases, secrets or application logs as artifacts.

## 3. Prepare Azure (before enabling deployment)

The optional [Terraform setup](../../infra/terraform/README.md) creates these
resources and bootstraps the host. It uses locally reviewed plans, separate
state storage and credential-free CI validation; it does not activate deployment.

1. In Education and Subscriptions, identify the exact subscription carrying the
   $100 student credit. A displayed credit on Education does not mean every
   subscription is covered. Record the subscription, owner, region and expiry.
2. Price the selected Linux VM (start near 2 GB RAM), OS disk, public IPv4,
   backup storage, and traffic in Azure's calculator. Confirm available quota
   and eligible free-service allowances. Configure cost alerts; alerts are not
   a spending cap. Record the estimate and ownership with the team before
   creating resources. No Azure resources are created by these workflows.
3. Provision an Ubuntu LTS VM, persistent disk, stable public IP/DNS hostname
   (an Azure DNS label is sufficient), and allow HTTP/HTTPS to Caddy. Restrict
   operator SSH access. GitHub-hosted runners use the Azure VM agent and do not
   require inbound SSH access.
4. Install Docker Engine/Compose v2.24.4+ (the smoke override uses `!override`),
   Python 3, curl, gzip, util-linux (`flock`) and Azure CLI from official sources.
   Keep the VM patched. Do not install a self-hosted runner on this public VM.
5. Create private Blob storage in the same region, a private `trivia-backups`
   container, and enable the VM system-managed identity. Grant only that
   container's Blob Data Contributor role for backup upload. Role grants need
   the subscription administrator. Configure a 14-day Blob lifecycle policy
   and local-backup cleanup only after restore is proven; review class data
   retention requirements. Storage has a cost, included in the hosting estimate.
6. Create a dedicated `trivia-deploy` Unix account and `/var/lib/trivia` owned
   by it, mode 700. Docker access is effectively root-level on the VM: grant
   it only to the team-approved deployment account. Use a dedicated SSH key,
   not a teammate's personal key, and never paste private keys into chat.

Install reviewed files from `deploy/` under `/opt/trivia/deploy`, root-owned and
not writable by the deploy account. These host scripts and Compose files are
operational configuration: app deployments do not overwrite them from Git.
Review/install host changes explicitly when these files change. Image-baked
Caddy configuration and application assets follow the deployed image digest.

Create `/etc/trivia/production.env` using `deploy/.env.example`, root-owned,
group-readable only by the deployment account (mode 640). Generate independent
random hex keys/passwords, no development defaults. It is shell-sourced by host
scripts, so only an administrator may write it; use LF endings and shell-safe
values. Set the hostname, allowed host, HTTPS trusted origin, database values,
and private backup account/container. Never add it to Git.

Generate/verify the VM's SSH host-key fingerprint through the Azure/operator
console. Do not trust an unverified `ssh-keyscan` result. Install the deployment
public key using the following authorized_keys options, replacing the key:

```
restrict,command="/bin/bash /opt/trivia/deploy/ssh-command.sh" ssh-ed25519 PUBLIC_KEY
```

This key accepts only `release IMAGE_DIGEST COMMIT_SHA`; it cannot start an
interactive shell, tunnel, forward an agent, restore data or run arbitrary SSH
commands. The app code itself still runs with deploy privileges through Docker,
so review all changes to main. Keep operator recovery access separate.

For the current authenticated GHCR setup, log Docker in on the VM as `trivia-deploy`
using a read-packages credential with access to this package. Store its Docker
configuration mode 600; do not put the token in Git, a command argument, logs
or chat. Confirm package access before enabling releases. GitHub's workflow
uses its own scoped `GITHUB_TOKEN` for publication; do not reuse the VM token.

## 4. Collaborator configures GitHub and Azure OIDC

Set `github_deployment_repository = "caytis/team-6-trivia"` in the ignored
Terraform inputs. For GitHub's immutable subject format, also set
`github_deployment_repository_ids = { owner = "123228862", repository = "1357633260" }`.
Verify these public IDs with `gh api repos/caytis/team-6-trivia`; Azure's subject
must exactly match the token subject shown in the Azure Login action logs.
New repositories created after July 15, 2026 use the ID-qualified format by
default. Older repositories can retain the name-only format by leaving IDs null.
See [GitHub OIDC subjects](https://docs.github.com/en/actions/reference/security/oidc#immutable-subject-claims).
Review a fresh plan: enabling this on the existing VM should
add only four identity/trust/permission resources, with no VM replacement or
firewall change. Apply the reviewed plan and read `github_deployment_variables`.

Add its five public values under **Settings → Secrets and variables → Actions →
Variables → Repository variables**:

| Variable | Value |
| --- | --- |
| `AZURE_CLIENT_ID` | Deployment identity client ID from Terraform |
| `AZURE_TENANT_ID` | Identity tenant ID from Terraform |
| `AZURE_SUBSCRIPTION_ID` | Approved student subscription UUID |
| `AZURE_RESOURCE_GROUP` | `team6-trivia-rg` |
| `AZURE_VM_NAME` | `team6-trivia-vm` |

These are identifiers, not passwords. The identity trusts OIDC tokens only from
this repository's `main` ref, with the Azure token-exchange audience. Its custom
role grants VM read and action Run Command in the dedicated application resource
group, enabling remote root commands there. The wrapper invokes the reviewed
release script as `trivia-deploy`, preserves digest/commit validation and checks
the remote exit code explicitly; Azure-agent success alone is not release success.
The workflow needs no GitHub environment, SSH runner connectivity, or long-lived
Azure client secret. Existing repository SSH secrets are unused by this transport
and can be removed after a successful deployment; operator SSH remains available.

Verify Actions can write packages and that the package allows the repository
workflow to publish and the VM credential to pull. Owner billing/policy limits
still apply. Never print the VM's registry credential.

After all required tests are green, the VM configuration has been verified,
and the team authorizes the public release, add repository **variable**
`DEPLOY_ENABLED=true`. Leave it unset while setup is incomplete. This variable
is an activation switch, not a replacement for CI or branch protection.

`workflow_run` deploys only a successful push-origin CI run from this repository
and main. It downloads release metadata from that exact run, validates the
repository/digest/commit and re-checks main immediately before Run Command. A newer
push supersedes queued old runs; a running release is allowed to finish.
GitHub serializes releases, and the host lock rejects competing operator runs.
Run Command can take additional time and returns only the last portion of remote
logs. Missing completion evidence fails the workflow. If the runner times out or
is interrupted, a remote release may still finish: inspect VM release state before
retrying. Only one Azure action Run Command can run on a VM at once.
Only eligible runs enter the deployment queue, which uses GitHub's `queue: max`
so late/failed older CI completions cannot evict a queued current release.
The main-head check is repeated after queuing and immediately before Run Command.

## 5. Release and recovery

Release pulls the published digest and checks its baked OCI commit revision
before starting MySQL or running any image code. It then creates a consistent
logical backup locally, uploads it privately off-VM using managed identity,
runs migrations, replaces app/Caddy, and checks HTTPS home/API/readiness and
the deployed commit. Any failed step fails the workflow. No credentials are
printed. Root/default admin accounts are never created automatically.

Create a production Django administrator manually only if needed, using the
separate operator account and `docker compose ... run --rm app python manage.py
createsuperuser`. Runtime settings reject missing production secrets/hosts.

State lives in `/var/lib/trivia`: `current` is the last healthy image/commit,
`previous` the prior distinct healthy release, and `attempted` the most recent attempt.
Retrying the same image/commit preserves the prior distinct rollback target.
Inspect these files before recovery. If an attempted replacement failed after
migration, the actual container may differ from `current`; its label/health
response identifies what is running. On first-deployment failure there may be
no current/previous state, so repair the failure and retry.

From an operator shell, after reviewing schema compatibility:

```bash
# Failed deployment after replacement: restore last known healthy app.
sudo -u trivia-deploy bash /opt/trivia/deploy/rollback.sh current
# Undo a completed healthy release: deploy the preceding healthy app.
sudo -u trivia-deploy bash /opt/trivia/deploy/rollback.sh previous
```

Rollback changes images and frontend assets, never reverses migrations. Use
backward-compatible migrations. A destructive/incompatible schema change may
require a data restore and downtime. Restore is an explicit destructive
operator action, never a workflow step:

```bash
sudo -u trivia-deploy bash /opt/trivia/deploy/restore.sh /path/to/backup.sql.gz --confirm-data-replacement
```

Restore stops the app/Caddy and leaves them stopped for compatibility review;
use the appropriate rollback target or repaired release afterward. Do not
delete the database/certificate volumes to fix a bad app deployment. Keep
backup/restore rehearsal on a separate disposable stack with test data.
The restore command drops/recreates only the configured application database
before import so tables created after the backup do not survive recovery. On
a replacement VM without `/var/lib/trivia/current`, provide the known recovery
digest explicitly as `APP_IMAGE` (using `sudo -u trivia-deploy env APP_IMAGE=... bash ...`).
First restore the reviewed host files, protected environment, persistent MySQL
service and GHCR access; restore does not provision an empty VM automatically.

For logs, use `docker compose ... logs --tail 100 app caddy` with the protected
environment/Compose path. App/Caddy stdout logs rotate at 10 MB, three files;
no HTTP access log is enabled. Avoid exporting secrets or private user data.
Never attach `.env`, backup files or Docker credentials to Actions/Jira reports.

## Acceptance evidence and remaining closeout

| Check | Recorded evidence / remaining work |
| --- | --- |
| Public HTTPS guest flows | [November 14 user walkthrough](evidence/2026-11-14.md): separate-browser/device access, home, create, play, results and styling passed, user-reported. Device details/screenshots/commit were not supplied. |
| CI and automatic release | Previously observed [successful CI](https://github.com/caytis/team-6-trivia/actions/runs/42446756729) and [successful CD attempt](https://github.com/caytis/team-6-trivia/actions/runs/42446981044/attempts/3), deploying `f8d2a01751c07b34a78f75e28428064a609c5064`. These identify that release, not today's live head. |
| Image identity | That release used `ghcr.io/caytis/team-6-trivia@sha256:78748a2a0fc23b26770d81ad319452cfe19cc2e69765f323042505a25053d65f`. Read the VM's `/var/lib/trivia/current` for the running release when collecting new evidence. |
| Rollback | The earlier rollback to `b0862b9c3e4d8273580689f3a5107ea813743880` and forward restoration to `f8d2a0…` passed HTTPS checks; the session evidence is recorded in [PR 21](https://github.com/caytis/team-6-trivia/pull/21). This was an image rollback, not a live database restore. |
| Persistence, backups and errors | [Historical disposable production-image smoke evidence](evidence/2026-11-07.md) records data surviving app replacement, clean backup/restore and sanitized outage handling. The first VM release also reported off-VM backup upload. Consolidate case/run references in the current test register; the public walkthrough alone does not establish these checks. |
| Hosting choice / ownership | Jordan confirmed ownership, semester-end shutdown and deletion of all project backups at shutdown on November 15. Confirm team review and current cost/credit; no post-shutdown backup retention is required. |
| Documentation / register | README, manual and deployment architecture updated in this branch. Dated workbook execution rows and any affected cumulative SRS/design compilation remain to be reconciled. Existing manual screenshots and whole-system SVG/PDF retain their October provenance. |
| CI/CD rejection evidence | Workflow gates and regression tests cover failure/stale-run rejection; attach controlled live rejection run links if required for TRIVIA-59/60 signoff. Do not infer these from a successful deployment. |

Do not close TRIVIA-58 solely because the site responds. Retain historical evidence,
finish the remaining review/register items and distinguish source/configuration,
isolated automated tests, operator observations and public user verification.

### Documentation verification (2026-11-15)

On the documentation branch, `.venv-ci/Scripts/python.exe src/backend/manage.py
test trivia --verbosity 0` passed **197 tests** against the default isolated
SQLite test database; Django reported no system-check issues. Local Markdown
file targets were checked, the new deployment SVG parsed successfully and was
rendered in headless Chrome for visual inspection. These checks do not constitute
a fresh MySQL/browser regression run, Azure inventory/billing check or live-site
walkthrough. The [October whole-system SVG/PDF](../Architecture%20Diagram%20Guide.md#2-historical-whole-system-architecture-diagram-2026-10-24)
remain dated historical artifacts; the new deployment diagram documents current
hosting separately.

The existing requirements and historical tests remain authoritative. This
pipeline does not certify unfinished login, publication, multiplayer or NFRs.

References: [GitHub environments](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments),
[GitHub container publishing](https://docs.github.com/en/actions/tutorials/publish-packages/publish-docker-images),
[Azure pricing calculator](https://azure.microsoft.com/en-us/pricing/calculator/),
[Azure CLI installation](https://learn.microsoft.com/en-us/cli/azure/install-azure-cli-linux),
[Azure Blob upload](https://learn.microsoft.com/en-us/cli/azure/storage/blob#az-storage-blob-upload).

Local workflow lint uses actionlint 1.7.12 plus ShellCheck 0.11.0. A file-scoped
exception in `.github/actionlint.yaml` handles only its unrecognized `queue`
key: [GitHub officially supports `queue: max`](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-workflow-concurrency).
This exception does not change any CI result, branch gate or deployment condition.

## Password recovery email

Apply migration 0011 through the normal release. Coordinate the environment update with the hosting operator before merging because main deploys automatically. Before deploying this version, add the selected provider's settings to the protected `/etc/trivia/production.env` on the host.

### Azure managed email (hosted VM)

Use the separate [email Terraform root](../../infra/terraform/email/README.md) to provision an Email Communication Service, free Azure-managed sender domain, Communication Service, domain association and resource-scoped permission for the existing VM identity. No new VM, paid custom domain or SMTP password is required. Sending email is metered; include these resources in the semester-end cleanup. Terraform's protected remote state still contains provider-generated resource keys; do not publish or export it.

Set `EMAIL_PROVIDER=azure`, `AZURE_EMAIL_ENDPOINT` and `AZURE_EMAIL_FROM` from the `host_environment` Terraform output, and set `PASSWORD_RESET_ORIGIN=https://t6trivia.northcentralus.cloudapp.azure.com`. The origin must remain trusted and its hostname allowed. The Azure backend authenticates using `ManagedIdentityCredential` from inside the VM container and sends over HTTPS. It does not write reset messages to a file or fall back to logging links. Keep engagement/link tracking disabled.

CD now transfers the public deployment files from the validated CI checkout to `/opt/trivia/releases/<commit>/`. It executes that version's release script, so the container environment matches the tested image instead of relying on cloud-init's original Compose file. After a healthy release, `/opt/trivia/deploy` becomes a symlink to that version. The first promotion preserves the original directory as `deploy.bootstrap.<id>`. A failed release keeps the previous operator path. Existing image rollback instructions remain valid; provisioned email settings must remain compatible with the target image.

### Existing SMTP provider

Set `EMAIL_PROVIDER=smtp` (the default) and use these settings instead:

| Variable | Value |
|---|---|
| `PASSWORD_RESET_ORIGIN` | Public HTTPS origin without a trailing slash, such as `https://t6trivia.northcentralus.cloudapp.azure.com`. It must appear in `DJANGO_CSRF_TRUSTED_ORIGINS` and its hostname must appear in `DJANGO_ALLOWED_HOSTS`. |
| `SMTP_HOST` | SMTP submission hostname. The application uses port 587 with STARTTLS and a five-second socket timeout. |
| `SMTP_USERNAME`, `SMTP_PASSWORD` | SMTP credentials managed in the host's protected environment. Use a provider credential scoped to sending mail. |
| `SMTP_FROM_EMAIL` | From address approved by the provider for the verified sending domain. |

Provision a sending domain and SMTP account, verify the sender and required DNS records with the provider, and allow outbound TCP 587 from the app. Keep Caddy as the sole public entry point because it sets the client IP used by throttling. Keep reset page POST bodies out of request logging and disable provider link tracking or rewriting for reset messages so the fragment reaches the browser intact. See [Django SMTP settings](https://docs.djangoproject.com/en/5.2/topics/email/).

For hosted acceptance with either provider, register a disposable account tied to a team-controlled mailbox and request a reset on the public HTTPS host. Verify that exactly one message arrives (check junk mail too), its URL uses the public HTTPS host, the reset succeeds once, and an old-password sign-in fails. Record the date, host, release SHA, redacted mailbox identity, provider message ID if available, and expected/actual outcomes. Do not record the full URL, password, or message body. The isolated mailbox in automated tests verifies app behavior; provisioned resources alone do not prove mailbox delivery.
