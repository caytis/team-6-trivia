"""Disposable SQLite settings used only by the Playwright server launcher."""
import os
from backend.settings import *  # noqa: F403

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': os.environ['TRIVIA_UI_TEST_DB'],
    }
}
FRONTEND_DIR = BASE_DIR.parent / 'frontend'  # noqa: F405
ROOT_URLCONF = 'tools.ui_tests.urls'
EMAIL_BACKEND = 'django.core.mail.backends.locmem.EmailBackend'
PASSWORD_RESET_ORIGIN = 'http://127.0.0.1:8765'
