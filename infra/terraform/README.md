# Team 6 Trivia: Cloud Deployment

**Jordan Naegle | IT 3200 Final Project**

## 1. Project overview

For my final project, I built the Azure infrastructure and CI/CD pipeline for Team 6 Trivia. The website lets users create and play quizzes. My team developed the application for another class, and I completed the Azure hosting, Terraform, GitHub Actions workflows, and deployment scripts.

The problem I wanted to solve was getting our application online and keeping updates consistent. I used Terraform to make the infrastructure repeatable and GitHub Actions to test changes before deploying them. I also added HTTPS, persistent database storage, backups, and health checks.

- [Hosted application](https://t6trivia.northcentralus.cloudapp.azure.com)
- [GitHub repository](https://github.com/caytis/team-6-trivia)
- [Application user manual](../../docs/user-manual/README.md)

The hosted application is scheduled to shut down on December 13, 2026, after grading.

## 2. Architecture and Azure services

![Cloud architecture and deployment flow](../../docs/architecture-deployment.svg)

A user's browser connects to Caddy over HTTPS. Caddy serves the frontend and sends API requests to the Django application running with Gunicorn. Django stores quizzes, accounts, and results in MySQL. These services run in Docker Compose on one Ubuntu VM. MySQL uses a persistent volume, so replacing the application container does not erase its data.

GitHub Actions runs the tests and builds the application image. A successful main-branch build is published to GitHub Container Registry (GHCR). The deployment workflow signs in to Azure with OIDC and uses the VM agent to run the release script. That script backs up the database, applies migrations, starts the new image, and checks the website. Backups are also uploaded to private Azure Blob Storage.

| Service | How I used it |
| --- | --- |
| Azure Virtual Machine | Hosts Caddy, Django/Gunicorn, and MySQL. The verified setup used Ubuntu 24.04 and Standard_B2as_v2 with 2 vCPUs and 8 GiB RAM. |
| Virtual Network, subnet, and Network Security Group | Connect the VM and control incoming traffic. Public web traffic uses ports 80/443; SSH is restricted to the configured operator IP range. |
| Static Public IP and DNS label | Give the website a consistent address. |
| Azure Blob Storage | Stores private database backups and the separate Terraform state backend. |
| Managed identities, OIDC, and Azure RBAC | Allow deployment and backup tasks to use the permissions they need. |

The infrastructure is defined in [main.tf](main.tf), [cloud-init.tf](cloud-init.tf), and [github-deployment.tf](github-deployment.tf). The application is in [src](../../src), production configuration is in [deploy](../../deploy), and the workflows are in [.github/workflows](../../.github/workflows).

## 3. Identity management and security

I separated the account that creates infrastructure from the identities used by the running solution.

| Identity | Required permissions |
| --- | --- |
| GitHub deployment managed identity | A custom role with VM read and Run Command actions, scoped to the application's resource group. OIDC trust is restricted to the configured repository's main branch. |
| VM system-assigned identity | Storage Blob Data Contributor on the backup container. This lets the VM upload backups without a storage account key. |
| Terraform state operator | Storage Blob Data Contributor on the separate state container. |
| Optional shutdown identity permission | Only the deallocate action on its own VM. |

The GitHub deployment role can run commands on VMs in its resource group, so I keep that group dedicated to this project. The application and deployment identities do not use Owner or Administrator roles. The person provisioning the environment needs permission to create Azure resources and assign these roles.

Other security measures include:

- HTTPS, secure cookies, and explicit allowed hostnames in production.
- Random database passwords and a Django secret generated on the VM. They are stored in a protected environment file and are not Terraform inputs or GitHub source files.
- Private backup/state containers with identity-based access.
- Non-root application containers with read-only filesystems and dropped capabilities.
- No published MySQL or Django container ports; public requests go through Caddy.
- Git ignore rules for credentials, Terraform state, inputs, and saved plans. Local development example credentials are not used by the hosted application.

The [role definition](evidence/2026-12-02/deployment-role.json) and [assignment scope](evidence/2026-12-02/identity-scopes.json) show the deployed permissions.

## 4. Setup and deployment

### Prerequisites

Install [Terraform 1.17.1 or newer within version 1.x](https://developer.hashicorp.com/terraform/install), [Azure CLI](https://learn.microsoft.com/en-us/cli/azure/install-azure-cli-windows), Git, and an SSH client. Use an Azure subscription where you can create resources and assign roles. Choose a region and VM size allowed by that subscription. Creating these resources has an Azure cost.

Create two separate Ed25519 SSH key pairs: one for the operator and one for deployment. Put only their `.pub` contents in the Terraform inputs. Keep private keys on your computer. The source-build instructions below were verified with `Standard_B2as_v2`; the smaller size in the example inputs was not used for that test.

Clone the entire repository. Run the following PowerShell commands from its root:

```powershell
git clone https://github.com/caytis/team-6-trivia.git
cd team-6-trivia
az login
az account set --subscription YOUR_SUBSCRIPTION_ID
az ad signed-in-user show --query id --output tsv
```

Save the returned user object ID for `operator_object_id`. Register the providers if needed:

```powershell
az provider register --namespace Microsoft.Compute --wait
az provider register --namespace Microsoft.Network --wait
az provider register --namespace Microsoft.Storage --wait
```

Use your own resource names, credentials, and state when deploying another copy. Keep the existing team's Azure resources and GitHub deployment variables intact.

### A. Create the Terraform state storage

Copy [state/terraform.tfvars.example](state/terraform.tfvars.example) to `state/terraform.tfvars` and fill in your subscription ID, allowed region, unique storage name, and operator object ID.

```powershell
Copy-Item infra/terraform/state/terraform.tfvars.example infra/terraform/state/terraform.tfvars
# Edit the copied file before continuing.
terraform -chdir=infra/terraform/state init -input=false -lockfile=readonly
terraform -chdir=infra/terraform/state plan '-out=state.tfplan'
# Review the plan, then create the resources.
terraform -chdir=infra/terraform/state apply state.tfplan
terraform -chdir=infra/terraform/state output application_backend
```

This first step uses local state to create the storage backend. Keep that state file private and available for future changes. The application infrastructure below uses Azure Blob state storage with locking and version recovery. Allow time for the new state-container role to take effect; if application initialization returns 403, confirm that permission and retry after it propagates.

### B. Provision the application infrastructure

Copy the example files, then edit them before running Terraform:

```powershell
Copy-Item infra/terraform/backend.hcl.example infra/terraform/backend.hcl
Copy-Item infra/terraform/terraform.tfvars.example infra/terraform/terraform.tfvars
```

| File | Values to fill in |
| --- | --- |
| `backend.hcl` | Copy the resource group, storage account, container, state key, and subscription values from `application_backend`. |
| `terraform.tfvars` | Your subscription ID, a unique `name` prefix, allowed `location`, `vm_size`, unique `dns_label` and `backup_storage_name`, both public SSH keys, and your public IPv4 `/32` in `ssh_source_cidrs`. |

Use `vm_size = "Standard_B2as_v2"` to match the verified setup, subject to your subscription's quota. The example IP `203.0.113.10/32` must be replaced with your own public IP. Leave optional cost controls unset unless you intend to configure a shutdown date and budget.

```powershell
terraform -chdir=infra/terraform init -reconfigure '-backend-config=backend.hcl' -input=false -lockfile=readonly
terraform -chdir=infra/terraform plan '-out=hosting.tfplan'
# Review the resources and subscription before applying.
terraform -chdir=infra/terraform apply hosting.tfplan
terraform -chdir=infra/terraform output
```

Terraform creates the VM, network, firewall rules, backup storage, and permissions. Cloud-init installs Docker/Compose and Azure CLI, prepares the deployment account, and generates production secrets on the VM. Use the `operator_ssh` output to connect. If your key uses a custom filename, specify the operator private key and the `vm_host` output:

```powershell
ssh -i PATH_TO_OPERATOR_PRIVATE_KEY trivia-admin@YOUR_VM_HOST
```

Once connected, wait for setup:

```bash
sudo cloud-init status --wait
sudo test -f /var/lib/trivia/bootstrap-complete
sudo docker compose version
```

### C. Start a new copy from public source

The team's GHCR image currently requires authorized pull access. To evaluate a separate copy without that credential, build the application from the public repository. This path is for a **new, empty VM**. For the recorded test, I used commit `5d0e00381d1604b4fa5be033eba456f9607ebf5e`. Run `git rev-parse HEAD` on your computer to get the commit from the version you cloned.

On the new VM, enter a root shell with `sudo -i`. Replace `PASTE_YOUR_CLONED_COMMIT_HERE` below, then run:

```bash
set -euo pipefail
umask 022
test -f /var/lib/trivia/bootstrap-complete
test ! -e /var/lib/trivia/current
if docker volume inspect trivia-production_mysql_data >/dev/null 2>&1; then
  echo 'Existing application data found; use the deployment runbook.' >&2
  exit 2
fi
review_commit=PASTE_YOUR_CLONED_COMMIT_HERE
[[ "$review_commit" =~ ^[0-9a-f]{40}$ ]]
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
dc up -d --wait --wait-timeout 180 db
dc run --rm --no-deps app python manage.py migrate --noinput < /dev/null
dc up -d --wait --wait-timeout 180 app caddy
check_release "$REVIEW_COMMIT"
BASH
```

Open `https://<vm_host>` using the hostname from Terraform's output. A successful check confirms HTTPS, the API/static files, database connectivity, and the expected commit. Create and play a sample quiz using the [user manual](../../docs/user-manual/README.md).

This is an initial manual installation using a local image. It does not configure automated CD or the `current`/`previous` release records used by the GHCR rollback tools. For the hosted project's regular releases, use the CI/CD setup below and the [deployment runbook](../../docs/deployment/README.md).

## 5. CI/CD pipeline

I used two GitHub Actions workflows: [ci.yml](../../.github/workflows/ci.yml) and [deploy.yml](../../.github/workflows/deploy.yml).

1. A pull request to main or a push to main starts CI.
2. CI validates/tests Terraform, runs Django tests on SQLite and MySQL, checks migrations, runs Playwright on Chromium/Firefox/WebKit, and builds/smoke-tests the production image. Test reports are also saved as artifacts.
3. `CI / required` checks that all required jobs passed. A successful main push publishes the exact tested image to GHCR with its commit and immutable digest.
4. When deployment is enabled, a successful push-origin main CI run starts CD. It checks that the commit is still current and signs in to Azure using short-lived OIDC authentication.
5. The VM release script uploads a database backup, applies migrations, starts the image, and checks HTTPS and the running commit. A failed required check stops the release process.

Terraform provisioning is run from the workstation; GitHub Actions automates application releases after the initial setup.

For deployment automation in a repository you control, set `github_deployment_repository` and its owner/repository IDs in the Terraform inputs. Terraform outputs the five `AZURE_*` repository variables in `github_deployment_variables`. Add those variables, configure authorized GHCR pulls on the VM, and set `DEPLOY_ENABLED=true` after setup. The [runbook](../../docs/deployment/README.md#4-collaborator-configures-github-and-azure-oidc) has the configuration steps. A different repository also needs the image-repository checks in [lib.sh](../../deploy/lib.sh) and [restore.sh](../../deploy/restore.sh), the Docker image source label, and related tests updated to its image name.

## 6. Testing and results

The results below were recorded on **December 2, 2026**, using application commit `5d0e003`. The [Actions page](https://github.com/caytis/team-6-trivia/actions) shows checks for newer commits.

| Test | Result | Evidence |
| --- | --- | --- |
| Django backend | 207 tests passed on SQLite; CI separately passed on MySQL | [Backend output](evidence/2026-12-02/backend-tests.txt), [CI run](https://github.com/caytis/team-6-trivia/actions/runs/47030358301) |
| Deployment/configuration checks | 21 tests passed on Linux and Windows with Git Bash | [Output](evidence/2026-12-02/configuration-tests-linux.txt) |
| Terraform | 15 application and 2 state tests passed with mocked providers | [Application tests](evidence/2026-12-02/terraform-application-fixed.txt), [State tests](evidence/2026-12-02/terraform-state.txt) |
| Production image | Startup, persistence after app replacement, backup/restore, and database-outage checks passed | [Smoke output](evidence/2026-12-02/container-smoke.txt) |
| Fresh Azure deployment | 13 resources created; cloud-init, HTTPS, quiz API/browser flow, persistence, and managed-identity backup passed | [Apply output](evidence/2026-12-02/isolated-apply.txt), [Cloud results](evidence/2026-12-02/isolated-deployment-results.md) |
| Cleanup | All 13 temporary resources destroyed; original site stayed healthy | [Destroy output](evidence/2026-12-02/isolated-destroy.txt) |

The cloud test used new resources and local test state in my existing subscription. Creating a new remote state backend in another subscription was not part of that test. The existing production backend was checked with a real Terraform plan that reported no changes.

### Run Terraform checks

These commands validate the code and run mocked plans without creating Azure resources:

```powershell
terraform -chdir=infra/terraform fmt -check -recursive
terraform -chdir=infra/terraform init -backend=false -input=false -lockfile=readonly
terraform -chdir=infra/terraform validate
terraform -chdir=infra/terraform test
terraform -chdir=infra/terraform/state init -backend=false -input=false -lockfile=readonly
terraform -chdir=infra/terraform/state validate
terraform -chdir=infra/terraform/state test
```

### Run backend and browser tests

For local SQLite tests, install Python 3.12 and Node.js 22. From the repository root in PowerShell:

```powershell
python -m venv .venv-ui
.\.venv-ui\Scripts\python.exe -m pip install -r tools/ui_tests/requirements.txt
.\.venv-ui\Scripts\python.exe src/backend/manage.py test trivia --verbosity 2
npm ci
npx playwright install chromium firefox webkit
$env:UI_TEST_PYTHON = (Resolve-Path .venv-ui/Scripts/python.exe).Path
npm run test:ui
```

The browser harness creates a disposable SQLite database. MySQL validation runs separately in CI. For a production-image test, run this in Git Bash or Linux with Docker running:

```bash
docker build -f deploy/Dockerfile --build-arg APP_COMMIT="$(git rev-parse HEAD)" -t trivia-review:local .
bash tools/ci/smoke_image.sh trivia-review:local
```

The smoke script stops its test database and checks that health returns a sanitized HTTP 503. It also checks backup/restore and data persistence. These tests use disposable data, not the shared hosted database.

## 7. Monitoring and logs

I added a database-aware [health endpoint](../../src/backend/backend/health.py) at `/healthz/`. It runs `SELECT 1` against MySQL and returns the application commit when healthy. It returns HTTP 503 if the database is unavailable. Docker checks service health, and the release script checks the public site after deployment.

```powershell
Invoke-RestMethod 'https://YOUR_DEPLOYED_HOST/healthz/'
```

To inspect recent startup/error logs on a normal deployed release, connect to the VM and run:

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

For a source-build test copy, set `APP_IMAGE` to its `trivia-review:<commit>` tag instead of reading `current`. I use health status, the reported commit, Actions logs, and container logs to check a failed deployment. The [recorded host logs](evidence/2026-12-02/host-observability.txt) show healthy services and Gunicorn startup. Logs rotate at 10 MB with three files per service.

Backups and rollback instructions are in the [deployment runbook](../../docs/deployment/README.md#5-release-and-recovery). The Terraform configuration protects the VM/storage with `prevent_destroy` and retains the OS disk. Teardown needs an intentional cleanup plan that accounts for those protections and retained resources.

## 8. Screenshots

These screenshots are from the December 2 verification. The isolated test environment was removed afterward; the original hosted application is separate.

### Successful CI and deployment

| CI checks passed | Production deployment passed |
| --- | --- |
| ![CI run 28 with passing Terraform, database, browser, and image checks](evidence/2026-12-02/ci-28.jpg) | ![Successful production deployment run 13](evidence/2026-12-02/cd-13.jpg) |

### Azure resources and identity

| Running application VM | Deployment managed identity |
| --- | --- |
| ![Azure overview showing the application VM running](evidence/2026-12-02/azure-vm.jpg) | ![Azure IAM showing the deployment identity and custom role](evidence/2026-12-02/azure-deployment-identity.jpg) |

### Fresh deployment and working application

| New Terraform resources | Completed quiz |
| --- | --- |
| ![Isolated Azure resource group provisioned by Terraform](evidence/2026-12-02/isolated-azure-resources.jpg) | ![Quiz completed with a score of 1 out of 1 on the new Azure deployment](evidence/2026-12-02/isolated-quiz-results.jpg) |

The [full evidence folder](evidence/2026-12-02/README.md) includes health screenshots, test output, permissions, and deployment/cleanup records.
