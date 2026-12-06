"""TRIVIA-43 follow-up: per-quiz leaderboard of each player's best completed score."""
from django.test import Client

from .models import Question, QuizAttempt, TrueFalseQuestion, Visibility, User
from .test_history import QUESTIONS, HistoryBase

CORRECT = ["Paris", "false", "zero"]
WRONG = ["Rome", "true", "nope"]


def answers_for(correct_count):
    """Answers that score exactly `correct_count` of the 3 questions."""
    return CORRECT[:correct_count] + WRONG[correct_count:]


class LeaderboardBase(HistoryBase):
    def player(self, quiz, name, score, email=None, display_name=""):
        """Sign in (creating the account once), play `quiz`, and finish with `score` correct answers."""
        client = self.clients.get(name)
        if client is None:
            client, profile = self.signed_in(name, email or f"{name}@example.com")
            if display_name:
                profile.display_name = display_name
                profile.save()
            self.clients[name] = client
        self.play(client, quiz, answers_for(score))
        return client

    def setUp(self):
        super().setUp()
        self.clients = {}
        self.owner = Client()
        self.quiz = self.build_quiz(self.owner)

    def board(self, quiz=None, client=None, **params):
        quiz = quiz or self.quiz
        query = "&".join(f"{key}={value}" for key, value in params.items())
        return (client or Client()).get(f"/api/quizzes/{quiz.pk}/leaderboard/" + (f"?{query}" if query else ""))

    def names(self, response):
        return [(row["rank"], row["display_name"], row["score"]) for row in response.json()["results"]]


class LeaderboardContentTests(LeaderboardBase):
    def test_empty_quiz_has_an_empty_board_with_the_possible_score(self):
        response = self.board()
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual((body["count"], body["results"], body["possible"], body["you"]), (0, [], 3, None))
        self.assertEqual(body["quiz"], {"id": self.quiz.pk, "title": "Mixed"})
        self.assertTrue(body["is_current_version"])

    def test_row_has_rank_public_name_and_best_over_possible(self):
        self.player(self.quiz, "alice", 2)
        row = self.board().json()["results"][0]
        self.assertEqual(row, {"rank": 1, "display_name": "alice", "score": 2, "possible": 3, "is_you": False})

    def test_guests_can_view_and_nothing_is_highlighted(self):
        self.player(self.quiz, "alice", 3)
        body = self.board().json()
        self.assertEqual(body["count"], 1)
        self.assertFalse(any(row["is_you"] for row in body["results"]))

    def test_only_get_is_allowed(self):
        response = Client().post(f"/api/quizzes/{self.quiz.pk}/leaderboard/", {}, content_type="application/json")
        self.assertEqual(response.status_code, 405)


class LeaderboardBestResultTests(LeaderboardBase):
    def test_one_row_per_player_with_the_best_score(self):
        for score in (1, 3, 2):
            self.player(self.quiz, "alice", score)
        body = self.board().json()
        self.assertEqual(body["count"], 1)
        self.assertEqual(body["results"][0]["score"], 3)

    def test_a_lower_later_score_never_replaces_the_best(self):
        self.player(self.quiz, "alice", 3)
        self.player(self.quiz, "alice", 0)
        self.assertEqual(self.names(self.board()), [(1, "alice", 3)])

    def test_a_better_retake_replaces_the_best(self):
        self.player(self.quiz, "alice", 1)
        self.player(self.quiz, "alice", 2)
        self.assertEqual(self.names(self.board()), [(1, "alice", 2)])

    def test_equal_scores_share_a_competition_rank_with_a_stable_order(self):
        self.player(self.quiz, "zed", 3)
        self.player(self.quiz, "bob", 3)
        self.player(self.quiz, "cara", 1)
        self.player(self.quiz, "amy", 3)
        self.assertEqual(self.names(self.board()), [(1, "amy", 3), (1, "bob", 3), (1, "zed", 3), (4, "cara", 1)])

    def test_ties_sort_by_name_ignoring_case_and_the_order_never_changes(self):
        self.player(self.quiz, "bravo", 2, display_name="alpha")
        self.player(self.quiz, "adam", 2, display_name="Charlie")
        first = self.names(self.board())
        self.assertEqual(first, [(1, "alpha", 2), (1, "Charlie", 2)])
        self.assertEqual(first, self.names(self.board()))


