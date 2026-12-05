# Team 6 Trivia: Azure infrastructure and automated deployment

## IT 3200 Cloud Computing Final Project

This README is the entry point for the cloud final. Application usage is documented
in the [team user manual](../../docs/user-manual/README.md); this guide covers the
Azure infrastructure and automation for that application.

**Problem:** a shared application needs repeatable hosting, safe releases, durable
storage, and recovery procedures. This project provisions an Azure environment with
Terraform and uses GitHub Actions to test, publish, and deploy a containerized trivia
application over HTTPS.

The application was developed by the Team 6 contributors. Jordan Naegle implemented
the Azure hosting, Terraform, GitHub Actions CI/CD, and deployment scripts, and operates
the recorded Azure deployment. The cloud submission covers infrastructure, identity and
permissions, release automation, validation, and operations; it does not claim sole
authorship of the team application. Preserve team attribution and the repository
license when preparing a public submission, and describe individual contributions.

Infrastructure changes are run locally with a reviewed Terraform plan. CI formats,
validates, and runs mocked Terraform tests; it does not apply infrastructure.
Application releases use the automatic main-branch pipeline after initial setup.

### Required README topics

| Required topic | Where to review |
| --- | --- |
| 1. Project name and description | Introduction above |
| 2. Problem addressed | Introduction above |
| 3. Cloud provider and services | Architecture and resources below |
| 4. Architecture diagram and explanation | Diagram below and [deployment runbook](../../docs/deployment/README.md) |
| 5. Prerequisites and installation | Prerequisites below; [user manual](../../docs/user-manual/README.md) for application usage |
| 6. Configure and deploy | Steps 1-3 below and fresh-clone deployment checklist |
| 7. Terraform deployment instructions | State bootstrap and application provisioning below |
| 8. Identity and required permissions | Identity/security table below and [identity definitions](github-deployment.tf) |
| 9. How to run tests | Credential-free validation and testing sections below |
| 10. CI/CD pipeline | Pipeline section below and [workflow files](../../.github/workflows) |
| 11. Screenshots and implementation results | Evidence and submission checklist below; outstanding captures are marked pending |

### Architecture and resources

![Azure hosting and release architecture](../../docs/architecture-deployment.svg)

GitHub-hosted runners execute CI and publish the tested image to GitHub Container
Registry (GHCR). CD exchanges a GitHub OIDC token for Azure access and invokes the
VM agent. The release script backs up MySQL, uploads the backup to private Azure
Blob Storage, applies migrations, replaces the application, and verifies public
HTTPS responses and the deployed commit.

Public traffic reaches Caddy on ports 80/443 of an Ubuntu Azure VM. Caddy provides
HTTPS and frontend/static files, forwarding API requests to Gunicorn/Django. MySQL
runs on the internal Compose network with a persistent volume. Neither the app port
nor the database port is published on the host. This is a single-VM school deployment;
it does not provide high availability.

Azure services include Virtual Machines, Virtual Network/subnet, Network Security
Group, static Public IP/DNS label, Storage Accounts/Blob containers, managed identities,
federated identity credentials, and Azure RBAC. Optional cost controls add a budget
and a VM self-deallocation role/timer. GitHub Actions and GHCR provide validation,
image distribution, and release orchestration.

### Identity and security

| Identity/control | Purpose and scope |
| --- | --- |
| Interactive Azure operator | Provisions infrastructure and role assignments using the reviewer's own Azure CLI login; separate from runtime identities |
| GitHub deployment managed identity | Main-branch OIDC trust for the configured repository; custom role permits VM read and action Run Command in the dedicated application resource group |
| VM system-assigned identity | Storage Blob Data Contributor scoped to the private backup container |
| State operator | Container-scoped access to the separate Terraform state store |
| Optional VM expiry permission | Deallocate action scoped to this VM |
| GitHub workflow token | Read-only by default; package write in publication and OIDC token permission in deployment |

