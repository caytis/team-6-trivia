"""Quiz sharing: public and unlisted visibility, share links and owner-only management (SRS-P-003, P-012 to P-016)."""
from django.contrib.auth import get_user_model
from django.test import Client, TestCase

from .accounts import register_user
from .models import Quiz, Visibility

PASSWORD = "Trivia-Share-2026!"


def quiz_payload(visibility=None, title="Shared Quiz"):
    data = {"title": title, "new_category_name": "Sharing",
            "questions": [{"text": "Sky is blue.", "question_type": "TRUE_FALSE", "correct_answer": True}]}
    if visibility:
        data["visibility"] = visibility
    return data


class SharingBase(TestCase):
    def post(self, client, path, data=None):
        return client.post(path, data or {}, content_type="application/json")

    def signed_in(self, username):
        register_user(username, f"{username}@example.com", PASSWORD)
        client = Client()
        self.assertEqual(self.post(client, "/api/auth/login/", {"username": username, "password": PASSWORD}).status_code, 200)
        return client

    def publish(self, client, visibility=None, title="Shared Quiz"):
        response = self.post(client, "/api/quizzes/build/", quiz_payload(visibility, title))
        self.assertEqual(response.status_code, 201, response.content)
        return response.json()


class PublishTests(SharingBase):
    def test_TC_S3_SH_001_signed_in_user_publishes_unlisted_quiz_and_owns_it(self):
        alice = self.signed_in("alice")
        data = self.publish(alice, Visibility.UNLISTED)
        quiz = Quiz.objects.get(pk=data["id"])
        self.assertEqual(quiz.visibility, Visibility.UNLISTED)
        self.assertEqual(quiz.owner.username, "alice")
        self.assertTrue(data["is_owner"])
        self.assertEqual(data["share_token"], quiz.share_token)
        self.assertGreaterEqual(len(quiz.share_token), 12)

    def test_TC_S3_SH_002_guest_cannot_publish_unlisted(self):
        response = self.post(Client(), "/api/quizzes/build/", quiz_payload(Visibility.UNLISTED))
        self.assertEqual(response.status_code, 400)
        self.assertIn("visibility", response.json())
        self.assertFalse(Quiz.objects.exists())

    def test_TC_S3_SH_003_guest_still_publishes_public_quiz_without_owner(self):
        data = self.publish(Client())
        quiz = Quiz.objects.get(pk=data["id"])
        self.assertEqual((quiz.visibility, quiz.owner), (Visibility.PUBLIC, None))
        self.assertNotIn("share_token", data)  # no owner, so nobody manages the link


class VisibilityTests(SharingBase):
    def setUp(self):
        self.alice = self.signed_in("alice")
        self.unlisted = self.publish(self.alice, Visibility.UNLISTED, "Secret Quiz")
        self.public = self.publish(self.alice, title="Open Quiz")

    def test_TC_S3_SH_004_unlisted_quiz_is_not_listed_or_playable_by_id(self):
        guest = Client()
        titles = [q["title"] for q in guest.get("/api/quizzes/").json()]
        self.assertEqual(titles, ["Open Quiz"])
        self.assertEqual(guest.get(f"/api/quizzes/{self.unlisted['id']}/play/").status_code, 404)
        self.assertEqual(guest.get(f"/api/quizzes/{self.unlisted['id']}/").status_code, 404)
        # Question and choice listings must not leak its content either.
        self.assertNotIn("Secret", str(guest.get("/api/questions/").json()))
        self.assertTrue(all(q["quiz"] != self.unlisted["id"] for q in guest.get("/api/true-false-questions/").json()))

    def test_TC_S3_SH_005_share_link_plays_unlisted_quiz_for_anyone(self):
        guest = Client()
        token = self.unlisted["share_token"]
        play = guest.get(f"/api/quizzes/shared/{token}/")
        self.assertEqual(play.status_code, 200)
        self.assertEqual(play.json()["quiz"]["title"], "Secret Quiz")
        self.assertNotIn("share_token", play.json()["quiz"])
        attempt = self.post(guest, "/api/quiz-attempts/", {"quiz": self.unlisted["id"], "share_token": token})
        self.assertEqual(attempt.status_code, 201, attempt.content)

    def test_TC_S3_SH_006_attempt_on_unlisted_quiz_requires_the_token(self):
        guest = Client()
        for extra in ({}, {"share_token": "wrong-token"}):
            response = self.post(guest, "/api/quiz-attempts/", {"quiz": self.unlisted["id"], **extra})
            self.assertEqual(response.status_code, 400)
        self.assertEqual(self.post(guest, "/api/quiz-attempts/", {"quiz": self.public["id"]}).status_code, 201)

    def test_TC_S3_SH_007_unknown_share_token_is_not_found(self):
        self.assertEqual(Client().get("/api/quizzes/shared/doesNotExist12/").status_code, 404)

    def test_TC_S3_SH_008_owner_sees_own_unlisted_quiz_and_mine_list(self):
        self.assertEqual(self.alice.get(f"/api/quizzes/{self.unlisted['id']}/play/").status_code, 200)
        mine = self.alice.get("/api/quizzes/mine/").json()
        self.assertEqual({q["title"] for q in mine}, {"Secret Quiz", "Open Quiz"})
        self.assertTrue(all(q["is_owner"] and q["share_token"] for q in mine))
        self.assertEqual(Client().get("/api/quizzes/mine/").status_code, 403)


