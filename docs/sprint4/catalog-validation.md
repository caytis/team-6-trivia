# TRIVIA-75 catalog validation — November 30, 2026

Branch: `feature/TRIVIA-75`, based on `856a35b`. Results apply to the working-tree feature changes; the browser evidence records source hashes rather than claiming those changes are already committed or deployed.

## Scope and observed checks

The feature combines case-insensitive trimmed title/description search, category and any-question difficulty with AND semantics. It preserves public-only discovery, category links and the legacy array API. Browse now uses a filtered, paginated catalog action, displays mixed-difficulty levels, and offers reset, loading, retry and page controls. See [specification/API and demo](../catalog.md).

The 197-test backend baseline passed before implementation. Ten new API tests first failed because the catalog endpoint did not exist, then passed after implementation. The new difficulty browser test first failed because the existing page had no difficulty control. Review identified an initialization race between category links and the new reset control; a delayed-category regression failed before controls were gated, and is included in the final browser run. No unrelated product defects were corrected.

| Check | Recorded result | Evidence |
|---|---|---|
| Full Django suite on local SQLite | 207 passed, zero failures; 72.112 seconds | [Backend output](evidence/catalog-backend-2026-11-30.txt) |
| Catalog API on disposable MySQL 8.4.11 | 10 passed, zero failures | [MySQL output](evidence/catalog-mysql-2026-11-30.txt) |
| Migration consistency | `makemigrations --check --dry-run` with disposable SQLite settings: No changes detected | No model or migration files changed |
| Final full Chromium / Firefox / WebKit suite | 213 passed; zero failures, skips or flaky results; 460.282 seconds | [Browser results](evidence/catalog-ui-2026-11-30.json), full-suite counts and 39 affected catalog/mobile executions |

Local backend/UI environment: Windows, Python 3.13.1 and Django 5.2.18. Playwright uses one worker, zero retries, fresh browser contexts and a fresh temporary SQLite database. Exact Node, Playwright and browser versions, timestamps and source hashes are retained with the [browser results](evidence/catalog-ui-2026-11-30.json).

The final browser builds were Chromium 156.0.8078.4, Firefox 157.0 and WebKit 27.2. Tests started December 1 at 04:11 UTC, which was November 30 at 9:11 p.m. in Denver; execution dates in the register use the local date.

MySQL validation used Docker Engine 29.2.1, the existing Python 3.12 development image, a read-only mount of current backend source, `backend.ci_mysql_settings`, and a separate MySQL 8.4 container with temporary storage. It exposed no host database port and did not use the development database. Only that validation container and its dedicated network were removed afterward. An initial local migration-check invocation used the UI virtual environment without mysqlclient; rerunning with the existing isolated SQLite settings passed. This was a tooling/environment mismatch, not a product defect.

## Test register and visual review

The [Sprint 4 cumulative test register](test-case-register.xlsx) carries forward every Sprint 3 case and execution with its original result/date, then adds 16 catalog cases: 10 API cases executed in SQLite and MySQL, plus 6 UI cases in three browser engines. This adds 38 executions. Historical failed/blocked results are retained and do not describe this run. Expected/actual outputs, selected inputs, date, method, tester, requirement references and source/evidence are recorded per execution.

The desktop difficulty-filter view was inspected for readable labels, explanation, mixed-difficulty card, reset and pagination controls: [captured view](evidence/catalog-difficulty-2026-11-30.png). Existing mobile regression also runs as part of the full suite. Older screenshots in the illustrated manual remain labeled historical.

## Limits and delivery

- The browser suite exercises the real frontend and API on SQLite; the separate MySQL run exercises the catalog API, not browser-to-MySQL integration.
- Deliberate request interception tests empty/error/loading/stale-response handling; successful workflows use actual application endpoints and persisted test data.
- Browser-engine results do not certify every installed browser/device, formal accessibility conformance or catalog performance at production scale.
- Ordering is stable for unchanged data; pagination is not a snapshot across concurrent inserts/deletes.
- The current cumulative Word submission is not rewritten wholesale. The [catalog specification](../catalog.md) is the Sprint 4 SRS/design addendum for this feature and should accompany the final combined submission.
- Changes remain local for review until committed/pushed. A PR and deployed walkthrough are not claimed by these local test results.
