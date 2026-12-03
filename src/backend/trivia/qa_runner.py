"""Django test runner that also writes per-test outcomes as a QA report suite (JSON).

Active only when QA_REPORT_PATH is set, e.g. in CI:
    QA_REPORT_PATH=qa-backend-sqlite.json QA_SUITE_NAME="Django / sqlite" python manage.py test trivia
Without it, tests run exactly as with Django's default runner.
"""
import json
import os
import time
import unittest
from datetime import datetime, timezone

from django.test.runner import DiscoverRunner


class QAResult(unittest.TextTestResult):
    def startTestRun(self):
        super().startTestRun()
        self.qa_outcomes = {}
        self.qa_started = datetime.now(timezone.utc)
        self.qa_clock = time.monotonic()

    def _set(self, test, outcome):
        test_id = test.id()
        # A test that already failed (e.g. in a subtest) stays failed.
        if self.qa_outcomes.get(test_id) != "failed":
            self.qa_outcomes[test_id] = outcome

    def addSuccess(self, test):
        super().addSuccess(test)
        self._set(test, "passed")

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self._set(test, "failed")

    def addError(self, test, err):  # import errors, setUpClass errors and crashes count as failed
        super().addError(test, err)
        self._set(test, "failed")

    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        self._set(test, "skipped")

    def addExpectedFailure(self, test, err):
        super().addExpectedFailure(test, err)
        self._set(test, "passed")

    def addUnexpectedSuccess(self, test):
        super().addUnexpectedSuccess(test)
        self._set(test, "failed")

    def addSubTest(self, test, subtest, err):
        super().addSubTest(test, subtest, err)
        if err is not None:
            self._set(test, "failed")

    def stopTestRun(self):
        super().stopTestRun()
        path = os.environ.get("QA_REPORT_PATH")
        if not path:
            return
        suite = {
            "name": os.environ.get("QA_SUITE_NAME", "Django"),
            "kind": "backend",
            "scope": os.environ.get("QA_SUITE_SCOPE", "Django test suite"),
            "started_at": self.qa_started.isoformat(),
            "duration_s": round(time.monotonic() - self.qa_clock, 3),
            "cases": [{"id": test_id, "outcome": outcome} for test_id, outcome in sorted(self.qa_outcomes.items())],
        }
        with open(path, "w", encoding="utf-8") as f:
            json.dump(suite, f, indent=1)


class QAReportRunner(DiscoverRunner):
    def get_resultclass(self):
        return QAResult if os.environ.get("QA_REPORT_PATH") else super().get_resultclass()
