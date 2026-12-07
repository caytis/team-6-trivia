"""Interchangeable server-side grading policies for persisted question subtypes."""
from abc import ABC, abstractmethod
from rest_framework.exceptions import ValidationError
from .models import Choice, MultipleChoiceQuestion, TrueFalseQuestion, FillInTheBlankQuestion


class AnswerEvaluationStrategy(ABC):
    @abstractmethod
    def evaluate(self, question, submitted):
        """Return normalized text, selected choice (if any), and correctness."""


class MCAnswerStrategy(AnswerEvaluationStrategy):
    def evaluate(self, question, submitted):
        selected = None
        try:
            selected = question.options.get(pk=int(submitted))
        except (ValueError, TypeError, Choice.DoesNotExist):
            # Accept text for older clients, but only an option belonging to this question.
            selected = question.options.filter(text__iexact=str(submitted).strip()).first()
        if selected is None:
            raise ValidationError({"answer_text": "Choose a valid option for this question."})
        correct_id = question.correct_option_id
        correct = selected.pk == correct_id
        # Older data may use Choice.is_correct instead of the subtype FK.
        if correct_id is None:
            correct = selected.is_correct
        return selected.text, selected, correct


class TFAnswerStrategy(AnswerEvaluationStrategy):
    def evaluate(self, question, submitted):
        value = str(submitted).strip().casefold()
        if value not in {"true", "false"}:
            raise ValidationError({"answer_text": "Answer must be true or false."})
        return value, None, question.is_correct(value)


class TextAnswerStrategy(AnswerEvaluationStrategy):
    def evaluate(self, question, submitted):
        answer = FillInTheBlankQuestion.normalize(submitted)
        if not answer:
            raise ValidationError({"answer_text": "Enter an answer."})
        return answer, None, question.is_correct(answer)


STRATEGIES = {
    MultipleChoiceQuestion: MCAnswerStrategy(),
    TrueFalseQuestion: TFAnswerStrategy(),
    FillInTheBlankQuestion: TextAnswerStrategy(),
}


def strategy_for(question):
    for subtype, strategy in STRATEGIES.items():
        if isinstance(question, subtype):
            return strategy
    raise ValidationError({"question": "This question type is not supported for gameplay."})
