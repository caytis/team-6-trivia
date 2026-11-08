"""Regression coverage for terminal grading and supported admin question types."""
from io import StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command, CommandError
from django.test import TestCase
from django.urls import reverse

from .models import (
    Choice, FillInTheBlankQuestion, GameSession, MultipleChoiceQuestion,
    Question, Quiz, QuizAttempt, QuizResponse, TrueFalseQuestion,
)


class TerminalGradingContractTests(TestCase):
    def setUp(self):
        self.quiz = Quiz.objects.create(title='Terminal regression')

    def play(self, answer):
        out = StringIO()
        with patch('builtins.input', side_effect=['Guest', '1', answer]):
            call_command('play_quiz', stdout=out)
        return out.getvalue()

    def make_question(self):
        question = MultipleChoiceQuestion.objects.create(quiz=self.quiz, text='Pick')
        right = Choice.objects.create(question=question, text='Right', is_correct=True)
        wrong = Choice.objects.create(question=question, text='Wrong')
        return question, right, wrong

    def test_correct_flag_fallback_grades_and_persists_correct_answer(self):
        self.make_question()  # Legacy flag is populated; correct_option is unset.
        output = self.play('A')
        self.assertIn('Correct!', output)
        self.assertEqual(QuizAttempt.objects.get().score, 1)
        self.assertTrue(QuizResponse.objects.get().is_correct)
        self.assertEqual(QuizResponse.objects.get().points_awarded, 1)

    def test_wrong_answer_feedback_uses_correct_flag_fallback(self):
        self.make_question()
        output = self.play('B')
        self.assertIn('Incorrect. The correct answer was Right.', output)
        self.assertFalse(QuizResponse.objects.get().is_correct)
        self.assertEqual(QuizAttempt.objects.get().score, -1)

    def test_explicit_correct_option_takes_precedence_over_legacy_flag(self):
        question, flagged, actual = self.make_question()
        question.correct_option = actual
        question.save(update_fields=['correct_option'])
        self.play('A')
        self.assertFalse(QuizResponse.objects.get().is_correct)
        self.assertEqual(QuizResponse.objects.get().selected_choice, flagged)

    def test_untyped_question_is_rejected_before_creating_attempt(self):
        Question.objects.create(quiz=self.quiz, text='Unsupported legacy row')
        with self.assertRaisesMessage(CommandError, 'unsupported question'):
            self.play('A')
        self.assertFalse(QuizAttempt.objects.exists())
        self.assertFalse(GameSession.objects.exists())
        self.assertFalse(QuizResponse.objects.exists())


class AdminQuestionContractTests(TestCase):
    def setUp(self):
        admin = get_user_model().objects.create_superuser('admin-probe', 'admin@example.com', 'test-only-password')
        self.client.force_login(admin)
        self.quiz = Quiz.objects.create(title='Admin regression')

    def test_generic_question_add_is_forbidden(self):
        url = reverse('admin:trivia_question_add')
        self.assertEqual(self.client.get(url).status_code, 403)
        response = self.client.post(url, {'quiz': self.quiz.pk, 'text': 'Bare question',
                                         'question_type': 'MULTIPLE_CHOICE', 'difficulty': 'EASY', 'points': 1})
        self.assertEqual(response.status_code, 403)
        self.assertFalse(Question.objects.exists())

    def test_quiz_inline_cannot_create_generic_questions(self):
        url = reverse('admin:trivia_quiz_change', args=[self.quiz.pk])
        response = self.client.post(url, {
            'title': self.quiz.title, 'description': '', 'category': '', 'time_limit_seconds': 30,
            'questions-TOTAL_FORMS': 1, 'questions-INITIAL_FORMS': 0,
            'questions-MIN_NUM_FORMS': 0, 'questions-MAX_NUM_FORMS': 1000,
            'questions-0-text': 'Injected bare question', 'questions-0-question_type': 'MULTIPLE_CHOICE',
            'questions-0-difficulty': 'EASY', 'questions-0-points': 1,
        })
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Question.objects.exists())

    def test_typed_admin_creation_assigns_the_matching_discriminator(self):
        cases = [
            (MultipleChoiceQuestion, 'MULTIPLE_CHOICE', {'correct_option': ''}),
            (TrueFalseQuestion, 'TRUE_FALSE', {'correct_answer': 'on'}),
            (FillInTheBlankQuestion, 'FILL_IN_THE_BLANK', {'accepted_answers': 'blue'}),
        ]
        for model, expected, extra in cases:
            with self.subTest(model=model.__name__):
                response = self.client.post(reverse(f'admin:trivia_{model._meta.model_name}_add'), {
                    'quiz': self.quiz.pk, 'text': 'The ___', 'question_type': 'TRUE_FALSE',
                    'difficulty': 'EASY', 'points': 1, 'media_url': '', **extra,
                })
                self.assertEqual(response.status_code, 302)
                question = model.objects.get()
                self.assertEqual(question.question_type, expected)
                self.assertIsInstance(Question.objects.get(pk=question.pk).as_subclass(), model)
