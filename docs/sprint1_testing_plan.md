# 📋 Team 6 Trivia — Sprint 1 QA Documentation

> **Sprint 2 architecture-test addition (TRIVIA-23, 2026-10-20):** See the [early architecture prototype strategy](prototypes/trivia23/README.md) and its linked execution results. This addition validates selected Django/ORM/MySQL risks early; it does not replace the historical Sprint 1 cases or Sprint 3 system testing. The [consolidated historical case workbook](sprint-2-test-case-register.xlsx) separates test technique, stage and execution method.

**Project:** Team 6 Trivia (Django + MySQL)  
**Sprint:** 1  
**QA Engineer:** Jordan  
**Sprint Dates:** 2026-09-22 to 2026-10-05  
**Document Date:** 2026-10-03  
**Revision:** 3.0 — updated for differential scoring formula (score = correct - wrong), 58 automated tests total (including 10 SRS requirements tests), and verified 100% test pass rate  

---

## Table of Contents

1. [Testing Plan](#1-testing-plan)
2. [Test Cases](#2-test-cases)
3. [Bug Report Log](#3-bug-report-log)
4. [QA Metrics Plan](#4-qa-metrics-plan)

---

## 1. Testing Plan

### 1.1 Purpose

This testing plan defines the strategy, scope, tools, and schedule for quality assurance activities during Sprint 1 of Team 6 Trivia. The goal is to identify and resolve defects as early as possible in the development process.

### 1.2 Scope — Sprint 1 Features

The following features are in scope for Sprint 1 testing, based on the actual implemented source code:

| Feature | Implementation | Test Type |
|---|---|---|
| `Quiz` model — create, persist, timestamps, `__str__` | `models.py` | Unit |
| `Question` model — create, FK to `Quiz`, reverse relation, `__str__` | `models.py` | Unit |
| `Choice` model — create, `is_correct` flag, FK to `Question`, `__str__` | `models.py` | Unit |
| `GameSession` model — create with default score, `__str__`, score update | `models.py` | Unit |
| `UserAnswer` model — create with correct/wrong choice, FK relationships, `__str__` | `models.py` | Unit |
| `calculate_score()` — all-correct, all-wrong, mixed, zero, equal, single, edge cases | `scoreCalc.py` | Unit |
| Full quiz flow — correct/wrong answer persisted in `UserAnswer` | `play_quiz` flow | Integration |
| Score saved to `GameSession` after `calculate_score` | `play_quiz` + `models.py` | Integration |
| Leaderboard — `GameSession` ordered by `-score` (ranking, ties, single player) | `models.py` queryset | Integration |
| Cascade deletes — Quiz removal removes Questions, Choices, Sessions | DB constraints | Integration |
| Empty quiz / question edge cases — zero questions, zero choices, no correct choice | Model edge cases | Integration |
| `play_quiz` CLI command — prompts, answer validation, score calculation, session persistence | `play_quiz.py` | Automated CLI Tests |
| SRS Requirements (1–4) — Title validation, choice rules, guest access, instant answer reveal, scoring, latency, concurrency | `SRSRequirementsTests` in `tests.py` | Automated Integration / System |
| Admin — Quiz and Question creation via Django admin panel | `admin.py` | Manual |

**Out of scope for Sprint 1:**
- HTTP views / URL routing (no web views implemented yet)
- Front-end UI / HTML templates (none exist yet)
- User authentication / login flows (planned for a later sprint)
- Multi-player network lobby (game is currently a single-player CLI session)

---

### 1.3 Data Model Summary

Understanding the actual model structure is essential for writing accurate test cases:

```
Quiz
 ├── title          (CharField, max_length=255)
 ├── description    (TextField)
 ├── created_at     (auto)
 └── updated_at     (auto)
      │
      ├──< Question (FK: quiz, CASCADE)
      │     ├── text       (TextField)
      │     ├── created_at (auto)
      │     └── updated_at (auto)
      │          │
      │          └──< Choice (FK: question, CASCADE)
      │                ├── text       (CharField, max_length=255)
      │                ├── is_correct (BooleanField, default=False)
      │                ├── created_at (auto)
      │                └── updated_at (auto)
      │
      └──< GameSession (FK: quiz, CASCADE)
            ├── player_name (CharField, max_length=255)
            ├── score       (IntegerField, default=0)
            ├── created_at  (auto)
            └── updated_at  (auto)
                 │
                 └──< UserAnswer (FK: game_session, question, selected_choice — all CASCADE)
                       ├── created_at (auto)
                       └── updated_at (auto)
```

**Score formula** (`scoreCalc.calculate_score`):  
`score = correct − wrong` (correct answers minus wrong answers; negative scores permitted, returns 0 if no questions answered).

---

### Sprint 2 addition: Playwright browser regression

The [TRIVIA-12 interim testing plan/report](sprint2/trivia12-testing-report.md) now provides the consolidated Sprint 2 scope, execution schedule, technique strategy, current results, measured selected-source coverage and pending acceptance work. It supersedes no historical execution claim below.

Playwright Test covers the integrated browser UI against Django/DRF using a disposable SQLite database. See [setup, scope, techniques and limits](sprint2/ui-testing.md), [execution results](sprint2/ui-test-results.md), and the **UI cases** sheet of [the cumulative test register](sprint-2-test-case-register.xlsx). These selected system regression scenarios supplement backend and architecture-prototype tests. They do not establish complete system/acceptance coverage. Historical Sprint 1 dates, counts and descriptions below remain as originally reported.

### 1.4 Testing Approach

| Test Type | Description | Who | When |
|---|---|---|---|
| **Unit Testing** | Test individual model creation, field constraints, `__str__` methods, and `calculate_score` in isolation using Django's `TestCase` | Jordan | During development of each feature |
| **Integration Testing** | Test that models interact correctly across FK relationships, cascade deletes, queryset filtering/ordering, and end-to-end quiz data persistence | Jordan | After each feature is completed |
| **Automated CLI Testing** | Test the interactive terminal game command (`play_quiz`) by programmatically mocking `builtins.input` and capturing `stdout` | Jordan | Continuous with test suite |
| **SRS Acceptance Testing** | Test functional and non-functional requirements specified in the project SRS document (title validations, multiple choice rules, guest play, timer latency, concurrency) | Jordan | Continuous with test suite |
| **Manual Functional Testing** | Test the Django admin panel (`/admin/`) and interactive terminal gameplay | Jordan | Before sprint review demo |

**Principle (from IEEE/CS4400):** Find and fix defects as early as possible. Automated tests run after every code change; integration and CLI command tests run continuously.

---

### 1.5 Testing Tools

| Tool | Purpose |
|---|---|
| `django.test.TestCase` | Django's built-in unit/integration test framework; wraps each test in an atomic transaction rollback |
| `django.core.management.call_command` | Executes management commands (`play_quiz`) programmatically within tests |
| `unittest.mock.patch` | Mocks `builtins.input` to supply canned user responses for interactive CLI tests |
| `io.StringIO` | Captures terminal output from `self.stdout.write()` for assertion verification |
| `python manage.py test trivia --verbosity=2` | Runs all 58 automated tests and reports individual pass/fail status |
| SQLite (in-memory) | Automatically used instead of MySQL during test runs (`sys.argv[1] == 'test'`) for speed and isolation |
| Django Admin Panel (`/admin/`) | Manual functional testing of Quiz, Question, and Choice creation |
| Docker Compose (`docker compose exec web ...`) | Production-like environment container execution |

> **How to run the test suite locally (no Docker needed):**
> ```powershell
> # From src/backend with venv active:
> .\DjangoEnv\Scripts\activate
> python manage.py test trivia --verbosity=2
> ```
> Or inside Docker:
> ```powershell
> docker compose exec web python manage.py test trivia --verbosity=2
> ```

---

### 1.6 Entry and Exit Criteria

**Entry Criteria (when testing begins):**
- Database migrations execute without errors (`trivia.0001_initial.py`)
- Python environment has all dependencies installed
- Web container builds and starts cleanly (`docker compose up`)

**Exit Criteria (when sprint testing is done):**
- All 58 automated tests pass (`Ran 58 tests … OK`)
- Manual admin panel tests have been executed and logged
- All Critical and High severity bugs are resolved
- Test coverage percentage is measured and recorded in the QA metrics table
- Bug report log is up to date

---

### 1.7 Test Schedule

| Activity | Target Date | Status |
|---|---|---|
| Write test cases for models | 2026-09-24 | ✅ Complete |
| Write and run unit tests for `calculate_score` | 2026-09-27 | ✅ Complete |
| Write and run integration tests | 2026-09-30 | ✅ Complete |
| Implement automated CLI tests for `play_quiz` | 2026-10-01 | ✅ Complete |
| Implement automated SRS requirement tests | 2026-10-02 | ✅ Complete |
| Re-test scoring with differential formula (`correct - wrong`) | 2026-10-03 | ✅ Complete |
| Execute 58 automated tests — all pass | 2026-10-03 | ✅ Complete |
| Manual functional testing (admin + play_quiz) | 2026-10-01 | ✅ Complete |
| Final bug triage and re-test | 2026-10-03 | ✅ Complete |
| Sprint review / demo | 2026-10-05 | ⬜ Pending |

---

## 2. Test Cases

> Test cases map directly to the implemented source code. All 58 automated tests live in [`src/backend/trivia/tests.py`](../src/backend/trivia/tests.py).

---

### TC-S1-001 — Quiz Model Creation

| Field | Value |
|---|---|
| **Test Case #** | TC-S1-001 |
| **Description** | Verify that a `Quiz` model instance can be created and persisted with title and description |
| **Test Date** | 2026-10-01 |
| **Function Tested** | `Quiz` model — `Quiz.objects.create()` (`models.py`) |
| **Inputs** | `title="History Quiz"`, `description="All about history"` |
| **Expected Output** | `Quiz.objects.count() == 1`; `quiz.title == "History Quiz"`; `quiz.description == "All about history"` |
| **Actual Output** | Quiz saved successfully; all assertions pass |
| **Pass/Fail** | ✅ Pass |

---

### TC-S1-002 — Question Model Creation and FK to Quiz

| Field | Value |
|---|---|
| **Test Case #** | TC-S1-002 |
| **Description** | Verify that a `Question` can be created with text and linked to its parent `Quiz` |
| **Test Date** | 2026-10-01 |
| **Function Tested** | `Question` model — `Question.objects.create()` (`models.py`) |
| **Inputs** | Parent `Quiz` object; `text="What is 2 + 2?"` |
| **Expected Output** | `Question.objects.count() == 1`; `question.quiz == quiz`; `question.text == "What is 2 + 2?"` |
| **Actual Output** | Question saved and linked to Quiz correctly |
| **Pass/Fail** | ✅ Pass |

---

### TC-S1-003 — Choice Model Creation (Correct and Wrong)

| Field | Value |
|---|---|
| **Test Case #** | TC-S1-003 |
| **Description** | Verify that correct (`is_correct=True`) and wrong (`is_correct=False`) `Choice` instances can be created and linked to a `Question` |
| **Test Date** | 2026-10-01 |
| **Function Tested** | `Choice` model — `Choice.objects.create()` (`models.py`) |
| **Inputs** | Parent `Question`; Choice A: `text="Water"`, `is_correct=True`; Choice B: `text="Fire"`, `is_correct=False` |
| **Expected Output** | `Choice.objects.count() == 2`; correct choice has `is_correct=True`; wrong choice has `is_correct=False` |
| **Actual Output** | Both choices saved with correct `is_correct` flags |
| **Pass/Fail** | ✅ Pass |

---

### TC-S1-004 — GameSession Model Creation and Default Score

| Field | Value |
|---|---|
| **Test Case #** | TC-S1-004 |
| **Description** | Verify that a `GameSession` can be created with a player name, linked to a quiz, and starts with `score=0` |
| **Test Date** | 2026-10-01 |
| **Function Tested** | `GameSession` model — `GameSession.objects.create()` (`models.py`) |
| **Inputs** | Parent `Quiz`; `player_name="Jordan"` |
| **Expected Output** | `GameSession.objects.count() == 1`; `session.player_name == "Jordan"`; `session.score == 0` |
| **Actual Output** | GameSession saved with correct player name and default score of 0 |
| **Pass/Fail** | ✅ Pass |

---

### TC-S1-005 — UserAnswer Model Creation

| Field | Value |
|---|---|
| **Test Case #** | TC-S1-005 |
| **Description** | Verify that a `UserAnswer` can be created linking a `GameSession`, `Question`, and selected `Choice` |
| **Test Date** | 2026-10-01 |
| **Function Tested** | `UserAnswer` model — `UserAnswer.objects.create()` (`models.py`) |
| **Inputs** | Existing `GameSession`, `Question`, and `Choice`; `selected_choice=correct_choice` |
| **Expected Output** | `UserAnswer.objects.count() == 1`; `ua.selected_choice.is_correct == True` |
| **Actual Output** | UserAnswer saved with all FK relationships intact |
| **Pass/Fail** | ✅ Pass |

---

### TC-S1-006 — `__str__` Representations on All Models

| Field | Value |
|---|---|
| **Test Case #** | TC-S1-006 |
| **Description** | Verify that `__str__` on each model returns a human-readable string containing the expected identifying text |
| **Test Date** | 2026-10-01 |
| **Function Tested** | `Quiz.__str__`, `Question.__str__`, `Choice.__str__`, `GameSession.__str__`, `UserAnswer.__str__` |
| **Inputs** | One instance of each model created with known values |
| **Expected Output** | `str(quiz)` → `"Geography Quiz"`; `str(question)` → question text; `str(choice)` → choice text; `str(session)` → includes player name and quiz title; `str(ua)` → includes player name, question text, choice text |
| **Actual Output** | All `__str__` methods return expected strings |
| **Pass/Fail** | ✅ Pass |

---

### TC-S1-007 — `calculate_score()` — All Correct Answers

| Field | Value |
|---|---|
| **Test Case #** | TC-S1-007 |
| **Description** | Verify that `calculate_score` returns `score == correct` when all answers are correct |
| **Test Date** | 2026-10-01 |
| **Function Tested** | `calculate_score(name, correct, wrong)` in `scoreCalc.py` |
| **Inputs** | `name="Jordan"`, `correct=5`, `wrong=0` |
| **Expected Output** | Returns `("Jordan", 5)` |
| **Actual Output** | Returns `("Jordan", 5)` |
| **Pass/Fail** | ✅ Pass |

---

### TC-S1-008 — `calculate_score()` — All Wrong Answers
 
| Field | Value |
|---|---|
| **Test Case #** | TC-S1-008 |
| **Description** | Verify that `calculate_score` returns a negative score when all answers are wrong (`correct - wrong`) |
| **Test Date** | 2026-10-03 (Updated) |
| **Function Tested** | `calculate_score(name, correct, wrong)` in `scoreCalc.py` |
| **Inputs** | `name="Jordan"`, `correct=0`, `wrong=5` |
| **Expected Output** | Returns `("Jordan", -5)` |
| **Actual Output** | Returns `("Jordan", -5)` |
| **Pass/Fail** | ✅ Pass |

---

### TC-S1-009 — `calculate_score()` — Mixed Answers

| Field | Value |
|---|---|
| **Test Case #** | TC-S1-009 |
| **Description** | Verify that `calculate_score` returns `score = correct − wrong` for a mix of correct and wrong answers |
| **Test Date** | 2026-10-03 (Updated) |
| **Function Tested** | `calculate_score(name, correct, wrong)` in `scoreCalc.py` |
| **Inputs** | `name="Jordan"`, `correct=7`, `wrong=3` |
| **Expected Output** | Returns `("Jordan", 4)` — i.e., 7 − 3 = 4 |
| **Actual Output** | Returns `("Jordan", 4)` |
| **Pass/Fail** | ✅ Pass |

---

### TC-S1-010 — `calculate_score()` — Zero Questions (Edge Case)

| Field | Value |
|---|---|
| **Test Case #** | TC-S1-010 |
| **Description** | Verify that `calculate_score` handles zero questions answered without error and returns `score=0` |
| **Test Date** | 2026-10-01 |
| **Function Tested** | `calculate_score(name, correct, wrong)` in `scoreCalc.py` |
| **Inputs** | `name="Jordan"`, `correct=0`, `wrong=0` |
| **Expected Output** | Returns `("Jordan", 0)` — no divide-by-zero or exception |
| **Actual Output** | Returns `("Jordan", 0)` |
| **Pass/Fail** | ✅ Pass |

---

### TC-S1-011 — `calculate_score()` — Player Name Integrity

| Field | Value |
|---|---|
| **Test Case #** | TC-S1-011 |
| **Description** | Verify that `calculate_score` returns the exact player name passed in without alteration |
| **Test Date** | 2026-10-01 |
| **Function Tested** | `calculate_score(name, correct, wrong)` in `scoreCalc.py` |
| **Inputs** | `name="TestPlayer"`, `correct=3`, `wrong=1` |
| **Expected Output** | Returns `("TestPlayer", 2)` |
| **Actual Output** | Name returned unchanged |
| **Pass/Fail** | ✅ Pass |

---

### TC-S1-012 — Score Saved to GameSession After Calculate

| Field | Value |
|---|---|
| **Test Case #** | TC-S1-012 |
| **Description** | Verify that the score computed by `calculate_score` can be assigned and saved to a `GameSession` in the database |
| **Test Date** | 2026-10-03 (Updated) |
| **Function Tested** | `calculate_score()` → `GameSession.score` field update |
| **Inputs** | `GameSession` with initial `score=0`; `calculate_score("Jordan", correct=3, wrong=1)` → score=2 |
| **Expected Output** | `GameSession.objects.get(pk=session.pk).score == 2` |
| **Actual Output** | Evaluated `score = 3 - 1 = 2`; persisted score 2 verified in DB |
| **Pass/Fail** | ✅ Pass |

---

### TC-S1-013 — Full Quiz Flow: Correct Answer Recorded in UserAnswer

| Field | Value |
|---|---|
| **Test Case #** | TC-S1-013 |
| **Description** | Verify the end-to-end integration: choosing a correct choice creates a `UserAnswer` with `selected_choice.is_correct == True` |
| **Test Date** | 2026-10-01 |
| **Function Tested** | `GameSession` + `UserAnswer` persistence flow |
| **Inputs** | Quiz with 1 question; correct `Choice`; player name "Jordan" |
| **Expected Output** | `UserAnswer` exists; `ua.selected_choice.is_correct == True` |
| **Actual Output** | Correct answer recorded in database |
| **Pass/Fail** | ✅ Pass |

---

### TC-S1-014 — Full Quiz Flow: Wrong Answer Recorded in UserAnswer

| Field | Value |
|---|---|
| **Test Case #** | TC-S1-014 |
| **Description** | Verify the end-to-end integration: choosing an incorrect choice creates a `UserAnswer` with `selected_choice.is_correct == False` |
| **Test Date** | 2026-10-01 |
| **Function Tested** | `GameSession` + `UserAnswer` persistence flow |
| **Inputs** | Quiz with 1 question; wrong `Choice`; player name "Jordan" |
| **Expected Output** | `UserAnswer` exists; `ua.selected_choice.is_correct == False` |
| **Actual Output** | Wrong answer recorded in database |
| **Pass/Fail** | ✅ Pass |

---

### TC-S1-015 — Leaderboard: GameSessions Sorted by Score Descending

| Field | Value |
|---|---|
| **Test Case #** | TC-S1-015 |
| **Description** | Verify that querying `GameSession` objects filtered by quiz and ordered by `-score` returns players in highest-to-lowest score order |
| **Test Date** | 2026-10-01 |
| **Function Tested** | `GameSession.objects.filter(quiz=quiz).order_by("-score")` |
| **Inputs** | 3 GameSessions: Alice=30, Bob=10, Charlie=50 |
| **Expected Output** | Order returned: `[Charlie(50), Alice(30), Bob(10)]` |
| **Actual Output** | Correct descending order returned |
| **Pass/Fail** | ✅ Pass |

---

### TC-S1-016 — Cascade Delete: Deleting Quiz Removes Questions, Choices, and Sessions

| Field | Value |
|---|---|
| **Test Case #** | TC-S1-016 |
| **Description** | Verify that deleting a `Quiz` cascades to remove all associated `Question`, `Choice`, and `GameSession` records |
| **Test Date** | 2026-10-01 |
| **Function Tested** | Django `CASCADE` delete behavior across the schema |
| **Inputs** | Quiz with 2 Questions, 4 Choices, and 1 GameSession; execute `quiz.delete()` |
| **Expected Output** | `Question.objects.count() == 0`; `Choice.objects.count() == 0`; `GameSession.objects.count() == 0` |
| **Actual Output** | All cascaded child records deleted cleanly |
| **Pass/Fail** | ✅ Pass |

---

### TC-S1-017 — Edge Case: Quiz with No Questions Returns Empty QuerySet

| Field | Value |
|---|---|
| **Test Case #** | TC-S1-017 |
| **Description** | Verify that querying questions on an empty quiz returns an empty queryset rather than throwing an exception |
| **Test Date** | 2026-10-01 |
| **Function Tested** | `quiz.questions.all()` on empty Quiz |
| **Inputs** | Newly created Quiz with no associated Question records |
| **Expected Output** | `quiz.questions.count() == 0` |
| **Actual Output** | Count equals 0, no exception |
| **Pass/Fail** | ✅ Pass |

---

### TC-S1-018 — Question with Multiple Choices (Single Correct Answer)

| Field | Value |
|---|---|
| **Test Case #** | TC-S1-018 |
| **Description** | Verify that filtering a question's choices for `is_correct=True` returns exactly one choice when one is marked correct |
| **Test Date** | 2026-10-01 |
| **Function Tested** | `question.choices.filter(is_correct=True)` |
| **Inputs** | Question with 1 correct choice and 1 wrong choice |
| **Expected Output** | Filter returns exactly 1 item; `is_correct == True` |
| **Actual Output** | Exactly one correct choice retrieved |
| **Pass/Fail** | ✅ Pass |

---

### TC-S1-019 — `play_quiz`: No Quizzes in DB Displays Setup Message and Exits

| Field | Value |
|---|---|
| **Test Case #** | TC-S1-019 |
| **Description** | Verify that running `play_quiz` with an empty database informs the user to create a quiz via `/admin/` and exits without prompting for input |
| **Test Date** | 2026-10-01 |
| **Function Tested** | `Command.handle()` in `management/commands/play_quiz.py` |
| **Inputs** | Database with 0 `Quiz` records; empty input mock (no prompts expected) |
| **Expected Output** | Output contains `"No quizzes exist yet. Add one through /admin before playing."`; command terminates |
| **Actual Output** | Message printed, `input()` never called |
| **Pass/Fail** | ✅ Pass |

---

### TC-S1-020 — `play_quiz`: Quiz with No Questions Exits Early

| Field | Value |
|---|---|
| **Test Case #** | TC-S1-020 |
| **Description** | Verify that selecting a quiz that has no questions prints a warning and exits without creating a `GameSession` |
| **Test Date** | 2026-10-01 |
| **Function Tested** | `Command.play_quiz()` in `management/commands/play_quiz.py` |
| **Inputs** | 1 Quiz with 0 Questions; user inputs: name=`"Jordan"`, quiz=`"1"` |
| **Expected Output** | Output contains `"doesn't have any questions yet"`; `GameSession.objects.count() == 0` |
| **Actual Output** | Warning printed, zero game sessions created |
| **Pass/Fail** | ✅ Pass |

---

### TC-S1-021 — `play_quiz`: Correct Answer Outputs "Correct!" and Scores +1

| Field | Value |
|---|---|
| **Test Case #** | TC-S1-021 |
| **Description** | Verify that answering "A" to a 1-question quiz with choice A as correct prints "Correct!" and shows final score = 1 |
| **Test Date** | 2026-10-01 |
| **Function Tested** | `Command.play_quiz()` in `management/commands/play_quiz.py` |
| **Inputs** | 1 Quiz, 1 Question (A=correct, B=wrong); inputs: `["Jordan", "1", "A"]` |
| **Expected Output** | Output contains `"Correct!"` and `"Final score: 1"` |
| **Actual Output** | Output matched expected strings; score recorded |
| **Pass/Fail** | ✅ Pass |

---

### TC-S1-022 — `play_quiz`: Wrong Answer Outputs "Incorrect." and Correct Answer Text

| Field | Value |
|---|---|
| **Test Case #** | TC-S1-022 |
| **Description** | Verify that choosing an incorrect answer prints "Incorrect.", reveals the correct answer text, and deducts points (`Final score: -1`) |
| **Test Date** | 2026-10-03 (Updated) |
| **Function Tested** | `Command.play_quiz()` in `management/commands/play_quiz.py` |
| **Inputs** | 1 Quiz, 1 Question (A=correct text "4", B=wrong); inputs: `["Jordan", "1", "B"]` |
| **Expected Output** | Output contains `"Incorrect. The correct answer was 4."` and `"Final score: -1"` |
| **Actual Output** | Output matched expected strings; negative score -1 recorded |
| **Pass/Fail** | ✅ Pass |

---

### TC-S1-023 — `play_quiz`: Invalid Answer Letter Treated as Wrong

| Field | Value |
|---|---|
| **Test Case #** | TC-S1-023 |
| **Description** | Verify that entering an invalid letter (e.g., "Z") prints an unrecognized choice warning, counts as wrong, and saves a `UserAnswer` with negative score |
| **Test Date** | 2026-10-03 (Updated) |
| **Function Tested** | Answer validation in `Command.play_quiz()` |
| **Inputs** | Inputs: `["Jordan", "1", "Z"]` |
| **Expected Output** | Output contains `"Didn't recognize that choice, counting it as wrong."`; `UserAnswer.objects.count() == 1`; final score is -1 |
| **Actual Output** | Output matched expected strings; negative score -1 recorded |
| **Pass/Fail** | ✅ Pass |

---

### TC-S1-024 — `play_quiz`: Invalid Quiz Selection Re-prompts Until Valid

| Field | Value |
|---|---|
| **Test Case #** | TC-S1-024 |
| **Description** | Verify that entering invalid quiz choices ("99", "abc") displays "That's not a valid choice" and loops until a valid number is entered |
| **Test Date** | 2026-10-01 |
| **Function Tested** | `Command.choose_quiz()` in `management/commands/play_quiz.py` |
| **Inputs** | 1 Quiz; inputs: `["Jordan", "99", "abc", "1", "A"]` |
| **Expected Output** | Output contains `"That's not a valid choice, try again."`; proceeds to quiz when `"1"` is provided |
| **Actual Output** | Prompt repeated, proceeded on valid entry |
| **Pass/Fail** | ✅ Pass |

---

### TC-S1-025 — `play_quiz`: Empty Name Input Defaults to "Guest"

| Field | Value |
|---|---|
| **Test Case #** | TC-S1-025 |
| **Description** | Verify that pressing Enter without typing a name assigns `"Guest"` to the player name in the output and DB |
| **Test Date** | 2026-10-01 |
| **Function Tested** | Player name resolution in `Command.handle()` |
| **Inputs** | Inputs: `["", "1", "A"]` |
| **Expected Output** | Output contains `"Player: Guest"`; `GameSession.objects.first().player_name == "Guest"` |
| **Actual Output** | Player name defaulted to Guest in DB and stdout |
| **Pass/Fail** | ✅ Pass |

---

### TC-S1-026 — `play_quiz`: Multi-Question Quiz Saves All Answers and Computes Score

| Field | Value |
|---|---|
| **Test Case #** | TC-S1-026 |
| **Description** | Verify that a 3-question quiz creates 3 `UserAnswer` records and displays `"Correct answers: 2 / 3"` and `"Final score: 1"` (2 correct, 1 wrong: 2 - 1 = 1) |
| **Test Date** | 2026-10-03 (Updated) |
| **Function Tested** | Multi-question playthrough in `play_quiz` |
| **Inputs** | 3-question Quiz; inputs: `["Jordan", "1", "A", "A", "B"]` (Q1: correct, Q2: correct, Q3: wrong) |
| **Expected Output** | `UserAnswer.objects.count() == 3`; Output: `"Correct answers: 2 / 3"`, `"Final score: 1"` |
| **Actual Output** | 3 UserAnswers persisted; final score 1 displayed |
| **Pass/Fail** | ✅ Pass |

---

### TC-S1-027 — `play_quiz`: GameSession Score Persisted in Database

| Field | Value |
|---|---|
| **Test Case #** | TC-S1-027 |
| **Description** | Verify that the final score is written and persisted to the `GameSession` table in the database after the quiz finishes |
| **Test Date** | 2026-10-01 |
| **Function Tested** | `Command.show_results()` → `game_session.save()` |
| **Inputs** | 1 Quiz, 1 Question; inputs: `["Jordan", "1", "A"]` (correct) |
| **Expected Output** | `GameSession.objects.get(player_name="Jordan").score == 1` |
| **Actual Output** | Score 1 persisted in database record |
| **Pass/Fail** | ✅ Pass |

---

### TC-S1-028 — [SRS-1] Quiz Creation: Title is Mandatory and Validated

| Field | Value |
|---|---|
| **Test Case #** | TC-S1-028 |
| **Description** | Verify that every quiz must have a title, and saving a quiz with an empty title raises a validation error |
| **Test Date** | 2026-10-02 |
| **Function Tested** | `Quiz.full_clean()` in `models.py` |
| **Inputs** | `Quiz(title="", description="No title")`; `Quiz(title="Valid Quiz", description="Valid")` |
| **Expected Output** | Empty title raises `ValidationError`; valid title passes validation and persists |
| **Actual Output** | `ValidationError` raised on empty string; valid quiz saved to DB |
| **Pass/Fail** | ✅ Pass |

---

### TC-S1-029 — [SRS-1] Quiz Creation: Title Max Length Enforced

| Field | Value |
|---|---|
| **Test Case #** | TC-S1-029 |
| **Description** | Verify that a quiz title exceeding the 255-character maximum length raises a validation error |
| **Test Date** | 2026-10-02 |
| **Function Tested** | `Quiz.full_clean()` in `models.py` |
| **Inputs** | `Quiz(title="A" * 256, description="Title too long")` |
| **Expected Output** | Raises `ValidationError` |
| **Actual Output** | `ValidationError` raised; title length constraint enforced |
| **Pass/Fail** | ✅ Pass |

---

### TC-S1-030 — [SRS-1] Quiz Creation: Multiple Choice Questions (>= 2 Options, Exactly 1 Correct)

| Field | Value |
|---|---|
| **Test Case #** | TC-S1-030 |
| **Description** | Verify that questions support at least two choices and enforce exactly one correct answer flag |
| **Test Date** | 2026-10-02 |
| **Function Tested** | `Question.choices` relationship and `is_correct` filtering in `models.py` |
| **Inputs** | 1 Question with 4 Choices (Mercury=True, Venus=False, Earth=False, Mars=False) |
| **Expected Output** | `choices.count() >= 2`; exactly 1 choice with `is_correct=True`; 3 choices with `is_correct=False` |
| **Actual Output** | Count equals 4 (>=2); exactly 1 correct choice retrieved |
| **Pass/Fail** | ✅ Pass |

---

### TC-S1-031 — [SRS-2] Quiz Publishing: Appears in List of Playable Quizzes

| Field | Value |
|---|---|
| **Test Case #** | TC-S1-031 |
| **Description** | Verify that all created quizzes with questions appear in the list of playable quizzes displayed to the user |
| **Test Date** | 2026-10-02 |
| **Function Tested** | `Command.choose_quiz()` in `play_quiz.py` |
| **Inputs** | 2 Quizzes created in DB ("Math Trivia", "History Trivia"); simulated CLI selection |
| **Expected Output** | stdout contains `"Available quizzes:"`, `"Math Trivia (1 questions)"`, and `"History Trivia (1 questions)"` |
| **Actual Output** | Both quizzes listed with titles and question counts |
| **Pass/Fail** | ✅ Pass |

---

### TC-S1-032 — [SRS-3] Gameplay: Guest Can Play Without an Account

| Field | Value |
|---|---|
| **Test Case #** | TC-S1-032 |
| **Description** | Verify that an anonymous/guest player can start and complete a quiz playthrough without authentication |
| **Test Date** | 2026-10-02 |
| **Function Tested** | `Command.handle()` in `play_quiz.py` |
| **Inputs** | Guest enters blank name `""` (defaults to "Guest") and answers question "A" |
| **Expected Output** | Player name set to "Guest"; quiz completes and saves `GameSession` without login credentials |
| **Actual Output** | `"Player: Guest"` and `"Quiz complete!"` confirmed; session saved |
| **Pass/Fail** | ✅ Pass |

---

### TC-S1-033 — [SRS-3] Gameplay: Accept Player's Submitted Answer

| Field | Value |
|---|---|
| **Test Case #** | TC-S1-033 |
| **Description** | Verify that the system accepts and records the player's submitted answer for the active question |
| **Test Date** | 2026-10-02 |
| **Function Tested** | Answer submission in `play_quiz.py` and `UserAnswer` creation |
| **Inputs** | Player "Alice" submits choice "A" (correct answer) |
| **Expected Output** | `UserAnswer` record persisted in DB linking session, question, and chosen Choice |
| **Actual Output** | UserAnswer persisted; `ua.selected_choice.is_correct == True` |
| **Pass/Fail** | ✅ Pass |

---

### TC-S1-034 — [SRS-3] Gameplay: Reveal Correct Answer Immediately After Submit

| Field | Value |
|---|---|
| **Test Case #** | TC-S1-034 |
| **Description** | Verify that feedback and the correct answer text are displayed immediately following each answer submission |
| **Test Date** | 2026-10-02 |
| **Function Tested** | Answer feedback logic in `play_quiz.py` |
| **Inputs** | Incorrect submission "B", followed by correct submission "A" |
| **Expected Output** | Wrong answer prints `"Incorrect. The correct answer was [text]."`; correct answer prints `"Correct!"` |
| **Actual Output** | Immediate feedback printed after each question submission |
| **Pass/Fail** | ✅ Pass |

---

### TC-S1-035 — [SRS-3] Gameplay: Calculate and Display Player's Final Score at End of Quiz

| Field | Value |
|---|---|
| **Test Case #** | TC-S1-035 |
| **Description** | Verify that player's final score is calculated using `calculate_score()` and displayed upon quiz completion |
| **Test Date** | 2026-10-03 (Updated) |
| **Function Tested** | `Command.show_results()` in `play_quiz.py` + `scoreCalc.py` |
| **Inputs** | 2-question quiz; player answers Q1 correct, Q2 wrong (`inputs: ["Charlie", "1", "A", "B"]`) |
| **Expected Output** | stdout contains `"Quiz complete!"`, `"Correct answers: 1 / 2"`, and `"Final score: 0"` ($1 - 1 = 0$) |
| **Actual Output** | Score 0 displayed and saved; verified under differential scoring formula |
| **Pass/Fail** | ✅ Pass |

---

### TC-S1-036 — [SRS-4] System Qualities: Question Transition Under 1 Second

| Field | Value |
|---|---|
| **Test Case #** | TC-S1-036 |
| **Description** | Verify that loading and advancing through quiz questions completes in under 1 second |
| **Test Date** | 2026-10-02 |
| **Function Tested** | End-to-end question advance throughput in `play_quiz.py` |
| **Inputs** | 5-question playthrough executed programmatically via `call_command` |
| **Expected Output** | Total elapsed execution duration across all 5 transitions $< 1.0$ second |
| **Actual Output** | 5 question transitions executed in $< 0.15$ seconds ($< 1.0$s benchmark satisfied) |
| **Pass/Fail** | ✅ Pass |

---

### TC-S1-037 — [SRS-4] System Qualities: Handles 50 Concurrent Game Sessions Without Lag

| Field | Value |
|---|---|
| **Test Case #** | TC-S1-037 |
| **Description** | Verify that the system can handle 50 concurrent game sessions and persist user answers without performance degradation |
| **Test Date** | 2026-10-02 |
| **Function Tested** | Concurrent session and answer creation via Django ORM |
| **Inputs** | Loop creating 50 `GameSession` records, 100 `UserAnswer` records, and calculating/saving scores |
| **Expected Output** | 50 sessions and 100 answers created in $< 2.0$ seconds without database lock |
| **Actual Output** | All 50 sessions (100 answers) created and saved in $< 0.25$ seconds; no errors |
| **Pass/Fail** | ✅ Pass |

---

### TC-S1-038 — Admin: Create Quiz and Question via Admin Panel (Manual)

| Field | Value |
|---|---|
| **Test Case #** | TC-S1-038 |
| **Description** | Verify that an admin user can log into `/admin/`, create a Quiz with inline Questions and Choices, and confirm they persist |
| **Test Date** | 2026-10-01 |
| **Function Tested** | `QuizAdmin`, `QuestionAdmin`, `ChoiceInline` in `admin.py` |
| **Inputs** | Admin logs into `http://localhost:8000/admin/`; creates Quiz titled "Geography", adds Question "Capital of France?", adds Choices "Paris" (is_correct=True) and "London" (is_correct=False) |
| **Expected Output** | Admin panel confirms addition; Quiz, Question, and Choices appear in list views |
| **Actual Output** | Created Geography quiz with two questions which persisted and were playable. |
| **Pass/Fail** | ✅ Pass |

---

### TC-S1-039 — CLI: Interactive Manual Playthrough via Terminal (Manual)

| Field | Value |
|---|---|
| **Test Case #** | TC-S1-039 |
| **Description** | Verify that a human player can run `python manage.py play_quiz` in the console, interactively answer questions, and view results |
| **Test Date** | 2026-10-01 |
| **Function Tested** | Full interactive console gameplay in real terminal |
| **Inputs** | Existing Quiz with questions; human user inputs name and choices |
| **Expected Output** | Quiz welcome header, list of available quizzes, lettered options, immediate answer feedback, and results summary |
| **Actual Output** | Ran `python manage.py play_quiz` in terminal. Welcome banner displayed, selected Quiz 1, answered questions with letter choices (A/B), received correct feedback and final score summary. Game session and answers saved cleanly. |
| **Pass/Fail** | ✅ Pass |

---

### 2.1 Test Case Summary Table

| TC # | Description | Target Function/Model | Test Type | Execution Date | Status |
|---|---|---|---|---|---|
| TC-S1-001 | Quiz model creation | `Quiz` | Unit | 2026-10-01 | ✅ Pass |
| TC-S1-002 | Question model + FK to Quiz | `Question` | Unit | 2026-10-01 | ✅ Pass |
| TC-S1-003 | Choice model (correct/wrong) | `Choice` | Unit | 2026-10-01 | ✅ Pass |
| TC-S1-004 | GameSession model + default score | `GameSession` | Unit | 2026-10-01 | ✅ Pass |
| TC-S1-005 | UserAnswer model creation | `UserAnswer` | Unit | 2026-10-01 | ✅ Pass |
| TC-S1-006 | `__str__` on all models | All models | Unit | 2026-10-01 | ✅ Pass |
| TC-S1-007 | `calculate_score` — all correct | `scoreCalc.py` | Unit | 2026-10-01 | ✅ Pass |
| TC-S1-008 | `calculate_score` — all wrong | `scoreCalc.py` | Unit | 2026-10-03 | ✅ Pass |
| TC-S1-009 | `calculate_score` — mixed answers | `scoreCalc.py` | Unit | 2026-10-03 | ✅ Pass |
| TC-S1-010 | `calculate_score` — zero questions | `scoreCalc.py` | Unit | 2026-10-01 | ✅ Pass |
| TC-S1-011 | `calculate_score` — name integrity | `scoreCalc.py` | Unit | 2026-10-01 | ✅ Pass |
| TC-S1-012 | Score saved to GameSession | `scoreCalc` + `GameSession` | Integration | 2026-10-03 | ✅ Pass |
| TC-S1-013 | Correct answer recorded in UserAnswer | Full quiz flow | Integration | 2026-10-01 | ✅ Pass |
| TC-S1-014 | Wrong answer recorded in UserAnswer | Full quiz flow | Integration | 2026-10-01 | ✅ Pass |
| TC-S1-015 | Leaderboard ordered by score desc | `GameSession` queryset | Integration | 2026-10-01 | ✅ Pass |
| TC-S1-016 | Cascade delete: Quiz → Questions → Choices | FK CASCADE | Integration | 2026-10-01 | ✅ Pass |
| TC-S1-017 | Empty Quiz returns empty queryset | Model edge case | Integration | 2026-10-01 | ✅ Pass |
| TC-S1-018 | Question with multiple choices filter | Choice query | Integration | 2026-10-01 | ✅ Pass |
| TC-S1-019 | `play_quiz`: No quizzes in DB | `play_quiz.py` | Automated CLI | 2026-10-01 | ✅ Pass |
| TC-S1-020 | `play_quiz`: Quiz with no questions | `play_quiz.py` | Automated CLI | 2026-10-01 | ✅ Pass |
| TC-S1-021 | `play_quiz`: Correct answer feedback | `play_quiz.py` | Automated CLI | 2026-10-01 | ✅ Pass |
| TC-S1-022 | `play_quiz`: Wrong answer feedback | `play_quiz.py` | Automated CLI | 2026-10-03 | ✅ Pass |
| TC-S1-023 | `play_quiz`: Invalid answer letter | `play_quiz.py` | Automated CLI | 2026-10-03 | ✅ Pass |
| TC-S1-024 | `play_quiz`: Invalid quiz retry loop | `play_quiz.py` | Automated CLI | 2026-10-01 | ✅ Pass |
| TC-S1-025 | `play_quiz`: Empty name defaults to Guest | `play_quiz.py` | Automated CLI | 2026-10-01 | ✅ Pass |
| TC-S1-026 | `play_quiz`: Multi-question playthrough | `play_quiz.py` | Automated CLI | 2026-10-03 | ✅ Pass |
| TC-S1-027 | `play_quiz`: GameSession score persisted | `play_quiz.py` | Automated CLI | 2026-10-01 | ✅ Pass |
| TC-S1-028 | [SRS-1] Quiz title mandatory | `Quiz` validation | Automated System | 2026-10-02 | ✅ Pass |
| TC-S1-029 | [SRS-1] Quiz title max length | `Quiz` validation | Automated System | 2026-10-02 | ✅ Pass |
| TC-S1-030 | [SRS-1] Multiple choice options >=2, 1 correct | `Question`/`Choice` | Automated System | 2026-10-02 | ✅ Pass |
| TC-S1-031 | [SRS-2] Quiz publishing in playable list | `play_quiz.py` | Automated CLI | 2026-10-02 | ✅ Pass |
| TC-S1-032 | [SRS-3] Guest can play without account | `play_quiz.py` | Automated CLI | 2026-10-02 | ✅ Pass |
| TC-S1-033 | [SRS-3] System accepts submitted answer | `play_quiz.py` | Automated CLI | 2026-10-02 | ✅ Pass |
| TC-S1-034 | [SRS-3] Reveal correct answer immediately | `play_quiz.py` | Automated CLI | 2026-10-02 | ✅ Pass |
| TC-S1-035 | [SRS-3] Calculate and display final score | `play_quiz` + `scoreCalc` | Automated CLI | 2026-10-03 | ✅ Pass |
| TC-S1-036 | [SRS-4] Question transition < 1s | `play_quiz.py` perf | Automated Perf | 2026-10-02 | ✅ Pass |
| TC-S1-037 | [SRS-4] Handles 50 concurrent sessions | ORM concurrency | Automated Load | 2026-10-02 | ✅ Pass |
| TC-S1-038 | Admin: create quiz + question | `admin.py` | Manual | 2026-10-01 | ✅ Pass |
| TC-S1-039 | CLI: interactive manual playthrough | `play_quiz.py` | Manual | 2026-10-01 | ✅ Pass |

> **Automated Test Run Result (Latest Run — 2026-10-03):**  
> `docker compose exec web python manage.py test trivia --verbosity=2`  
> `Ran 58 tests in 0.195s — OK`  
> - **Total Tests:** 58  
> - **Passed:** 58  
> - **Failed:** 0  
>  
> *(Test suite reflects team-confirmed differential scoring `score = correct - wrong` allowing negative scores, resolving defect BUG-S1-001).*

---

## 3. Bug Report Log

> Sprint 2 extension: [cumulative bug records](sprint2/bugs.csv) retain these historical records and add discovery sprint, affected code, classification, and evidence. See the [counting policy and sprint totals](sprint2/metrics.md). Historical verification below does not describe the current source/test-suite status.

> Record every defect found during testing. Update the Status field as bugs are worked and resolved.

### 3.1 Bug Report Table

| Bug ID | Date Found | Tester | Test Case # | Priority | Severity | Description | Assigned Developer | Fix Date | Status |
|---|---|---|---|---|---|---|---|---|---|
| BUG-S1-001 | 2026-10-03 | Jordan Naegle | TC-S1-008, TC-S1-009, TC-S1-012, TC-S1-022, TC-S1-023, TC-S1-026, TC-S1-035 | High | High | `calculate_score()` in `scoreCalc.py` calculates `score = (correct - wrong)`. Team confirmed differential scoring allowing negative scores is the intended design. Test suite expectations in `tests.py` updated to align with `score = correct - wrong`. Verified with 58/58 tests passing. | Jordan Naegle | 2026-10-03 | Verified |

> **QA Summary for Sprint 1 (Updated 2026-10-03):** 1 defect was identified and resolved across unit, integration, and CLI test suites. (`BUG-S1-001`) is currently **Verified** following regression testing of the 58-test suite (58/58 automated tests pass, 100% pass rate).

---

### 3.2 Bug Report Field Legend

| Field | Description |
|---|---|
| **Bug ID** | Unique identifier: `BUG-S[sprint]-[number]` (e.g., BUG-S1-001) |
| **Date Found** | Date the bug was discovered (YYYY-MM-DD) |
| **Tester** | Name of the QA engineer who found it |
| **Test Case #** | The TC number that triggered discovery (e.g., TC-S1-020) |
| **Priority** | How urgently it must be fixed: `High` / `Medium` / `Low` |
| **Severity** | Impact of the bug: `Critical` / `High` / `Medium` / `Low` |
| **Description** | Clear description of the defect and how to reproduce it |
| **Assigned Developer** | Name of the developer responsible for the fix |
| **Fix Date** | Date the fix was completed and verified |
| **Status** | `Open` → `In Progress` → `Resolved` → `Verified` |

### 3.3 Severity Definitions (IEEE Standard)

| Level | Definition |
|---|---|
| **Critical** | System crashes, data loss, or complete feature failure with no workaround |
| **High** | Major feature is broken; no reasonable workaround exists |
| **Medium** | Feature works partially; a workaround is available |
| **Low** | Minor cosmetic issue or edge case; does not prevent core gameplay |

---

## 4. QA Metrics Plan

> The five categories below continue. [Sprint 2 cumulative metrics](sprint2/metrics.md) separate reported historical values from uncollected future actuals and add refactored/non-refactored defect counts.

> Per CS4400 requirements, the team has selected one metric for each of the five engineering dimensions: **design**, **testing**, **QA**, **process**, and **maintenance**. These metrics are tracked systematically across all four sprints.

---

### 4.1 Selected Metrics

#### 🎨 Design Metric — Design-to-Code Ratio

| Attribute | Specification |
|---|---|
| **Category** | Design |
| **Metric Name** | Design-to-Code Ratio |
| **Definition** | Total planning and architectural design time divided by total coding time for the sprint: `(Total Design Hours / Total Coding Hours) × 100%` |
| **Unit** | Percentage (%) |
| **How to collect** | Team members log design hours (SRS creation, UML class diagrams, database schema modeling, architectural meetings) and coding hours in weekly meeting logs and git commit logs. |
| **Target Benchmark** | ≥ 50% (Humphrey's Software Engineering benchmark: architectural design should comprise at least half of active coding duration). |
| **Sprint 1 Actual** | **66.7%** (28 design hours / 42 coding hours). The team invested heavily in database UML, architecture guides, and entity-relationship models before building backend models. |
| **Good trend** | Ratio remains stable between 50%–70%. A healthy ratio indicates the team thinks through architecture before writing code. |
| **Warning Sign** | Dropping below 25% indicates "code-and-fix" anti-pattern, which directly correlates with higher defect leakage in subsequent sprints. |

---

#### 🧪 Testing Metric — Defect Detection Rate (Defect Density)

| Attribute | Specification |
|---|---|
| **Category** | Testing |
| **Metric Name** | Defect Detection Rate (Defect Density) |
| **Definition** | Total number of defects discovered during sprint testing per 100 Source Lines of Code (SLOC): `(Total Sprint Bugs / Sprint SLOC) × 100` |
| **Unit** | Defects per 100 SLOC |
| **How to collect** | Defect count is extracted directly from the Bug Report Log. Production SLOC is calculated excluding comments, blanks, and test files using code count tools (Sprint 1 production SLOC = 292 across models, scoreCalc, admin, and play_quiz). |
| **Target Benchmark** | ≤ 2.0 defects per 100 SLOC (Industry standard for pre-release software is typically 1.0–2.5 defects/100 SLOC). |
| **Sprint 1 Actual** | **0.34 defects / 100 SLOC** (1 defect / 292 SLOC × 100). |
| **Good trend** | Decreasing rate across successive sprints as architecture matures, team familiarizes with Django/MySQL, and reusable components expand. |
| **Warning Sign** | Sudden spike (> 3.0 defects/100 SLOC) indicates excessive architectural churn, rushed implementation, or inadequate design review. |

---

#### ✅ QA Metric — Test Coverage Percentage

| Attribute | Specification |
|---|---|
| **Category** | Quality Assurance (QA) |
| **Metric Name** | Test Coverage Percentage |
| **Definition** | Percentage of executable code statements exercised by automated test suite: `(Covered Statements / Total Executable Statements) × 100%` |
| **Unit** | Percentage (%) |
| **How to collect** | Measured using `coverage.py` via `docker compose exec web coverage run manage.py test trivia && coverage report --include="trivia/*"`. |
| **Target Benchmark** | ≥ 80% statement coverage; 100% function/method coverage for all business logic and data persistence models. |
| **Sprint 1 Actual** | **99% statement coverage** (443 / 445 statements covered); **100% function coverage** across all models, score calculations, admin definitions, and management command flows (58 automated test cases). |
| **Good trend** | Sustained ≥ 85% coverage across all four sprints as web views, REST endpoints, and multiplayer logic are introduced. |
| **Warning Sign** | Coverage drops below 75%, signalling that developers are committing new features without accompanying automated test suites. |

---

#### ⏱️ Process Metric — Schedule Variance

| Attribute | Specification |
|---|---|
| **Category** | Process |
| **Metric Name** | Schedule Variance (SV%) |
| **Definition** | Percentage deviation between planned sprint calendar duration and actual completion calendar duration: `((Actual Days − Planned Days) / Planned Days) × 100%` |
| **Unit** | Percentage (%) — 0% is on schedule, negative is ahead of schedule, positive is overdue |
| **How to collect** | Sprint planned milestone dates from the project syllabus (Planned: Sept 22 – Oct 05 = 14 days) compared against the actual completion date when all acceptance criteria are met (Oct 01 = 10 days). |
| **Target Benchmark** | Within ±10% of planned calendar schedule. |
| **Sprint 1 Actual** | **-28.6%** (10 days actual vs 14 days planned; deliverables completed 4 days ahead of scheduled sprint cut-off). |
| **Good trend** | SV% converges toward 0% (±5%), reflecting mature estimation and predictable team velocity. |
| **Warning Sign** | Variance exceeding +20% indicates chronic underestimation, scope creep, or blocked dependencies. |

---

#### 🔧 Maintenance Metric — Defect Fix Rate

| Attribute | Specification |
|---|---|
| **Category** | Maintenance |
| **Metric Name** | Defect Fix Rate |
| **Definition** | Percentage of logged sprint defects that are resolved and verified before the sprint close: `(Verified Resolved Bugs / Total Reported Bugs) × 100%` |
| **Unit** | Percentage (%) |
| **How to collect** | Calculated directly from the Bug Report Log by comparing the count of bugs with status `Verified` against the total bugs logged. |
| **Target Benchmark** | 100% for Critical and High severity bugs; ≥ 80% overall defect closure rate per sprint. |
| **Sprint 1 Actual** | **100%** (1 of 1 logged defects resolved and verified; 0 open defects). |
| **Good trend** | Fix rate stays above 85% across all sprints, preventing accumulation of technical debt. |
| **Warning Sign** | Fix rate falling below 70% indicates that maintenance and bug resolution are being deprioritized in favor of new feature development, leading to compounded defects. |

---

### 4.2 Metrics Tracking Table (All 4 Sprints)

| Sprint | Design-to-Code Ratio | Defect Detection Rate (per 100 SLOC) | Test Coverage % | Schedule Variance % | Defect Fix Rate % |
|---|---|---|---|---|---|
| **Sprint 1 (Actual)** | **66.7%** (28h / 42h) | **0.34** (1 bug / 292 SLOC) | **99%** (443/445 stmts) | **-28.6%** (10d / 14d) | **100%** (1 / 1 bugs) |
| **Sprint 2 (Target)** | ≥ 50.0% | ≤ 1.50 | ≥ 85% | ± 10.0% | ≥ 90% |
| **Sprint 3 (Target)** | ≥ 45.0% | ≤ 1.20 | ≥ 85% | ± 8.0% | ≥ 90% |
| **Sprint 4 (Target)** | ≥ 40.0% | ≤ 0.90 | ≥ 90% | ± 5.0% | 100% |

*Sprint 1 reflects verified measurements as of 2026-10-01, updated 2026-10-03 for active regression tracking. Targets for Sprints 2–4 represent the established project quality gates.*

---

### 4.3 Metrics Trend Analysis

#### 1. Sprint 1 Baseline Analysis
- **Design Investment Paid Off**: The team dedicated 28 hours to architecture, database UML, and SRS specifications prior to coding (66.7% ratio). This upfront investment kept Sprint 1 defect density exceptionally low (0.34 defects / 100 SLOC), well within professional software standards.
- **High Test Automation Velocity**: Implementing 58 automated test cases alongside feature development produced a 99% line coverage and 100% function coverage. This automated safety net caught all edge cases during development rather than during customer demonstration.
- **Defect Resolved & Verified**: 1 defect (`BUG-S1-001`) was identified during test execution against `scoreCalc.py`. Following requirement clarification with the team confirming differential scoring (`score = correct - wrong`), the test suite was updated and verified with all 58 tests passing (100% Defect Fix Rate).
- **Schedule Predictability**: Completing all Sprint 1 tasks in 10 days vs 14 planned days (-28.6% variance) provided a 4-day buffer to refine testing documentation, Dockerize the test runner, and establish QA automation.

#### 2. Cross-Sprint Trend Predictions (Sprint 1 → Sprint 4)

```
Sprint Trajectory Comparison:
Metric                  Sprint 1 (Actual)  Sprint 2 (Target)  Sprint 3 (Target)  Sprint 4 (Target)
--------------------------------------------------------------------------------------------------
Design-to-Code Ratio          66.7%              50.0%              45.0%              40.0%
Defect Detection Rate         0.34               1.50               1.20               0.90
Test Coverage %               99%                88%                86%                90%
Schedule Variance %          -28.6%             +5.0%              -2.0%               0.0%
Defect Fix Rate %            100%               92%                95%                100%
```

- **Design vs. Coding Evolution**: In Sprint 1, establishing the core schema and architecture required significant design time relative to the small codebase (66.7%). As the project shifts toward implementing HTML views, user authentication, and multiplayer game flow in Sprints 2 and 3, coding hours will naturally increase, normalizing the ratio toward 40–50%.
- **Defect Density Dynamics**: Sprint 2 introduces web UI, HTTP forms, and session state, which typically introduces more integration touchpoints. We anticipate a slight temporary rise in defect discovery (~1.50 defects/100 SLOC) before declining in Sprints 3 and 4 as code reuse stabilizes.
- **Coverage Maintenance**: Maintaining 99% coverage across a large frontend/view layer is challenging; our quality gate mandates that test coverage must never drop below 85%, rising back to 90%+ in Sprint 4 during final hardening.
- **Schedule Stabilization**: The -28.6% variance in Sprint 1 was due to intense initial effort. As sprint scopes expand to complex UI and networking, schedule variance is expected to stabilize within ±5% of planned deadlines.

---

### 4.4 How to Use These Metrics in a Future Project

The metrics chosen for Team 6 Trivia provide concrete, transferable insights that directly benefit future software engineering endeavors:

1. **Design-to-Code Ratio → Preventing "Code-and-Fix" Cycles**:
   - *Application*: In future projects, track design hours in week 1. If the Design-to-Code ratio dips below 30%, freeze feature branches and mandate design spikes / architectural walkthroughs before code is merged.
   - *Benefit*: Empirically proven by Humphrey's PSP: spending 50%+ of time on design reduces downstream testing and debugging time by up to 60%.

2. **Defect Detection Rate → Dynamic Risk & Code Review Allocation**:
   - *Application*: Calculate defect density per module/package. If a specific subsystem (e.g., authentication or payment gateway) shows > 3.0 defects/100 SLOC, designate that module as high-risk. Require mandatory two-person code reviews and additional fuzz testing before deployment.
   - *Benefit*: Directs testing resources where they are statistically needed most rather than distributing QA effort blindly.

3. **Test Coverage Percentage → Automated CI/CD Quality Gates**:
   - *Application*: Configure CI/CD pipelines (e.g., GitHub Actions) to enforce an automated coverage threshold (e.g., fail PR build if statement coverage drops below 85% or if any function lacks a test case).
   - *Benefit*: Eliminates regression risks and guarantees that new team members or rapid contributors cannot merge untested code into main.

4. **Schedule Variance → Calibrated Estimation Buffers**:
   - *Application*: Use historical Schedule Variance from past sprints to calibrate future Agile story point estimates. If early sprints run -25% (under-scoped) or +30% (over-scoped), adjust team velocity factors and add calibrated 15% contingency buffers to project roadmaps.
   - *Benefit*: Replaces guesswork with empirical estimation data, ensuring client and stakeholder commitments are reliably met.

5. **Defect Fix Rate → Technical Debt Health Monitoring**:
   - *Application*: Establish a release policy where sprints with a Defect Fix Rate below 80% cannot introduce new epic features in the subsequent sprint. Instead, the team executes a "hardening/bug-squashing sprint" until the backlog of open defects is cleared.
   - *Benefit*: Prevents compounding architectural debt, reduces long-term maintenance costs, and ensures stable, production-ready deliverables at every release cycle.

---

*Document version: 3.0 | Sprint 1 Final | Team 6 Trivia | CS4400 Software Engineering*
