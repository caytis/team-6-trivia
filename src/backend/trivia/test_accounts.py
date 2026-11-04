"""Accounts story (Backlog User Story 1): registration, sign in, sessions, CSRF, authorization."""
import importlib

from django.apps import apps as global_apps
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
from django.test import Client, TestCase

from .models import Category, GameResult, GameSession, Quiz, User

PASSWORD = "Sturdy-pass-92"
AuthUser = get_user_model()


def register_payload(**overrides):
    data = {"username": "Alice", "email": "Alice@Example.com", "password": PASSWORD, "password_confirm": PASSWORD}
    data.update(overrides)
    return data


class AccountBase(TestCase):
    def post(self, client, path, data):
        return client.post(path, data, content_type="application/json")

    def make_account(self, username="alice", email="alice@example.com", password=PASSWORD):
        from .accounts import register_user

        return register_user(username, email, password)

    def signed_in(self, username="alice", email="alice@example.com"):
        profile = self.make_account(username, email)
        client = Client()
        self.assertEqual(self.post(client, "/api/auth/login/", {"username": username, "password": PASSWORD}).status_code, 200)
        return client, profile


class RegistrationTests(AccountBase):
    def test_register_creates_linked_account_and_signs_in(self):
        client = Client()
        response = self.post(client, "/api/auth/register/", register_payload())
        self.assertEqual(response.status_code, 201)
        body = response.json()
        self.assertEqual(body["user"]["username"], "Alice")
        self.assertEqual(body["user"]["email"], "alice@example.com")
        self.assertTrue(self.post(client, "/api/auth/login/", {"username": "alice", "password": PASSWORD}).json()["authenticated"])
        self.assertEqual(client.get("/api/auth/me/").json()["user"]["username"], "Alice")
        profile = User.objects.get(username="Alice")
        self.assertEqual(profile.auth_user.username, "Alice")

    def test_password_is_hashed_and_never_returned(self):
        client = Client()
        response = self.post(client, "/api/auth/register/", register_payload())
        auth_user = AuthUser.objects.get(username="Alice")
        self.assertNotEqual(auth_user.password, PASSWORD)
        self.assertTrue(auth_user.password.startswith(("pbkdf2_", "argon2", "bcrypt", "scrypt")))
        self.assertTrue(auth_user.check_password(PASSWORD))
        self.assertEqual(User.objects.get(username="Alice").password_hash, "")
        text = response.content.decode() + client.get("/api/auth/me/").content.decode()
        self.assertNotIn(PASSWORD, text)
        self.assertNotIn("pbkdf2", text)
        self.assertNotIn("password", text.lower().replace("passwords", ""))

    def test_username_and_email_are_normalized(self):
        self.post(Client(), "/api/auth/register/", register_payload(username="  Bob  ", email="  BOB@Example.COM "))
        profile = User.objects.get(username="Bob")
        self.assertEqual(profile.email, "bob@example.com")

    def test_duplicate_username_ignores_case(self):
        self.make_account()
        response = self.post(Client(), "/api/auth/register/", register_payload(username="ALICE", email="other@example.com"))
        self.assertEqual(response.status_code, 400)
        self.assertIn("username", response.json()["errors"])
        self.assertEqual(User.objects.count(), 1)

    def test_duplicate_email_ignores_case(self):
        self.make_account()
        response = self.post(Client(), "/api/auth/register/", register_payload(username="other", email="ALICE@example.com"))
        self.assertEqual(response.status_code, 400)
        self.assertIn("email", response.json()["errors"])

    def test_retry_of_same_request_does_not_create_second_account(self):
        self.post(Client(), "/api/auth/register/", register_payload())
        second = self.post(Client(), "/api/auth/register/", register_payload())
        self.assertEqual(second.status_code, 400)
        self.assertEqual(User.objects.count(), 1)
        self.assertEqual(AuthUser.objects.count(), 1)

    def test_field_errors_are_readable_and_per_field(self):
        response = self.post(
            Client(), "/api/auth/register/",
            register_payload(username="a!", email="not-an-email", password="12345678", password_confirm="different"),
        )
        errors = response.json()["errors"]
        self.assertEqual(response.status_code, 400)
        for field in ("username", "email", "password", "password_confirm"):
            self.assertTrue(errors[field] and all(isinstance(m, str) and m for m in errors[field]), field)
        self.assertEqual(User.objects.count(), 0)

    def test_password_policy(self):
        for bad in ("short1", "password", "12345678", "alice1234"):
            response = self.post(Client(), "/api/auth/register/", register_payload(password=bad, password_confirm=bad))
            self.assertEqual(response.status_code, 400, bad)
            self.assertIn("password", response.json()["errors"], bad)
        too_long = "aB3$" * 40
        response = self.post(Client(), "/api/auth/register/", register_payload(password=too_long, password_confirm=too_long))
        self.assertIn("password", response.json()["errors"])

    def test_username_length_boundaries(self):
        ok = self.post(Client(), "/api/auth/register/", register_payload(username="abc", email="a@example.com"))
        self.assertEqual(ok.status_code, 201)
        for name in ("ab", "x" * 31):
            r = self.post(Client(), "/api/auth/register/", register_payload(username=name, email="b@example.com"))
            self.assertEqual(r.status_code, 400, name)

    def test_malformed_body_is_rejected(self):
        response = Client().post("/api/auth/register/", "[1,2]", content_type="application/json")
        self.assertEqual(response.status_code, 400)
        response = Client().post("/api/auth/register/", "{bad", content_type="application/json")
        self.assertEqual(response.status_code, 400)


