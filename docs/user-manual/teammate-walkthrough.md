# TRIVIA-13 teammate walkthrough record

**Historical record: not run in this file.** The entries below retain the October 2026 draft expectations and are not evidence of a new release walkthrough. Use the [Sprint 4 README verification record](sprint4-readme-validation.md) and [current root manual](../../README.md) for current setup, scoring and features. This record does not override the later Jira status of TRIVIA-13; do not backfill its blank results as passes.

| Field | Teammate entry |
|---|---|
| Name | |
| Walkthrough date/time and timezone | |
| Branch and commit tested | |
| OS / browser and version | |
| Docker Desktop / Compose versions | |
| Starting condition (fresh or existing database) | |
| Manual revision reviewed | 2026-10-24 draft; update if revised |

Use the [manual](README.md) as your instructions. Record what actually happens; blank rows are not passes. Sample quiz IDs/titles may differ, but controls and outcomes should match. Existing database quizzes should be retained.

| Step | Expected result | Actual result | Pass / Fail / Blocked | Correction or Jira bug |
|---|---|---|---|---|
| Start Docker and locate repository | Engine running; Compose lists db/web | | | |
| Follow startup instructions | App loads at localhost:8000; migrations succeed | | | |
| Follow README link to manual | Manual and all screenshots open | | | |
| Create sample quiz and category | Three types, 3 questions, 60 possible points; intro opens | | | |
| Reload saved quiz introduction | Saved title/category/count remain | | | |
| Browse/search/filter | Sample quiz found; filters/reset work | | | |
| Play sample as guest | No account needed; Paris correct, True incorrect, zero correct | | | |
| Read feedback/progress | Correct answer shown after wrong response; progress advances | | | |
| Review final results | 40/60; 2/3 correct; three answer review entries | | | |
| Replay | First question; fresh answer/score state | | | |
| Observe invalid blank builder | Readable required-field messages; correct fields and retry | | | |
| Read terminal/limitations guidance | CLI blocker and unavailable features clearly identified | | | |
| Stop app normally | Containers stop; database volume retained | | | |

## Corrections and disposition

For each issue, record: manual section/step, expected versus observed behavior, exact error, environment, correction needed, and any Jira bug key. A documentation correction may be edited after review; a product defect must be logged without an incidental fix under this task.

Corrections: **Not yet supplied.**

Retest after corrections (date, tester, steps, outcomes): **Pending if corrections are needed.**

Final teammate assessment: **Pending.**
