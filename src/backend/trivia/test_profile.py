"""Basic profile: view and edit a display name, owner only, CSRF protected."""
import importlib

from django.apps import apps as global_apps
from django.contrib.auth import get_user_model
from django.test import Client

from .models import QuizAttempt, User
from .test_accounts import PASSWORD, AccountBase
from .test_history import HistoryBase


class ProfileTests(AccountBase):
    def patch(self, client, data, **extra):
        return client.patch("/api/auth/profile/", data, content_type="application/json", **extra)

    def test_guest_gets_401_and_no_private_data(self):
        self.make_account()
        response = Client().get("/api/auth/profile/")
        self.assertEqual(response.status_code, 401)
        self.assertNotIn("alice", response.content.decode())
        self.assertEqual(self.patch(Client(), {"display_name": "Nope"}).status_code, 401)

    def test_owner_sees_username_email_and_fallback_display_name(self):
        client, _ = self.signed_in()
        user = client.get("/api/auth/profile/").json()["user"]
        self.assertEqual((user["username"], user["email"], user["display_name"]), ("alice", "alice@example.com", "alice"))

    def test_edit_saves_normalizes_and_is_returned_everywhere(self):
        client, profile = self.signed_in()
        response = self.patch(client, {"display_name": "  Ali   the ① Great  "})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["user"]["display_name"], "Ali the 1 Great")  # NFKC + collapsed spaces
        profile.refresh_from_db()
        self.assertEqual(profile.display_name, "Ali the 1 Great")
        self.assertEqual(client.get("/api/auth/me/").json()["user"]["display_name"], "Ali the 1 Great")

    def test_change_persists_across_logout_and_login(self):
        client, _ = self.signed_in()
        self.patch(client, {"display_name": "Persistent Pat"})
        self.post(client, "/api/auth/logout/", {})
        self.assertEqual(client.get("/api/auth/profile/").status_code, 401)
        self.post(client, "/api/auth/login/", {"username": "alice", "password": PASSWORD})
        self.assertEqual(client.get("/api/auth/profile/").json()["user"]["display_name"], "Persistent Pat")

    def test_retrying_the_same_save_creates_no_duplicate_records(self):
        client, _ = self.signed_in()
        users, auth_users = User.objects.count(), get_user_model().objects.count()
        for _ in range(3):
            self.assertEqual(self.patch(client, {"display_name": "Same Name"}).status_code, 200)
        self.assertEqual(User.objects.count(), users)
        self.assertEqual(get_user_model().objects.count(), auth_users)

    def test_validation_errors_are_readable_and_nothing_is_saved(self):
        client, profile = self.signed_in()
        cases = {
            "": "Enter a display name.",
            "   ": "Enter a display name.",
            "A": "Display name must be 2-40 characters.",
            "x" * 41: "Display name must be 2-40 characters.",
            "bad\x00name": "Display name cannot contain control characters.",
            123: "Display name must be text.",
        }
        for value, message in cases.items():
            response = self.patch(client, {"display_name": value})
            self.assertEqual(response.status_code, 400, repr(value))
            self.assertEqual(response.json()["errors"]["display_name"], [message], repr(value))
        self.assertEqual(self.patch(client, {}).status_code, 400)
        profile.refresh_from_db()
        self.assertEqual(profile.display_name, "")

    def test_boundary_lengths_are_accepted(self):
        client, _ = self.signed_in()
        self.assertEqual(self.patch(client, {"display_name": "Al"}).status_code, 200)
        self.assertEqual(self.patch(client, {"display_name": "y" * 40}).status_code, 200)

    def test_markup_is_stored_as_plain_text(self):
        client, _ = self.signed_in()
        name = "<img src=x onerror=alert(1)>"
        self.assertEqual(self.patch(client, {"display_name": name}).json()["user"]["display_name"], name)
        self.assertEqual(client.get("/api/auth/profile/").headers["Content-Type"], "application/json")

    def test_cannot_edit_or_read_another_profile_by_sending_ids_or_usernames(self):
        alice, alice_profile = self.signed_in("alice", "alice@example.com")
        bob, bob_profile = self.signed_in("bobby", "bobby@example.com")
        self.patch(bob, {"display_name": "Bobby Private"})
        response = self.patch(alice, {"display_name": "Alice New", "id": bob_profile.pk, "username": "bobby", "email": "x@y.com"})
        self.assertEqual(response.status_code, 200)
        bob_profile.refresh_from_db()
        alice_profile.refresh_from_db()
        self.assertEqual(bob_profile.display_name, "Bobby Private")
        self.assertEqual((alice_profile.display_name, alice_profile.username, alice_profile.email),
                         ("Alice New", "alice", "alice@example.com"))
        self.assertEqual(alice.get(f"/api/auth/profile/?id={bob_profile.pk}").json()["user"]["username"], "alice")
        self.assertEqual(alice.get(f"/api/users/{bob_profile.pk}/").status_code, 404)

    def test_csrf_is_required_for_cookie_authenticated_updates(self):
        client, profile = self.signed_in()
        strict = Client(enforce_csrf_checks=True)
        strict.cookies = client.cookies
        self.assertEqual(self.patch(strict, {"display_name": "No Token"}).status_code, 403)
        token = strict.get("/api/auth/csrf/").json()["csrfToken"]
        ok = self.patch(strict, {"display_name": "With Token"}, HTTP_X_CSRFTOKEN=token)
        self.assertEqual(ok.status_code, 200)
        profile.refresh_from_db()
        self.assertEqual(profile.display_name, "With Token")

    def test_responses_never_include_password_data_or_other_emails(self):
        client, _ = self.signed_in()
        self.signed_in("bobby", "bobby@example.com")
        text = client.get("/api/auth/profile/").content.decode() + self.patch(client, {"display_name": "Safe Name"}).content.decode()
        for forbidden in ("pbkdf2", "password", "bobby@example.com", "sessionid"):
            self.assertNotIn(forbidden, text)

    def test_inactive_user_cannot_use_the_profile(self):
        client, profile = self.signed_in()
        profile.is_active = False
        profile.save()
        self.assertEqual(client.get("/api/auth/profile/").status_code, 401)

    def test_other_methods_are_refused(self):
        client, _ = self.signed_in()
        self.assertEqual(client.delete("/api/auth/profile/").status_code, 405)
        self.assertEqual(client.post("/api/auth/profile/", {}, content_type="application/json").status_code, 405)

    def test_existing_accounts_fall_back_to_their_username(self):
        profile = self.make_account("legacy", "legacy@example.com")
        self.assertEqual(profile.display_name, "")
        self.assertEqual(profile.shown_name, "legacy")


class MigrationBackfillTests(HistoryBase):
    def test_backfill_copies_title_and_snapshots_onto_old_rows(self):
        from .models import QuizResponse
        client, _ = self.signed_in()
        quiz = self.build_quiz(client, title="Old quiz")
        attempt = self.play(client, quiz, ["Paris", "false", "zero"])
        QuizAttempt.objects.filter(pk=attempt.pk).update(quiz_title="")
        QuizResponse.objects.filter(attempt=attempt).update(question_text="", question_type="", correct_answer_text="")
        migration = importlib.import_module("trivia.migrations.0009_history_and_profile")
        migration.backfill_snapshots(global_apps, None)
        attempt.refresh_from_db()
        self.assertEqual(attempt.quiz_title, "Old quiz")
        rows = {r.question_text: r.correct_answer_text for r in attempt.responses.all()}
        self.assertEqual(rows["Capital of France?"], "Paris")
        self.assertEqual(rows["The Earth is flat."], "False")
        self.assertIn("zero", rows["Water freezes at ___ degrees Celsius."])
