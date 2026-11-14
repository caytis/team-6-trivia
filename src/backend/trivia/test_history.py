"""Backlog User Story 2: a signed-in user's completed-attempt history and saved summaries."""
from datetime import timedelta

from django.test import Client, TestCase
from django.utils import timezone

from .models import Category, Quiz, QuizAttempt, QuizResponse
from .test_accounts import PASSWORD, AccountBase

QUESTIONS = [
    {"text": "Capital of France?", "question_type": "MULTIPLE_CHOICE", "points": 10,
     "options": ["Paris", "Rome"], "correct_index": 0},
    {"text": "The Earth is flat.", "question_type": "TRUE_FALSE", "points": 20, "correct_answer": False},
    {"text": "Water freezes at ___ degrees Celsius.", "question_type": "FILL_IN_THE_BLANK",
     "points": 30, "accepted_answers": ["0", "zero"]},
]


class HistoryBase(AccountBase):
    def setUp(self):
        self.category = Category.objects.create(name="History tests")

    def build_quiz(self, client, title="Mixed", questions=None):
        response = client.post("/api/quizzes/build/", {
            "title": title, "description": "d", "category": self.category.pk,
            "questions": questions or QUESTIONS,
        }, content_type="application/json")
        self.assertEqual(response.status_code, 201, response.content)
        return Quiz.objects.get(pk=response.json()["id"])

    def play(self, client, quiz, answers, finish=True):
        """Play through the real API. `answers` maps question position -> answer (None = skip)."""
        attempt = client.post("/api/quiz-attempts/", {"quiz": quiz.pk, "player_name": "P"},
                              content_type="application/json").json()
        order = attempt["question_order"]
        for position, answer in enumerate(answers):
            if answer is None:
                continue
            question = quiz.questions.get(pk=order[position]).as_subclass()
            value = answer
            if question.question_type == "MULTIPLE_CHOICE":
                value = question.options.get(text=answer).pk
            reply = client.post("/api/quiz-responses/", {"attempt": attempt["id"], "question": order[position],
                                                         "answer_text": str(value)}, content_type="application/json")
            self.assertIn(reply.status_code, (200, 201), reply.content)
        if finish:
            done = client.post(f"/api/quiz-attempts/{attempt['id']}/complete/", {}, content_type="application/json")
            self.assertEqual(done.status_code, 200, done.content)
        return QuizAttempt.objects.get(pk=attempt["id"])


class HistoryAccessTests(HistoryBase):
    def test_guest_is_refused_on_list_and_detail(self):
        guest = Client()
        self.assertEqual(guest.get("/api/history/").status_code, 401)
        self.assertEqual(guest.get("/api/history/1/").status_code, 401)
        self.assertNotIn("score", guest.get("/api/history/").content.decode())

    def test_history_is_read_only(self):
        client, _ = self.signed_in()
        self.assertEqual(client.post("/api/history/", {}, content_type="application/json").status_code, 405)

    def test_new_account_has_an_empty_history(self):
        client, _ = self.signed_in()
        body = client.get("/api/history/").json()
        self.assertEqual((body["count"], body["results"], body["total_pages"]), (0, [], 1))

    def test_other_users_attempt_is_not_listed_and_detail_is_404(self):
        alice, _ = self.signed_in("alice", "alice@example.com")
        bob, _ = self.signed_in("bobby", "bobby@example.com")
        quiz = self.build_quiz(alice)
        attempt = self.play(alice, quiz, ["Paris", "false", "zero"])
        self.assertEqual(bob.get("/api/history/").json()["count"], 0)
        self.assertEqual(bob.get(f"/api/history/{attempt.pk}/").status_code, 404)
        self.assertEqual(alice.get(f"/api/history/{attempt.pk}/").status_code, 200)

    def test_guest_attempts_never_appear_in_anyones_history(self):
        guest = Client()
        quiz = self.build_quiz(guest)
        self.play(guest, quiz, ["Paris", "false", "zero"])
        client, _ = self.signed_in()
        self.assertEqual(client.get("/api/history/").json()["count"], 0)

    def test_attempt_started_as_guest_then_signed_in_stays_unlinked(self):
        client = Client()
        quiz = self.build_quiz(client)
        attempt = client.post("/api/quiz-attempts/", {"quiz": quiz.pk}, content_type="application/json").json()
        self.post(client, "/api/auth/register/", {"username": "carol", "email": "carol@example.com",
                                                  "password": PASSWORD, "password_confirm": PASSWORD})
        self.assertIsNone(QuizAttempt.objects.get(pk=attempt["id"]).user)
        self.assertEqual(client.get("/api/history/").json()["count"], 0)


