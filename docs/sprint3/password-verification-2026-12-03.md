# Password workflow verification · 2026-12-03

## Reproducible demo

Use the isolated Playwright backend and its controlled in-memory mailbox from the repository root.

```sh
UI_TEST_PYTHON="$PWD/.venv/bin/python" npm run test:ui -- passwords.spec.js \
  --project=chromium --project=firefox --project=webkit
.venv/bin/python src/backend/manage.py test trivia.test_passwords trivia.test_accounts --verbosity=2
```

`TC-PW-UI-002` demonstrates sign-in, profile validation, password change and session retention. `TC-PW-UI-004` requests delivery through the disposable mailbox, opens the email link, rejects an invalid password, resets once, rejects reuse and verifies old/new sign-in. For a visible walkthrough, add `--headed --project=chromium` to a command that selects only Chromium.

For a manual MySQL demo, run `docker compose up --build`, create a disposable account at `http://localhost:8000/register.html`, and follow the [profile guide](../history-and-profile.md). Local Django writes messages to `src/backend/.reset-mail/`. Create that ignored directory with mode 700 before testing and use only disposable addresses. Open the reset link from the latest message, then try it again after submitting the new password. The public deployment uses SMTP as documented in the [deployment guide](../deployment/README.md#password-recovery-email).

## Results

| Check | Actual result |
|---|---|
| Full Django suite, local SQLite | 233 passed, including 11 password cases |
| Production configuration and migration consistency | 4 settings tests passed; no model changes left to migrate |
| Full Chromium, Firefox and WebKit run | 225 passed; the same catalog keyboard case failed on each engine |
| Final password browser retest | 15 passed, five per engine |
| Controlled test mailbox | One message per recovery test reached the disposable account and yielded a working single-use link |
| MySQL 8.4 and production image | GitHub CI passed all 233 Django tests on MySQL and passed production image smoke checks. See [MySQL output](../sprint4/evidence/passwords/mysql-ci-2026-12-03.txt). |
| Hosted SMTP | Pending SMTP configuration and controlled-mailbox verification on the public HTTPS host. |

The local browser engines were Chromium 156.0.8078.4, Firefox 157.0 and WebKit 27.2. The [browser evidence](../sprint4/evidence/passwords/browser-2026-12-03.json) includes exact run timestamps and individual results.

## Verification boundaries

Automated browser regressions use the real Django API with a disposable SQLite database. The GitHub CI matrix supplies MySQL 8.4 for the database-specific verification. Hosted delivery requires a configured host, SMTP provider, and controlled mailbox. Use the hosted evidence procedure in the deployment guide.

See the [cumulative test register](../sprint4/test-case-register.xlsx), [dated run evidence](../sprint4/evidence/passwords/), and [separate Jira defect drafts](password-jira-drafts.md).

On the initial implementation, Chromium and Firefox treated reopening a reset link in the same tab as a fragment-only navigation. The page now handles a changed fragment and revalidates the link. The unchanged catalog baseline reproduces the difficulty keyboard failure in all three engines. A separate baseline API probe reproduced both malformed registration identity failures. The password branch leaves the catalog and registration defects open.

The first GitHub Chromium run caught a form-readiness race in the new Forgot password page. Both password forms now become available after their submit handlers attach. The browser regression deliberately delays the script to verify this behavior.
