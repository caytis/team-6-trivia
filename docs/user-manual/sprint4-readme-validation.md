# Sprint 4 README verification

**Status: In progress.** The root README is drafted against the current implementation. Final release instructions, a fresh normal-product startup and an independent teammate walkthrough remain pending. Existing automated UI checks are supporting evidence, not a substitute for following the README on a clean MySQL environment.

## Revision and environment

- Date: November 30, 2026, America/Denver.
- Branch: `codex/trivia-78-readme-user-manual`.
- Base commit: `ce2b2c0e5f3e6e4964c8ae99fa1e1d57ba13dd2f` (`Sprint 4 folder`). README edits are uncommitted at this check; record the final documentation/release commit during the independent walkthrough.
- Host: Windows, PowerShell. Supporting UI checks used Python 3.13.1, Django 5.2.18, DRF 3.18.3, Node.js 22.11.0 and the configured Playwright Chromium project.
- Product reference configuration: Docker Python 3.12 and MySQL 8.4. Supporting tests used the existing launcher on port 8765 and a newly migrated disposable SQLite database; they did not touch the development/hosted database.

## Work completed

Created [the root user manual](../../README.md) with environment requirements, source acquisition, numbered Docker startup/checkpoints, normal stop/restart, explicit optional manual Python/MySQL setup, sample data creation through the UI, a complete quiz example, accounts/history/profile, timer behavior, public/unlisted sharing and troubleshooting. No separate npm/frontend startup is implied.

Reconciled the documentation index and illustrated guide with the root manual. Corrected older statements about MySQL 8.0, absence of publication visibility and the timer. Kept historical screenshots and the original teammate checklist labeled as history rather than inventing a new walkthrough. Application code and configuration were not changed.

## Checks on November 30

| Check | Observed result | Scope |
| --- | --- | --- |
| `docker compose config --services` at repository root | Passed: `db` and `web` | Configuration recognition only; does not prove startup |
| `docker version --format '{{.Server.Version}}'` | Blocked: Docker Desktop Linux engine pipe not found | Docker client is installed; engine was not running. No product defect inferred |
| Source/configuration audit | Completed against Dockerfile, entrypoint, Compose, settings, requirement pins and current frontend controls | Supports documented commands/behavior, not execution of every workflow |
| Selected existing Playwright cases | 4 passed in 17.7 seconds, zero failed/skipped | Chromium and fresh SQLite harness only; details below |
| Markdown link and whitespace checks | Local file targets and root navigation checked; `git diff --check` passed for changed documentation | Excludes historical artifact content and external service availability |
| Hosted home retrieval | The web retrieval tool could not access the URL | No availability or outage conclusion; a real-browser walkthrough remains pending |

Supporting UI command from the repository root:

```powershell
$env:UI_TEST_PYTHON = (Resolve-Path .venv-ui/Scripts/python.exe).Path
node node_modules/@playwright/test/cli.js test --project=chromium --grep 'TC-S2-UI-007|TC-S2-UI-015|TC-HIS-UI-001|TC-PRO-UI-002'
```

| Existing case | Result | What was exercised |
| --- | --- | --- |
| TC-S2-UI-007 | Pass | Create all three question types and a new category; reload saved quiz |
| TC-S2-UI-015 | Pass | Guest gameplay, feedback, score/review and fresh replay from results |
| TC-HIS-UI-001 | Pass | Registration, completed signed-in attempt and saved history summary |
| TC-PRO-UI-002 | Pass | Save normalized display name, refresh, log out and sign back in |

The gameplay test deliberately includes a wrong answer and expects 2/3; the README's all-correct sample expects 3/3 under the same one-point-per-correct-answer rule. The compact [execution record](sprint4-readme-ui-checks.json) retains the actual case outcomes. Generated full reports remain in the ignored Playwright report/output folders and may be replaced by later runs. No new test cases were added and no product defects were found in these four cases.

## Remaining acceptance work

1. Start Docker Desktop in Linux-container mode and follow only the root README from a clean checkout or extracted submission with an isolated fresh database. Verify dependency download/build, health/startup, migrations, first launch and the exact three-question example. Retain data from other development stacks; do not reset a teammate's existing database to simulate a clean install.
2. If the optional non-Docker route is retained as supported, independently execute its dependency installation, local MySQL setup, environment variables, migration and startup commands on a fresh supported environment. It is currently source-reviewed, not freshly executed.
3. Verify hosted access in a real browser without changing production data unnecessarily, then perform agreed controlled user workflows. Record site/release identity, browser, date and actual outcomes.
4. When the team selects the final release scope, update only instructions for features actually delivered. Current source has no leaderboard page, profile statistics, History-entry replay, difficulty catalog filter, password reset/change or staff QA dashboard. Do not wait for optional features excluded from the submission.
5. Have a teammate follow only the final README, record the tested commit/environment and complete the table below. Correct documentation omissions; document actual product defects in separate Jira bugs after checking for duplicates.
6. Link the final instructions and verification evidence from the cumulative submission as appropriate; include the root README in the final source archive. Keep TRIVIA-78 In Progress until the final acceptance evidence is available.

## Independent walkthrough record

| Field | Entry |
| --- | --- |
| Tester and date/time | Pending |
| Final branch and commit | Pending |
| OS/browser and versions | Pending |
| Docker/Compose or Python/MySQL versions | Pending |
| Clean environment/database and source archive used | Pending |
| Hosted release identity if tested | Pending |

| Step | Expected | Actual outcome and evidence | Status |
| --- | --- | --- | --- |
| Prerequisites and source | README gives sufficient tools and correct working directory | Pending | Not run |
| Build/configuration/migrations | Commands complete without undocumented setup | Pending | Not run |
| First launch | Home loads with styling at the stated URL | Pending | Not run |
| Create sample | Three question types/category persist after publication | Pending | Not run |
| Complete sample | All correct produces 3/3 and readable answer review | Pending | Not run |
| Accounts/history/profile | Signed-in attempt saved; display name persists | Pending | Not run |
| Sharing/timer if included | Documented controls and outcomes match final release | Pending | Not run |
| Stop/restart | App returns and existing local data remains | Pending | Not run |
| Hosted instructions | URL/access and selected workflows match hosted release | Pending | Not run |
| Final scope and links | No unfinished feature presented as available; references work | Pending | Not run |
