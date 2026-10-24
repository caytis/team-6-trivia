# Sprint 2 design correction and local pattern demonstration

Planned sprint: 2. Assignment: unassigned until team planning. This is a supplement to the submitted [class diagram](../updated%20trivia%20class%20diagram.png); the image is historical and does not describe the current implementation completely.

## Evidence and counting convention

The professor's User, GameSession, and Question/Questions correspond to project-owned `trivia.models.User`, `GameSession`, and singular `Question`. The submitted image shows User 6 fields/6 methods, GameSession 10/7, and Question 7/3. The current source has User 6/6, GameSession 9/7, and Question 7/4. The diagram includes a session category relation absent from current source; current Question belongs to Quiz rather than directly to Category. Do not restore those relationships as an incidental refactor.

Count each explicitly declared persistent field, including IDs, foreign keys (once, not again for `_id`), timestamps, and nullable fields. Count every declared method including constructors, static methods and `__str__`, excluding only pure getters/setters. The generated audit conservatively includes getters/setters, so its method counts are upper bounds; all these bounds are below ten. Framework-inherited fields/methods, ORM managers, reverse descriptors, enum constants, class constants and nested Meta configuration are excluded from declared counts. Project-owned inherited state must also be considered: current question subtypes have eight effective fields each (seven base fields plus one subtype field), excluding framework-generated parent links. Merely moving fields into a superclass does not solve the limit.

Run `python3 tools/sprint2/report.py`; checked results are in [counts.md](evidence/counts.md). Additional violations: Quiz 6 fields, Player 6, Answer 6. Third-party Django User and framework classes are outside this course audit; this application's custom User is not third-party.

## Proposed decomposition — design only, not implemented

Every field list below includes the ID and owning one-to-one link where applicable. Reverse relationships add no stored field. Existing public methods should delegate to these cohesive components, preserving API names and return values. No proposed class needs more than ten methods.

| Class | Proposed stored fields (at most five) | Responsibility / methods |
|---|---|---|
| User | id, username, email, password_hash | Account identity; register, login, update_profile, change_password, get_stats, __str__ (6) |
| UserLifecycle | id, user, created_at, is_active | Account lifecycle (0 methods) |
| GameSession | id, host, game_mode, max_players | Membership coordination; start, end, add_player, remove_player, get_current_question, get_leaderboard, __str__ (7), delegate state |
| SessionProgress | id, session, status, current_question_index | Session progression state (0 methods) |
| SessionTiming | id, session, created_at, started_at, ended_at | Session timing (0 methods) |
| Question | id, quiz, text, question_type | Common question identity; get_formatted_text, as_subclass, is_correct, __str__ (4) |
| QuestionPresentation | id, question, difficulty, points, media_url | Presentation/scoring metadata (0 methods) |
| MultipleChoiceQuestion | inherited Question's four plus correct_option | Correct-option policy; get_options, is_correct (2 declared, <=6 effective) |
| TrueFalseQuestion | inherited Question's four plus correct_answer | Boolean policy; is_correct (1 declared, <=5 effective) |
| FillInTheBlankQuestion | inherited Question's four plus accepted_answers | Text policy; normalize, get_accepted_answers, is_correct (3 declared, <=7 effective) |
| Quiz | id, category, title, description | Quiz identity; get_questions, __str__ (2) |
| QuizTiming | id, quiz, created_at, updated_at | Quiz audit timestamps (0 methods) |
| Player | id, session, user, score, is_ready | Membership and score; add_score, set_ready, leave_session, __str__ (4) |
| PlayerTiming | id, player, joined_at | Join timestamp (0 methods) |
| Answer | id, question, player, answer_text, is_correct | Submitted response; check_answer, __str__ (2) |
| AnswerTiming | id, answer, answered_at | Submission timestamp (0 methods) |

Other project model classes already meet declared limits; retain their responsibilities and relationships. Proposed components have one-to-one ownership and cascade with their owner. Keep uniqueness of User.username/email and Player(session,user), all existing FK directions, IDs, subtype identity, option order, and serialized output.

