"""Signed-in quiz history: the current user's completed attempts and their saved summaries."""
from django.core.paginator import EmptyPage, Paginator
from django.http import JsonResponse
from django.views.decorators.http import require_GET

from .auth_views import current_profile
from .models import QuizAttempt, QuizResponse

DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 50


def _total(attempt):
    """Points available: one per question in the order saved when the attempt started."""
    return len(attempt.question_order) or attempt.responses.count()


def _percent(score, total):
    return round(100 * score / total) if total > 0 else None


def _title(attempt):
    return attempt.quiz_title or (attempt.quiz.title if attempt.quiz_id else "") or "Untitled quiz"


def _summary(attempt, total=None):
    total = _total(attempt) if total is None else total
    return {
        "id": attempt.pk,
        "quiz_id": attempt.quiz_id,
        "quiz_title": _title(attempt),
        "quiz_available": attempt.quiz_id is not None,
        "completed_at": attempt.completed_at,
        "score": attempt.score,
        "total": total,
        "percent": _percent(attempt.score, total),
    }


def _int_param(request, name, default, low, high):
    raw = request.GET.get(name)
    if raw is None or raw == "":
        return default, None
    try:
        value = int(raw)
    except ValueError:
        return None, f"{name} must be a whole number."
    if not low <= value <= high:
        return None, f"{name} must be between {low} and {high}."
    return value, None


def _own_completed(profile):
    return (
        QuizAttempt.objects.filter(user=profile, completed_at__isnull=False)
        .select_related("quiz")
        .order_by("-completed_at", "-pk")  # the pk breaks ties so paging is stable
    )


@require_GET
def history_list(request):
    profile = current_profile(request)
    if profile is None:
        return JsonResponse({"detail": "Sign in to view your history."}, status=401)
    size, error = _int_param(request, "page_size", DEFAULT_PAGE_SIZE, 1, MAX_PAGE_SIZE)
    page_number, error2 = _int_param(request, "page", 1, 1, 10**9)
    if error or error2:
        return JsonResponse({"detail": error or error2}, status=400)
    paginator = Paginator(_own_completed(profile), size)
    try:
        page = paginator.page(page_number)
    except EmptyPage:
        return JsonResponse({"detail": "That page does not exist."}, status=404)
    return JsonResponse({
        "count": paginator.count,
        "page": page.number,
        "page_size": size,
        "total_pages": paginator.num_pages,
        "next_page": page.next_page_number() if page.has_next() else None,
        "previous_page": page.previous_page_number() if page.has_previous() else None,
        "results": [_summary(attempt) for attempt in page.object_list],
    })


@require_GET
def history_detail(request, pk):
    profile = current_profile(request)
    if profile is None:
        return JsonResponse({"detail": "Sign in to view your history."}, status=401)
    # Another person's id, an unfinished attempt and a missing id all look the same.
    attempt = _own_completed(profile).filter(pk=pk).first()
    if attempt is None:
        return JsonResponse({"detail": "That result was not found."}, status=404)
    order = list(attempt.question_order)
    rows = []
    # Rows keep the quiz order saved with the attempt. Rows whose question was later deleted keep their snapshot.
    def position(response):
        qid = response.question_id
        return order.index(qid) if qid in order else len(order) + response.pk
    for response in sorted(attempt.responses.all(), key=position):
        rows.append({
            "position": len(rows) + 1,
            "question_text": response.question_text or "Question text is no longer available.",
            "question_type": response.question_type,
            "answer_text": response.answer_text,
            "status": response.status,
            "is_correct": response.is_correct,
            "points_awarded": response.points_awarded,
            "correct_answer": response.correct_answer_text or None,
            "question_available": response.question_id is not None,
        })
    total = _total(attempt)
    data = _summary(attempt, total)
    data["responses"] = rows
    return JsonResponse(data)
