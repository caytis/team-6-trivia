from django.db import migrations, models
import django.db.models.deletion

import trivia.models


def fill_share_tokens(apps, schema_editor):
    Quiz = apps.get_model("trivia", "Quiz")
    for quiz in Quiz.objects.filter(share_token__isnull=True):
        quiz.share_token = trivia.models.new_share_token()
        quiz.save(update_fields=["share_token"])


class Migration(migrations.Migration):
    """Quiz owner, visibility and share token. Existing quizzes stay public with no owner."""

    dependencies = [
        ("trivia", "0006_user_auth_link"),
    ]

    operations = [
        migrations.AddField(
            model_name="quiz",
            name="owner",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                                    related_name="owned_quizzes", to="trivia.user"),
        ),
        migrations.AddField(
            model_name="quiz",
            name="visibility",
            field=models.CharField(choices=[("PUBLIC", "Public"), ("UNLISTED", "Unlisted")], default="PUBLIC",
                                   max_length=10),
        ),
        # Unique tokens need one value per row: add nullable, fill, then make unique.
        migrations.AddField(
            model_name="quiz",
            name="share_token",
            field=models.CharField(editable=False, max_length=32, null=True),
        ),
        migrations.RunPython(fill_share_tokens, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="quiz",
            name="share_token",
            field=models.CharField(default=trivia.models.new_share_token, editable=False, max_length=32, unique=True),
        ),
    ]
