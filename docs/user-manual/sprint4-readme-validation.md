# Sprint 4 README verification

**Status: In progress — independent teammate sign-off remains pending.** A fresh Docker/MySQL startup and local browser walkthrough, restart persistence, and hosted guest walkthrough passed on November 30. The optional manual Windows Python/MySQL route remains source-reviewed only. The independent teammate record below must be completed by an actual teammate; agent execution is not a teammate attestation.

## Revision and environment

- Date: November 30, 2026, America/Denver.
- Branch: `codex/trivia-78-readme-user-manual`.
- Initial base commit: `ce2b2c0e5f3e6e4964c8ae99fa1e1d57ba13dd2f` (`Sprint 4 folder`). Follow-up Docker/browser validation used committed source and README `19b7e240f2c848dbcc96b071aadda3f3bf3a9e19` (`Adding README for sprint 4 requirements`). This follow-up record is a later documentation-only edit; record its final commit during teammate sign-off.
- Host: Windows, PowerShell. Supporting UI checks used Python 3.13.1, Django 5.2.18, DRF 3.18.3, Node.js 22.11.0 and the configured Playwright Chromium project.
- Product reference configuration: Docker Python 3.12 and MySQL 8.4. Supporting tests used the existing launcher on port 8765 and a newly migrated disposable SQLite database; they did not touch the development/hosted database.

## Work completed

Created [the root user manual](../../README.md) with environment requirements, source acquisition, numbered Docker startup/checkpoints, normal stop/restart, explicit optional manual Python/MySQL setup, sample data creation through the UI, a complete quiz example, accounts/history/profile, timer behavior, public/unlisted sharing and troubleshooting. No separate npm/frontend startup is implied.

Reconciled the documentation index and illustrated guide with the root manual. Corrected older statements about MySQL 8.0, absence of publication visibility and the timer. Kept historical screenshots and the original teammate checklist labeled as history rather than inventing a new walkthrough. Application code and configuration were not changed.

## Initial checks on November 30 (before Docker was started)

The engine and hosted-access limitations in this initial table were subsequently resolved by the follow-up below. Preserve these earlier observations as history, not current blockers.

| Check | Observed result | Scope |
| --- | --- | --- |
| `docker compose config --services` at repository root | Passed: `db` and `web` | Configuration recognition only; does not prove startup |
| `docker version --format '{{.Server.Version}}'` | Blocked: Docker Desktop Linux engine pipe not found | Docker client is installed; engine was not running. No product defect inferred |
| Source/configuration audit | Completed against Dockerfile, entrypoint, Compose, settings, requirement pins and current frontend controls | Supports documented commands/behavior, not execution of every workflow |
| Selected existing Playwright cases | 4 passed in 17.7 seconds, zero failed/skipped | Chromium and fresh SQLite harness only; details below |
| Markdown link and whitespace checks | Local file targets and root navigation checked; `git diff --check` passed for changed documentation | Excludes historical artifact content and external service availability |
| Hosted home retrieval | The web retrieval tool could not access the URL | No availability or outage conclusion from this initial attempt; later browser verification is recorded below |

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

## November 30 follow-up: fresh Docker/MySQL and hosted walkthrough

Tester: Codex acting for Jordan; **not an independent teammate**. Browser: Codex in-app Chromium browser on Windows; exact engine version was not exposed by the browser tool. Local source: a `git archive` ZIP of `19b7e24`, extracted to a new temporary directory, with no virtual environment, `.env`, seeded database or existing containers. Docker Engine **29.2.1**, Compose **5.1.0**; built container Python **3.12.16**, Django **5.2.18**, MySQL **8.4.11**, connection vendor confirmed as `mysql` through Django.

The README was followed with one deliberate isolation adaptation: every Compose command used `--project-name trivia78-readme-check` so its network, image and newly created `trivia78-readme-check_mysql_data` volume were separate from development stacks. `up --build -d` was used instead of keeping an attached terminal; logs supplied the same readiness checkpoints. The application and Compose source were unchanged.

Commands run from the extracted source directory:

