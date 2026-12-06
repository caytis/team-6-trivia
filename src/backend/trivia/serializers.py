
from django.db import transaction
from rest_framework import serializers
from .question_factory import QuestionFactory
from .models import (
    Difficulty,
    QuestionType,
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


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "email", "created_at", "is_active"]
        read_only_fields = fields


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = "__all__"


class QuizSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)
    question_count = serializers.IntegerField(source="questions.count", read_only=True)
    owner_username = serializers.CharField(source="owner.username", read_only=True, default=None)
    is_owner = serializers.SerializerMethodField()
    difficulties = serializers.SerializerMethodField()

    def get_difficulties(self, quiz):
        present = {question.difficulty for question in quiz.questions.all()}
        return [value for value in Difficulty.values if value in present]

    class Meta:
        model = Quiz
        exclude = ["owner", "creator_token"]
        # Sharing settings change only through the owner-only sharing actions.
        read_only_fields = ["id", "created_at", "updated_at", "visibility", "share_token"]

    def get_is_owner(self, quiz):
        profile = self.context.get("profile")
        return bool(profile and quiz.owner_id == profile.id)

    def to_representation(self, quiz):
        data = super().to_representation(quiz)
        if not data["is_owner"]:
            data.pop("share_token", None)  # only the owner (or someone already holding the link) has it
        return data


class PlayQuestionSerializer(serializers.BaseSerializer):
    """Question as shown to a player: includes the options but never the answer."""

    def to_representation(self, question):
        question = question.as_subclass()
        data = {
            "id": question.id,
            "text": question.text,
            "question_type": question.question_type,
            "difficulty": question.difficulty,
            "points": question.points,
            "media_url": question.media_url,
            "options": [],
        }
        if isinstance(question, MultipleChoiceQuestion):
            data["options"] = [
                {"id": choice.id, "text": choice.text}
                for choice in question.options.all()
            ]
        elif isinstance(question, TrueFalseQuestion):
            data["options"] = [
                {"id": "true", "text": "True"},
                {"id": "false", "text": "False"},
            ]
        return data


class QuestionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Question
        fields = "__all__"


class MultipleChoiceQuestionSerializer(serializers.ModelSerializer):
    class Meta:
        model = MultipleChoiceQuestion
        exclude = ["correct_option"]


class TrueFalseQuestionSerializer(serializers.ModelSerializer):
    class Meta:
        model = TrueFalseQuestion
        exclude = ["correct_answer"]


class FillInTheBlankQuestionSerializer(serializers.ModelSerializer):
    class Meta:
        model = FillInTheBlankQuestion
        exclude = ["accepted_answers"]


class ChoiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Choice
        fields = ["id", "question", "text"]


class GameSessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = GameSession
        fields = "__all__"
        read_only_fields = ["id", "created_at", "started_at", "ended_at"]


class PlayerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Player
        fields = "__all__"
        read_only_fields = ["id", "score", "joined_at"]


class AnswerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Answer
        fields = "__all__"
        read_only_fields = ["id", "is_correct", "answered_at"]


class LeaderboardSerializer(serializers.ModelSerializer):
    class Meta:
        model = Leaderboard
        fields = "__all__"
        read_only_fields = ["id", "created_at"]


class LeaderboardEntrySerializer(serializers.ModelSerializer):
    class Meta:
        model = LeaderboardEntry
        fields = "__all__"
        read_only_fields = ["id", "rank"]


class GameResultSerializer(serializers.ModelSerializer):
    class Meta:
        model = GameResult
        fields = "__all__"
        read_only_fields = ["id", "completed_at"]


