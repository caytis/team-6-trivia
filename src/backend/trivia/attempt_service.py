"""Transactional application service for anonymous quiz attempts."""
from django.db import IntegrityError, transaction
from django.db.models import Avg, Count
from django.utils import timezone
from rest_framework.exceptions import APIException, ValidationError

from .models import (
    Choice, FillInTheBlankQuestion, MultipleChoiceQuestion, Question,
    Quiz, QuizAttempt, QuizResponse, TrueFalseQuestion,
)


class Conflict(APIException):
    status_code = 409
    default_code = "conflict"
    default_detail = "The attempt state has changed. Refresh and try again."


def snapshot_quiz(quiz):
    """Canonical private answer key and content hash; never return the key before grading."""
    import hashlib
    import json
    from .serializers import PlayQuestionSerializer
    rows = []
    questions = quiz.questions.select_related("multiplechoicequestion__correct_option", "truefalsequestion", "fillintheblankquestion").prefetch_related("multiplechoicequestion__options", "options").order_by("id")
    for base in questions:
        question = base.as_subclass()
        row = dict(PlayQuestionSerializer(base).data)
        row["correct_answer"] = public_correct_answer(question)
        row["correct_ids"] = [choice.pk for choice in question.options.all() if choice.is_correct]
        if isinstance(question, MultipleChoiceQuestion) and question.correct_option_id:
            row["correct_ids"] = [question.correct_option_id]
        row["accepted_answers"] = question.get_accepted_answers() if isinstance(question, FillInTheBlankQuestion) else []
        rows.append(row)
    version = hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()
    return rows, version


def grade_snapshot(row, submitted):
    kind = row["question_type"]
    if kind == "MULTIPLE_CHOICE":
        selected = next((o for o in row["options"] if str(o["id"]) == str(submitted) or o["text"].strip().casefold() == str(submitted).strip().casefold()), None)
        if not selected:
            raise ValidationError({"answer_text": "Choose a valid option for this question."})
        return selected["text"], Choice.objects.filter(pk=selected["id"]).first(), selected["id"] in row["correct_ids"]
    if kind == "TRUE_FALSE":
        value = str(submitted).strip().casefold()
        if value not in {"true", "false"}:
            raise ValidationError({"answer_text": "Answer must be true or false."})
        return value, None, value == str(row["correct_answer"]["id"])
    answer = FillInTheBlankQuestion.normalize(submitted)
    if not answer:
        raise ValidationError({"answer_text": "Enter an answer."})
    return answer, None, answer in [FillInTheBlankQuestion.normalize(a) for a in row["accepted_answers"]]


def ensure_question_order(attempt):
    if not attempt.question_order:
        attempt.question_order = list(
            attempt.quiz.questions.order_by("id").values_list("id", flat=True)
        )
        attempt.save(update_fields=["question_order"])
    return attempt.question_order


def public_correct_answer(question):
    """Return the answer only after a response has been accepted."""
    if isinstance(question, MultipleChoiceQuestion):
        choice = question.correct_option
        return {"id": choice.pk, "text": choice.text} if choice else None
    if isinstance(question, TrueFalseQuestion):
        value = question.correct_answer
        return {"id": str(value).lower(), "text": str(value)}
    if isinstance(question, FillInTheBlankQuestion):
        answers = question.get_accepted_answers()
        return {"id": None, "text": " / ".join(answers)} if answers else None
    return None


def grade(question, submitted):
    """Normalize and grade a user response without trusting client score fields."""
    if isinstance(question, MultipleChoiceQuestion):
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
    if isinstance(question, TrueFalseQuestion):
        value = str(submitted).strip().casefold()
        if value not in {"true", "false"}:
            raise ValidationError({"answer_text": "Answer must be true or false."})
        return value, None, question.is_correct(value)
    if isinstance(question, FillInTheBlankQuestion):
        answer = FillInTheBlankQuestion.normalize(submitted)
        if not answer:
            raise ValidationError({"answer_text": "Enter an answer."})
        return answer, None, question.is_correct(answer)
    raise ValidationError({"question": "This question type is not supported for gameplay."})


