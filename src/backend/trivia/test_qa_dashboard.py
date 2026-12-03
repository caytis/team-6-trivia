"""Staff QA dashboard: counting rules, imports, staleness, bug scope and access control (TC-S4-QA-*)."""
import io
import json
import os
import tempfile
import unittest
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import Client, TestCase, override_settings
from django.utils import timezone

from . import qa_dashboard, qa_report
from .models import QaImport
from .qa_runner import QAResult

NOW = timezone.now()


def report(suites, job_results=None, started=None):
    return {"schema": qa_report.SCHEMA, "generated_at": NOW.isoformat(),
            "run": {"source": "github-actions", "commit": "a" * 40, "branch": "main",
                    "run_url": "https://github.com/caytis/team-6-trivia/actions/runs/1",
                    "started_at": (started or NOW).isoformat(), "job_results": job_results or {}},
            "suites": suites}


def suite(name, kind, *outcomes, ids=None):
    return {"name": name, "kind": kind, "scope": name,
            "cases": [{"id": (ids or [f"t{i}" for i in range(len(outcomes))])[i], "outcome": o} for i, o in enumerate(outcomes)]}


BUGS_CSV = (
    "bug_id,date_found,status,severity,discovery_sprint,defect_type,description\n"
    "BUG-1,2026-10-03,Verified,High,1,Product code,old\n"
    "BUG-2,2026-11-07,Fixed,Medium,3,Product code,fixed one\n"
    "BUG-3,2026-11-13,Open,Medium,3,Requirement,still open\n"
    "BUG-4,2026-12-01,In Progress,High,4,Product code,being worked on\n"
)


class CountingRuleTests(TestCase):
    def test_TC_S4_QA_001_known_counts_and_pass_rate_formula(self):
        s = qa_report.summarize_report(report([
            suite("Django / sqlite", "backend", "passed", "passed", "failed", "skipped"),
            suite("Playwright / chromium", "browser", "passed", "blocked", "passed", ids=["A", "B", "C"]),
        ]))
        e = s["executions"]
        self.assertEqual((e["passed"], e["failed"], e["skipped"], e["blocked"], e["total"]), (4, 1, 1, 1, 7))
        self.assertEqual(e["pass_rate"], 80.0)  # 4 / (4 + 1); skipped and blocked are not counted as passing
        self.assertTrue(s["run_failed"])

    def test_TC_S4_QA_002_zero_executed_tests_give_unavailable_not_100(self):
        s = qa_report.summarize_report(report([suite("Django / sqlite", "backend", "skipped", "skipped")]))
        self.assertIsNone(s["executions"]["pass_rate"])
        empty = qa_report.summarize_report(report([]))
        self.assertEqual(empty["executions"]["total"], 0)
        self.assertIsNone(empty["executions"]["pass_rate"])

    def test_TC_S4_QA_003_retries_and_duplicate_jobs_count_once(self):
        retried = {"name": "Playwright / firefox", "kind": "browser",
                   "cases": [{"id": "A", "outcome": "failed"}, {"id": "A", "outcome": "passed", "flaky": True}]}
        s = qa_report.summarize_report(report([retried, retried, suite("Playwright / firefox", "browser", "passed", ids=["A"])]))
        self.assertEqual(s["executions"]["total"], 1)  # same job uploaded three times; retry listed twice
        self.assertEqual(s["executions"]["passed"], 1)

    def test_TC_S4_QA_004_unique_cases_versus_executions(self):
        s = qa_report.summarize_report(report([
            suite("Django / sqlite", "backend", "passed", "passed", ids=["x", "y"]),
            suite("Django / mysql", "backend", "passed", "failed", ids=["x", "y"]),
            suite("Playwright / chromium", "browser", "passed", ids=["x"]),
        ]))
        self.assertEqual(s["executions"]["total"], 5)
        u = s["unique_cases"]
        self.assertEqual((u["total"], u["passed"], u["failed"]), (3, 2, 1))  # backend y failed on MySQL

    def test_TC_S4_QA_005_failed_ci_job_marks_run_failed_even_with_no_failed_tests(self):
        s = qa_report.summarize_report(report([suite("Django / sqlite", "backend", "passed")],
                                              job_results={"backend": "success", "browser": "failure"}))
        self.assertEqual(s["failed_jobs"], ["browser"])
        self.assertTrue(s["run_failed"])

    def test_TC_S4_QA_006_playwright_json_statuses(self):
        pw = {"suites": [{"specs": [
            {"title": "TC-S2-UI-001 home", "tests": [{"projectName": "webkit", "status": "expected", "results": [{"status": "passed"}]}]},
            {"title": "TC-S2-UI-002 browse", "tests": [{"projectName": "webkit", "status": "unexpected", "results": [{"status": "failed"}]}]},
            {"title": "TC-S2-UI-003 flaky", "tests": [{"projectName": "webkit", "status": "flaky", "results": [{"status": "failed"}, {"status": "passed"}]}]},
            {"title": "TC-S2-UI-004 skip", "tests": [{"projectName": "webkit", "status": "skipped", "results": [{"status": "skipped"}]}]},
            {"title": "TC-S2-UI-005 launch", "tests": [{"projectName": "webkit", "status": "unexpected",
                                                     "results": [{"status": "failed", "error": {"message": "browserType.launch: spawn UNKNOWN"}}]}]},
        ]}]}
        (only,) = qa_report.playwright_suites(pw)
        self.assertEqual(only["name"], "Playwright / webkit")
        self.assertEqual([c["outcome"] for c in only["cases"]], ["passed", "failed", "passed", "skipped", "blocked"])
        self.assertEqual([c["id"] for c in only["cases"]][:2], ["TC-S2-UI-001", "TC-S2-UI-002"])
        self.assertEqual(qa_report.summarize_report(report([only]))["suites"][0]["flaky"], 1)


