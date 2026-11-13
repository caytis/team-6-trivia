"""
tests.py — Team 6 Trivia: Sprint 1 Test Suite
==============================================
TC-S1-001  Quiz model creation
TC-S1-002  Question model creation and FK relationship to Quiz
TC-S1-003  Choice model creation and FK relationship to Question
TC-S1-004  GameSession model creation and FK relationship to Quiz
TC-S1-005  UserAnswer model creation and FK relationships
TC-S1-006  __str__ representations on all models
TC-S1-007  calculate_score — all-correct answers
TC-S1-008  calculate_score — all-wrong answers
TC-S1-009  calculate_score — mixed correct and wrong answers
TC-S1-010  calculate_score — zero questions (edge case)
TC-S1-011  calculate_score — returns player name unchanged
TC-S1-012  GameSession score saves correctly after calculate_score
TC-S1-013  [Integration] Full quiz play: correct answer recorded in UserAnswer
TC-S1-014  [Integration] Full quiz play: wrong answer recorded in UserAnswer
TC-S1-015  [Integration] Leaderboard — sessions ordered by score descending
TC-S1-016  [Integration] Cascading delete: deleting Quiz removes Questions/Choices
TC-S1-017  [Integration] Quiz with no questions returns empty queryset
TC-S1-018  [Integration] Question with multiple choices, only one is_correct
TC-S1-019  [play_quiz] No quizzes in DB — shows setup message and exits
TC-S1-020  [play_quiz] Quiz with no questions — shows warning and exits early
TC-S1-021  [play_quiz] Correct answer — outputs "Correct!" and saves score
TC-S1-022  [play_quiz] Wrong answer — outputs "Incorrect." with correct answer text
TC-S1-023  [play_quiz] Invalid answer letter — counts as wrong, saves UserAnswer
TC-S1-024  [play_quiz] Invalid quiz selection — loops until valid choice entered
TC-S1-025  [play_quiz] Empty name input — defaults player name to "Guest"
TC-S1-026  [play_quiz] Multi-question quiz — all UserAnswers saved, final score correct
TC-S1-027  [play_quiz] GameSession score persisted in DB after play
TC-S1-028  [SRS-C-001, SRS-C-008] Quiz Creation: Title is mandatory and validated
TC-S1-029  [SRS-C-008, SRS-C-011] Quiz Creation: Title max length enforced
TC-S1-030  [SRS-C-003, SRS-C-004] Quiz Creation: Multiple choice questions with >= 2 options & 1 correct
TC-S1-031  [SRS-P-005] Quiz Publishing: Appears in list of playable quizzes
TC-S1-032  [SRS-G-001] Gameplay: Guest can play without an account
TC-S1-033  [SRS-G-006] Gameplay: System accepts player's submitted answer
TC-S1-034  [SRS-G-007] Gameplay: Reveal correct answer immediately after submit
TC-S1-035  [SRS-G-009, SRS-G-010] Gameplay: Calculate and display player's final score at end of quiz
TC-S1-036  [SRS-Q-001] System Qualities: Question transition loads in under 1 second
TC-S1-037  [SRS-Q-005, SRS-Q-008] System Qualities: Handles 50 concurrent game sessions without lag

TC-S1-028 to TC-S1-037 originally cited the Sprint 1 section labels SRS-1 to SRS-4, which are
retired (SRS-1 -> SRS-C, SRS-2 -> SRS-P, SRS-3 -> SRS-G, SRS-4 -> SRS-Q). See docs/sprint3/srs-id-audit.md.
"""

import time
from io import StringIO
from unittest.mock import patch

from django.core.exceptions import ValidationError
from django.core.management import call_command # type: ignore
from django.test import TestCase # type: ignore

from trivia.models import Choice, GameSession, MultipleChoiceQuestion, Question, Quiz, QuizResponse, UserAnswer
from trivia.scoreCalc import calculate_score


# ---------------------------------------------------------------------------
# Shared helper — build a minimal quiz with one question and two choices
# ---------------------------------------------------------------------------

def make_quiz(title="Science Quiz", description="A science quiz"):
    """Create and return a Quiz instance."""
    return Quiz.objects.create(title=title, description=description)


def make_question(quiz, text="What is H2O?"):
    """Create and return a Question attached to *quiz*."""
    return Question.objects.create(quiz=quiz, text=text)


def make_playable_question(quiz, text="What is H2O?"):
    """Gameplay uses a concrete subtype, as the builder and seed data do."""
    return MultipleChoiceQuestion.objects.create(quiz=quiz, text=text)


