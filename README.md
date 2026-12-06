# Team 6 Trivia user manual

Create trivia quizzes, share them, and play in your browser. Quizzes support multiple-choice, true/false and fill-in-the-blank questions. You can browse and play as a guest; an account lets you save completed attempts, view history, edit your display name and manage quizzes you publish.

Current instructions reviewed against repository source on **December 6, 2026**. Dated walkthroughs below retain their original scope; this update does not claim a new hosted or fresh-install walkthrough.

**Hosted application:** [Team 6 Trivia](https://t6trivia.northcentralus.cloudapp.azure.com). Open that link to use the hosted copy without installing anything. Local installation below runs a separate copy with its own database. A quiz created locally does not appear on the hosted site.

- [Running environment](#running-environment)
- [Start a local copy with Docker](#start-a-local-copy-with-docker)
- [Optional manual Python and MySQL setup](#optional-manual-python-and-mysql-setup)
- [Create and play your first quiz](#create-and-play-your-first-quiz)
- [Accounts history and profile](#accounts-history-and-profile)
- [Change or recover your password](#change-or-recover-your-password)
- [Publish and share quizzes](#publish-and-share-quizzes)
- [Staff QA dashboard](#staff-qa-dashboard)
- [Troubleshooting](#troubleshooting)
- [Testing and technical documentation](#testing-and-technical-documentation)

## Running environment

| Component | Environment used by this repository |
| --- | --- |
| Browser | JavaScript and cookies enabled; internet access for Tailwind styling from `cdn.tailwindcss.com`. Keep the same browser session during an attempt. |
| Recommended local setup | Docker Desktop running **Linux containers**, with Docker Compose v2 (`docker compose`). Commands below work from Windows PowerShell; the Compose commands are also usable in a macOS/Linux terminal with Docker installed. |
| Application container | Python **3.12** on Linux, from `src/backend/Dockerfile`. |
| Backend dependencies | Django **5.2.18**, Django REST Framework **3.18.3**, mysqlclient **2.3.0**, plus the other pins in [requirements.txt](src/backend/requirements.txt). |
| Local application database | MySQL **8.4**, with persistent Docker volume `mysql_data`. |
| Local addresses | Browser → Django at `localhost:8000`; Django → MySQL over the private Compose network. The default Compose database has no host port mapping. |
| Frontend | HTML, CSS and JavaScript served by Django. **No separate frontend server, npm install or build is required to run the product.** |
| Optional non-Docker setup | Python 3.12 is the container/CI reference version; project metadata declares Python 3.11+. A local MySQL 8.4 server and the native prerequisites for mysqlclient are also required. |
| Optional automated UI tests | Node.js 20+, npm and Playwright browsers; separate Python test requirements. These are developer tools, not visitor requirements. |

The hosted environment uses HTTPS with Caddy, Gunicorn/Django and internal MySQL 8.4. See the [deployment runbook](docs/deployment/README.md). Hosting is recorded as scheduled through December 13, 2026 at 07:00 UTC (midnight in Denver); availability after that date is not promised. Browser-engine test coverage and dated verification records are described in the [testing guide](docs/sprint2/ui-testing.md); this does not certify every installed browser or mobile device.

On November 30, 2026, the documented Docker route was checked from an extracted source archive with a fresh MySQL volume: first launch, the three-question example, accounts/history/profile and restart persistence passed. Hosted guest play also passed. See the [dated verification record](docs/user-manual/sprint4-readme-validation.md) for the exact revision, scope and remaining independent teammate check.

## Start a local copy with Docker

### 1 Get the source and start Docker

If using the submitted source archive, extract it and open a terminal in the extracted `team-6-trivia` folder. If using Git:

```sh
git clone https://github.com/caytis/team-6-trivia.git
cd team-6-trivia
```

Git is only needed for cloning. Use the source/version supplied for your submission or review; the default branch may change later.

Open Docker Desktop and wait until its engine is running. From the repository root, check:

```sh
docker version
docker compose version
docker compose config --services
```

Expected: `docker version` includes both Client and Server information; Compose is available; the services are `db` and `web`. If the Server connection fails, start Docker Desktop before continuing. The current directory must contain `docker-compose.yml`, `src` and `docs`.

### 2 Build and start the application

```sh
docker compose up --build
```

Keep this terminal open. The first launch downloads images and Python dependencies, so it requires internet access and takes longer than subsequent launches. Compose starts MySQL 8.4 and waits for its health check, then the web entrypoint waits for database access, applies migrations, attempts local admin creation and starts Django on port 8000.

Expected checkpoints in the logs include `MySQL is ready!`, migration output, and `Starting Django development server...`, followed by the running development server. A running container alone does not prove the website is ready.

Local Compose supplies its development database settings; **no `.env` file or Python virtual environment is needed for this path**. The development defaults and admin account in `docker-compose.yml` are for this local copy, not credentials for the hosted site. Production configuration is separate and must not be copied into a submission.

### 3 Open the site and create sample data

Open [http://localhost:8000/](http://localhost:8000/) in your browser. Expected: the Team 6 Trivia home page loads with navigation and styling. Leave Docker running while using it.

A new database can have an empty quiz list. No seed import is required: follow [Create and play your first quiz](#create-and-play-your-first-quiz) to make a sample through the UI. Register your own account first if you want to keep its attempt in History or manage its sharing later.

Optional local administration is at [http://localhost:8000/admin/](http://localhost:8000/admin/). The supplied Compose setup attempts to create username `admin`, password `admin`. This account is unnecessary for normal quiz play/creation and does not apply to the hosted service. Existing database users are not reset on restart.

### 4 Stop and restart

Press **Ctrl+C** in the Compose terminal to stop foreground services. To remove stopped containers and their network:

```sh
docker compose down
```

Normal stopping preserves quizzes/accounts in the named MySQL volume. Do not add `-v` unless you deliberately intend to delete that local database. Restart with `docker compose up`; use `docker compose up --build` after changing Python dependencies, the Dockerfile or entrypoint.

For a status check or recent output, use a second terminal at the repository root:

```sh
docker compose ps
docker compose logs --tail 60 web db
```

## Optional manual Python and MySQL setup

Use Docker above if you do not already have a local MySQL server and the native tools needed to install mysqlclient. This alternative does not run against the Compose database, because that database does not expose port 3306 to the host by default.

The Docker route is the freshly verified startup route for this revision. The optional commands below have been checked against the source configuration but have not received a separate clean Windows Python/MySQL walkthrough.

The following commands use **Windows PowerShell**, from the repository root. Install Python 3.12 and MySQL 8.4 locally, start the MySQL service, and make `py` and `mysql` available in your terminal. On macOS/Linux, substitute `python3.12 -m venv .venv`, `.venv/bin/python` and the shell-specific environment syntax.

1. Create an isolated Python environment and install the application's actual dependencies:

   ```powershell
   py -3.12 -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r src/backend/requirements.txt
   ```

   Using the environment's Python directly avoids PowerShell activation-policy changes. Expected: installation finishes without errors. If mysqlclient cannot install/build, use the Docker path or install the platform's required MySQL client/development tools; do not substitute the UI-test dependency list for normal MySQL execution.

2. Create the local development database/user. The supplied SQL creates `trivia_game` and grants its development user access; it requires your **local MySQL administrator** password when prompted:

   ```powershell
   Get-Content database/database_setup.sql | mysql --user=root --password
   ```

   Expected: the SQL completes without an access/connection error. Do not run this local setup script on the hosted database. Existing users retain their existing password; this script does not reset it.

3. Set connection variables for this PowerShell session. These match the supplied local SQL defaults; use your own local values if you configured them differently:

   ```powershell
   $env:DB_NAME = 'trivia_game'
   $env:DB_USER = 'trivia_user'
   $env:DB_PASSWORD = 'Team6!'
   $env:DB_HOST = '127.0.0.1'
   $env:DB_PORT = '3306'
   ```

   Django reads these process environment variables; placing them in a `.env` file alone does not load them. New terminals need the variables set again. Keep personal/production values out of source control.

4. Apply migrations, then start the application:

   ```powershell
   .\.venv\Scripts\python.exe src/backend/manage.py migrate
   .\.venv\Scripts\python.exe src/backend/manage.py runserver 127.0.0.1:8000
   ```

   Expected: migrations complete and Django reports the development server address. Open [http://127.0.0.1:8000/](http://127.0.0.1:8000/). Django serves the frontend and API together. Keep the server terminal open; **Ctrl+C** stops it. Repeat the `runserver` command to restart.

An optional administrator can be created with `.\.venv\Scripts\python.exe src/backend/manage.py createsuperuser` while the same database variables are set. Ordinary users register through the website instead.

## Create and play your first quiz

Use the same steps on the hosted site or your local copy. For a new local database this also supplies your own demonstration data.

1. Choose **Create**. Enter title `World and Science Practice`, optionally a description, and select **+ New category** with name `General Knowledge` (or choose an existing category).
2. In the first **Multiple Choice** question, enter `What is the capital of France?`. Fill two options with `Paris` and `Rome`; select the correct-answer radio next to `Paris`. Remove unused blank option rows if necessary. Leave valid default points/difficulty values.
3. Choose **+ True / False Question**, enter `The Earth is flat.`, and select **False** as the correct answer.
4. Choose **+ Fill in the Blank**, enter `Water freezes at ___ degrees Celsius.`, and supply accepted answer `0`. Add `zero` as another accepted answer if desired. The question needs exactly one blank marker and at least one accepted answer.
5. Leave the timer disabled for this first attempt, choose **Public**, then **Publish Quiz**. Expected: the saved quiz introduction opens, with three questions. Read and correct any field errors if saving fails.
6. Choose **Start Quiz**. Select `Paris`, then **Submit Answer**. Read the feedback and choose **Next Question**. Select `False` for the second question and submit, then enter `0` for the final question and submit. Choose **See Results**.
7. Expected: results show the final score and recorded answers, including correct answers for missed questions. Current scoring gives **1 per correct answer**, **0 for wrong or unanswered/timed-out questions**; the three-question maximum is **3**, regardless of the builder's point attributes. Choosing all three correct produces **3 / 3**. Results also show the quiz average when available.
8. Choose **Play Again** on the results page for a fresh attempt, or **Browse More Quizzes** to return to the catalog. Replay from results is different from a replay button on each saved History entry.

For other quizzes, choose **Browse**, search by title/description and select a category and/or difficulty. All controls combine: a quiz must match every selected filter. Search ignores capitalization and surrounding spaces. Difficulty matches a quiz with at least one question at that level; **Mixed difficulty** cards list every level included, so other questions may be easier or harder. Choose **All categories** or **All difficulties** to clear that filter, or **Clear all filters** to reset everything. Use **Next page** and **Previous page** for catalogs over 24 results; filters search the whole catalog. No matches displays a reset prompt; a load error offers **Retry**. See the [catalog contract and demo](docs/catalog.md).

The builder can optionally enable a countdown using **Minutes**, **Seconds** or a preset. It is a limit for the **whole quiz**, not a fresh timer for each question. The countdown runs after starting; when time expires the attempt finishes and unanswered questions count as zero. The progress bar shows question progress, independently of elapsed time.

The [illustrated walkthrough](docs/user-manual/README.md) shows the core controls. Its screenshots retain their dated provenance; newer timer/sharing controls are described in text.

## Accounts history and profile

1. Choose **Create account** and enter a username, email, password and confirmation. Username length is 3–30 characters; passwords are 8–128 characters and must pass the displayed validation. Use your own details and password. Successful registration signs you in.
2. To return later, choose **Sign in** with your username or email and password. Keep the same site/hostname while using the session; `localhost` and `127.0.0.1` are different browser cookie hosts.
3. Start and complete a quiz **while signed in**. Open **History** to view completed attempts, newest first. Select an entry to review saved answers; use the page controls for older entries.
4. Open **Profile** to see your username/email and edit your display name (2–40 characters). Choose **Save** and check for the confirmation. Username and email are read-only. The current Profile page does not display quiz statistics; review individual scores in **History**. Password changes use the separate form described below.
5. Choose **Play again** on a History entry (or on its saved summary) to start a fresh attempt of that quiz: the quiz page opens with a note about your last score, and says so if the quiz changed since. Press **Start Quiz**. Your saved result is never changed; the finished retake becomes its own History entry. If the quiz was deleted or is no longer published the entry says so instead of offering the button.
6. Choose **View leaderboard** on a quiz page (or on the results screen) to see each signed-in player's best score for that quiz version, ranked, with display names; your own row is marked "(you)". Equal scores share a rank; use **Previous** and **Next** for more than 20 players. Adding or removing questions starts a separate board; renaming a quiz does not. Only quizzes finished while signed in count, and only the best score per player. **Your display name, or your username if you have none, is public on leaderboards.** Email, passwords and answers are never shown.
7. Choose **Log out** when finished. Guest attempts and attempts started before signing in are not transferred into account history. Incomplete attempts are not listed.

## Change or recover your password

**Change a known password:** Sign in, open **Profile**, and find **Change password**. Enter your current password, a different new password, and its confirmation. Choose **Change password** and wait for **Password changed.** This browser stays signed in; other sessions must sign in again.

**Forgotten password on the hosted site:**

1. Open **Sign in → Forgot password?** Enter the email saved on your account and choose **Send reset link**.
2. Check that mailbox, including spam/junk. The page always gives the same confirmation for a valid email format; confirmation alone does not establish that an account exists or a message arrived. Repeated requests are limited, so avoid repeatedly submitting the form.
3. Open the email's link within **one hour**. Enter and confirm a different new password, then choose **Reset password**.
4. After confirmation, choose **Sign in** and use the new password. Reset links work only once, and existing account sessions must sign in again. For an expired/used link, request a new one. If the link check failed due to a connection problem, reopen the original email link to retry.

Both forms require **8–128 characters** and reject common, all-digit and account-similar passwords. After an error, re-enter the password fields and correct the displayed validation message.

**Local development:** The default Docker/manual setup saves reset messages to private files instead of delivering email. After requesting a reset locally, list the message files from the repository root:

```sh
docker compose exec web ls -lt /app/.reset-mail
```

Open the newest `.log` file in `src/backend/.reset-mail/` with a text editor and use its reset link in the same local browser. Manual Python setup uses that same folder by default. Keep reset messages private and out of submissions/source control. The default link uses `http://localhost:8000`; use that hostname consistently for the local walkthrough. A developer who changes the local address must also set `PASSWORD_RESET_ORIGIN` for the running backend.

Hosted delivery uses the separately configured email provider; visitors do not configure it. If no message arrives, confirm you entered your saved email, check spam, allow time for delivery, then report the issue to the team. Operators use the [password recovery email runbook](docs/deployment/README.md#password-recovery-email).

## Publish and share quizzes

- **Public:** listed in Browse and playable through its quiz link. Guests can publish public quizzes, but should sign in **before creating** to associate the quiz with their account for later management.
- **Unlisted:** choose this while signed in to publish a quiz available through its share link rather than Browse. Anyone with the link can open it; unlisted is not a restricted invitation/password feature.
- After publishing, use **Share this quiz → Copy link** on the introduction page. If clipboard access fails, select and copy the text manually.
- Signed-in owners can use **My Quizzes → Open and manage sharing** to change **Who can see this quiz?** or **Reset link** for an unlisted quiz. Resetting invalidates the previous unlisted link; send recipients the replacement.
- A `localhost` link works only on the computer running that copy. Share the hosted site's generated link for access by other people. Local accounts, quizzes and results do not sync to the hosted database.

Multiplayer rooms, friends and ghost-score play are not available in the current browser UI.

## Staff QA dashboard

Staff with dashboard-view permission can sign in at `/admin/` and open **QA dashboard** at `/admin/trivia/qaimport/`. This is separate from ordinary player accounts. It shows imported test outcomes, pass rate and defect counts, including stale/error notices. Opening the page does not run tests or fetch live GitHub/Jira data.

Staff with import permission can choose **Refresh**, upload the CI `qa-report.json` and the team's `bugs.csv`, and choose **Import snapshot**. See the [dashboard guide](docs/sprint4/qa-dashboard.md) for report downloads, permissions and metric definitions. Local development superusers have access; public visitors should use the normal quiz pages.

## Troubleshooting

| Symptom | Check and next step |
| --- | --- |
| Docker pipe/daemon connection error | Start Docker Desktop, select Linux containers and wait for the engine. Repeat `docker version` until Server information appears. |
| Compose cannot find a configuration file | Change to the extracted/cloned repository root containing `docker-compose.yml`. |
| Port 8000 is already in use | Stop your other local development instance before starting this one. Do not run both startup methods on the same port. |
| MySQL startup keeps retrying | Inspect `docker compose ps` and `docker compose logs --tail 60 db web`. An existing volume may use credentials different from the current Compose file. Use the matching configuration; deleting the volume would lose data. |
| Site loads without styling | Check access to `cdn.tailwindcss.com` and reload. The current frontend styling needs that external service. |
| Cannot load/save quizzes or submit an answer | Confirm Django is still running and inspect its logs. Hosted users should report the page, action and visible error to the team. Avoid sharing credentials or private data with error reports. |
| Empty quiz list | Create the three-question example above; local databases do not include hosted quizzes. |
| History is empty | Finish an attempt that was started while signed in on the same copy of the site. Guest/incomplete attempts are excluded. |
| Password reset email does not arrive | Hosted: check the saved account email and spam folder; repeated requests are limited. Local: read the private message file as described above; default local setup does not send inbox email. |
| Reset link is invalid or expired | Request a new link and use it within one hour. A successfully used link cannot be reused. For a network failure during link checking, reopen the original email link. |
| Share link no longer works | Ask the owner for the current link; the quiz may be unlisted, reset or removed. |
| Manual run reports `No module named django` | Use the exact `.venv` Python path above and install `src/backend/requirements.txt` with that interpreter. `npm ci` installs JavaScript test tools, not Django. |
| Manual database connection refused/access denied | Start your local MySQL server and check `DB_*` values, database grants and port. The Compose-only database is not reachable from the host by default. |
| Old UI remains after updating source | Refresh the browser; rebuild/restart when dependencies or container startup configuration changed. |

## Testing and technical documentation

Normal users do not need these commands to play. Developers can run backend tests from the repository root inside an already-running local Compose setup:

```sh
docker compose exec web python manage.py test trivia --verbosity 2
```

That default test command selects an isolated SQLite test database; it does not prove production MySQL behavior. CI separately exercises MySQL. Browser tests use the [Playwright setup guide](docs/sprint2/ui-testing.md), its dedicated Python environment and disposable SQLite server. Do not start that test harness as a replacement for the product's normal MySQL setup.

- [Documentation index and historical sprint evidence](docs/README.md)
- [Accounts](docs/accounts.md) and [history/profile behavior](docs/history-and-profile.md)
- [Deployment and recovery runbook](docs/deployment/README.md)
- [CI runs](https://github.com/caytis/team-6-trivia/actions/workflows/ci.yml)
- [README walkthrough verification record](docs/user-manual/sprint4-readme-validation.md)
