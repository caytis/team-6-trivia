import hashlib
import re
import secrets

from django.conf import settings
from django.core.exceptions import ObjectDoesNotExist
from django.db import models
from django.utils import timezone
from django.contrib.auth.hashers import make_password, check_password


def quiz_version_key(question_ids):
    """Short key for a quiz version: the ordered question IDs an attempt was played against.

    Attempts are only comparable (leaderboard, retake notice) when they share this key. Editing a
    quiz's questions (adding or removing one) changes the key; changing a title does not.
    """
    return hashlib.sha1(",".join(str(pk) for pk in question_ids).encode()).hexdigest()[:12]


class GameStatus(models.TextChoices):
    WAITING = "WAITING", "Waiting"
    IN_PROGRESS = "IN_PROGRESS", "In Progress"
    PAUSED = "PAUSED", "Paused"
    FINISHED = "FINISHED", "Finished"
    CANCELLED = "CANCELLED", "Cancelled"


class QuestionType(models.TextChoices):
    MULTIPLE_CHOICE = "MULTIPLE_CHOICE", "Multiple Choice"
    TRUE_FALSE = "TRUE_FALSE", "True/False"
    FILL_IN_THE_BLANK = "FILL_IN_THE_BLANK", "Fill in the Blank"


class Difficulty(models.TextChoices):
    EASY = "EASY", "Easy"
    MEDIUM = "MEDIUM", "Medium"
    HARD = "HARD", "Hard"


class Visibility(models.TextChoices):
    PUBLIC = "PUBLIC", "Public"        # listed in Browse; playable by anyone
    UNLISTED = "UNLISTED", "Unlisted"  # not listed; playable only with the share link


def new_share_token():
    """Unguessable token for share links (72 random bits, 12 URL-safe characters)."""
    return secrets.token_urlsafe(9)


class LeaderboardType(models.TextChoices):
    GLOBAL = "GLOBAL", "Global"
    SESSION = "SESSION", "Session"


class User(models.Model):
    """Trivia profile. Credentials live on the linked Django auth user.

    ``auth_user`` is the identity Django authenticates (password hash, sessions,
    is_active). Every game record keeps pointing at this model so existing
    history is not orphaned. ``password_hash`` is a legacy column that is blank
    for every row after migration 0006.
    """

    id = models.AutoField(primary_key=True)
    username = models.CharField(max_length=150, unique=True)
    email = models.EmailField(unique=True)
    password_hash = models.CharField(max_length=255, blank=True, default="")
    # Optional name shown to the owner in the page header. Blank means "use the username".
    display_name = models.CharField(max_length=40, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)
    auth_user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="trivia_profile",
    )

    def register(self):
        """Hash ``password_hash`` (given as plaintext) and save. Prefer accounts.register_user."""
        self.password_hash = make_password(self.password_hash)
        self.save()

    def login(self, password):
        if self.auth_user_id:
            return self.is_active and self.auth_user.is_active and self.auth_user.check_password(password)
        return bool(self.password_hash) and check_password(password, self.password_hash)

    def update_profile(self, username=None, email=None, display_name=None):
        if username is not None:
            self.username = username
        if email is not None:
            self.email = email
        if display_name is not None:
            self.display_name = display_name
        self.save()

    @property
    def shown_name(self):
        """What the owner sees as their name: the display name, else the username."""
        return self.display_name or self.username

    def get_stats(self):
        results = GameResult.objects.filter(user=self)
        total_games = results.count()
        total_score = sum(result.score for result in results)

        return {
            "total_games": total_games,
            "total_score": total_score,
        }

    def change_password(self, new_password):
        if self.auth_user_id:
            self.auth_user.set_password(new_password)
            self.auth_user.save(update_fields=["password"])
        else:
            self.password_hash = make_password(new_password)
            self.save()

    def __str__(self):
        return self.username


class Category(models.Model):
    id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=255)
    description = models.TextField()

    def get_quizzes(self):
        return self.quizzes.all()

    def get_questions(self):
        return Question.objects.filter(quiz__category=self)

    def __str__(self):
        return self.name

