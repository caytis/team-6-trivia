"""TRIVIA-75: public catalog filtering happens before pagination."""
from django.test import TestCase
from django.utils import timezone

from .models import Category, Quiz, TrueFalseQuestion, Visibility


class CatalogTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.science = Category.objects.create(name="Science")
        cls.art = Category.objects.create(name="Art")
        cls.mixed = cls.quiz("Space & Science", cls.science, ["EASY", "HARD"])
        cls.easy = cls.quiz("Science basics", cls.science, ["EASY"])
        cls.medium = cls.quiz("Painting", cls.art, ["MEDIUM"], description="Space colours")
        cls.hidden = cls.quiz("Secret Space", cls.science, ["HARD"], visibility=Visibility.UNLISTED)

    @staticmethod
    def quiz(title, category, difficulties, **kwargs):
        quiz = Quiz.objects.create(title=title, category=category, **kwargs)
        for difficulty in difficulties:
            TrueFalseQuestion.objects.create(quiz=quiz, text="True?", question_type="TRUE_FALSE",
                                             difficulty=difficulty, correct_answer=True)
        return quiz

    def catalog(self, **params):
        response = self.client.get("/api/quizzes/catalog/", params)
        self.assertEqual(response.status_code, 200, response.content)
        return response.json()

    def ids(self, **params):
        return [quiz["id"] for quiz in self.catalog(**params)["results"]]

    def test_TC_CAT_API_001_trimmed_partial_case_insensitive_search_and_description(self):
        self.assertEqual(self.ids(search="  sCiEn  "), [self.easy.id, self.mixed.id])
        self.assertEqual(self.ids(search="SPACE"), [self.medium.id, self.mixed.id])

    def test_TC_CAT_API_002_category_only(self):
        self.assertEqual(self.ids(category=self.art.id), [self.medium.id])

    def test_TC_CAT_API_003_difficulty_matches_any_question_and_reports_mixed(self):
        self.assertEqual(self.ids(difficulty="HARD"), [self.mixed.id])
        self.assertEqual(self.ids(difficulty="EASY"), [self.easy.id, self.mixed.id])
        result = self.catalog(difficulty="HARD")["results"][0]
        self.assertEqual(result["difficulties"], ["EASY", "HARD"])
        self.assertNotIn("questions", result)

    def test_TC_CAT_API_004_combined_filters_use_and(self):
        self.assertEqual(self.ids(search="space", category=self.science.id, difficulty="HARD"), [self.mixed.id])
        self.assertEqual(self.ids(search="space", category=self.art.id, difficulty="HARD"), [])

    def test_TC_CAT_API_005_blank_filters_reset_and_no_matches(self):
        self.assertEqual(self.catalog(search="missing")["count"], 0)
        self.assertEqual(self.catalog(search="  ", category="", difficulty="")["count"], 3)

    def test_TC_CAT_API_006_unlisted_never_in_catalog_even_for_owner(self):
        from .accounts import register_user
        owner = register_user("catalogowner", "owner@example.com", "Catalog-Password-2026!")
        self.hidden.owner = owner
        self.hidden.save()
        self.client.force_login(owner.auth_user)
        self.assertNotIn(self.hidden.id, self.ids(search="space", difficulty="HARD"))
        self.assertNotIn("share_token", str(self.catalog()))

    def test_TC_CAT_API_007_filters_apply_to_all_pages_with_stable_tie_order(self):
        quizzes = [self.quiz(f"Page target {i}", self.art, ["HARD", "HARD"]) for i in range(26)]
        Quiz.objects.filter(pk__in=[q.pk for q in quizzes]).update(created_at=timezone.now())
        params = {"search": "target", "category": self.art.id, "difficulty": "HARD"}
        first = self.catalog(**params)
        second = self.catalog(**params, page=2)
        self.assertEqual(first["count"], 26)
        self.assertEqual(len(first["results"]), 24)
        self.assertIn("search=target", first["next"])
        self.assertEqual([q["id"] for q in first["results"] + second["results"]], [q.id for q in reversed(quizzes)])
        self.assertIsNone(second["next"])
        self.assertIsNotNone(second["previous"])

    def test_TC_CAT_API_008_special_characters_are_literal(self):
        self.assertEqual(self.ids(search="&"), [self.mixed.id])
        self.assertEqual(self.ids(search="%"), [])
        self.assertEqual(self.ids(search="' OR 1=1 --"), [])

    def test_TC_CAT_API_009_invalid_filters_and_page_are_rejected(self):
        for params in ({"category": "oops"}, {"category": "-1"}, {"category": "9" * 5000}, {"difficulty": "IMPOSSIBLE"}):
            with self.subTest(params=params):
                self.assertEqual(self.client.get("/api/quizzes/catalog/", params).status_code, 400)
        self.assertEqual(self.client.get("/api/quizzes/catalog/", {"page": 99}).status_code, 404)

    def test_TC_CAT_API_010_empty_quiz_has_no_difficulty_and_legacy_list_stays_array(self):
        empty = self.quiz("Empty", self.art, [])
        self.assertNotIn(empty.id, self.ids(difficulty="EASY"))
        self.assertEqual(self.catalog()["results"][0]["difficulties"], [])
        self.assertIsInstance(self.client.get("/api/quizzes/").json(), list)
