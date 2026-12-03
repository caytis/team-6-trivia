# Staff QA dashboard (Sprint 4)

User story: *As a team member presenting project quality, I want an admin QA page with test counts, pass rate and
bug counts so that I can show the latest Sprint 4 quality evaluation.* This is a team feature supporting TRIVIA-71
and the Sprint 4 evidence. It is **not** a professor requirement and does not belong under the professor-feedback
epic. It does not replace the historical metrics in `docs/sprint3/metrics.md`.

## Where it is and who can see it

- **Page:** Django admin → **QA dashboard** (`/admin/trivia/qaimport/`). Server-rendered inside the admin, because the
  public site is static files that cannot be password-protected.
- **JSON:** `/api/qa/summary/` (same data).
- **Access:** an active **staff** user with the *Can view QA dashboard import* permission. Superusers have it.
  Importing a new snapshot also needs *Can add QA dashboard import*. Guests and ordinary accounts are refused:
  the page redirects them to the admin login, and the API returns 403.
- **No credentials anywhere:** the dashboard never contacts GitHub or Jira. Everything comes from files a staff
  member imports.

## Refreshing (manual)

Nothing updates by itself, and opening the page never runs tests. Refresh by importing a new snapshot:

1. **Get `qa-report.json`.**
   - *From CI (normal):* open the run on GitHub (Actions → **CI** → a run on `main`). Download the **qa-report**
     artifact and unzip it. The `QA dashboard report` job builds it on **every** run, including failed ones.
   - *Locally:* run the suites with result output, then combine them (see "Reproducing the demonstration").
2. **Get the defect log:** the team's `bugs.csv` (currently `docs/sprint3/bugs.csv`; add Sprint 4 defects to it).
3. **Import**, either way:
   - On the dashboard: **Refresh** → choose the files → **Import snapshot**.
   - Command line: `python manage.py import_qa --tests qa-report.json --bugs bugs.csv`.

The page shows when each snapshot was imported. It marks a snapshot **stale** when the test run started, or the
defect log was imported, more than 72 hours ago (setting `QA_STALE_AFTER_HOURS`). It shows an **error** banner when
the latest upload was missing or malformed. In that case the previous good snapshot stays visible underneath,
labelled as such.

## What is counted

| Item | Rule |
|---|---|
| Execution | One test case in one suite. A suite is one backend database (SQLite, MySQL) or one browser project (Chromium, Firefox, WebKit). |
| Unique test case | Each case counted once across suites: failed if it failed anywhere, else blocked, else passed, else skipped. |
| Outcomes | Passed, failed, skipped, blocked. Test errors count as **failed**. **Blocked** means the test could not run (for example the browser failed to start). |
| Pass rate | **passed ÷ (passed + failed)**. Skipped and blocked are shown separately and never counted as passing. With no passed or failed tests it shows **Unavailable**, not 100%. |
| Retries | Counted once, using the final result. A test that passed only on retry counts as passed and is listed as **flaky**. |
| Duplicates | A suite uploaded twice (same name) is counted once; the last copy wins. |
| Failed runs | If any CI job (backend or browser) did not succeed, or any test failed, the page shows **"This run FAILED"** with the failing jobs. The latest import is always the current result: a failed run is never replaced by an older passing one. |

**Defects:** every row of the uploaded `bugs.csv` (columns as in `docs/sprint3/metrics.md`; `bug_id`, `status`,
`severity` and `discovery_sprint` are required), across all discovery sprints. **Open** means any status other than
Fixed, Verified, Closed, Resolved or Done. The page shows totals, open versus resolved by severity and by discovery
sprint, and the list of open defects. This is a **snapshot of the file**, not live Jira data. The team logs defects
in `bugs.csv`, not as Jira "Bug" issues.

## How reports are produced

- **Backend:** `trivia/qa_runner.py` is the project's Django test runner (`TEST_RUNNER` in settings). When
  `QA_REPORT_PATH` is set, it writes one outcome per test to that file. When it is not set, tests run exactly as
  before.
- **Browser:** Playwright's existing JSON report (`test-results/ui-results.json`).
- **Combining:** `tools/qa/build_report.py` merges them into `qa-report.json` (schema `team6-qa-report/1`). It adds
  the commit, branch, run link and CI job results from GitHub's environment, or the git commit locally, flagging
  uncommitted changes. The counting rules live in `trivia/qa_report.py`, which uses plain Python so CI can run it
  without Django.
