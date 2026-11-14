
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.exceptions import NotAuthenticated, PermissionDenied, ValidationError
from rest_framework.permissions import BasePermission
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from secrets import token_urlsafe
from datetime import timedelta
from .auth_views import current_profile
from .attempt_service import complete_attempt, quiz_score_stats, public_correct_answer, submit_response
from .models import (
    Visibility,
    User,
    Category,
    Quiz,
    Question,
    MultipleChoiceQuestion,
    TrueFalseQuestion,
    FillInTheBlankQuestion,
    Choice,
    GameSession,
    Player,
    Answer,
    Leaderboard,
    LeaderboardEntry,
    GameResult,
    QuizAttempt,
    QuizResponse,
)
from .serializers import (
    UserSerializer,
    CategorySerializer,
    QuizSerializer,
    PlayQuestionSerializer,
    QuizBuilderSerializer,
    QuestionSerializer,
    MultipleChoiceQuestionSerializer,
    TrueFalseQuestionSerializer,
    FillInTheBlankQuestionSerializer,
    ChoiceSerializer,
    GameSessionSerializer,
    PlayerSerializer,
    AnswerSerializer,
    LeaderboardSerializer,
    LeaderboardEntrySerializer,
    GameResultSerializer,
    QuizAttemptSerializer,
    QuizResponseSerializer,
)


class IsSignedInWithProfile(BasePermission):
    """Server-side gate: a signed-in, active user who has an active trivia profile."""

    def has_permission(self, request, view):
        from .auth_views import current_profile

        return current_profile(request._request) is not None


class OwnRecordsMixin:
    """Signed-in users see only their own rows; everyone else gets 401/403."""

    permission_classes = [IsSignedInWithProfile]
    owner_field = "user"

    def get_queryset(self):
        from .auth_views import current_profile

        profile = current_profile(self.request._request)
        value = profile.pk if self.owner_field == "id" else profile
        return super().get_queryset().filter(**{self.owner_field: value})


class UserViewSet(OwnRecordsMixin, viewsets.ReadOnlyModelViewSet):
    """Only the signed-in user's own account (no directory of other users)."""

    queryset = User.objects.all()
    serializer_class = UserSerializer
    owner_field = "id"


class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer


