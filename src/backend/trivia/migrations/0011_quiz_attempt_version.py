"""Record which version of a quiz each attempt was played against (leaderboard and retake comparison)."""
import hashlib

from django.db import migrations, models


def _key(question_ids):
    # Same rule as trivia.models.quiz_version_key, copied so this migration never changes.
    return hashlib.sha1(",".join(str(pk) for pk in question_ids).encode()).hexdigest()[:12]


def backfill_versions(apps, schema_editor):
    """Derive the version from the question order saved with each attempt.

    An attempt with no saved order falls back to the quiz's current questions. An attempt whose
    quiz was deleted and has no saved order stays blank, so it never matches any leaderboard.
    """
    QuizAttempt = apps.get_model("trivia", "QuizAttempt")
    Question = apps.get_model("trivia", "Question")
    for attempt in QuizAttempt.objects.filter(quiz_version="").iterator():
        order = list(attempt.question_order or [])
        if not order and attempt.quiz_id:
            order = list(Question.objects.filter(quiz_id=attempt.quiz_id).order_by("id").values_list("id", flat=True))
        if order:
            attempt.quiz_version = _key(order)
            attempt.save(update_fields=["quiz_version"])


class Migration(migrations.Migration):

    dependencies = [
        ("trivia", "0010_qa_dashboard_import"),
    ]

    operations = [
        migrations.AddField(
            model_name="quizattempt",
            name="quiz_version",
            field=models.CharField(blank=True, db_index=True, default="", max_length=16),
        ),
        migrations.RunPython(backfill_versions, migrations.RunPython.noop),
    ]
