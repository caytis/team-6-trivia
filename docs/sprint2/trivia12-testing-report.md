# TRIVIA-12 Sprint 2 testing plan and interim execution report

Prepared 2026-10-24. **Status: interim evidence complete for currently executable selected tests; ticket acceptance remains partial.** This report does not complete TRIVIA-7/8/10/28 on behalf of their owners. No product fixes are included.

## Scope and environment

Current verification scope is the implemented guest quiz discovery, builder, subtype validation/construction, grading, feedback and browser review/replay. Backend tests use actual serializers, Django ORM, migrations and APIClient; browser tests use actual Django routes and APIs except deliberate documented faults. Source baseline is `35803e8`, with the uncommitted test/documentation additions. No files under `src/` were changed for this reporting work.

Backend report run: Windows, Python 3.13.1, Django 5.2.18, DRF 3.18.3, coverage.py 7.17.0, fresh in-memory SQLite database. The retained 72-pass browser run started **2026-10-24 18:51:00.522 UTC (12:51 Denver)** and lasted **122.714 seconds**. It was run by the user and independently checked against the local JSON and HTML reports. The compact record's interpreter/Node/OS metadata describes the environment when collected; the raw Playwright report is authoritative for the execution timestamp/outcomes. Earlier runs used Python 3.12.14; do not mix their environment/results with the newer run.

No MySQL, hosted deployment, real mobile device or branded Chrome/Edge/Safari result is inferred. Complete formal acceptance testing, numeric performance/timer NFRs and proposed future features are outside these selected executions; their absence remains disclosed rather than an approved removal from overall sprint scope.

## Execution schedule and procedure

This is a trigger-based local schedule, not an invented team calendar:

| Phase / trigger | Activity | Exit evidence |
|---|---|---|
| Before test execution | Record baseline, requirements, environment and case inventory; confirm isolated DB | This report, design strategy, case register |
| After affected backend changes | Run focused unit/integration and refactoring regressions | Dated runner output; individual case results |
| After frontend/API changes | Run all three Playwright projects | Raw/portable JSON, report and appended workbook rows |
| Before closing this report revision | Attempt full backend suite; measure selected source coverage; reconcile failures and counts | Full-suite diagnostic, coverage JSON, gap list |
| When TRIVIA-7/8/10/28 owners deliver changes | Review new mappings/partitions/transitions/baseline; rerun affected tests and full suite | New dated evidence; defect retests where applicable |
| Sprint submission assembly | Link this report, workbook and evidence into cumulative submission | Submission reference; currently pending |

Completed local checks on 2026-10-24: latest user browser run preserved; 19 focused tests rerun under coverage; full backend suite attempted and failed on known import. Team/instructor acceptance dates and remaining task delivery dates are not supplied.

Reproduce from repository root after [test environment setup](ui-testing.md):

```powershell
.\.venv-ui\Scripts\python.exe -m pip install coverage==7.17.0
.\.venv-ui\Scripts\python.exe -m coverage run --branch --source=src/backend/trivia --data-file=.coverage-trivia12 src/backend/manage.py test trivia.test_sprint2 trivia.test_boundaries --verbosity=2
.\.venv-ui\Scripts\python.exe -m coverage report --data-file=.coverage-trivia12 --include="*/trivia/models.py,*/trivia/serializers.py,*/trivia/views.py,*/trivia/question_factory.py,*/trivia/scoreCalc.py"
.\.venv-ui\Scripts\python.exe src/backend/manage.py test trivia --verbosity=2
$env:UI_TEST_PYTHON = (Resolve-Path .venv-ui/Scripts/python.exe).Path
npm run test:ui
```

Before refreshing retained evidence, archive the previous dated record. See [test-design strategy](trivia12-test-design.md) for partitions, boundaries, state transitions, path exclusions and [function mapping](function-test-map.csv).

## Observed results

| Activity | Result | Evidence |
|---|---|---|
| Factory/refactoring regressions | 3/3 passed | RF-001..003 in [focused output](evidence/trivia12-backend-tests.txt); earlier before/after evidence remains separate |
| Backend boundaries | 16/16 passed | Same focused output, BVA-T/P/I/M IDs; [boundary selections](boundary-testing.md) |
| Browser regression | 24 cases × 3 engines = 72/72 passed; 0 skipped/flaky | [Raw user run](evidence/ui-playwright-2026-10-24-185100.json), [portable record](evidence/ui-results.json), workbook UI cases |
| Full backend discovery/execution | Exit 1: 19 current tests pass; one failed historical module import | [Full output](evidence/trivia12-full-suite.txt); BUG-S2-001 / TRIVIA-28 |
| Selected backend statement coverage | 368/461 = **79.83%** | [Coverage JSON](evidence/trivia12-coverage.json) |
| Selected backend branch coverage | 30/62 = **48.39%** | Same JSON; 32 missing branches |
| Formal function coverage | Not established | 101 declared functions inventoried: 14 backend case mappings, 49 indirect frontend mappings, 38 unmapped gaps |

