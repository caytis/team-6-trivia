# Sprint 3 integrated system QA plan

**Status:** Planned/unexecuted. **Scope:** Selected TRIVIA-38 features only after team approves final stories; this is supporting QA, not a new user story. **Stack:** Django/DRF; ORM/MySQL 8.4 using normal Docker Compose; HTML/CSS/JS; Playwright Chromium, Firefox and WebKit.

## Scope and blocking dependencies

Expected workflow candidates: create/category/publish/share/guest-play; registration/login/play/save/logout/login/history/average-score comparison. Dependencies TRIVIA-32/33/39/40/41/42 remain blockers to *final execution*, not design. TRIVIA-43 leaderboard is out of scope unless explicitly selected. Record selected SRS IDs, commits and actual workflow availability in the execution log. Confirm the Milestone 3 rubric; it was not provided in this task.

## Environment, fixtures and reset

- Record exact app commit, Docker Compose file/environment, Python/Django/DRF/MySQL versions, Node/Playwright/engine versions, OS, tester and execution timestamp. Use a disposable, test-only **MySQL 8.4** volume with migrations; never reset real team data.
- Fixture set: two public quizzes in different categories, one draft and one private quiz, empty category, a valid multi-question quiz using supported types, two distinct test accounts, one guest, and saved attempts with known scores. Avoid assuming account, publication and attempt APIs exist until verified.
- Real endpoints, real ORM and persistence for positive paths; only isolate explicitly named 400/503/retry failure tests with request interception. Label every mocked case distinctly from integrated tests.
- For restart durability: save record, restart app + DB containers **without destroying MySQL volume**, reload and compare quiz/result/history/aggregate IDs and values. Re-running with SQLite does not count.

## Entry and exit criteria

**Enter:** selected stories approved, migrations apply cleanly, fixture creation works, test accounts isolated, app started on known URL, dependencies delivered. **Exit:** every mandatory integrated workflow has evidence; backend suite and three engine projects reported; failures/blocks linked to defects; no unverified feature counted as passing; cumulative report, metrics, SRS/design/manual and demo references updated. Overall acceptance remains **open** when required modules fail or are not implemented.

## Coverage matrix (planned IDs; not executed)

| ID | Scenario and expected effect | Technique / derived inputs | Stage/method |
|---|---|---|---|
| TC-S3-E2E-001 | Creator builds valid quiz in new named category; reload preserves category/questions | Valid category class + persistence transition | System/Playwright + MySQL |
| TC-S3-E2E-002 | Existing category selection persists; browse filter matches only eligible public quizzes | Existing/new class; published/draft/private partitions | System/Playwright + MySQL |
| TC-S3-E2E-003 | Published quiz generates functioning share URL that guest can open and finish | Draft→published→guest-playing→results transitions | System/Playwright + MySQL |
| TC-S3-E2E-004 | Register→login→play→save→logout→login→history | Anonymous/authenticated and logged-out state transitions | System/Playwright + MySQL |
| TC-S3-E2E-005 | Average comparison computes known fixture average and user score; remains after restart | Known score partitions (below/equal/above average); persistence | Integration + system/MySQL |
| TC-S3-E2E-006 | Account A cannot read/modify B's history or results | Authorization partition A-owned vs B-owned IDs | API integration + Playwright |
| TC-S3-E2E-007 | Blank/invalid category, no matches, request failure and retry show readable UI error/empty states | Missing/valid/unknown/invalid ID classes + error→retry | API integration + UI |
| TC-S3-E2E-008 | Keyboard focus, labeled controls, validation announcements in changed workflows | Requirement-based accessibility checks | Manual + Playwright |
| TC-S3-E2E-009 | Restart app + MySQL, verify saved quiz, attempts, average | State before/after restart | Integration / Docker Compose |
| TC-S3-E2E-010 | Browser project runs across Chromium, Firefox, WebKit | Cross-engine regression of IDs 001–008 | System / Playwright |

## Execution commands — verify paths against live repository

`docker compose up -d --build` (project configuration may require a specific compose file). `docker compose exec <backend-service> python manage.py migrate` and `python manage.py test` in the actual backend container; adapt service name/path to real compose. In UI test directory, run `npx playwright test --project=chromium`, `--project=firefox`, `--project=webkit`, and full `npx playwright test`; confirm projects exist first. Capture JSON/HTML reports and logs with exact command and timestamp. A command listed here is **not** evidence it ran.

## Results, defects and deliverables

Record one execution row per test × engine/run in workbook **Sprint 3 planned cases** or standardized cumulative register with exact date, inputs, expected, actual, status, technique rationale, stage and evidence path. Record Django module-level failures/blocked states separately. Before opening a Jira defect search for duplicates; link initial failing run, owner, fix commit and dated retest. QA work must not conceal product changes. Have a teammate walk through modified workflows, logging reviewer/date and requested edits. Update SRS/design/manual only for confirmed implemented behavior; update assessment metrics with denominators and source runs. Reference final demo steps and cumulative submission location.

**Unresolved at drafting:** final story list, test-environment details, API routes, UI selectors, MySQL evidence, Playwright versions, executed results, rubric confirmation, teammate walkthrough, Jira defects, cumulative location.