- **CI:** the backend jobs upload `qa-backend-<database>` artifacts. The **QA dashboard report** job
  (`if: always()`) builds and uploads `qa-report`. It is not part of the required checks, so it cannot block a
  release.

## Retention

| Where | How long |
|---|---|
| CI `qa-report` artifact | 30 days. The raw backend and browser artifacts are kept 7 days. |
| Dashboard database | Every import, successful or not, is kept (the `QaImport` table) until deleted by an administrator. The dashboard shows the latest. |
| Repository | Dated demonstration evidence in `docs/sprint4/evidence/qa-dashboard/`. |

## Tests

`src/backend/trivia/test_qa_dashboard.py`, TC-S4-QA-001 to 015 (15 tests), covering:
- known report counts and the pass-rate formula;
- zero executed tests (Unavailable);
- retries and duplicate jobs counted once;
- unique cases versus executions;
- a failed CI job marking the run failed;
- reading Playwright's statuses (passed, failed, flaky, skipped, blocked);
- the backend runner's outcomes (pass, fail, error, skip, subtest);
- malformed, missing and stale sources, with the last good snapshot still shown;
- bug scope (open versus resolved);
- the import command;
- access for guests, members, staff without permission, viewers and superusers, for both the page and the API;
- uploading and error banners;
- viewers being unable to import.

## Demonstration (2026-12-03, real local run)

Run on `main` at commit `1d929e9` plus the uncommitted Sprint 4 changes, which the report flags as "uncommitted
local changes":

- **Backend:** full Django suite on SQLite, 222 tests: 222 passed.
- **Browser:** full Playwright suite in Chromium, 71 tests: 71 passed.
- **Combined:** 293 executions (293 passed, 0 failed, 0 skipped, 0 blocked). Pass rate 100.0% = 293 ÷ (293 + 0).
- **Defects:** `docs/sprint3/bugs.csv` gives 10 logged, 0 open, 10 resolved (Sprint 1: 1, Sprint 2: 1, Sprint 3: 8).

Evidence:
- the imported report: `docs/sprint4/evidence/qa-dashboard/qa-report-2026-12-03-local.json`;
- the dashboard screenshot: `qa-dashboard-2026-12-03.png`.

The CI path was checked by building a report from GitHub's artifact layout and environment, with a simulated
failed browser job. The dashboard reported "This run FAILED (browser)" even though every test passed. **The first
real CI `qa-report` artifact will exist after this change is pushed.** Import it to replace the local
demonstration.

### Reproducing the demonstration

From the repository root (Docker running, Playwright set up as in `docs/sprint2/ui-testing.md`):

```bash
mkdir -p qa-local/playwright-chromium
MSYS_NO_PATHCONV=1 docker compose exec -T -e QA_REPORT_PATH=/tmp/qa-backend-sqlite.json \
  -e "QA_SUITE_NAME=Django / sqlite" web python manage.py test trivia
MSYS_NO_PATHCONV=1 docker compose cp web:/tmp/qa-backend-sqlite.json qa-local/
npx playwright test --project=chromium && cp test-results/ui-results.json qa-local/playwright-chromium/
python tools/qa/build_report.py --artifacts qa-local --out qa-local/qa-report.json
# then import qa-local/qa-report.json and docs/sprint3/bugs.csv on the dashboard
```

(`MSYS_NO_PATHCONV=1` is only needed in Git Bash on Windows.)

## How this supports the Sprint 4 quality evaluation

The page gives one dated, reproducible view of the latest test results and the state of logged defects. It shows
which commit and branch were tested, which suites and browsers ran, and whether the run failed. It does this
without inventing numbers: no pass rate when nothing ran, and skipped or blocked tests are never treated as
passing. For TRIVIA-71, cite the imported run (commit, date and CI link) alongside the historical, cross-sprint
measurements in `docs/sprint3/metrics.md`. The dashboard reports the latest run; it does not replace that history.

## Limitations

- **Manual refresh:** someone has to download and import the artifact. No GitHub or Jira token is used.
- **Defects** come from `bugs.csv`, so they are only as current as that file.
- **Coverage** is not shown here; it stays in the metrics report.