def make_choices(question, correct_text="Water", wrong_text="Fire"):
    """Create one correct and one wrong Choice for *question*. Returns (correct, wrong)."""
    correct = Choice.objects.create(question=question, text=correct_text, is_correct=True)
    wrong   = Choice.objects.create(question=question, text=wrong_text,   is_correct=False)
    if isinstance(question, MultipleChoiceQuestion):
        question.correct_option = correct
        question.save(update_fields=['correct_option'])
    return correct, wrong


# ===========================================================================
# UNIT TESTS — Models
# ===========================================================================

class QuizModelTests(TestCase):
    """TC-S1-001: Quiz can be created and persisted."""

    def test_quiz_creation(self):
        """Quiz object is saved with correct field values."""
        quiz = make_quiz(title="History Quiz", description="All about history")
        self.assertEqual(Quiz.objects.count(), 1)
        self.assertEqual(quiz.title, "History Quiz")
        self.assertEqual(quiz.description, "All about history")

    def test_quiz_str(self):
        """TC-S1-006 (partial): Quiz.__str__ returns the title."""
        quiz = make_quiz(title="Geography Quiz")
        self.assertEqual(str(quiz), "Geography Quiz")

    def test_quiz_timestamps_set(self):
        """created_at and updated_at are auto-populated on save."""
        quiz = make_quiz()
        self.assertIsNotNone(quiz.created_at)
        self.assertIsNotNone(quiz.updated_at)


class QuestionModelTests(TestCase):
    """TC-S1-002: Question FK relationship to Quiz."""

    def setUp(self):
        self.quiz = make_quiz()

    def test_question_creation(self):
        """Question is saved and linked to its Quiz."""
        question = make_question(self.quiz, text="What is 2 + 2?")
        self.assertEqual(Question.objects.count(), 1)
        self.assertEqual(question.quiz, self.quiz)
        self.assertEqual(question.text, "What is 2 + 2?")

    def test_question_str(self):
        """TC-S1-006 (partial): Question.__str__ returns the question text."""
        question = make_question(self.quiz, text="Who wrote Hamlet?")
        self.assertEqual(str(question), "Who wrote Hamlet?")

    def test_quiz_questions_reverse_relation(self):
        """Quiz.questions is the reverse FK queryset and contains the question."""
        q1 = make_question(self.quiz, text="Q1")
        q2 = make_question(self.quiz, text="Q2")
        qs = list(self.quiz.questions.all())
        self.assertIn(q1, qs)
        self.assertIn(q2, qs)
        self.assertEqual(len(qs), 2)


class ChoiceModelTests(TestCase):
    """TC-S1-003: Choice FK relationship to Question."""

    def setUp(self):
        self.quiz     = make_quiz()
        self.question = make_question(self.quiz)

    def test_choice_creation_correct(self):
        """A correct Choice can be created and is_correct is True."""
        correct, _ = make_choices(self.question)
        self.assertTrue(correct.is_correct)
        self.assertEqual(Choice.objects.count(), 2)

    def test_choice_creation_wrong(self):
        """A wrong Choice has is_correct == False."""
        _, wrong = make_choices(self.question)
        self.assertFalse(wrong.is_correct)

    def test_choice_str(self):
        """TC-S1-006 (partial): Choice.__str__ returns choice text."""
        correct, _ = make_choices(self.question, correct_text="Paris")
        self.assertEqual(str(correct), "Paris")

    def test_question_choices_reverse_relation(self):
        """question.choices contains exactly the choices created for it."""
        correct, wrong = make_choices(self.question)
        choices = list(self.question.choices.all())
        self.assertIn(correct, choices)
        self.assertIn(wrong,   choices)
        self.assertEqual(len(choices), 2)

    def test_only_one_correct_choice_per_question(self):
        """TC-S1-018: Filtering for is_correct=True returns exactly one choice."""
        make_choices(self.question)
        correct_choices = list(self.question.choices.filter(is_correct=True))
        self.assertEqual(len(correct_choices), 1)


class GameSessionModelTests(TestCase):
    """TC-S1-004: GameSession creation and score default."""

    def setUp(self):
        self.quiz = make_quiz()

    def test_game_session_creation(self):
        """GameSession is saved with player name and default score of 0."""
        session = GameSession.objects.create(quiz=self.quiz, player_name="Jordan")
        self.assertEqual(GameSession.objects.count(), 1)
        self.assertEqual(session.player_name, "Jordan")
        self.assertEqual(session.score, 0)

    def test_game_session_str(self):
        """TC-S1-006 (partial): GameSession.__str__ includes player name and quiz title."""
        session = GameSession.objects.create(quiz=self.quiz, player_name="Jordan")
        self.assertIn("Jordan",            str(session))
        self.assertIn(self.quiz.title, str(session))

    def test_game_session_score_update(self):
        """TC-S1-012: Score can be updated and saved on a GameSession."""
        session = GameSession.objects.create(quiz=self.quiz, player_name="Jordan")
        session.score = 42
        session.save()
        refreshed = GameSession.objects.get(pk=session.pk)
        self.assertEqual(refreshed.score, 42)


