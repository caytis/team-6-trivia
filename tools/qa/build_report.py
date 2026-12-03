"""Combine backend (QA test runner) and Playwright JSON results into one qa-report.json.

Usage (repository root):
    python tools/qa/build_report.py --artifacts <dir> [--artifacts <dir> ...] --out qa-report.json

Each --artifacts directory is searched for backend suites written by trivia.qa_runner
(qa-backend-*.json) and Playwright JSON reports (ui-results.json). Run metadata comes from
GitHub Actions environment variables in CI, or from git locally. Standard library only.
The result is uploaded on the staff QA dashboard (/admin/trivia/qaimport/).
"""
import argparse
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src" / "backend" / "trivia"))
import qa_report  # noqa: E402  (pure module, no Django needed)


def git(*args):
    try:
        return subprocess.check_output(["git", *args], cwd=ROOT, text=True, stderr=subprocess.DEVNULL).strip()
    except (OSError, subprocess.CalledProcessError):
        return ""


def run_metadata(suite_starts):
    env = os.environ
    started = min(suite_starts) if suite_starts else datetime.now(timezone.utc).isoformat()
    jobs = dict(item.split("=", 1) for item in env.get("QA_JOB_RESULTS", "").split(",") if "=" in item)
    if env.get("GITHUB_ACTIONS") == "true":
        return {"source": "github-actions", "commit": env["GITHUB_SHA"], "branch": env.get("GITHUB_REF_NAME", ""),
                "event": env.get("GITHUB_EVENT_NAME", ""), "workflow": env.get("GITHUB_WORKFLOW", ""),
                "run_url": f"{env['GITHUB_SERVER_URL']}/{env['GITHUB_REPOSITORY']}/actions/runs/{env['GITHUB_RUN_ID']}",
                "run_attempt": env.get("GITHUB_RUN_ATTEMPT", "1"), "started_at": started, "job_results": jobs}
    return {"source": "local", "commit": git("rev-parse", "HEAD") or "unknown",
            "branch": git("rev-parse", "--abbrev-ref", "HEAD"),
            "uncommitted_changes": bool(git("status", "--porcelain")),
            "run_url": "", "started_at": started, "job_results": jobs}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--artifacts", action="append", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    suites, starts = [], []
    for folder in map(Path, args.artifacts):
        for path in sorted(folder.rglob("qa-backend-*.json")):
            suite = json.loads(path.read_text(encoding="utf-8"))
            suites.append(suite)
            starts.append(suite.get("started_at"))
        for path in sorted(folder.rglob("ui-results.json")):
            report = json.loads(path.read_text(encoding="utf-8"))
            suites += qa_report.playwright_suites(report)
            starts.append(report.get("stats", {}).get("startTime"))
    starts = [s for s in starts if s]

    report = {"schema": qa_report.SCHEMA, "generated_at": datetime.now(timezone.utc).isoformat(),
              "run": run_metadata(starts), "suites": suites}
    summary = qa_report.summarize_report(report)  # validates before writing
    Path(args.out).write_text(json.dumps(report, indent=1), encoding="utf-8")
    e = summary["executions"]
    print(f"{args.out}: {len(summary['suites'])} suites, {e['total']} executions "
          f"({e['passed']} passed, {e['failed']} failed, {e['skipped']} skipped, {e['blocked']} blocked), "
          f"pass rate {e['pass_rate'] if e['pass_rate'] is not None else 'unavailable'}")


if __name__ == "__main__":
    main()
