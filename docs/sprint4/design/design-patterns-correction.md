# Sprint 4 design patterns and current participants

Source review 2026-12-05, revision `4196be80500312da27571f426f1254e812ff11a1`. This corrects historical diagrams without changing application code.

| Design | Current participants and responsibility | Status and limitation |
| --- | --- | --- |
| Simple Factory | QuizBuilderSerializer.create calls QuestionFactory.create to construct MC, true/false and fill-in-the-blank models and options. The serializer owns validation and transaction scope. | Implemented Simple Factory idiom; not GoF Factory Method. New subtypes require a factory branch. |
| Subtype polymorphism | Question.as_subclass resolves model subtypes. attempt_service.grade handles MC choice validation/comparison and invokes true/false and blank is_correct methods. | Implemented inheritance-based behavior. No injected composition-based Strategy interface or resolver exists. |
| Transactional application service | QuizResponseViewSet calls submit_response; QuizAttemptViewSet calls complete_attempt. These functions coordinate ownership, row locking, order, deadlines, persistence and derived scores. | Implemented application-service structure; not evidence of a third GoF pattern or a publication Facade class. |
| Composition-based Strategy | Earlier proposed AnswerEvaluationStrategy and MC/TF/Text objects. | Not implemented. Remains an optional refactor requiring its own decision and verification. |
| Publication Facade | Earlier proposed QuizPublicationService would coordinate publishing. Today orchestration is in QuizBuilderSerializer and QuizViewSet. | No such class exists. No implementation or rubric credit is claimed. |
| Observer | Earlier multiplayer notification proposal. | No app-specific Observer event/subscriber system or live room flow is implemented. |

![Current construction and grading](../diagrams/factory-and-question-subtypes.png)

The [current flow source](../diagrams/factory-and-question-subtypes.mmd) replaces historical standalone QuestionViewSet.check grading. That endpoint now rejects grading without an attempt. The [separate proposed pattern diagram](../diagrams/design-patterns-proposed.mmd) deliberately keeps unimplemented classes marked as planned. Source evidence does not justify claiming three implemented GoF patterns.

Construction regression coverage is in trivia.test_sprint2; attempts and response contracts are covered in trivia.test_quiz_attempts, trivia.test_anonymous_attempt_state and trivia.test_gameplay_contracts. Test modules are traceability references, not a new test-execution claim.
