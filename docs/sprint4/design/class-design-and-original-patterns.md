# Sprint 4 class design and retained decomposition proposal

Reviewed 2026-12-05, revision `4196be80500312da27571f426f1254e812ff11a1`. The [current class diagram](../diagrams/class-diagram.png), [complete UML source](../diagrams/class-diagram.mmd) and [model reference](model-reference.md) replace the earlier submitted class snapshot for current design discussions.

There are 18 project-owned persistent model classes. AuthUser is Django-owned; it is linked to the trivia profile through a nullable one-to-one field. The active web workflow uses category/quiz/questions/choices, persisted attempts/responses and QA imports. Seven session/leaderboard compatibility models remain in source. Question subclasses use Django multi-table inheritance.

## Class-size findings

Current declared fields include User 8, Quiz 10, Question 7, GameSession 12, QuizAttempt 16, QuizResponse 13 and QaImport 11. Player and Answer each have 6. The three question subtypes each declare one additional field and inherit seven Question fields, excluding their implicit framework parent link. Methods and field inventories are listed exhaustively in the model reference; count totals are source structure, not a claim that the five-field course limit has been satisfied.

## Earlier proposed decomposition

![Historical decomposition proposal](../diagrams/class-decomposition-proposed.png)

This is a historical design proposal retained for continuity, not the implemented structure or a complete migration plan for the current schema. Its earlier User/Quiz/GameSession allocation predates newer ownership, sharing, auth and attempt/response fields. It must be redesigned and independently tested before implementation. No fields, inheritance or migrations were changed by this documentation update.

Any future decomposition must preserve auth/profile links, quiz owner and share-token behavior, attempt ownership/order/deadlines, saved-history snapshots, foreign-key deletion rules, response uniqueness and API compatibility. Count project-owned inherited state; moving fields to a superclass does not by itself meet a limit. Data migrations require value/row-count checks and both SQLite/MySQL verification.

## Current patterns

See the [reviewed pattern record](design-patterns-correction.md). Simple Factory, composition-based Strategy and publication Facade are implemented in the updated working tree. Observer and decomposition remain proposals. See the current Section 5.6 record; runtime verification is pending. The original Sprint 2 design record remains in its original folder as history.
