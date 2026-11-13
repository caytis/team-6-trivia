"""Related QA measurements: unit-test coverage versus defects found, per sprint and per module.

Usage (repository root):  python tools/sprint3/metrics.py
Reads docs/sprint3/bugs.csv and docs/sprint3/evidence/coverage/sprint<N>-coverage.json and rewrites the
generated block in docs/sprint3/metrics.md. Standard library only.

To add a sprint, measure coverage at its closing commit (see docs/sprint3/metrics.md, "How to re-measure"),
save the JSON, test log and report under docs/sprint3/evidence/coverage/, and add an entry to SPRINTS.
"""
import csv
import json
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "docs/sprint3/evidence/coverage"
BUGS = ROOT / "docs/sprint3/bugs.csv"
REPORT = ROOT / "docs/sprint3/metrics.md"

# Closing commit per sprint. Sprint 1 uses its last tested commit: the branch head (06c3d8e onward) does not import.
SPRINTS = [
    {"sprint": "1", "commit": "5d3106d", "date": "2026-10-03", "browser_cases": 0},
    {"sprint": "2", "commit": "8891f2c", "date": "2026-10-25", "browser_cases": 24},
    {"sprint": "3", "commit": "6644a48 (to date)", "date": "2026-11-13", "browser_cases": 46},
]
STAGES = {"Unit / integration": r"Unit|Integration", "System (browser)": r"System", "CI or review": r"CI|Review"}
BEGIN, END = "<!-- BEGIN GENERATED (tools/sprint3/metrics.py) -->", "<!-- END GENERATED -->"


def pct(num, den):
    return f"{100 * num / den:.1f}% ({num}/{den})" if den else "N/A"


def stage_of(found_by):
    return next(name for name, pattern in STAGES.items() if re.search(pattern, found_by))


def main():
    bugs = list(csv.DictReader(BUGS.open(encoding="utf8")))
    lines = []

    # ---- Per sprint ----
    lines += ["### Per sprint", "",
              "| Sprint | Commit | Statement coverage | Branch coverage | Automated tests (backend / browser cases) "
              "| Defects found (code / test / requirement) | Found by unit or integration tests | Found by browser tests "
              "| Found by CI or review | Defects per 100 statements |",
              "|---|---|---|---|---|---|---|---|---|---|"]
    per_sprint = {}
    for s in SPRINTS:
        totals = json.loads((EVIDENCE / f"sprint{s['sprint']}-coverage.json").read_text(encoding="utf8"))["totals"]
        log = (EVIDENCE / f"sprint{s['sprint']}-tests.txt").read_text(encoding="utf8")
        ran = re.search(r"Ran (\d+) tests", log)
        failed = re.search(r"failures=(\d+)", log)
        found = [b for b in bugs if b["discovery_sprint"] == s["sprint"]]
        kinds = defaultdict(int)
        for b in found:
            kinds["code" if "product" in b["defect_type"].lower() else "requirement" if b["defect_type"] == "Requirement"
                  else "test"] += 1
        by_stage = defaultdict(int)
        for b in found:
            by_stage[stage_of(b["found_by_stage"])] += 1
        draft = sum("Draft" in b["confirmation"] for b in found)
        tests = f"{ran.group(1) if ran else '?'}" + (f" ({failed.group(1)} failing)" if failed else "")
        per_sprint[s["sprint"]] = (totals, len(found))
        lines.append(
            f"| {s['sprint']} | {s['commit']} | {pct(totals['covered_lines'], totals['num_statements'])} "
            f"| {pct(totals['covered_branches'], totals['num_branches'])} | {tests} / {s['browser_cases']} "
            f"| {len(found)} ({kinds['code']} / {kinds['test']} / {kinds['requirement']})"
            f"{f', {draft} draft' if draft else ''} | {by_stage['Unit / integration']} | {by_stage['System (browser)']} "
            f"| {by_stage['CI or review']} | {100 * len(found) / totals['num_statements']:.2f} |")

    # ---- Per module (latest sprint coverage, defects from all sprints) ----
    latest = json.loads((EVIDENCE / f"sprint{SPRINTS[-1]['sprint']}-coverage.json").read_text(encoding="utf8"))
    files = {Path(k).as_posix().split("trivia/")[-1]: v["summary"] for k, v in latest["files"].items()}
    module_bugs = defaultdict(list)
    for b in bugs:
        for path in re.split(r";\s*", b["affected_code"]):
            path = re.sub(r":\d+$", "", path.strip())
            if path.startswith(("src/", "tests/", "tools/")):
                module_bugs[path].append(b)
    lines += ["", f"### Per module (coverage at Sprint {SPRINTS[-1]['sprint']}, defects from all sprints)", "",
              "| Module | Statement coverage | Branch coverage | Defects | Defect IDs | How they were found |",
              "|---|---|---|---|---|---|"]
    rows = []
    for path, found in module_bugs.items():
        short = path.split("src/backend/trivia/")[-1]
        cov = files.get(short)
        stmt = pct(cov["covered_lines"], cov["num_statements"]) if cov else (
            "No unit tests (frontend)" if path.startswith("src/frontend") else "Test code (not measured)")
        branch = pct(cov["covered_branches"], cov["num_branches"]) if cov else "N/A"
        stages = sorted({stage_of(b["found_by_stage"]) for b in found})
        rows.append((cov["covered_lines"] / cov["num_statements"] if cov else -1, path, stmt, branch, found, stages))
    for _, path, stmt, branch, found, stages in sorted(rows, key=lambda r: (r[0] < 0, r[0])):
        lines.append(f"| {path} | {stmt} | {branch} | {len(found)} | {', '.join(b['bug_id'] for b in found)} "
                     f"| {', '.join(stages)} |")
    clean = [(k, v) for k, v in files.items() if v["num_statements"] and not any(k in m for m in module_bugs)]
    lines += ["", "Backend modules with no recorded defect: " + ", ".join(
        f"{k} {100 * v['covered_lines'] / v['num_statements']:.0f}%" for k, v in sorted(clean)) + "."]

    # ---- Detection by stage, all sprints ----
    by_stage = defaultdict(list)
    for b in bugs:
        by_stage[stage_of(b["found_by_stage"])].append(b["bug_id"])
    lines += ["", "### How defects were found (all sprints)", "", "| Found by | Defects | IDs |", "|---|---|---|"]
    for name in STAGES:
        lines.append(f"| {name} | {len(by_stage[name])} of {len(bugs)} | {', '.join(by_stage[name])} |")

    text = REPORT.read_text(encoding="utf8")
    block = BEGIN + "\n" + "\n".join(lines) + "\n" + END
    text = re.sub(re.escape(BEGIN) + r".*?" + re.escape(END), lambda _: block, text, flags=re.S)
    REPORT.write_text(text, encoding="utf8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
