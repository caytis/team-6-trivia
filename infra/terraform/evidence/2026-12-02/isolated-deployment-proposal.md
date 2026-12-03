# Isolated Azure deployment proposal

Status: approved and executed, then fully cleaned up. See the
[actual deployment and cleanup results](isolated-deployment-results.md).
The following records the original plan scope.

- Subscription: the existing UVU trivia project subscription.
- Region: North Central US.
- Resource group: `trivia-final-review-1202-rg`.
- VM: `trivia-final-review-1202-vm`, Standard_B2as_v2 (2 vCPU, 8 GiB), Ubuntu 24.04.
- DNS label / backup storage name: `t6finalreview1202b535`.
- Plan result: **13 additions, 0 changes, 0 deletions**.
- SSH: existing operator/deployment public keys and operator allowlist; no private keys copied.
- Permissions: backup access for the new VM identity at its new private container.
- No additional GitHub deployment identity or subscription budget; no changes to
  the original pipeline's repository variables or live resources.

The application configuration was planned in an isolated clone with a local test
backend, using the real Azure provider and unique input names. The temporary backend
substitution is confined to that clone, not committed to the project. This preview
does not prove successful provisioning, quota, first-boot completion, or first release.
The normal reviewer instructions above use a separate remote state bootstrap.

The proposed test would check Terraform apply, cloud-init, configured identities,
and an isolated first application release, then clean up only its test resources.
The user approved a two-hour window and a $2 spending ceiling before apply.
Do not reuse this historical saved plan; create and review a new plan for any future test. The first-release image access must be resolved without
copying production credentials into public evidence.

Microsoft retail rates checked December 2, 2026: Linux B2as v2 is $0.0752/hour,
Standard static IPv4 is $0.005/hour, and the S4 LRS managed disk is $1.536/month
plus operations. Blob storage/transactions and any outbound traffic are additional.
These are retail estimates, not a guaranteed bill or verified remaining student credit.
See [Microsoft's Retail Prices API](https://learn.microsoft.com/en-us/rest/api/cost-management/retail-prices/azure-retail-prices).

The full saved plan and real inputs are local private artifacts and are not committed.
Only the [resource action summary](isolated-plan-summary.json) is published. Re-plan
if inputs, source, authentication, or Azure conditions change before applying.

Cleanup must account for `prevent_destroy` and retained OS disks: change lifecycle
guards only in the disposable test copy, review a destroy plan scoped to this test
state, and verify the test resource group and any retained disk/IP/storage are gone.
Never remove guards or destroy state for the original `team6-trivia-rg` deployment.