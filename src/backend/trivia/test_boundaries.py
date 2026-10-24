"""Sprint 2 boundary analysis of confirmed current validation contracts."""
from django.core.exceptions import ValidationError
from django.db import connection
from django.test import TestCase

from .models import Category, Quiz
from .serializers import NewQuestionSerializer, QuizBuilderSerializer


# ID, selected limit, value, expected validity. Each input executes separately.
CASES = [
    *[(f"TC-S2-BVA-T{n}", "title", value, valid) for n, (value, valid) in enumerate(
        [(0, False), (1, True), (2, True), (254, True), (255, True), (256, False)], 1)],
    *[(f"TC-S2-BVA-P{n}", "points", value, valid) for n, (value, valid) in enumerate(
        [(0, False), (1, True), (2, True)], 1)],
    *[(f"TC-S2-BVA-I{n}", "correct_index", value, valid) for n, (value, valid) in enumerate(
        [(-1, False), (0, True), (1, True), (2, True), (3, False)], 1)],
]


class ValidationBoundaryTests(TestCase):
    pass


def boundary_test(case_id, limit, value, expected):
    def test(self):
        if limit == "title":
            serializer = QuizBuilderSerializer(data={
                "title": "x" * value, "new_category_name": "Boundary",
                "questions": [{"text": "True?", "question_type": "TRUE_FALSE", "correct_answer": True}],
            })
        else:
            payload = {"text": "Pick", "question_type": "MULTIPLE_CHOICE",
                       "options": ["A", "B", "C"], "correct_index": 0, "points": 1}
            payload[limit] = value
            serializer = NewQuestionSerializer(data=payload)
        self.assertEqual(serializer.is_valid(), expected, serializer.errors)
        if not expected and limit in ("title", "points"):
            self.assertIn(limit, serializer.errors)
    test.__doc__ = f"{case_id}: {limit}={value}, valid={expected}"
    return test


for case in CASES:
    setattr(ValidationBoundaryTests, "test_" + case[0].replace("-", "_"), boundary_test(*case))


class ModelDatabaseBoundaryTests(TestCase):
    def test_TC_S2_BVA_M1(self):
        """TC-S2-BVA-M1: model full_clean rejects title length 256."""
        category = Category.objects.create(name="Boundary", description="Boundary")
        quiz = Quiz(category=category, title="x" * 256)
        with self.assertRaises(ValidationError) as raised:
            quiz.full_clean()
        self.assertIn("title", raised.exception.message_dict)

    def test_TC_S2_BVA_M2(self):
        """TC-S2-BVA-M2: SQLite save does not enforce varchar length 255."""
        if connection.vendor != "sqlite":
            self.skipTest("SQLite characterization only; MySQL enforcement depends on SQL mode")
        category = Category.objects.create(name="Boundary", description="Boundary")
        quiz = Quiz.objects.create(category=category, title="x" * 256)
        quiz.refresh_from_db()
        self.assertEqual(len(quiz.title), 256)
