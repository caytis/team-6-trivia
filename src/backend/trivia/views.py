
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import BasePermission
from django.utils import timezone
from secrets import token_urlsafe
from datetime import timedelta
from .attempt_service import complete_attempt, public_correct_answer, submit_response
from .models import (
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
    queryset = Quiz.objects.select_related("category").order_by("-created_at")
    serializer_class = QuizSerializer

    @action(detail=True, methods=["get"])
    def play(self, request, pk=None):
        """GET /api/quizzes/<id>/play/ - the quiz plus its questions, without answers."""
        quiz = self.get_object()
        questions = (
            quiz.questions.select_related(
                "multiplechoicequestion", "truefalsequestion", "fillintheblankquestion"
            )
            .prefetch_related("multiplechoicequestion__options")
            .order_by("id")
        )
        return Response({
            "quiz": QuizSerializer(quiz).data,
            "questions": PlayQuestionSerializer(questions, many=True).data,
        })

    # No authentication so the create page can POST without a CSRF token.
    @action(detail=False, methods=["post"], url_path="build", authentication_classes=[])
    def build(self, request):
        """POST /api/quizzes/build/ - create a quiz and all of its questions in one request."""
        serializer = QuizBuilderSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        quiz = serializer.save()
        return Response(QuizSerializer(quiz).data, status=status.HTTP_201_CREATED)


class QuestionViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Question.objects.all()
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
    queryset = MultipleChoiceQuestion.objects.all()
    serializer_class = MultipleChoiceQuestionSerializer


class TrueFalseQuestionViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = TrueFalseQuestion.objects.all()
    serializer_class = TrueFalseQuestionSerializer


class FillInTheBlankQuestionViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = FillInTheBlankQuestion.objects.all()
    serializer_class = FillInTheBlankQuestionSerializer


class ChoiceViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Choice.objects.all()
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
    token = request.session.get("trivia_attempt_owner_token")
    if not token:
        token = token_urlsafe(32)
        request.session["trivia_attempt_owner_token"] = token
        request.session.modified = True
    return token


class QuizAttemptViewSet(viewsets.GenericViewSet):
    queryset = QuizAttempt.objects.select_related("quiz").all()
    serializer_class = QuizAttemptSerializer
    authentication_classes = []
    http_method_names = ["get", "post", "options"]

    def get_queryset(self):
        return super().get_queryset().filter(owner_token=session_owner_token(self.request))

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
        now = timezone.now()
        limit = quiz.time_limit_seconds
        attempt = QuizAttempt.objects.create(
            quiz=quiz,
            player_name=serializer.validated_data.get("player_name", "Guest"),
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
            question = response.question.as_subclass()
            rows.append({
                "question_id": question.pk,
                "question": question.text,
                "question_position": attempt.question_order.index(question.pk) + 1 if question.pk in attempt.question_order else None,
                "answer_text": response.answer_text,
                "selected_choice_id": response.selected_choice_id,
                "is_correct": response.is_correct,
                "points_awarded": response.points_awarded,
                "status": response.status,
                "correct_answer": public_correct_answer(question) if attempt.is_complete or response.status == QuizResponse.Status.SUBMITTED else None,
                "answered_at": response.answered_at,
            })
        return Response({
            "attempt": attempt.pk,
            "quiz": attempt.quiz_id,
            "score": attempt.score,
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
        return Response(data)


class QuizResponseViewSet(viewsets.GenericViewSet):
    """Accept a response exactly once for the owning anonymous browser session."""
    queryset = QuizResponse.objects.select_related("attempt", "question", "selected_choice").all()
    serializer_class = QuizResponseSerializer
    authentication_classes = []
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
        data["correct_answer"] = public_correct_answer(question) if not timed_out else None
        return Response(data, status=status.HTTP_200_OK if duplicate else status.HTTP_201_CREATED)
