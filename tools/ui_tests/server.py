"""Run the real Django app on a fresh temporary database; never touch MySQL."""
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'src' / 'backend')]

if __name__ == '__main__':
    with TemporaryDirectory(prefix='trivia-playwright-') as temporary:
        os.environ['DJANGO_SETTINGS_MODULE'] = 'tools.ui_tests.settings'
        os.environ['TRIVIA_UI_TEST_DB'] = str(Path(temporary) / 'ui.sqlite3')
        import django
        django.setup()
        from django.core.management import call_command
        call_command('migrate', verbosity=0, interactive=False)
        call_command('runserver', '127.0.0.1:8765', use_reloader=False)