class BackendRunnerTests(TestCase):
    def test_TC_S4_QA_007_runner_writes_one_outcome_per_test(self):
        class Sample(unittest.TestCase):
            def test_pass(self):
                pass

            def test_fail(self):
                self.fail("no")

            def test_error(self):
                raise RuntimeError("boom")

            @unittest.skip("not today")
            def test_skip(self):
                pass

            def test_subtest_fails(self):
                for i in range(2):
                    with self.subTest(i=i):
                        self.assertEqual(i, 0)

        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "qa.json")
            old = os.environ.get("QA_REPORT_PATH")
            os.environ["QA_REPORT_PATH"] = path
            try:
                runner = unittest.TextTestRunner(stream=io.StringIO(), resultclass=QAResult)
                runner.run(unittest.defaultTestLoader.loadTestsFromTestCase(Sample))
            finally:
                os.environ.pop("QA_REPORT_PATH") if old is None else os.environ.__setitem__("QA_REPORT_PATH", old)
            data = json.load(open(path, encoding="utf-8"))
        outcomes = {c["id"].rsplit(".", 1)[-1]: c["outcome"] for c in data["cases"]}
        self.assertEqual(outcomes, {"test_pass": "passed", "test_fail": "failed", "test_error": "failed",
                                    "test_skip": "skipped", "test_subtest_fails": "failed"})
        qa_report.summarize_report(report([data]))  # the runner's output is a valid suite


class ImportAndSourceTests(TestCase):
    def test_TC_S4_QA_008_malformed_or_missing_report_is_stored_as_error(self):
        for raw, needle in ((b"{not json", "not valid JSON"), (b'{"schema": "other"}', "Not a QA report"),
                            (json.dumps(report("nope")).encode(), "no list of suites")):
            with self.assertRaises(qa_report.ReportError) as ctx:
                qa_dashboard.import_tests(raw, "bad.json")
            self.assertIn(needle, str(ctx.exception))
        latest = QaImport.objects.first()
        self.assertFalse(latest.ok)
        data = qa_dashboard.dashboard_data()
        self.assertTrue(data["tests"]["missing"])
        self.assertIn("no list of suites", data["tests"]["error"])

    def test_TC_S4_QA_009_error_upload_keeps_last_good_snapshot_visible(self):
        qa_dashboard.import_tests(json.dumps(report([suite("Django / sqlite", "backend", "passed")])).encode(), "good.json")
        with self.assertRaises(qa_report.ReportError):
            qa_dashboard.import_tests(b"{", "broken.json")
        data = qa_dashboard.dashboard_data()
        self.assertEqual(data["tests"]["good_import"].source_name, "good.json")
        self.assertTrue(data["tests"]["error"])
        self.assertEqual(data["tests"]["summary"]["executions"]["passed"], 1)

    @override_settings(QA_STALE_AFTER_HOURS=72)
    def test_TC_S4_QA_010_old_runs_are_stale(self):
        qa_dashboard.import_tests(json.dumps(report([suite("Django / sqlite", "backend", "passed")],
                                                    started=NOW - timedelta(hours=73))).encode(), "old.json")
        self.assertTrue(qa_dashboard.dashboard_data()["tests"]["stale"])
        qa_dashboard.import_tests(json.dumps(report([suite("Django / sqlite", "backend", "passed")])).encode(), "new.json")
        self.assertFalse(qa_dashboard.dashboard_data()["tests"]["stale"])

    def test_TC_S4_QA_011_bug_scope_open_versus_resolved(self):
        b = qa_report.summarize_bugs(BUGS_CSV.encode())
        self.assertEqual((b["total"], b["open"], b["resolved"]), (4, 2, 2))
        self.assertEqual(b["by_severity"]["Medium"], {"open": 1, "resolved": 1})
        self.assertEqual(b["by_sprint"]["4"], {"open": 1, "resolved": 0})
        self.assertEqual([x["id"] for x in b["open_bugs"]], ["BUG-3", "BUG-4"])
        with self.assertRaises(qa_report.ReportError):
            qa_report.summarize_bugs(b"id,name\n1,x\n")

    def test_TC_S4_QA_012_import_command(self):
        with tempfile.TemporaryDirectory() as tmp:
            tests = os.path.join(tmp, "qa-report.json")
            bugs = os.path.join(tmp, "bugs.csv")
            open(tests, "w", encoding="utf-8").write(json.dumps(report([suite("Django / sqlite", "backend", "passed")])))
            open(bugs, "w", encoding="utf-8").write(BUGS_CSV)
            call_command("import_qa", tests=tests, bugs=bugs, stdout=io.StringIO())
            with self.assertRaises(CommandError):
                call_command("import_qa", tests=os.path.join(tmp, "missing.json"), stdout=io.StringIO())
        self.assertEqual(QaImport.objects.filter(ok=True).count(), 2)


