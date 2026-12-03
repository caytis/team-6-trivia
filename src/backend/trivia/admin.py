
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
    QuestionType,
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
    extra = 0
    can_delete = False
    readonly_fields = ('text', 'question_type', 'difficulty', 'points')
    show_change_link = True

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False


class ChoiceInline(admin.TabularInline):
    model = Choice
    extra = 2


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "description")
    inlines = [QuizInline]


@admin.register(Quiz)
class QuizAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "visibility", "owner", "time_limit_seconds", "created_at")
    list_filter = ("category", "visibility")
    # Owners manage sharing in the app (PATCH /api/quizzes/<id>/sharing/); the admin only shows it.
    readonly_fields = ("owner", "visibility", "share_token")
    inlines = [QuestionInline]


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ("text", "quiz", "question_type", "difficulty", "points")
    list_filter = ("quiz", "question_type", "difficulty")
    # Inspect existing parent rows here; create/edit concrete types in their admins.
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


class TypedQuestionAdmin(admin.ModelAdmin):
    # The concrete model determines the discriminator, not a separate dropdown.
    exclude = ('question_type',)

    def save_model(self, request, obj, form, change):
        obj.question_type = self.question_type_value
        super().save_model(request, obj, form, change)


@admin.register(MultipleChoiceQuestion)
class MultipleChoiceQuestionAdmin(TypedQuestionAdmin):
    question_type_value = QuestionType.MULTIPLE_CHOICE
    list_display = ("text", "quiz", "correct_option")


@admin.register(TrueFalseQuestion)
class TrueFalseQuestionAdmin(TypedQuestionAdmin):
    question_type_value = QuestionType.TRUE_FALSE
    list_display = ("text", "quiz", "correct_answer")


@admin.register(FillInTheBlankQuestion)
class FillInTheBlankQuestionAdmin(TypedQuestionAdmin):
    question_type_value = QuestionType.FILL_IN_THE_BLANK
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


# ---------- Staff QA dashboard (Sprint 4) ----------
from django.contrib import messages  # noqa: E402
from django.core.exceptions import PermissionDenied  # noqa: E402
from django.shortcuts import redirect  # noqa: E402
from django.template.response import TemplateResponse  # noqa: E402
from django.urls import path, reverse  # noqa: E402

from . import qa_dashboard, qa_report  # noqa: E402
from .models import QaImport  # noqa: E402


@admin.register(QaImport)
class QaDashboardAdmin(admin.ModelAdmin):
    """Read-only QA dashboard. Viewing needs the 'view QA dashboard import' permission (superusers have it);
    uploading a new snapshot needs 'add QA dashboard import'."""

    def has_add_permission(self, request):
        return False  # uploads go through the dashboard's form, not the generic add form

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def get_urls(self):
        return [path("upload/", self.admin_site.admin_view(self.upload_view), name="trivia_qaimport_upload")] + super().get_urls()

    def changelist_view(self, request, extra_context=None):
        if not self.has_view_permission(request):
            raise PermissionDenied
        context = {**self.admin_site.each_context(request), **qa_dashboard.dashboard_data(),
                   "title": "QA dashboard", "opts": self.model._meta,
                   "can_upload": request.user.has_perm("trivia.add_qaimport")}
        return TemplateResponse(request, "admin/trivia/qaimport/dashboard.html", context)

    def upload_view(self, request):
        if request.method != "POST":
            return redirect("admin:trivia_qaimport_changelist")
        if not request.user.has_perm("trivia.add_qaimport"):
            raise PermissionDenied
        uploads = [(request.FILES.get("tests"), QaImport.Kind.TESTS), (request.FILES.get("bugs"), QaImport.Kind.BUGS)]
        if not any(f for f, _ in uploads):
            messages.error(request, "Choose a test report (qa-report.json), a defect log (bugs.csv), or both.")
        for upload, kind in uploads:
            if not upload:
                continue
            try:
                qa_dashboard.import_upload(upload, kind, request.user)
                messages.success(request, f"Imported {upload.name}.")
            except qa_report.ReportError as exc:
                messages.error(request, f"{upload.name} was not imported: {exc}")
        return redirect(reverse("admin:trivia_qaimport_changelist"))
