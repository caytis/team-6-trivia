# Isolated Azure deployment verification

Approved test scope: up to $2, no more than two hours, then deletion of only the
disposable test resources. Recorded window: 11.9 minutes. VM + public-IP
retail estimate for that window: approximately USD 0.0159, before
disk/storage/operations/traffic. This is an estimate, not a settled Azure invoice.

## Actual results

| Stage | Result | Evidence |
| --- | --- | --- |
| Terraform apply | 13 created, 0 changed, 0 destroyed | [Apply transcript excerpt](isolated-apply.txt), [planned actions](isolated-plan-summary.json) |
| Cloud-init | Completed; bootstrap marker present | [VM execution output](isolated-source-result.txt) |
| Public source build | Production Dockerfile built application revision 5d0e003 on Standard_B2as_v2 (8 GiB) | [VM execution output](isolated-source-result.txt) |
| HTTPS readiness | Home/API/static checks and database-aware health passed with expected commit | [Health screenshot](isolated-health.jpg) |
| Cloud persistence | Synthetic category survived app replacement | [VM execution output](isolated-source-result.txt) |
| Managed-identity backup | Logical backup uploaded to new private container | [VM execution output](isolated-source-result.txt) |
| Quiz API | Create/play/answer/complete passed, score 1/1 | [API output](isolated-api-result.json), [guarded synthetic scenario](isolated-api-scenario.py) |
| Browser walkthrough | Played the synthetic quiz, submitted True, and observed 1/1 results | [Result screenshot](isolated-quiz-results.jpg) |
| Terraform teardown | 13 destroyed after verifying every deletion was in the test group | [Destroy transcript excerpt](isolated-destroy.txt) |
| Azure cleanup | Test resource group no longer exists; subscription inventory has no matching test VM, disk, IP, network, or storage | [Empty resource inventory](isolated-cleanup-resources.json) |
| Original deployment | Still healthy at revision 5d0e003 after cleanup | Existing hosted health endpoint checked again |

![New infrastructure provisioned by Terraform](isolated-azure-resources.jpg)

![Fresh cloud deployment health](isolated-health.jpg)

![Completed quiz on fresh cloud deployment](isolated-quiz-results.jpg)

## Scope and limitations

The test used a clean public source clone, new resource names, and isolated local
Terraform state in the existing UVU subscription. It used the operator's own Azure
CLI login and newly generated VM production secrets; it did not copy a team GHCR
credential. New remote state-store bootstrap and other Azure tenants/subscriptions
were not tested. The existing production remote backend was separately checked by
a successful no-change plan.

The first application installation was built from public source and started with
production Compose. It was a manual reviewer-validation route, not a new CD pipeline;
the existing GitHub Actions CI/CD runs are separate evidence. Locally tagged images
do not initialize immutable current/previous release metadata, and the normal
GHCR-specific image rollback/restore helpers require their normal registry setup.

An initial operator-script run allowed Docker to consume the remaining heredoc stdin.
It was corrected by redirecting input for Docker run/exec commands. Success was then
verified through explicit stage markers, public API assertions, and a browser quiz
walkthrough. A transient TLS issuance error was retried successfully by the existing
health-check routine; the final public HTTPS responses were successful.

Cleanup modified lifecycle guards and OS-disk deletion behavior only in the disposable
local test copy. The original source protections and live deployment were unchanged.
The temporary hostname is now retired; screenshots and text results remain available.
No credentials, saved Terraform plans/state, or database backups are published.