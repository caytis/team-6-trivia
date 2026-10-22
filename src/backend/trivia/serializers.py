
from django.db import transaction
from rest_framework import serializers
from .models import (
    Difficulty,
    QuestionType,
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

    class Meta:
        model = Quiz
        fields = "__all__"
        read_only_fields = ["id", "created_at", "updated_at"]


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
        fields = "__all__"


class TrueFalseQuestionSerializer(serializers.ModelSerializer):
    class Meta:
        model = TrueFalseQuestion
        fields = "__all__"


class FillInTheBlankQuestionSerializer(serializers.ModelSerializer):
    class Meta:
        model = FillInTheBlankQuestion
        fields = "__all__"


class ChoiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Choice
        fields = "__all__"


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
    questions = NewQuestionSerializer(many=True)

    def validate(self, data):
        if not data.get("category") and not data.get("new_category_name", "").strip():
            raise serializers.ValidationError({"category": "Choose a category or create a new one."})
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
        )

        for question_data in validated_data["questions"]:
            common = {
                "quiz": quiz,
                "text": question_data["text"],
                "question_type": question_data["question_type"],
                "difficulty": question_data["difficulty"],
                "points": question_data["points"],
                "media_url": question_data.get("media_url") or None,
            }
            if question_data["question_type"] == QuestionType.MULTIPLE_CHOICE:
                question = MultipleChoiceQuestion.objects.create(**common)
                choices = [
                    Choice.objects.create(question=question, text=text)
                    for text in question_data["options"]
                ]
                question.correct_option = choices[question_data["correct_index"]]
                question.save(update_fields=["correct_option"])
            elif question_data["question_type"] == QuestionType.TRUE_FALSE:
                TrueFalseQuestion.objects.create(
                    **common, correct_answer=question_data["correct_answer"]
                )
            else:
                FillInTheBlankQuestion.objects.create(
                    **common, accepted_answers="\n".join(question_data["accepted_answers"])
                )

        return quiz
