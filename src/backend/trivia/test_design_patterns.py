"""Focused tests for the three patterns on real build and gameplay paths."""
from unittest.mock import patch

from rest_framework.exceptions import ValidationError

from .answer_strategies import MCAnswerStrategy, TFAnswerStrategy, TextAnswerStrategy, strategy_for
from .attempt_service import grade
from .models import Category, Quiz, Question
from .publication import QuizPublicationService
from .question_factory import QuestionFactory
from .serializers import QuizBuilderSerializer
from .test_history import HistoryBase, QUESTIONS


class DesignPatternTests(HistoryBase):
    def test_factory_constructs_all_subtypes(self):
        """TC-PAT-API-001: persisted factory products through the build API."""
        client, profile = self.signed_in()
        quiz = self.build_quiz(client)
        questions = [q.as_subclass() for q in quiz.questions.order_by("id")]
        self.assertEqual([type(q).__name__ for q in questions],
                         ["MultipleChoiceQuestion", "TrueFalseQuestion", "FillInTheBlankQuestion"])
        self.assertEqual(questions[0].correct_option.text, "Paris")
        self.assertEqual(questions[0].options.count(), 2)
        self.assertFalse(questions[1].correct_answer)
        self.assertIn("zero", questions[2].get_accepted_answers())
        self.assertEqual(quiz.owner, profile)

    def test_strategy_selection_and_real_play(self):
        """TC-PAT-API-002: each strategy selected; actual responses use them."""
        client, _ = self.signed_in()
        quiz = self.build_quiz(client)
        mc, tf, blank = [q.as_subclass() for q in quiz.questions.order_by("id")]
        for q, cls in zip((mc, tf, blank), (MCAnswerStrategy, TFAnswerStrategy, TextAnswerStrategy)):
            self.assertIsInstance(strategy_for(q), cls)
        self.assertTrue(grade(mc, " paris ")[2])
        self.assertTrue(grade(tf, " FALSE ")[2])
        self.assertTrue(grade(blank, " ZERO ")[2])
        for q, invalid in ((mc, "missing"), (tf, "maybe"), (blank, " ")):
            with self.assertRaises(ValidationError):
                grade(q, invalid)
        attempt = self.play(client, quiz, ["Paris", "true", "zero"])
        self.assertEqual(attempt.score, 2)
        self.assertEqual(attempt.responses.count(), 3)

    def test_facade_rollback(self):
        """TC-PAT-API-003: publication facade delegates, rolls back on partial failure."""
        serializer = QuizBuilderSerializer(data={"title": "Atomic", "new_category_name": "New",
                                                  "questions": QUESTIONS})
        self.assertTrue(serializer.is_valid(), serializer.errors)
        counts = (Category.objects.count(), Quiz.objects.count(), Question.objects.count())
        original = QuestionFactory.create
        def fail_second(quiz, data):
            if data["question_type"] == "TRUE_FALSE":
                raise RuntimeError("simulated persistence failure")
            return original(quiz, data)
        with patch.object(QuestionFactory, "create", side_effect=fail_second):
            with self.assertRaises(RuntimeError):
                serializer.save()
        self.assertEqual((Category.objects.count(), Quiz.objects.count(), Question.objects.count()), counts)
        quiz = QuizPublicationService.publish(serializer.validated_data)
        self.assertEqual(quiz.category.name, "New")
        self.assertEqual(quiz.questions.count(), 3)
