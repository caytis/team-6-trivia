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


## 8. Product NFR verification addendum — 2026-11-14

Cumulative TRIVIA-23 strategy correction for parent TRIVIA-45. Keep sections 1–7 and `results/latest.json` as dated prototype evidence. Neither a burst of approximately 600 successes nor that probe's legacy Answer/Player path establishes product NFR compliance. Current product attempts use QuizAttempt/QuizResponse and snapshot point grading; a product-workload adapter and Docker/browser recovery runner are explicit prerequisites below.

Use the unchanged Django/DRF + MySQL 8.4 Compose environment and real HTML/JS frontend. Record git SHA, OS/CPU/RAM, Docker/Compose/image digests, Python/Django/DRF/MySQL/browser versions, schema, fixture seed and starting row counts. Synthetic fixture: 100 quizzes, 30 ordered questions each (10 per type), values 1/2/5, half correct/wrong; 1,000 account users, 100,000 completed attempts across 3 content versions plus 10,000 incomplete runs. Generate through a test-only seed utility, never production or shared data. Use smaller three-question fixtures for functional browser tests, explicitly distinguished from load data.

| ID / NFR | Level / technique / procedure | Measurements and gate | Current status |
|---|---|---|---|
| NFR-P01 / Q-001 | System browser timing, 1 active player, mixed 30-question quiz; 3 repetitions, first request included | Submit-to-next <1,000 ms for every transition per literal SRS; separately capture feedback latency and manual Next latency; keep all samples | Blocked by semantic conflict NFR-DEF-001; no performance pass |
| NFR-P50 / Q-005,Q-008 | System load, barrier-start 50 independent authenticated browser sessions, sequential play/answer/complete per user, 1 s think time; 60 s warmup excluded and labeled, 10 min measured; 3 repetitions plus P01 baseline before each | Every transition <1,000 ms; 0 request/status/body errors; actual overlap >1; complete sample count; exact response counts and score sums; no duplicate results. Record min/median/p95/p99/max, throughput, overlap, CPU/RSS, DB connections/lock waits/SQL latency | Planned; fixture/adapter and Docker required; full product path not covered by historical probe |
| NFR-STRESS / capacity | Integration step stress 1,10,25,50,75,100 concurrent clients, 2 min/step, 3 runs; fixed same dataset, no retries in measurement, stop at >5% errors, p95 >5 s for 30 s, or 80% host memory; cool down 2 min | No approved above-50 target; report first breach of 50-player gates, saturation and recovery, never pass capacity solely from HTTP successes | Planned exploratory; not approved new NFR |
| NFR-REC / Q-012 + saved-result story | System fault/recovery: browser creates mixed quiz, signs in, submits full and partial runs; after acknowledged answer then during lost completion response, restart web with volume retained; then restart DB; 3 runs each. Reopen browser/history and retry same ID | No acknowledged data lost; exact scores/order/answers; 1 completed row per attempt; no duplicate awards; unavailable UI is recoverable. Proposed readiness <=60 s; collect outage duration/error logs. Browser/DB fault cases separate from normal-load zero-error gate | Blocked: Docker absent here; harness SQLite reload is not MySQL restart evidence |
| NFR-SOAK / reliability | 50 active product sessions for 60 min, 3 repeats, mixed reads/answers/history/ranking; fixed 1 s think time; verify counts every 5 min | 0 unexpected errors/duplicates/lost acknowledgements, every approved transition threshold met; record RSS/connection trends; leak criterion proposed: <=10% steady-state RSS growth after warmup | Planned; no availability percentage inferred |
| NFR-TIMER / Q-007 | System boundary/state transitions: whole-quiz 30 s, foreground/background, 0/500/1500 ms induced latency, offline/reload, deadline ±1 ms server tests; 3 repetitions per condition | Foreground expiry within ±1 s of configured deadline; server never grades late answers; unanswered timeout rows zero; report throttled rendering separately | Functional timeout test implemented; drift/background execution planned |
| NFR-START / Q-009 | Deployment acceptance: clean checkout, Docker Desktop only, `docker compose up --build`, no manual package/setup; 3 clean projects | App ready, migrations correct, all three types created/played; capture complete logs/time. No approved numeric startup target | Blocked: no Docker executable |
| NFR-DATA / Q-010,Q-012 | System state transitions: create quiz in UI, reload, server restart with retained volume; compare title/questions/options/accepted answer behavior and saved account result | Identical persisted content and review; no missing/duplicate rows. Restore backup to isolated DB and repeat read separately | Reload automated; Compose restart blocked, backup restore planned |
| NFR-XSS / Q-011 | System stored malicious/HTML text in quiz/question/answer/name; real browser build/play/history/ranking | Literal text, no script/element execution; no private answers/password/email in public leaderboard | Existing catalog regression plus snapshot/API privacy checks; additional history/name malicious input planned |
| NFR-BROWSER / Q-013 | System compatibility on latest branded Chrome, Firefox, Edge, Windows 11 >=1280×720; BC-1…7 plus saved-result/ranking steps | All named branded browser cases pass; exact versions/date recorded | Historical Edge result retained; current Playwright three engines only regression, branded rerun planned |
| NFR-USE / Q-006 | Acceptance observational usability with 3 first-time nonteam participants; one mixed three-question quiz each, no external help, one attempt | All 3 publish within 300 s; record start/end/actions/errors, consent and anonymized participant IDs; any help or failure means failed case | Planned; no participants recruited or fabricated |

For HTTP probes set per-request timeout 5 s, overall scenario watchdog workload duration +60 s. Treat timeout, malformed body, unexpected status, missing sample or missing acknowledgment as failures, save first failing payload with synthetic identity, and continue collecting safe observations. A failed normal-load case stops promotion to stress until triaged. Stress may intentionally exceed thresholds: label observations as breaches, not product passes. Recovery retries reuse persisted attempt identity only after fault observations; never hide the first failure with retries. Restart and fault injection run only on disposable Compose projects with explicitly named retained volumes; never use `down -v` for durability tests.

Observation points: browser performance clock/network trace, Django request logs/query timings, MySQL performance schema/EXPLAIN and lock/connection metrics, Docker stats/health, exact ORM row/score reconciliation. Existing standard-library concurrent probe client and Playwright are sufficient; no new load-testing service/framework is justified yet. API-only load cannot prove browser transitions. Production availability, Internet latency and device certification are outside this local strategy; no numeric uptime requirement exists to test. Backup/HA alternatives remain architecture proposals, not test prerequisites unless approved.

Explicit backlog prerequisites (local references, not fabricated Jira IDs): NFR-PREQ-01 product adapter for TRIVIA-23 (depends on saved-result integration); NFR-PREQ-02 isolated Docker/browser restart and metrics harness (depends on Docker host); NFR-PREQ-03 agree Q-001/Q-005 transition semantics and fixture/statistics; NFR-PREQ-04 recruit usability participants; NFR-PREQ-05 branded Windows browser rerun. Team sets estimates, owner and sprint. Duplicate-check current local bug registers and Jira before filing NFR-DEF-001: Submit deliberately shows feedback and waits for Next, so literal automatic-next latency cannot pass. No incidental product change made under this strategy correction. No Jira tool is connected in this session; remote duplicate check and bug creation remain blocked, local defect draft in `docs/sprint3/saved-results-verification.md`.

Reproduction: run backend and browser commands in the dated verification record first. On a Docker-equipped host run existing section 6 prototype separately, archive its old latest.json first, then implement/review NFR-PREQ-01/02 and run the workloads above. Preserve raw samples/logs and append dated register rows for every execution, failure and retest. Never replace historical rows with a new pass.
