# TRIVIA-23 - Early architecture prototype test strategy

## 1. Purpose and requirements

This Sprint 2 prototype tests an architectural assumption before the complete game exists: a Django HTTP handler can read question data and persist concurrent players' answers and scores through the existing Django ORM models into MySQL 8.4. It follows the professor's explanation at 20:42-23:50 in `Sprint-1-transcript.docx` and Testing feedback item 1 in `sprint-1-grade.docx` (LocalUVU parent folder).

References: [whole-system architecture](../../Architecture%20Diagram%20Guide.md), application/ORM/data interactions in sections 2-4 and NFR risks in section 6; `docs/SRS.pdf` section 4 (next-question latency under 1 second under normal load; 50 simultaneous players without lag). TRIVIA-18 owns clarified NFR conditions, TRIVIA-20 the full NFR mapping, and TRIVIA-12 broader Sprint 2 testing.

The test conditions below are provisional engineering criteria, not a claim that the team or professor has approved a final definition of normal load or lag. The professor's parallel-server/database example motivates early tests; it does not require extra servers/databases for this design.

## 2. Smallest useful prototype

An isolated HTTP route outside the product URL configuration loads a real `TrueFalseQuestion`, evaluates a submitted answer with its model method, creates an `Answer` linked to a real `Player`, and updates that player's score using the existing `calculate_score` function. The write is transactional and serializes updates for the individual player. Requests exercise Django WSGI, ORM relationships, connections, transactions and MySQL writes; they do not return a canned success value.

The probe uses its own minimal Django settings, threaded WSGI server and disposable MySQL database. It excludes admin, the legacy CLI and product tests that still depend on `UserAnswer`; this exclusion does not repair or validate those components. The prototype adds no route to the product and changes no production model, migration, endpoint or dependency file.

## 3. Environment and isolation

- Windows host with Docker Desktop Linux containers; exact executed versions/configuration are recorded in `results/latest.json` and the results report.
- Python 3.12 slim image, installed project requirements, actual repository model/scoring source and migrations.
- MySQL 8.4 in the separate Compose project `trivia23-prototype`, database `architecture_probe`, temporary filesystem storage. No host database port is published and no team database volume is mounted.
- Probe HTTP binds only to its own container's loopback at `127.0.0.1:8765`. Load clients run in that container. This isolates backend feasibility from browser, external network and hosting effects.
- Fresh connections per request (`CONN_MAX_AGE=0`); threaded WSGI backlog 128; no artificial request delay, response cache or load-balancing service.
- The model contains account-linked Player/session records, so fixture users are synthetic. This does not demonstrate anonymous/guest identity handling.

## 4. Inputs and workload

Test case `PT-ARCH-01` is the single-client baseline; `PT-ARCH-02` is the 50-client workload. Each is repeated three times. Stage: Integration (early architecture prototype). Execution: Automated. Design technique: workload/scenario-based testing, with performance and concurrency as the test focus; these cases do not claim equivalence-partition, boundary-set, state-transition-matrix or basis-path completeness.

Seed one category/quiz and five true/false questions, with known correct answer `True`. For each measured scenario, create a new user/session/player for each client. Each client submits five sequential POST requests, one per question. All answers are correct, so expected score is 5 and expected answer count is 5 per player. Each concurrent worker starts from a shared barrier; there are no retries or think-time pauses.

Run three repetitions, each containing a 1-client baseline (5 requests) followed by 50 concurrent clients (250 requests). Total planned measurement count is 765 requests and persisted answers. Server readiness and fixture creation are excluded from request latency. No measured request is excluded as a warm-up. The first request for each player opens its own connection as necessary.

The 50 workers are simultaneous client sessions; their requests may complete at different times. Record observed peak overlapping server handlers separately. Do not describe the test as 50 simultaneous database transactions merely because 50 workers exist. There is no artificial sleep to inflate overlap.

## 5. Measurements and provisional criteria

For every HTTP request, measure elapsed time from client request start through response-body read with `perf_counter`. Preserve all raw latency samples and request errors, and report minimum, nearest-rank median/p95/p99, maximum, elapsed scenario duration and request throughput. Record peak overlapping server handlers, expected/actual answer counts, duplicate (player, question) groups and score correctness after the scenario finishes.

Each scenario passes only if:

1. Every measured response completes in strictly less than 1,000 ms. This conservative prototype threshold derives from SRS section 4 but is not a browser next-question measurement.
2. No request/HTTP/decoding errors occur and all responses indicate the expected correct answer.
3. Expected answer counts match stored counts, no duplicate player/question pairs exist, and every player has score 5 with correct stored answers.
4. Every planned request has a timing sample. The concurrent scenario must also observe more than one active server handler, proving actual overlap rather than merely sequential record creation.

Any failure is recorded honestly with the failed criterion; do not relax the threshold to manufacture a pass. A failed architectural hypothesis can still produce a completed prototype investigation, provided observations and follow-up decisions are recorded.

## 6. Repeatable procedure

From the repository root, start Docker Desktop and run:

```powershell
python -m unittest discover -s tools/architecture_probe -p test_metrics.py
docker compose -p trivia23-prototype -f tools/architecture_probe/compose.yaml config --quiet
docker compose -p trivia23-prototype -f tools/architecture_probe/compose.yaml down
docker compose -p trivia23-prototype -f tools/architecture_probe/compose.yaml run --build --rm probe
```

The `down` command targets only this named prototype project. It removes its ephemeral database container so each investigation begins with a fresh schema. Do not substitute the team's normal Compose project. The run saves `docs/prototypes/trivia23/results/latest.json`; archive that file under a dated name before a later rerun. A nonzero probe exit means one or more measured criteria failed or setup did not complete; read the output and results before interpreting it.

After recording results, remove the prototype containers/network:

```powershell
docker compose -p trivia23-prototype -f tools/architecture_probe/compose.yaml down
```

The source files live in `tools/architecture_probe`. The database-name guard rejects a different database name. Only synthetic data is created. Results remain in the repository folder after cleanup.

## 7. Interpretation and follow-up

A successful run supports feasibility of concurrent backend read/evaluate/write interactions under the recorded local workload. It does not establish production sizing, complete-system latency, browser performance, complete guest play, authentication, timer accuracy, WebSockets, rooms, reconnect behavior, free-response grading, wrong-answer paths or public Internet response times. A threaded standard-library WSGI server is a probe harness, not an approved production deployment.

On latency failure, inspect query/connection/transaction contention and repeat with the same workload after a justified design change. On data-integrity failure, investigate atomicity, duplicate handling and state transitions before increasing load. Choose caching, pooling, more workers or additional infrastructure only from measured evidence; none is automatically approved by this test.

Keep SRS wording changes in TRIVIA-18 and the architecture mechanisms/verification mapping in TRIVIA-20. Complete browser/system tests remain required in Sprint 3. Link the measured results below and include this strategy/results in the cumulative Sprint 2 submission.

## 8. Execution evidence

See [measured results and decisions](results.md) and [raw run evidence](results/latest.json). These files describe the actual run; this plan alone is not execution evidence.
