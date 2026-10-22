
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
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
)


class UserViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer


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


class QuestionViewSet(viewsets.ModelViewSet):
    queryset = Question.objects.all()
    serializer_class = QuestionSerializer

    # No authentication so anonymous players can POST without a CSRF token.
    @action(detail=True, methods=["post"], authentication_classes=[])
    def check(self, request, pk=None):
        """POST /api/questions/<id>/check/ with {"answer": ...} - grade one answer."""
        answer = request.data.get("answer")
        if answer is None or answer == "":
            return Response(
                {"detail": "An answer is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        question = self.get_object().as_subclass()
        correct = question.is_correct(answer)

        if isinstance(question, MultipleChoiceQuestion):
            option = question.correct_option
            correct_answer = {"id": option.id, "text": option.text} if option else None
        elif isinstance(question, TrueFalseQuestion):
            value = question.correct_answer
            correct_answer = {"id": str(value).lower(), "text": str(value)}
        elif isinstance(question, FillInTheBlankQuestion):
            accepted = question.get_accepted_answers()
            correct_answer = {"id": None, "text": " / ".join(accepted)} if accepted else None
        else:
            correct_answer = None

        return Response({
            "question": question.id,
            "correct": correct,
            "points_awarded": question.points if correct else 0,
            "correct_answer": correct_answer,
        })


class MultipleChoiceQuestionViewSet(viewsets.ModelViewSet):
    queryset = MultipleChoiceQuestion.objects.all()
    serializer_class = MultipleChoiceQuestionSerializer


class TrueFalseQuestionViewSet(viewsets.ModelViewSet):
    queryset = TrueFalseQuestion.objects.all()
    serializer_class = TrueFalseQuestionSerializer


class FillInTheBlankQuestionViewSet(viewsets.ModelViewSet):
    queryset = FillInTheBlankQuestion.objects.all()
    serializer_class = FillInTheBlankQuestionSerializer


class ChoiceViewSet(viewsets.ModelViewSet):
    queryset = Choice.objects.all()
    serializer_class = ChoiceSerializer


class GameSessionViewSet(viewsets.ModelViewSet):
    queryset = GameSession.objects.all()
    serializer_class = GameSessionSerializer


class PlayerViewSet(viewsets.ModelViewSet):
    queryset = Player.objects.all()
    serializer_class = PlayerSerializer


class AnswerViewSet(viewsets.ModelViewSet):
    queryset = Answer.objects.all()
    serializer_class = AnswerSerializer


class LeaderboardViewSet(viewsets.ModelViewSet):
    queryset = Leaderboard.objects.all()
    serializer_class = LeaderboardSerializer


class LeaderboardEntryViewSet(viewsets.ModelViewSet):
    queryset = LeaderboardEntry.objects.all()
    serializer_class = LeaderboardEntrySerializer


class GameResultViewSet(viewsets.ModelViewSet):
    queryset = GameResult.objects.all()
    serializer_class = GameResultSerializer
