"""Profile aggregates over saved, account-linked history (SRS-G-048..052)."""
from django.test import Client
from django.utils import timezone

from .models import Category, QuizAttempt, QuizResponse
from .test_history import HistoryBase, QUESTIONS


class ProfileStatisticsTests(HistoryBase):
    def stats(self, client, query=""):
        response = client.get("/api/auth/profile/" + query)
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response["Cache-Control"], "private, no-store")
        return response.json()["statistics"]

    def saved(self, profile, quiz, score, possible, snapshot=None, completed=True):
        return QuizAttempt.objects.create(user=profile, quiz=quiz, score=score,
            question_order=list(range(1, possible + 1)), category_snapshot=snapshot,
            completed_at=timezone.now() if completed else None)

    def test_empty_and_private(self):
        """TC-STAT-API-001: empty, guest, inactive and cross-user access."""
        alice, profile = self.signed_in()
        bob, other = self.signed_in("bobby", "bobby@example.com")
        quiz = self.build_quiz(bob)
        self.play(bob, quiz, ["Paris", "false", "zero"])
        empty = {"attempt_count": 0, "scored_attempt_count": 0,
                 "average_percent": None, "best_categories": []}
        self.assertEqual(self.stats(alice, f"?user_id={other.pk}&id={other.pk}"), empty)
        self.assertEqual(self.stats(bob)["attempt_count"], 1)
        self.assertEqual(Client().get("/api/auth/profile/").status_code, 401)
        profile.is_active = False
        profile.save(update_fields=["is_active"])
        self.assertEqual(alice.get("/api/auth/profile/").status_code, 401)

    def test_mean_retakes_and_refresh(self):
        """TC-STAT-API-002: average of attempt percentages, not pooled points."""
        client, profile = self.signed_in()
        mixed = self.build_quiz(client)
        small = self.build_quiz(client, questions=QUESTIONS[:1])
        self.play(client, mixed, ["Rome", "true", "wrong"])
        self.play(client, small, ["Paris"])
        self.assertEqual(self.stats(client)["average_percent"], 50)
        self.play(client, small, ["Paris"])
        self.play(client, mixed, ["Paris"], finish=False)
        self.play(Client(), small, ["Paris"])
        stats = self.stats(client)
        self.assertEqual((stats["attempt_count"], stats["scored_attempt_count"], stats["average_percent"]), (3, 3, 67))
        self.assertEqual(stats["best_categories"], [{"id": self.category.pk, "name": self.category.name,
                                                      "attempt_count": 3, "average_percent": 67}])

    def test_all_history_and_ties(self):
        """TC-STAT-API-003: all pages; exact ties, category counts, zero-score ranking."""
        client, profile = self.signed_in()
        quiz = self.build_quiz(client)
        other = Category.objects.create(name="Other")
        a = {"id": self.category.pk, "name": self.category.name}
        b = {"id": other.pk, "name": other.name}
        for _ in range(22):
            self.saved(profile, quiz, 1, 2, a)
        self.saved(profile, quiz, 2, 4, b)
        self.saved(profile, quiz, 0, 1, {"id": 999, "name": "Lower"})
        stats = self.stats(client, "?page=2&page_size=1")
        self.assertEqual(stats["attempt_count"], 24)
        self.assertEqual(stats["average_percent"], 48)
        self.assertEqual([(r["id"], r["attempt_count"], r["average_percent"]) for r in stats["best_categories"]],
                         [(self.category.pk, 22, 50), (other.pk, 1, 50)])

    def test_snapshot_survives_edits_and_deletion(self):
        """TC-STAT-API-004: use category captured at start, including deleted categories."""
        client, _ = self.signed_in()
        quiz = self.build_quiz(client, questions=QUESTIONS[:1])
        attempt = self.play(client, quiz, ["Paris"])
        original = self.category.name
        self.assertEqual(attempt.category_snapshot, {"id": self.category.pk, "name": original})
        replacement = Category.objects.create(name="Replacement")
        quiz.category = replacement
        quiz.save(update_fields=["category"])
        self.category.name = "Renamed"
        self.category.save(update_fields=["name"])
        self.category.delete()
        quiz.delete()
        self.assertEqual(self.stats(client)["best_categories"][0]["name"], original)
        self.assertEqual(self.stats(client)["average_percent"], 100)

    def test_missing_category_and_denominator(self):
        """TC-STAT-API-005: legacy fallback, zero possible, uncategorized."""
        client, profile = self.signed_in()
        quiz = self.build_quiz(client, questions=QUESTIONS[:1])
        zero = self.saved(profile, quiz, 0, 0, {"id": self.category.pk, "name": self.category.name})
        self.assertIsNone(self.stats(client)["average_percent"])
        legacy = self.saved(profile, quiz, 1, 0)
        QuizResponse.objects.create(attempt=legacy, question=quiz.questions.first(), answer_text="Paris", points_awarded=1)
        quiz.category = None
        quiz.save(update_fields=["category"])
        self.play(client, quiz, ["Rome"])
        stats = self.stats(client)
        self.assertEqual((stats["attempt_count"], stats["scored_attempt_count"], stats["average_percent"]), (3, 2, 50))
        self.assertEqual(stats["best_categories"], [])