class Quiz(models.Model):
    id = models.AutoField(primary_key=True)
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="quizzes"
    )
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    # Time allowed for the whole quiz; null means untimed.
    time_limit_seconds = models.PositiveIntegerField(null=True, blank=True)
    # Signed-in creator; null for quizzes created by guests or before accounts existed.
    owner = models.ForeignKey(
        "User", on_delete=models.SET_NULL, null=True, blank=True, related_name="owned_quizzes"
    )
    # Capability of the browser session that created a guest quiz (owner is null). Only that session
    # may change or delete the quiz. Empty for quizzes made before this field existed.
    creator_token = models.CharField(max_length=64, blank=True, default="", editable=False)
    visibility = models.CharField(max_length=10, choices=Visibility.choices, default=Visibility.PUBLIC)
    share_token = models.CharField(max_length=32, unique=True, default=new_share_token, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    MIN_TIME_LIMIT_SECONDS = 10
    MAX_TIME_LIMIT_SECONDS = 3 * 60 * 60

    def get_questions(self):
        return self.questions.all()

    def version_key(self):
        """Key of the quiz as it would be played right now (see quiz_version_key)."""
        return quiz_version_key(self.questions.order_by("id").values_list("id", flat=True))

    def regenerate_share_token(self):
        """Issue a new share link; the old link stops working."""
        self.share_token = new_share_token()
        self.save(update_fields=["share_token", "updated_at"])

    def __str__(self):
        return self.title


class Question(models.Model):
    id = models.AutoField(primary_key=True)
    quiz = models.ForeignKey(
        Quiz,
        on_delete=models.CASCADE,
        related_name="questions"
    )
    text = models.TextField()
    question_type = models.CharField(
        max_length=20,
        choices=QuestionType.choices,
        default=QuestionType.MULTIPLE_CHOICE,
    )
    difficulty = models.CharField(
        max_length=10,
        choices=Difficulty.choices,
        default=Difficulty.EASY,
    )
    points = models.IntegerField(default=1)
    media_url = models.URLField(blank=True, null=True)

    @property
    def choices(self):
        """Legacy alias retained while callers migrate to the options relation."""
        return self.options

    def get_formatted_text(self):
        return self.text

    def as_subclass(self):
        for attr in ("multiplechoicequestion", "truefalsequestion", "fillintheblankquestion"):
            try:
                return getattr(self, attr)
            except ObjectDoesNotExist:
                continue
        return self

    def is_correct(self, answer):
        try:
            return self.options.filter(pk=int(answer), is_correct=True).exists()
        except (TypeError, ValueError):
            return self.options.filter(text__iexact=str(answer).strip(), is_correct=True).exists()

    def __str__(self):
        return self.text


class MultipleChoiceQuestion(Question):
    correct_option = models.ForeignKey(
        "Choice",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="correct_for_questions"
    )

    def get_options(self):
        return self.options.all()

    def is_correct(self, answer):
        if self.correct_option_id is not None and str(answer) == str(self.correct_option_id):
            return True
        return self.options.filter(pk=answer, is_correct=True).exists() if str(answer).isdigit() else self.options.filter(text__iexact=str(answer).strip(), is_correct=True).exists()


class TrueFalseQuestion(Question):
    correct_answer = models.BooleanField()

    def is_correct(self, answer):
        if isinstance(answer, bool):
            return answer == self.correct_answer

        return str(answer).lower() == str(self.correct_answer).lower()


class FillInTheBlankQuestion(Question):
    """Question text contains a blank (BLANK_MARKER) the player types the answer into."""

    BLANK_MARKER = "___"
    BLANK_PATTERN = re.compile(r"_{3,}")  # any run of 3+ underscores is the blank

    # One accepted answer per line; matching ignores case and extra spaces.
    accepted_answers = models.TextField()

    @staticmethod
    def normalize(answer):
        return " ".join(str(answer).split()).casefold()

    def get_accepted_answers(self):
        return [line.strip() for line in self.accepted_answers.splitlines() if line.strip()]

    def is_correct(self, answer):
        normalized = self.normalize(answer)
        return any(normalized == self.normalize(accepted) for accepted in self.get_accepted_answers())


class Choice(models.Model):
    id = models.AutoField(primary_key=True)
    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        related_name="options"
    )
    text = models.CharField(max_length=255)
    is_correct = models.BooleanField(default=False)

    def __str__(self):
        return self.text


