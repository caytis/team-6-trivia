# Section 5.6 — Three implemented design patterns (Sprint 4)

Implementation update: 2026-12-06, working tree supplied for review. The prior Sprint 3 feedback recognized only one implementation. The three patterns below are exercised by the existing public build and gameplay paths, not standalone demonstrations. The original factory is retained; the other two replace existing orchestration and grading branches without changing API contracts.

| Pattern / problem | Participants and interaction | Rationale and tradeoff |
| --- | --- | --- |
| Simple Factory (creational): validated payloads require different persistent question types and choices. | `src/backend/trivia/question_factory.py::QuestionFactory.create(quiz, question_data)` constructs `MultipleChoiceQuestion` and `Choice`, `TrueFalseQuestion`, or `FillInTheBlankQuestion`. `QuizPublicationService.publish` calls it for each validated question. | Centralizes construction; adding a subtype requires a branch. This is the existing Simple Factory idiom, not GoF Factory Method. |
| Strategy (behavioral): each question type has different normalization, validation and grading rules. | `src/backend/trivia/answer_strategies.py::AnswerEvaluationStrategy.evaluate`, `MCAnswerStrategy`, `TFAnswerStrategy`, `TextAnswerStrategy`, and `strategy_for`. `src/backend/trivia/attempt_service.py::submit_response` calls `grade`, which resolves a strategy by persisted subtype and calls its `evaluate`. The common result is normalized text, selected choice or None, correctness. | Separates changeable grading policies from transaction/state handling. Existing MC ID/text and legacy flag rules, TF and blank rules stay intact. New types need a registered strategy. |
| Facade (structural): publishing a quiz involves category resolution, quiz persistence and question/choice creation in one transaction. | `src/backend/trivia/views.py::QuizViewSet.build` validates through `src/backend/trivia/serializers.py::QuizBuilderSerializer`. Its `create` delegates to `src/backend/trivia/publication.py::QuizPublicationService.publish`; the facade uses Category, Quiz, QuestionFactory and Django atomic transactions. | A single entry point hides multi-model persistence and rollback from callers. Validation remains in the serializer; the facade expects validated data rather than raw requests. |

![Implemented interaction flow](../diagrams/factory-and-question-subtypes.png)

[Interaction diagram source](../diagrams/factory-and-question-subtypes.mmd) · [Class diagram source](../diagrams/design-patterns-implemented.mmd).

The old [proposal](../diagrams/design-patterns-proposed.mmd) is historical. Subtype inheritance, Django ORM, transactional attempt-service structure and proposed Observer are not additional counted patterns. Exactly three distinct designs are represented, of which two are GoF patterns and one is the previously accepted Simple Factory. If the rubric strictly requires three GoF patterns, confirm the Simple Factory classification with the instructor.

## Evidence and demo

- TC-PAT-API-001: publish mixed quiz and verify concrete persisted products and options.
- TC-PAT-API-002: select all three strategies, exercise valid and invalid inputs and complete actual gameplay for 2/3 points.
- TC-PAT-API-003: force second question creation to fail and verify category, quiz and first question roll back; retry succeeds through facade.

Tests: `src/backend/trivia/test_design_patterns.py`; regressions: `test_sprint2.py`, `test_quiz_attempts.py`, `test_anonymous_attempt_state.py`, `test_gameplay_contracts.py` in the same folder. See [dated run and demo instructions](../profile-patterns-verification.md). These tests were authored and execution attempted; runtime verification is blocked by missing dependencies in the review environment. Do not claim a pass until rerun.
