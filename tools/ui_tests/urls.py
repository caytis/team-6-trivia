"""Test-only routes, never included by application or production settings."""
import os
from pathlib import Path
from tempfile import gettempdir

from django.conf import settings
from django.core import mail
from django.core.management import call_command
import json

from django.http import HttpResponse, HttpResponseForbidden, HttpResponseNotFound, JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_http_methods, require_POST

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
    getattr(mail, 'outbox', []).clear()
    return HttpResponse(status=204)


def _disposable_database():
    database = settings.DATABASES['default']
    location = Path(database['NAME']).resolve()
    expected = os.environ.get('TRIVIA_UI_TEST_DB')
    return (database['ENGINE'] == 'django.db.backends.sqlite3' and expected
            and location == Path(expected).resolve() and location.name == 'ui.sqlite3')


@csrf_exempt
@require_http_methods(['POST', 'DELETE'])
def change_quiz(request, pk):
    """Rename (POST {"title": ...}) or delete (DELETE) a quiz as the test harness.

    Quizzes can only be changed by their owner through the API (BUG-S4-002), so browser cases that need a
    quiz to change after someone played it use this route instead. Same disposable-database guard as reset.
    """
    if not _disposable_database():
        return HttpResponseForbidden('Not a disposable Playwright database.')
    from trivia.models import Quiz
    quiz = Quiz.objects.filter(pk=pk).first()
    if quiz is None:
        return HttpResponseNotFound('No such quiz.')
    if request.method == 'DELETE':
        quiz.delete()
    else:
        quiz.title = json.loads(request.body or '{}')['title']
        quiz.save(update_fields=['title'])
    return HttpResponse(status=204)


@require_GET
def mailbox(request):
    return JsonResponse({
        'messages': [message.body for message in getattr(mail, 'outbox', [])
                     if message.to == [request.GET.get('email')]],
    }, headers={'Cache-Control': 'no-store'})


urlpatterns = [path('__test__/reset/', reset_database), path('__test__/mailbox/', mailbox), path('__test__/quiz/<int:pk>/', change_quiz), *application_urls]