class GameSession(models.Model):
    id = models.AutoField(primary_key=True)
    host = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="hosted_sessions"
    )
    quiz = models.ForeignKey(Quiz, on_delete=models.SET_NULL, null=True, blank=True, related_name="game_sessions")
    player_name = models.CharField(max_length=150, default="Guest")
    score = models.IntegerField(default=0)
    game_mode = models.CharField(max_length=100, default="CLASSIC")
    status = models.CharField(
        max_length=20,
        choices=GameStatus.choices,
        default=GameStatus.WAITING
    )
    current_question_index = models.IntegerField(default=0)
    max_players = models.IntegerField(default=10)
    created_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(null=True, blank=True)
    ended_at = models.DateTimeField(null=True, blank=True)

    def start(self):
        self.status = GameStatus.IN_PROGRESS
        self.started_at = timezone.now()
        self.save(update_fields=["status", "started_at"])

    def end(self):
        self.status = GameStatus.FINISHED
        self.ended_at = timezone.now()
        self.save(update_fields=["status", "ended_at"])

    def add_player(self, user_id):
        user = User.objects.get(id=user_id)

        if self.players.count() >= self.max_players:
            raise ValueError("Game session is full.")

        if self.players.filter(user=user).exists():
            raise ValueError("User is already in this session.")

        return Player.objects.create(
            session=self,
            user=user
        )

    def remove_player(self, user_id):
        Player.objects.filter(
            session=self,
            user_id=user_id
        ).delete()

    def get_current_question(self):
        if self.quiz_id is None:
            return None
        questions = list(self.quiz.questions.order_by("id"))

        if not questions:
            return None

        if self.current_question_index >= len(questions):
            return None

        return questions[self.current_question_index]

    def get_leaderboard(self):
        return Leaderboard.objects.filter(
            session=self,
            type=LeaderboardType.SESSION
        ).first()

    def __str__(self):
        quiz_title = self.quiz.title if self.quiz_id else "Unassigned quiz"
        return f"{self.player_name} — {quiz_title}"


class Player(models.Model):
    id = models.AutoField(primary_key=True)
    session = models.ForeignKey(
        GameSession,
        on_delete=models.CASCADE,
        related_name="players"
    )
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="players"
    )
    score = models.IntegerField(default=0)
    is_ready = models.BooleanField(default=False)
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["session", "user"],
                name="unique_player_per_session"
            )
        ]

    def add_score(self, points):
        self.score += points
        self.save()

    def set_ready(self):
        self.is_ready = True
        self.save()

    def leave_session(self):
        self.delete()

    def __str__(self):
        return f"{self.user.username} - Session {self.session.id}"


class Answer(models.Model):
    id = models.AutoField(primary_key=True)
    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        related_name="answers"
    )
    player = models.ForeignKey(
        Player,
        on_delete=models.CASCADE,
        related_name="answers"
    )
    answer_text = models.TextField()
    is_correct = models.BooleanField(default=False)
    answered_at = models.DateTimeField(auto_now_add=True)

    def check_answer(self):
        self.is_correct = self.question.is_correct(self.answer_text)
        self.save()
        return self.is_correct

    def __str__(self):
        return f"{self.player.user.username} - {self.question.text}"


class Leaderboard(models.Model):
    id = models.AutoField(primary_key=True)
    session = models.ForeignKey(
        GameSession,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="leaderboards"
    )
    type = models.CharField(
        max_length=10,
        choices=LeaderboardType.choices
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def get_top_players(self, limit=10):
        return self.entries.order_by("-score")[:limit]

    def update(self):
        players = self.session.players.all() if self.session else Player.objects.all()

        for player in players:
            entry, _ = LeaderboardEntry.objects.get_or_create(
                leaderboard=self,
                user=player.user
            )

            entry.score = player.score
            entry.update_rank()

    def __str__(self):
        return f"{self.type} Leaderboard"


class LeaderboardEntry(models.Model):
    id = models.AutoField(primary_key=True)
    leaderboard = models.ForeignKey(
        Leaderboard,
        on_delete=models.CASCADE,
        related_name="entries"
    )
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="leaderboard_entries"
    )
    score = models.IntegerField(default=0)
    rank = models.IntegerField(default=0)

    def update_score(self, score):
        self.score = score
        self.save()

    def update_rank(self):
        higher_scores = LeaderboardEntry.objects.filter(
            leaderboard=self.leaderboard,
            score__gt=self.score
        ).count()

        self.rank = higher_scores + 1
        self.save()

    def __str__(self):
        return f"{self.user.username} - {self.score}"


class GameResult(models.Model):
    id = models.AutoField(primary_key=True)
    session = models.ForeignKey(
        GameSession,
        on_delete=models.CASCADE,
        related_name="results"
    )
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="game_results"
    )
    score = models.IntegerField(default=0)
    completed_at = models.DateTimeField(auto_now_add=True)

    def save_result(self):
        self.save()

    def __str__(self):
        return f"{self.user.username} - {self.score}"

class UserAnswer(models.Model):
    """Compatibility record for the original session-based gameplay schema."""

    id = models.AutoField(primary_key=True)
    game_session = models.ForeignKey(GameSession, on_delete=models.CASCADE, related_name="user_answers")
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name="user_answers")
    selected_choice = models.ForeignKey(Choice, on_delete=models.SET_NULL, null=True, blank=True, related_name="user_answers")
    answered_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        choice_text = self.selected_choice.text if self.selected_choice_id else "No choice"
        return f"{self.game_session.player_name} — {self.question.text} — {choice_text}"


