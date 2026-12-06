"""Sprint 4: a Play again action on each history entry. Retakes reuse the normal start flow."""
from django.test import Client

from .models import QuizAttempt, TrueFalseQuestion, Visibility
from .test_history import HistoryBase

CORRECT = ["Paris", "false", "zero"]
WRONG = ["Rome", "true", "nope"]


class PlayAgainBase(HistoryBase):
    def setUp(self):
        super().setUp()
        self.client_a, self.alice = self.signed_in("alice", "alice@example.com")
        self.quiz = self.build_quiz(self.client_a)
        self.quiz.owner = self.alice
        self.quiz.save()
        self.first = self.play(self.client_a, self.quiz, CORRECT[:2] + ["nope"])  # 2 / 3

    def check(self, attempt=None, client=None):
        return (client or self.client_a).get(f"/api/history/{(attempt or self.first).pk}/play-again/")

    def history(self, client=None):
        return (client or self.client_a).get("/api/history/").json()

    def start(self, client=None):
        """The normal start flow, exactly as the quiz page calls it."""
        return (client or self.client_a).post("/api/quiz-attempts/", {"quiz": self.quiz.pk, "player_name": "Guest"},
                                              content_type="application/json")


class PlayAgainAvailabilityTests(PlayAgainBase):
    def test_a_published_quiz_is_playable_and_unchanged(self):
        response = self.check()
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual((body["playable"], body["quiz_id"], body["quiz_changed"], body["changes"]),
                         (True, self.quiz.pk, False, []))
        self.assertEqual((body["previous_score"], body["previous_total"], body["current_total"]), (2, 3, 3))

    def test_history_entries_say_whether_they_are_playable(self):
        item = self.history()["results"][0]
        self.assertEqual((item["playable"], item["unavailable_reason"]), (True, ""))
        detail = self.client_a.get(f"/api/history/{self.first.pk}/").json()
        self.assertTrue(detail["playable"])

    def test_a_deleted_quiz_is_unavailable_everywhere(self):
        self.quiz.delete()
        item = self.history()["results"][0]
        self.assertEqual((item["playable"], item["unavailable_reason"]), (False, "deleted"))
        response = self.check()
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["reason"], "deleted")
        self.assertIn("deleted", response.json()["detail"])

    def test_an_unlisted_quiz_is_unavailable_to_someone_else_but_not_to_its_owner(self):
        bob, _ = self.signed_in("bobby", "bobby@example.com")
        # bob plays while the quiz is public, then the owner stops publishing it
        bobs = self.play(bob, self.quiz, CORRECT)
        self.quiz.visibility = Visibility.UNLISTED
        self.quiz.save()
        self.assertEqual(self.check(bobs, bob).status_code, 409)
        self.assertEqual(self.check(bobs, bob).json()["reason"], "not_public")
        self.assertEqual(self.history(bob)["results"][0]["unavailable_reason"], "not_public")
        self.assertEqual(self.check().status_code, 200)  # the owner may still play it

    def test_a_quiz_with_no_questions_is_unavailable(self):
        self.quiz.questions.all().delete()
        self.assertEqual(self.check().json()["reason"], "empty")
        self.assertEqual(self.history()["results"][0]["unavailable_reason"], "empty")

    def test_an_unavailable_quiz_cannot_be_started_by_skipping_the_page(self):
        self.quiz.visibility = Visibility.UNLISTED
        self.quiz.owner = None
        self.quiz.save()
        direct = self.start(Client())
        self.assertEqual(direct.status_code, 400)
        self.assertEqual(QuizAttempt.objects.filter(completed_at__isnull=True).count(), 0)
        quiz_id = self.quiz.pk
        self.quiz.delete()
        gone = self.client_a.post("/api/quiz-attempts/", {"quiz": quiz_id}, content_type="application/json")
        self.assertEqual(gone.status_code, 400)


class PlayAgainChangeNoticeTests(PlayAgainBase):
    def test_a_renamed_quiz_is_reported_and_the_old_result_keeps_its_title(self):
        self.quiz.title = "Renamed"
        self.quiz.save()
        body = self.check().json()
        self.assertEqual((body["quiz_changed"], body["changes"]), (True, ["title"]))
        self.assertEqual((body["previous_title"], body["quiz_title"]), ("Mixed", "Renamed"))
        self.assertEqual(self.history()["results"][0]["quiz_title"], "Mixed")

    def test_added_questions_are_reported_with_the_new_length(self):
        TrueFalseQuestion.objects.create(quiz=self.quiz, text="New", question_type="TRUE_FALSE", points=1, correct_answer=True)
        body = self.check().json()
        self.assertEqual((body["quiz_changed"], body["changes"]), (True, ["questions"]))
        self.assertEqual((body["previous_total"], body["current_total"]), (3, 4))

    def test_the_saved_result_and_snapshot_are_preserved_after_a_change(self):
        before = self.client_a.get(f"/api/history/{self.first.pk}/").json()
        TrueFalseQuestion.objects.create(quiz=self.quiz, text="New", question_type="TRUE_FALSE", points=1, correct_answer=True)
        self.quiz.title = "Renamed"
        self.quiz.save()
        after = self.client_a.get(f"/api/history/{self.first.pk}/").json()
        for key in ("quiz_title", "score", "total", "responses"):
            self.assertEqual(before[key], after[key])