class LoginTests(AccountBase):
    def test_login_by_username_or_email(self):
        self.make_account()
        for ident in ("alice", "ALICE", "alice@example.com"):
            self.assertEqual(self.post(Client(), "/api/auth/login/", {"username": ident, "password": PASSWORD}).status_code, 200, ident)

    def test_failed_login_is_generic(self):
        self.make_account()
        wrong = self.post(Client(), "/api/auth/login/", {"username": "alice", "password": "nope-nope-1"})
        unknown = self.post(Client(), "/api/auth/login/", {"username": "ghost", "password": "nope-nope-1"})
        self.assertEqual(wrong.status_code, 400)
        self.assertEqual(wrong.json(), unknown.json())
        self.assertFalse(Client().get("/api/auth/me/").json()["authenticated"])

    def test_non_string_credentials_do_not_crash(self):
        r = self.post(Client(), "/api/auth/login/", {"username": ["a"], "password": {"x": 1}})
        self.assertEqual(r.status_code, 400)

    def test_inactive_auth_user_cannot_sign_in(self):
        profile = self.make_account()
        AuthUser.objects.filter(pk=profile.auth_user_id).update(is_active=False)
        r = self.post(Client(), "/api/auth/login/", {"username": "alice", "password": PASSWORD})
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.json()["detail"], "Incorrect username or password.")

    def test_inactive_profile_cannot_sign_in(self):
        profile = self.make_account()
        User.objects.filter(pk=profile.pk).update(is_active=False)
        r = self.post(Client(), "/api/auth/login/", {"username": "alice", "password": PASSWORD})
        self.assertEqual(r.status_code, 400)

    def test_session_continues_across_requests(self):
        client, _ = self.signed_in()
        for _ in range(3):
            self.assertTrue(client.get("/api/auth/me/").json()["authenticated"])

    def test_deactivated_while_signed_in_loses_access(self):
        client, profile = self.signed_in()
        AuthUser.objects.filter(pk=profile.auth_user_id).update(is_active=False)
        self.assertFalse(client.get("/api/auth/me/").json()["authenticated"])
        self.assertIn(client.get("/api/users/").status_code, (401, 403))


class LogoutTests(AccountBase):
    def test_logout_invalidates_session_server_side(self):
        client, _ = self.signed_in()
        old_cookie = client.cookies["sessionid"].value
        self.assertEqual(self.post(client, "/api/auth/logout/", {}).status_code, 200)
        self.assertFalse(client.get("/api/auth/me/").json()["authenticated"])
        self.assertIn(client.get("/api/users/").status_code, (401, 403))
        # Replaying the old session cookie in a fresh client must not work either.
        replay = Client()
        replay.cookies["sessionid"] = old_cookie
        self.assertFalse(replay.get("/api/auth/me/").json()["authenticated"])