@transaction.atomic
def submit_response(*, attempt_id, owner_token, question_id, submitted):
    try:
        attempt = QuizAttempt.objects.select_for_update().select_related("quiz").get(
            pk=attempt_id, owner_token=owner_token
        )
    except QuizAttempt.DoesNotExist:
        # Do not reveal whether another guest's identifier exists.
        raise ValidationError({"attempt": "Attempt not found for this browser session."})
    order = ensure_question_order(attempt)
    # Exact retries return the durable response without moving state or scoring again.
    prior = attempt.responses.filter(question_id=question_id).first()
    if prior:
        if prior.timed_out:
            return prior, prior.question.as_subclass(), True, True
        submitted_normalized = " ".join(str(submitted).split()).casefold()
        same_answer = submitted_normalized in {
            prior.answer_text.strip().casefold(),
            str(prior.selected_choice_id) if prior.selected_choice_id else "\0",
        }
        if same_answer:
            return prior, prior.question.as_subclass(), prior.timed_out, True
        raise Conflict("This question already has a different saved answer.")
    if attempt.is_complete:
        raise Conflict("This attempt is already complete.")
    if attempt.current_position >= len(order):
        raise Conflict("There are no unanswered questions in this attempt.")
    expected_id = order[attempt.current_position]
    if str(question_id) != str(expected_id):
        raise Conflict({"question": "Submit the current question in the stored quiz order."})

    try:
        question = Question.objects.select_for_update().select_related(
            "multiplechoicequestion", "truefalsequestion", "fillintheblankquestion"
        ).get(pk=expected_id, quiz_id=attempt.quiz_id).as_subclass()
    except Question.DoesNotExist:
        raise Conflict("The question is no longer available.")

    # A deadline is a server-side hook for the timer story. Late submissions are
    # deterministically recorded as timed out, with zero points; they are not graded.
    now = timezone.now()
    if ((attempt.question_deadline and now >= attempt.question_deadline)
            or (attempt.attempt_deadline and now >= attempt.attempt_deadline)):
        response, _ = QuizResponse.objects.get_or_create(
            attempt=attempt, question=question,
            defaults={"answer_text": "", "is_correct": False, "points_awarded": 0, "timed_out": True, "status": QuizResponse.Status.TIMED_OUT},
        )
        attempt.current_position += 1
        attempt.question_started_at = now if attempt.current_position < len(order) else None
        attempt.question_deadline = None
        attempt.save(update_fields=["current_position", "question_started_at", "question_deadline"])
        return response, question, True, False

    try:
        snapshot = next((q for q in attempt.content_snapshot if q["id"] == question.pk), None)
        normalized, selected, correct = grade_snapshot(snapshot, submitted) if snapshot else grade(question, submitted)
    except ValidationError:
        raise
    try:
        with transaction.atomic():
            response = QuizResponse.objects.create(
                attempt=attempt,
                question=question,
                answer_text=normalized,
                selected_choice=selected,
                is_correct=correct,
                # New attempts use immutable point values; legacy attempts retain their rule.
                points_awarded=(snapshot["points"] if snapshot else 1) if correct else 0,
                status=QuizResponse.Status.SUBMITTED,
            )
    except IntegrityError:
        # A concurrent/retried request cannot create or score a second response.
        response = QuizResponse.objects.get(attempt=attempt, question=question)
        if response.answer_text != normalized:
            raise Conflict("This question already has a different saved answer.")
        return response, question, response.timed_out, True
    attempt.score = sum(attempt.responses.values_list("points_awarded", flat=True))
    attempt.current_position += 1
    attempt.question_started_at = now if attempt.current_position < len(order) else None
    attempt.question_deadline = None
    attempt.save(update_fields=["score", "current_position", "question_started_at", "question_deadline"])
    return response, question, False, False


def quiz_score_stats(quiz, version=None):
    """Average final score over every completed attempt of `quiz` (abandoned attempts are not counted)."""
    attempts = QuizAttempt.objects.filter(quiz=quiz, completed_at__isnull=False)
    if version:
        attempts = attempts.filter(content_version=version)
    stats = attempts.aggregate(
        average=Avg("score"), attempts=Count("id")
    )
    average = stats["average"]
    return {
        "average_score": None if average is None else round(float(average), 1),
        "completed_attempts": stats["attempts"],
    }


@transaction.atomic
def complete_attempt(*, attempt_id, owner_token):
    try:
        attempt = QuizAttempt.objects.select_for_update().select_related("quiz").get(
            pk=attempt_id, owner_token=owner_token
        )
    except QuizAttempt.DoesNotExist:
        raise ValidationError({"attempt": "Attempt not found for this browser session."})
    if attempt.is_complete:
        return attempt
    order = ensure_question_order(attempt)
    # Persist explicit unanswered rows for a complete per-question summary.
    existing = set(attempt.responses.values_list("question_id", flat=True))
    missing = [qid for qid in order if qid not in existing]
    deadline_expired = bool(attempt.attempt_deadline and timezone.now() >= attempt.attempt_deadline)
    for question in Question.objects.filter(pk__in=missing, quiz_id=attempt.quiz_id):
        QuizResponse.objects.get_or_create(
            attempt=attempt, question=question,
            defaults={
                "answer_text": "", "is_correct": False, "points_awarded": 0,
                "timed_out": deadline_expired,
                "status": QuizResponse.Status.TIMED_OUT if deadline_expired else QuizResponse.Status.UNANSWERED,
            },
        )
    attempt.score = sum(attempt.responses.values_list("points_awarded", flat=True))
    attempt.completed_at = timezone.now()
    attempt.question_deadline = None
    attempt.attempt_deadline = None
    attempt.question_started_at = None
    attempt.current_position = len(order)
    attempt.save(update_fields=["score", "completed_at", "question_deadline", "attempt_deadline", "question_started_at", "current_position"])
    return attempt
