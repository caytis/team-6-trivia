# team 6 trivia
 trivia website
## Requirements
    Python 3
    mysequel

## Database Setup

### Clone the repository
Clone the repository and move to project folder:

git clone <repository-url>
cd team-6-trivia

### Set Up The MySQL Database
Start MySQL and run provided setup file:
    mysql -u root -p < database/database_setup.sql
    Enter your own MySQL Password
### Set Up The Backend
Move into backend directory
    cd src/backend
create a python virtual environment
    python -m venv DjangoEnv
#### Activate The Virtual Environment
#### Windows
    DjangoEnv\Scripts\activate
#### MacOS/Linux
    source DjangoEnv/bin/activate
#### All Operating Systems
pip install -r requirements.txt
### Configure the database
Database settings should be:
    Database: trivia_game
    User: trivia_user
    Host: localhost
    Port: 3306
The default password is Team6!
### Run Django Migrations
From:
    src/backend
Run:
    python manage.py migrate
### Create an Admin Account
Run:
    python manage.py createsuperuser
Follow prompts using username and password you'll remember
### Run the Backend
In src/backend run:
    python manage.py runserver
Backend will be running at:
    http://127.0.0.1:8000/