class UserAnswerModelTests(TestCase):
    """TC-S1-005: UserAnswer FK relationships."""

    def setUp(self):
        self.quiz     = make_quiz()
        self.question = make_question(self.quiz)
        self.correct, self.wrong = make_choices(self.question)
        self.session  = GameSession.objects.create(
            quiz=self.quiz, player_name="Jordan"
        )

    def test_user_answer_creation_correct(self):
        """UserAnswer can be created linking session, question, and correct choice."""
        ua = UserAnswer.objects.create(
            game_session=self.session,
            question=self.question,
            selected_choice=self.correct,
        )
        self.assertEqual(UserAnswer.objects.count(), 1)
        self.assertTrue(ua.selected_choice.is_correct)

    def test_user_answer_creation_wrong(self):
        """UserAnswer can be created with an incorrect choice."""
        ua = UserAnswer.objects.create(
            game_session=self.session,
            question=self.question,
            selected_choice=self.wrong,
        )
        self.assertFalse(ua.selected_choice.is_correct)

    def test_user_answer_str(self):
        """TC-S1-006 (partial): UserAnswer.__str__ contains player name, question text, and choice."""
        ua = UserAnswer.objects.create(
            game_session=self.session,
            question=self.question,
            selected_choice=self.correct,
        )
        s = str(ua)
        self.assertIn(self.session.player_name, s)
        self.assertIn(self.question.text,       s)
        self.assertIn(self.correct.text,        s)


# ===========================================================================
# UNIT TESTS — scoreCalc.calculate_score
# ===========================================================================

class ScoreCalculatorTests(TestCase):
    """TC-S1-007 through TC-S1-011: calculate_score logic."""

    def test_all_correct(self):
        """TC-S1-007: All correct answers — score equals correct count."""
        name, score = calculate_score("Jordan", correct=5, wrong=0)
        self.assertEqual(score, 5)

    def test_all_wrong(self):
        """TC-S1-008: All wrong answers — score is negative (correct - wrong = 0 - 5 = -5)."""
        name, score = calculate_score("Jordan", correct=0, wrong=5)
        self.assertEqual(score, -5)

    def test_mixed_answers(self):
        """TC-S1-009: Mixed — score = correct - wrong."""
        name, score = calculate_score("Jordan", correct=7, wrong=3)
        self.assertEqual(score, 4)   # 7 - 3 = 4

    def test_zero_questions(self):
        """TC-S1-010: Zero questions answered — score is 0 (no divide-by-zero)."""
        name, score = calculate_score("Jordan", correct=0, wrong=0)
        self.assertEqual(score, 0)

    def test_returns_player_name_unchanged(self):
        """TC-S1-011: calculate_score returns the exact name passed in."""
        name, _ = calculate_score("TestPlayer", correct=3, wrong=1)
        self.assertEqual(name, "TestPlayer")

    def test_equal_correct_and_wrong(self):
        """Equal correct and wrong answers — score equals 0 (correct - wrong = 3 - 3 = 0)."""
        _, score = calculate_score("Jordan", correct=3, wrong=3)
        self.assertEqual(score, 0)

    def test_single_correct(self):
        """Single correct answer — score is 1."""
        _, score = calculate_score("Jordan", correct=1, wrong=0)
        self.assertEqual(score, 1)

    def test_single_wrong(self):
        """Single wrong answer — score is -1 (correct - wrong = 0 - 1 = -1)."""
        _, score = calculate_score("Jordan", correct=0, wrong=1)
        self.assertEqual(score, -1)


# ===========================================================================
# INTEGRATION TESTS — Full quiz flow and cross-model interactions
# ===========================================================================

