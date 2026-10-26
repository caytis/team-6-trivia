
from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import (
    UserViewSet,
    CategoryViewSet,
    QuizViewSet,
    QuestionViewSet,
    MultipleChoiceQuestionViewSet,
    TrueFalseQuestionViewSet,
    FillInTheBlankQuestionViewSet,
    ChoiceViewSet,
    GameSessionViewSet,
    PlayerViewSet,
    AnswerViewSet,
    LeaderboardViewSet,
    LeaderboardEntryViewSet,
    GameResultViewSet,
    QuizAttemptViewSet,
    QuizResponseViewSet,
)

router = DefaultRouter()

router.register("users", UserViewSet)
router.register("categories", CategoryViewSet)
router.register("quizzes", QuizViewSet)
router.register("questions", QuestionViewSet)
router.register("multiple-choice-questions", MultipleChoiceQuestionViewSet)
router.register("true-false-questions", TrueFalseQuestionViewSet)
router.register("fill-in-the-blank-questions", FillInTheBlankQuestionViewSet)
router.register("choices", ChoiceViewSet)
router.register("game-sessions", GameSessionViewSet)
router.register("players", PlayerViewSet)
router.register("answers", AnswerViewSet)
router.register("leaderboards", LeaderboardViewSet)
router.register("leaderboard-entries", LeaderboardEntryViewSet)
router.register("game-results", GameResultViewSet)
router.register("quiz-attempts", QuizAttemptViewSet)
router.register("quiz-responses", QuizResponseViewSet)

urlpatterns = [
    path("", include(router.urls)),
]