Coverage denominator is exactly `models.py`, `question_factory.py`, `scoreCalc.py`, `serializers.py`, `views.py` under `src/backend/trivia`. It includes all statements in those files, including methods outside the exercised guest workflows. Test/framework/generated-migration/admin/CLI files and frontend JavaScript are not included. This is selected-source backend coverage from the 19 focused tests, not combined browser coverage or sprint-wide coverage. `coverage report` displays a combined line/branch number of 76%; do not mislabel it as statement coverage. Imports/class declarations count as covered statements without proving every method ran.

| Selected file | Statements covered / total | Branches covered / total |
|---|---:|---:|
| models.py | 160/233 | 4/20 |
| question_factory.py | 14/14 | 4/4 |
| scoreCalc.py | 0/6 | 0/2 |
| serializers.py | 126/132 | 20/28 |
| views.py | 68/76 | 2/8 |

The 79.83% selected statement result is below the historical 80% target before rounding, and below the historical 85% maintenance target. No threshold compliance is claimed. Factory 100% line/branch coverage is limited to that file and does not establish independent basis-path coverage.

Distinct-case counts are 19 executable backend cases and 24 browser cases; 72 counts browser executions, not 72 unique scenarios. Do not add the full-suite 19 results again to the same case total. Historical 39 documented Sprint 1 cases and 58-method pass claims are not rerun counts. Initial browser record (48 passes/24 environment blockers) is retained as history, not added to the current run's pass rate.

## Defects, retests and unresolved gaps

- **BUG-S2-001 / [TRIVIA-28](https://uvu-team-6-trivia.atlassian.net/browse/TRIVIA-28):** removed `UserAnswer` still prevents importing historical tests and CLI. Reproduced in this report's full-suite run. No fix/retest-pass claim; classification remains unknown in [bugs.csv](bugs.csv). Coordinate with the owner rather than modifying the product here.
- **Firefox environment blocker:** initial run could not launch Firefox; the user's later all-browser run passes all 24 Firefox cases. This is verified environment recovery, not a product defect or product code fix. Initial execution rows are retained; later pass rows supersede them for current status.
- **Technique gaps:** selected examples do not finish complete partition/state matrices. See explicit missing representatives and transitions in the design strategy; TRIVIA-8/10 remain pending.
- **Function gaps:** inventory includes 38 unmapped backend methods. Some relate to future accounts/session/leaderboard features; others are convenience/legacy behavior. The team must approve actual scope and add current cases where required. No claim of every-function coverage is made.
- **Feature/NFR gaps:** persisted guest attempts/history, averages, publication controls, timer accuracy, unauthorized/repeated submissions, production MySQL and complete compatibility/acceptance coverage are not verified by this report.
- **Remaining metrics:** team work hours, sprint-wide defect density/coverage, approved planned/actual dates and sprint-close verified fix rate remain uncollected. Zero new product defects observed in these runs is not proof of zero sprint-wide defects. See [metrics](metrics.md).

No new product defect was reproduced during this report preparation. Missing test evidence is a coverage gap, not automatically a new product bug. New confirmed defects must receive a Jira bug record; do not fix them under this task. Existing defects are not duplicated. Resolved product defects require the original failing case and dated successful retest before closure.

## Acceptance and completion criteria

| TRIVIA-12 criterion | Current assessment |
|---|---|
| Scope, environment, approach, schedule, completion criteria | Prepared for selected current scope in this report |
| Explain case derivation and exclusions | Prepared for existing evidence; complete TRIVIA-8/10 designs still pending |
| Every in-scope function has a documented case | Not satisfied: visible inventory gaps and no finalized team scope |
| Execute applicable technique/refactoring tests | Existing 19 backend/24 browser cases executed; missing/new dependency cases not yet supplied |
| Correct test-stage classifications | Backend validator checks Unit; ORM/API regressions Integration; real-browser cases selected System regression; no formal Acceptance claim |
| Dated input/expected/actual/outcome and defect/retest records | Available for executed cases; latest browser run appended; legacy failure remains documented |
| Assessment of failures/gaps/measured QA | Prepared above with explicit denominator and limits |

Close the full ticket only after the team confirms scope; every required function is mapped; applicable partition/boundary/transition/refactoring cases execute; the legacy blocker is resolved or explicitly accepted as a documented scope exclusion with lost coverage identified; records/report are refreshed and linked in the submission. Failures must remain visible and have defect records; closing this interim documentation work does not mean all product tests pass.

## Update checklist for later deliveries

1. Record the new commit and delivered ticket(s); review the source and case IDs rather than relying on Jira status alone.
2. Update function mapping, partitions/transitions and register definitions; preserve previous execution rows.
3. Rerun focused tests, full suite and affected browser projects; recompute coverage with the same denominator or explain a changed denominator.
4. Record new defects in Jira; retest actual fixes and update existing defect IDs without duplicating counts.
5. Refresh this assessment and current-result summaries; retain earlier raw evidence and add the final submission reference.
