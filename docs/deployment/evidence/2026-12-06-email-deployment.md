# Deployment failure and Azure email setup — December 6, 2026

Failed run: [Deploy production 47692848482](https://github.com/caytis/team-6-trivia/actions/runs/47692848482), source `34da3478419e72019c0ec593520a842e846f6cb7`.

The password management merge introduced required production reset-origin and SMTP settings. CI supplied disposable SMTP values and used the repository Compose file; the VM still had cloud-init's original Compose file, which forwarded none of those settings. The VM's protected environment also contained none of them. The image pull and database backup succeeded, then Django settings import failed with `PASSWORD_RESET_ORIGIN is required`, before migration execution or app replacement. The public health endpoint still reported the previous release `fae97c80a767ba3e647db60744b84aef402e363a` during this investigation.

The fix transports the checked-out public deployment files with each validated release and runs them from a root-owned version directory. Successful release promotion updates the stable operator path; failure preserves the previous path. Azure Communication Services Email is an alternative to SMTP, authenticated with the existing VM system-assigned identity.

Azure setup completed using the separate `trivia-email.tfstate` backend key: six resources added, zero changed, zero destroyed. Resources are `team6-trivia-email`, its Azure-managed domain, `team6-trivia-mail`, their association, a resource-scoped custom role and its VM identity assignment. Engagement tracking is disabled. Public provider/origin/endpoint/sender settings were added atomically to `/etc/trivia/production.env`, preserving ownership and mode `0640`. No SMTP password or access key was copied to the VM/GitHub. Remote Terraform state remains protected and contains provider-generated keys.

An on-VM check obtained a Communication Services token from IMDS and submitted an empty, recipient-free API validation request. Azure returned HTTP 400 as expected, rather than an authentication error; no email was sent. This checks connectivity and authentication, not mailbox delivery or a complete password reset.

Validation on the fix branch:

- 298 Django tests passed on isolated SQLite; no system-check issues.
- 46 configuration/release/harness regression tests passed in Linux, including versioned file installation, failure preservation, repeated attempts and real release-script ordering/locking.
- Production image built successfully. The Azure backend loaded from that image without SMTP settings or sending mail.
- Disposable MySQL container smoke passed migrations through the merge migration, HTTP/static/health checks, persistence, backup/restore and database outage checks. No production data was used.
- Terraform email root validated; formatting, workflow lint and shell lint passed. Migration consistency reported no changes using isolated SQLite settings.

The fix must merge through CI before CD can deploy the Azure-backed application. Hosted mailbox receipt, one-time reset, expired/reused link rejection and old-password rejection remain acceptance steps after deployment. Existing local password feature tests do not certify hosted delivery. Email sending is metered; include this independent Terraform root in semester-end cleanup before deleting the shared resource group/state storage.
