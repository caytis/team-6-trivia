# Saved results and NFR feedback — cumulative evidence, 2026-11-14

Location in cumulative submission: current SRS `Trivia_Game_Document_Updated.docx` dated addendum; appended **Saved results 2026-11-14** sheet in `test-case-register.xlsx`; [architecture section 10](../Architecture%20Diagram%20Guide.md); [TRIVIA-23 strategy section 8](../prototypes/trivia23/README.md); [illustrated manual](../user-manual/README.md). `WORK_COMPLETED.txt` records each part and file changes. Earlier results remain historical evidence. Story points, team owner and sprint assignment are not set here.

The existing TRIVIA-30 service is extended, not replaced. QuizAttempt is both the in-progress run and, when completed_at is set, its single completed result. Optional owner points to existing trivia.User linked to Django authentication. Snapshot content/answer key and point values are private; safe ordered content and submitted review are returned only to the owner. Guest session capabilities remain separate. New content versions use SHA-256 of ordered question content, answer key, options and values; equal hash means comparable content within the same quiz. Quiz title is current metadata; question content and grading remain snapshotted. Historical no-version runs are not regraded or put on a new-version ranking.

Approved in this implementation session: whole-quiz timer retained instead of the older per-question SRS; leaderboard uses public account username, best completed result per quiz/hash, competition ranks (1,1,3), stable account-ID order and 20-player pages. New attempts award actual question points (wrong/unanswered/timeout zero), as requested in this story, superseding the prior one-point requirement. Requirement wording/history is recorded in both SRS references. No new SRS ID is presented as team-approved.

Timer policy: server deadline is set at attempt creation; browser uses that absolute deadline and preserves it on reload. Late answers save TIMED_OUT with empty answer/false correctness/zero points. Finalization persists missing rows as TIMED_OUT after the deadline, otherwise UNANSWERED, and sums recorded awards. Missing rows still retain their possible points via snapshot. Closing/abandoning leaves completed_at null, outside averages/ranks; there is no background completion scheduler. Reopening after expiry finalizes the same attempt. Explicit early completion through the API preserves TRIVIA-30's zero-point UNANSWERED policy. Answer and completion retries do not create another result. Client flags never set authoritative grading or ownership. SQLite checks do not prove MySQL lock behavior under concurrency.

## Reproduce locally

```sh
.venv/bin/python src/backend/manage.py test trivia --verbosity=1
npm ci
npx playwright install chromium firefox webkit
UI_TEST_PYTHON=.venv/bin/python npm run test:ui -- --project=chromium --project=firefox --project=webkit
# isolated process-restart coverage only
UI_TEST_PYTHON=.venv/bin/python npm run test:ui -- tests/ui/persistence.spec.js
```

The browser launcher creates a disposable SQLite file; no developer/MySQL database is flushed. Restart coverage uses a separate temporary file and Django process on port 8766 and removes it afterwards. It registers and plays through the actual frontend, restarts Django, then opens account history and review. This is application-process/file-database durability, not Docker/MySQL persistence. Browser fixtures build mixed questions worth 10/20/30 points; full score 60, mixed correct/wrong/correct 40, zero score 0. API tests exercise altered live questions against old snapshot, all three types, injected totals, exact retries, changed retries, timeouts, logout/login, unauthorized identifiers, invalid scalar/page inputs, CSRF, ties, lower repeat, pagination, version changes and visibility.

## Compose demonstration / pending MySQL gate

On a Docker-equipped disposable checkout: `docker compose up --build`, open localhost:8000, register, create/publish a three-type quiz, then play it while signed in. Wait for **Result saved**, record URL and earned/possible score, reload, log out/in, and open **My history**. The completed result must appear once, with ordered answers, point values and review. Play again with a lower score: the leaderboard must keep the best row. Complete tied results with a second account: ranks must be shared, names public, no email/private answers. Try another account's attempt URL and completion POST: deny access.

Retain the database volume; run `docker compose restart web`, reopen the saved URL/history and compare every answer/score. Then `docker compose restart db web`, wait for readiness and repeat. Never use `down -v` for a durability test. Record exact Docker/MySQL/image/browser versions, SHA, timestamps, logs, expected/actual row counts, retries and failures. Simulate a lost completion response, then Retry saving result; only the original result may exist. This procedure is blocked here because `docker` is not installed; it is not a pass. Full MySQL concurrency, load/stress/reliability, branded browsers, timer drift and first-time-user usability require the linked NFR protocols.

