# Accounts and sign-in (Backlog User Story 1)

Source reviewed 2026-12-05, revision `4196be80500312da27571f426f1254e812ff11a1`. Registration/login/logout and the linked auth/profile design are present in this checkout. Guest browsing and play remain supported.

## Design
* Django's built-in auth user (`django.contrib.auth`) holds the credentials: password hash, `is_active`, sessions.
* `trivia.User` stays as the profile that every game record points to (host, player, leaderboard entry, result), so no history is orphaned. It gets a nullable `auth_user` OneToOne link (`related_name="trivia_profile"`). `AUTH_USER_MODEL` is **not** swapped, because swapping mid-project breaks existing databases.
* `trivia.User.password_hash` is a legacy column. It is blank for every row after migration `0006_user_auth_link`; it never holds a plaintext password and is hidden in the admin.
* Migration `0006` creates an auth user for each existing profile, keeps the old hash if Django recognises it, otherwise sets an unusable password (the user must be given a new one). A pre-existing auth username (e.g. the `admin` superuser) is never merged: the profile's auth user gets a `-t<id>` suffix. Profile ids and all foreign keys are unchanged.

## Endpoints (JSON, same origin)
| Method | Path | Purpose |
|---|---|---|
| GET | `/api/auth/csrf/` | Sets the `csrftoken` cookie and returns the token |
| GET | `/api/auth/me/` | `{authenticated, user}` for the current session |
| POST | `/api/auth/register/` | Create account and sign in (201) or `{errors:{field:[msg]}}` (400) |
| POST | `/api/auth/login/` | Sign in by username or email; failure is always `Incorrect username or password.` (400) |
| POST | `/api/auth/logout/` | Flushes the server-side session |

All POSTs require the `X-CSRFToken` header (`csrf_protect`). `js/api.js` adds it to every state-changing request, which also covers the existing DRF endpoints once a user is signed in (DRF enforces CSRF for session-authenticated writes).

## Authorization
`/api/users/`, `/api/players/` and `/api/game-results/` now require a signed-in, active user and return only that user's own rows (other ids return 404; guests get 401/403). Guest quiz attempts are unchanged (session-bound owner token). Logging out flushes the session, so a guest token from before logout is not carried over.

## Normalization and password policy
* Username: Unicode NFKC, trimmed, 3-30 characters from letters, digits and `@ . + - _`. Unique ignoring case; the typed casing is kept for display.
* Email: NFKC, trimmed, lowercased, valid address, unique.
* Password: 8-128 characters, never trimmed; Django validators reject passwords too similar to the username/email, too common, or all digits.
* Sign in accepts username or email (case-insensitive). Inactive accounts cannot sign in and are signed out on their next request.

## Out of scope
Password reset/change UI and routes, email verification, social login, friends and login rate limiting are absent from this checkout. Display-name profile editing is implemented; see [history and profile](history-and-profile.md). The legacy model password helper is not an end-user password-management feature.

## Tests
Django: `python src/backend/manage.py test trivia.test_accounts` (historical count: 27 tests; not rerun for this documentation update). Playwright: `tests/ui/accounts.spec.js`, IDs `TC-ACC-UI-001`..`010`.