class QuizAttempt(models.Model):
    """A single anonymous or named guest's attempt at a quiz."""

    id = models.AutoField(primary_key=True)
    # Deleting a quiz keeps the attempt: history is read from the snapshot fields below.
    quiz = models.ForeignKey(Quiz, on_delete=models.SET_NULL, null=True, blank=True, related_name="attempts")
    # Set only when the attempt was started while signed in. Guest attempts stay unlinked.
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="quiz_attempts")
    quiz_title = models.CharField(max_length=255, blank=True, default="")  # title when the attempt started
    # Saved category identity and label; never look up the quiz’s current category for history.
    category_snapshot = models.JSONField(null=True, blank=True, default=None)
    # Which version of the quiz was played (quiz_version_key of its question IDs when the attempt started).
    quiz_version = models.CharField(max_length=16, blank=True, default="", db_index=True)
    player_name = models.CharField(max_length=150, default="Guest")
    score = models.IntegerField(default=0)
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    # A session-scoped capability binds this attempt to its anonymous browser.
    owner_token = models.CharField(max_length=64, db_index=True, blank=True, default="")
    # Snapshot the ordered question IDs so refreshes/retries cannot change order.
    question_order = models.JSONField(default=list, blank=True)
    current_position = models.PositiveIntegerField(default=0)
    question_started_at = models.DateTimeField(null=True, blank=True)
    question_deadline = models.DateTimeField(null=True, blank=True)
    attempt_deadline = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ("-started_at", "-pk")

    @property
    def is_complete(self):
        return self.completed_at is not None

    def complete(self, score=None):
        if score is not None:
            self.score = score
        self.completed_at = timezone.now()
        self.save(update_fields=["score", "completed_at"])

    def __str__(self):
        return f"{self.player_name} — {self.quiz.title if self.quiz_id else (self.quiz_title or 'deleted quiz')}"


class QuizResponse(models.Model):
    """Persist one submitted answer and its grading result for an attempt."""

    id = models.AutoField(primary_key=True)

    class Status(models.TextChoices):
        SUBMITTED = "SUBMITTED", "Submitted"
        TIMED_OUT = "TIMED_OUT", "Timed out"
        UNANSWERED = "UNANSWERED", "Unanswered"

    attempt = models.ForeignKey(QuizAttempt, on_delete=models.CASCADE, related_name="responses")
    question = models.ForeignKey(Question, on_delete=models.SET_NULL, null=True, blank=True, related_name="quiz_responses")
    # Snapshot taken when the response is saved, so history stays readable if the quiz changes.
    question_text = models.TextField(blank=True, default="")
    question_type = models.CharField(max_length=20, blank=True, default="")
    correct_answer_text = models.TextField(blank=True, default="")
    answer_text = models.TextField()
    selected_choice = models.ForeignKey(
        Choice, on_delete=models.SET_NULL, null=True, blank=True, related_name="quiz_responses"
    )
    is_correct = models.BooleanField(default=False)
    points_awarded = models.IntegerField(default=0)
    timed_out = models.BooleanField(default=False)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.SUBMITTED)
    answered_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("answered_at", "pk")
        constraints = [
            models.UniqueConstraint(fields=("attempt", "question"), name="unique_response_per_attempt_question")
        ]

    def __str__(self):
        return f"Attempt {self.attempt_id} — Question {self.question_id}"


class QaImport(models.Model):
    """A manually imported snapshot for the staff QA dashboard (a CI test report or the defect log).

    Failed imports are kept too, so the dashboard can show the error instead of silently
    falling back to older data. Nothing here is live: each row is a dated snapshot.
    """

    class Kind(models.TextChoices):
        TESTS = "TESTS", "Test report"
        BUGS = "BUGS", "Defect log"

    id = models.AutoField(primary_key=True)
    kind = models.CharField(max_length=5, choices=Kind.choices)
    source_name = models.CharField(max_length=255)
    imported_at = models.DateTimeField(auto_now_add=True)
    imported_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    ok = models.BooleanField(default=False)
    error = models.TextField(blank=True)
    data = models.JSONField(null=True, blank=True)
    run_commit = models.CharField(max_length=64, blank=True)
    run_branch = models.CharField(max_length=255, blank=True)
    run_started_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ("-imported_at", "-id")
        verbose_name = "QA dashboard import"
        verbose_name_plural = "QA dashboard"

    def __str__(self):
        return f"{self.get_kind_display()} {self.source_name} ({'ok' if self.ok else 'error'})"


class PasswordRecoveryLimit(models.Model):
    id = models.BigAutoField(primary_key=True)
    key = models.CharField(max_length=64)
    window = models.PositiveBigIntegerField(db_index=True)
    count = models.PositiveSmallIntegerField(default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["key", "window"], name="recovery_key_window_unique"),
        ]