class CsrfTests(AccountBase):
    def test_auth_posts_require_csrf_token(self):
        client = Client(enforce_csrf_checks=True)
        for path, data in (
            ("/api/auth/register/", register_payload()),
            ("/api/auth/login/", {"username": "a", "password": "b"}),
            ("/api/auth/logout/", {}),
        ):
            self.assertEqual(self.post(client, path, data).status_code, 403, path)
        self.assertEqual(User.objects.count(), 0)

    def test_csrf_token_allows_register_and_logout(self):
        client = Client(enforce_csrf_checks=True)
        token = client.get("/api/auth/csrf/").json()["csrfToken"]
        r = client.post("/api/auth/register/", register_payload(), content_type="application/json", HTTP_X_CSRFTOKEN=token)
        self.assertEqual(r.status_code, 201)
        token = client.cookies["csrftoken"].value
        r = client.post("/api/auth/logout/", {}, content_type="application/json", HTTP_X_CSRFTOKEN=token)
        self.assertEqual(r.status_code, 200)

    def test_cookie_authenticated_api_write_requires_csrf(self):
        client, _ = self.signed_in()
        client.handler.enforce_csrf_checks = True
        r = client.post("/api/categories/", {"name": "X", "description": "d"}, content_type="application/json")
        self.assertEqual(r.status_code, 403)
        self.assertEqual(Category.objects.count(), 0)
        token = client.get("/api/auth/csrf/").json()["csrfToken"]
        r = client.post("/api/categories/", {"name": "X", "description": "d"}, content_type="application/json", HTTP_X_CSRFTOKEN=token)
        self.assertEqual(r.status_code, 201)

    def test_get_does_not_change_state(self):
        client, _ = self.signed_in()
        self.assertEqual(client.get("/api/auth/logout/").status_code, 405)
        self.assertTrue(client.get("/api/auth/me/").json()["authenticated"])


class AuthorizationTests(AccountBase):
    def setUp(self):
        self.alice_client, self.alice = self.signed_in("alice", "alice@example.com")
        self.bob = self.make_account("bob", "bob@example.com")
        quiz = Quiz.objects.create(category=Category.objects.create(name="C", description="d"), title="Q")
        self.session = GameSession.objects.create(host=self.alice, quiz=quiz)

    def test_guest_cannot_read_users_or_results(self):
        guest = Client()
        for path in ("/api/users/", f"/api/users/{self.alice.id}/", "/api/game-results/", "/api/players/"):
            self.assertIn(guest.get(path).status_code, (401, 403), path)

    def test_user_sees_only_self(self):
        data = self.alice_client.get("/api/users/").json()
        rows = data["results"] if isinstance(data, dict) and "results" in data else data
        self.assertEqual([r["username"] for r in rows], ["alice"])
        self.assertEqual(self.alice_client.get(f"/api/users/{self.bob.id}/").status_code, 404)

    def test_user_cannot_read_other_users_results(self):
        GameResult.objects.create(user=self.bob, session=self.session, score=99)
        mine = GameResult.objects.create(user=self.alice, session=self.session, score=5)
        data = self.alice_client.get("/api/game-results/").json()
        rows = data["results"] if isinstance(data, dict) and "results" in data else data
        self.assertEqual([r["id"] for r in rows], [mine.id])


class GuestStillWorksTests(AccountBase):
    def test_guest_can_browse_catalog_and_pages(self):
        guest = Client()
        self.assertEqual(guest.get("/api/categories/").status_code, 200)
        self.assertEqual(guest.get("/api/quizzes/").status_code, 200)
        self.assertEqual(guest.get("/api/auth/me/").json(), {"authenticated": False})


class BackfillMigrationTests(TestCase):
    def test_existing_users_get_auth_accounts_and_keep_ids(self):
        mod = importlib.import_module("trivia.migrations.0006_user_auth_link")
        legacy = User.objects.create(username="old", email="old@example.com", password_hash=make_password("Legacy-pass-1"))
        broken = User.objects.create(username="plain", email="plain@example.com", password_hash="plaintext")
        AuthUser.objects.create_user("old2", password="x-y-z-12345")
        clash = User.objects.create(username="OLD2", email="clash@example.com", password_hash="x", is_active=False)
        ids = (legacy.id, broken.id, clash.id)
        mod.backfill_auth_users(global_apps, None)
        for obj in (legacy, broken, clash):
            obj.refresh_from_db()
        self.assertEqual((legacy.id, broken.id, clash.id), ids)
        self.assertTrue(legacy.auth_user.check_password("Legacy-pass-1"))
        self.assertEqual(legacy.password_hash, "")
        self.assertFalse(broken.auth_user.has_usable_password())
        self.assertNotEqual(clash.auth_user.username.lower(), "old2")
        self.assertFalse(clash.auth_user.is_active)
        self.assertNotEqual(AuthUser.objects.get(username="old2").pk, clash.auth_user_id)
