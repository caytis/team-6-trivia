"""Test-only routes, never included by application or production settings."""
import os
from pathlib import Path
from tempfile import gettempdir

from django.conf import settings
from django.core.management import call_command
from django.http import HttpResponse, HttpResponseForbidden
from django.urls import path
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from backend.urls import urlpatterns as application_urls


@csrf_exempt
@require_POST
def reset_database(request):
    database = settings.DATABASES['default']
    location = Path(database['NAME']).resolve()
    # Refuse to flush anything except the launcher's disposable SQLite file.
    expected = os.environ.get('TRIVIA_UI_TEST_DB')
    if (database['ENGINE'] != 'django.db.backends.sqlite3'
            or not expected or location != Path(expected).resolve()
            or location.parent.parent != Path(gettempdir()).resolve()
            or not location.parent.name.startswith('trivia-playwright-')
            or location.name != 'ui.sqlite3'):
        return HttpResponseForbidden('Not a disposable Playwright database.')
    call_command('flush', verbosity=0, interactive=False)
    return HttpResponse(status=204)


urlpatterns = [path('__test__/reset/', reset_database), *application_urls]