class LeaderboardEligibilityTests(LeaderboardBase):
    def test_guest_attempts_are_excluded(self):
        guest = Client()
        self.play(guest, self.quiz, CORRECT)
        self.assertEqual(self.board().json()["count"], 0)

    def test_unfinished_attempts_are_excluded(self):
        client, _ = self.signed_in("alice", "alice@example.com")
        self.play(client, self.quiz, CORRECT, finish=False)
        client.post("/api/quiz-attempts/", {"quiz": self.quiz.pk}, content_type="application/json")  # started, never answered
        self.assertEqual(self.board().json()["count"], 0)

    def test_a_player_with_only_an_unfinished_retake_keeps_the_finished_result(self):
        client = self.player(self.quiz, "alice", 2)
        self.play(client, self.quiz, CORRECT, finish=False)
        self.assertEqual(self.names(self.board()), [(1, "alice", 2)])

    def test_invalid_scores_are_excluded(self):
        self.player(self.quiz, "alice", 2)
        attempt = QuizAttempt.objects.get(user__username="alice")
        attempt.score = 99
        attempt.save(update_fields=["score"])
        self.player(self.quiz, "bob", 1)
        bob = QuizAttempt.objects.get(user__username="bob")
        self.assertEqual(self.names(self.board()), [(1, "bob", 1)])
        bob.score = -4
        bob.save(update_fields=["score"])
        self.assertEqual(self.board().json()["count"], 0)

    def test_inactive_accounts_are_excluded(self):
        self.player(self.quiz, "alice", 2)
        User.objects.filter(username="alice").update(is_active=False)
        self.assertEqual(self.board().json()["count"], 0)

    def test_other_quizzes_do_not_leak_in(self):
        other = self.build_quiz(self.owner, title="Other")
        self.player(other, "alice", 3)
        self.assertEqual(self.board().json()["count"], 0)
        self.assertEqual(self.board(other).json()["count"], 1)


class LeaderboardVersionTests(LeaderboardBase):
    def add_question(self):
        question = TrueFalseQuestion.objects.create(quiz=self.quiz, text="Added later", question_type="TRUE_FALSE",
                                                    points=1, correct_answer=True)
        return question

    def test_a_changed_quiz_starts_a_new_board_and_the_old_one_stays_available(self):
        self.player(self.quiz, "alice", 3)
        old_version = self.board().json()["version"]
        self.add_question()
        fresh = self.board().json()
        self.assertEqual((fresh["count"], fresh["possible"]), (0, 4))
        self.assertNotEqual(fresh["version"], old_version)
        old = self.board(version=old_version).json()
        self.assertEqual((old["count"], old["possible"], old["is_current_version"]), (1, 3, False))
        self.assertEqual(old["results"][0]["possible"], 3)

    def test_scores_from_different_versions_are_not_mixed(self):
        self.player(self.quiz, "alice", 3)
        self.add_question()
        self.clients.clear()
        client, _ = self.signed_in("bob", "bob@example.com")
        attempt = client.post("/api/quiz-attempts/", {"quiz": self.quiz.pk}, content_type="application/json").json()
        client.post(f"/api/quiz-attempts/{attempt['id']}/complete/", {}, content_type="application/json")
        body = self.board().json()
        self.assertEqual([row["display_name"] for row in body["results"]], ["bob"])

    def test_bad_or_unknown_version_values(self):
        self.assertEqual(self.board(version="not-hex!").status_code, 400)
        self.assertEqual(self.board(version="abcdef012345").status_code, 404)


class LeaderboardPaginationTests(LeaderboardBase):
    def fill(self, scores):
        for index, score in enumerate(scores):
            self.player(self.quiz, f"p{index:02d}", score)

    def test_pages_are_bounded_and_ordered(self):
        self.fill([3, 3, 2, 1, 0])
        first = self.board(page_size=2).json()
        second = self.board(page_size=2, page=2).json()
        third = self.board(page_size=2, page=3).json()
        self.assertEqual((first["count"], first["total_pages"], first["next_page"], first["previous_page"]), (5, 3, 2, None))
        self.assertEqual([(r["rank"], r["score"]) for r in first["results"]], [(1, 3), (1, 3)])
        self.assertEqual([(r["rank"], r["score"]) for r in second["results"]], [(3, 2), (4, 1)])
        self.assertEqual([(r["rank"], r["score"]) for r in third["results"]], [(5, 0)])
        self.assertIsNone(third["next_page"])

    def test_a_tie_across_a_page_boundary_keeps_its_rank(self):
        self.fill([3, 2, 2, 2, 1])
        second = self.board(page_size=2, page=2).json()
        self.assertEqual([(r["rank"], r["score"]) for r in second["results"]], [(2, 2), (2, 2)])
        third = self.board(page_size=2, page=3).json()
        self.assertEqual([(r["rank"], r["score"]) for r in third["results"]], [(5, 1)])

    def test_default_page_size_is_20_and_the_maximum_is_enforced(self):
        self.fill([1] * 21)
        body = self.board().json()
        self.assertEqual((body["page_size"], len(body["results"]), body["total_pages"]), (20, 20, 2))
        self.assertEqual(self.board(page_size=51).status_code, 400)
        self.assertEqual(self.board(page_size=0).status_code, 400)
        self.assertEqual(self.board(page="x").status_code, 400)

    def test_a_page_past_the_end_is_404_but_an_empty_board_page_one_is_fine(self):
        self.assertEqual(self.board().status_code, 200)
        self.assertEqual(self.board(page=2).status_code, 404)


