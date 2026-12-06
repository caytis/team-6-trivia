from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [("trivia", "0011_quiz_attempt_version")]

    operations = [
        migrations.AddField(
            model_name="quiz",
            name="creator_token",
            field=models.CharField(blank=True, default="", editable=False, max_length=64),
        ),
    ]