class FullQuizFlowIntegrationTests(TestCase):
    """TC-S1-013 & TC-S1-014: End-to-end quiz play recorded in the database."""

    def setUp(self):
        """Build a quiz with one question and two choices."""
        self.quiz     = make_quiz(title="Integration Quiz")
        self.question = make_question(self.quiz, text="What is the capital of France?")
        self.correct, self.wrong = make_choices(
            self.question, correct_text="Paris", wrong_text="London"
        )

    def test_correct_answer_recorded(self):
        """TC-S1-013: Selecting the correct choice is persisted in UserAnswer."""
        session = GameSession.objects.create(
            quiz=self.quiz, player_name="Jordan"
        )
        UserAnswer.objects.create(
            game_session=session,
            question=self.question,
            selected_choice=self.correct,
        )
        ua = UserAnswer.objects.get(game_session=session)
        self.assertTrue(ua.selected_choice.is_correct)

    def test_wrong_answer_recorded(self):
        """TC-S1-014: Selecting the wrong choice is persisted in UserAnswer."""
        session = GameSession.objects.create(
            quiz=self.quiz, player_name="Jordan"
        )
        UserAnswer.objects.create(
            game_session=session,
            question=self.question,
            selected_choice=self.wrong,
        )
        ua = UserAnswer.objects.get(game_session=session)
        self.assertFalse(ua.selected_choice.is_correct)

    def test_score_saved_after_calculate(self):
        """TC-S1-012 (integration): Score from calculate_score is saved on GameSession."""
        session = GameSession.objects.create(
            quiz=self.quiz, player_name="Jordan"
        )
        # Simulate 3 correct, 1 wrong (correct - wrong = 3 - 1 = 2)
        _, score = calculate_score("Jordan", correct=3, wrong=1)
        session.score = score
        session.save()

        refreshed = GameSession.objects.get(pk=session.pk)
        self.assertEqual(refreshed.score, 2)  # 3 - 1 = 2

    def test_multiple_user_answers_in_one_session(self):
        """A GameSession can hold multiple UserAnswers (one per question)."""
        q2 = make_question(self.quiz, text="What is 2 + 2?")
        c2_correct = Choice.objects.create(question=q2, text="4", is_correct=True)
        Choice.objects.create(question=q2, text="5", is_correct=False)

        session = GameSession.objects.create(
            quiz=self.quiz, player_name="Jordan"
        )
        UserAnswer.objects.create(
            game_session=session, question=self.question,
            selected_choice=self.correct
        )
        UserAnswer.objects.create(
            game_session=session, question=q2,
            selected_choice=c2_correct
        )
        self.assertEqual(session.user_answers.count(), 2)


class LeaderboardIntegrationTests(TestCase):
    """TC-S1-015: Leaderboard — GameSessions ordered by score descending."""

    def setUp(self):
        self.quiz = make_quiz(title="Leaderboard Quiz")

    def test_leaderboard_ordered_by_score_descending(self):
        """Sessions for the same quiz ordered by -score match expected ranking."""
        GameSession.objects.create(quiz=self.quiz, player_name="Alice",   score=30)
        GameSession.objects.create(quiz=self.quiz, player_name="Bob",     score=10)
        GameSession.objects.create(quiz=self.quiz, player_name="Charlie", score=50)

        leaderboard = GameSession.objects.filter(
            quiz=self.quiz
        ).order_by("-score")

        names = [s.player_name for s in leaderboard]
        self.assertEqual(names, ["Charlie", "Alice", "Bob"])

    def test_leaderboard_with_tied_scores(self):
        """Players with the same score both appear in leaderboard."""
        GameSession.objects.create(quiz=self.quiz, player_name="Alice", score=20)
        GameSession.objects.create(quiz=self.quiz, player_name="Bob",   score=20)

        leaderboard = GameSession.objects.filter(quiz=self.quiz).order_by("-score")
        self.assertEqual(leaderboard.count(), 2)
        # Both have score 20 — order between them is unspecified but both present
        scores = [s.score for s in leaderboard]
        self.assertEqual(scores, [20, 20])

    def test_leaderboard_single_player(self):
        """A leaderboard with one player returns that player at the top."""
        GameSession.objects.create(quiz=self.quiz, player_name="Jordan", score=15)
        leaderboard = GameSession.objects.filter(quiz=self.quiz).order_by("-score")
        self.assertEqual(leaderboard.count(), 1)
        self.assertEqual(leaderboard.first().player_name, "Jordan")