## Execution ledger

Raw evidence is in `evidence/saved-results/` and the cumulative workbook. Python 3.14.5, Django 5.2.18; exact additional versions and browser build annotations are recorded with the raw runs. Dates use Asia/Manila (2026-11-14). Raw Django timestamps may be UTC.

- Initial focused backend: 42 executions, 39 passed / 3 failed, old fixed-one-point expectations versus new question points. Assertions corrected only for the changed fixtures; this failure is retained in the workbook.
- Full backend before version-filter follow-up: 165 passed (backend-2026-11-14.txt).
- Full backend after version-specific averages and fixture correction: 165 passed (backend-2026-11-14-retest.txt).
- Final backend and browser results: see appended workbook rows and dated JSON/text artifacts. Failures/retests remain separate; no skipped or blocked check is counted as passed.
- Initial browser launch was blocked by sandbox port binding; rerun outside the sandbox. npm initially failed DNS in sandbox and succeeded after approved escalation. Browser engines were downloaded; this is setup evidence, not compatibility certification.

## Defect and prerequisite register

Local duplicate check: inspected `docs/sprint2/bugs.csv`, `docs/sprint3/bugs.csv`, existing SRS/test reports and TRIVIA-23 evidence. BUG-S3-008 already documents scoring requirement history, so this work records its superseding point-policy requirement change rather than creating a duplicate scoring bug. The new UI test locator/early URL assertions are test defects corrected during this task, not hidden product fixes.

NFR-DEF-001 (draft, Open, remote duplicate check pending): SRS-Q-001/Q-005 require next-question display within 1 s of Submit, but product intentionally shows feedback and awaits Next. Steps: submit any answer; do not click Next for 2 s. Expected literal requirement: next question before 1 s. Actual inspected behavior: feedback remains until user action. Impact: literal latency gate cannot pass without requirement clarification or a separately approved UX change. Proposed action: team clarify Submit-to-feedback versus Next-to-render metrics; retain original wording until approved. No incidental UI behavior change made under the strategy ticket.

NFR-PREQ-01…05 are detailed in TRIVIA-23 section 8: product workload adapter, isolated Docker recovery/metrics runner, transition-metric agreement, usability participants and branded Windows browser rerun. Jira tools are unavailable; remote duplicate search and Jira bug creation are blocked. These local references are not Jira issue IDs and nothing is marked Done merely because a draft exists. The professor's named feedback files from a Windows path were not found in this checkout; the supplied feedback text was used, without claiming those originals were inspected.


### Final observed results (2026-11-14 Asia/Manila)

Final Django run: **166/166 passed**, 6.835 s, Python 3.14.5 / Django 5.2.18 / DRF 3.18.3, SQLite. Initial full browser run: **156 passed, 9 failed**, 0 skipped/flaky, across Chromium/Firefox/WebKit (165 executions). The failures were TC-S2-UI-001 (old intro total), TC-SAVE-UI-001 (incorrect sign-in label) and TC-SAVE-UI-002 (reading URL before asynchronous start), each in all three engines. Corrected assertions/locators/synchronization; no product defect was hidden by a skip.

Targeted retest plus new process-restart case: **15/15 passed**, 37.206 s, 0 skipped/flaky, across all three engines. It includes all nine initially failing executions, the three partial-history executions, and three new actual-Django-restart executions. Thus every one of the 168 distinct final browser executions has passing evidence across the initial run and targeted retest; this is not a claim of a single clean 168-test full rerun. Browser builds in both JSON reports: Chromium 156.0.8078.4, Firefox 157.0, WebKit 27.2. SQLite remains distinct from MySQL evidence. Screenshots in the illustrated manual were captured from the successful Chromium retest after history/re-login and leaderboard viewing.

Migration consistency and `git diff --check` are checked before committing. MySQL restart/concurrency, full NFR workloads, branded Windows browser rerun, independent usability and remote Jira work remain unverified/blocked as described above. The story is delivered for code review with these explicit acceptance gates outstanding; it is not marked Done.
