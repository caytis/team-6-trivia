from io import StringIO
from unittest.mock import patch

from django.core.management import call_command
from django.test import TestCase
from rest_framework.test import APIClient

from .models import (
    Category,
    Choice,
    MultipleChoiceQuestion,
    Quiz,
    QuizAttempt,
    QuizResponse,
    TrueFalseQuestion,
    UserAnswer,
    GameSession,
)


class AnonymousQuizAttemptTests(TestCase):
    def setUp(self):
        category = Category.objects.create(name="Science", description="Science questions")
        self.quiz = Quiz.objects.create(category=category, title="Test quiz")
        self.mc = MultipleChoiceQuestion.objects.create(
            quiz=self.quiz,
            text="Which is a planet?",
            question_type="MULTIPLE_CHOICE",
            difficulty="EASY",
            points=3,
        )
        self.wrong = Choice.objects.create(question=self.mc, text="The Moon")
        self.correct = Choice.objects.create(question=self.mc, text="Mars", is_correct=True)
        self.mc.correct_option = self.correct
        self.mc.save(update_fields=["correct_option"])
        self.tf = TrueFalseQuestion.objects.create(
            quiz=self.quiz,
            text="Water is H2O.",
            question_type="TRUE_FALSE",
            difficulty="EASY",
            correct_answer=True,
        )
        self.client = APIClient()

    def test_guest_attempt_and_answer_are_persisted_and_graded(self):
        """TC-S2-ATT-001: guest attempt and answer persist with server-side grading."""
        start = self.client.post(
            "/api/quiz-attempts/", {"quiz": self.quiz.pk, "player_name": "Guest"}, format="json"
        )
        self.assertEqual(start.status_code, 201, start.data)
        attempt = QuizAttempt.objects.get(pk=start.data["id"])
        self.assertEqual(attempt.player_name, "Guest")
        self.assertIsNone(attempt.completed_at)

        response = self.client.post(
            "/api/quiz-responses/",
            {"attempt": attempt.pk, "question": self.mc.pk, "answer_text": str(self.correct.pk)},
            format="json",
        )
        self.assertEqual(response.status_code, 201, response.data)
        saved = QuizResponse.objects.get(attempt=attempt, question=self.mc)
        self.assertTrue(saved.is_correct)
        self.assertEqual(saved.points_awarded, 3)
        self.assertEqual(saved.selected_choice, self.correct)

    def test_response_rejects_question_from_another_quiz(self):
        """TC-S2-ATT-002: an attempt cannot record an answer from another quiz."""
        start = self.client.post("/api/quiz-attempts/", {"quiz": self.quiz.pk}, format="json")
        attempt = QuizAttempt.objects.get(pk=start.data["id"])
        other_category = Category.objects.create(name="History", description="History")
        other_quiz = Quiz.objects.create(category=other_category, title="Other quiz")
        other_question = TrueFalseQuestion.objects.create(
            quiz=other_quiz,
            text="A statement",
            question_type="TRUE_FALSE",
            difficulty="EASY",
            correct_answer=True,
        )
        response = self.client.post(
            "/api/quiz-responses/",
            {"attempt": attempt.pk, "question": other_question.pk, "answer_text": "true"},
            format="json",
        )
        self.assertEqual(response.status_code, 409)
        self.assertFalse(QuizResponse.objects.filter(attempt=attempt).exists())

    def test_terminal_gameplay_persists_legacy_and_current_records(self):
        """TC-S2-ATT-004: CLI records a completed attempt and compatibility session answers."""
        cli_quiz = Quiz.objects.create(category=self.quiz.category, title="CLI quiz")
        question = MultipleChoiceQuestion.objects.create(
            quiz=cli_quiz,
            text="Pick the correct answer",
            question_type="MULTIPLE_CHOICE",
            difficulty="EASY",
            points=1,
        )
        Choice.objects.create(question=question, text="Wrong")
        correct = Choice.objects.create(question=question, text="Right", is_correct=True)
        question.correct_option = correct
        question.save(update_fields=["correct_option"])
        output = StringIO()
        with patch("builtins.input", side_effect=["Guest", "2", "B"]):
            call_command("play_quiz", stdout=output)
        attempt = QuizAttempt.objects.get(quiz=cli_quiz)
        self.assertTrue(attempt.is_complete)
        self.assertEqual(attempt.score, 1)
        self.assertEqual(attempt.responses.count(), 1)
        self.assertTrue(attempt.responses.get().is_correct)
        self.assertEqual(UserAnswer.objects.count(), 1)
        session = GameSession.objects.get(quiz=cli_quiz)
        self.assertEqual(session.score, 1)
        self.assertIn("Quiz complete!", output.getvalue())

    def test_choice_api_does_not_expose_correctness_flag(self):
        """TC-S2-ATT-005: public choice listing does not expose the correct-answer flag."""
        response = self.client.get("/api/choices/")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data)
        self.assertNotIn("is_correct", response.data[0])

    def test_one_response_per_question_per_attempt(self):
        """TC-S2-ATT-003: identical retries reuse the one durable response."""
        start = self.client.post("/api/quiz-attempts/", {"quiz": self.quiz.pk}, format="json")
        attempt = QuizAttempt.objects.get(pk=start.data["id"])
        payload = {"attempt": attempt.pk, "question": self.mc.pk, "answer_text": str(self.correct.pk)}
        first = self.client.post("/api/quiz-responses/", payload, format="json")
        second = self.client.post("/api/quiz-responses/", payload, format="json")
        self.assertEqual(first.status_code, 201, first.data)
        self.assertEqual(second.status_code, 200)
        self.assertEqual(QuizResponse.objects.filter(attempt=attempt).count(), 1)
        attempt.refresh_from_db()
        self.assertEqual(attempt.current_position, 1)
