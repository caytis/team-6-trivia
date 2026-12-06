# Related QA measurements (Sprint 3)

Sprint 2 feedback correction: the existing metrics reported isolated measurements. The professor asked for
related measurements across sprints, such as unit-test coverage versus defects found, and a conclusion about
effectiveness. His sample percentages were illustrative, so no targets are set here; this reports what was
measured and what it shows. Section 7.5.3 of the cumulative document summarizes it.

## What is measured

| Measurement | Definition | Source |
|---|---|---|
| Statement and branch coverage | Backend `trivia` app (migrations and test files excluded), measured with coverage.py 7.6.10 while the full Django suite runs | `evidence/coverage/sprint<N>-coverage.json` |
| Defects found | Logged defects by discovery sprint, split into product code, test code and requirement defects | [`bugs.csv`](bugs.csv) |
| Found by | The stage that revealed the defect: unit or integration tests, browser (system) tests, or CI checks and review | `bugs.csv`, `found_by_stage` |
| Test effort | Backend tests run at the sprint's closing commit, and browser UI cases in the suite | test logs, `tests/ui` |
| Defects per 100 statements | Defects found in the sprint ÷ backend statements at its closing commit × 100 | derived |

All three sprints are measured the same way on the same denominator, so they can be compared. This replaces
the earlier mix of a transcribed Sprint 1 figure (99%, 443/445) and a Sprint 2 figure on five selected files
(79.83%); those stay in section 7.5.1 as history.

- **Sprint 1** is measured at `5d3106d` (2026-10-03), the last commit where the suite ran: 58 tests, all
  passing, matching the historical claim. The sprint-1 branch head is not used because the 2026-10-04 model
  redesign (`06c3d8e`) left the code unable to import.
- **Sprint 2** is measured at the final Sprint 2 commit `8891f2c` (2026-10-25). Twelve tests were failing
  there; coverage still counts the code they executed.
- **Sprint 3** is measured to date (2026-11-13, `6644a48` plus uncommitted Sprint 3 documentation and test
  changes) and must be re-measured at sprint close.

## Results

<!-- BEGIN GENERATED (tools/sprint3/metrics.py) -->
### Per sprint

| Sprint | Commit | Statement coverage | Branch coverage | Automated tests (backend / browser cases) | Defects found (code / test / requirement) | Found by unit or integration tests | Found by browser tests | Found by CI or review | Defects per 100 statements |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 5d3106d | 97.9% (142/145) | 95.0% (19/20) | 58 / 0 | 1 (1 / 0 / 0) | 1 | 0 | 0 | 0.69 |
| 2 | 8891f2c | 86.7% (811/935) | 66.2% (98/148) | 106 (12 failing) / 24 | 1 (0 / 1 / 0) | 1 | 0 | 0 | 0.11 |
| 3 | 6644a48 (to date) | 87.8% (990/1128) | 69.5% (139/200) | 143 / 46 | 8 (5 / 2 / 1), 7 draft | 2 | 3 | 3 | 0.71 |

### Per module (coverage at Sprint 3, defects from all sprints)

| Module | Statement coverage | Branch coverage | Defects | Defect IDs | How they were found |
|---|---|---|---|---|---|
| src/backend/trivia/models.py | 75.6% (235/311) | 25.0% (7/28) | 2 | BUG-S2-001, BUG-S3-001 | CI or review, Unit / integration |
| src/backend/trivia/management/commands/play_quiz.py | 84.7% (83/98) | 69.4% (25/36) | 1 | BUG-S3-002 | Unit / integration |
| src/backend/trivia/attempt_service.py | 86.3% (107/124) | 78.6% (33/42) | 1 | BUG-S3-008 | CI or review |
| src/backend/trivia/admin.py | 99.0% (99/100) | N/A | 1 | BUG-S3-003 | CI or review |
| src/backend/trivia/scoreCalc.py | 100.0% (6/6) | 100.0% (2/2) | 1 | BUG-S1-001 | Unit / integration |
| src/backend/trivia/tests.py | Test code (not measured) | N/A | 3 | BUG-S1-001, BUG-S2-001, BUG-S3-004 | Unit / integration |
| src/backend/trivia/test_sprint2.py | Test code (not measured) | N/A | 1 | BUG-S3-004 | Unit / integration |
| src/frontend/js/quiz.js | No unit tests (frontend) | N/A | 1 | BUG-S3-005 | System (browser) |
| src/frontend/css/theme.css | No unit tests (frontend) | N/A | 1 | BUG-S3-006 | System (browser) |
| tests/ui/fixtures.js | Test code (not measured) | N/A | 1 | BUG-S3-007 | System (browser) |
| tools/ui_tests/urls.py | Test code (not measured) | N/A | 1 | BUG-S3-007 | System (browser) |