class LeaderboardNamesAndPrivacyTests(LeaderboardBase):
    def test_display_name_is_shown_and_blank_falls_back_to_the_username(self):
        self.player(self.quiz, "alice", 3, display_name="Ace Player")
        self.player(self.quiz, "bob", 2)
        rows = {row["display_name"] for row in self.board().json()["results"]}
        self.assertEqual(rows, {"Ace Player", "bob"})

    def test_markup_in_a_name_is_returned_as_plain_text(self):
        self.player(self.quiz, "alice", 3, display_name='<img src=x onerror=alert(1)>')
        response = self.board()
        self.assertEqual(response["Content-Type"], "application/json")
        self.assertEqual(response.json()["results"][0]["display_name"], '<img src=x onerror=alert(1)>')

    def test_renaming_updates_the_board_and_nothing_private_is_exposed(self):
        client = self.player(self.quiz, "alice", 3, email="alice.private@example.com")
        client.patch("/api/auth/profile/", {"display_name": "New Name"}, content_type="application/json")
        response = self.board(client=client)
        body = response.json()
        self.assertEqual(body["results"][0]["display_name"], "New Name")
        self.assertEqual(set(body["results"][0]), {"rank", "display_name", "score", "possible", "is_you"})
        text = response.content.decode()
        for secret in ("alice.private@example.com", "pbkdf2", "password", "question_text", "answer"):
            self.assertNotIn(secret, text)


class LeaderboardCurrentPlayerTests(LeaderboardBase):
    def test_the_signed_in_players_row_is_flagged_and_summarized(self):
        self.player(self.quiz, "amy", 3)
        client = self.player(self.quiz, "zed", 1)
        body = self.board(client=client).json()
        self.assertEqual([row["is_you"] for row in body["results"]], [False, True])
        self.assertEqual(body["you"], {"rank": 2, "score": 1, "possible": 3})

    def test_the_summary_is_returned_even_when_the_row_is_on_another_page(self):
        for index in range(3):
            self.player(self.quiz, f"top{index}", 3)
        client = self.player(self.quiz, "low", 0)
        body = self.board(client=client, page_size=2).json()
        self.assertFalse(any(row["is_you"] for row in body["results"]))
        self.assertEqual(body["you"]["rank"], 4)

    def test_a_signed_in_player_with_no_result_has_no_summary(self):
        client, _ = self.signed_in("newbie", "newbie@example.com")
        self.assertIsNone(self.board(client=client).json()["you"])


class LeaderboardVisibilityTests(LeaderboardBase):
    def unlisted_quiz(self):
        owner, profile = self.signed_in("owner", "owner@example.com")
        quiz = self.build_quiz(owner, title="Secret")
        quiz.owner = profile
        quiz.visibility = Visibility.UNLISTED
        quiz.save()
        return owner, quiz

    def test_missing_quiz_is_404(self):
        self.assertEqual(Client().get("/api/quizzes/99999/leaderboard/").status_code, 404)

    def test_an_unlisted_quiz_looks_missing_without_its_link(self):
        _, quiz = self.unlisted_quiz()
        self.assertEqual(self.board(quiz).status_code, 404)
        self.assertEqual(self.board(quiz, share_token="wrong").status_code, 404)

    def test_an_unlisted_quiz_is_visible_with_its_link_or_to_its_owner(self):
        owner, quiz = self.unlisted_quiz()
        self.assertEqual(self.board(quiz, share_token=quiz.share_token).status_code, 200)
        self.assertEqual(self.board(quiz, client=owner).status_code, 200)

    def test_a_deleted_quiz_has_no_board_but_history_survives(self):
        self.player(self.quiz, "alice", 3)
        self.quiz.delete()
        self.assertEqual(Client().get(f"/api/quizzes/{self.quiz.pk}/leaderboard/").status_code, 404)
        self.assertEqual(QuizAttempt.objects.filter(user__username="alice").count(), 1)

    def test_scores_come_from_the_server_not_the_request(self):
        client = self.player(self.quiz, "alice", 1)
        attempt = QuizAttempt.objects.get(user__username="alice")
        client.post(f"/api/quiz-attempts/{attempt.pk}/complete/", {"score": 3}, content_type="application/json")
        self.assertEqual(self.names(self.board()), [(1, "alice", 1)])