class NewQuestionSerializer(serializers.Serializer):
    """One question inside a QuizBuilderSerializer payload."""

    text = serializers.CharField()
    question_type = serializers.ChoiceField(choices=QuestionType.choices)
    difficulty = serializers.ChoiceField(choices=Difficulty.choices, default=Difficulty.EASY)
    points = serializers.IntegerField(min_value=1, default=1)
    media_url = serializers.URLField(required=False, allow_blank=True, allow_null=True)
    # Multiple choice: option texts plus the index of the correct one.
    options = serializers.ListField(
        child=serializers.CharField(max_length=255, allow_blank=True), required=False, default=list
    )
    correct_index = serializers.IntegerField(required=False, min_value=0)
    # True/False
    correct_answer = serializers.BooleanField(required=False)
    # Fill in the blank: every answer that should be marked correct.
    accepted_answers = serializers.ListField(
        child=serializers.CharField(max_length=255, allow_blank=True), required=False, default=list
    )

    def validate(self, data):
        if data["question_type"] == QuestionType.MULTIPLE_CHOICE:
            options = [option.strip() for option in data["options"]]
            index = data.get("correct_index")
            if index is None or index >= len(options) or not options[index]:
                raise serializers.ValidationError("Pick which option is correct.")
            # Drop blank options, keeping correct_index pointing at the same option.
            data["correct_index"] = sum(1 for option in options[:index] if option)
            data["options"] = [option for option in options if option]
            if len(data["options"]) < 2:
                raise serializers.ValidationError("Multiple choice questions need at least 2 options.")
        elif data["question_type"] == QuestionType.TRUE_FALSE:
            if "correct_answer" not in data:
                raise serializers.ValidationError("Pick whether the statement is true or false.")
        elif data["question_type"] == QuestionType.FILL_IN_THE_BLANK:
            marker = FillInTheBlankQuestion.BLANK_MARKER
            if len(FillInTheBlankQuestion.BLANK_PATTERN.findall(data["text"])) != 1:
                raise serializers.ValidationError(
                    f"Fill in the blank questions need exactly one blank ({marker}) in the text."
                )
            data["accepted_answers"] = [a.strip() for a in data["accepted_answers"] if a.strip()]
            if not data["accepted_answers"]:
                raise serializers.ValidationError("Add at least one accepted answer.")
        return data


class QuizBuilderSerializer(serializers.Serializer):
    """Creates a quiz with all of its questions (and optionally a new category) at once."""

    title = serializers.CharField(max_length=255)
    description = serializers.CharField(required=False, allow_blank=True, default="")
    category = serializers.PrimaryKeyRelatedField(queryset=Category.objects.all(), required=False)
    new_category_name = serializers.CharField(max_length=255, required=False, allow_blank=True)
    new_category_description = serializers.CharField(required=False, allow_blank=True, default="")
    # Omit or send null for an untimed quiz.
    time_limit_seconds = serializers.IntegerField(
        required=False,
        allow_null=True,
        default=None,
        min_value=Quiz.MIN_TIME_LIMIT_SECONDS,
        max_value=Quiz.MAX_TIME_LIMIT_SECONDS,
    )
    visibility = serializers.ChoiceField(choices=Visibility.choices, default=Visibility.PUBLIC)
    questions = NewQuestionSerializer(many=True)

    def validate(self, data):
        if not data.get("category") and not data.get("new_category_name", "").strip():
            raise serializers.ValidationError({"category": "Choose a category or create a new one."})
        # Unlisted quizzes are managed by their owner, so they need an account.
        if data["visibility"] == Visibility.UNLISTED and not self.context.get("profile"):
            raise serializers.ValidationError({"visibility": "Sign in to publish an unlisted quiz."})
        if not data["questions"]:
            raise serializers.ValidationError({"questions": "Add at least one question."})
        return data

    @transaction.atomic
    def create(self, validated_data):
        category = validated_data.get("category")
        if category is None:
            category = Category.objects.create(
                name=validated_data["new_category_name"].strip(),
                description=validated_data["new_category_description"],
            )

        quiz = Quiz.objects.create(
            category=category,
            title=validated_data["title"],
            description=validated_data["description"],
            time_limit_seconds=validated_data["time_limit_seconds"],
            visibility=validated_data["visibility"],
            owner=self.context.get("profile"),  # None for guests
        )

        for question_data in validated_data["questions"]:
            QuestionFactory.create(quiz, question_data)

        return quiz


class QuizAttemptSerializer(serializers.ModelSerializer):
    # Required to play an unlisted quiz: the token from its share link.
    share_token = serializers.CharField(write_only=True, required=False, allow_blank=True)

    class Meta:
        model = QuizAttempt
        fields = ["id", "quiz", "player_name", "score", "started_at", "completed_at", "is_complete", "share_token"]
        read_only_fields = ["id", "score", "started_at", "completed_at", "is_complete"]

    def validate(self, data):
        quiz = data["quiz"]
        token = data.pop("share_token", "")
        if quiz.visibility == Visibility.UNLISTED and token != quiz.share_token:
            raise serializers.ValidationError({"quiz": "This quiz is only available through its share link."})
        return data


class QuizResponseSerializer(serializers.ModelSerializer):
    class Meta:
        model = QuizResponse
        fields = ["id", "attempt", "question", "answer_text", "selected_choice", "is_correct", "points_awarded", "timed_out", "status", "answered_at"]
        read_only_fields = ["id", "is_correct", "points_awarded", "timed_out", "status", "answered_at"]
