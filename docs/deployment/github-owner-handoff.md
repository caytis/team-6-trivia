# GitHub owner setup for Team 6 Trivia

**Optional earlier SSH/environment approach.** The team subsequently approved
collaborator-managed GitHub OIDC / Azure VM Run Command instead. The active setup
is in [the deployment runbook](README.md#4-collaborator-configures-github-and-azure-oidc).
The steps below are retained as an owner-managed alternative, not prerequisites
for the current workflow. Restoring that alternative requires a workflow change.

For Caytis, the owner of `caytis/team-6-trivia`.

Jordan has provisioned the Azure VM, verified its initial setup, and configured
the deployment account's GitHub Container Registry login. The remaining work
includes owner-only GitHub settings and secure runner connectivity. Deployment
must remain disabled until the readiness checks below are complete.

The intended behavior is: pull requests run tests; a successful push to `main`
publishes the tested container; deployment then updates the Azure application
automatically. There is no separate human approval for each deployment.

## 1. Check repository ownership and plan

Sign in as `caytis` and open:

https://github.com/caytis/team-6-trivia/settings

Jordan currently has Write access and receives a 404 on owner-only settings.
You can perform the following setup yourself; granting Jordan admin access or
transferring the repository is not necessary for this approach.

Because this repository is private, environments, environment secrets, and
deployment branch restrictions require GitHub Pro for a personal-account owner,
or an applicable organization plan. If GitHub requests an upgrade, stop and
coordinate with Jordan before purchasing anything or changing repository
visibility. Your account may already have eligible student benefits.

Reference: [GitHub environments](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments).

## 2. Create the production environment

Open:

https://github.com/caytis/team-6-trivia/settings/environments

1. Click **New environment**.
2. Name it exactly `production` and choose **Configure environment**.
3. Under **Deployment branches and tags**, choose **Selected branches and tags**.
4. Add a **Branch** rule matching exactly `main`. Do not add a wildcard or tag rule.
5. Leave **Required reviewers** and **Wait timer** unconfigured for the agreed
   automatic deployment policy. Pull-request review can still be required.

## 3. Add four environment secrets

On the `production` environment page, use **Add environment secret** for each
entry. Names must match exactly. Add them as secrets, not environment variables.

| Secret name | Value |
| --- | --- |
| `AZURE_VM_HOST` | `team6-trivia-jordan-b5352350.northcentralus.cloudapp.azure.com` |
| `AZURE_VM_USER` | `trivia-deploy` |
| `AZURE_SSH_PRIVATE_KEY` | The complete dedicated deployment private key supplied securely by Jordan. |
| `AZURE_SSH_KNOWN_HOSTS` | The complete, independently verified OpenSSH known-hosts line supplied by Jordan. |

Jordan's dedicated deployment key is the local file
`C:\Users\jorda\.ssh\team6-trivia-deploy`, without the `.pub` extension. Preserve
the full multiline key, including its BEGIN and END lines. The separate
`team6-trivia-operator` key is for administration and must not be added here.
The deployment key must support noninteractive authentication; the current
workflow does not unlock a passphrase-protected key.

The known-hosts value has this shape:

```text
team6-trivia-jordan-b5352350.northcentralus.cloudapp.azure.com ssh-ed25519 BASE64_PUBLIC_HOST_KEY
```

`BASE64_PUBLIC_HOST_KEY` above is a placeholder. A `SHA256:...` fingerprint alone
is not a known-hosts line. Jordan should retrieve and verify the public host key
through Azure's authenticated VM Run Command before supplying the final line.

For the private key, use a password manager's secure sharing feature or enter it
together during a controlled setup session. Do not put it in repository files,
issues, pull requests, or ordinary team chat. The VM's package-read token is
already stored on the VM and does not belong in these four secrets. The workflow
uses GitHub's built-in `GITHUB_TOKEN` to publish images; you do not need to create
an Azure password or publishing personal access token for it.

## 4. Check Actions and package access

Open **Settings → Actions → General**:

1. Ensure GitHub Actions is enabled for this repository.
2. Ensure the action policy permits the actions referenced by PR #19, including
   GitHub's checkout/setup/artifact actions and HashiCorp's setup-terraform action.
3. Check that the owner's Actions minutes, package storage, and billing settings
   allow the workflows to run. Azure student credit does not cover GitHub usage.

The CI publishing job explicitly requests `packages: write`. You do not need to
give every workflow broad read/write access or enable workflows to approve PRs.

After the first successful CI push on `main`, the container package should be
published as `ghcr.io/caytis/team-6-trivia`. In that package's **Package settings**,
verify it is connected to this repository, remains private, and the repository's
Actions have write access. Verify Jordan's GitHub account can read the package,
either through inherited repository permissions or an explicit package grant.
Jordan will then test an actual image pull on the VM; Docker login success alone
does not prove access to this particular package.

Reference: [Package access and inheritance](https://docs.github.com/en/packages/learn-github-packages/configuring-a-packages-access-control-and-visibility).

## 5. Protect main and review the PR

In **Settings → Branches**, add or update a protection rule for `main`:

1. Require a pull request before merging.
2. Require status checks to pass, selecting the exact check **`CI / required`**
   from the CI workflow. If it is absent, wait for a recent PR CI run to finish.
3. Require the branch to be up to date before merging.
4. Leave force pushes and branch deletion disabled. Apply protection to
   administrators as well where the plan/UI supports it.

The aggregate check requires the Django, browser, production-container, and
Terraform jobs to succeed. Review the complete changes in:

https://github.com/caytis/team-6-trivia/pull/19

When the team approves the changes and the latest required checks pass, mark the
draft ready and merge it. Keep `DEPLOY_ENABLED` unset: merging with this switch
unset runs CI and publishes the tested image, but does not deploy to the VM.

Reference: [Branch protection](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches).

## 6. Coordinate the remaining deployment readiness work

Before activating deployment, Jordan must confirm all of the following:

- A successful `main` CI run has published its tested image and release metadata.
- The VM can pull that exact private image using its saved package credential.
- GitHub Actions can securely reach the VM's SSH endpoint. The existing Azure
  SSH allowlist covers Jordan's operator access; standard GitHub-hosted runners
  do not have one fixed outbound IP. A runner connectivity solution still needs
  to be selected, configured, and tested. Do not open SSH to the whole Internet
  or install a self-hosted runner on this public application VM as a shortcut.
- A controlled first release succeeds, including migrations, HTTPS/health
  checks, and private off-VM backup upload; a controlled restore check is done.
- The SSH host key and all four environment secrets match the actual VM.

Creating the GitHub environment does not complete these VM/network checks.

## 7. Enable automatic deployment only after readiness is confirmed

Open **Settings → Secrets and variables → Actions → Variables**. Under
**Repository variables**, choose **New repository variable**:

| Name | Value |
| --- | --- |
| `DEPLOY_ENABLED` | `true` |

This must be a repository **variable**, not a secret. Its name and lowercase
value must match exactly. Do not add it during the earlier setup steps.

Setting the variable does not deploy an older build. After activation, the next
reviewed push or merge to `main` must complete CI successfully. Then check the
**Deploy production** workflow in the Actions tab and have Jordan verify the live
site and deployed commit.

To pause future automatic deployments, delete this variable or set it to
`false`. This does not stop an already-running deployment or shut down the VM.

## What to send back to Jordan

Confirm which steps are complete and whether any GitHub plan/access restriction
blocked setup. Share secret names only, never their values. In particular,
confirm the `production` environment, `main` deployment rule, four secret names,
Actions/package permissions, and `CI / required` branch protection. Leave
`DEPLOY_ENABLED` unset until Jordan confirms readiness.
