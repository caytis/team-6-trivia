# Team 6 Trivia
A trivia website built with Django and MySQL.

## Requirements
- Python 3.8+
- MySQL 8.0
- Git

---

## 1. Clone the Repository
```bash
git clone <repository-url>
cd team-6-trivia
```

---

## 2. Install MySQL 8.0

If MySQL is not already installed:

1. Download the **MySQL Installer for Windows** from https://dev.mysql.com/downloads/installer/
   - Choose the larger `mysql-installer-community` file (~300 MB)
2. Run the installer and select **"Server only"** as the setup type
3. Leave the default port as **3306**
4. When prompted, set a root password — **write it down**, you'll need it in the next step

### Add MySQL to your PATH (Windows)
After installation, add MySQL to your system PATH so the `mysql` command works from any terminal:

1. Press **Win + S** → search "Environment Variables" → click "Edit the system environment variables"
2. Click **Environment Variables** → under "System variables" find **Path** → click **Edit**
3. Click **New** and add: `C:\Program Files\MySQL\MySQL Server 8.0\bin`
4. Click OK on all dialogs, then **close your current terminal and open a brand new one** (existing terminals won't pick up the change)

Verify it works:
```bash
mysql --version
```

---

## 3. Set Up the MySQL Database

Make sure the MySQL service is running, then run the provided setup script.

### Windows (PowerShell)
PowerShell does not support `<` input redirection. Use this instead:
```powershell
Get-Content database\database_setup.sql | mysql -u root -p
```
Enter your root password when prompted.

### macOS / Linux
```bash
mysql -u root -p < database/database_setup.sql
```

This script will:
- Create the `trivia_game` database
- Create a `trivia_user` account with password `Team6!`
- Grant the user full access to the database

---

## 4. Set Up the Backend

### Navigate to the backend directory
```bash
cd src/backend
```

### Create a Python virtual environment
```bash
python -m venv DjangoEnv
```

### Activate the virtual environment

**Windows:**
```powershell
.\DjangoEnv\Scripts\activate
```

**macOS / Linux:**
```bash
source DjangoEnv/bin/activate
```

### Install dependencies
```bash
pip install -r requirements.txt
```

---

## 5. Database Configuration

The database settings in `src/backend/backend/settings.py` are already configured to match the setup script:

| Setting  | Value        |
|----------|--------------|
| Database | trivia_game  |
| User     | trivia_user  |
| Password | Team6!       |
| Host     | localhost    |
| Port     | 3306         |

No changes needed unless you customized the setup script.

---

## 6. Run Django Migrations

From `src/backend` with the virtual environment active:
```bash
python manage.py migrate
```

---

## 7. Create an Admin Account
```bash
python manage.py createsuperuser
```
Follow the prompts to set a username and password you'll remember.

---

## 8. Run the Backend

```bash
python manage.py runserver
```

The backend will be running at: http://127.0.0.1:8000/

The Django admin panel is available at: http://127.0.0.1:8000/admin/

---

## Troubleshooting

**`mysql` command not found on Windows**
MySQL is installed but not on your PATH. Either add `C:\Program Files\MySQL\MySQL Server 8.0\bin` to your PATH (see Step 2), or prefix all `mysql` commands with the full path:
```powershell
& "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -u root -p
```

**`The '<' operator is reserved for future use` (PowerShell)**
PowerShell does not support the `<` redirection operator. Use the `Get-Content | mysql` approach shown in Step 3.

**`Can't connect to MySQL server` (Error 10061)**
The MySQL service is not running. Start it from an administrator PowerShell:
```powershell
net start MySQL80
```

**`Access denied for user 'root'`**
The password you entered is incorrect. If you've forgotten your root password, uninstall and reinstall MySQL cleanly — see Step 2.

**`No module named 'mysqlclient'`**
Make sure your virtual environment is activated before running `pip install -r requirements.txt`.