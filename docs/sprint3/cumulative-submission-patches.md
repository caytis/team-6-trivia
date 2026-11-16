# Cumulative submission patch instructions

These are **replacement/insert sections**, not a claim that the cumulative DOCX was edited. The current local document copy is `Trivia_Game_Document_Updated(1).docx`; use its latest team-controlled version before merging.

## Design chapter §5.6

Replace the existing ambiguous three-pattern table/paragraph with the revised **Factory / Strategy / Facade** status matrix in `design-patterns-correction.md`. Embed `design-patterns.mmd` rendered to a figure, clearly explaining actual vs proposed dependencies. Preserve the original RF-S2-001 refactoring record and historical test run; don't convert the proposed Facade and composition Strategy into implemented claims. Note that the Sprint 2 Observer proposal is *not* counted in the revised credited three patterns.

## Testing chapter §7.3.3 New Test Cases

Replace the blanket heading-level sentence ("Technique: state transition testing") with: **Technique and input-selection rationale is specified separately for each New Test Cases row.** Paste the corresponding case ID, strategy, derived input/boundary/transition and evidence path from workbook sheet `Strategy audit S2` directly into the table, so the evaluator does not need the workbook to find methodology. Keep historical execution results unchanged. Mark any unsupported technique as requirement-based, not formal coverage.

## Sprint 3 testing and assessment

Add the plan and selection table from `sprint3-integration-test-plan.md` with status *planned* until executed. After real runs, supply counts by backend and each engine, versions, test date, failing/blocked modules, MySQL migration/restart evidence, distinct defects, verified retests and representative test IDs. Do not report planned cases as passes. Reconcile TRIVIA-56 common schema, requirements, diagram, manual and README changes only after observed implementation.

## Category story

Add the approved category rules from `category-story-implementation-contract.md` to SRS/design and the actual implemented interface manual. Cross-reference original User Story 2, TRIVIA-32, TRIVIA-33 publication filtering and `category-test-design.md`; include implementation and tests only once proven. Record exact commit, reviewer, demonstration and acceptance limitations.

## Submission evidence checklist

- [ ] Team-approved decisions and final story list/owners
- [ ] Reconciled live source code/classes and final design diagram
- [ ] Corrected New Test Cases table pasted into cumulative submission
- [ ] Dated full Django suite and Chromium/Firefox/WebKit runs
- [ ] MySQL 8.4 Compose persistence and restart proof
- [ ] Linked Jira defects/retests and teammate workflow walkthrough
- [ ] Updated SRS, README, architecture/data model and illustrated manual where warranted
- [ ] PR/commit and cumulative submission section/page links

No evidence URL or observed status has been invented here.
