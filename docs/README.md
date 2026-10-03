# Team 6 Trivia

A trivia website built with Django and MySQL.

---

## 🐳 Quick Start (Docker — Recommended)

> **Requirements:** [Docker Desktop](https://www.docker.com/products/docker-desktop/) must be installed and running. That's it — no Python, no MySQL, nothing else needed.

From the **root of the repository**, run:

```bash
docker compose up --build
```

Docker will automatically:
1. Pull and start a MySQL 8.0 database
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

The test suite uses Django's built-in test runner. It automatically switches to a fast in-memory SQLite database when running tests, so **no Docker or MySQL server is required**.

### Option 1 — Local (recommended, no Docker needed)

```powershell
# From src/backend with the virtual environment active:
cd src\backend
.\DjangoEnv\Scripts\activate
python manage.py test trivia --verbosity=2
```

### Option 2 — Inside Docker (if already running)

```bash
docker compose exec web python manage.py test trivia --verbosity=2
```

### Expected output

```
Ran 48 tests in 0.068s

OK
```

### Useful flags

| Command | What it does |
|---|---|
| `python manage.py test trivia` | Run all tests (minimal output) |
| `python manage.py test trivia --verbosity=2` | Show each test name as it runs |
| `python manage.py test trivia.tests.ScoreCalculatorTests` | Run one test class |
| `python manage.py test trivia.tests.ScoreCalculatorTests.test_mixed_answers` | Run a single test |

> See [`docs/sprint1_testing_plan.md`](sprint1_testing_plan.md) for the full test case descriptions and QA plan.

---

## Playing a Quiz from the Terminal

Quizzes are played through a Django management command. With the app running (`docker compose up`), open a second terminal tab in the project root and run:

```bash
docker compose exec web python manage.py play_quiz
```

You'll be asked for your name, then shown a numbered list of available quizzes. Select one by number, then answer each question by typing the letter of your choice (A, B, C...) and pressing Enter. The correct answer is revealed immediately after each question, and your final score is shown once the quiz is complete.

> **Note:** You need the app already running in order to play. If you don't want to dedicate a whole terminal window to watching logs, start Docker in detached mode instead:
>
> ```bash
> docker compose up -d
> ```
>
> This frees up your terminal immediately. You can then run `play_quiz` and any other command in that same window. To check the logs later, run:
>
> ```bash
> docker compose logs -f web
> ```

---

## Creating a Quiz

Quizzes are currently created through the Django admin panel at http://localhost:8000/admin/.

### 1. Create the quiz

1. Go to **Trivia → Quizzes → Add Quiz**
2. Enter a **Title** and **Description**
3. Scroll down to the **Questions** section on the same page and enter your question text, one row per question (click **Add another Question** for more)
4. Click **Save**

### 2. Add answer choices

Choices are added separately, after the quiz itself has been saved:

1. Go to **Trivia → Questions**
2. Click into a question
3. Scroll to the **Choices** section and enter each answer option, one per row (click **Add another Choice** for more)
4. Check **Is correct** on exactly one row, the rest should stay unchecked
5. Click **Save**
6. Repeat for every other question in the quiz

### 3. Test it

```bash
docker compose exec web python manage.py play_quiz
```

Play through the quiz you just created to confirm every question and answer behaves the way you expect.

---

## Manual Setup (without Docker)

<details>
<summary>Click to expand manual setup instructions</summary>

### Requirements
- Python 3.8+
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
