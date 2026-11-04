"""Equivalence-partition tests for guest quiz selection and answer inputs.

Expected results follow the current API/service contract; this file does not
introduce new product validation rules.
"""
from rest_framework.test import APIClient
from django.test import TestCase

from .models import (
    Category, Choice, FillInTheBlankQuestion, MultipleChoiceQuestion,
    Quiz, QuizAttempt, QuizResponse, TrueFalseQuestion,
)


class GuestInputEquivalencePartitionTests(TestCase):
    def setUp(self):
        category = Category.objects.create(name="Equivalence", description="")
        self.quiz = Quiz.objects.create(category=category, title="Equivalence quiz")
        self.mc = MultipleChoiceQuestion.objects.create(
            quiz=self.quiz, text="Pick the planet", points=1,
            question_type="MULTIPLE_CHOICE", difficulty="EASY",
        )
        self.mc_wrong = Choice.objects.create(question=self.mc, text="Moon")
        self.mc_right = Choice.objects.create(question=self.mc, text="Mars", is_correct=True)
        self.mc.correct_option = self.mc_right
        self.mc.save(update_fields=["correct_option"])
        self.tf = TrueFalseQuestion.objects.create(
            quiz=self.quiz, text="Water is H2O", points=1,
            question_type="TRUE_FALSE", difficulty="EASY", correct_answer=True,
        )
        self.blank = FillInTheBlankQuestion.objects.create(
            quiz=self.quiz, text="The sky is ___", points=1,
            question_type="FILL_IN_THE_BLANK", difficulty="EASY",
            accepted_answers="blue\nazure",
        )
        other_quiz = Quiz.objects.create(category=category, title="Other quiz")
        other_question = MultipleChoiceQuestion.objects.create(
            quiz=other_quiz, text="Other question", points=1,
            question_type="MULTIPLE_CHOICE", difficulty="EASY",
        )
        self.foreign_choice = Choice.objects.create(question=other_question, text="Foreign")
        self.client = APIClient()

    def start(self, quiz_id=None):
        return self.client.post(
            "/api/quiz-attempts/", {"quiz": self.quiz.pk if quiz_id is None else quiz_id},
            format="json",
        )

    def answer(self, attempt_id, question, answer):
        return self.client.post("/api/quiz-responses/", {
            "attempt": attempt_id, "question": question.pk, "answer_text": answer,
        }, format="json")

    def advance_to(self, attempt_id, question, answer):
        response = self.answer(attempt_id, question, answer)
        self.assertEqual(response.status_code, 201, response.data)
        return response

    def test_TC_S2_EP_QS_001_existing_quiz_with_questions_is_valid(self):
        """Valid quiz selection class: existing playable quiz ID."""
        response = self.start()
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["quiz"], self.quiz.pk)
        self.assertEqual(response.data["question_order"], [self.mc.pk, self.tf.pk, self.blank.pk])

    def test_TC_S2_EP_QS_002_unknown_quiz_id_is_invalid(self):
        """Invalid quiz selection class: positive ID with no matching quiz."""
        response = self.start(999999)
        self.assertEqual(response.status_code, 400)
        self.assertIn("quiz", response.data)
        self.assertEqual(QuizAttempt.objects.count(), 0)

    def test_TC_S2_EP_QS_003_non_integer_quiz_id_is_invalid(self):
        """Invalid quiz selection class: malformed ID."""
        response = self.start("not-an-id")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(QuizAttempt.objects.count(), 0)

    def test_TC_S2_EP_QS_004_quiz_without_questions_is_not_playable(self):
        """Invalid quiz selection class: existing quiz with no questions."""
        empty = Quiz.objects.create(category=self.quiz.category, title="Empty quiz")
        response = self.start(empty.pk)
        self.assertEqual(response.status_code, 400)
        self.assertIn("quiz", response.data)
        self.assertFalse(QuizAttempt.objects.filter(quiz=empty).exists())

    def test_TC_S2_EP_AS_001_correct_multiple_choice_option(self):
        """Valid answer class: option belonging to current MC question and correct."""
        attempt = self.start()
        response = self.answer(attempt.data["id"], self.mc, str(self.mc_right.pk))
        self.assertEqual(response.status_code, 201, response.data)
        self.assertTrue(response.data["is_correct"])
        self.assertEqual(response.data["points_awarded"], 1)

    def test_TC_S2_EP_AS_002_wrong_multiple_choice_option(self):
        """Valid answer class: option belonging to current MC question but incorrect."""
        attempt = self.start()
        response = self.answer(attempt.data["id"], self.mc, str(self.mc_wrong.pk))
        self.assertEqual(response.status_code, 201, response.data)
        self.assertFalse(response.data["is_correct"])
        self.assertEqual(response.data["points_awarded"], -1)

    def test_TC_S2_EP_AS_003_nonexistent_multiple_choice_option(self):
        """Invalid answer class: option ID does not exist."""
        attempt = self.start()
        response = self.answer(attempt.data["id"], self.mc, "999999")
        self.assertEqual(response.status_code, 400)
        self.assertFalse(QuizResponse.objects.filter(attempt_id=attempt.data["id"]).exists())

    def test_TC_S2_EP_AS_004_option_from_another_question(self):
        """Invalid answer class: option exists but belongs to a different question."""
        attempt = self.start()
        response = self.answer(attempt.data["id"], self.mc, str(self.foreign_choice.pk))
        self.assertEqual(response.status_code, 400)
        self.assertFalse(QuizResponse.objects.filter(attempt_id=attempt.data["id"]).exists())

    def test_TC_S2_EP_AS_005_true_false_true_value(self):
        """Valid true/false class: case-insensitive true literal on current question."""
        attempt = self.start()
        self.advance_to(attempt.data["id"], self.mc, str(self.mc_right.pk))
        response = self.answer(attempt.data["id"], self.tf, "TRUE")
        self.assertEqual(response.status_code, 201, response.data)
        self.assertTrue(response.data["is_correct"])

    def test_TC_S2_EP_AS_006_true_false_false_value(self):
        """Valid true/false class: false literal, graded against the stored key."""
        attempt = self.start()
        self.advance_to(attempt.data["id"], self.mc, str(self.mc_right.pk))
        response = self.answer(attempt.data["id"], self.tf, "false")
        self.assertEqual(response.status_code, 201, response.data)
        self.assertFalse(response.data["is_correct"])
        self.assertEqual(response.data["points_awarded"], -1)

    def test_TC_S2_EP_AS_007_invalid_true_false_literal(self):
        """Invalid true/false class: non-boolean literal is rejected."""
        attempt = self.start()
        self.advance_to(attempt.data["id"], self.mc, str(self.mc_right.pk))
        response = self.answer(attempt.data["id"], self.tf, "yes")
        self.assertEqual(response.status_code, 400)
        self.assertFalse(QuizResponse.objects.filter(attempt_id=attempt.data["id"], question=self.tf).exists())

    def test_TC_S2_EP_AS_008_accepted_free_response_with_case_and_space_variation(self):
        """Valid free-response class: accepted answer after normalization."""
        attempt = self.start()
        self.advance_to(attempt.data["id"], self.mc, str(self.mc_right.pk))
        self.advance_to(attempt.data["id"], self.tf, "true")
        response = self.answer(attempt.data["id"], self.blank, "  BLUE   ")
        self.assertEqual(response.status_code, 201, response.data)
        self.assertTrue(response.data["is_correct"])
        self.assertEqual(response.data["answer_text"], "blue")

    def test_TC_S2_EP_AS_009_nonmatching_nonempty_free_response_is_valid_but_wrong(self):
        """Valid syntax class: nonempty free text is accepted and graded incorrect."""
        attempt = self.start()
        self.advance_to(attempt.data["id"], self.mc, str(self.mc_right.pk))
        self.advance_to(attempt.data["id"], self.tf, "true")
        response = self.answer(attempt.data["id"], self.blank, "purple")
        self.assertEqual(response.status_code, 201, response.data)
        self.assertFalse(response.data["is_correct"])
        self.assertEqual(response.data["points_awarded"], -1)

    def test_TC_S2_EP_AS_010_empty_answer_is_invalid(self):
        """Invalid answer class: empty/whitespace-only response is rejected."""
        attempt = self.start()
        response = self.answer(attempt.data["id"], self.mc, "   ")
        self.assertEqual(response.status_code, 400)
        self.assertFalse(QuizResponse.objects.filter(attempt_id=attempt.data["id"]).exists())
