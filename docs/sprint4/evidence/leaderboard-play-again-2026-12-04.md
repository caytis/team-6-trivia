# Leaderboard and Play again: test evidence, 2026-12-04

| Suite | Command | Result |
|---|---|---|
| Django (all) | `python manage.py test trivia` (SQLite, Django 5.2.18) | 275 run, 275 OK (full log: `backend-full-2026-12-04.txt`) |
| Django (new) | `test_leaderboard.py` 33, `test_play_again.py` 20 | 53 OK |
| Playwright, Chromium | `npx playwright test` | 84 expected, 0 unexpected, 0 flaky (13 are new: `tests/ui/leaderboard-play-again.spec.js`) |
| Playwright, Firefox / WebKit | not run | Browsers could not be installed in the sandbox |
| MySQL 8.4 | not run | Django tests used SQLite |

## Caveats
- Chromium was the pre-installed build (1243), not the one Playwright 1.64.1 downloads (1248).
- The Tailwind CDN is unreachable in the sandbox, so the pages were served with a local copy of Tailwind. Re-run with network access to confirm.
- Run the missing browsers with: `npx playwright test tests/ui/leaderboard-play-again.spec.js --project=firefox --project=webkit`, then change the 26 "Not run" rows in the register.

## Update 2026-12-06 (author's Mac)
- `npx playwright test tests/ui/leaderboard-play-again.spec.js`: 39 passed (13 cases x Chromium, Firefox, WebKit), real Tailwind CDN.
- Full suite: 249 passed, 3 failed. All three failures are `TC-CAT-UI-004` (catalog-filters.spec.js:87). It fails the same way in Chromium with these changes stashed, so it is an existing defect (BUG-S4-005). It is fixed in PR #29; the 18 catalog cases then passed in all three browsers on 2026-12-06.
- Django 275 of 275 also passed on the Mac (2026-12-04).
- Docker Compose stack (mysql:8.4) started; leaderboard and Play again confirmed working by hand. The migrate output was not captured.
