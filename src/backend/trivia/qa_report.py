"""QA report format and counting rules for the staff QA dashboard.

Pure Python (no Django imports) so CI can build reports with tools/qa/build_report.py.

A report (schema team6-qa-report/1) is one CI run or local run:
    {"schema": ..., "generated_at": ISO time,
     "run": {"commit", "branch", "run_url", "source", "started_at", "job_results": {job: result}},
     "suites": [{"name", "kind": "backend"|"browser", "scope", "cases": [{"id", "outcome", ...}]}]}

Counting rules (also shown on the dashboard):
* An execution is one test case in one suite (backend database or browser project).
  A unique test case is counted once across suites.
* Outcomes: passed, failed, skipped, blocked. Errors count as failed. Retries count once,
  using the final result; a test that passed only on retry is "flaky" and counts as passed.
* Pass rate = passed / (passed + failed). Skipped and blocked are shown separately and never
  counted as passing. With no passed or failed executions the pass rate is unavailable.
* Duplicate suites (the same job uploaded twice) are counted once: the last one wins.
"""
import csv
import io
import json
import re
from collections import Counter, OrderedDict
from datetime import datetime, timezone

SCHEMA = "team6-qa-report/1"
OUTCOMES = ("passed", "failed", "skipped", "blocked")
RESOLVED_STATUSES = {"fixed", "verified", "closed", "resolved", "done"}
BUG_COLUMNS = ("bug_id", "status", "severity", "discovery_sprint")


class ReportError(ValueError):
    """The uploaded file is missing, malformed or not a QA report."""


def pass_rate(counts):
    executed = counts.get("passed", 0) + counts.get("failed", 0)
    return None if executed == 0 else round(100 * counts["passed"] / executed, 1)


def _counts(outcomes):
    c = Counter(outcomes)
    out = {k: c.get(k, 0) for k in OUTCOMES}
    out["total"] = sum(out.values())
    out["pass_rate"] = pass_rate(out)
    return out


def parse_time(value):
    try:
        t = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError as exc:
        raise ReportError(f"Invalid timestamp: {value!r}") from exc
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def validate_report(data):
    """Return the report with duplicate suites removed, or raise ReportError."""
    if not isinstance(data, dict) or data.get("schema") != SCHEMA:
        raise ReportError(f"Not a QA report: expected schema {SCHEMA!r}.")
    run = data.get("run")
    if not isinstance(run, dict) or not run.get("commit") or not run.get("started_at"):
        raise ReportError("The report has no run details (commit and start time are required).")
    parse_time(run["started_at"])
    suites = data.get("suites")
    if not isinstance(suites, list):
        raise ReportError("The report has no list of suites.")
    unique = OrderedDict()
    for suite in suites:
        if not isinstance(suite, dict) or suite.get("kind") not in ("backend", "browser") or not suite.get("name"):
            raise ReportError("Every suite needs a name and kind (backend or browser).")
        cases = suite.get("cases")
        if not isinstance(cases, list):
            raise ReportError(f"Suite {suite['name']!r} has no list of cases.")
        for case in cases:
            if not isinstance(case, dict) or not case.get("id") or case.get("outcome") not in OUTCOMES:
                raise ReportError(f"Suite {suite['name']!r} has a case without an id or a valid outcome.")
        unique[suite["name"]] = suite  # duplicate upload of the same job: keep the last
    return {**data, "suites": list(unique.values())}


def summarize_report(data):
    """Counts for the dashboard: per suite, all executions and unique test cases."""
    data = validate_report(data)
    suites, executions, by_case = [], [], OrderedDict()
    for suite in data["suites"]:
        final = OrderedDict()
        for case in suite["cases"]:
            final[case["id"]] = case  # retries listed twice: final result wins
        outcomes = [c["outcome"] for c in final.values()]
        executions += outcomes
        suites.append({"name": suite["name"], "kind": suite["kind"], "scope": suite.get("scope", ""),
                       "flaky": sum(bool(c.get("flaky")) for c in final.values()), **_counts(outcomes)})
        for case_id, case in final.items():
            by_case.setdefault((suite["kind"], case_id), []).append(case["outcome"])

    def unique_outcome(outcomes):
        for outcome in ("failed", "blocked", "passed"):
            if outcome in outcomes:
                return outcome
        return "skipped"

    unique = [unique_outcome(o) for o in by_case.values()]
    job_results = data["run"].get("job_results") or {}
    failed_jobs = sorted(job for job, result in job_results.items() if result not in ("success", "skipped"))
    executions_counts = _counts(executions)
    return {
        "run": data["run"],
        "generated_at": data.get("generated_at"),
        "suites": suites,
        "executions": executions_counts,
        "unique_cases": _counts(unique),
        "failed_jobs": failed_jobs,
        "run_failed": bool(failed_jobs) or executions_counts["failed"] > 0,
    }


