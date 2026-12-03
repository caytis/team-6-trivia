# Accounts and sign-in (Backlog User Story 1)

Registration and sign-in were implemented November 3, 2026. Password change and recovery were added December 3, 2026.

## Design
* Django's built-in auth user (`django.contrib.auth`) holds the credentials: password hash, `is_active`, sessions.
* `trivia.User` stays as the profile that every game record points to (host, player, leaderboard entry, result), so no history is orphaned. It gets a nullable `auth_user` OneToOne link (`related_name="trivia_profile"`). `AUTH_USER_MODEL` is **not** swapped, because swapping mid-project breaks existing databases.
* `trivia.User.password_hash` is a legacy column. It is blank for every row after migration `0006_user_auth_link`; it never holds a plaintext password and is hidden in the admin.
* Migration `0006` creates an auth user for each existing profile, keeps the old hash if Django recognises it, otherwise sets an unusable password (the user can use email recovery). A pre-existing auth username (e.g. the `admin` superuser) is never merged: the profile's auth user gets a `-t<id>` suffix. Profile ids and all foreign keys are unchanged.

## Endpoints (JSON, same origin)
| Method | Path | Purpose |
|---|---|---|
| GET | `/api/auth/csrf/` | Sets the `csrftoken` cookie and returns the token |
| GET | `/api/auth/me/` | `{authenticated, user}` for the current session |
| POST | `/api/auth/register/` | Create account and sign in (201) or `{errors:{field:[msg]}}` (400) |
| POST | `/api/auth/login/` | Sign in by username or email; failure is always `Incorrect username or password.` (400) |
| POST | `/api/auth/logout/` | Flushes the server-side session |
| POST | `/api/auth/password/change/` | Takes `current_password`, `password`, `password_confirm`. Changes the session owner's password (200) or returns validation (400) or sign-in required (401). |
| POST | `/api/auth/password/request/` | Takes `email`. Returns identical 200 JSON for known, unknown, inactive, rate-limited, and SMTP failure cases. Malformed addresses get field validation (400). |
| POST | `/api/auth/password/check/` | Takes `uid` and `token`. Returns `{"valid":true}` (200) or a generic invalid-link message (400). |
| POST | `/api/auth/password/reset/` | Takes `uid`, `token`, `password`, `password_confirm`. Returns success (200), field validation (400), or the same generic invalid-link message (400). |

All POSTs require the `X-CSRFToken` header (`csrf_protect`). `js/api.js` adds it to every state-changing request, which also covers the existing DRF endpoints once a user is signed in (DRF enforces CSRF for session-authenticated writes).

## Authorization
`/api/users/`, `/api/players/` and `/api/game-results/` now require a signed-in, active user and return only that user's own rows (other ids return 404; guests get 401/403). Guest quiz attempts are unchanged (session-bound owner token). Logging out flushes the session, so a guest token from before logout is not carried over.

## Normalization and password policy
* Username: Unicode NFKC, trimmed, 3-30 characters from letters, digits and `@ . + - _`. Unique ignoring case; the typed casing is kept for display.
* Email: NFKC, trimmed, lowercased, valid address, unique.
* Password: 8-128 characters, never trimmed; Django validators reject passwords too similar to the username/email, too common, or all digits.
* Sign in accepts username or email (case-insensitive). Inactive accounts cannot sign in and are signed out on their next request.

## Password change and recovery

- **Profile → Change password** uses the current session identity and checks its current password. A successful change rotates and retains the current session. Django rejects the user's other sessions on their next authenticated request.
- **Sign in → Forgot password?** sends a link to the active profile's saved email address. Django's `default_token_generator` expires links after one hour and invalidates outstanding links when the password changes. Signing in can also invalidate outstanding links because Django includes the last login in its token calculation. Reset confirmation saves the password under an auth-user row lock, so simultaneous submissions cannot consume the same link twice on MySQL. Recovery requires a new sign-in and invalidates the reset account's existing sessions.
- Both flows use the registration validators and reject reuse of the current password. The API stores Django's password hash on the linked auth user. Validation errors use `{"errors":{"field":["message"]}}`. Other replies use `detail` except the valid-link check.
- The email link carries its credentials in a URL fragment. The reset page immediately removes the fragment from the address bar and passes the credentials in same-origin CSRF-protected JSON POST bodies. The reset page uses first-party assets and a no-referrer policy. Password endpoints set no-cache headers.
- Recovery throttles valid-format requests to **10 per client IP and 3 per normalized email in each fixed UTC hour** across workers. It consumes the IP quota before the email quota and uses the same public confirmation when throttled. MySQL stores HMAC-keyed counters and removes old buckets on request. Caddy overwrites the client-IP header used by production. The HTTP response body and status are uniform. SMTP submission happens inline, so response latency can vary.
- Production keeps Django debug disabled and logs a generic mail-delivery failure. The reset token and passwords belong only in the user's mailbox and the form/API transaction. Keep POST bodies out of observability tooling.

See the [profile guide](history-and-profile.md), [hosting setup](deployment/README.md#password-recovery-email), and [verification and demo](sprint3/password-verification-2026-12-03.md).

## Out of scope
email verification, social login, friends, profile editing, login rate limiting.

## Tests
Django: `python src/backend/manage.py test trivia.test_accounts` (27 tests). Playwright: `tests/ui/accounts.spec.js`, IDs `TC-ACC-UI-001`..`010`.
