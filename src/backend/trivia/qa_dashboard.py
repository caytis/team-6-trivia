"""Staff QA dashboard: import snapshots and build what the page and API show.

Refresh is manual: a staff user uploads the qa-report.json from a CI run (or a local run)
and optionally the defect log (bugs.csv). Nothing runs tests or calls Jira/GitHub here.
"""
from datetime import timedelta

from django.conf import settings
from django.utils import timezone

from . import qa_report
from .models import QaImport

MAX_UPLOAD_BYTES = 5 * 1024 * 1024
BUG_SCOPE = ("Defects logged in the team's defect log (bugs.csv, the format in docs/sprint3/metrics.md), all "
             "discovery sprints. Open = any status other than Fixed, Verified, Closed, Resolved or Done. This is "
             "the uploaded file as of its import time, not live Jira data.")


def stale_after():
    return timedelta(hours=getattr(settings, "QA_STALE_AFTER_HOURS", 72))


def _read(upload):
    if upload.size > MAX_UPLOAD_BYTES:
        raise qa_report.ReportError(f"The file is larger than {MAX_UPLOAD_BYTES // (1024 * 1024)} MB.")
    return upload.read()


def import_tests(raw, source_name, user=None):
    """Store a test report snapshot. A bad file is stored as an error import and re-raised."""
    try:
        report = qa_report.load_report_bytes(raw)
        qa_report.summarize_report(report)
    except qa_report.ReportError as exc:
        QaImport.objects.create(kind=QaImport.Kind.TESTS, source_name=source_name, imported_by=user,
                                ok=False, error=str(exc))
        raise
    run = report["run"]
    return QaImport.objects.create(
        kind=QaImport.Kind.TESTS, source_name=source_name, imported_by=user, ok=True, data=report,
        run_commit=run["commit"][:64], run_branch=str(run.get("branch", ""))[:255],
        run_started_at=qa_report.parse_time(run["started_at"]))


def import_bugs(raw, source_name, user=None):
    try:
        summary = qa_report.summarize_bugs(raw)
    except qa_report.ReportError as exc:
        QaImport.objects.create(kind=QaImport.Kind.BUGS, source_name=source_name, imported_by=user,
                                ok=False, error=str(exc))
        raise
    return QaImport.objects.create(kind=QaImport.Kind.BUGS, source_name=source_name, imported_by=user,
                                   ok=True, data=summary)


def import_upload(upload, kind, user):
    raw = _read(upload)
    return (import_tests if kind == QaImport.Kind.TESTS else import_bugs)(raw, upload.name, user)


def _state(kind):
    latest = QaImport.objects.filter(kind=kind).first()
    good = QaImport.objects.filter(kind=kind, ok=True).first()
    return {
        "latest_import": latest,
        "good_import": good,
        # The newest upload failed: show its error above the last good snapshot.
        "error": latest.error if latest and not latest.ok else "",
        "missing": good is None,
    }


def dashboard_data(now=None):
    now = now or timezone.now()
    tests, bugs = _state(QaImport.Kind.TESTS), _state(QaImport.Kind.BUGS)
    if tests["good_import"]:
        good = tests["good_import"]
        tests["summary"] = qa_report.summarize_report(good.data)
        tests["age"] = now - good.run_started_at
        tests["stale"] = tests["age"] > stale_after()
    if bugs["good_import"]:
        bugs["summary"] = bugs["good_import"].data
        bugs["stale"] = now - bugs["good_import"].imported_at > stale_after()
    return {"tests": tests, "bugs": bugs, "stale_hours": int(stale_after().total_seconds() // 3600),
            "bug_scope": BUG_SCOPE, "now": now}


def api_payload(now=None):
    data = dashboard_data(now)

    def info(imp):
        return None if imp is None else {"id": imp.id, "source_name": imp.source_name,
                                         "imported_at": imp.imported_at.isoformat(), "ok": imp.ok}

    out = {"stale_after_hours": data["stale_hours"], "bug_scope": BUG_SCOPE,
           "pass_rate_definition": "passed / (passed + failed); skipped and blocked are separate; "
                                   "unavailable when no test passed or failed"}
    for kind in ("tests", "bugs"):
        state = data[kind]
        out[kind] = {"latest_import": info(state["latest_import"]), "snapshot": info(state["good_import"]),
                     "error": state["error"], "missing": state["missing"], "stale": state.get("stale", False),
                     "summary": state.get("summary")}
    return out
