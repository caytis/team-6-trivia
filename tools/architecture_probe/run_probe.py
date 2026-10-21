"""Run three baseline/load pairs over real HTTP and verify stored data."""
import concurrent.futures
import datetime
import hashlib
import json
import os
import platform
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path
import django

django.setup()
from django.core.management import call_command
from django.db import connection
from django.db.models import Count
from trivia.models import Answer, Category, GameSession, Player, Quiz, TrueFalseQuestion, User
from metrics import assess

URL = "http://127.0.0.1:8765"


def request_json(path, payload=None):
    encoded = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(URL+path, data=encoded, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=15) as response:
        return json.load(response)


def scenario(clients, repeat, questions):
    players = []
    for i in range(clients):
        user = User.objects.create(username=f"probe-{repeat}-{clients}-{i}",
                                   email=f"probe-{repeat}-{clients}-{i}@example.invalid",
                                   password_hash="unusable-prototype-password")
        session = GameSession.objects.create(host=user, game_mode="architecture-probe")
        players.append(Player.objects.create(session=session, user=user).pk)
    request_json("/stats?reset=1")
    barrier = threading.Barrier(clients)

    def worker(player):
        samples, errors = [], []
        barrier.wait(timeout=30)
        for question in questions:
            start = time.perf_counter()
            try:
                response = request_json("/answer", {"player": player, "question": question, "answer": True})
                if not response.get("correct"):
                    errors.append("unexpected incorrect response")
            except Exception as exc:
                errors.append(f"{type(exc).__name__}: {exc}")
            samples.append((time.perf_counter()-start)*1000)
        return samples, errors

    started = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=clients) as pool:
        observations = list(pool.map(worker, players))
    elapsed = time.perf_counter()-started
    latencies = [v for times, _ in observations for v in times]
    errors = [e for _, errors in observations for e in errors]
    answers = Answer.objects.filter(player_id__in=players)
    duplicates = answers.values("player_id", "question_id").annotate(n=Count("id")).filter(n__gt=1).count()
    sample = dict(latencies_ms=latencies, errors=len(errors), error_details=errors,
                  expected=clients*len(questions), actual=answers.count(), duplicates=duplicates,
                  scores_correct=(not Player.objects.filter(pk__in=players).exclude(score=len(questions)).exists()
                                  and not answers.filter(is_correct=False).exists()),
                  peak_inflight=request_json("/stats")["peak_inflight"], clients=clients)
    result = dict(repeat=repeat, elapsed_s=round(elapsed, 4), requests_per_s=round(len(latencies)/elapsed, 2),
                  **sample, **assess(sample))
    print(json.dumps({k:v for k,v in result.items() if k not in ["latencies_ms", "error_details"]}))
    return result


def main():
    call_command("migrate", interactive=False, verbosity=0)
    call_command("check", verbosity=0)
    with connection.cursor() as cur:
        cur.execute("SELECT VERSION(), @@max_connections, @@transaction_isolation")
        mysql, max_connections, isolation = cur.fetchone()
    category = Category.objects.create(name="Architecture probe", description="Disposable fixture")
    quiz = Quiz.objects.create(category=category, title="Prototype only")
    questions = [TrueFalseQuestion.objects.create(quiz=quiz, text=f"Probe question {i}",
                  question_type="TRUE_FALSE", difficulty="EASY", correct_answer=True).pk for i in range(5)]
    server = subprocess.Popen([sys.executable, "-c", "import django; django.setup(); from probe_server import serve; serve()"])
    try:
        for _ in range(100):
            try:
                request_json("/stats")
                break
            except Exception:
                if server.poll() is not None:
                    raise RuntimeError("Prototype HTTP server failed to start")
                time.sleep(.1)
        else:
            raise RuntimeError("Prototype HTTP server timed out")
        request_json("/stats")  # readiness is excluded from measurements
        results = [scenario(clients, repeat, questions) for repeat in range(1, 4) for clients in [1, 50]]
        source_hashes = {str(p):hashlib.sha256(p.read_bytes()).hexdigest()
                         for p in [Path('/app/backend/trivia/models.py'), Path('/app/backend/trivia/scoreCalc.py')]}
        report = dict(recorded_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                      python=platform.python_version(), django=django.get_version(), mysql=mysql,
                      mysql_max_connections=max_connections, transaction_isolation=isolation,
                      platform=platform.platform(), cpu_count=os.cpu_count(),
                      packages=subprocess.check_output([sys.executable,"-m","pip","freeze"],text=True).splitlines(),
                      source_sha256=source_hashes, provisional=True, scenarios=results,
                      passed=all(r["passed"] for r in results))
        path = Path(os.environ.get("PROBE_OUTPUT", "/results/latest.json"))
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(report, indent=2)+"\n")
        print("PROTOTYPE_REPORT", path, "PASS" if report["passed"] else "FAIL")
        return 0 if report["passed"] else 1
    finally:
        server.terminate()
        server.wait(timeout=10)


if __name__ == "__main__":
    raise SystemExit(main())