class QuizViewSet(viewsets.ModelViewSet):
    queryset = Quiz.objects.select_related("category", "owner").order_by("-created_at")
    serializer_class = QuizSerializer

    def get_serializer_context(self):
        return {**super().get_serializer_context(), "profile": current_profile(self.request)}

    def get_queryset(self):
        qs = super().get_queryset()
        if self.action == "list":
            return qs.filter(visibility=Visibility.PUBLIC)
        # By ID: public quizzes, plus the requester's own unlisted ones. Others need the share link.
        visible = Q(visibility=Visibility.PUBLIC)
        profile = current_profile(self.request)
        if profile:
            visible |= Q(owner=profile)
        return qs.filter(visible)

    def _require_owner(self, quiz):
        # Quizzes with an owner can only be changed by that owner. Guest-created
        # quizzes (no owner) keep the earlier open behavior.
        profile = current_profile(self.request)
        if quiz.owner_id is not None and (profile is None or quiz.owner_id != profile.id):
            raise PermissionDenied("Only the quiz owner can change this quiz.")

    def perform_update(self, serializer):
        self._require_owner(serializer.instance)
        serializer.save()

    def perform_destroy(self, instance):
        self._require_owner(instance)
        instance.delete()

    def _owned(self, pk):
        profile = current_profile(self.request)
        if profile is None:
            raise NotAuthenticated("Sign in to manage sharing.")
        quiz = get_object_or_404(self.queryset, pk=pk)
        if quiz.owner_id != profile.id:
            raise PermissionDenied("Only the quiz owner can manage sharing.")
        return quiz

    def _play_response(self, quiz):
        questions = (
            quiz.questions.select_related(
                "multiplechoicequestion", "truefalsequestion", "fillintheblankquestion"
            )
            .prefetch_related("multiplechoicequestion__options")
            .order_by("id")
        )
        return Response({
            "quiz": QuizSerializer(quiz, context=self.get_serializer_context()).data,
            "questions": PlayQuestionSerializer(questions, many=True).data,
        })

    @action(detail=True, methods=["get"])
    def leaderboard(self, request, pk=None):
        """One best completed account result per immutable content version."""
        from django.db.models import Max
        from .attempt_service import snapshot_quiz
        quiz = self.get_object()  # enforce publication visibility before exposing names
        _, current_version = snapshot_quiz(quiz)
        version = request.query_params.get("version", current_version)
        try:
            page = int(request.query_params.get("page", 1))
            if page < 1 or page > 100000:
                raise ValueError
        except ValueError:
            raise ValidationError({"page": "Use an integer from 1 to 100000."})
        eligible = QuizAttempt.objects.filter(quiz=quiz, content_version=version,
            completed_at__isnull=False, owner__isnull=False, owner__is_active=True,
            owner__auth_user__is_active=True).exclude(content_version="")
        players = eligible.order_by().values("owner_id", "owner__username").annotate(
            score=Max("score"), possible=Max("possible_points")).order_by("-score", "owner_id")
        rows = list(players[(page-1)*20:page*20+1])
        profile = current_profile(request)
        result = []
        for row in rows[:20]:
            higher = eligible.order_by().values("owner_id").annotate(best=Max("score")).filter(best__gt=row["score"]).count()
            result.append({"rank": higher + 1, "display_name": row["owner__username"],
                "score": row["score"], "possible_points": row["possible"],
                "is_you": bool(profile and profile.pk == row["owner_id"])})
        return Response({"quiz": quiz.pk, "version": version, "page": page,
            "results": result, "has_next": len(rows) > 20,
            "viewer_has_score": bool(profile and eligible.filter(owner=profile).exists())})

    @action(detail=True, methods=["get"])
    def play(self, request, pk=None):
        """GET /api/quizzes/<id>/play/ - the quiz plus its questions, without answers."""
        return self._play_response(self.get_object())

    @action(detail=False, methods=["get"], url_path=r"shared/(?P<token>[A-Za-z0-9_-]+)")
    def shared(self, request, token=None):
        """GET /api/quizzes/shared/<token>/ - play payload for anyone holding the share link."""
        return self._play_response(get_object_or_404(self.queryset, share_token=token))

    @action(detail=False, methods=["get"])
    def mine(self, request):
        """GET /api/quizzes/mine/ - the signed-in user's quizzes, public and unlisted."""
        profile = current_profile(request)
        if profile is None:
            raise NotAuthenticated("Sign in to see your quizzes.")
        quizzes = self.queryset.filter(owner=profile)
        return Response(QuizSerializer(quizzes, many=True, context=self.get_serializer_context()).data)

    @action(detail=True, methods=["patch"])
    def sharing(self, request, pk=None):
        """PATCH /api/quizzes/<id>/sharing/ {"visibility": "PUBLIC"|"UNLISTED"} - owner only."""
        quiz = self._owned(pk)
        visibility = request.data.get("visibility")
        if visibility not in Visibility.values:
            raise ValidationError({"visibility": f"Choose one of: {', '.join(Visibility.values)}."})
        quiz.visibility = visibility
        quiz.save(update_fields=["visibility", "updated_at"])
        return Response(QuizSerializer(quiz, context=self.get_serializer_context()).data)

    @action(detail=True, methods=["post"], url_path="share-link")
    def share_link(self, request, pk=None):
        """POST /api/quizzes/<id>/share-link/ - issue a new link; the old one stops working. Owner only."""
        quiz = self._owned(pk)
        quiz.regenerate_share_token()
        return Response(QuizSerializer(quiz, context=self.get_serializer_context()).data)

    @action(detail=False, methods=["post"], url_path="build")
    def build(self, request):
        """POST /api/quizzes/build/ - create a quiz and all of its questions in one request.

        Guests may publish public quizzes; unlisted quizzes need an account (the owner manages the link).
        """
        context = self.get_serializer_context()
        serializer = QuizBuilderSerializer(data=request.data, context=context)
        serializer.is_valid(raise_exception=True)
        quiz = serializer.save()
        return Response(QuizSerializer(quiz, context=context).data, status=status.HTTP_201_CREATED)


class QuestionViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Question.objects.filter(quiz__visibility=Visibility.PUBLIC)
    serializer_class = QuestionSerializer

    # The legacy check endpoint disclosed the answer key without an attempt.
    # Gameplay must submit through the session-bound, persistent response service.
    @action(detail=True, methods=["post"], authentication_classes=[])
    def check(self, request, pk=None):
        return Response(
            {"detail": "Start a quiz attempt and submit the answer through /api/quiz-responses/."},
            status=status.HTTP_400_BAD_REQUEST,
        )


class MultipleChoiceQuestionViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = MultipleChoiceQuestion.objects.filter(quiz__visibility=Visibility.PUBLIC)
    serializer_class = MultipleChoiceQuestionSerializer


class TrueFalseQuestionViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = TrueFalseQuestion.objects.filter(quiz__visibility=Visibility.PUBLIC)
    serializer_class = TrueFalseQuestionSerializer


class FillInTheBlankQuestionViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = FillInTheBlankQuestion.objects.filter(quiz__visibility=Visibility.PUBLIC)
    serializer_class = FillInTheBlankQuestionSerializer


class ChoiceViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Choice.objects.filter(question__quiz__visibility=Visibility.PUBLIC)
    serializer_class = ChoiceSerializer


class GameSessionViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = GameSession.objects.all()
    serializer_class = GameSessionSerializer


class PlayerViewSet(OwnRecordsMixin, viewsets.ReadOnlyModelViewSet):
    queryset = Player.objects.all()
    serializer_class = PlayerSerializer


class AnswerViewSet(viewsets.GenericViewSet):
    # Legacy session answers include correctness flags. Keep this endpoint disabled
    # publicly; guest results are exposed through the session-bound attempt service.
    queryset = Answer.objects.all()
    serializer_class = AnswerSerializer


class LeaderboardViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Leaderboard.objects.all()
    serializer_class = LeaderboardSerializer


class LeaderboardEntryViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = LeaderboardEntry.objects.all()
    serializer_class = LeaderboardEntrySerializer


class GameResultViewSet(OwnRecordsMixin, viewsets.ReadOnlyModelViewSet):
    queryset = GameResult.objects.all()
    serializer_class = GameResultSerializer


def session_owner_token(request):
    """Stable, unguessable owner capability scoped to the Django browser session."""
    profile = current_profile(request)
    if profile:
        return f"account:{profile.pk}"
    token = request.session.get("trivia_attempt_owner_token")
    if not token:
        token = token_urlsafe(32)
        request.session["trivia_attempt_owner_token"] = token
        request.session.modified = True
    return token


