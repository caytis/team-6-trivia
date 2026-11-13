"""Play a quiz in the terminal and persist the guest attempt and answers."""

from django.core.management.base import BaseCommand, CommandError

from trivia.attempt_service import grade

from trivia.models import (
    FillInTheBlankQuestion,
    GameSession,
    MultipleChoiceQuestion,
    Quiz,
    QuizAttempt,
    QuizResponse,
    TrueFalseQuestion,
    UserAnswer,
)


class Command(BaseCommand):
    help = "Play a trivia quiz from the command line."

    def handle(self, *args, **options):
        self.stdout.write("=" * 40)
        self.stdout.write("Welcome to the Team 6 Trivia Game!")
        self.stdout.write("=" * 40)
        quizzes = list(Quiz.objects.prefetch_related("questions").order_by("id"))
        if not quizzes:
            self.stdout.write("\nNo quizzes exist yet. Add one through /admin before playing.")
            return
        player_name = input("\nEnter your name: ").strip() or "Guest"
        quiz = self.choose_quiz(quizzes)
        self.play_quiz(player_name, quiz)

    def choose_quiz(self, quizzes):
        while True:
            self.stdout.write("\nAvailable quizzes:")
            for i, quiz in enumerate(quizzes, start=1):
                self.stdout.write(f"  {i}. {quiz.title} ({quiz.questions.count()} questions)")
            choice = input("\nSelect a quiz by number: ").strip()
            if choice.isdigit() and 1 <= int(choice) <= len(quizzes):
                return quizzes[int(choice) - 1]
            self.stdout.write("That's not a valid choice, try again.")

    def play_quiz(self, player_name, quiz):
        questions = list(quiz.questions.select_related(
            "multiplechoicequestion", "truefalsequestion", "fillintheblankquestion"
        ).prefetch_related("multiplechoicequestion__options").order_by("id"))
        if not questions:
            self.stdout.write(f"\n'{quiz.title}' doesn't have any questions yet.")
            return

        questions = [question.as_subclass() for question in questions]
        if any(not isinstance(question, (MultipleChoiceQuestion, TrueFalseQuestion, FillInTheBlankQuestion))
               for question in questions):
            raise CommandError('Quiz contains unsupported question types; recreate those questions using the quiz builder or a typed question admin.')

        attempt = QuizAttempt.objects.create(quiz=quiz, player_name=player_name)
        legacy_session = GameSession.objects.create(quiz=quiz, player_name=player_name)
        self.stdout.write(f"\nStarting quiz: {quiz.title}\n")
        correct_count = wrong_count = 0
        for i, base_question in enumerate(questions, start=1):
            question = base_question.as_subclass()
            self.stdout.write(f"Question {i}: {question.text}")
            selected_choice = None
            if isinstance(question, MultipleChoiceQuestion):
                choices = list(question.options.order_by('id'))
                if not choices:
                    self.stdout.write("This question has no answer choices, skipping.\n")
                    continue
                letters = [chr(ord("A") + idx) for idx in range(len(choices))]
                for letter, choice in zip(letters, choices):
                    self.stdout.write(f"   {letter}) {choice.text}")
                answer = input(f"Your answer ({'/'.join(letters)}): ").strip().upper()
                if answer in letters:
                    selected_choice = choices[letters.index(answer)]
                    answer_text = selected_choice.text
                else:
                    self.stdout.write("Didn't recognize that choice, counting it as wrong.\n")
                    answer_text = answer
                    selected_choice = choices[0]
                    is_correct = False
                if answer in letters:
                    _, _, is_correct = grade(question, str(selected_choice.pk))
                if not is_correct:
                    correct_choice = question.correct_option or question.options.filter(is_correct=True).order_by('id').first()
                    correct_text = correct_choice.text if correct_choice else "unknown"
                    self.stdout.write(f"Incorrect. The correct answer was {correct_text}.\n")
            elif isinstance(question, TrueFalseQuestion):
                answer_text = input("Your answer (true/false): ").strip()
                is_correct = question.is_correct(answer_text)
                if not is_correct:
                    self.stdout.write(f"Incorrect. The correct answer was {question.correct_answer}.\n")
            elif isinstance(question, FillInTheBlankQuestion):
                answer_text = input("Your answer: ").strip()
                is_correct = question.is_correct(answer_text)
                if not is_correct:
                    accepted = question.get_accepted_answers()
                    self.stdout.write(f"Incorrect. Accepted answer(s): {', '.join(accepted) or 'unknown'}.\n")
            else:
                self.stdout.write("Unsupported question type, skipping.\n")
                continue

            QuizResponse.objects.create(
                attempt=attempt,
                question=question,
                answer_text=answer_text,
                selected_choice=selected_choice,
                is_correct=is_correct,
                points_awarded=1 if is_correct else 0,  # same rule as the web: +1 correct, 0 wrong
            )
            if isinstance(question, MultipleChoiceQuestion):
                UserAnswer.objects.create(
                    game_session=legacy_session,
                    question=question,
                    selected_choice=selected_choice,
                )
            if is_correct:
                self.stdout.write("Correct!\n")
                correct_count += 1
            else:
                wrong_count += 1

        self.show_results(attempt, legacy_session, player_name, correct_count, wrong_count)

    def show_results(self, attempt, legacy_session, player_name, correct_count, wrong_count):
        # Same rule as the web: one point per correct answer, nothing for a wrong one.
        name, score = player_name, correct_count
        total = correct_count + wrong_count
        attempt.complete(score=score)
        legacy_session.score = score
        legacy_session.save(update_fields=["score"])
        legacy_session.end()
        self.stdout.write("=" * 40)
        self.stdout.write("Quiz complete!")
        self.stdout.write("=" * 40)
        self.stdout.write(f"Player: {name}")
        self.stdout.write(f"Correct answers: {correct_count} / {total}")
        self.stdout.write(f"Final score: {score}")
