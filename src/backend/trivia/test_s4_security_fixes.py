"""Sprint 4 fixes: BUG-S4-001 (legacy leaderboard endpoints) and BUG-S4-002 (quizzes with no owner)."""
from django.contrib.auth import get_user_model
from django.test import Client, TestCase

from .accounts import register_user
from .models import Quiz

PASSWORD = "Trivia-Fix-2026!"
PAYLOAD = {"title": "Guest Quiz", "new_category_name": "Fixes",
           "questions": [{"text": "Sky is blue.", "question_type": "TRUE_FALSE", "correct_answer": True}]}


class Base(TestCase):
    def send(self, client, method, path, data=None):
        return getattr(client, method)(path, data or {}, content_type="application/json")

    def signed_in(self, username):
        register_user(username, f"{username}@example.com", PASSWORD)
        client = Client()
        self.assertEqual(self.send(client, "post", "/api/auth/login/", {"username": username, "password": PASSWORD}).status_code, 200)
        return client

    def guest_quiz(self, client):
        response = self.send(client, "post", "/api/quizzes/build/", PAYLOAD)
        self.assertEqual(response.status_code, 201, response.content)
        return response.json()


class LegacyLeaderboardAccessTests(Base):
    """BUG-S4-001"""
    PATHS = ["/api/leaderboards/", "/api/leaderboard-entries/"]

    def test_TC_S4_FIX_001_guests_are_refused(self):
        for path in self.PATHS:
            self.assertIn(Client().get(path).status_code, (401, 403), path)

    def test_TC_S4_FIX_002_a_normal_signed_in_user_is_refused(self):
        alice = self.signed_in("alice")
        for path in self.PATHS:
            self.assertEqual(alice.get(path).status_code, 403, path)

    def test_TC_S4_FIX_003_staff_can_still_read_them(self):
        staff = get_user_model().objects.create_user("staffer", "s@example.com", PASSWORD)
        staff.is_staff = True
        staff.save()
        client = Client()
        client.force_login(staff)
        for path in self.PATHS:
            self.assertEqual(client.get(path).status_code, 200, path)

    def test_TC_S4_FIX_004_the_quiz_leaderboard_is_not_affected(self):
        data = self.guest_quiz(Client())
        self.assertEqual(Client().get(f"/api/quizzes/{data['id']}/leaderboard/").status_code, 200)


class GuestQuizOwnershipTests(Base):
    """BUG-S4-002"""

    def test_TC_S4_FIX_005_the_creating_session_can_change_and_delete_its_quiz(self):
        guest = Client()
        data = self.guest_quiz(guest)
        self.assertEqual(self.send(guest, "patch", f"/api/quizzes/{data['id']}/", {"title": "Renamed"}).status_code, 200)
        self.assertEqual(Quiz.objects.get(pk=data["id"]).title, "Renamed")
        self.assertEqual(guest.delete(f"/api/quizzes/{data['id']}/").status_code, 204)
        self.assertFalse(Quiz.objects.filter(pk=data["id"]).exists())

    def test_TC_S4_FIX_006_another_guest_cannot_change_or_delete_it(self):
        data = self.guest_quiz(Client())
        other = Client()
        self.assertEqual(self.send(other, "patch", f"/api/quizzes/{data['id']}/", {"title": "Hijacked"}).status_code, 403)
        self.assertEqual(other.delete(f"/api/quizzes/{data['id']}/").status_code, 403)
        self.assertEqual(Quiz.objects.get(pk=data["id"]).title, "Guest Quiz")

    def test_TC_S4_FIX_007_a_signed_in_user_cannot_change_a_guest_quiz_from_another_session(self):
        data = self.guest_quiz(Client())
        alice = self.signed_in("alice")
        self.assertEqual(self.send(alice, "patch", f"/api/quizzes/{data['id']}/", {"title": "x"}).status_code, 403)
        self.assertEqual(alice.delete(f"/api/quizzes/{data['id']}/").status_code, 403)

    def test_TC_S4_FIX_008_quizzes_made_before_the_fix_have_no_creator_and_are_refused(self):
        quiz = Quiz.objects.create(title="Old guest quiz")
        guest = Client()
        self.assertEqual(self.send(guest, "patch", f"/api/quizzes/{quiz.pk}/", {"title": "x"}).status_code, 403)
        self.assertEqual(guest.delete(f"/api/quizzes/{quiz.pk}/").status_code, 403)
        self.assertTrue(Quiz.objects.filter(pk=quiz.pk).exists())

    def test_TC_S4_FIX_009_staff_can_change_or_delete_any_quiz(self):
        quiz = Quiz.objects.create(title="Old guest quiz")
        staff = get_user_model().objects.create_user("staffer", "s@example.com", PASSWORD)
        staff.is_staff = True
        staff.save()
        client = Client()
        client.force_login(staff)
        self.assertEqual(self.send(client, "patch", f"/api/quizzes/{quiz.pk}/", {"title": "Fixed"}).status_code, 200)
        self.assertEqual(client.delete(f"/api/quizzes/{quiz.pk}/").status_code, 204)

    def test_TC_S4_FIX_010_the_creator_token_is_never_returned(self):
        guest = Client()
        data = self.guest_quiz(guest)
        self.assertNotIn("creator_token", data)
        self.assertNotIn("creator_token", guest.get(f"/api/quizzes/{data['id']}/").json())
        self.assertNotIn("creator_token", guest.get("/api/quizzes/").content.decode())
        self.assertTrue(Quiz.objects.get(pk=data["id"]).creator_token)

    def test_TC_S4_FIX_011_a_quiz_with_an_owner_is_unchanged(self):
        alice = self.signed_in("alice")
        data = self.guest_quiz(alice)
        quiz = Quiz.objects.get(pk=data["id"])
        self.assertIsNotNone(quiz.owner_id)
        self.assertEqual(quiz.creator_token, "")
        self.assertEqual(self.send(alice, "patch", f"/api/quizzes/{quiz.pk}/", {"title": "Mine"}).status_code, 200)
        self.assertEqual(self.send(self.signed_in("bob"), "patch", f"/api/quizzes/{quiz.pk}/", {"title": "x"}).status_code, 403)
        self.assertEqual(self.send(Client(), "patch", f"/api/quizzes/{quiz.pk}/", {"title": "x"}).status_code, 403)

    def test_TC_S4_FIX_012_creating_through_the_plain_quiz_endpoint_also_records_the_creator(self):
        guest = Client()
        response = self.send(guest, "post", "/api/quizzes/", {"title": "Plain"})
        self.assertEqual(response.status_code, 201, response.content)
        pk = response.json()["id"]
        self.assertEqual(self.send(Client(), "patch", f"/api/quizzes/{pk}/", {"title": "x"}).status_code, 403)
        self.assertEqual(self.send(guest, "patch", f"/api/quizzes/{pk}/", {"title": "ok"}).status_code, 200)
