import json
import os
import sys
import unittest
from types import SimpleNamespace

os.environ.setdefault("DATABASE_URL", "sqlite://")
os.environ.setdefault("JWT_SECRET_KEY", "test-only-secret")
sys.modules.pop("suggestions", None)

from fastapi import HTTPException

from auth import get_current_user
import suggestions


class FakeResult:
    def __init__(self, row=None):
        self.row = row

    def fetchone(self):
        return self.row


class FakeDB:
    def __init__(self, row):
        self.row = row
        self.queries = []

    def execute(self, statement, params=None):
        self.queries.append((str(statement), params or {}))
        return FakeResult(self.row)


def ml_result(*defects, status="success", size_confirmed=True):
    defect_rows = [
        {"class": defect, "confidence": 0.8, "box": [1, 2, 3, 4]}
        for defect in defects
    ]
    return {
        "success": status in {"success", "completed_without_size"},
        "status": status,
        "reference_confirmed": size_confirmed,
        "size_calibration": (
            {"physical_dimensions_confirmed": True} if size_confirmed else None
        ),
        "onion_count": 1,
        "all_defects_detected": defect_rows,
        "review_defects": [],
        "onions": [
            {
                "id": 1,
                "rotten": "rotten" in defects,
                "sprout": "sprout" in defects,
                "double_split": "double_split" in defects,
                "defects": defect_rows,
                "diameter_mm": 50.0 if size_confirmed else None,
                "grade": "Grade A" if size_confirmed else None,
            }
        ],
        "summary": {
            "defect_counts": {
                defect: int(defect in defects)
                for defect in suggestions.SUPPORTED_DEFECTS
            }
        },
    }


class MaliciousProvider:
    def generate(self, facts, deterministic_response):
        return {
            "recommended_action": "Separate the rotten onions immediately.",
            "handling_advice": ["Rotten was detected throughout the batch."],
        }


class SuggestionTests(unittest.TestCase):
    def call(self, result, user_id=7, provider=None):
        db = FakeDB(SimpleNamespace(ml_result=result))
        response = suggestions.create_batch_suggestion(
            "batch-a",
            db,
            user_id,
            provider or suggestions.DeterministicSuggestionProvider(),
        )
        return response, db

    def test_authenticated_owner_can_request_stable_suggestion(self):
        response, db = self.call(ml_result())
        self.assertEqual(
            set(response),
            {
                "batch_id",
                "summary",
                "recommended_action",
                "priority",
                "reason",
                "handling_advice",
                "limitations",
            },
        )
        self.assertEqual(
            db.queries[0][1], {"batch_id": "batch-a", "user_id": 7}
        )
        route = next(
            route
            for route in suggestions.router.routes
            if route.path == "/api/batches/{batch_id}/suggestion"
        )
        self.assertIn(
            get_current_user,
            [dependency.call for dependency in route.dependant.dependencies],
        )

    def test_another_user_cannot_access_batch(self):
        db = FakeDB(None)
        with self.assertRaises(HTTPException) as denied:
            suggestions.create_batch_suggestion(
                "batch-a", db, 8, suggestions.DeterministicSuggestionProvider()
            )
        self.assertEqual(denied.exception.status_code, 404)
        self.assertEqual(db.queries[0][1]["user_id"], 8)

    def test_missing_batch_returns_404(self):
        db = FakeDB(None)
        with self.assertRaises(HTTPException) as missing:
            suggestions.create_batch_suggestion(
                "missing", db, 7, suggestions.DeterministicSuggestionProvider()
            )
        self.assertEqual(missing.exception.status_code, 404)

    def test_rotten_result_has_high_priority(self):
        response, _ = self.call(ml_result("rotten"))
        self.assertEqual(response["priority"], "high")
        self.assertIn("visible rot", response["summary"].lower())

    def test_sprout_or_double_split_without_rotten_has_medium_priority(self):
        for defect in ("sprout", "double_split"):
            with self.subTest(defect=defect):
                response, _ = self.call(ml_result(defect))
                self.assertEqual(response["priority"], "medium")

    def test_no_supported_defects_has_normal_priority(self):
        response, _ = self.call(ml_result())
        self.assertEqual(response["priority"], "normal")
        self.assertIn("No supported visual defect", response["summary"])

    def test_not_assessable_or_unconfirmed_size_preserves_limitation(self):
        result = ml_result(status="not_assessable", size_confirmed=False)
        response, _ = self.call(result)
        self.assertIn(
            "Physical size grading was not confirmed for this inspection.",
            response["limitations"],
        )
        self.assertTrue(
            any("not fully assessable" in item for item in response["limitations"])
        )
        self.assertNotIn("50", json.dumps(response))
        self.assertNotIn("Grade A", json.dumps(response))

    def test_llm_cannot_introduce_unsupported_defect(self):
        response, _ = self.call(ml_result(), provider=MaliciousProvider())
        serialized = json.dumps(response).lower()
        self.assertNotIn("rotten onions immediately", serialized)
        self.assertNotIn("detected throughout", serialized)
        self.assertEqual(response["priority"], "normal")
        self.assertEqual(
            response["recommended_action"],
            "Continue normal handling and routine visual checks.",
        )

    def test_completed_without_size_keeps_defects_and_size_limitation(self):
        response, _ = self.call(
            ml_result("sprout", status="completed_without_size", size_confirmed=False)
        )
        self.assertEqual(response["priority"], "medium")
        self.assertIn("Sprouting", response["summary"])
        self.assertEqual(len(response["limitations"]), 1)


if __name__ == "__main__":
    unittest.main()