class HistoryListTests(HistoryBase):
    def test_completed_attempt_has_title_time_points_and_percent(self):
        client, profile = self.signed_in()
        quiz = self.build_quiz(client, title="Capitals")
        attempt = self.play(client, quiz, ["Paris", "true", "zero"])  # 2 of 3 correct
        self.assertEqual(attempt.user, profile)
        row = client.get("/api/history/").json()["results"][0]
        self.assertEqual((row["quiz_title"], row["score"], row["total"], row["percent"]), ("Capitals", 2, 3, 67))
        self.assertTrue(row["completed_at"])
        self.assertTrue(row["quiz_available"])

    def test_in_progress_and_abandoned_attempts_are_not_listed(self):
        client, _ = self.signed_in()
        quiz = self.build_quiz(client)
        self.play(client, quiz, ["Paris"], finish=False)
        self.assertEqual(client.get("/api/history/").json()["count"], 0)
        done = self.play(client, quiz, ["Paris", "false", "zero"])
        self.assertEqual([r["id"] for r in client.get("/api/history/").json()["results"]], [done.pk])

    def test_newest_first_and_ties_are_stable(self):
        client, _ = self.signed_in()
        quiz = self.build_quiz(client)
        ids = [self.play(client, quiz, ["Paris", "false", "zero"]).pk for _ in range(3)]
        now = timezone.now()
        QuizAttempt.objects.filter(pk=ids[0]).update(completed_at=now - timedelta(days=1))
        QuizAttempt.objects.filter(pk__in=ids[1:]).update(completed_at=now)  # tied
        order = [r["id"] for r in client.get("/api/history/").json()["results"]]
        self.assertEqual(order, [ids[2], ids[1], ids[0]])
        self.assertEqual(order, [r["id"] for r in client.get("/api/history/").json()["results"]])

    def test_zero_denominator_has_no_percent(self):
        client, profile = self.signed_in()
        quiz = self.build_quiz(client)
        QuizAttempt.objects.create(quiz=quiz, user=profile, quiz_title="Mixed", completed_at=timezone.now())
        row = client.get("/api/history/").json()["results"][0]
        self.assertEqual((row["total"], row["percent"]), (0, None))

    def test_default_page_size_is_20_with_next_and_previous(self):
        client, profile = self.signed_in()
        quiz = self.build_quiz(client)
        base = timezone.now()
        for i in range(25):
            QuizAttempt.objects.create(quiz=quiz, user=profile, quiz_title="Mixed", question_order=[1],
                                       completed_at=base - timedelta(minutes=i))
        first = client.get("/api/history/").json()
        self.assertEqual((len(first["results"]), first["page_size"], first["total_pages"], first["count"]), (20, 20, 2, 25))
        self.assertEqual((first["previous_page"], first["next_page"]), (None, 2))
        second = client.get("/api/history/?page=2").json()
        self.assertEqual((len(second["results"]), second["previous_page"], second["next_page"]), (5, 1, None))
        seen = [r["id"] for r in first["results"] + second["results"]]
        self.assertEqual(len(set(seen)), 25)

    def test_bad_paging_input_is_refused(self):
        client, _ = self.signed_in()
        for query in ("page=abc", "page=0", "page_size=0", "page_size=51", "page_size=x"):
            self.assertEqual(client.get(f"/api/history/?{query}").status_code, 400, query)
        self.assertEqual(client.get("/api/history/?page=2").status_code, 404)

    def test_viewing_history_does_not_change_saved_results(self):
        client, _ = self.signed_in()
        quiz = self.build_quiz(client)
        attempt = self.play(client, quiz, ["Paris", "false", "zero"])
        before = list(QuizAttempt.objects.filter(pk=attempt.pk).values()) + list(
            QuizResponse.objects.filter(attempt=attempt).values())
        for _ in range(3):
            client.get("/api/history/")
            client.get(f"/api/history/{attempt.pk}/")
        after = list(QuizAttempt.objects.filter(pk=attempt.pk).values()) + list(
            QuizResponse.objects.filter(attempt=attempt).values())
        self.assertEqual(before, after)