class PlayAgainRetakeTests(PlayAgainBase):
    def test_checking_creates_no_attempt_however_often_it_is_called(self):
        count = QuizAttempt.objects.count()
        for _ in range(3):
            self.check()
        self.assertEqual(QuizAttempt.objects.count(), count)

    def test_starting_alone_creates_a_fresh_attempt_that_is_not_in_history(self):
        reply = self.start()
        self.assertEqual(reply.status_code, 201)
        new = QuizAttempt.objects.get(pk=reply.json()["id"])
        self.assertNotEqual(new.pk, self.first.pk)
        self.assertEqual((new.score, new.current_position, new.responses.count(), new.completed_at), (0, 0, 0, None))
        self.assertEqual(new.user_id, self.alice.pk)
        self.assertEqual(new.quiz_version, self.first.quiz_version)
        self.assertEqual(self.history()["count"], 1)

    def test_a_completed_retake_is_a_separate_history_entry_and_the_original_is_unchanged(self):
        original = self.client_a.get(f"/api/history/{self.first.pk}/").json()
        retake = self.play(self.client_a, self.quiz, CORRECT)  # 3 / 3
        self.assertNotEqual(retake.pk, self.first.pk)
        listing = self.history()
        self.assertEqual(listing["count"], 2)
        self.assertEqual([item["score"] for item in listing["results"]], [3, 2])
        self.assertEqual(self.client_a.get(f"/api/history/{self.first.pk}/").json(), original)
        self.assertEqual(self.client_a.get(f"/api/history/{retake.pk}/").json()["score"], 3)

    def test_a_worse_retake_is_also_recorded_without_touching_the_original(self):
        self.play(self.client_a, self.quiz, WRONG)  # 0 / 3
        scores = sorted(item["score"] for item in self.history()["results"])
        self.assertEqual(scores, [0, 2])
        self.first.refresh_from_db()
        self.assertEqual(self.first.score, 2)

    def test_a_completed_retake_counts_on_the_leaderboard_by_the_best_score_rule(self):
        self.play(self.client_a, self.quiz, WRONG)
        board = Client().get(f"/api/quizzes/{self.quiz.pk}/leaderboard/").json()
        self.assertEqual([(row["display_name"], row["score"]) for row in board["results"]], [("alice", 2)])
        self.play(self.client_a, self.quiz, CORRECT)
        board = Client().get(f"/api/quizzes/{self.quiz.pk}/leaderboard/").json()
        self.assertEqual([(row["display_name"], row["score"]) for row in board["results"]], [("alice", 3)])

    def test_an_unfinished_retake_does_not_change_history_or_the_leaderboard(self):
        self.play(self.client_a, self.quiz, CORRECT, finish=False)
        self.assertEqual(self.history()["count"], 1)
        board = Client().get(f"/api/quizzes/{self.quiz.pk}/leaderboard/").json()
        self.assertEqual(board["results"][0]["score"], 2)

    def test_the_retake_gets_its_own_fresh_answers_and_progress(self):
        retake = self.play(self.client_a, self.quiz, CORRECT[:1], finish=False)
        self.assertEqual((retake.responses.count(), retake.current_position, retake.score), (1, 1, 1))
        self.assertEqual(self.first.responses.count(), 3)


class PlayAgainPermissionTests(PlayAgainBase):
    def test_guests_are_refused(self):
        self.assertEqual(Client().get(f"/api/history/{self.first.pk}/play-again/").status_code, 401)

    def test_another_users_result_looks_missing(self):
        bob, _ = self.signed_in("bobby", "bobby@example.com")
        self.assertEqual(self.check(client=bob).status_code, 404)
        self.assertEqual(bob.get(f"/api/history/{self.first.pk}/").status_code, 404)

    def test_an_unfinished_attempt_cannot_be_used(self):
        pending = self.play(self.client_a, self.quiz, CORRECT[:1], finish=False)
        self.assertEqual(self.check(pending).status_code, 404)

    def test_the_endpoint_is_read_only(self):
        response = self.client_a.post(f"/api/history/{self.first.pk}/play-again/", {}, content_type="application/json")
        self.assertEqual(response.status_code, 405)
