"""Facade for publishing a validated quiz as one atomic operation."""
from django.db import transaction
from .models import Category, Quiz
from .question_factory import QuestionFactory


class QuizPublicationService:
    """Hide category, quiz and question persistence behind one entry point."""

    @staticmethod
    @transaction.atomic
    def publish(validated_data, profile=None):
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
            owner=profile,  # None for guests
        )

        for question_data in validated_data["questions"]:
            QuestionFactory.create(quiz, question_data)

        return quiz

