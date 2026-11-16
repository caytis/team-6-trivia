# Sprint 3 correction: New Test Cases strategy rationale

**Status:** Documentation draft, not a retest. **Dependency:** TRIVIA-56 (agreed schema); feedback correction 10/12. Historical dates, inputs, expected/actual results and statuses live in `docs/sprint-2-test-case-register.xlsx` and must not be overwritten.

The Sprint 2 submitted New Test Cases table already has a heading-level state-transition strategy, but it does not explain *why each case* uses that technique. The corrected case-level rationale is in the workbook tab **Strategy audit S2**; its unique case IDs and existing source references are drawn from the original historical register. The audit includes boundary, regression, equivalence and UI cases so relevant New Test Cases cannot be left unclassified just because they were filed on a different worksheet.

**Standard schema:** case ID; behavior/SRS; inputs; expected; actual; execution date; status; stage; method/browser; technique; specific technique rationale/partitions/transitions; source/evidence. Every technique selection must reference actual inputs; use *requirement-based scenario* where no formal partition, boundary or state coverage can be defended. Multiple browser executions share an ID but retain separate results and dates.

**Examples of defensible derivation:**

- MC option count 2–6: boundary values 2 and 6, with 1/7 as invalid adjacent values *only if actually exercised*.
- Accepted-text answer count 1–5: boundary values 1 and 5, with UI add/remove control behavior checked at these endpoints.
- Blank required title/category/question: invalid equivalence class (missing required data), contrasted with a separately executed valid case.
- Publish error and retry: `Editing → Publishing → SaveError → Editing → Publishing → Redirected` is a selected transition trace; do not claim complete state coverage.
- Browser result/replay: selected states `Intro → AwaitingAnswer → Checking → Feedback → Results → Intro` (exact observed transitions vary by test).
- A smoke test merely covering a common user path is **requirement-based**, not automatically formal state-transition or equivalence testing.

**Evidence rule:** Original classifications, dates, browser failures, counts, blocked executions and pass/fail outcomes remain unchanged in historical worksheets. The new audit is a derived annotation and is not a new test execution. The cumulative New Test Cases section must inline the case-specific strategy and technique rationale instead of asking the reader to navigate to another file.

**Before closing:** resolve TRIVIA-56 schema, review each audit row against source test body, add missing evidence links, copy corrected strategy rows into cumulative submission table, link commit and submission page, and preserve original graded copy. No testing was executed by this correction draft.
