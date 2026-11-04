
from django.contrib import admin

from .models import (
    Answer,
    Category,
    Choice,
    FillInTheBlankQuestion,
    GameResult,
    GameSession,
    Leaderboard,
    LeaderboardEntry,
    MultipleChoiceQuestion,
    Player,
    Question,
    Quiz,
    TrueFalseQuestion,
    User,
    QuizAttempt,
    QuizResponse,
    UserAnswer,
)


class QuizInline(admin.TabularInline):
    model = Quiz
    extra = 1


class QuestionInline(admin.TabularInline):
    model = Question
    extra = 1
    show_change_link = True


class ChoiceInline(admin.TabularInline):
    model = Choice
    extra = 2


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "description")
    inlines = [QuizInline]


@admin.register(Quiz)
class QuizAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "time_limit_seconds", "created_at")
    list_filter = ("category",)
    inlines = [QuestionInline]


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ("text", "quiz", "question_type", "difficulty", "points")
    list_filter = ("quiz", "question_type", "difficulty")
    inlines = [ChoiceInline]


@admin.register(MultipleChoiceQuestion)
class MultipleChoiceQuestionAdmin(admin.ModelAdmin):
    list_display = ("text", "quiz", "correct_option")


@admin.register(TrueFalseQuestion)
class TrueFalseQuestionAdmin(admin.ModelAdmin):
    list_display = ("text", "quiz", "correct_answer")


@admin.register(FillInTheBlankQuestion)
class FillInTheBlankQuestionAdmin(admin.ModelAdmin):
    list_display = ("text", "quiz", "accepted_answers")


@admin.register(Choice)
class ChoiceAdmin(admin.ModelAdmin):
    list_display = ("text", "question")


@admin.register(GameSession)
class GameSessionAdmin(admin.ModelAdmin):
    list_display = ("id", "host", "game_mode", "status", "created_at")
    list_filter = ("status", "game_mode")


@admin.register(Player)
class PlayerAdmin(admin.ModelAdmin):
    list_display = ("user", "session", "score", "is_ready")
    list_filter = ("is_ready",)


@admin.register(Answer)
class AnswerAdmin(admin.ModelAdmin):
    list_display = ("player", "question", "is_correct", "answered_at")
    list_filter = ("is_correct",)


@admin.register(Leaderboard)
class LeaderboardAdmin(admin.ModelAdmin):
    list_display = ("type", "session", "created_at")
    list_filter = ("type",)


@admin.register(LeaderboardEntry)
class LeaderboardEntryAdmin(admin.ModelAdmin):
    list_display = ("leaderboard", "user", "score", "rank")


@admin.register(GameResult)
class GameResultAdmin(admin.ModelAdmin):
    list_display = ("user", "session", "score", "completed_at")


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ("username", "email", "is_active", "created_at")
    list_filter = ("is_active",)
    exclude = ("password_hash",)
    readonly_fields = ("auth_user",)


@admin.register(QuizAttempt)
class QuizAttemptAdmin(admin.ModelAdmin):
    list_display = ("player_name", "quiz", "score", "current_position", "started_at", "completed_at")
    list_filter = ("quiz", "completed_at")
    search_fields = ("player_name", "quiz__title")
    exclude = ("owner_token",)
    readonly_fields = ("started_at", "completed_at", "question_order", "current_position", "question_started_at", "question_deadline", "attempt_deadline")


@admin.register(QuizResponse)
class QuizResponseAdmin(admin.ModelAdmin):
    list_display = ("attempt", "question", "status", "is_correct", "points_awarded", "answered_at")
    list_filter = ("status", "is_correct", "question__question_type")
    search_fields = ("attempt__player_name", "question__text", "answer_text")
    readonly_fields = ("answered_at",)


@admin.register(UserAnswer)
class UserAnswerAdmin(admin.ModelAdmin):
    list_display = ("game_session", "question", "selected_choice", "answered_at")
    list_filter = ("answered_at",)
