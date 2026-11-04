from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("trivia", "0004_restore_quiz_attempt_contract")]

    operations = [
        migrations.AddField(
            model_name="quizattempt", name="owner_token",
            field=models.CharField(blank=True, db_index=True, default="", max_length=64),
        ),
        migrations.AddField(
            model_name="quizattempt", name="question_order",
            field=models.JSONField(blank=True, default=list),
        ),
        migrations.AddField(
            model_name="quizattempt", name="current_position",
            field=models.PositiveIntegerField(default=0),
        ),
        migrations.AddField(
            model_name="quizattempt", name="question_started_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="quizattempt", name="question_deadline",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="quizattempt", name="attempt_deadline",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AlterField(
            model_name="quizresponse", name="points_awarded",
            field=models.IntegerField(default=0),
        ),
        migrations.AddField(
            model_name="quizresponse", name="timed_out",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="quizresponse", name="status",
            field=models.CharField(choices=[("SUBMITTED", "Submitted"), ("TIMED_OUT", "Timed out"), ("UNANSWERED", "Unanswered")], default="SUBMITTED", max_length=12),
        ),
    ]