class QuizAttemptViewSet(viewsets.GenericViewSet):
    queryset = QuizAttempt.objects.select_related("quiz").all()
    serializer_class = QuizAttemptSerializer
    http_method_names = ["get", "post", "options"]

    def get_queryset(self):
        profile = current_profile(self.request)
        if profile:
            return super().get_queryset().filter(owner=profile)
        return super().get_queryset().filter(owner__isnull=True, owner_token=session_owner_token(self.request))

    @action(detail=False, methods=["get"])
    def mine(self, request):
        if current_profile(request) is None:
            raise NotAuthenticated("Sign in to see your saved attempts.")
        try:
            page = int(request.query_params.get("page", 1))
            if page < 1 or page > 100000:
                raise ValueError
        except ValueError:
            raise ValidationError({"page": "Use a positive integer."})
        rows = self.get_queryset().order_by("-started_at")[(page-1)*20:page*20+1]
        rows = list(rows)
        return Response({"results": QuizAttemptSerializer(rows[:20], many=True).data,
                         "page": page, "has_next": len(rows) > 20})

    def retrieve(self, request, *args, **kwargs):
        attempt = self.get_object()
        data = QuizAttemptSerializer(attempt).data
        data["question_order"] = attempt.question_order
        data["current_position"] = attempt.current_position
        data["attempt_deadline"] = attempt.attempt_deadline
        return Response(data)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        quiz = serializer.validated_data["quiz"]
        question_ids = list(quiz.questions.order_by("id").values_list("id", flat=True))
        if not question_ids:
            raise ValidationError({"quiz": "This quiz has no questions to play."})
        from .attempt_service import snapshot_quiz
        snapshot, version = snapshot_quiz(quiz)
        profile = current_profile(request)
        now = timezone.now()
        limit = quiz.time_limit_seconds
        attempt = QuizAttempt.objects.create(
            quiz=quiz,
            owner=profile,
            content_snapshot=snapshot,
            content_version=version,
            possible_points=sum(q["points"] for q in snapshot),
            player_name=profile.username if profile else serializer.validated_data.get("player_name", "Guest"),
            owner_token=session_owner_token(request),
            question_order=question_ids,
            current_position=0,
            question_started_at=now,
            attempt_deadline=(now + timedelta(seconds=limit)) if limit else None,
        )
        data = QuizAttemptSerializer(attempt).data
        data["question_order"] = question_ids
        data["current_position"] = 0
        data["attempt_deadline"] = attempt.attempt_deadline
        return Response(data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["get"], url_path="result")
    def result(self, request, pk=None):
        attempt = self.get_object()
        responses = attempt.responses.select_related("question", "selected_choice").order_by("question_id")
        rows = []
        for response in responses:
            question = response.question
            snapshot = next((q for q in attempt.content_snapshot if q["id"] == question.pk), None)
            if snapshot is None:
                question = question.as_subclass()
            rows.append({
                "question_id": question.pk,
                "question": snapshot["text"] if snapshot else question.text,
                "possible_points": snapshot["points"] if snapshot else question.points,
                "question_position": attempt.question_order.index(question.pk) + 1 if question.pk in attempt.question_order else None,
                "answer_text": response.answer_text,
                "selected_choice_id": response.selected_choice_id,
                "is_correct": response.is_correct,
                "points_awarded": response.points_awarded,
                "status": response.status,
                "correct_answer": (snapshot["correct_answer"] if snapshot else public_correct_answer(question)) if attempt.is_complete or response.status == QuizResponse.Status.SUBMITTED else None,
                "answered_at": response.answered_at,
            })
        return Response({
            "attempt": attempt.pk,
            "quiz": attempt.quiz_id,
            "quiz_details": QuizSerializer(attempt.quiz, context={"profile": current_profile(request)}).data,
            "score": attempt.score,
            "possible_points": attempt.possible_points,
            "content_version": attempt.content_version,
            "questions": [{k: v for k, v in q.items() if k not in {"correct_answer", "accepted_answers", "correct_ids"}} for q in attempt.content_snapshot],
            "is_complete": attempt.is_complete,
            "completed_at": attempt.completed_at,
            "responses": rows,
        })

    @action(detail=True, methods=["post"], url_path="complete")
    def complete(self, request, pk=None):
        attempt = self.get_object()
        attempt = complete_attempt(attempt_id=attempt.pk, owner_token=session_owner_token(request))
        data = QuizAttemptSerializer(attempt).data
        data["question_order"] = attempt.question_order
        data["current_position"] = attempt.current_position
        # How this result compares: the average over all completed attempts, including this one (SRS-G-012).
        data["quiz_stats"] = quiz_score_stats(attempt.quiz, attempt.content_version)
        return Response(data)


class QuizResponseViewSet(viewsets.GenericViewSet):
    """Accept a response exactly once for the owning anonymous browser session."""
    queryset = QuizResponse.objects.select_related("attempt", "question", "selected_choice").all()
    serializer_class = QuizResponseSerializer
    http_method_names = ["post", "options"]

    def create(self, request, *args, **kwargs):
        if not isinstance(request.data, dict):
            raise ValidationError({"detail": "A JSON object is required."})
        attempt_id = request.data.get("attempt")
        question_id = request.data.get("question")
        answer = request.data.get("answer_text", request.data.get("answer"))
        try:
            attempt_id = int(attempt_id)
            question_id = int(question_id)
        except (TypeError, ValueError):
            raise ValidationError({"detail": "attempt and question must be positive integer IDs."})
        if attempt_id < 1 or question_id < 1:
            raise ValidationError({"detail": "attempt and question must be positive integer IDs."})
        if answer is None or isinstance(answer, (dict, list)) or str(answer).strip() == "":
            raise ValidationError({"detail": "A scalar answer_text is required."})
        if len(str(answer)) > 2000:
            raise ValidationError({"answer_text": "Answer is too long."})
        response, question, timed_out, duplicate = submit_response(
            attempt_id=attempt_id,
            owner_token=session_owner_token(request),
            question_id=question_id,
            submitted=answer,
        )
        data = QuizResponseSerializer(response).data
        data["correct"] = response.is_correct
        data["timed_out"] = timed_out
        data["status"] = response.status
        snapshot = next((q for q in response.attempt.content_snapshot if q["id"] == question.pk), None)
        data["correct_answer"] = (snapshot["correct_answer"] if snapshot else public_correct_answer(question)) if not timed_out else None
        return Response(data, status=status.HTTP_200_OK if duplicate else status.HTTP_201_CREATED)