Backend modules with no recorded defect: accounts.py 88%, apps.py 100%, auth_views.py 93%, question_factory.py 100%, serializers.py 96%, views.py 94%.

### How defects were found (all sprints)

| Found by | Defects | IDs |
|---|---|---|
| Unit / integration | 4 of 10 | BUG-S1-001, BUG-S2-001, BUG-S3-002, BUG-S3-004 |
| System (browser) | 3 of 10 | BUG-S3-005, BUG-S3-006, BUG-S3-007 |
| CI or review | 3 of 10 | BUG-S3-001, BUG-S3-003, BUG-S3-008 |
<!-- END GENERATED -->

## Conclusion: how effective was testing?

1. **The coverage level did not predict how many defects were found.** Coverage fell sharply from Sprint 1 to
   Sprint 2 (97.9% → 86.7% statements, 95.0% → 66.2% branches) while the backend grew 6.4 times (145 → 935
   statements), yet both sprints recorded one defect. From Sprint 2 to Sprint 3 coverage rose slightly (to
   87.8% and 69.5%) while defects found rose from 1 to 8. The Sprint 3 jump coincides with new ways of finding
   defects (a CI pipeline, the browser suite running in CI, and the full backend suite running again), not
   with a drop in coverage.
2. **Within the code, lower coverage lined up with more defects.** `models.py` has the lowest backend coverage
   (75.6% of statements, 25% of branches) and the most backend product defects (2). The best-covered modules
   (views, serializers, auth views, question factory, all at 93% or more) have no recorded defects.
3. **High coverage was not enough on its own.** `scoreCalc.py` (100%) and `admin.py` (99%) still had defects:
   the tests executed the code but did not check the right rule. Coverage shows what ran, not whether the
   assertions were right.
4. **The browser suite found defects that unit coverage cannot see.** Two of the five Sprint 3 product
   defects were in frontend files with no unit tests (`quiz.js` scoring display, `theme.css` mobile layout),
   and only browser tests found them.
5. **Each layer caught defects the others missed.** Unit and integration tests found 4 of the 10 recorded
   defects, browser tests 3, and CI checks or review 3. Before CI, BUG-S2-001 was introduced on 2026-10-04
   and is first recorded in Sprint 2 (reproduced 2026-10-24; the exact first discovery date is unknown). CI now
   runs `makemigrations --check` on every push, which is how model drift like BUG-S3-001 is reported.

**Overall:** testing was effective as a combination of layers rather than through the coverage percentage.
About 88% backend statement coverage kept the well-covered modules free of recorded defects, but the defects
that did occur sat in weakly covered branches (`models.py`), in assertions that checked the wrong rule, or in
frontend code outside unit coverage. For Sprint 4: raise branch coverage in `models.py`, add unit tests or
more browser cases for frontend scoring and the timer, keep the CI checks as release gates, and record
`found_by_stage` for every new defect.

## Limits

- Ten defects over three sprints is a small sample, so these are signals, not statistical proof.
- The eight Sprint 3 defects are drafts reconstructed from git history and
  `docs/deployment/evidence/2026-11-07.md`. They need confirmation (mostly by Jordan Naegle) before the
  counts are final. BUG-S2-001's fix (`16dbc54`, 2026-10-25) was also found in git history.
- Coverage covers the backend only. Frontend JavaScript has no unit-coverage measurement.
- Defect counts include only logged defects, not every test failure during development. Fixes made inside an
  unmerged branch before review (for example the deployment and Terraform review fixes in `56fbea8` and
  `766bfbd`) are not counted, because that code never reached `main`.
- Sprint 3 is measured to date; re-measure at sprint close.

## How to re-measure

From `src/backend`, with Django 5.2.18, Django REST Framework and coverage.py installed:

```powershell
python -m coverage run --branch --source=trivia --omit="*/migrations/*,*/test*.py" manage.py test trivia > ..\..\docs\sprint3\evidence\coverage\sprint<N>-tests.txt 2>&1
python -m coverage json -o ..\..\docs\sprint3\evidence\coverage\sprint<N>-coverage.json
python -m coverage report > ..\..\docs\sprint3\evidence\coverage\sprint<N>-coverage.txt
```

For an earlier sprint, run the same commands in a `git worktree` of its closing commit. Then add the sprint to
`SPRINTS` in `tools/sprint3/metrics.py`, add its defects to `bugs.csv`, and run
`python tools/sprint3/metrics.py` to regenerate the tables above.

## Password workflow · 2026-12-03

The password work adds eleven Django cases and five browser cases across three engines. Use the [Sprint 4 cumulative register](../sprint4/test-case-register.xlsx) and [dated verification](password-verification-2026-12-03.md) for execution results and outstanding hosted delivery evidence.