class CascadeDeleteIntegrationTests(TestCase):
    """TC-S1-016: Questions/choices cascade; session history survives quiz deletion."""

    def test_delete_quiz_removes_questions(self):
        """TC-S1-016: Deleting a Quiz removes all its Questions."""
        quiz = make_quiz()
        make_question(quiz, text="Q1")
        make_question(quiz, text="Q2")
        self.assertEqual(Question.objects.count(), 2)

        quiz.delete()
        self.assertEqual(Question.objects.count(), 0)

    def test_delete_quiz_removes_choices(self):
        """Deleting a Quiz cascades through Questions to remove all Choices."""
        quiz     = make_quiz()
        question = make_question(quiz)
        make_choices(question)
        self.assertEqual(Choice.objects.count(), 2)

        quiz.delete()
        self.assertEqual(Choice.objects.count(), 0)

    def test_delete_quiz_preserves_game_sessions_without_quiz(self):
        """Deleting a Quiz retains session history through the nullable quiz FK."""
        quiz = make_quiz()
        session = GameSession.objects.create(quiz=quiz, player_name="Jordan", score=3)
        self.assertEqual(GameSession.objects.count(), 1)

        quiz.delete()
        self.assertEqual(GameSession.objects.count(), 1)
        session.refresh_from_db()
        self.assertIsNone(session.quiz_id)
        self.assertEqual(session.player_name, 'Jordan')
        self.assertEqual(session.score, 3)

    def test_delete_question_removes_choices(self):
        """Deleting a Question removes its Choices but NOT the Quiz."""
        quiz     = make_quiz()
        question = make_question(quiz)
        make_choices(question)

        question.delete()
        self.assertEqual(Choice.objects.count(), 0)
        self.assertEqual(Quiz.objects.count(), 1)  # quiz still exists


class EmptyQuizIntegrationTests(TestCase):
    """TC-S1-017: Quiz with no questions returns an empty queryset."""

    def test_quiz_with_no_questions(self):
        """TC-S1-017: A newly created quiz has zero questions."""
        quiz = make_quiz(title="Empty Quiz")
        self.assertEqual(quiz.questions.count(), 0)

    def test_question_with_no_choices(self):
        """A question with no choices has an empty choices queryset."""
        quiz     = make_quiz()
        question = make_question(quiz)
        self.assertEqual(question.choices.count(), 0)

    def test_no_correct_choice_filter_returns_none(self):
        """Filtering is_correct=True on a question with no choices returns None."""
        quiz     = make_quiz()
        question = make_question(quiz)
        self.assertIsNone(question.choices.filter(is_correct=True).first())


# ===========================================================================
# AUTOMATED TESTS — play_quiz management command
#
# Strategy:
#   - call_command("play_quiz", stdout=out) captures all self.stdout.write() output
#   - patch("builtins.input", side_effect=[...]) simulates the user typing
#     responses in the exact order the command calls input()
#
# input() call order in play_quiz:
#   1. "\nEnter your name: "          → player name
#   2. "\nSelect a quiz by number: "  → quiz index (repeats if invalid)
#   3. "Your answer (A/B/...): "      → once per question (repeats if invalid letter… no, it doesn't loop — invalid counts as wrong)
# ===========================================================================

