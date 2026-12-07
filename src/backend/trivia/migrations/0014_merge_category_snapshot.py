from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("trivia", "0013_merge_password_and_quiz_updates"),
        ("trivia", "0012_quiz_attempt_category_snapshot"),
    ]

    operations = []
