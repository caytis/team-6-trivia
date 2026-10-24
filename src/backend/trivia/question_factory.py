"""Construction boundary for validated quiz-builder question payloads.

The caller owns transaction scope, including the parent quiz and category.
"""
from .models import (
    Choice, FillInTheBlankQuestion, MultipleChoiceQuestion, QuestionType,
    TrueFalseQuestion,
)


class QuestionFactory:
    """Simple Factory: create the appropriate persisted question subtype."""

    @staticmethod
    def create(quiz, question_data):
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
            return question
        elif question_data["question_type"] == QuestionType.TRUE_FALSE:
            return TrueFalseQuestion.objects.create(
                **common, correct_answer=question_data["correct_answer"]
            )
        else:
            return FillInTheBlankQuestion.objects.create(
                **common, accepted_answers="\n".join(question_data["accepted_answers"])
            )