class PlayQuizCommandTests(TestCase):
    """TC-S1-019 through TC-S1-027: automated tests for the play_quiz CLI command."""

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _run(self, inputs):
        """
        Run the play_quiz command with a list of simulated user inputs.
        Returns the captured stdout string.
        """
        out = StringIO()
        with patch("builtins.input", side_effect=inputs):
            call_command("play_quiz", stdout=out)
        return out.getvalue()

    def _make_full_quiz(self, title="Test Quiz"):
        """Create a Quiz with one question and two choices (A=correct, B=wrong)."""
        quiz     = Quiz.objects.create(title=title, description="A test quiz")
        question = make_playable_question(quiz, text="What is 2 + 2?")
        correct, wrong = make_choices(question, correct_text='4', wrong_text='5')
        return quiz, question, correct, wrong

    # ------------------------------------------------------------------
    # TC-S1-019: No quizzes in DB
    # ------------------------------------------------------------------

    def test_no_quizzes_shows_message_and_exits(self):
        """TC-S1-019: When the DB has no quizzes, the command prints a setup message and exits without prompting."""
        out = StringIO()
        # No input() calls should happen — if they do, side_effect=[] will raise StopIteration
        with patch("builtins.input", side_effect=[]) as mock_input:
            call_command("play_quiz", stdout=out)
            mock_input.assert_not_called()

        output = out.getvalue()
        self.assertIn("No quizzes exist yet", output)

    # ------------------------------------------------------------------
    # TC-S1-020: Quiz exists but has no questions
    # ------------------------------------------------------------------

    def test_quiz_with_no_questions_exits_early(self):
        """TC-S1-020: Playing a quiz with no questions shows a warning and returns without creating a GameSession."""
        Quiz.objects.create(title="Empty Quiz", description="No questions here")
        # inputs: name, quiz selection
        output = self._run(["Jordan", "1"])
        self.assertIn("doesn't have any questions yet", output)
        self.assertEqual(GameSession.objects.count(), 0)

    # ------------------------------------------------------------------
    # TC-S1-021: Correct answer
    # ------------------------------------------------------------------

    def test_correct_answer_outputs_correct_feedback(self):
        """TC-S1-021: Selecting the correct choice prints "Correct!" and shows a positive final score."""
        self._make_full_quiz()
        # inputs: name, quiz selection, answer "A" (correct)
        output = self._run(["Jordan", "1", "A"])
        self.assertIn("Correct!", output)
        self.assertIn("Final score: 1", output)

    # ------------------------------------------------------------------
    # TC-S1-022: Wrong answer
    # ------------------------------------------------------------------

    def test_wrong_answer_outputs_incorrect_feedback_with_correct_text(self):
        """TC-S1-022: Selecting the wrong choice prints "Incorrect." and shows the correct answer's text."""
        self._make_full_quiz()
        # inputs: name, quiz selection, answer "B" (wrong)
        output = self._run(["Jordan", "1", "B"])
        self.assertIn("Incorrect.", output)
        # The correct answer text "4" should appear in the feedback
        self.assertIn("4", output)
        self.assertIn("Final score: 0", output)

    # ------------------------------------------------------------------
    # TC-S1-023: Invalid answer letter
    # ------------------------------------------------------------------

    def test_invalid_answer_letter_counts_as_wrong(self):
        """TC-S1-023: Entering a letter not in the choice list counts as wrong and saves a UserAnswer."""
        self._make_full_quiz()
        # inputs: name, quiz selection, answer "Z" (not a valid choice)
        output = self._run(["Jordan", "1", "Z"])
        self.assertIn("Didn't recognize that choice", output)
        self.assertIn("Final score: 0", output)
        # A UserAnswer should still be saved (defaulting to choices[0])
        self.assertEqual(UserAnswer.objects.count(), 1)

    # ------------------------------------------------------------------
    # TC-S1-024: Invalid quiz selection loops until valid
    # ------------------------------------------------------------------

    def test_invalid_quiz_selection_retries_until_valid(self):
        """TC-S1-024: Entering a bad quiz number prints an error and re-prompts; valid entry proceeds."""
        self._make_full_quiz(title="My Quiz")
        # inputs: name, bad quiz number "99", bad "abc", then valid "1", then answer "A"
        output = self._run(["Jordan", "99", "abc", "1", "A"])
        self.assertIn("not a valid choice", output)
        self.assertIn("Correct!", output)

    # ------------------------------------------------------------------
    # TC-S1-025: Empty name defaults to "Guest"
    # ------------------------------------------------------------------

    def test_empty_name_defaults_to_guest(self):
        """TC-S1-025: Pressing Enter with no name sets player_name to "Guest"."""
        self._make_full_quiz()
        # inputs: empty name, quiz selection, answer "A"
        output = self._run(["", "1", "A"])
        self.assertIn("Player: Guest", output)
        session = GameSession.objects.first()
        self.assertEqual(session.player_name, "Guest")

    # ------------------------------------------------------------------
    # TC-S1-026: Multi-question quiz — all UserAnswers saved, final score correct
    # ------------------------------------------------------------------

    def test_multi_question_quiz_all_answers_saved(self):
        """TC-S1-026: A quiz with 3 questions saves 3 UserAnswers and computes the correct final score."""
        quiz = Quiz.objects.create(title="Multi Quiz", description="Three questions")

        # Q1 — player answers correctly (A)
        q1 = make_playable_question(quiz, text="Q1")
        make_choices(q1, correct_text='Right', wrong_text='Wrong')

        # Q2 — player answers correctly (A)
        q2 = make_playable_question(quiz, text="Q2")
        make_choices(q2, correct_text='Right', wrong_text='Wrong')

        # Q3 — player answers wrong (B)
        q3 = make_playable_question(quiz, text="Q3")
        make_choices(q3, correct_text='Right', wrong_text='Wrong')

        # inputs: name, quiz "1", then A, A, B for the three questions
        output = self._run(["Jordan", "1", "A", "A", "B"])

        self.assertEqual(UserAnswer.objects.count(), 3)
        # 2 correct, 1 wrong → one point per correct answer, 0 for wrong = 2 (Sprint 3 rule; was 2 - 1 = 1)
        self.assertIn("Correct answers: 2 / 3", output)
        self.assertIn("Final score: 2", output)

    # ------------------------------------------------------------------
    # TC-S1-027: GameSession score persisted in DB after play
    # ------------------------------------------------------------------

    def test_game_session_score_persisted_after_play(self):
        """TC-S1-027: After play_quiz completes, the GameSession in the DB has the correct non-zero score."""
        self._make_full_quiz()
        # inputs: name, quiz "1", answer "A" (correct → score should be 1)
        self._run(["Jordan", "1", "A"])

        session = GameSession.objects.get(player_name="Jordan")
        self.assertEqual(session.score, 1)


