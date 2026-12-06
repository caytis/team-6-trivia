# Team 6 Trivia

A trivia website built with Django and MySQL.

**Hosted site:** [Team 6 Trivia](https://t6trivia.northcentralus.cloudapp.azure.com).

The frontend supports quiz creation and play through Django REST Framework APIs, with multiple-choice, true/false, and fill-in-the-blank questions. Guests can browse and play without installing software. Optional accounts provide history, profile pages and saved-history statistics; see [accounts](accounts.md) and [history/profile](history-and-profile.md). Jordan reported a successful public home/create/play/results/styling walkthrough on [November 14, 2026](deployment/evidence/2026-11-14.md).

Start with the [root README user manual](../README.md) for the running environment, complete startup commands and current user workflows. The [illustrated walkthrough](user-manual/README.md) supplements those instructions with dated screenshots. Final Sprint 4 validation is tracked in the [README verification record](user-manual/sprint4-readme-validation.md); the earlier teammate record remains historical.

The [Sprint 4 leaderboard and Play again specification](leaderboard-and-play-again.md) documents the ranking rules, the public display-name change, API, TRIVIA-43 audit, tests and demo. The [Sprint 4 catalog specification](catalog.md) documents combined search/category/difficulty filtering, mixed-difficulty semantics, pagination, API compatibility, demo steps and test evidence. The [Sprint 4 cumulative test register](sprint4/test-case-register.xlsx) retains Sprint 3 history and adds the catalog cases and executions.

## CI/CD and hosting setup

Pull requests targeting `main` and pushes to `main` run CI. A passing push to `main` publishes the tested image to GHCR and triggers CD when `DEPLOY_ENABLED=true`; deployment also checks that the commit is still the latest `main`. This includes direct pushes and PR merges. PR checks alone do not deploy.

The enabled school deployment uses GitHub OIDC and Azure VM Run Command. The Azure VM runs Caddy for HTTPS/static files, Gunicorn/Django, and internal MySQL 8.4 with persistent volumes. See the [deployment architecture](Architecture%20Diagram%20Guide.md#10-current-hosting-and-deployment-2026-11-15) and [operations runbook](deployment/README.md) for access, migrations, backups, health checks and rollback. The recorded hosting deadline is **December 13, 2026, 07:00 UTC (midnight in Denver)**; VM deallocation does not remove storage or public-IP charges.

The [November 7 record](deployment/evidence/2026-11-07.md) preserves historical failures and setup steps. Current closeout evidence is linked in the runbook. All Docker commands and default credentials below are for **local development**, not the hosted environment.

## Sprint 2 updates

- Question creation now delegates to `QuestionFactory`, preserving serializer validation and the existing transaction boundary. Three focused regression tests passed before and after extraction.
- Sixteen boundary tests passed for quiz-title length, question points, correct-option indexes, and model validation versus SQLite storage. Cases and execution details are in the **Boundary cases** sheet of the [test register](sprint-2-test-case-register.xlsx).
- [Bug records](sprint2/bugs.csv) now include discovery sprint, affected code, refactoring classification, and evidence. [Cumulative metrics](sprint2/metrics.md) retain the five existing categories and disclose mixed/unknown classifications and uncollected measurements.
- The [design review](sprint2/design.md) documents actual class counts, proposed decomposition, updated UML, and the three-pattern plan. Model decomposition and its migrations remain pending; Simple Factory is implemented and Observer is planned.

See the [Sprint 2 correction records](sprint2/README.md), [refactoring log](sprint2/refactoring-log.md), and [boundary analysis](sprint2/boundary-testing.md) for evidence and remaining acceptance work. Planning items remain unassigned until team planning.

---

## Run the product

Follow the [root README user manual](../README.md#start-a-local-copy-with-docker). It is the authoritative setup guide for Docker and optional manual Python/MySQL execution. No separate frontend server or npm installation is needed to use the product.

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

Backend tests use Django's built-in test runner. The default local test command selects SQLite, so **no Docker or MySQL server is required**. CI separately runs the suite against SQLite and disposable MySQL 8.4, checks migrations and Terraform, runs Playwright in Chromium/Firefox/WebKit, and smoke-tests the production image. Automated test databases are separate from hosted data.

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

See the [TRIVIA-12 interim plan and execution report](sprint2/trivia12-testing-report.md) for its dated Sprint 2 results, measured coverage and function/requirement mapping. That report retains its original scope; consult CI for the current commit.

```bash
.venv/bin/python src/backend/manage.py test trivia --verbosity=2
```

The earlier `UserAnswer` import/schema incompatibility and subsequent gameplay failures are historical findings; the compatibility models, command and tests have since been updated. Preserve the original [bug register](sprint2/bugs.csv) and [dated follow-up](deployment/evidence/2026-11-07.md), but use the current [CI runs](https://github.com/caytis/team-6-trivia/actions/workflows/ci.yml) for the result of a particular commit. Historical Sprint 1/Sprint 2 counts do not describe the current suite.

If Docker is already running, the equivalent focused command is:

```bash
docker compose exec web python manage.py test trivia.test_sprint2 trivia.test_boundaries --verbosity=2
```

See the [historical Sprint 1 QA plan](sprint1_testing_plan.md) for original cases and the [boundary analysis](sprint2/boundary-testing.md) for current limits, techniques, stages, and results.

---

## Quiz workflows and API reference

Use the [root user manual](../README.md#create-and-play-your-first-quiz) for current quiz creation, timer, public/unlisted sharing, gameplay, accounts, history and profile instructions. Screenshots in the [illustrated guide](user-manual/README.md) retain their original dates.

The frontend uses these API actions:

| Endpoint | Purpose |
|---|---|
| `POST /api/quizzes/build/` | Validate and create a quiz with its questions in one transaction |
| `GET /api/quizzes/<id>/play/` | Return quiz questions and options without accepted answers |
| `POST /api/quiz-attempts/` | Start a session-bound attempt and obtain stored question order/deadline |
| `POST /api/quiz-responses/` | Submit the current answer for server-side grading and persistence |
| `POST /api/quiz-attempts/<id>/complete/` | Finalize the attempt and return results/comparison |
| `GET /api/quizzes/<id>/leaderboard/` | Best score per signed-in player for one quiz version, ranked, 20 per page (display names are public) |
| `GET /api/history/<id>/play-again/` | Read-only check that a past result's quiz can be started again, and whether it changed |

The old `/api/questions/<id>/check/` action rejects standalone grading; the browser uses the attempt/response flow. Current scoring awards 1 for a correct answer and 0 for an incorrect or timed-out answer, regardless of the builder's question-point attributes.

The admin panel remains available at http://localhost:8000/admin/ for managing models and question subtypes.

### Terminal gameplay status

The `play_quiz` management command uses the restored compatibility models and shared grading logic. Run it locally with `docker compose exec web python manage.py play_quiz`. Historical blocked boundary cases remain historical evidence; the public-site walkthrough validates the browser flow and does not establish a new CLI walkthrough.

---

## Manual setup without Docker

See the [current Python and MySQL instructions](../README.md#optional-manual-python-and-mysql-setup). They use MySQL 8.4 and explicit process environment variables; the default settings do not automatically load a `.env` file.

Sprint 4: [implemented design patterns](sprint4/design/design-patterns-correction.md) and [profile statistics verification/demo](sprint4/profile-patterns-verification.md).

## Password change and recovery

**Profile** lets signed-in players change their password. **Forgot password?** on the sign-in page starts recovery by email. See the [profile guide](history-and-profile.md), [account API](accounts.md), and [verification and demo](sprint3/password-verification-2026-12-03.md).
