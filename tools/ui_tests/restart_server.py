"""Disposable browser restart harness; file database survives process replacement.

Only invoked by persistence.spec.js. This is SQLite integration evidence, never
MySQL/volume or production availability evidence.
"""
import os
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'src' / 'backend')]
os.environ['DJANGO_SETTINGS_MODULE'] = 'tools.ui_tests.settings'
import django
django.setup()
from django.conf import settings
from django.core.management import call_command
settings.ROOT_URLCONF = 'backend.urls'
call_command('migrate', verbosity=0, interactive=False)
call_command('runserver', '127.0.0.1:8766', use_reloader=False)
