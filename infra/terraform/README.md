# Azure infrastructure for team-6-trivia

This creates the hosting resources for the existing GitHub Actions pipeline.
Infrastructure changes are run locally with an explicitly reviewed Terraform
plan. CI only formats, validates and runs mocked tests; it cannot create Azure
resources. Application releases still use the existing automatic main pipeline.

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
Terraform is already installed on the current workstation; Azure CLI was not
found during implementation. An Azure portal login does not sign Azure CLI in.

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

References: [Terraform AzureRM backend](https://developer.hashicorp.com/terraform/language/backend/azurerm),
[Azure state storage](https://learn.microsoft.com/en-us/azure/terraform/terraform-backend),
[AzureRM resources](https://registry.terraform.io/providers/hashicorp/azurerm/4.81.0/docs),
[Docker Ubuntu installation](https://docs.docker.com/engine/install/ubuntu/),
[Azure CLI Linux installation](https://learn.microsoft.com/en-us/cli/azure/install-azure-cli-linux?pivots=apt).
