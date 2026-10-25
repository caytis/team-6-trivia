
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


@admin.register(MultipleChoiceQuestion)
class MultipleChoiceQuestionAdmin(admin.ModelAdmin):
    list_display = ("text", "quiz", "correct_option")
    inlines = [ChoiceInline]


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
