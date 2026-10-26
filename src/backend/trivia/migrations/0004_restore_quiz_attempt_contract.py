from django.db import migrations, models
import django.db.models.deletion


def backfill_choice_correct_flags(apps, schema_editor):
    Choice = apps.get_model("trivia", "Choice")
    MultipleChoiceQuestion = apps.get_model("trivia", "MultipleChoiceQuestion")
    correct_pairs = set(
        MultipleChoiceQuestion.objects.exclude(correct_option_id=None).values_list(
            "question_ptr_id", "correct_option_id"
        )
    )
    for choice in Choice.objects.all().iterator():
        expected = (choice.question_id, choice.pk) in correct_pairs
        if choice.is_correct != expected:
            Choice.objects.filter(pk=choice.pk).update(is_correct=expected)


def reverse_choice_correct_flags(apps, schema_editor):
    Choice = apps.get_model("trivia", "Choice")
    Choice.objects.all().update(is_correct=False)


class Migration(migrations.Migration):

    dependencies = [
        ("trivia", "0003_quiz_time_limit"),
    ]

    operations = [
        migrations.AlterField(
            model_name="quiz",
            name="category",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="quizzes",
                to="trivia.category",
            ),
        ),
        migrations.AlterField(
            model_name="question",
            name="question_type",
            field=models.CharField(
                choices=[
                    ("MULTIPLE_CHOICE", "Multiple Choice"),
                    ("TRUE_FALSE", "True/False"),
                    ("FILL_IN_THE_BLANK", "Fill in the Blank"),
                ],
                default="MULTIPLE_CHOICE",
                max_length=20,
            ),
        ),
        migrations.AlterField(
            model_name="question",
            name="difficulty",
            field=models.CharField(
                choices=[("EASY", "Easy"), ("MEDIUM", "Medium"), ("HARD", "Hard")],
                default="EASY",
                max_length=10,
            ),
        ),
        migrations.AlterField(
            model_name="choice",
            name="question",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name="options",
                to="trivia.question",
            ),
        ),
        migrations.AddField(
            model_name="choice",
            name="is_correct",
            field=models.BooleanField(default=False),
        ),
        migrations.RunPython(backfill_choice_correct_flags, reverse_choice_correct_flags),
        migrations.AlterField(
            model_name="gamesession",
            name="host",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="hosted_sessions",
                to="trivia.user",
            ),
        ),
        migrations.AlterField(
            model_name="gamesession",
            name="game_mode",
            field=models.CharField(default="CLASSIC", max_length=100),
        ),
        migrations.AddField(
            model_name="gamesession",
            name="player_name",
            field=models.CharField(default="Guest", max_length=150),
        ),
        migrations.AddField(
            model_name="gamesession",
            name="score",
            field=models.IntegerField(default=0),
        ),
        migrations.AddField(
            model_name="gamesession",
            name="quiz",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="game_sessions",
                to="trivia.quiz",
            ),
        ),
        migrations.CreateModel(
            name="QuizAttempt",
            fields=[
                ("id", models.AutoField(primary_key=True, serialize=False)),
                ("player_name", models.CharField(default="Guest", max_length=150)),
                ("score", models.IntegerField(default=0)),
                ("started_at", models.DateTimeField(auto_now_add=True)),
                ("completed_at", models.DateTimeField(blank=True, null=True)),
                ("quiz", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="attempts", to="trivia.quiz")),
            ],
            options={"ordering": ("-started_at", "-pk")},
        ),
        migrations.CreateModel(
            name="UserAnswer",
            fields=[
                ("id", models.AutoField(primary_key=True, serialize=False)),
                ("answered_at", models.DateTimeField(auto_now_add=True)),
                ("game_session", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="user_answers", to="trivia.gamesession")),
                ("question", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="user_answers", to="trivia.question")),
                ("selected_choice", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="user_answers", to="trivia.choice")),
            ],
        ),
        migrations.CreateModel(
            name="QuizResponse",
            fields=[
                ("id", models.AutoField(primary_key=True, serialize=False)),
                ("answer_text", models.TextField()),
                ("is_correct", models.BooleanField(default=False)),
                ("points_awarded", models.PositiveIntegerField(default=0)),
                ("answered_at", models.DateTimeField(auto_now_add=True)),
                ("attempt", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="responses", to="trivia.quizattempt")),
                ("question", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="quiz_responses", to="trivia.question")),
                ("selected_choice", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="quiz_responses", to="trivia.choice")),
            ],
            options={"ordering": ("answered_at", "pk")},
        ),
        migrations.AddConstraint(
            model_name="quizresponse",
            constraint=models.UniqueConstraint(fields=("attempt", "question"), name="unique_response_per_attempt_question"),
        ),
    ]
