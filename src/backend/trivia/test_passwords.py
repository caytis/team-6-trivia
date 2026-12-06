import re
from datetime import timedelta
from unittest.mock import patch

from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.core import mail
from django.test import Client, TestCase, override_settings

from .accounts import register_user
from .password_views import INVALID_LINK

OLD = "Zesty-Granite_58"
NEW = "Copper-Maple_746"
CHANGE = "/api/auth/password/change/"
REQUEST = "/api/auth/password/request/"
CHECK = "/api/auth/password/check/"
RESET = "/api/auth/password/reset/"


@override_settings(PASSWORD_RESET_ORIGIN="https://trivia.example.test")
class PasswordTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = register_user("mapreader", "mapreader@example.test", OLD)
        cls.other = register_user("trailguide", "trailguide@example.test", OLD)

    def post(self, url, data, client=None, **headers):
        return (client or self.client).post(url, data, content_type="application/json", **headers)

    def change(self, current=OLD, password=NEW, confirm=NEW, **fields):
        return self.post(CHANGE, dict(current_password=current, password=password, password_confirm=confirm, **fields))

    def request_link(self, email=None, **headers):
        return self.post(REQUEST, {"email": email or self.owner.email}, **headers)

    def link(self):
        uid, token = re.search(r"https://trivia\.example\.test/reset-password\.html#([^/\s]+)/([^\s]+)",
                               mail.outbox[-1].body).groups()
        return {"uid": uid, "token": token}

    def reset(self, link, password=NEW, confirm=NEW, client=None):
        return self.post(RESET, dict(link, password=password, password_confirm=confirm), client)

    def sign_in(self, password, expected_status):
        result = self.post("/api/auth/login/", {"username": self.owner.username, "password": password}, Client())
        self.assertEqual(result.status_code, expected_status)

    def unchanged(self):
        user = self.owner.auth_user
        old_hash = user.password
        user.refresh_from_db()
        self.assertEqual(user.password, old_hash)

    def test_TC_PW_BE_001_wrong_current_password_preserves_hash(self):
        self.client.force_login(self.owner.auth_user)
        response = self.change(current="wrong")
        self.assertIn("current_password", response.json()["errors"])
        self.unchanged()

    def test_TC_PW_BE_002_guests_and_cross_account_credentials_cannot_change_target(self):
        self.assertEqual(self.change().status_code, 401)
        self.client.force_login(self.other.auth_user)
        response = self.change(user_id=self.owner.pk)
        self.assertEqual(response.status_code, 200)
        self.unchanged()
        self.other.auth_user.refresh_from_db()
        self.assertTrue(self.other.auth_user.check_password(NEW))

    def test_TC_PW_BE_003_policy_mismatch_and_same_password_preserve_hash(self):
        self.client.force_login(self.owner.auth_user)
        for password, confirm, error_field in [
            ("", "", "password"), ("12345678", "12345678", "password"),
            ("x" * 129, "x" * 129, "password"), ("mapreader", "mapreader", "password"),
            ("password", "password", "password"), (NEW, "different", "password_confirm"),
            (OLD, OLD, "password"),
        ]:
            with self.subTest(field=error_field):
                response = self.change(password=password, confirm=confirm)
                self.assertEqual(response.status_code, 400)
                self.assertIn(error_field, response.json()["errors"])
                self.unchanged()

    def test_TC_PW_BE_004_change_rotates_current_session_and_invalidates_others(self):
        self.client.force_login(self.owner.auth_user)
        previous_key = self.client.session.session_key
        other_session = Client()
        other_session.force_login(self.owner.auth_user)
        self.assertEqual(self.change().status_code, 200)
        self.assertNotEqual(self.client.session.session_key, previous_key)
        self.assertTrue(self.client.get("/api/auth/me/").json()["authenticated"])
        self.assertFalse(other_session.get("/api/auth/me/").json()["authenticated"])
        self.sign_in(OLD, 400)
        self.sign_in(NEW, 200)
        self.owner.refresh_from_db()
        self.assertEqual(self.owner.password_hash, "")

    def test_TC_PW_BE_005_confirmation_matches_and_only_known_account_receives_mail(self):
        known = self.request_link("  MAPREADER@EXAMPLE.TEST  ")
        unknown = self.request_link("unknown@example.test")
        self.assertEqual(known.status_code, 200)
        self.assertEqual(known.content, unknown.content)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [self.owner.email])
        self.assertNotIn(self.link()["token"], known.content.decode())
        self.assertIn("no-store", known["Cache-Control"])

    def test_TC_PW_BE_006_invalid_expired_and_reused_links(self):
        now = default_token_generator._now()
        with patch.object(default_token_generator, "_now", return_value=now - timedelta(seconds=settings.PASSWORD_RESET_TIMEOUT + 1)):
            self.request_link()
        expired = self.link()
        self.request_link()
        valid = self.link()
        for link in (dict(valid, token="malformed"), dict(valid, uid="AAAA"), expired):
            self.assertEqual(self.post(CHECK, link).json(), {"detail": INVALID_LINK})
            self.assertEqual(self.reset(link).status_code, 400)
        self.assertEqual(self.post(CHECK, valid).json(), {"valid": True})
        self.assertEqual(self.reset(valid).status_code, 200)
        self.assertEqual(self.post(CHECK, valid).json(), {"detail": INVALID_LINK})
        self.assertEqual(self.reset(valid).status_code, 400)

    def test_TC_PW_BE_007_reset_policy_and_success_invalidate_sessions_without_sign_in(self):
        existing = Client()
        existing.force_login(self.owner.auth_user)
        self.request_link()
        link = self.link()
        self.assertIn("password", self.reset(link, "12345678", "12345678").json()["errors"])
        self.assertIn("password_confirm", self.reset(link, NEW, "wrong").json()["errors"])
        self.unchanged()
        self.assertEqual(self.reset(link).status_code, 200)
        self.assertFalse(self.client.get("/api/auth/me/").json()["authenticated"])
        self.assertFalse(existing.get("/api/auth/me/").json()["authenticated"])
        self.sign_in(OLD, 400)
        self.sign_in(NEW, 200)

    def test_TC_PW_BE_008_csrf_required_on_each_write_and_link_check(self):
        client = Client(enforce_csrf_checks=True)
        for url in (CHANGE, REQUEST, CHECK, RESET):
            self.assertEqual(self.post(url, {}, client).status_code, 403)
        csrf = client.get("/api/auth/csrf/").json()["csrfToken"]
        response = self.post(REQUEST, {"email": self.owner.email}, client, HTTP_X_CSRFTOKEN=csrf)
        self.assertEqual(response.status_code, 200)

    def test_TC_PW_BE_009_limits_by_email_and_ip_with_generic_confirmation(self):
        expected = self.request_link().content
        for index in range(9):
            self.assertEqual(self.request_link(REMOTE_ADDR=f"192.0.2.{index}").content, expected)
        self.assertEqual(len(mail.outbox), 3)
        for index in range(10):
            self.assertEqual(self.request_link(f"unknown-{index}@example.test", REMOTE_ADDR="192.0.2.50").content, expected)
        self.assertEqual(self.request_link(self.other.email, REMOTE_ADDR="192.0.2.50").content, expected)
        self.assertEqual(len(mail.outbox), 3)

    def test_TC_PW_BE_010_inactive_accounts_and_mail_failure_do_not_disclose_details(self):
        self.other.is_active = False
        self.other.save(update_fields=["is_active"])
        inactive = self.request_link(self.other.email)
        self.assertFalse(mail.outbox)
        with patch("trivia.password_views.send_mail", side_effect=OSError("sensitive SMTP detail")):
            with self.assertLogs("trivia.password_views", level="WARNING") as logs:
                failed = self.request_link()
        self.assertEqual(inactive.content, failed.content)
        self.assertEqual(logs.output, ["WARNING:trivia.password_views:Password recovery email delivery failed."])

    def test_TC_PW_BE_011_recover_unusable_legacy_linked_credential(self):
        self.owner.auth_user.set_unusable_password()
        self.owner.auth_user.save(update_fields=["password"])
        self.request_link()
        self.assertEqual(self.reset(self.link()).status_code, 200)
        self.sign_in(NEW, 200)
