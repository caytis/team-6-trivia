"""Average quiz score shown with the player's own result (SRS-G-012)."""
from django.test import Client, TestCase, TransactionTestCase
from django.utils import timezone

from .models import Category, Choice, MultipleChoiceQuestion, Quiz, QuizAttempt


class QuizAverageTests(TestCase):
    def setUp(self):
        category = Category.objects.create(name="Science", description="")
        self.quiz = self.make_quiz(category, "Average Quiz")
        self.other_quiz = self.make_quiz(category, "Other Quiz")
        self.client = Client()

    @staticmethod
    def make_quiz(category, title):
        quiz = Quiz.objects.create(category=category, title=title)
        question = MultipleChoiceQuestion.objects.create(
            quiz=quiz, text="Capital of France?", question_type="MULTIPLE_CHOICE", difficulty="EASY", points=1)
        right = Choice.objects.create(question=question, text="Paris")
        Choice.objects.create(question=question, text="Rome")
        question.correct_option = right
        question.save(update_fields=["correct_option"])
        return quiz

    def finished_by_others(self, quiz, *scores):
        from .attempt_service import snapshot_quiz
        _, version = snapshot_quiz(quiz)
        for score in scores:
            QuizAttempt.objects.create(quiz=quiz, score=score, content_version=version, completed_at=timezone.now(), owner_token="someone-else")

    def play_and_complete(self, answer=None):
        attempt = self.client.post("/api/quiz-attempts/", {"quiz": self.quiz.pk}, content_type="application/json").json()
        if answer:
            question = self.quiz.questions.get()
            choice = Choice.objects.get(question_id=question.pk, text=answer)
            self.client.post("/api/quiz-responses/", {"attempt": attempt["id"], "question": question.pk,
                                                      "answer_text": str(choice.pk)}, content_type="application/json")
        response = self.client.post(f"/api/quiz-attempts/{attempt['id']}/complete/", {}, content_type="application/json")
        self.assertEqual(response.status_code, 200, response.content)
        return response.json()

    def test_TC_S3_AVG_001_average_includes_own_result_and_rounds_to_one_decimal(self):
        self.finished_by_others(self.quiz, 1, 0)
        result = self.play_and_complete("Paris")  # +1 for a correct answer
        self.assertEqual(result["score"], 1)
        self.assertEqual(result["quiz_stats"], {"average_score": 0.7, "completed_attempts": 3})  # (1 + 0 + 1) / 3

    def test_TC_S3_AVG_002_abandoned_attempts_are_not_counted(self):
        self.finished_by_others(self.quiz, 1)
        QuizAttempt.objects.create(quiz=self.quiz, score=1, owner_token="abandoned")  # never completed
        result = self.play_and_complete("Rome")  # wrong answer scores 0
        self.assertEqual(result["score"], 0)
        self.assertEqual(result["quiz_stats"], {"average_score": 0.5, "completed_attempts": 2})  # (1 + 0) / 2

    def test_TC_S3_AVG_003_first_player_sees_own_score_as_the_average(self):
        result = self.play_and_complete("Paris")
        self.assertEqual(result["quiz_stats"], {"average_score": 1.0, "completed_attempts": 1})

    def test_TC_S3_AVG_004_average_is_per_quiz(self):
        self.finished_by_others(self.other_quiz, 0, 0, 0)
        result = self.play_and_complete("Paris")
        self.assertEqual(result["quiz_stats"], {"average_score": 1.0, "completed_attempts": 1})

    def test_TC_S3_AVG_005_completing_twice_does_not_count_the_attempt_twice(self):
        attempt = self.client.post("/api/quiz-attempts/", {"quiz": self.quiz.pk}, content_type="application/json").json()
        url = f"/api/quiz-attempts/{attempt['id']}/complete/"
        self.client.post(url, {}, content_type="application/json")
        again = self.client.post(url, {}, content_type="application/json").json()
        self.assertEqual(again["quiz_stats"]["completed_attempts"], 1)


class CompleteAttemptOutsideTestTransactionTests(TransactionTestCase):
    """Regression: completing an attempt crashed on MySQL when complete_attempt lost @transaction.atomic
    (select_for_update needs a transaction). TestCase wraps every test in a transaction and hides that, so this
    runs without one. SQLite ignores row locks, so this only fails on MySQL (the CI MySQL job)."""

    def test_TC_S3_AVG_006_complete_works_without_an_outer_transaction(self):
        category = Category.objects.create(name="Science", description="")
        quiz = QuizAverageTests.make_quiz(category, "Locking Quiz")
        client = Client()
        attempt = client.post("/api/quiz-attempts/", {"quiz": quiz.pk}, content_type="application/json").json()
        response = client.post(f"/api/quiz-attempts/{attempt['id']}/complete/", {}, content_type="application/json")
        self.assertEqual(response.status_code, 200, response.content[:300])
        self.assertEqual(response.json()["quiz_stats"]["completed_attempts"], 1)