Run Command permits root-level execution on VMs in its assigned group. Keep that
group dedicated to this application and review/trust code that reaches main.
The hosted configuration uses generated production secrets on the VM, protected
environment files, HTTPS/secure cookies, allowlisted operator SSH, private backup
containers, and identity-based storage access. App/Caddy containers use a non-root
user, read-only filesystems, dropped capabilities, and no-new-privileges.

Local Compose credentials are development examples, not production credentials.
Never publish production environment files, private keys, registry tokens, Terraform
state, saved plans, or database backups. Automated secret/vulnerability scanning is
not currently a stage in the supplied CI workflow.

## What is included

| Root | Resources |
| --- | --- |
| `state/` | Separate resource group, private identity-authenticated state storage/container, versioning/14-day soft delete, container-scoped operator access |
| This directory | Resource group, VNet/subnet, NSG, static Standard public IPv4/DNS label, Ubuntu 24.04 x64 VM/32 GiB OS disk, private backup storage/container, VM identity and container-scoped backup access |

The initial `Standard_B1ms` choice is a configurable starting point, not a
verified price/free-tier entitlement or memory guarantee. Check subscription
credit/expiry, regional quota, SKU availability and the combined VM/disk/IP/two
storage accounts/traffic estimate first. Choose a larger x64 VM if MySQL and
Django exceed the available memory. Terraform does not enforce a spending cap.

The VM, backup storage/container and state resources have `prevent_destroy`.
The provider also retains the OS disk when a VM is deleted. These guards reduce
accidental replacement; they are not backups and do not protect deletion through
the portal or after removing resource configuration/state. Docker data and Caddy
certificates reside on the VM OS disk. Replacing a VM requires an explicit data
recovery plan; Terraform alone cannot restore the database or remount old Docker
data. State/backup resources are separated so app teardown cannot casually remove
the shared state store. No automatic backup expiration is enabled before a real
restore is proven; follow the deployment runbook to choose retention afterward.

## Prerequisites

- Terraform **1.17.1+** (CI tests 1.17.1) and Azure CLI on your computer.
- Azure subscription permission to create the resources and assign roles, such
  as Owner or Contributor plus appropriate role-assignment permission.
- Two **different ed25519 public keys**: operator (`trivia-admin`, sudo-capable)
  and deployment (`trivia-deploy`, forced command). Keep both private keys out of
  this repository, Terraform inputs, plan files, cloud-init and chat.
- Choose unique lowercase DNS/storage names and a region that supports your SKU.