```powershell
docker version
docker compose version
docker compose config --services
docker compose --project-name trivia78-readme-check up --build -d
docker compose --project-name trivia78-readme-check ps
docker compose --project-name trivia78-readme-check logs --tail 60 web db
# After completing the sample in the browser:
docker compose --project-name trivia78-readme-check down
docker compose --project-name trivia78-readme-check up -d
# After verifying persisted data, stop the validation stack:
docker compose --project-name trivia78-readme-check down
```

| Check | Actual result |
| --- | --- |
| Build and first startup | Image/dependency downloads and mysqlclient build succeeded. MySQL became healthy; entrypoint reported MySQL ready, applied migrations and launched Django. No undocumented configuration was needed. |
| First launch | `http://localhost:8000/` displayed the styled home page and an empty quiz list. |
| Registration | A synthetic account using `example.com` registered through the UI and signed in. No real personal details or hosted credentials were used. |
| Exact README sample | Created `World and Science Practice`, new `General Knowledge` category, Paris/Rome multiple choice, Earth-is-flat false, and water-freezes-at blank with accepted answer `0`. Removed unused blank option rows as instructed. Published publicly with timer disabled. |
| Complete quiz | Paris, False and 0 each produced immediate correct feedback; result **3 / 3**, **100%**, three reviewed answers and average **3.0**. |
| History/profile | Completed attempt appeared with 3/3; saved answer detail matched all three answers. Display-name save confirmation appeared and persisted after page reload. |
| Sharing | Owner controls changed public to unlisted and displayed a token link; Reset link produced a different link and confirmation. Returned quiz to public. Old-link denial was not separately tested in this walkthrough. |
| Stop/recreate/persistence | `down` without `-v`, then `up -d`, recreated containers. Sample quiz, account login, display name and completed history remained. Database inspection confirmed one quiz and two accounts (local admin plus synthetic user). |
| Cleanup | Validation containers/network stopped and removed. Dedicated volume retained; no existing development volume was reset or removed. |

### Hosted verification

Opened `https://t6trivia.northcentralus.cloudapp.azure.com/` in the in-app browser without credentials or browser-warning bypass. Home and Browse loaded. Searching `Quantum` reduced two quizzes to one. Opened existing public `Quantum Realm` (quiz ID 1), checked its introduction/share-link display, and completed a guest attempt using Higgs Boson, Uncertainty Principle and False. Each answer returned correct feedback; results showed **3 / 3**, **100%**, three reviewed answers and an average of **2.0 across 4 completed attempts**. Play Again returned to question 1 with selections cleared. This adds one completed guest attempt to hosted aggregate statistics and starts an unfinished replay; no hosted quiz/account was created or modified.

Hosted release commit is not exposed in the UI and was **not independently identified**. Hosted registration, authenticated history/profile, authoring and owner sharing were not exercised; those workflows were checked against the isolated local MySQL copy instead. Styling was visually checked locally; hosted navigation and results were verified from the browser's rendered accessibility state. No product defect was found in these checks; no application fix was made.

### Current feature reconciliation

Remote `main` still pointed to `ce2b2c0e5f3e6e4964c8ae99fa1e1d57ba13dd2f` when checked with `git ls-remote origin refs/heads/main`. The tested branch's subsequent commit contains the README work, not new application features. Current frontend pages and the local/hosted controls agree with the manual's delivered-feature descriptions. There is no newly merged leaderboard page, profile statistics, History-entry replay, difficulty catalog filter, password reset/change UI or staff QA dashboard to add. This is a revision-specific audit, not a claim that future Sprint 4 work is complete. Recheck if the submission's application revision changes. Timer expiry and clipboard permissions were not retested here; their source-reviewed instructions and older test evidence remain distinct from this walkthrough.

## Remaining acceptance work

1. Agent fresh Docker/MySQL validation is complete as recorded above. Obtain independent teammate execution using only the final README; do not relabel the agent walkthrough as teammate evidence.
2. If the optional non-Docker route is retained as supported, independently execute its dependency installation, local MySQL setup, environment variables, migration and startup commands on a fresh supported environment. It is currently source-reviewed, not freshly executed.
3. Hosted guest access/play is complete as recorded above. If authenticated hosted workflows or a different release are included in final sign-off, record those checks separately. Hosted commit identity remains unknown.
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
