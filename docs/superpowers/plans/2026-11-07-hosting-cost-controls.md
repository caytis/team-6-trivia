# Hosting Cost Controls Implementation Plan

**Goal:** Add the user-approved UVU spending alerts and December 13 cutoff before creating the VM, within the $99.98 remaining-credit allowance.

**Approach:** Optional Terraform cost-controls object creates a subscription budget and a narrowly scoped VM self-deallocation role. Cloud-init installs a persistent systemd timer and a small IMDS-authenticated deallocation client. No VM provisioning in this change; regenerate the reviewed hosting plan afterward.

**Local decisions:** December 13, 2026 at 00:00 America/Denver is 07:00 UTC. Use 2-vCPU/8-GiB B2as v2 in policy-approved North Central US ($0.0752/hour), providing more margin over the longer runtime than D2as v4. Keep existing state storage unchanged in West US 3. Budget emails use the user's explicitly selected UVU account, stored only in ignored local settings. Budget alerts notify; they do not cap spending. Disk/IP/storage charges persist after VM deallocation.

- [ ] Add a failing timer-rendering regression and deallocation-client boundary tests.
- [ ] Implement optional budget, restricted role, persistent timer and IMDS client. Validate formatted Terraform and credential-free tests.
- [ ] Update local inputs, review the new real plan, document the limits and verify date/cost calculations.
- [ ] Request focused review, push the change and confirm required Terraform CI checks. Do not apply the hosting plan.
