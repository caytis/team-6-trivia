"""Acceptance tests for session-bound anonymous attempt state (TRIVIA Sprint 2)."""
from datetime import timedelta

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from .models import (
    Category, Choice, FillInTheBlankQuestion, MultipleChoiceQuestion,
    Quiz, QuizAttempt, QuizResponse, TrueFalseQuestion,
)


class AnonymousAttemptStateTests(TestCase):
    def setUp(self):
        category = Category.objects.create(name="State tests", description="")
        self.quiz = Quiz.objects.create(category=category, title="State quiz")
        self.mc = MultipleChoiceQuestion.objects.create(
            quiz=self.quiz, text="Pick the planet", points=2,
            question_type="MULTIPLE_CHOICE", difficulty="EASY",
        )
        self.wrong = Choice.objects.create(question=self.mc, text="Moon")
        self.right = Choice.objects.create(question=self.mc, text="Mars", is_correct=True)
        self.mc.correct_option = self.right
        self.mc.save(update_fields=["correct_option"])
        self.tf = TrueFalseQuestion.objects.create(
            quiz=self.quiz, text="Water is H2O", points=1,
            question_type="TRUE_FALSE", difficulty="EASY", correct_answer=True,
        )
        self.blank = FillInTheBlankQuestion.objects.create(
            quiz=self.quiz, text="The sky is ___", points=3,
            question_type="FILL_IN_THE_BLANK", difficulty="EASY", accepted_answers="blue\nazure",
        )
        self.client = APIClient()

    def start(self, client=None):
        client = client or self.client
        response = client.post("/api/quiz-attempts/", {"quiz": self.quiz.pk}, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        return response.data["id"]

    def answer(self, attempt, question, value, client=None, **extra):
        client = client or self.client
        return client.post("/api/quiz-responses/", {
            "attempt": attempt, "question": question.pk, "answer_text": str(value), **extra,
        }, format="json")

    def test_two_guest_sessions_cannot_read_or_mutate_each_other(self):
        """TC-S2-ATT-006: session ownership, not the public numeric ID, authorizes access."""
        guest_a, guest_b = APIClient(), APIClient()
        attempt_a = self.start(guest_a)
        attempt_b = self.start(guest_b)
        self.assertNotEqual(attempt_a, attempt_b)
        self.assertEqual(guest_b.get(f"/api/quiz-attempts/{attempt_a}/").status_code, 404)
        denied = self.answer(attempt_a, self.mc, self.right.pk, client=guest_b)
        self.assertEqual(denied.status_code, 400)
        self.assertFalse(QuizResponse.objects.filter(attempt_id=attempt_a).exists())
        self.assertEqual(guest_a.get(f"/api/quiz-attempts/{attempt_b}/result/").status_code, 404)

    def test_question_order_and_position_enforced(self):
        """TC-S2-ATT-007: forged/out-of-order question IDs are rejected."""
        attempt_id = self.start()
        response = self.answer(attempt_id, self.tf, "true")
        self.assertEqual(response.status_code, 409)
        attempt = QuizAttempt.objects.get(pk=attempt_id)
        self.assertEqual(attempt.current_position, 0)
        self.assertEqual(attempt.responses.count(), 0)

    def test_idempotent_retry_does_not_duplicate_or_rescore(self):
        """TC-S2-ATT-008: identical network retries return the saved response."""
        attempt_id = self.start()
        payload = {"attempt": attempt_id, "question": self.mc.pk, "answer_text": str(self.right.pk), "points_awarded": 999, "is_correct": False}
        first = self.client.post("/api/quiz-responses/", payload, format="json")
        retry = self.client.post("/api/quiz-responses/", payload, format="json")
        self.assertEqual(first.status_code, 201, first.data)
        self.assertEqual(retry.status_code, 200, retry.data)
        self.assertTrue(retry.data["is_correct"])
        self.assertEqual(retry.data["points_awarded"], 1)
        attempt = QuizAttempt.objects.get(pk=attempt_id)
        self.assertEqual(attempt.score, 1)
        self.assertEqual(attempt.current_position, 1)
        self.assertEqual(attempt.responses.count(), 1)

    def test_wrong_answer_scores_zero_and_invalid_choice_is_rejected(self):
        """TC-S2-ATT-009: scoring is server-derived; a wrong answer scores 0 (Sprint 3 rule, was -1)."""
        attempt_id = self.start()
        invalid = self.answer(attempt_id, self.mc, 99999)
        self.assertEqual(invalid.status_code, 400)
        self.assertEqual(QuizResponse.objects.filter(attempt_id=attempt_id).count(), 0)
        wrong = self.answer(attempt_id, self.mc, self.wrong.pk)
        self.assertEqual(wrong.status_code, 201, wrong.data)
        attempt = QuizAttempt.objects.get(pk=attempt_id)
        self.assertEqual(attempt.score, 0)
        self.assertFalse(wrong.data["is_correct"])

    def test_free_response_normalization_and_correct_answer_reveal_after_submit(self):
        """TC-S2-ATT-010: free response is case/whitespace-insensitive and stored normalized."""
        attempt_id = self.start()
        self.answer(attempt_id, self.mc, self.right.pk)
        self.answer(attempt_id, self.tf, "true")
        result = self.answer(attempt_id, self.blank, "  BLUE   ")
        self.assertEqual(result.status_code, 201, result.data)
        self.assertTrue(result.data["correct"])
        self.assertEqual(result.data["answer_text"], "blue")
        self.assertEqual(result.data["correct_answer"]["text"], "blue / azure")

    def test_completion_persists_unanswered_rows_and_rejects_late_submissions(self):
        """TC-S2-ATT-011: completion is idempotent and persists an ordered summary."""
        attempt_id = self.start()
        self.answer(attempt_id, self.mc, self.right.pk)
        first = self.client.post(f"/api/quiz-attempts/{attempt_id}/complete/", {}, format="json")
        second = self.client.post(f"/api/quiz-attempts/{attempt_id}/complete/", {}, format="json")
        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)
        attempt = QuizAttempt.objects.get(pk=attempt_id)
        self.assertTrue(attempt.is_complete)
        self.assertEqual(attempt.current_position, 3)
        self.assertEqual(attempt.responses.count(), 3)
        self.assertEqual(attempt.responses.filter(status=QuizResponse.Status.UNANSWERED).count(), 2)
        late = self.answer(attempt_id, self.tf, "true")
        self.assertEqual(late.status_code, 409)
        result = self.client.get(f"/api/quiz-attempts/{attempt_id}/result/")
        self.assertEqual(result.status_code, 200)
        self.assertEqual(len(result.data["responses"]), 3)

    def test_timeout_deadline_is_server_enforced(self):
        """TC-S2-ATT-012: a late answer records a timeout rather than being graded."""
        attempt_id = self.start()
        attempt = QuizAttempt.objects.get(pk=attempt_id)
        attempt.attempt_deadline = timezone.now() - timedelta(seconds=1)
        attempt.save(update_fields=["attempt_deadline"])
        response = self.answer(attempt_id, self.mc, self.right.pk)
        self.assertEqual(response.status_code, 201)
        self.assertTrue(response.data["timed_out"])
        self.assertEqual(response.data["points_awarded"], 0)
        self.assertEqual(response.data["status"], QuizResponse.Status.TIMED_OUT)
        attempt.refresh_from_db()
        self.assertEqual(attempt.score, 0)

    def test_cleared_session_cannot_resume_old_attempt_and_restart_is_separate(self):
        """TC-S2-ATT-014: expired/cleared session loses access without deleting records."""
        guest = APIClient()
        old_attempt_id = self.start(guest)
        self.answer(old_attempt_id, self.mc, self.right.pk, client=guest)
        guest.cookies.clear()
        denied = guest.get(f"/api/quiz-attempts/{old_attempt_id}/result/")
        self.assertEqual(denied.status_code, 404)
        self.assertTrue(QuizAttempt.objects.filter(pk=old_attempt_id).exists())
        new_attempt_id = self.start(guest)
        self.assertNotEqual(old_attempt_id, new_attempt_id)
        self.assertFalse(QuizResponse.objects.filter(attempt_id=new_attempt_id).exists())

    def test_same_question_cannot_be_changed_on_retry(self):
        """TC-S2-ATT-015: a retry with a different answer cannot overwrite saved state."""
        attempt_id = self.start()
        first = self.answer(attempt_id, self.mc, self.right.pk)
        changed = self.answer(attempt_id, self.mc, self.wrong.pk)
        self.assertEqual(first.status_code, 201)
        self.assertEqual(changed.status_code, 409)
        self.assertEqual(QuizResponse.objects.filter(attempt_id=attempt_id).count(), 1)
        attempt = QuizAttempt.objects.get(pk=attempt_id)
        self.assertEqual(attempt.score, 1)
        self.assertEqual(attempt.current_position, 1)

    def test_public_quiz_payload_does_not_disclose_answer_key(self):
        """TC-S2-ATT-013: answer keys remain server-side until a submission is accepted."""
        response = self.client.get(f"/api/quizzes/{self.quiz.pk}/play/")
        self.assertEqual(response.status_code, 200)
        serialized = str(response.data)
        self.assertNotIn("correct_option", serialized)
        self.assertNotIn("correct_answer", serialized)
        self.assertNotIn("accepted_answers", serialized)
        legacy_check = self.client.post(f"/api/questions/{self.mc.pk}/check/", {"answer": self.right.pk}, format="json")
        self.assertEqual(legacy_check.status_code, 400)
