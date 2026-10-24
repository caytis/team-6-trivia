# Sprint 2 instructor corrections

Planned sprint: **2**. All four work items remain **unassigned until team planning**. Local preparation date: 2026-10-24. The project is not currently hosted; these results use a disposable SQLite test database and Django's HTTP test client.

| Work item | Result | Remaining acceptance work |
|---|---|---|
| Track defects by refactoring status | Extended [bug records](bugs.csv), reproducible [counts](metrics.md), explicit mixed/unknown policy; retained all five metric categories | Collect missing historical evidence and sprint-close measurements |
| Class size limits | Audited actual source and submitted image; recorded counts, cohesive decomposition and updated Mermaid UML in [design](design.md) | Implement RF-S2-002 components, API compatibility and data migrations; run full affected regressions |
| Start design patterns in Sprint 2 | Implemented Simple Factory, demonstrated subtype grading locally, documented participants/tradeoffs and three-pattern plan | Team/instructor confirmation of pattern eligibility; present Sprint 2 demo; Observer remains planned |
| Refactor selected code | Pre-change [selection/log](refactoring-log.md), factory extraction, before/after regression evidence | Attach final commit/PR reference; repair historical-suite blocker for a full green regression run |

## Reproduce locally

From repository root, create `.venv` if needed and install `django>=5.2,<5.3` and `djangorestframework`. Recorded environment: Python 3.14.5, Django 5.2.18, DRF 3.18.3. This local verification used a constrained Django version; it does not validate every version admitted by the existing open-ended requirements file or production MySQL.

```sh
.venv/bin/python src/backend/manage.py test trivia.test_sprint2 --verbosity=2
python3 tools/sprint2/report.py
```

The three tests characterize subtype persistence/grading, transaction rollback, and create/play/check API behavior. [Before](evidence/before.txt) and [after](evidence/after.txt) both pass 3/3. Existing migrations apply successfully to the disposable test DB. The [full-suite baseline](evidence/legacy-suite.txt) fails importing removed `UserAnswer` (the [full-suite run after extraction](evidence/full-suite-after.txt) confirms the same blocker); this is logged as BUG-S2-001, not hidden by changing historical tests. Its earlier reproduction is in `docs/prototypes/trivia23/results/product-suite.txt`.

## Source provenance and limits

Requirements supplied in the user's task reference LocalUVU `sprint-1-grade.docx`, `Sprint-1-transcript.docx`, `Sprint-1-milestone.docx`, and Appendices A–C. Those specific documents are not present in this repository and were not accessed. Transcript timestamps are task-provided references, not independently verified quotations:

- Defect classification: transcript 29:39–31:15, bug-report/metrics rubric.
- Class limits: grading Design item 1, transcript 16:03–17:09.
- Design patterns: grading Design item 5, transcript 19:57–20:36.
- Refactoring: transcript 0:59–1:21 and 30:00–31:15.

Repository evidence used: `docs/sprint1_testing_plan.md`, `docs/updated trivia class diagram.png`, current models/serializers/views/migrations, git baseline `1c51a24`, and recorded local test execution. Historical QA claims are retained as historical reports. Live hosting, manual browser QA, instructor presentation, production data migration, historical coverage and actual team work hours were not measured. No team assignment or external planning record was changed.

## Boundary testing addition

See [boundary value analysis](boundary-testing.md) and the **Boundary cases** sheet in the [test register](../sprint-2-test-case-register.xlsx): 16 local tests passed; CLI selection is explicitly blocked by BUG-S2-001. Application behavior is unchanged.

## Browser testing addition

The [TRIVIA-12 interim testing plan/report](trivia12-testing-report.md) consolidates current unit/integration/browser execution, selected-source coverage, technique derivation, [function mapping](function-test-map.csv), pending dependencies and the later-update checklist. It is partial ticket evidence, not a claim that other students' work or full acceptance is complete.

[Playwright UI testing](ui-testing.md) covers the integrated frontend using real browsers, Django APIs and a fresh SQLite database. See [execution outcomes](ui-test-results.md), the **UI cases** sheet in the cumulative register, and `tests/ui/`. This evidence is separate from earlier HTTP-client, historical and boundary runs. Product bugs are documented in Jira without fixes in this change.
