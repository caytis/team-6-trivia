# Restore production deployment and enable Azure email

**Goal:** Deploy the tested main image with matching host configuration and working password recovery email.

**Architecture:** Send the checked-out, public deployment files with the validated release to a root-owned versioned host directory. Run that version and update the operator path only after success. Add an Azure Communication Services Django backend using the VM identity; provision email separately from VM Terraform so no VM replacement is needed.

1. Reproduce stale host configuration with release transport regression tests; implement versioned deployment file delivery and retain failure markers.
2. Add tests for Azure email selection, message translation and sanitized failure handling. Keep SMTP supported and require complete configuration for the selected provider.
3. Add a separate Terraform email root, managed domain, domain association and resource-scoped VM identity role; include it in CI validation.
4. Provision email, write only public endpoint/sender/origin settings to the protected host environment, and verify Azure authentication without exposing credentials or reset links.
5. Run regression checks, Django suite, Terraform checks and container smoke checks where available. Commit and push only the new branch for review; report what still requires merging and hosted acceptance.
