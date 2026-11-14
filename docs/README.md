# Team 6 Trivia

A trivia website built with Django and MySQL.

The project currently runs locally; there is no active hosted deployment. The frontend supports quiz creation and play through Django REST Framework APIs, with multiple-choice, true/false, and fill-in-the-blank questions.

See the [illustrated user manual](user-manual/README.md) for numbered startup, browsing, quiz-building, gameplay and results instructions with screenshots. The [teammate walkthrough record](user-manual/teammate-walkthrough.md) is pending independent validation for TRIVIA-13.

## CI/CD and hosting setup

See the [CI/CD and Azure runbook](deployment/README.md) for automatic main deployment design, GitHub owner setup, production Docker configuration, backups and rollback. Deployment remains disabled until the existing test failures and hosting/account prerequisites are resolved. [Dated verification](deployment/evidence/2026-11-07.md) distinguishes local checks from pending GitHub/Azure evidence. The local-development credentials below must never be used on the public host.

## Sprint 2 updates

- Question creation now delegates to `QuestionFactory`, preserving serializer validation and the existing transaction boundary. Three focused regression tests passed before and after extraction.
- Sixteen boundary tests passed for quiz-title length, question points, correct-option indexes, and model validation versus SQLite storage. Cases and execution details are in the **Boundary cases** sheet of the [test register](sprint-2-test-case-register.xlsx).
- [Bug records](sprint2/bugs.csv) now include discovery sprint, affected code, refactoring classification, and evidence. [Cumulative metrics](sprint2/metrics.md) retain the five existing categories and disclose mixed/unknown classifications and uncollected measurements.
- The [design review](sprint2/design.md) documents actual class counts, proposed decomposition, updated UML, and the three-pattern plan. Model decomposition and its migrations remain pending; Simple Factory is implemented and Observer is planned.

See the [Sprint 2 correction records](sprint2/README.md), [refactoring log](sprint2/refactoring-log.md), and [boundary analysis](sprint2/boundary-testing.md) for evidence and remaining acceptance work. Planning items remain unassigned until team planning.

---

## 🐳 Quick Start (Docker — Recommended)