```mermaid
classDiagram
  User "1" *-- "1" UserLifecycle : planned
  GameSession "1" *-- "1" SessionProgress : planned
  GameSession "1" *-- "1" SessionTiming : planned
  User "1" <-- "*" GameSession : host
  GameSession "1" <-- "*" Player
  User "1" <-- "*" Player
  Quiz "1" <-- "*" Question
  Question "1" *-- "1" QuestionPresentation : planned
  Question <|-- MultipleChoiceQuestion
  Question <|-- TrueFalseQuestion
  Question <|-- FillInTheBlankQuestion
  MultipleChoiceQuestion "1" <-- "*" Choice
  Quiz "1" *-- "1" QuizTiming : planned
  Player "1" *-- "1" PlayerTiming : planned
  Answer "1" *-- "1" AnswerTiming : planned
  Player "1" <-- "*" Answer
  Question "1" <-- "*" Answer
```

Implementation remains outstanding: the requested class-limit criterion is not met by the current models. Local hosting is not required for this work. It was deferred here because it needs coordinated schema/API migration and broader current-schema regressions, not because the site is offline. RF-S2-002 tracks it without claiming completion.

Migration sequence: add components first; RunPython copies each existing row's state/timestamps preserving IDs and nulls; verify row counts and values; switch model methods, filters, serializers (explicit fields/source), admin, seed data and front-end/API callers; only then remove old fields in a later migration. Provide reverse data copy before removal, handle auto timestamps without overwriting historical values, and test on an anonymized database copy. Test create/read/update/delete, cascades, uniqueness, subtype loading, unchanged API JSON, and forward/backward migrations. Fix or replace historical tests with traced requirements first. No data migration is required for RF-S2-001 because it changes no models.

## Three-pattern plan and Sprint 2 demonstration

1. **Simple Factory — implemented in Sprint 2 (RF-S2-001).** Actual problem: quiz-builder transport code directly manages three subtype construction workflows. `QuizBuilderSerializer` is the client, `QuestionFactory.create` selects and persists a concrete product, and the three Question subclasses are products. The serializer retains validation and transaction ownership. This is the Simple Factory idiom, not a claim to implement GoF Factory Method. Tradeoff: the factory still changes when adding a subtype; explicit branching is easy to review for three types. No registry or dynamic loading is necessary.
2. **Strategy through subtype polymorphism — existing implementation, locally demonstrated.** `QuestionViewSet.check` loads a concrete subtype using `Question.as_subclass`, then delegates `is_correct(answer)` to multiple-choice, true/false, or normalized text policies. Common result rendering awards points. This is inheritance-based policy selection; policies are not independently injectable objects. Tradeoffs: ORM subtype lookup and persistence coupling; alternative composition would ease runtime policy replacement. Evidence: `models.py`, `views.py`, TC-S2-RF-001 and 003. Team/instructor should confirm that this and Simple Factory qualify toward the rubric's three-pattern requirement.
3. **Observer — planned only.** Future multiplayer session changes publish session-started, answer-recorded, and score-updated events; gameplay owns events, leaderboard and UI notification subscribers react. Fit: avoid embedding each consumer in session logic. Tradeoffs: delivery ordering, retries and idempotence; do not introduce until an actual multiplayer event flow is implemented. No Observer implementation/demo is claimed.

```mermaid
classDiagram
  QuizBuilderSerializer ..> QuestionFactory : create validated question
  QuestionFactory ..> MultipleChoiceQuestion : creates
  QuestionFactory ..> TrueFalseQuestion : creates
  QuestionFactory ..> FillInTheBlankQuestion : creates
  QuestionViewSet ..> Question : as_subclass / is_correct
  Question <|-- MultipleChoiceQuestion
  Question <|-- TrueFalseQuestion
  Question <|-- FillInTheBlankQuestion
```

Local demo: from repository root, run `.venv/bin/python src/backend/manage.py test trivia.test_sprint2.QuizBuilderRegressionTests.test_play_and_check_api_contract --verbosity=2`. It creates all three types through the HTTP test client, fetches the player-safe payload, and submits an answer for grading. This needs neither hosting nor a running database. Results are included in the before/after evidence; an instructor presentation/manual browser demo remains unrecorded.