class AccessAndPageTests(TestCase):
    URL = "/admin/trivia/qaimport/"

    def setUp(self):
        User = get_user_model()
        self.admin = User.objects.create_superuser("qaadmin", "qa@example.com", "Sturdy-pass-92")
        self.member = User.objects.create_user("member", "m@example.com", "Sturdy-pass-92")
        self.staff_no_perm = User.objects.create_user("staffer", "s@example.com", "Sturdy-pass-92", is_staff=True)
        self.viewer = User.objects.create_user("viewer", "v@example.com", "Sturdy-pass-92", is_staff=True)
        self.viewer.user_permissions.add(Permission.objects.get(codename="view_qaimport"))

    def client_for(self, user):
        c = Client()
        if user:
            c.force_login(user)
        return c

    def test_TC_S4_QA_013_only_authorized_staff_see_page_and_api(self):
        self.assertEqual(self.client_for(None).get(self.URL).status_code, 302)  # to admin login
        self.assertEqual(self.client_for(self.member).get(self.URL).status_code, 302)  # not staff
        self.assertEqual(self.client_for(self.staff_no_perm).get(self.URL).status_code, 403)
        self.assertEqual(self.client_for(self.viewer).get(self.URL).status_code, 200)
        self.assertEqual(self.client_for(self.admin).get(self.URL).status_code, 200)
        for user, code in ((None, 403), (self.member, 403), (self.staff_no_perm, 403), (self.viewer, 200), (self.admin, 200)):
            self.assertEqual(self.client_for(user).get("/api/qa/summary/").status_code, code, user)

    def test_TC_S4_QA_014_upload_refreshes_page_and_errors_are_shown(self):
        admin = self.client_for(self.admin)
        page = admin.get(self.URL).content.decode()
        self.assertIn("No test report has been imported yet", page)
        good = json.dumps(report([suite("Django / sqlite", "backend", "passed", "failed", "skipped")],
                                 job_results={"backend": "failure"})).encode()
        r = admin.post(self.URL + "upload/", {"tests": SimpleUploadedFile("qa-report.json", good),
                                              "bugs": SimpleUploadedFile("bugs.csv", BUGS_CSV.encode())}, follow=True)
        page = r.content.decode()
        self.assertIn("Imported qa-report.json", page)
        self.assertIn("This run FAILED", page)
        self.assertIn("50.0%", page)  # 1 / (1 + 1)
        self.assertIn("4 logged, 2 open, 2 resolved", page)
        r = admin.post(self.URL + "upload/", {"tests": SimpleUploadedFile("broken.json", b"{")}, follow=True)
        page = r.content.decode()
        self.assertIn("Latest upload failed", page)
        self.assertIn("previous good snapshot", page)

    def test_TC_S4_QA_015_viewer_cannot_upload_and_get_does_not_import(self):
        viewer = self.client_for(self.viewer)
        self.assertNotIn("Import snapshot", viewer.get(self.URL).content.decode())
        r = viewer.post(self.URL + "upload/", {"tests": SimpleUploadedFile("qa-report.json", b"{}")})
        self.assertEqual(r.status_code, 403)
        self.assertEqual(self.client_for(self.admin).get(self.URL + "upload/").status_code, 302)
        self.assertEqual(QaImport.objects.count(), 0)