> **Requirements:** [Docker Desktop](https://www.docker.com/products/docker-desktop/) must be installed and running. That's it — no Python, no MySQL, nothing else needed.

From the **root of the repository**, run:

```bash
docker compose up --build
```

Docker will automatically:
1. Pull and start a MySQL 8.4 database
2. Build the Django application image
3. Wait for the database to be fully ready
4. Run all database migrations
5. Create an admin superuser
6. Start the web server

Once you see `Starting Django development server...` in the logs, the app is ready:

| | URL |
|---|---|
| **App** | http://localhost:8000/ |
| **Admin Panel** | http://localhost:8000/admin/ |

**Admin login credentials:**

| Username | Password |
|----------|----------|
| `admin`  | `admin`  |

### Stopping the app

```bash
docker compose down
```

To also delete the database volume (full reset):

```bash
docker compose down -v
```

---

## 🛠️ Development Workflow

You only need to run `docker compose up --build` **once**. After that, your local files are mounted directly into the container — so saving a file is all it takes to see your changes.

### Live code reloading

Django's development server watches for file changes automatically. When you edit and save any `.py` file (views, models, URLs, etc.), you'll see the server restart in the terminal output within a second or two:

```
web-1  | Watching for file changes with StatReloader
web-1  | /app/trivia/views.py changed, reloading.
```

No need to restart Docker or rebuild the image.

### When you DO need to rebuild

Run `docker compose up --build` again if you:

| Scenario | Reason |
|---|---|
| Added a package to `requirements.txt` | `pip install` only runs during image build |
| Changed `Dockerfile` or `entrypoint.sh` | Container config changed |

### Running Django management commands

Use `docker compose exec web` to run commands inside the already-running container:

```bash
# Create a new migration after editing models.py
docker compose exec web python manage.py makemigrations

# Apply migrations
docker compose exec web python manage.py migrate

# Open the Django shell
docker compose exec web python manage.py shell
```

### Full reset

If you want to wipe the database and start completely fresh:

```bash
docker compose down -v   # removes containers AND the database volume
docker compose up --build
```

---

## 🧪 Running Tests

Backend tests use Django's built-in test runner. It automatically switches to a fast in-memory SQLite database when running tests, so **no Docker or MySQL server is required**.

Browser UI regression tests use **Playwright Test**. See [setup and coverage](sprint2/ui-testing.md) and [recorded results](sprint2/ui-test-results.md). After installing the separate Python harness requirements and setting `UI_TEST_PYTHON` as documented, run `npm ci`, `npx playwright install chromium firefox webkit`, and `npm run test:ui`. Playwright starts the real app on a disposable SQLite database. The **UI cases** sheet of the [test register](sprint-2-test-case-register.xlsx) records these cases separately from historical/boundary results.

### Focused local tests

From the repository root, using the local virtual environment:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install 'django>=5.2,<5.3' djangorestframework
.venv/bin/python src/backend/manage.py test trivia.test_sprint2 trivia.test_boundaries --verbosity=2
```

On Windows, use `.venv\Scripts\python.exe` in place of `.venv/bin/python`.

Recorded local runs used Python 3.14.5, Django 5.2.18, and Django REST Framework 3.18.3. The refactoring suite passed 3/3 before and after extraction; the boundary suite passed 16/16. These results validate the selected SQLite-backed flows; they do not establish production MySQL behavior or whole-project coverage. Raw output is in [Sprint 2 evidence](sprint2/evidence/).

Reproduce the class audit and recorded defect counts from the repository root:

```bash
python3 tools/sprint2/report.py
```

### Full-suite status

See the [TRIVIA-12 interim plan and execution report](sprint2/trivia12-testing-report.md) for the consolidated current results, measured coverage, function/requirement mapping and unresolved dependency work.

```bash
.venv/bin/python src/backend/manage.py test trivia --verbosity=2
```

The historical suite currently fails to import the removed `UserAnswer` model. This existing incompatibility is tracked as **BUG-S2-001** in the [bug register](sprint2/bugs.csv). Earlier Sprint 1 pass counts describe historical code and do not represent the current full-suite status.

If Docker is already running, the equivalent focused command is:

```bash
docker compose exec web python manage.py test trivia.test_sprint2 trivia.test_boundaries --verbosity=2
```

See the [historical Sprint 1 QA plan](sprint1_testing_plan.md) for original cases and the [boundary analysis](sprint2/boundary-testing.md) for current limits, techniques, stages, and results.

---

## Creating and Playing Quizzes Locally

After starting the app, open http://localhost:8000/create.html to build a quiz and http://localhost:8000/browse.html to find a quiz to play. The builder supports an existing or new category and multiple-choice, true/false, and fill-in-the-blank questions.

Historical Sprint 2 API list (superseded by the current saved-result API list below):

| Endpoint | Purpose |
|---|---|
| `POST /api/quizzes/build/` | Validate and create a quiz with its questions in one transaction |
| `GET /api/quizzes/<id>/play/` | Return quiz questions and options without accepted answers |
| `POST /api/questions/<id>/check/` | Grade a submitted answer and return feedback and awarded points |

The admin panel remains available at http://localhost:8000/admin/ for managing models and question subtypes.

### Terminal gameplay status

The legacy `play_quiz` management command also imports the removed `UserAnswer` model and is currently blocked by BUG-S2-001. Its quiz-selection boundary cases are recorded as **Blocked**, not passed. Use the browser flow for local gameplay; the command requires schema compatibility work before it can run again.

---

## Manual Setup (without Docker)

<details>
<summary>Click to expand manual setup instructions</summary>

### Requirements
- Python compatible with the installed Django version (local verification used Python 3.14.5)
- MySQL 8.0
- Git

### 1. Clone the Repository
```bash
git clone <repository-url>
cd team-6-trivia
```

### 2. Install MySQL 8.0

1. Download the **MySQL Installer for Windows** from https://dev.mysql.com/downloads/installer/
   - Choose the larger `mysql-installer-community` file (~300 MB)
2. Run the installer and select **"Server only"** as the setup type
3. Leave the default port as **3306**
4. Set a root password when prompted

#### Add MySQL to your PATH (Windows)

1. Press **Win + S** → search "Environment Variables" → "Edit the system environment variables"
2. Under "System variables" find **Path** → **Edit** → **New**
3. Add: `C:\Program Files\MySQL\MySQL Server 8.0\bin`
4. Click OK, then close and reopen your terminal

Verify: `mysql --version`

### 3. Set Up the MySQL Database

**Windows (PowerShell):**
```powershell
Get-Content database\database_setup.sql | mysql -u root -p
```

**macOS / Linux:**
```bash
mysql -u root -p < database/database_setup.sql
```

This creates the `trivia_game` database and a `trivia_user` account (password: `Team6!`).

### 4. Set Up the Backend

```bash
cd src/backend
python -m venv DjangoEnv

# Windows
.\DjangoEnv\Scripts\activate
# macOS / Linux
source DjangoEnv/bin/activate

pip install -r requirements.txt
```

### 5. Run Migrations & Create Admin

```bash
python manage.py migrate
python manage.py createsuperuser
```

### 6. Run the Server

```bash
python manage.py runserver
```

- App: http://127.0.0.1:8000/
- Admin: http://127.0.0.1:8000/admin/

### Troubleshooting

**`mysql` command not found** — Add MySQL bin to PATH (see Step 2), or use the full path:
```powershell
& "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -u root -p
```

**`Can't connect to MySQL server` (Error 10061)** — Start the MySQL service:
```powershell
net start MySQL80
```

**`No module named 'mysqlclient'`** — Make sure your virtual environment is activated before running `pip install`.

</details>


## 2026-11-14: account results, leaderboard and NFR evidence

This dated update supersedes older current-status statements above while retaining their historical results. The full Django suite now imports and runs; UserAnswer compatibility was restored before this change. Browser grading uses TRIVIA-30 attempts and responses, not the disabled `/questions/<id>/check/` endpoint.

Sign in, play a quiz, and wait for **Result saved**. **My history** reopens completed review or resumes an incomplete attempt. Reload retains the URL attempt ID and whole-quiz server deadline. If saving fails, **Retry saving result** uses the same ID. Guest play remains session-bound and is never retroactively attached to an account. New attempts use snapshotted question points, wrong/unanswered/timeout zero; old unsnapshotted runs retain historical grading. **Quiz leaderboard** shows one best account result per content version, shared ranks and 20-player pages. Public username is the display name.

| Endpoint | Current use |
|---|---|
| POST `/api/quiz-attempts/` | Start server-owned attempt with immutable content/version |
| POST `/api/quiz-responses/` | Persist/grade ordered response, safe exact retry |
| POST `/api/quiz-attempts/<id>/complete/` | Idempotent final score from recorded answers |
| GET `/api/quiz-attempts/<id>/` and `/result/` | Private resume/review |
| GET `/api/quiz-attempts/mine/?page=1` | Signed-in private history (20 rows) |
| GET `/api/quizzes/<id>/leaderboard/?page=1&version=<hash>` | Visibility-checked version ranking; defaults to current content |

Apply migrations 0009–0010 with the normal Compose startup. Preserve the database volume when restarting. For a reviewable demonstration and exact validation status see [saved-result verification](sprint3/saved-results-verification.md); the [illustrated manual](user-manual/README.md) contains the new screens. Architecture feedback is reconciled in [section 10](Architecture%20Diagram%20Guide.md#10-2026-11-14-implementation-and-nfr-reconciliation-trivia-2021-parent-trivia-45) and [TRIVIA-23 section 8](prototypes/trivia23/README.md#8-product-nfr-verification-addendum-2026-11-14). Docker/MySQL restart, production capacity/recovery and branded browser sign-off require their own evidence; SQLite/browser checks do not establish them.
