
from .qa_views import QaSummaryView
from django.urls import include, path
from rest_framework.routers import DefaultRouter
from . import auth_views, history_views, leaderboard_views, password_views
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
    path("auth/csrf/", auth_views.csrf, name="auth-csrf"),
    path("auth/me/", auth_views.me, name="auth-me"),
    path("auth/register/", auth_views.register, name="auth-register"),
    path("auth/login/", auth_views.login_view, name="auth-login"),
    path("auth/logout/", auth_views.logout_view, name="auth-logout"),
    path("auth/password/change/", password_views.change, name="password-change"),
    path("auth/password/request/", password_views.request_reset, name="password-request"),
    path("auth/password/check/", password_views.check_reset, name="password-check"),
    path("auth/password/reset/", password_views.complete_reset, name="password-reset"),
    path("auth/profile/", auth_views.profile_view, name="auth-profile"),
    path("history/", history_views.history_list, name="history-list"),
    path("history/<int:pk>/", history_views.history_detail, name="history-detail"),
    path("history/<int:pk>/play-again/", history_views.history_play_again, name="history-play-again"),
    path("quizzes/<int:pk>/leaderboard/", leaderboard_views.quiz_leaderboard, name="quiz-leaderboard"),
    path("qa/summary/", QaSummaryView.as_view(), name="qa-summary"),
    path("", include(router.urls)),
]
