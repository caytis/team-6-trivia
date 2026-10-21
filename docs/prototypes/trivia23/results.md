# TRIVIA-23 - Prototype execution results and decisions

## 1. Outcome

**PASS for this limited prototype and its provisional criteria.** Executed on October 20, 2026, with the final run recorded at 18:58:31 America/Denver (2026-10-21 00:58:31 UTC). All six scenarios passed. Across three single-client baselines and three 50-client workloads, 765 HTTP requests produced exactly 765 answers, no duplicate player/question records, correct stored answers, and score 5 for every synthetic player. No request errors occurred. The slowest measured request was 465.273 ms, below the provisional 1,000 ms threshold.

This supports feasibility of the tested Django/ORM/MySQL interaction. **It is not a declaration that all SRS performance requirements or the full application pass.**

## 2. Configuration and procedure

Followed the [prototype strategy](README.md), which defines assumptions, setup, scope, workload, measurements and pass/fail conditions. A fresh disposable database was used for each full investigation. Within each investigation the six scenarios shared the database but used distinct player/session fixtures. All schema migrations for the real trivia app were applied; Django's system check reported no issues under the prototype settings.

| Configuration | Executed value |
|---|---|
| Host/runtime | Windows Docker Desktop, Linux x86_64 containers, WSL2 kernel 6.6.87.2 |
| Docker engine/resources | 29.2.1; 16 logical CPUs; 7,919,034,368 bytes memory visible to Docker |
| Python / Django | 3.12.15 / 6.1.2 |
| MySQL / client | 8.4.11 / mysqlclient 2.3.0 |
| MySQL connections / isolation | max_connections 151 / READ-COMMITTED |
| HTTP serving | Container-local threaded WSGI; backlog 128; loopback port 8765; no product port published |
| Connection policy | CONN_MAX_AGE=0; no response caching, think time or retries |
| Database lifecycle | Dedicated `trivia23-prototype` Compose project; tmpfs MySQL data; removed after evidence collection |
| Measured path | Real HTTP -> Django -> TrueFalseQuestion evaluation -> transactional Answer write and Player score update -> response read |
| Workload | Five sequential correct answers per client; synchronized starts; 1 and 50 clients; three repetitions |

The load generator and server share a container, and MySQL shares the same Docker host. This is a local feasibility measurement, not an Internet or production-capacity benchmark. Fixture creation and readiness checks are outside the measured request interval. No measured request is dropped as a warm-up. Median/p95/p99 use nearest-rank percentiles.

The project requirements are unpinned. The exact installed packages, source hashes and versions are retained in the raw evidence; a future rebuild may select different packages. Image references and resource settings are also retained below. Identical numerical timings are not expected on another machine or run.

## 3. Final measured scenarios

Times are milliseconds, measured at the HTTP client through reading the JSON response. Peak overlap counts active server handlers, not guaranteed simultaneous database transactions. Each row has zero request errors and duplicates, the expected answer count, and correct scores/stored answer flags.

| Repetition | Clients | Requests / saved | Median ms | p95 ms | p99 ms | Max ms | Peak overlap | Requests/s | Result |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | 1 | 5 / 5 | 9.834 | 18.028 | 18.028 | 18.028 | 1 | 88.87 | Pass |
| 1 | 50 | 250 / 250 | 303.386 | 443.357 | 456.358 | 465.273 | 50 | 149.68 | Pass |
| 2 | 1 | 5 / 5 | 7.302 | 8.667 | 8.667 | 8.667 | 1 | 130.42 | Pass |
| 2 | 50 | 250 / 250 | 245.813 | 274.033 | 285.597 | 298.655 | 24 | 195.50 | Pass |
| 3 | 1 | 5 / 5 | 8.770 | 9.979 | 9.979 | 9.979 | 1 | 112.28 | Pass |
| 3 | 50 | 250 / 250 | 286.871 | 327.485 | 340.389 | 349.091 | 24 | 171.15 | Pass |

The 50-client run had higher latency than the single-client baseline. Every recorded request still met the conservative prototype threshold. The differences between repetitions show ordinary scheduling/environment variation; this short run does not establish sustained capacity or a service-level guarantee. Actual overlap confirms that this test improves on the old sequential 50-session creation check.

## 4. Findings and follow-up design decisions

1. **Retain the current three-tier architecture for now.** The tested application/ORM/MySQL path completed the defined workload without a need demonstrated here for additional servers, databases, load balancing or caching. This finding supports further development; it does not prove that scaling mechanisms will never be needed.
2. **Keep answer and score changes atomic.** The prototype uses an atomic transaction, a lock on the individual player's row and an atomic score increment. Preserve or explicitly redesign this consistency boundary when implementing the real guest-attempt flow (TRIVIA-30). These mechanisms are prototype code, not changes to product endpoints.
3. **Do not use the prototype to close full NFR verification.** TRIVIA-18 must define normal load, lag and measurement conditions. TRIVIA-20 must map agreed NFRs to actual mechanisms. The current sub-second measurement excludes browser rendering, network transit and loading/displaying the next question.
4. **Keep the legacy test repair visible.** Running the existing `trivia` suite under the isolated settings failed during discovery: `trivia/tests.py:51` imports `UserAnswer`, which is not defined in the current models. No product assertions executed. This is existing baseline work for TRIVIA-28 and must be resolved before claiming the product test suite is green. See the retained diagnostic below.
5. **Test remaining risks in later work.** Sustained/slow clients, browser latency, guest identity, duplicate/retried submission races, wrong/free-response answers, timer drift/deadlines, multiplayer broadcasts/reconnects and room authorization were not validated. The full browser/system testing in Sprint 3 remains necessary. Synthetic account-linked players do not prove guest-session support.

## 5. Prototype quality checks

- Six independent report-assessment tests passed locally and in the final container. They reject slow requests, request errors, missing records, duplicate records, wrong scores and a sequential run misrepresented as concurrent.
- An initial investigation also passed; the final run strengthened the stored-answer flag verification and corrected the timestamp label. Both investigations used fresh databases and are retained separately. The table above uses only the final run.
- The product test-suite failure is recorded independently; prototype success does not mask it.
- Disposable containers and network were removed after the run. The test never mounted or modified the team's normal database volume.

## 6. Evidence and architecture traceability

- [Final raw measurements](results/latest.json): all 765 request times, counts, checks, package versions and actual model/scoring source SHA-256 values.
- [Initial investigation](results/initial-run.json): earlier measurements before the final verification improvement; its `started_utc` field was written at report completion and should be interpreted as a recorded-at timestamp.
- [Docker resources](results/docker-environment.json), [MySQL image digest](results/mysql-image-digests.json), [prototype image identifier](results/probe-image-id.txt) and [source manifest](results/source-manifest.json).
- [Existing product-suite diagnostic](results/product-suite.txt): failure at test discovery, not a measured performance failure.
- [Whole-system diagram](../../architecture-whole-system.svg) and [architecture guide](../../Architecture%20Diagram%20Guide.md), sections 2-4 and 6: this test exercises the application/ORM/data interaction shown there. It does not validate the proposed blue/amber browser, account or real-time components.

TRIVIA-23's strategy, minimal prototype, execution evidence, limitations and follow-up decisions are now documented. This evidence can be added to the cumulative Sprint 2 package when it is assembled. No production behavior or architecture decision was changed by this investigation.