class OwnerManagementTests(SharingBase):
    def setUp(self):
        self.alice = self.signed_in("alice")
        self.bob = self.signed_in("bob")
        self.quiz = self.publish(self.alice, Visibility.UNLISTED)

    def test_TC_S3_SH_009_owner_changes_visibility(self):
        response = self.alice.patch(f"/api/quizzes/{self.quiz['id']}/sharing/", {"visibility": "PUBLIC"},
                                    content_type="application/json")
        self.assertEqual(response.status_code, 200)
        self.assertIn(self.quiz["id"], [q["id"] for q in Client().get("/api/quizzes/").json()])
        bad = self.alice.patch(f"/api/quizzes/{self.quiz['id']}/sharing/", {"visibility": "PRIVATE"},
                               content_type="application/json")
        self.assertEqual(bad.status_code, 400)

    def test_TC_S3_SH_010_reset_link_stops_old_link(self):
        old = self.quiz["share_token"]
        new = self.post(self.alice, f"/api/quizzes/{self.quiz['id']}/share-link/").json()["share_token"]
        self.assertNotEqual(new, old)
        self.assertEqual(Client().get(f"/api/quizzes/shared/{old}/").status_code, 404)
        self.assertEqual(Client().get(f"/api/quizzes/shared/{new}/").status_code, 200)

    def test_TC_S3_SH_011_only_the_owner_manages_sharing_or_edits(self):
        Quiz.objects.filter(pk=self.quiz["id"]).update(visibility=Visibility.PUBLIC)
        for client, expected in ((self.bob, 403), (Client(), 403)):
            self.assertEqual(client.patch(f"/api/quizzes/{self.quiz['id']}/sharing/", {"visibility": "UNLISTED"},
                                          content_type="application/json").status_code, expected)
            self.assertEqual(self.post(client, f"/api/quizzes/{self.quiz['id']}/share-link/").status_code, expected)
            self.assertEqual(client.patch(f"/api/quizzes/{self.quiz['id']}/", {"title": "Hijacked"},
                                          content_type="application/json").status_code, 403)
            self.assertEqual(client.delete(f"/api/quizzes/{self.quiz['id']}/").status_code, 403)
        self.assertEqual(Quiz.objects.get(pk=self.quiz["id"]).title, "Shared Quiz")
        # The owner can still edit their own quiz.
        self.assertEqual(self.alice.patch(f"/api/quizzes/{self.quiz['id']}/", {"title": "Renamed"},
                                          content_type="application/json").status_code, 200)

    def test_TC_S3_SH_012_sharing_fields_cannot_be_set_through_plain_edits(self):
        self.alice.patch(f"/api/quizzes/{self.quiz['id']}/", {"visibility": "PUBLIC", "share_token": "chosen"},
                         content_type="application/json")
        quiz = Quiz.objects.get(pk=self.quiz["id"])
        self.assertEqual(quiz.visibility, Visibility.UNLISTED)
        self.assertEqual(quiz.share_token, self.quiz["share_token"])
        self.assertEqual(get_user_model().objects.count(), 2)
