"""Per-quiz leaderboard: each signed-in player's best completed score for one version of a quiz.

Rules (documented in docs/leaderboard-and-play-again.md):
* Only completed attempts linked to an active signed-in account count. Guest, unfinished and
  invalid (score outside 0..possible) attempts are left out.
* One row per player: their best score for the version. A worse retake never lowers it.
* A quiz version is the ordered list of question IDs an attempt was played against, so scores for
  different versions of a quiz are never mixed.
* Highest score first. Equal scores share a competition rank (1, 1, 3). Ties are listed by display
  name, then account id, so paging is stable.
* The name shown is the profile display name, or the username when it is blank. This is public.
  Nothing else about the player (email, credentials, answers, history) is returned.
"""
import re

from django.core.paginator import EmptyPage, Paginator
from django.db.models import Max, Value
from django.db.models.functions import Coalesce, Lower, NullIf
from django.http import JsonResponse
from django.views.decorators.http import require_GET

from .auth_views import current_profile
from .history_views import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE, _int_param
from .models import Quiz, QuizAttempt, Visibility

VERSION_RE = re.compile(r"^[0-9a-f]{1,16}$")
UNAVAILABLE = {"detail": "This quiz is not available."}


def can_view_quiz(quiz, profile, share_token=""):
    """Same visibility rule as playing: public, the owner's own, or an unlisted quiz with its link."""
    if quiz.visibility == Visibility.PUBLIC:
        return True
    if profile is not None and quiz.owner_id == profile.pk:
        return True
    return quiz.visibility == Visibility.UNLISTED and bool(share_token) and share_token == quiz.share_token


def best_scores(quiz, version, possible):
    """One row per player: their best score. `possible` bounds valid scores when it is known."""
    attempts = QuizAttempt.objects.filter(
        quiz=quiz, quiz_version=version, completed_at__isnull=False,
        user__isnull=False, user__is_active=True, score__gte=0,
    )
    if possible is not None:
        attempts = attempts.filter(score__lte=possible)
    return attempts


def _ranked(attempts):
    return (
        attempts.values("user_id", "user__username", "user__display_name")
        .annotate(best=Max("score"))
        .annotate(sort_name=Lower(Coalesce(NullIf("user__display_name", Value("")), "user__username")))
        .order_by("-best", "sort_name", "user_id")
    )


@require_GET
def quiz_leaderboard(request, pk):
    profile = current_profile(request)
    quiz = Quiz.objects.filter(pk=pk).first()
    # A hidden quiz looks the same as a missing one.
    if quiz is None or not can_view_quiz(quiz, profile, request.GET.get("share_token", "")):
        return JsonResponse(UNAVAILABLE, status=404)
    size, error = _int_param(request, "page_size", DEFAULT_PAGE_SIZE, 1, MAX_PAGE_SIZE)
    page_number, error2 = _int_param(request, "page", 1, 1, 10**9)
    if error or error2:
        return JsonResponse({"detail": error or error2}, status=400)

    current = quiz.version_key()
    version = request.GET.get("version", "") or current
    if not VERSION_RE.match(version):
        return JsonResponse({"detail": "version is not valid."}, status=400)
    if version == current:
        possible = quiz.questions.count()
    else:
        order = QuizAttempt.objects.filter(quiz=quiz, quiz_version=version).values_list("question_order", flat=True).first()
        if order is None:
            return JsonResponse({"detail": "That version of the quiz has no results."}, status=404)
        possible = len(order)

    ranked = _ranked(best_scores(quiz, version, possible))
    paginator = Paginator(ranked, size)
    try:
        page = paginator.page(page_number)
    except EmptyPage:
        return JsonResponse({"detail": "That page does not exist."}, status=404)

    rows = list(page.object_list)
    offset = (page.number - 1) * size
    results, rank = [], None
    for index, row in enumerate(rows):
        if index == 0:
            # Players tied across the page boundary keep the rank they already have.
            rank = ranked.filter(best__gt=row["best"]).count() + 1
        elif row["best"] != rows[index - 1]["best"]:
            rank = offset + index + 1
        results.append({
            "rank": rank,
            "display_name": row["user__display_name"] or row["user__username"],
            "score": row["best"],
            "possible": possible,
            "is_you": profile is not None and row["user_id"] == profile.pk,
        })

    you = None
    if profile is not None:
        mine = best_scores(quiz, version, possible).filter(user=profile).aggregate(best=Max("score"))["best"]
        if mine is not None:
            you = {"rank": ranked.filter(best__gt=mine).count() + 1, "score": mine, "possible": possible}

    return JsonResponse({
        "quiz": {"id": quiz.pk, "title": quiz.title},
        "version": version,
        "is_current_version": version == current,
        "possible": possible,
        "count": paginator.count,
        "page": page.number,
        "page_size": size,
        "total_pages": paginator.num_pages,
        "next_page": page.next_page_number() if page.has_next() else None,
        "previous_page": page.previous_page_number() if page.has_previous() else None,
        "results": results,
        "you": you,
    })
