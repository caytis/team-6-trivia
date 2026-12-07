from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("trivia", "0011_quiz_attempt_version")]

    operations = [
        # Old categories cannot be reconstructed reliably. Leave historical rows unknown.
        migrations.AddField(
            model_name="quizattempt",
            name="category_snapshot",
            field=models.JSONField(null=True, blank=True, default=None),
        ),
    ]