def load_report_bytes(raw):
    try:
        data = json.loads(raw.decode("utf-8-sig") if isinstance(raw, bytes) else raw)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ReportError(f"The file is not valid JSON: {exc}") from exc
    return validate_report(data)


def summarize_bugs(raw):
    """Open/resolved counts by severity and discovery sprint from the team's defect log (bugs.csv)."""
    try:
        text = raw.decode("utf-8-sig") if isinstance(raw, bytes) else raw
        rows = list(csv.DictReader(io.StringIO(text)))
    except (UnicodeDecodeError, csv.Error) as exc:
        raise ReportError(f"The defect log is not a readable CSV: {exc}") from exc
    missing = [c for c in BUG_COLUMNS if not rows or c not in rows[0]]
    if missing:
        raise ReportError(f"The defect log is missing columns: {', '.join(missing)}.")
    bugs = []
    for row in rows:
        if not row["bug_id"].strip():
            continue
        status = row["status"].strip() or "Unknown"
        bugs.append({"id": row["bug_id"].strip(), "status": status,
                     "state": "resolved" if status.lower() in RESOLVED_STATUSES else "open",
                     "severity": row["severity"].strip() or "Unknown",
                     "sprint": row["discovery_sprint"].strip() or "Unknown",
                     "type": (row.get("defect_type") or "").strip(),
                     "description": re.sub(r"\s+", " ", (row.get("description") or "").strip())[:160]})
    by_severity, by_sprint = OrderedDict(), OrderedDict()
    for bug in bugs:
        by_severity.setdefault(bug["severity"], {"open": 0, "resolved": 0})[bug["state"]] += 1
        by_sprint.setdefault(bug["sprint"], {"open": 0, "resolved": 0})[bug["state"]] += 1
    return {"total": len(bugs), "open": sum(b["state"] == "open" for b in bugs),
            "resolved": sum(b["state"] == "resolved" for b in bugs),
            "by_severity": by_severity, "by_sprint": dict(sorted(by_sprint.items())),
            "open_bugs": [b for b in bugs if b["state"] == "open"]}


def playwright_suites(report, scope_prefix="Playwright"):
    """Suites (one per browser project) from Playwright's JSON reporter output."""
    projects = OrderedDict()

    def walk(suites):
        for suite in suites or []:
            for spec in suite.get("specs", []):
                case_id = spec["title"].split()[0] if re.match(r"(TC|TRIVIA)-", spec["title"]) else spec["title"]
                for test in spec.get("tests", []):
                    results = test.get("results") or [{}]
                    last = results[-1]
                    status = test.get("status")
                    error = json.dumps(last.get("error") or {})
                    if status == "skipped" or last.get("status") == "skipped":
                        outcome = "skipped"
                    elif status in ("expected", "flaky"):
                        outcome = "passed"
                    elif last.get("status") == "interrupted" or "browserType.launch" in error:
                        outcome = "blocked"  # the test could not run (environment), not a product failure
                    else:
                        outcome = "failed"
                    projects.setdefault(test.get("projectName") or "default", []).append({
                        "id": case_id, "title": spec["title"], "outcome": outcome,
                        "retries": max(len(results) - 1, 0), "flaky": status == "flaky"})
            walk(suite.get("suites"))

    walk(report.get("suites"))
    return [{"name": f"{scope_prefix} / {project}", "kind": "browser", "scope": f"Browser project {project}",
             "cases": cases} for project, cases in projects.items()]
