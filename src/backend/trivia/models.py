import re

from django.core.exceptions import ObjectDoesNotExist
from django.db import models
from django.contrib.auth.hashers import make_password, check_password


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


class LeaderboardType(models.TextChoices):
    GLOBAL = "GLOBAL", "Global"
    SESSION = "SESSION", "Session"


class User(models.Model):
    id = models.AutoField(primary_key=True)
    username = models.CharField(max_length=150, unique=True)
    email = models.EmailField(unique=True)
    password_hash = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    def register(self):
        self.password_hash = make_password(self.password_hash)
        self.save()

    def login(self, password):
        return check_password(password, self.password_hash)

    def update_profile(self, username=None, email=None):
        if username is not None:
            self.username = username
        if email is not None:
            self.email = email
        self.save()

    def get_stats(self):
        results = GameResult.objects.filter(user=self)
        total_games = results.count()
        total_score = sum(result.score for result in results)

        return {
            "total_games": total_games,
            "total_score": total_score,
        }

    def change_password(self, new_password):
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
        on_delete=models.CASCADE,
        related_name="quizzes"
    )
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    # Time allowed for the whole quiz; null means untimed.
    time_limit_seconds = models.PositiveIntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    MIN_TIME_LIMIT_SECONDS = 10
    MAX_TIME_LIMIT_SECONDS = 3 * 60 * 60

    def get_questions(self):
        return self.questions.all()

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
        choices=QuestionType.choices
    )
    difficulty = models.CharField(
        max_length=10,
        choices=Difficulty.choices
    )
    points = models.IntegerField(default=1)
    media_url = models.URLField(blank=True, null=True)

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
        return False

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
        if self.correct_option_id is None:
            return False
        return str(answer) == str(self.correct_option_id)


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
        MultipleChoiceQuestion,
        on_delete=models.CASCADE,
        related_name="options"
    )
    text = models.CharField(max_length=255)

    def __str__(self):
        return self.text


class GameSession(models.Model):
    id = models.AutoField(primary_key=True)
    host = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="hosted_sessions"
    )
    game_mode = models.CharField(max_length=100)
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
        self.started_at = models.DateTimeField
        self.save()

    def end(self):
        self.status = GameStatus.FINISHED
        self.ended_at = models.DateTimeField
        self.save()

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
        questions = list(
            Question.objects.filter(
                category__game_sessions=self
            )
        )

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
        return f"Game Session {self.id}"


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