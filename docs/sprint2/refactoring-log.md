# Sprint 2 refactoring log

Planning: Sprint 2 instructor correction; owner unassigned pending team planning.
Prepared before implementation on 2026-10-24. Baseline: `1c51a24`.

## RF-S2-001 — Question creation factory

Selected code: `src/backend/trivia/serializers.py:QuizBuilderSerializer.create`, specifically the per-question construction branch. Problem: HTTP payload handling also owns subtype selection, choice persistence, and correct-option wiring. Improvement: extract `trivia/question_factory.py:QuestionFactory.create`; serializer retains category/quiz creation and the existing transaction boundary.

Preserved behavior: validated inputs create the same model subtype and fields, blank media URLs become null, multiple-choice option order and correct index are preserved, accepted answers join with newlines, and any failure rolls back the entire builder transaction. No intended feature or bug fix is included. Unsupported types keep the prior fill-in-the-blank fallback; validation rejects them before construction.

Affected scope for QA: only the construction loop in `QuizBuilderSerializer.create` and the new factory. Validation, grading, models, and unrelated serializer code are outside this refactoring scope. Completion sprint: 2 (local implementation; review pending). Change reference: working-tree diff against `1c51a24`, `git diff -- src/backend/trivia/serializers.py`; new factory and regression files must be included in the eventual commit/PR. No commit/PR has been created; team must attach its reviewable hash/URL before marking this criterion complete.

Evidence: see `evidence/before.txt`, `evidence/after.txt`, `evidence/legacy-suite.txt`, and `evidence/full-suite-after.txt`. The new current-schema regression suite runs before and after extraction; the historical suite import failure is a pre-existing blocker, not a passing regression run.

## RF-S2-002 — Oversized model decomposition

Selection and proposed decomposition are recorded in `design.md`. Status: design prepared, implementation deferred. Existing schema and APIs depend on these fields; do not classify these models as refactored on the basis of this plan. Migration and compatibility tests are required before implementation. No production data was accessed or migrated.