class HistoryDetailTests(HistoryBase):
    def test_summary_has_prompts_answers_correctness_points_and_total(self):
        client, _ = self.signed_in()
        quiz = self.build_quiz(client)
        attempt = self.play(client, quiz, ["Rome", "false", None])  # wrong, right, unanswered
        body = client.get(f"/api/history/{attempt.pk}/").json()
        self.assertEqual((body["score"], body["total"], body["percent"]), (1, 3, 33))
        rows = body["responses"]
        self.assertEqual([r["position"] for r in rows], [1, 2, 3])
        self.assertEqual([r["question_text"] for r in rows],
                         ["Capital of France?", "The Earth is flat.", "Water freezes at ___ degrees Celsius."])
        self.assertEqual([r["is_correct"] for r in rows], [False, True, False])
        self.assertEqual([r["points_awarded"] for r in rows], [0, 1, 0])
        self.assertEqual(rows[0]["answer_text"], "Rome")
        self.assertEqual(rows[0]["correct_answer"], "Paris")
        self.assertEqual(rows[1]["correct_answer"], "False")
        self.assertEqual(rows[2]["status"], "UNANSWERED")
        self.assertIn("zero", rows[2]["correct_answer"])

    def test_incomplete_attempt_detail_is_404(self):
        client, _ = self.signed_in()
        quiz = self.build_quiz(client)
        attempt = self.play(client, quiz, ["Paris"], finish=False)
        self.assertEqual(client.get(f"/api/history/{attempt.pk}/").status_code, 404)

    def test_editing_the_quiz_keeps_the_title_the_attempt_was_played_under(self):
        client, _ = self.signed_in()
        quiz = self.build_quiz(client, title="Original title")
        attempt = self.play(client, quiz, ["Paris", "false", "zero"])
        patched = client.patch(f"/api/quizzes/{quiz.pk}/", {"title": "Renamed"}, content_type="application/json")
        self.assertEqual(patched.status_code, 200, patched.content)
        body = client.get(f"/api/history/{attempt.pk}/").json()
        self.assertEqual(body["quiz_title"], "Original title")
        self.assertTrue(body["quiz_available"])

    def test_changing_a_question_does_not_change_the_saved_summary(self):
        client, _ = self.signed_in()
        quiz = self.build_quiz(client)
        attempt = self.play(client, quiz, ["Paris", "false", "zero"])
        quiz.questions.filter(text="Capital of France?").update(text="Rewritten later")
        rows = client.get(f"/api/history/{attempt.pk}/").json()["responses"]
        self.assertEqual(rows[0]["question_text"], "Capital of France?")

    def test_deleting_the_quiz_keeps_the_result_readable(self):
        client, _ = self.signed_in()
        quiz = self.build_quiz(client, title="Doomed")
        attempt = self.play(client, quiz, ["Paris", "true", "zero"])
        self.assertEqual(client.delete(f"/api/quizzes/{quiz.pk}/").status_code, 204)
        row = client.get("/api/history/").json()["results"][0]
        self.assertEqual((row["quiz_title"], row["quiz_available"], row["score"], row["total"]), ("Doomed", False, 2, 3))
        body = client.get(f"/api/history/{attempt.pk}/").json()
        self.assertEqual(body["responses"][0]["question_text"], "Capital of France?")
        self.assertEqual(body["responses"][0]["correct_answer"], "Paris")
        self.assertFalse(body["responses"][0]["question_available"])
        self.assertEqual(body["total"], 3)

    def test_rows_saved_before_snapshots_show_an_honest_placeholder(self):
        client, profile = self.signed_in()
        quiz = self.build_quiz(client)
        attempt = self.play(client, quiz, ["Paris", "false", "zero"])
        QuizResponse.objects.filter(attempt=attempt).update(question_text="", correct_answer_text="", question=None)
        rows = client.get(f"/api/history/{attempt.pk}/").json()["responses"]
        self.assertEqual(rows[0]["question_text"], "Question text is no longer available.")
        self.assertIsNone(rows[0]["correct_answer"])


class SnapshotAndBackfillTests(HistoryBase):
    def test_new_responses_and_attempts_store_snapshots(self):
        client, _ = self.signed_in()
        quiz = self.build_quiz(client, title="Snap")
        attempt = self.play(client, quiz, ["Paris"], finish=True)
        self.assertEqual(attempt.quiz_title, "Snap")
        by_text = {r.question_text: r for r in attempt.responses.all()}
        self.assertEqual(by_text["Capital of France?"].correct_answer_text, "Paris")
        self.assertEqual(by_text["The Earth is flat."].status, "UNANSWERED")
        self.assertEqual(by_text["The Earth is flat."].correct_answer_text, "False")

    def test_deleting_a_quiz_with_attempts_no_longer_errors_for_guests(self):
        guest = Client()
        quiz = self.build_quiz(guest)
        self.play(guest, quiz, ["Paris", "false", "zero"])
        self.assertEqual(guest.delete(f"/api/quizzes/{quiz.pk}/").status_code, 204)
