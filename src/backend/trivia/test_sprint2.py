"""Current-schema characterization tests; run independently of legacy tests.py."""
from unittest.mock import patch

from django.test import TestCase
from rest_framework.test import APIClient

from .models import Category, Choice, Question, Quiz, QuizAttempt, QuizResponse
from .serializers import QuizBuilderSerializer


class QuizBuilderRegressionTests(TestCase):
    def payload(self):
        return {
            "title": "Regression", "new_category_name": " Science ",
            "questions": [
                {"text": "Pick", "question_type": "MULTIPLE_CHOICE",
                 "options": ["", "Wrong", "Right"], "correct_index": 2},
                {"text": "True?", "question_type": "TRUE_FALSE", "correct_answer": True},
                {"text": "The ___", "question_type": "FILL_IN_THE_BLANK",
                 "accepted_answers": [" Blue ", "azure"]},
            ],
        }

    def build(self):
        serializer = QuizBuilderSerializer(data=self.payload())
        serializer.is_valid(raise_exception=True)
        return serializer.save()

    def test_subtypes_fields_and_grading(self):
        """TC-S2-RF-001: all construction branches and persisted relationships."""
        quiz = self.build()
        self.assertEqual(quiz.category.name, "Science")
        mc, tf, blank = [q.as_subclass() for q in quiz.questions.order_by("id")]
        self.assertEqual(list(mc.options.values_list("text", flat=True)), ["Wrong", "Right"])
        self.assertEqual(mc.correct_option.text, "Right")
        self.assertTrue(mc.is_correct(mc.correct_option_id))
        self.assertFalse(mc.is_correct(mc.options.first().id))
        self.assertTrue(tf.is_correct("TRUE"))
        self.assertFalse(tf.is_correct(False))
        self.assertEqual(blank.accepted_answers, "Blue\nazure")
        self.assertTrue(blank.is_correct("  BLUE  "))
        for question in (mc, tf, blank):
            self.assertEqual(question.difficulty, "EASY")
            self.assertEqual(question.points, 1)
            self.assertIsNone(question.media_url)

    def test_transaction_rolls_back_partial_build(self):
        """TC-S2-RF-002: child persistence failure leaves no partial quiz/category."""
        with patch("trivia.models.Choice.save", side_effect=RuntimeError("storage failed")):
            with self.assertRaises(RuntimeError):
                self.build()
        for model in (Category, Quiz, Question, Choice):
            self.assertEqual(model.objects.count(), 0)

    def test_play_and_check_api_contract(self):
        """TC-S2-RF-003: locally demonstrate creation, safe play payload, grading."""
        client = APIClient()
        response = client.post("/api/quizzes/build/", self.payload(), format="json")
        self.assertEqual(response.status_code, 201, response.data)
        quiz_id = response.data["id"]
        play = client.get(f"/api/quizzes/{quiz_id}/play/")
        self.assertEqual(play.status_code, 200)
        self.assertEqual(len(play.data["questions"]), 3)
        for question in play.data["questions"]:
            self.assertFalse({"correct_option", "correct_answer", "accepted_answers"} & question.keys())
        mc = Question.objects.get(pk=play.data["questions"][0]["id"]).as_subclass()
        start = client.post('/api/quiz-attempts/', {'quiz': quiz_id}, format='json')
        self.assertEqual(start.status_code, 201, start.data)
        check = client.post('/api/quiz-responses/', {
            'attempt': start.data['id'], 'question': mc.id, 'answer_text': str(mc.correct_option_id),
        }, format='json')
        self.assertEqual(check.status_code, 201, check.data)
        self.assertTrue(check.data["correct"])
        self.assertEqual(check.data["points_awarded"], 1)
        saved = QuizResponse.objects.get(attempt_id=start.data['id'], question=mc)
        self.assertTrue(saved.is_correct)
        self.assertEqual(saved.selected_choice_id, mc.correct_option_id)
        self.assertEqual(saved.points_awarded, 1)
        self.assertEqual(QuizAttempt.objects.get(pk=start.data['id']).score, 1)

    def test_retired_check_endpoint_rejects_grading_without_an_attempt(self):
        quiz = self.build()
        question = quiz.questions.first().as_subclass()
        response = APIClient().post(f'/api/questions/{question.pk}/check/',
                                    {'answer': question.correct_option_id}, format='json')
        self.assertEqual(response.status_code, 400)
        self.assertFalse({'correct', 'correct_answer', 'points_awarded'} & response.data.keys())
        self.assertFalse(QuizResponse.objects.exists())
