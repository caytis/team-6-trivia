# Sprint 2 UI execution results

## Current verified run: all browsers pass

The user's run started **2026-10-24 18:51:00.522 UTC (12:51 Denver)** and completed in **122.714 seconds**. The HTML report and local raw JSON both confirm **72 passed, 0 failed, 0 skipped, 0 flaky**: all 24 cases passed in Chromium, Firefox and WebKit.

The Firefox launch blocker described below is resolved for this later run. No product bug fix is claimed. [Raw Playwright report](evidence/ui-playwright-2026-10-24-185100.json) preserves the execution record; [portable results](evidence/ui-results.json) provide current case/browser outcomes. Collector environment metadata describes collection time, not independently captured versions from every executing process. The **UI cases** sheet retains initial rows and appends the new 72 outcomes.

The [TRIVIA-12 interim report](trivia12-testing-report.md) combines this browser evidence with the fresh 19-test backend run, full-suite blocker, measured selected-source coverage and remaining acceptance gaps.

## Initial run history: partial browser execution

Execution date: **2026-10-24**. Source baseline: `35803e8`. No application code was changed for this test addition.

Command: `npm run test:ui`, with `UI_TEST_PYTHON` pointing to `.venv-ui/Scripts/python.exe`.

Environment: Windows 11, Node.js 22.11.0, Python 3.12.14, Django 5.2.18, Django REST Framework 3.18.3, Playwright 1.64.1. Browser versions: Chromium 156.0.8078.4 and WebKit 27.2. Firefox build 1555 did not launch, so no runtime version is claimed. The run started at 18:28:52 UTC and took 90.739 seconds. Source-file SHA-256 values are retained with the execution evidence.

| Browser project | Cases attempted | Passed | Product failures | Blocked before test body |
|---|---:|---:|---:|---:|
| Chromium | 24 | 24 | 0 | 0 |
| Firefox | 24 | 0 | 0 observed | 24 |
| WebKit | 24 | 24 | 0 | 0 |
| Total | 72 | 48 | 0 observed | 24 |

The initial run reported 48 expected and 24 unexpected outcomes, zero skipped/flaky tests. Its command failed because Firefox could not launch. Those blocked outcomes remain historical, not passes. Initial machine-readable evidence is retained in [ui-results-initial.json](evidence/ui-results-initial.json); see the current-run section above for the successful rerun.

## Initial Firefox environment blocker (resolved by later run)

Playwright reports `browserType.launch: spawn UNKNOWN` for Firefox build 1555. A direct `firefox.exe --version` launch reproduces the Windows diagnostic: **The application has failed to start because its side-by-side configuration is incorrect.** This occurs before loading product pages. No product fix, operating-system/runtime installation or assertion change was made. Repair the local Firefox runtime or use another compatible machine, then rerun `npm run test:ui -- --project=firefox` and append the new dated results. This environment failure is not a newly discovered application defect.

## Backend regression status

The existing full command `.venv-ui/Scripts/python.exe src/backend/manage.py test trivia --verbosity=2` executes 19 current focused tests successfully but fails importing historical `trivia.tests`: `ImportError: cannot import name 'UserAnswer' from 'trivia.models'`. The runner reports 20 entries including the failed discovery entry. The suite is **not green**. This is the existing BUG-S2-001 / [TRIVIA-28](https://uvu-team-6-trivia.atlassian.net/browse/TRIVIA-28), not a newly discovered duplicate. See [raw backend output](evidence/ui-backend-suite.txt). The product source remains unchanged.

## Interpretation

The latest 72 passing executions cover 24 cases across three browser engines, exercising real local Django routes, APIs, migrations and SQLite persistence plus explicitly injected error states. No new application bug was reproduced by these cases, so no new Jira bug was created. They do not establish complete feature coverage, production MySQL compatibility, performance targets, branded browser support or full system/acceptance testing. See [test scope and reproduction instructions](ui-testing.md).

An initial harness run failed because its category fixture omitted the required description. The fixture was corrected without changing product behavior. The following 20-case Chromium run passed, then the final expanded 24-case suite produced the outcomes above. Fixture setup errors are not counted as product defects.
