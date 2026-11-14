"""Account result integration tests: real API transitions, not fabricated totals."""
from datetime import timedelta
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APIClient
from .models import User, Quiz, TrueFalseQuestion, FillInTheBlankQuestion, MultipleChoiceQuestion, Choice, QuizAttempt


class SavedResultTests(TestCase):
    def setUp(self):
        self.auth = get_user_model().objects.create_user('alice', password='test-pass-92')
        self.owner = User.objects.create(username='alice', email='alice@example.com', auth_user=self.auth)
        self.client = APIClient()
        self.client.force_login(self.auth)
        self.quiz = Quiz.objects.create(title='Saved result')
        self.mc = MultipleChoiceQuestion.objects.create(quiz=self.quiz, text='Pick A', points=2)
        self.choice = Choice.objects.create(question=self.mc, text='A', is_correct=True)
        self.mc.correct_option = self.choice
        self.mc.save()
        self.tf = TrueFalseQuestion.objects.create(quiz=self.quiz, text='True?', question_type='TRUE_FALSE', correct_answer=True, points=3)
        self.blank = FillInTheBlankQuestion.objects.create(quiz=self.quiz, text='Sky ___', question_type='FILL_IN_THE_BLANK', accepted_answers='blue', points=5)

    def start(self):
        response = self.client.post('/api/quiz-attempts/', {'quiz': self.quiz.pk, 'owner': 999, 'score': 999, 'completed_at': '2000-01-01'}, format='json')
        self.assertEqual(response.status_code, 201, response.data)
        return response.data['id']

    def finish(self, id):
        response = self.client.post(f'/api/quiz-attempts/{id}/complete/', {'score': 999, 'is_complete': True}, format='json')
        self.assertEqual(response.status_code, 200, response.data)
        return response.data

    def answer(self, id, question, value):
        return self.client.post('/api/quiz-responses/', {'attempt': id, 'question': question.pk, 'answer_text': value, 'is_correct': True, 'points_awarded': 999}, format='json')

    def test_full_score_snapshot_and_duplicate_completion(self):
        """TC-SAVE-001: all types, immutable grading, forged totals and retries."""
        id = self.start()
        self.tf.correct_answer = False
        self.tf.points = 90
        self.tf.save()
        for question, answer in [(self.mc, str(self.choice.pk)), (self.tf, 'true'), (self.blank, ' BLUE ')]:
            first = self.answer(id, question, answer)
            self.assertEqual(first.status_code, 201, first.data)
            retry = self.answer(id, question, answer)
            self.assertEqual(retry.status_code, 200)
        result = self.finish(id)
        self.assertEqual(result['score'], 10)
        self.assertEqual(result['possible_points'], 10)
        self.assertEqual(self.finish(id)['completed_at'], result['completed_at'])
        attempt = QuizAttempt.objects.get(pk=id)
        self.assertEqual(attempt.owner, self.owner)
        self.assertEqual(attempt.responses.count(), 3)
        self.assertEqual(QuizAttempt.objects.count(), 1)
        review = self.client.get(f'/api/quiz-attempts/{id}/result/').data
        self.assertEqual(review['responses'][1]['possible_points'], 3)
        self.assertNotIn('correct_answer', review['questions'][0])

    def test_zero_and_incomplete_exclusion_and_cross_user(self):
        """TC-SAVE-002: private ownership persists through logout/login."""
        id = self.start()
        attempt = QuizAttempt.objects.get(pk=id)
        self.assertIsNone(attempt.completed_at)
        self.assertEqual(self.client.get(f'/api/quizzes/{self.quiz.pk}/leaderboard/').data['results'], [])
        self.finish(id)
        self.client.logout()
        self.assertEqual(self.client.get(f'/api/quiz-attempts/{id}/').status_code, 404)
        self.assertIn(self.client.get('/api/quiz-attempts/mine/').status_code, [401, 403])
        other = get_user_model().objects.create_user('bob')
        User.objects.create(username='bob', email='bob@example.com', auth_user=other)
        self.client.force_login(other)
        for path in [f'/api/quiz-attempts/{id}/', f'/api/quiz-attempts/{id}/result/']:
            self.assertEqual(self.client.get(path).status_code, 404)
        self.assertEqual(self.client.post(f'/api/quiz-attempts/{id}/complete/').status_code, 404)
        self.assertEqual(self.answer(id, self.mc, str(self.choice.pk)).status_code, 400)
        self.client.force_login(self.auth)
        self.assertEqual(self.client.get('/api/quiz-attempts/mine/').data['results'][0]['score'], 0)

    def test_timeout_explicit_zero_rows_and_completion(self):
        """TC-SAVE-003: whole-quiz expiry records missing answers at zero."""
        id = self.start()
        QuizAttempt.objects.filter(pk=id).update(attempt_deadline=timezone.now()-timedelta(seconds=1))
        self.assertTrue(self.answer(id, self.mc, str(self.choice.pk)).data['timed_out'])
        self.assertEqual(self.finish(id)['score'], 0)
        self.assertEqual(QuizAttempt.objects.get(pk=id).responses.filter(status='TIMED_OUT').count(), 3)

    def test_leaderboard_best_ties_paging_version_privacy_visibility(self):
        """TC-RANK-001: best per player, competition ties, version and privacy."""
        id = self.start()
        self.answer(id, self.mc, str(self.choice.pk))
        self.finish(id)
        self.finish(self.start())  # later lower score cannot replace best
        other = get_user_model().objects.create_user('bob')
        User.objects.create(username='bob', email='bob@example.com', auth_user=other)
        self.client.force_login(other)
        id2 = self.start()
        self.answer(id2, self.mc, str(self.choice.pk))
        self.finish(id2)
        for i in range(20):
            auth = get_user_model().objects.create_user(f'player{i}')
            User.objects.create(username=f'player{i}', email=f'p{i}@example.com', auth_user=auth)
            self.client.force_login(auth)
            self.finish(self.start())
        response = self.client.get(f'/api/quizzes/{self.quiz.pk}/leaderboard/').data
        self.assertEqual([r['rank'] for r in response['results'][:3]], [1, 1, 3])
        self.assertEqual(len(response['results']), 20)
        self.assertTrue(response['has_next'])
        self.assertEqual(len(self.client.get(f'/api/quizzes/{self.quiz.pk}/leaderboard/?page=2').data['results']), 2)
        self.assertNotIn('email', str(response))
        self.assertNotIn('answer_text', str(response))
        self.blank.text = 'New ___'
        self.blank.save()
        self.assertEqual(self.client.get(f'/api/quizzes/{self.quiz.pk}/leaderboard/').data['results'], [])
        self.quiz.visibility = 'UNLISTED'
        self.quiz.save()
        self.assertEqual(self.client.get(f'/api/quizzes/{self.quiz.pk}/leaderboard/').status_code, 404)

    def test_validation_and_csrf_and_private_snapshot(self):
        """TC-SAVE-004: invalid scalar/page inputs, private key, signed-in CSRF."""
        client = APIClient(enforce_csrf_checks=True)
        client.force_login(self.auth)
        self.assertEqual(client.post('/api/quiz-attempts/', {'quiz': self.quiz.pk}, format='json').status_code, 403)
        token = client.get('/api/auth/csrf/').json()['csrfToken']
        response = client.post('/api/quiz-attempts/', {'quiz': self.quiz.pk}, format='json', HTTP_X_CSRFTOKEN=token)
        self.assertEqual(response.status_code, 201)
        id = response.data['id']
        review = client.get(f'/api/quiz-attempts/{id}/result/').data
        self.assertNotIn('accepted_answers', str(review))
        self.assertNotIn('correct_ids', str(review))
        self.assertEqual(review['responses'], [])
        for page in ['-1', 'abc', '9'*100]:
            self.assertEqual(client.get(f'/api/quiz-attempts/mine/?page={page}').status_code, 400)
            self.assertEqual(client.get(f'/api/quizzes/{self.quiz.pk}/leaderboard/?page={page}').status_code, 400)
        for answer in [{}, [], '', 'x'*2001]:
            self.assertEqual(self.answer(id, self.mc, answer).status_code, 400)