# ===========================================================================
# SRS REQUIREMENTS TESTS — Software Requirement Specification Coverage
# ===========================================================================

class SRSRequirementsTests(TestCase):
    """
    Test cases directly verifying the implemented requirements from the
    Software Requirement Specification (SRS).
    """

    # -----------------------------------------------------------------------
    # SRS Section (1): Quiz Creation
    # -----------------------------------------------------------------------

    def test_srs_quiz_creation_title_is_mandatory(self):
        """SRS (1) [essential]: Every quiz shall have a title."""
        # Quiz with empty title should fail validation
        quiz_empty = Quiz(title="", description="A quiz without a title")
        with self.assertRaises(ValidationError):
            quiz_empty.full_clean()

        # Quiz with valid title should pass validation
        quiz_valid = Quiz(title="Valid Quiz", description="A valid quiz")
        quiz_valid.full_clean()
        quiz_valid.save()
        self.assertEqual(Quiz.objects.filter(title="Valid Quiz").count(), 1)

    def test_srs_quiz_creation_title_max_length_enforced(self):
        """SRS (1) [essential]: Every quiz shall have a title (up to max length)."""
        long_title = "A" * 256
        quiz = Quiz(title=long_title, description="Title too long")
        with self.assertRaises(ValidationError):
            quiz.full_clean()

    def test_srs_quiz_creation_multiple_choice_at_least_two_options_one_correct(self):
        """SRS (1) [essential]: Multiple choice questions with at least two answer options and exactly one correct answer."""
        quiz = make_quiz(title="Astronomy Quiz")
        question = make_question(quiz, text="What is the closest planet to the Sun?")

        Choice.objects.create(question=question, text="Mercury", is_correct=True)
        Choice.objects.create(question=question, text="Venus", is_correct=False)
        Choice.objects.create(question=question, text="Earth", is_correct=False)
        Choice.objects.create(question=question, text="Mars", is_correct=False)

        choices = question.choices.all()
        # Verify at least two answer options
        self.assertGreaterEqual(choices.count(), 2)
        # Verify exactly one correct answer
        self.assertEqual(choices.filter(is_correct=True).count(), 1)
        # Verify remaining choices are incorrect
        self.assertEqual(choices.filter(is_correct=False).count(), choices.count() - 1)

    # -----------------------------------------------------------------------
    # SRS Section (2): Quiz Publishing
    # -----------------------------------------------------------------------

    def test_srs_quiz_publishing_appears_in_playable_quizzes_list(self):
        """SRS (2) [essential]: Published quizzes appear in the list of playable quizzes."""
        q1 = make_quiz(title="Math Trivia")
        q1_q = make_playable_question(q1, text="2 * 3 = ?")
        make_choices(q1_q, correct_text="6", wrong_text="5")

        q2 = make_quiz(title="History Trivia")
        q2_q = make_playable_question(q2, text="Year of Moon Landing?")
        make_choices(q2_q, correct_text="1969", wrong_text="1975")

        out = StringIO()
        with patch("builtins.input", side_effect=["Tester", "1", "A"]):
            call_command("play_quiz", stdout=out)

        output = out.getvalue()
        self.assertIn("Available quizzes:", output)
        self.assertIn("Math Trivia (1 questions)", output)
        self.assertIn("History Trivia (1 questions)", output)

    # -----------------------------------------------------------------------
    # SRS Section (3): Gameplay
    # -----------------------------------------------------------------------

    def test_srs_gameplay_guest_can_play_without_account(self):
        """SRS (3) [essential]: A guest shall be able to play a quiz without creating an account."""
        quiz = make_quiz(title="Guest Quiz")
        q = make_playable_question(quiz, text="Is water liquid at room temp?")
        make_choices(q, correct_text="Yes", wrong_text="No")

        out = StringIO()
        # Guest enters empty name -> defaults to "Guest", completes quiz without credentials
        with patch("builtins.input", side_effect=["", "1", "A"]):
            call_command("play_quiz", stdout=out)

        output = out.getvalue()
        self.assertIn("Player: Guest", output)
        self.assertIn("Quiz complete!", output)
        session = GameSession.objects.get(quiz=quiz)
        self.assertEqual(session.player_name, "Guest")
        self.assertEqual(session.score, 1)

    def test_srs_gameplay_accept_player_submitted_answer(self):
        """SRS (3) [essential]: The system shall accept the player's submitted answer for the current question."""
        quiz = make_quiz(title="Accept Answer Quiz")
        q = make_playable_question(quiz, text="What is 10 / 2?")
        correct, wrong = make_choices(q, correct_text="5", wrong_text="4")

        out = StringIO()
        with patch("builtins.input", side_effect=["Alice", "1", "A"]):
            call_command("play_quiz", stdout=out)

        ua = UserAnswer.objects.filter(question=q).first()
        self.assertIsNotNone(ua)
        self.assertEqual(ua.selected_choice, correct)
        self.assertTrue(ua.selected_choice.is_correct)

    def test_srs_gameplay_reveal_correct_answer_immediately_after_submit(self):
        """SRS (3) [essential]: Reveal the correct answer immediately after player submits an answer."""
        quiz = make_quiz(title="Immediate Reveal Quiz")
        q = make_playable_question(quiz, text="Capital of Italy?")
        make_choices(q, correct_text="Rome", wrong_text="Milan")

        # Wrong answer should immediately reveal correct answer text
        out_wrong = StringIO()
        with patch("builtins.input", side_effect=["Bob", "1", "B"]):
            call_command("play_quiz", stdout=out_wrong)
        self.assertIn("Incorrect. The correct answer was Rome.", out_wrong.getvalue())

        # Correct answer should immediately show confirmation
        out_correct = StringIO()
        with patch("builtins.input", side_effect=["Bob", "1", "A"]):
            call_command("play_quiz", stdout=out_correct)
        self.assertIn("Correct!", out_correct.getvalue())

    def test_srs_gameplay_calculate_and_display_final_score(self):
        """SRS (3) [essential]: Calculate and display player's final score at the end of the quiz."""
        quiz = make_quiz(title="Score Display Quiz")
        q1 = make_playable_question(quiz, text="Q1")
        make_choices(q1, correct_text="Correct1", wrong_text="Wrong1")
        q2 = make_playable_question(quiz, text="Q2")
        make_choices(q2, correct_text="Correct2", wrong_text="Wrong2")

        out = StringIO()
        # Answer Q1 correct, Q2 wrong
        with patch("builtins.input", side_effect=["Charlie", "1", "A", "B"]):
            call_command("play_quiz", stdout=out)

        output = out.getvalue()
        self.assertIn("Quiz complete!", output)
        self.assertIn("Correct answers: 1 / 2", output)
        self.assertIn("Final score: 1", output)  # 1 correct, wrong scores 0 (Sprint 3 rule; was 1 - 1 = 0)

    # -----------------------------------------------------------------------
    # SRS Section (4): System Qualities
    # -----------------------------------------------------------------------

    def test_srs_system_qualities_question_transition_under_one_second(self):
        """SRS (4) [essential]: The system shall load the next question within 1 second of previous answer submission."""
        quiz = make_quiz(title="Rapid Transition Quiz")
        for i in range(5):
            q = make_playable_question(quiz, text=f"Question {i+1}")
            make_choices(q, correct_text=f"A{i+1}", wrong_text=f"B{i+1}")

        inputs = ["FastPlayer", "1"] + ["A"] * 5
        start_time = time.perf_counter()
        out = StringIO()
        with patch("builtins.input", side_effect=inputs):
            call_command("play_quiz", stdout=out)
        duration = time.perf_counter() - start_time

        # All 5 question transitions combined must execute in under 1 second
        self.assertLess(duration, 1.0, f"Playthrough took {duration:.2f}s, expected < 1.0s")
        self.assertEqual(QuizResponse.objects.filter(attempt__quiz=quiz).count(), 5)

    def test_srs_system_qualities_handle_50_concurrent_players(self):
        """SRS (4) [essential]: The system shall be able to handle 50 users playing at a time without lag."""
        quiz = make_quiz(title="Concurrency Quiz")
        q1 = make_question(quiz, text="Concurrency Q1")
        c1, _ = make_choices(q1)
        q2 = make_question(quiz, text="Concurrency Q2")
        c2, _ = make_choices(q2)

        start_time = time.perf_counter()
        for i in range(50):
            session = GameSession.objects.create(quiz=quiz, player_name=f"Player_{i}")
            UserAnswer.objects.create(game_session=session, question=q1, selected_choice=c1)
            UserAnswer.objects.create(game_session=session, question=q2, selected_choice=c2)
            _, score = calculate_score(session.player_name, correct=2, wrong=0)
            session.score = score
            session.save()

        duration = time.perf_counter() - start_time
        self.assertEqual(GameSession.objects.filter(quiz=quiz).count(), 50)
        self.assertEqual(UserAnswer.objects.filter(game_session__quiz=quiz).count(), 100)
        self.assertLess(duration, 2.0, f"50 user sessions took {duration:.2f}s, expected < 2.0s")

