# Sprint 3 correction: three design patterns

**Status:** Design correction drafted; implementation and instructor approval not verified. **Related:** TRIVIA-22, TRIVIA-45 feedback correction 8/12. **Source reviewed:** `Trivia_Game_Document_Updated(1).docx`, section 5.6/table of patterns, and provided feedback text. Original `Grade 2-5.docx` and meeting transcript were not available here, so meeting details are taken from the task description.

## Baseline and correction

The Sprint 2 cumulative document already lists **Simple Factory** (implemented), **Strategy through subtype polymorphism** (existing code), and **Observer** (planned). The requested correction is to make the three-pattern design explicit and defensible, not to relabel an architecture layer as a GoF design pattern or claim an unbuilt Observer is in the app. The implementation status below is conservative until the current repository and demonstration are reviewed.

| Pattern | Participants / relationship | Concrete problem and example interaction | Status and code evidence | Tradeoff |
|---|---|---|---|---|
| **Simple Factory** | `QuizBuilderSerializer` → `QuestionFactory.create(...)` → concrete MC/TF/blank `Question` subtypes | A valid builder payload is validated, then the factory chooses and persists the subtype and its options. Creation logic is concentrated rather than duplicated in views and serializers. | **Previously documented as implemented** in Sprint 2, RF-S2-001. Verify current `src/backend/trivia/` factory, serializers and tests before asserting it still passes. Existing cited demonstration: `trivia.test_sprint2.QuizBuilderRegressionTests.test_play_and_check_api_contract`. | Adding a fourth subtype changes the factory branch. This is acceptable with only three product types; no speculative registry is needed. |
| **Strategy** (answer-evaluation policy) | `QuestionViewSet.check` → polymorphic question subtype (`Question.as_subclass`) → subtype `is_correct(answer)` | The same answer-check request evaluates multiple choice by selected option, true/false by Boolean value, and blank by normalized accepted text. The checking caller does not select among all rules itself. | **Subtype polymorphism exists according to Sprint 2 documentation**, but calling it the textbook *composition-based Strategy pattern* is debatable. To remove ambiguity, **propose** an `AnswerEvaluationStrategy` interface and separate MC/TF/Text strategy objects selected by a narrow resolver. **That composition refactor is not implemented.** | Current inheritance is simpler and aligns with Django model subtypes. Composition makes policies independently testable, but adds objects and migrations/call-site risk if done unnecessarily. Ask the professor whether existing subtype-based strategy is accepted before approving a refactor. |
| **Facade** (quiz publishing orchestration) | Browser/DRF controller → proposed `QuizPublicationService.publish(...)` → `Quiz`/`Category`/`QuestionFactory`/transaction/visibility checks | A publish request should validate the builder, resolve a selected or new category, create quiz/questions atomically, establish public visibility and produce a shareable result. A single thin service hides orchestration from views without hiding domain validation. | **Proposed only; not implemented or proven.** This replaces Sprint 2's speculative multiplayer Observer in the three-pattern correction because publication/category coordination is a committed project workflow; Observer remains a future optional design, not one of the credited three. | Adds indirection and another class. Keep it small, keep serializer input validation and model invariants in their rightful layers, and avoid duplicating DRF/ORM behavior. |

## Responsibilities and design constraints

- Keep Factory responsible **only for construction**, not authentication, publication policy or browsing.
- Keep each Strategy evaluator focused on one question kind. Existing subtype methods may stay until a team-approved refactor is genuinely necessary.
- Keep the proposed Facade as **orchestration** only. Delegate category validation to serializer/domain rules; use `transaction.atomic()` for multi-record writes; do not put unrelated query, history, score or account functionality in it.
- The Sprint 2 report explicitly says current model class-size limits were **not met** and proposes a separate migration (RF-S2-002); no new design diagram can claim that issue has been resolved.
- Existing current-version class names and API endpoints must be verified before concrete code changes. A proposed pattern is not evidence of executable functionality.

## Traceable examples

1. **Factory:** POST valid build data → `QuizBuilderSerializer` validates → `QuestionFactory.create` selects type and saves subtype/options → quiz questions can be fetched.
2. **Strategy (current polymorphic behavior):** POST answer → `QuestionViewSet.check` loads subtype → subtype `is_correct(answer)` returns judgment. Proposed composition would substitute `AnswerEvaluationStrategy.evaluate(question, answer)` behind a resolver; this API is a design proposal, not an existing symbol.
3. **Facade (proposed):** POST publish payload → `QuizPublicationService.publish` runs atomic create/resolve/visibility operations → returns published quiz ID or validation error; existing actual flow may differ.

## Diagram and cumulative submission

Use `docs/sprint3/design-patterns.mmd` for a **supplemental proposed class diagram**. Dashed classes are proposed; do **not** replace the existing implemented class diagram until current classes are reconciled. In the cumulative design chapter replace the ambiguous three-pattern paragraph/table with the table above and embed the rendered diagram, explicitly labeled *implemented/documented* vs *planned*.

## Completion checklist

- [ ] Verify Factory participants and tests against current commit; record hash and test run.
- [ ] Confirm with instructor/team whether subtype polymorphism qualifies as Strategy; if not, schedule a composition refactor and mark it planned until merged.
- [ ] Team approves Facade as third pattern or chooses another genuine current design problem; record decision and rationale.
- [ ] Reconcile participant names with actual class diagram and class-count rubric.
- [ ] Update cumulative design section, diagram image, contents/cross-references and implementation backlog.
- [ ] Attach commit/PR, a dated demo if required and final cumulative submission location. Preserve Sprint 1/2 historical artifacts.

**Implementation tasks requiring approval:** [not yet agreed]. **Commit/demo:** [pending]. **Cumulative section:** Design Patterns / Class Diagram [pending].
