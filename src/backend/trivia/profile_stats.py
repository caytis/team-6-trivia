"""Compute private profile statistics from saved completed attempts only."""
from fractions import Fraction
from django.db.models import Count
from .models import QuizAttempt


def profile_statistics(profile):
    # Use the same denominator as history: saved order, then saved response count.
    attempts = (QuizAttempt.objects.filter(user=profile, completed_at__isnull=False)
                .annotate(response_count=Count("responses"))
                .order_by("completed_at", "pk"))
    count = 0
    scores = []
    categories = {}
    for attempt in attempts.iterator(chunk_size=500):
        count += 1
        possible = len(attempt.question_order) or attempt.response_count
        if not possible:
            continue
        percentage = Fraction(100 * attempt.score, possible)
        scores.append(percentage)
        snapshot = attempt.category_snapshot
        if not snapshot or not snapshot.get("id") or not snapshot.get("name"):
            continue
        # Group by saved identity, use the latest eligible attempt's saved label.
        category = categories.setdefault(snapshot["id"], {"scores": [], "name": ""})
        category["name"] = snapshot["name"]
        category["scores"].append(percentage)

    means = {key: sum(row["scores"]) / len(row["scores"]) for key, row in categories.items()}
    best = max(means.values(), default=None)
    # Match the existing history display's nearest-integer, ties-to-even rounding.
    return {
        "attempt_count": count,
        "scored_attempt_count": len(scores),
        "average_percent": round(sum(scores) / len(scores)) if scores else None,
        "best_categories": [
            {"id": key, "name": categories[key]["name"], "attempt_count": len(categories[key]["scores"]),
             "average_percent": round(means[key])}
            for key in sorted(means) if means[key] == best
        ],
    }
