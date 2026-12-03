# Playwright UI regression testing

## Scope and architecture

Playwright Test exercises the existing HTML/CSS/JavaScript frontend served by Django. Successful workflows use real REST endpoints and ORM persistence. `tools/ui_tests/server.py` applies existing migrations to a fresh temporary SQLite file and starts Django on `127.0.0.1:8765`. Configuration refuses to reuse an existing server. A shared automatic fixture resets the disposable database before each case, including account tests; catalog-dependent cases then create their own categories/quizzes. This removes retained quizzes, protected attempts, responses and accounts rather than relying on category deletion. No test uses the development MySQL database.

The reset handler is registered only by `tools.ui_tests.urls`, requires POST, and refuses databases outside the launcher's temporary SQLite location. Application and production URL configurations do not expose it. Each server uses one worker so resets cannot race another case; parallel browser jobs use separate servers/databases. Configuration regression tests verify this boundary. Submission fault/transition tests intercept the current `/api/quiz-responses/` endpoint.

This is an initial Sprint 2 automated browser regression suite. It supplements Django unit/integration tests and the TRIVIA-23 concurrency prototype. It does not replace complete Sprint 3 system testing or formal acceptance testing.

## Setup and commands

From the repository root, install Node.js 20+ and Python 3.11+ compatible with Django 5.2. See [recorded environment and outcomes](ui-test-results.md).

```powershell
python -m venv .venv-ui
.venv-ui/Scripts/python.exe -m pip install -r tools/ui_tests/requirements.txt
npm ci
npx playwright install chromium firefox webkit
$env:UI_TEST_PYTHON = (Resolve-Path .venv-ui/Scripts/python.exe).Path
npm run test:ui
```

On macOS/Linux use `.venv-ui/bin/python`, set `export UI_TEST_PYTHON="$PWD/.venv-ui/bin/python"`, and install OS browser dependencies with `npx playwright install --with-deps`. No manual app startup or Docker is required. Port 8765 must be free. Do not point this harness at another database or site.

```sh
npm run test:ui -- --project=chromium
npm run test:ui -- --grep TC-S2-UI-015
npm run test:ui:headed -- --project=chromium
npm run test:ui:report
```

`UI_TEST_PYTHON` selects the Python interpreter, not the database. The launcher overrides database/frontend settings only in its own process. Product settings, migrations and UI code are unchanged.

## Cases and classifications

Stable IDs `TC-S2-UI-001` through `TC-S2-UI-024` appear in test titles and the **UI cases** sheet of the [test register](../sprint-2-test-case-register.xlsx). Each case runs in each configured browser project. A case count differs from a browser execution count.

| File | Coverage |
|---|---|
| `tests/ui/catalog.spec.js` | Home-to-quiz navigation, combined search/category filtering, category deep links, empty/error states, HTML escaping, mobile viewport smoke check |
| `tests/ui/catalog-filters.spec.js` | Sprint 4: combined difficulty/search/category filters, reset, whole-catalog pagination, mixed-difficulty labels, loading/retry, keyboard use, literal special characters and stale-response protection; [specification and evidence](../catalog.md) |
| `tests/ui/builder.spec.js` | Creation of all three types/new category, reload/API persistence, required fields, option/accepted-answer limits, reorder/remove, blank markers, zero points, server/network errors and retry |
| `tests/ui/play.spec.js` | Guest play, disabled submission, progress, correct/incorrect feedback, typed-answer normalization, scoring/review, replay reset, failed answer retry, missing/unknown/empty quiz, loading/error transition |

Stage: selected browser-to-API **System regression** checks on a local SQLite environment. Technique: requirement-based functional scenarios, with specific boundary checks and selected state transitions documented per case. This does not establish exhaustive partitions, formal state-table coverage or independent basis-path coverage. Execution method: Automated (Playwright).

Normal workflows are not API-mocked. Deliberate faults use Playwright routes: UI-004 returns an empty list; UI-005/014/018 return 503; UI-013 returns synthetic 400; UI-016 returns one-time 503; UI-024 aborts one publish request. UI-018 gates a response to observe loading without arbitrary sleeps. These cases test UI handling, not backend availability/validation correctness for the injected response.

## Results and defect policy

All projects use one worker, fresh browser contexts and zero retries. Web-first assertions wait for observable UI. `test-results/ui-results.json` records outcomes; `playwright-report/index.html` is the interactive report. Failures retain screenshots/traces under `test-results/`; view with `npx playwright show-trace <trace.zip>`. Generated output and dependencies are ignored by Git. After a run, `.venv-ui/Scripts/python.exe tools/ui_tests/record_results.py` saves a compact portable record to `docs/sprint2/evidence/ui-results.json`. Preserve the dated record before replacing it with a later run, and append matching execution rows in the workbook.

Product defects must remain unfixed in this task. Reproduce the failing expectation, record inputs/expected/actual behavior and affected code, check Jira for duplicates, then create an unassigned Jira bug and link it in the local log/register. Do not weaken assertions or silently skip failures. Any expected-failure annotation must explain its Jira key; unexpected passes require reviewing the annotation. Infrastructure/fixture failures are distinct from product failures.

The existing backend-suite import failure is BUG-S2-001 / [TRIVIA-28](https://uvu-team-6-trivia.atlassian.net/browse/TRIVIA-28). It remains unchanged. See [current results](ui-test-results.md).

## Limits and follow-up

- SQLite UI results do not certify MySQL behavior or production concurrency.
- Chromium/Firefox/WebKit are browser engines. Branded Chrome/Edge and installed Safari require separate compatibility runs. The 390×844 smoke check does not certify real mobile devices or all responsive layouts.
- Tailwind loads from `https://cdn.tailwindcss.com`; browser runs need network access to that existing dependency. Tests do not inject replacement CSS to conceal failures.
- The player calculates totals/history in browser memory. These tests do not certify saved attempts/history, average scores, authentication, multiplayer, countdown accuracy, WCAG compliance or performance NFRs.
- Choosing Playwright changes no SRS acceptance criterion. Historical reports and original project documents remain historical sources.

References: [Playwright web-server configuration](https://playwright.dev/docs/test-webserver), [auto-retrying assertions](https://playwright.dev/docs/test-assertions), [failure annotations](https://playwright.dev/docs/test-annotations).

Password workflow coverage uses `tests/ui/passwords.spec.js` and the disposable harness's in-memory mailbox. Run `UI_TEST_PYTHON="$PWD/.venv/bin/python" npm run test:ui -- passwords.spec.js --project=chromium --project=firefox --project=webkit`. See the [dated verification](../sprint3/password-verification-2026-12-03.md).
