"""Local container-only probe endpoint, deliberately outside product routing."""
import json
import threading
from socketserver import ThreadingMixIn
from wsgiref.simple_server import WSGIServer, WSGIRequestHandler, make_server
from django.core.wsgi import get_wsgi_application
from django.db import transaction
from django.db.models import F
from django.http import JsonResponse
from django.urls import path
from trivia.models import Answer, Player, TrueFalseQuestion
from trivia.scoreCalc import calculate_score

lock = threading.Lock()
active = 0
peak = 0


def answer(request):
    global active, peak
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)
    with lock:
        active += 1
        peak = max(peak, active)
    try:
        data = json.loads(request.body)
        with transaction.atomic():
            player = Player.objects.select_for_update().get(pk=data["player"])
            question = TrueFalseQuestion.objects.get(pk=data["question"])
            correct = question.is_correct(data["answer"])
            record, created = Answer.objects.get_or_create(
                player=player, question=question,
                defaults={"answer_text": str(data["answer"]), "is_correct": correct})
            if not created:
                return JsonResponse({"error": "duplicate submission"}, status=409)
            _, delta = calculate_score("prototype", correct=int(correct), wrong=int(not correct))
            Player.objects.filter(pk=player.pk).update(score=F("score") + delta)
        return JsonResponse({"record": record.pk, "correct": correct})
    finally:
        with lock:
            active -= 1


def stats(request):
    global peak
    with lock:
        observed = peak
        if request.GET.get("reset") == "1":
            peak = active
    return JsonResponse({"peak_inflight": observed})


urlpatterns = [path("answer", answer), path("stats", stats)]


class ThreadedServer(ThreadingMixIn, WSGIServer):
    daemon_threads = True
    request_queue_size = 128


class QuietHandler(WSGIRequestHandler):
    def log_message(self, *args):
        pass


def serve():
    make_server("127.0.0.1", 8765, get_wsgi_application(),
                server_class=ThreadedServer, handler_class=QuietHandler).serve_forever()
