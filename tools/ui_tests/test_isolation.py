"""Safety checks for the test-only database reset boundary."""
import os
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]


class HarnessIsolationTests(unittest.TestCase):
    def run_probe(self, code):
        result = subprocess.run(
            [sys.executable, '-c',
             "import sys; sys.path.insert(0, 'src/backend'); "
             "import django; django.setup();\n" + code],
            cwd=ROOT, capture_output=True, text=True,
            env={**os.environ, 'DJANGO_SETTINGS_MODULE': 'backend.build_settings'},
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_application_urls_do_not_expose_reset(self):
        self.run_probe("""
from django.urls import resolve, Resolver404
for urlconf in ['backend.urls', 'backend.production_urls']:
    try:
        resolve('/__test__/reset/', urlconf=urlconf)
    except Resolver404:
        pass
    else:
        raise AssertionError(f'{urlconf} exposes test reset route')
    try:
        resolve('/__test__/quiz/1/', urlconf=urlconf)
    except Resolver404:
        pass
    else:
        raise AssertionError(f'{urlconf} exposes test quiz route')
""")

    def test_reset_requires_post(self):
        self.run_probe("""
from django.test import RequestFactory
from tools.ui_tests.urls import reset_database
assert reset_database(RequestFactory().get('/__test__/reset/')).status_code == 405
""")

    def test_reset_refuses_other_databases_without_touching_files(self):
        self.run_probe("""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from django.conf import settings
from django.test import RequestFactory
from tools.ui_tests.urls import reset_database
for prefix, engine, mismatch in [
    ('ordinary-database-', 'django.db.backends.sqlite3', False),
    ('trivia-playwright-', 'django.db.backends.mysql', False),
    ('trivia-playwright-', 'django.db.backends.sqlite3', True),
]:
    with TemporaryDirectory(prefix=prefix) as temporary:
        location = Path(temporary) / 'ui.sqlite3'
        location.write_text('retain this file')
        expected = str(location) + ('.other' if mismatch else '')
        database = {'default': {'ENGINE': engine, 'NAME': str(location)}}
        with patch.object(settings, 'DATABASES', database), patch.dict(os.environ, {'TRIVIA_UI_TEST_DB': expected}):
            response = reset_database(RequestFactory().post('/__test__/reset/'))
        assert response.status_code == 403
        assert location.read_text() == 'retain this file'
""")

    def test_quiz_change_route_refuses_other_databases(self):
        self.run_probe("""
import os
from django.test import RequestFactory
os.environ.pop('TRIVIA_UI_TEST_DB', None)
from tools.ui_tests.urls import change_quiz
assert change_quiz(RequestFactory().delete('/__test__/quiz/1/'), 1).status_code == 403
""")