Install Azure CLI using [Microsoft's Windows instructions](https://learn.microsoft.com/en-us/cli/azure/install-azure-cli-windows).
Install both tools on the reviewer workstation and verify them with `terraform version`
and `az version`. An Azure portal login does not sign Azure CLI in.

From the repository root in PowerShell:

```powershell
az login
az account set --subscription YOUR_STUDENT_SUBSCRIPTION_UUID
az account show --query '{name:name,id:id,state:state}'
az ad signed-in-user show --query id --output tsv
```

Check deployment policy separately from VM SKU/quota. A listed location or
available SKU does not mean the subscription's policy permits resource creation:

```powershell
$triviaSubscription = az account show --query id --output tsv
az policy assignment list --scope "/subscriptions/$triviaSubscription" --disable-scope-strict-match --query "[?name=='sys.regionrestriction'].parameters.listOfAllowedLocations.value" --output json
```

When that assignment returns an allowlist, choose a `location` on it for both
roots, then check SKU/quota and prices in that region. An empty result does not
prove unrestricted deployment; inspect inherited/custom policies if Azure denies
a resource. The defaults and examples are starting values, not a claim that a
particular student subscription permits them.

Use that **user object ID** for `operator_object_id` in the state root. The
bootstrap assumes an interactive user, not a service principal. Provider auto-
registration is disabled; register these explicitly if the subscription has not
already enabled them, then confirm their registration state:

```powershell
az provider register --namespace Microsoft.Compute --wait
az provider register --namespace Microsoft.Network --wait
az provider register --namespace Microsoft.Storage --wait
```

## 1. Bootstrap shared state storage once

```powershell
Copy-Item infra/terraform/state/terraform.tfvars.example infra/terraform/state/terraform.tfvars
# Edit the copy: subscription ID, region, unique storage name, operator object ID.
terraform -chdir=infra/terraform/state init -input=false -lockfile=readonly
terraform -chdir=infra/terraform/state plan '-out=state.tfplan'
# Review resources, region and costs; this next command creates billed resources.
terraform -chdir=infra/terraform/state apply state.tfplan
terraform -chdir=infra/terraform/state output application_backend
```

The bootstrap root deliberately uses **local state** to avoid depending on the
store it is creating. Keep its ignored `state/terraform.tfstate` and backup in
protected operator storage; do not hand the bootstrap to another operator without
its state, or rerun it expecting Terraform to discover existing resources. Grant
other operators container-scoped data access deliberately. State may contain
sensitive provider attributes even though we never pass production passwords.

For the app root, Azure Blob provides shared state locking and version recovery.
Wait for the new role assignment to propagate before initializing it. A 403 is a
permissions/propagation issue, not a reason to enable shared storage keys.

## 2. Configure and plan the app infrastructure

```powershell
Copy-Item infra/terraform/backend.hcl.example infra/terraform/backend.hcl
# Fill backend.hcl from application_backend output (nonsecret names/IDs).
Copy-Item infra/terraform/terraform.tfvars.example infra/terraform/terraform.tfvars
# Fill real subscription, names, keys and SSH CIDRs. Examples are placeholders.
terraform -chdir=infra/terraform init -reconfigure '-backend-config=backend.hcl' -input=false -lockfile=readonly
terraform -chdir=infra/terraform plan '-out=hosting.tfplan'
```

Review that the plan targets the intended student subscription, creates only the
expected resources and contains no unintended replacement/deletion. Once you
approve that exact plan and estimate:

```powershell
terraform -chdir=infra/terraform apply hosting.tfplan
terraform -chdir=infra/terraform output
```

Saved plans and state are sensitive and ignored by Git. Do not upload them as
Actions artifacts. Delete obsolete local plans after applying; re-plan when
inputs or code change. Backend authentication uses Azure CLI/Entra, not a storage
account key. The configuration targets public Azure.

### Recovering a policy-denied partial bootstrap

If Azure creates the state resource group but rejects the storage account with
`RequestDisallowedByAzure`, preserve `state/terraform.tfstate`. Do not delete the
group or remove Terraform's lifecycle guards to retry. Choose an allowed storage
region and set the optional `resource_group_location` to the existing group's
metadata location in `state/terraform.tfvars`, for example:

```hcl
location                = "westus3" # Actual storage region, policy-approved.
resource_group_location = "westus2" # Existing group metadata; leave unchanged.
```

Azure permits a resource group's metadata location to differ from its resources.
Re-plan to replace the **saved plan file**, not the resource group. Expect the
existing group unchanged and only the remaining resources to be added. Check
the plan before applying; never reuse the stale plan from the failed attempt.

### SSH connectivity is an explicit choice

`ssh_source_cidrs` must include your current **public IPv4 /32** for operator
access. Documentation addresses such as `203.0.113.10/32`
will not permit your real connection. The configuration refuses empty allowlists
and prefixes broader than /8; use the narrowest practical ranges.

The workflow uses GitHub OIDC and Azure VM Run Command, so deployment runners do
not need inbound SSH access. Set `github_deployment_repository` to your exact
owner/repository to create the optional identity, main-only federated trust and
VM-read/Run-Command role in the dedicated app resource group. This enables root
command execution on VMs in that group; the wrapper runs releases as trivia-deploy.
No firewall change, paid static-egress runner, or client secret is needed. Use the
`github_deployment_variables` output for public GitHub repository variables.

## 3. Check cloud-init and complete the deployment handoff

Terraform provisioning success does not mean cloud-init finished. Use the
`operator_ssh` output to log in, then:

```bash
sudo cloud-init status --wait
sudo test -f /var/lib/trivia/bootstrap-complete
sudo docker version
sudo docker compose version
az version
```

Cloud-init installs Docker/Compose and Azure CLI from their vendor APT
repositories, prepares the deployment accounts/directories, installs reviewed
host files under `/opt/trivia/deploy`, and creates
`/etc/trivia/production.env` as `root:trivia-deploy` mode 640. Database/Django
secrets are randomly generated **on the VM**, not in Terraform or outputs. Do
not print that file into CI logs. Docker access gives the deployment account
root-equivalent control; only trusted reviewed main code should be deployed.

The deploy key is installed with `restrict` and the existing forced release
command; it cannot be used for an interactive operator shell. Separately:

1. Configure private GHCR pull credentials as `trivia-deploy`, keeping the Docker
   credential file mode 600. Use the deployment runbook's least-privilege package
   access instructions. Terraform does not distribute registry credentials.
2. Configure the five OIDC repository variables from `github_deployment_variables`
   following the deployment runbook. Retain separate operator recovery SSH access.
3. Confirm hostname/HTTPS, backup identity permissions and private backup upload;
   perform the first release and a controlled restore check following
   [the deployment runbook](../../docs/deployment/README.md).
4. Keep `DEPLOY_ENABLED` unset until OIDC permissions, VM-agent connectivity,
   current green main CI and release authorization are ready. Enabling the flag
   does not itself rerun a previous workflow; a subsequent eligible successful
   main push triggers the deployment workflow.

The VM identity's backup role can take time to propagate. First release must
fail safely if backup upload is not authorized; retry after resolving access.

## Changes and recovery

For a live DNS-label rename, first set `bootstrap_site_host` to the original
provisioning hostname, then change `dns_label`. This preserves the existing VM's
immutable cloud-init bytes. Review the plan: only the public IP DNS label should
change, with no VM replacement. Separately update `SITE_HOST`,
`DJANGO_ALLOWED_HOSTS` and `DJANGO_CSRF_TRUSTED_ORIGINS` in the protected live
environment, then recreate app/Caddy with the current image. Check HTTPS at the
new hostname. Preserve passwords, database volumes and the pinned bootstrap host.

### Optional school-project cost controls

The `cost_controls` object in the example inputs installs a one-time persistent
systemd timer. The example cutoff is **December 13, 2026, 00:00 America/Denver**
(07:00 UTC). At that time the VM's managed identity requests its own Azure
deallocation using IMDS and the ARM API. Its custom role permits only
`Microsoft.Compute/virtualMachines/deallocate/action`, assigned only to that VM.
Requests retry every five minutes while the VM is still running, because an
accepted asynchronous request may later fail. A boot-time check resumes attempts
after a reboot; before the deadline that check does nothing.
No daily shutdown is configured. Set the desired deadline before VM creation:
later cloud-init edits can propose replacement, blocked by `prevent_destroy`.

This also creates a **subscription-wide quarterly alert budget**. With a $90
budget, actual-cost notifications are sent at $45, $72 and $90. A quarter spanning
October through December avoids a December monthly reset and counts existing
subscription usage too. Budget amounts use the subscription's billing currency.
The recipient stays in ignored local inputs, not in this repository.

After provisioning and cloud-init completion, verify on the VM:

```bash
sudo systemctl list-timers --all trivia-expire.timer
sudo systemctl cat trivia-expire.timer trivia-expire.service
```

Do not manually start `trivia-expire.service` to test live deallocation. Verify
the Azure budget in Cost Management > Budgets too.
Alerts do not stop spending or guarantee a cap. Deallocation ends VM compute
charges; disks, static IP and storage remain billable. Agree on backup retention
and cleanup after the course. The timer depends on working VM services, managed
identity permissions and Azure connectivity; it is not a guaranteed billing cap.

Use the same remote backend and plan before every infrastructure apply. Cloud-
init is first-boot configuration. Editing its contents or embedded `deploy/`
files can propose VM replacement, which `prevent_destroy` deliberately blocks.
Install reviewed host-script updates through the separate operator account;
do not remove the lifecycle guard just to make an update apply. App image
releases do not change VM configuration or require Terraform.

For class teardown, first make and verify an off-VM backup, agree on retention,
and explicitly review removal of the lifecycle guards and any retained disks/IPs
or storage. An ordinary `terraform destroy` is intentionally blocked. Keep the
state-store bootstrap state recoverable until all managed resources are retired.

## Credential-free validation

These commands download a locked provider and run **mocked plans only**. They
do not require Azure login and do not prove real quota, image/SKU availability,
role propagation, APT installation, runner connectivity, cost or recovery.

```powershell
terraform -chdir=infra/terraform fmt -check -recursive
terraform -chdir=infra/terraform init -backend=false -input=false -lockfile=readonly
terraform -chdir=infra/terraform validate
terraform -chdir=infra/terraform test
terraform -chdir=infra/terraform/state init -backend=false -input=false -lockfile=readonly
terraform -chdir=infra/terraform/state validate
terraform -chdir=infra/terraform/state test
```

CI runs both roots and includes their result in `CI / required`. No Azure
credentials or automatic infrastructure applies are added to GitHub Actions.

## Fresh-clone deployment checklist

Clone the **whole repository**, not only this directory: cloud-init and Docker builds
read `deploy/` and `src/`. Run workstation commands from the repository root. Use your
own Azure subscription/login, public SSH keys, permitted region, resource names, DNS
label, storage names, and separate Terraform state. Do not point a reviewer deployment
at the existing team's backend or production resources.

1. Install prerequisites and register Azure providers as described above.
2. Configure/apply the separate `state/` root and configure the application backend.
3. Fill application inputs and apply the reviewed plan in steps 1-2. For automated
   deployment, set `github_deployment_repository` to the repository that will run
   Actions. Supply its actual owner/repository IDs when using immutable OIDC subjects.
4. Complete cloud-init and authorized GHCR pull access in step 3. **Do not replace the
   original team's Actions variables or redirect its live deployment for a review.**
   A reviewer needs their own Azure resources/state, not administration of the team's
   GitHub repository. Verify the first release directly on the new VM as below.
5. For independent automated CD, use a fork/separate repository you control, complete
   the image allowlist/source-label adaptations below, and create OIDC trust for that
   repository. Only in that isolated repository, set `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`,
   `AZURE_SUBSCRIPTION_ID`, `AZURE_RESOURCE_GROUP`, and `AZURE_VM_NAME` from its Terraform
   output. Set `DEPLOY_ENABLED=true` after setup, push an intended main change, and
   verify its CI/CD. The original repository's CI/CD is already demonstrated by the
   evidence record and continues to target the team VM.

### Operator first release on an independent VM

After cloud-init and authorized registry access are ready, an operator can use the
installed release script without changing GitHub's production variables. Select a
tested original-repository image digest and its matching 40-character commit from
[the recorded release](evidence/2026-12-02/release.json), or a newer verified release.
On the **new reviewer VM**, replace both placeholders and run:

```bash
sudo -iu trivia-deploy /bin/bash /opt/trivia/deploy/release.sh \
  'ghcr.io/caytis/team-6-trivia@sha256:REPLACE_WITH_TESTED_DIGEST' \
  'REPLACE_WITH_MATCHING_40_CHARACTER_COMMIT'
```

This invokes the same backup, migration, health, and commit checks used by automated
CD. It is an initial operator release, not evidence of independent automated CD.
Confirm the new hostname's `/healthz/` response and sample quiz flow, and record the
commit/date/results. The original package currently denies anonymous manifest access;
resolve authorized pull access before attempting this path. Making the source public
alone does not remove that prerequisite.

### Reviewer source-build first installation (no private image access)

For a **new empty reviewer VM**, the application can instead be built from public
source. This path was verified in the isolated Azure test. It requires no original
team GHCR token and does not change the original repository's deployment variables.
The source build was verified on `Standard_B2as_v2` with 8 GiB RAM; the example
`Standard_B1ms` size has not been verified for this build. After Terraform provisioning
and cloud-init completion, enter an operator root shell
with `sudo -i`, then run the following. Use the recorded application commit or another
reviewed/tested commit. Do not run this first-install path on an existing application
VM or database; normal upgrades use the release/backup procedures above.

```bash
set -euo pipefail
umask 022 # Preserve runtime-readable source modes inside the image.
test -f /var/lib/trivia/bootstrap-complete
test ! -e /var/lib/trivia/current
if docker volume inspect trivia-production_mysql_data >/dev/null 2>&1; then
  echo 'Existing application data found; use the release/recovery runbook.' >&2
  exit 2
fi
review_commit=5d0e00381d1604b4fa5be033eba456f9607ebf5e
review_source="$(mktemp -d /var/tmp/trivia-review.XXXXXX)"
curl --fail --silent --show-error --location \
  "https://github.com/caytis/team-6-trivia/archive/$review_commit.tar.gz" \
  | tar --no-same-owner --no-same-permissions -xz --strip-components=1 -C "$review_source"
docker build -f "$review_source/deploy/Dockerfile" \
  --build-arg "APP_COMMIT=$review_commit" -t "trivia-review:$review_commit" "$review_source"
sudo -iu trivia-deploy env REVIEW_COMMIT="$review_commit" bash <<'BASH'
set -euo pipefail
source /opt/trivia/deploy/lib.sh
load_config
export APP_IMAGE="trivia-review:$REVIEW_COMMIT"
dc config --quiet
dc up -d --wait --wait-timeout 180 db
dc run --rm --no-deps app python manage.py migrate --noinput < /dev/null
dc up -d --wait --wait-timeout 180 app caddy
check_release "$REVIEW_COMMIT"
BASH
```

The Docker commands that can read standard input must receive `< /dev/null` when
used inside a shell heredoc, so they cannot consume later commands. HTTPS certificate
issuance can take time; the existing release check retries transient startup errors.
A successful check verifies HTTPS home/API/static files and database-aware health
with the expected commit. Use the deployed hostname for a sample quiz walkthrough.

This is a manual initial validation path using a locally tagged image. It does not
publish an image, initialize `current`/`previous` immutable-release metadata, or prove
independent automated CD. The GHCR-specific rollback/restore helpers require their
normal immutable image setup; do not treat the local tag as a recovery digest. The
original project's automated pipeline remains separately demonstrated in the evidence.

### If using a separate public repository

A new repository needs more than copied workflows. CI publishes images under
`ghcr.io/<owner>/<repository>`, but [deploy/lib.sh](../../deploy/lib.sh) currently
restricts release digests to `ghcr.io/caytis/team-6-trivia`. Update that allowlist
and associated regression expectations before using another repository's image.
Keep immutable-digest and commit verification. The source label in
[deploy/Dockerfile](../../deploy/Dockerfile) should also reflect the new repository.
These adaptations are pending; this README does not implement them.

Configure Azure OIDC trust for the new repository and its IDs, set Actions variables,
and verify GHCR publication/pull access for its package. A public repository does not
establish that its container package is publicly pullable. The current handoff assumes
authenticated VM pulls; document package access or implement and verify a public-image
path. Retain team attribution/license and publish only authorized material.

## CI/CD pipeline

- Pull requests targeting main and pushes to main run [CI](../../.github/workflows/ci.yml).
- Checks cover both Terraform roots, backend tests on SQLite and MySQL 8.4, migration
  consistency, Playwright on Chromium/Firefox/WebKit, production-image smoke tests,
  and release/configuration regression tests.
- `CI / required` fails unless all required jobs succeed. A successful main push
  publishes the exact tested image to GHCR and records its immutable digest/commit.
- [CD](../../.github/workflows/deploy.yml) accepts only successful push-origin main CI
  from this repository with deployment enabled. It rejects superseded commits,
  serializes deployments, and authenticates through Azure OIDC.
- Releases back up before migrations and validate public HTTPS and the running commit.
  Image rollback is separate from database restore; see the runbook.

Terraform apply remains a workstation provisioning step. Automated application releases
do not eliminate the initial infrastructure, registry, and configuration handoff.

## Testing and validation

On Windows, set `$env:BASH_EXE = 'C:\Program Files\Git\bin\bash.exe'` before running
the shell-based configuration regression suite. Linux CI uses Bash directly.
Terraform source is pinned to LF through `.gitattributes` so embedded Linux units
remain consistent in Windows clones.

Run the credential-free Terraform checks above. Their mocked providers do not prove
that a real Azure apply succeeds in a fresh subscription.

Backend/browser setup and reproduction commands are in the
[testing guide](../../docs/sprint2/ui-testing.md) and
[deployment runbook](../../docs/deployment/README.md#2-verify-ci-on-a-pull-request).
For example, with the documented Python test environment installed, run this from
the repository root using that environment's Python interpreter:

```powershell
python src/backend/manage.py test trivia --verbosity 2
```

This default command uses isolated SQLite. CI separately tests MySQL and the production
image. The [image smoke scenario](../../tools/ci/smoke_image.sh) checks startup, health,
persistence through app replacement, backup/restore, and database-outage behavior on
a disposable Compose project. Do not run destructive outage/restore experiments on
the shared hosted database. See also the
[deployment regression tests](../../src/backend/trivia/test_deployment.py).

| Fresh deployment scenario | Expected result |
| --- | --- |
| Terraform apply with reviewer-specific inputs | Intended resources provision in the selected subscription |
| Passing main CI and CD | Tests pass, image publishes, deployment job succeeds |
| Public `/healthz/` request | `status: ok`, matching release commit, and successful database query |
| Sample quiz creation/play | Questions, answers, and results work through the hosted API |
| Isolated database outage | HTTP 503 without database error details |
| Disposable backup/restore or app replacement | Test data is restored or persists as appropriate |

Record observed outcomes for the submitted revision; expected results alone are not
execution evidence.

## Monitoring, logs, and troubleshooting

The [health endpoint](../../src/backend/backend/health.py) runs `SELECT 1` against the
database. It returns HTTP 503 on database failure and the application commit on success.
Compose checks app/database health; release checks verify public HTTPS, API/static
responses, and the expected commit. These are application-level checks, not a claim
of an Azure Monitor dashboard or continuous external uptime alerts.

From a workstation, check the deployed hostname:

```powershell
Invoke-RestMethod 'https://YOUR_DEPLOYED_HOST/healthz/'
```

After a successful first release creates `/var/lib/trivia/current`, an operator can
inspect status and recent logs on the VM using this Bash session. `current` contains
the immutable image digest and commit on one line:

```bash
sudo -iu trivia-deploy bash <<'BASH'
set -euo pipefail
source /opt/trivia/deploy/lib.sh
load_config
read -r APP_IMAGE deployed_commit < /var/lib/trivia/current
export APP_IMAGE
dc ps
dc logs --tail 100 app caddy
BASH
```

Logs rotate at 10 MB with three files per service. Gunicorn/Django errors and Caddy
operational logs are available; HTTP access logs are not enabled. Inspect logs locally
and redact secrets/user data before capturing evidence. For bootstrap failures, inspect
cloud-init status/logs. For release failures, review the Actions job and current/attempted
release metadata before retrying. Follow the
[recovery runbook](../../docs/deployment/README.md#5-release-and-recovery).

## Evidence and submission checklist

See the [December 2 verification record](evidence/2026-12-02/README.md) for current
test results, screenshots, contribution statement, live logs/health, real Terraform
no-change plan, and successful isolated provisioning/application deployment/cleanup. The original repository is now public; a separate copy
and repository migration are not needed for this submission.

### Implementation screenshots

These screenshots were captured during the **December 2, 2026 verification**. They
show the recorded deployment and test results, rather than a live view of the latest
revision. Full execution details are in the [verification record](evidence/2026-12-02/README.md).

#### CI/CD execution

| Successful CI checks | Successful production deployment |
| --- | --- |
| ![GitHub Actions CI run 28 passed Terraform, database, browser, and production-image checks](evidence/2026-12-02/ci-28.jpg) | ![GitHub Actions production deployment run 13 succeeded](evidence/2026-12-02/cd-13.jpg) |

#### Azure hosting and identity

| Running application VM | Dedicated deployment identity |
| --- | --- |
| ![Azure overview showing the team application VM running](evidence/2026-12-02/azure-vm.jpg) | ![Azure IAM showing the filtered deployment managed identity and its custom role](evidence/2026-12-02/azure-deployment-identity.jpg) |

The IAM portal view truncates some labels; the [role definition](evidence/2026-12-02/deployment-role.json)
and [assignment scope](evidence/2026-12-02/identity-scopes.json) provide the full permission details.

#### Fresh deployment verification

| New resources provisioned by Terraform | Completed quiz on the new deployment |
| --- | --- |
| ![Azure resource group containing the isolated Terraform test infrastructure](evidence/2026-12-02/isolated-azure-resources.jpg) | ![A synthetic quiz completed with a score of 1 out of 1 on the isolated Azure deployment](evidence/2026-12-02/isolated-quiz-results.jpg) |

The isolated environment was deleted after testing. See its [apply transcript](evidence/2026-12-02/isolated-apply.txt),
[health screenshot](evidence/2026-12-02/isolated-health.jpg), and
[deployment and cleanup results](evidence/2026-12-02/isolated-deployment-results.md).
The original hosted application is separate from that disposable test environment.

Earlier November deployment and rollback records remain linked in the
[historical runbook](../../docs/deployment/README.md#acceptance-evidence-and-remaining-closeout).
Use the December 2 record for the current observed runtime revision and results.

Before submitting the public repository URL in Canvas by **December 9, 2026,
11:59 p.m.**, complete these items:

- [x] Confirm the original submission repository is public and includes source/configuration files.
- [x] Record Jordan's confirmed cloud contributions and retain team attribution/license.
- [x] Verify a clean source clone and real isolated Azure deployment with new names/state,
      operator credentials, public-source first installation, and documented results/limitations.
- [x] Repository migration is not needed: the original repository is public and its CI/CD works.
- [x] Capture Azure VM/identity, CI/CD, health, and application screenshots with durable test output.
- [x] Record actual Terraform apply/teardown output and fresh Azure infrastructure, health,
      and completed-quiz screenshots in the isolated deployment results.
- [x] Capture live health/startup logs and isolated outage/restore troubleshooting evidence.
- [x] Store selected screenshots/results as repository files instead of relying on expiring artifacts.
- [x] Record application/runtime revision `5d0e003` across CI/CD and both deployments;
      the pipeline branch adds documentation, evidence, and the verified Terraform LF rule.
- [x] Jordan confirmed grading finishes before the December 13, 2026 at 07:00 UTC shutdown;
      the host inspection confirms the expected timer. Continue operating the site until then.

This checklist tracks remaining submission work. Updating this README does not
provision resources, change visibility/workflows, or certify all final criteria.

References: [Terraform AzureRM backend](https://developer.hashicorp.com/terraform/language/backend/azurerm),
[Azure state storage](https://learn.microsoft.com/en-us/azure/terraform/terraform-backend),
[AzureRM resources](https://registry.terraform.io/providers/hashicorp/azurerm/4.81.0/docs),
[Docker Ubuntu installation](https://docs.docker.com/engine/install/ubuntu/),
[Azure CLI Linux installation](https://learn.microsoft.com/en-us/cli/azure/install-azure-cli-linux?pivots=apt).


The [isolated Azure results](evidence/2026-12-02/isolated-deployment-results.md) include
new infrastructure and application execution proof. Temporary resources were removed;
the original hosted application continues operating for grading.
