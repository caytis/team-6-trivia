# Owner-independent school deployment

Goal: complete the user's approved collaborator-managed deployment approach without
GitHub environment administration or paid runner networking.

Design: remove the workflow's production environment binding. Use GitHub OIDC
from this repository's main branch to a user-assigned Azure identity. Azure action
Run Command runs the existing immutable-image release interface as trivia-deploy.
Operator SSH remains allowlisted. The VM, custom_data, cost controls and storage
are unchanged. The GitHub repository activation variable remains unset.

Files: deploy.yml changes the transport, azure_release.py validates metadata and
remote exit evidence, github-deployment.tf defines optional trust/permissions,
Terraform outputs provide public GitHub variable values; runbooks explain setup.

1. RED: client tests cover exit propagation, missing completion evidence,
   repository/commit validation, exact release command and Azure target.
2. Implement the client, optional Terraform identity/role/trust and workflow;
   mock tests verify main-only trust and constrained permissions. Validate both roots,
   actionlint and Python suites. Explicit custom role scoped to the app resource
   group supports Azure operation polling; it grants only VM read/run-command.
3. Update runbooks; produce a real Azure plan proving identity-only additions,
   no VM or network changes. Review before any apply or deployment activation.
4. Fresh focused review, fixes, commit/push existing PR. Verify Terraform and
   application CI. Do not merge or enable deployment in this change.

User authorization: accepted repository-secret workflow and simpler school-project
setup. Azure Run Command is an implementation choice to remove the runner SSH
network blocker. Issuing commands through this role gives root command execution
on VMs in this dedicated app group (currently one); release runs as trivia-deploy.
There is no long-lived Azure client secret. GitHub variables contain IDs only.
