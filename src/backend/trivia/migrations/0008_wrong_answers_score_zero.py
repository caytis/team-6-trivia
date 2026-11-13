from django.db import migrations
from django.db.models import Sum


def wrong_answers_score_zero(apps, schema_editor):
    """Sprint 3 scoring rule: a wrong answer is 0, not -1. Re-score saved answers and attempts to match."""
    QuizResponse = apps.get_model("trivia", "QuizResponse")
    QuizAttempt = apps.get_model("trivia", "QuizAttempt")
    affected = set(QuizResponse.objects.filter(points_awarded__lt=0).values_list("attempt_id", flat=True))
    QuizResponse.objects.filter(points_awarded__lt=0).update(points_awarded=0)
    for attempt in QuizAttempt.objects.filter(pk__in=affected) | QuizAttempt.objects.filter(score__lt=0):
        attempt.score = attempt.responses.aggregate(total=Sum("points_awarded"))["total"] or 0
        attempt.save(update_fields=["score"])


class Migration(migrations.Migration):
    dependencies = [
        ("trivia", "0007_quiz_sharing"),
    ]

    # Not reversible: the old -1 values are not kept.
    operations = [migrations.RunPython(wrong_answers_score_zero, migrations.RunPython.noop)]
