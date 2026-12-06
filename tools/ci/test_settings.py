"""Behavior checks for environment-specific configuration (no MySQL required)."""
import os
from pathlib import Path
import subprocess
import sys
import unittest
import json

ROOT = Path(__file__).resolve().parents[2]


class DatabaseSettingsTests(unittest.TestCase):
    def test_ci_mysql_does_not_fall_back_to_sqlite_for_test_command(self):
        result = subprocess.run(
            [sys.executable, '-c',
             "import sys; sys.argv=['manage.py','test']; "
             "from backend.ci_mysql_settings import DATABASES; "
             "print(DATABASES['default']['ENGINE'])"],
            cwd=ROOT / 'src/backend', capture_output=True, text=True,
            env={**os.environ, 'DB_NAME': 'ci', 'DB_USER': 'ci',
                 'DB_PASSWORD': 'ci-only', 'DB_HOST': '127.0.0.1'},
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), 'django.db.backends.mysql')


class ProductionSettingsTests(unittest.TestCase):
    def run_settings(self, remove=None, updates=None):
        env = {**os.environ, 'DJANGO_SECRET_KEY': 'test-only-' * 8,
               'DJANGO_ALLOWED_HOSTS': 'trivia.example.com',
               'DJANGO_CSRF_TRUSTED_ORIGINS': 'https://trivia.example.com',
               'PASSWORD_RESET_ORIGIN': 'https://trivia.example.com',
               'SMTP_HOST': 'smtp.example.com', 'SMTP_USERNAME': 'test',
               'SMTP_PASSWORD': 'test-only', 'SMTP_FROM_EMAIL': 'test@example.com',
               'DB_NAME': 'trivia', 'DB_USER': 'trivia',
               'DB_PASSWORD': 'not-a-production-secret', 'DB_HOST': 'db'}
        if remove:
            env.pop(remove, None)
        env.update(updates or {})
        return subprocess.run(
            [sys.executable, '-c',
             "import json; from backend import production_settings as s; "
             "print(json.dumps([s.DEBUG,s.SESSION_COOKIE_SECURE,s.CSRF_COOKIE_SECURE,s.DATABASES['default']['ENGINE']]))"],
            cwd=ROOT / 'src/backend', env=env, capture_output=True, text=True)

    def test_production_rejects_missing_configuration(self):
        for variable in ['DJANGO_SECRET_KEY', 'DJANGO_ALLOWED_HOSTS',
                         'DJANGO_CSRF_TRUSTED_ORIGINS', 'DB_PASSWORD', 'DB_HOST',
                         'PASSWORD_RESET_ORIGIN', 'SMTP_HOST', 'SMTP_USERNAME', 'SMTP_PASSWORD', 'SMTP_FROM_EMAIL']:
            with self.subTest(variable=variable):
                result = self.run_settings(remove=variable)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(variable, result.stderr)

    def test_production_enforces_security_and_mysql(self):
        result = self.run_settings()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), [False, True, True, 'django.db.backends.mysql'])

    def test_azure_email_does_not_require_smtp_credentials(self):
        result = self.run_settings(updates={
            'EMAIL_PROVIDER': 'azure',
            'AZURE_EMAIL_ENDPOINT': 'https://trivia.communication.azure.com',
            'AZURE_EMAIL_FROM': 'DoNotReply@example.azurecomm.net',
            'SMTP_HOST': '', 'SMTP_USERNAME': '', 'SMTP_PASSWORD': '', 'SMTP_FROM_EMAIL': '',
        })
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_azure_email_requires_its_endpoint_and_sender(self):
        for name in ['AZURE_EMAIL_ENDPOINT', 'AZURE_EMAIL_FROM']:
            result = self.run_settings(updates={
                'EMAIL_PROVIDER': 'azure', 'AZURE_EMAIL_ENDPOINT': 'https://trivia.communication.azure.com',
                'AZURE_EMAIL_FROM': 'DoNotReply@example.azurecomm.net', name: '',
            })
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(name, result.stderr)

    def test_unknown_email_provider_is_rejected(self):
        result = self.run_settings(updates={'EMAIL_PROVIDER': 'typo'})
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('EMAIL_PROVIDER', result.stderr)

    def test_rejects_wildcard_malformed_hosts_and_non_origin_urls(self):
        for name, value in [
            ('PASSWORD_RESET_ORIGIN', 'http://trivia.example.com'),
            ('PASSWORD_RESET_ORIGIN', 'https://other.example.com'),
            ('DJANGO_ALLOWED_HOSTS', '.example.com'),
            ('DJANGO_ALLOWED_HOSTS', 'bad host.example.com'),
            ('DJANGO_ALLOWED_HOSTS', 'example.com:443'),
            ('DJANGO_CSRF_TRUSTED_ORIGINS', 'https://user@example.com'),
            ('DJANGO_CSRF_TRUSTED_ORIGINS', 'https://example.com/path'),
            ('DJANGO_CSRF_TRUSTED_ORIGINS', 'https://example.com?query=value'),
        ]:
            with self.subTest(value=value):
                result = self.run_settings(updates={name: value})
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(name, result.stderr)


if __name__ == '__main__':
    unittest.main()
