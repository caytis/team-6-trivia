# Cumulative metrics and defect classification

Planning: Sprint 2 instructor correction; unassigned until team planning. Collected locally 2026-10-24. No hosted-site measurements are claimed.

## Defect counting rule

[bugs.csv](bugs.csv) extends the original [Sprint 1 bug log](../sprint1_testing_plan.md#3-bug-report-log), retaining its date, tester, case IDs, priority, severity, developer, fix date, and status. Original descriptions and verification claims remain in that historical document. Discovery sprint is independent of fix/refactoring sprint. The new date on BUG-S2-001 is the local reproduction date; the earlier architecture-prototype record already establishes discovery in Sprint 2, but its exact initial discovery date is unavailable.

Assign exactly one class to each unique defect ID at discovery:

- **refactored:** all affected scopes have a completed refactoring entry and change reference predating discovery.
- **non-refactored:** all affected scopes have affirmative baseline/change-history evidence that they were not refactored by discovery. Absence of a log alone is insufficient evidence.
- **mixed:** established root cause spans both refactored and non-refactored scopes. Count once in mixed, never once per file or in both principal buckets.
- **unknown:** affected scope or contemporaneous history is insufficient, including unresolved partial evidence. Record why and revisit when evidence arrives; never force a binary classification.

Use [refactoring-log.md](refactoring-log.md) scope boundaries, dates and references. New code is non-refactored unless it has subsequently undergone a documented refactoring. Tests changed to correct expectations still count in the historical defect record; don't reinterpret the old bug as a newly introduced product defect. Reopened/duplicate reports keep the original ID/discovery sprint. Fixing or reclassifying a defect does not create another defect; retain reclassification evidence in its evidence field. For each sprint: total = refactored + non-refactored + mixed + unknown. Zero means zero **recorded** defects in that bucket, not proof of defect absence.

Run `python3 tools/sprint2/report.py` to validate IDs/evidence and regenerate counts. Source is the CSV, not test failure count. BUG-S2-001 tracks the single import blocker; do not count each skipped legacy test as a separate defect.

| Discovery sprint | Total recorded | Refactored | Non-refactored | Mixed | Unknown | Completeness |
|---|---:|---:|---:|---:|---:|---|
| Sprint 1 | 1 | 0 | 0 | 0 | 1 | Available historical log only; binary classification unavailable |
| Sprint 2 | 1 | 0 | 0 | 0 | 1 | Partial local collection; not sprint-close totals |
| Sprint 3 | | | | | | Not collected |
| Sprint 4 | | | | | | Not collected |
| Recorded total | 2 | 0 | 0 | 0 | 2 | Excludes uncollected future measurements |

No historical non-refactored/refactored totals are inferred from today's code. No defect found in the new factory regressions establishes a zero *sprint-wide* defect rate.

## Existing five categories continue

The original metric definitions, Sprint 1 values and targets remain in [QA sections 4.1–4.2](../sprint1_testing_plan.md#4-qa-metrics-plan). Values below are transcribed historical claims, not newly verified measurements. No original timesheets, coverage artifact or complete historical source snapshot was supplied for remeasurement. In particular, current failing suite must not inherit the historical 100% pass rate. Targets are separate from actuals.

| Sprint | Design: design/code hours | Testing: defects/100 SLOC | QA: statement coverage | Process: schedule variance | Maintenance: verified fix rate |
|---|---|---|---|---|---|
| 1 (historically reported) | 66.7% (28/42 h) | 0.34 (1/292 ×100) | 99% (443/445) | -28.6% (10/14 d) | 100% (1/1) |
| 2 | | | | | |
| 3 | | | | | |
| 4 | | | | | |

Sprint 2 measurements for these five categories are pending: collect logged design/coding hours, defined production SLOC, executable statement coverage, approved planned/actual sprint dates, and verified status at sprint close. Do not derive schedule variance from today's date or coverage from pass counts. For zero defects, report fix rate N/A rather than divide by zero. Cumulative ratios must use summed numerators/denominators, not averages of sprint percentages; cumulative aggregates remain unavailable until source measurements are collected.

Local regression evidence is supplemental: 3/3 focused tests pass before and after extraction; full suite has a pre-existing import error. These are not replacements for any of the five metrics.

## TRIVIA-12 selected-source measurement (2026-10-24)

The 19 existing focused backend cases passed under coverage.py 7.17.0. Five-file denominator (models, factory, scoreCalc, serializers, views): **368/461 statements = 79.83%**, **30/62 branches = 48.39%**. Raw [JSON](evidence/trivia12-coverage.json) and [text](evidence/trivia12-coverage.txt) are retained. The text report's 76% is a combined statement/branch value. This result does not include frontend JS or the browser server process and does not replace the pending sprint-wide QA metric above. The selected statement value falls below 80% before rounding; no threshold compliance is claimed.

Latest browser run: **72/72 executions passed** across 24 cases in three engines; no skipped/flaky outcomes. The full backend suite still fails its historical module import, despite 19 current tests passing. [TRIVIA-12 report](trivia12-testing-report.md) explains denominators, gaps and evidence. Pass rate, statement coverage, branch coverage and defect fix rate are separate measurements.
