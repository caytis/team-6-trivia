# Cloud final verification - December 2, 2026

This evidence was collected from the public repository, an independent public clone,
and the existing Azure deployment. Application/runtime revision:
`5d0e00381d1604b4fa5be033eba456f9607ebf5e`.
Published text output has trailing whitespace normalized; result content is retained.
Documentation and the LF checkout fix are on `pipeline`; they do not change application
code. Times in service logs may be UTC on December 3, corresponding to December 2
in America/Denver.

## Contributions and hosting window

Jordan Naegle confirmed that he implemented the Azure hosting, Terraform, GitHub
Actions CI/CD, and deployment scripts. The application is the Team 6 software project;
its other contributors retain credit. Jordan confirmed grading will finish before
the scheduled December 13, 2026, 07:00 UTC shutdown.

## Validation results

| Check | Observed result | Evidence |
| --- | --- | --- |
| Public repository | `visibility: public`; clean HTTPS clone succeeded without stored Git credentials | [Repository metadata](repository.json) |
| Backend | 207 tests passed, SQLite; Python 3.13.1 on Windows | [Raw test output](backend-tests.txt) |
| Configuration/identity/release metadata | 21 tests passed in the Linux production image and with Git Bash on Windows | [Linux output](configuration-tests-linux.txt), [Windows output](configuration-tests-windows-gitbash.txt) |
| Application Terraform | Validate passed; 15 mocked tests passed after the LF checkout fix | [Output](terraform-application-fixed.txt) |
| State Terraform | Validate passed; 2 mocked tests passed | [Output](terraform-state.txt) |
| Production image | Built locally from the clean clone; startup, app replacement/persistence, backup/restore, and sanitized database-outage checks passed | [Smoke output](container-smoke.txt) |
| Real existing Azure plan | Exit 0: no changes; deployed resources match configuration. No apply ran | [Resource action summary](existing-plan-summary.json) |
| Current CI | CI #28 succeeded on main, including MySQL and all three browser engines | [Run metadata/jobs](ci-run.json), [GitHub run](https://github.com/caytis/team-6-trivia/actions/runs/47030358301) |
| Current CD | CD #13 succeeded; actual deploy job completed | [Run metadata/jobs](cd-run.json), [GitHub run](https://github.com/caytis/team-6-trivia/actions/runs/47030994289) |
| Live health and logs | Public health returned the same commit; VM app/database healthy; Gunicorn startup logs inspected | [Host inspection](host-observability.txt) |
| Azure permissions | Deployment identity uses a two-action custom role scoped to the dedicated resource group | [Role definition](deployment-role.json), [Assignment scopes](identity-scopes.json) |
| Tracked credential markers | No known GitHub/AWS token or private-key markers found in reviewed tracked text; no sensitive state/input filenames tracked | [Scope of check](targeted-secret-review.txt) |

The targeted credential check is not a full secret-history or vulnerability audit.
The smoke test uses a disposable local database and removes only its own test stack.
No live database outage, restore, or production service restart was performed.

## Troubleshooting demonstrated

A clean Windows clone initially failed the existing Terraform timer assertion: the
source heredoc acquired CRLF line endings, while the Linux unit was expected to use LF.
Adding `*.tf text eol=lf` to `.gitattributes` and checking out LF Terraform source made
all 15 application tests pass. The assertion was retained, not weakened.

One native Windows shell regression initially selected WSL Bash and failed. Setting
`BASH_EXE` to Git Bash made all 21 configuration tests pass. The same suite also passed
inside the Linux production image. No application change was required for this case.

Azure's cached Storage authentication also initially blocked Terraform planning.
After the operator refreshed the project tenant's Storage sign-in, the real plan
succeeded with no changes. This was an authentication prerequisite, not an apply.

The isolated image smoke check stopped only its disposable database and confirmed
HTTP 503 with a sanitized `status: unavailable` response. It also verified backup
restore and persistence through application replacement. This provides controlled
failure evidence without interrupting the shared website.

## Screenshots

### Successful CI and deployment

![Successful CI #28](ci-28.jpg)

![Successful deployment #13](cd-13.jpg)

### Azure VM and identity

The Azure screenshots are cropped to omit the signed-in account header. The IAM view
is filtered to the deployment identity. Full role actions/scopes are in the JSON files
above because the narrow portal view truncates some labels.

![Running Azure VM](azure-vm.jpg)

![Dedicated deployment identity](azure-deployment-identity.jpg)

### Healthy application

![Public database-aware health response](health.jpg)

![Hosted application homepage](application.jpg)

## Fresh Azure deployment and cleanup

The [isolated deployment results](isolated-deployment-results.md) now record the
approved real apply, cloud-init, public-source application build, HTTPS health,
cloud persistence, managed-identity backup, quiz API/browser walkthrough, and complete
Terraform teardown. The test resource group and matching billable resources were
verified absent after cleanup. The original site remained healthy.

The [original proposal](isolated-deployment-proposal.md) and its action summary preserve
the planned scope. It was approved and executed; it is not a pending action.

Docker manifest inspection with an empty credential configuration (including its
bearer-token exchange) was denied: [method](registry-access.txt),
[raw result](registry-anonymous-manifest.txt). The verified public-source first-install
route avoids that package dependency for an independent reviewer. Normal automated
release/rollback still uses the configured GHCR access and immutable image digests.

State, saved plans, private planning output, credentials, and database backups are
excluded. The screenshots/text results are durable repository files independent of
short-lived Actions artifacts. Text output has trailing whitespace normalized.