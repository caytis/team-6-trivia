"""
Command line entry point for playing a trivia quiz.

Reads quizzes from the database (added through the Django admin panel) and saves each
playthrough as a GameSession with one UserAnswer per question answered.

Run with:
    docker compose exec web python manage.py play_quiz
"""

from django.core.management.base import BaseCommand

from trivia.models import GameSession, Quiz, UserAnswer
from trivia.scoreCalc import calculate_score


class Command(BaseCommand):
    help = "Play a trivia quiz from the command line."

    def handle(self, *args, **options):
        self.stdout.write("=" * 40)
        self.stdout.write("Welcome to the Team 6 Trivia Game!")
        self.stdout.write("=" * 40)

        quizzes = list(Quiz.objects.all())
        if not quizzes:
            self.stdout.write(
                "\nNo quizzes exist yet. Add one through /admin before playing."
            )
            return

        player_name = input("\nEnter your name: ").strip() or "Guest"
        quiz = self.choose_quiz(quizzes)
        self.play_quiz(player_name, quiz)

    def choose_quiz(self, quizzes):
        """Lists quizzes and prompts until the player picks a valid one."""
        while True:
            self.stdout.write("\nAvailable quizzes:")
            for i, quiz in enumerate(quizzes, start=1):
                num_questions = quiz.questions.count()
                self.stdout.write(f"  {i}. {quiz.title} ({num_questions} questions)")

            choice = input("\nSelect a quiz by number: ").strip()
            if choice.isdigit() and 1 <= int(choice) <= len(quizzes):
                return quizzes[int(choice) - 1]
            self.stdout.write("That's not a valid choice, try again.")

    def play_quiz(self, player_name, quiz):
        """Walks through a quiz question by question, revealing the answer
        immediately after each one, then shows the final score."""
        questions = list(quiz.questions.all())
        if not questions:
            self.stdout.write(f"\n'{quiz.title}' doesn't have any questions yet.")
            return

        self.stdout.write(f"\nStarting quiz: {quiz.title}\n")

        game_session = GameSession.objects.create(quiz=quiz, player_name=player_name)

        correct_count = 0
        wrong_count = 0

        for i, question in enumerate(questions, start=1):
            choices = list(question.choices.all())
            if not choices:
                self.stdout.write(f"Question {i} has no answer choices, skipping.\n")
                continue

            self.stdout.write(f"Question {i}: {question.text}")
            letters = [chr(ord("A") + idx) for idx in range(len(choices))]
            for letter, choice in zip(letters, choices):
                self.stdout.write(f"   {letter}) {choice.text}")

            answer = input(f"Your answer ({'/'.join(letters)}): ").strip().upper()
            if answer not in letters:
                self.stdout.write("Didn't recognize that choice, counting it as wrong.\n")
                selected_choice = choices[0]
                is_correct = False
            else:
                selected_choice = choices[letters.index(answer)]
                is_correct = selected_choice.is_correct

            UserAnswer.objects.create(
                game_session=game_session,
                question=question,
                selected_choice=selected_choice,
            )

            if is_correct:
                self.stdout.write("Correct!\n")
                correct_count += 1
            else:
                correct_choice = question.choices.filter(is_correct=True).first()
                correct_text = correct_choice.text if correct_choice else "unknown"
                self.stdout.write(f"Incorrect. The correct answer was {correct_text}.\n")
                wrong_count += 1

        self.show_results(game_session, player_name, correct_count, wrong_count)

    def show_results(self, game_session, player_name, correct_count, wrong_count):
        name, score = calculate_score(player_name, correct_count, wrong_count)
        total = correct_count + wrong_count

        game_session.score = score
        game_session.save()

        self.stdout.write("=" * 40)
        self.stdout.write("Quiz complete!")
        self.stdout.write("=" * 40)
        self.stdout.write(f"Player: {name}")
        self.stdout.write(f"Correct answers: {correct_count} / {total}")
        self.stdout.write(f"Final score: {score}")