# Sprint 2 equivalence-partition testing

**Story:** Equivalence partitioning for applicable inputs (Sprint 2)  
**Owner:** Unassigned until team planning  
**Scope:** Guest quiz selection and response submission. The test expectations below follow the current API/service contract and the documented scoring rule; no new product behavior is specified here.

## Equivalence classes and representative values

| Input | Valid class and representative | Invalid class and representative | Expected behavior / basis |
|---|---|---|---|
| Quiz selection | Existing quiz with questions; `quiz=<existing id>` | Unknown positive ID; `999999` | Valid starts a guest attempt (201); unknown ID is rejected (400) by the quiz relation field. |
| Quiz selection | Existing playable quiz | Malformed ID; `not-an-id` | Reject malformed identifier (400) before creating an attempt; current serializer/API contract. |
| Quiz selection | Existing quiz with one or more questions | Existing quiz with no questions | Start valid attempt (201); empty quiz is rejected (400) by the attempt creation service. |
| Multiple-choice answer | Correct option for the current question; option ID for “Mars” | Nonexistent option ID; `999999` | Correct option is accepted and scores +1; invalid option is rejected (400), no response stored. |
| Multiple-choice answer | Incorrect option belonging to the current question; option ID for “Moon” | Existing option belonging to another question | A valid wrong option is accepted and scores −1; foreign option is rejected (400). |
| True/false answer | `true` (including case variation) or `false` | Unsupported literal; `yes` | Boolean literals are accepted and graded against the stored answer; unsupported literal is rejected (400). |
| Free response | Nonempty accepted answer with case/whitespace variation; `  BLUE   ` for `blue` | Empty/whitespace-only answer; `   ` | Accepted text is normalized and graded; blank input is rejected (400). |
| Free response | Nonempty but unaccepted text; `purple` | N/A: a nonempty answer is syntactically valid even when incorrect | Persist as an incorrect response and apply the documented −1 score, rather than treating wrong content as malformed input. |

## Test register and execution

The workbook `../sprint-2-test-case-register.xlsx` has an **Equivalence partitions** sheet. Each case records an ID, input class, expected result, actual result, test type, stage, execution method, and source. Test code: `src/backend/trivia/test_equivalence_partitions.py`.

Execution command:

```sh
python src/backend/manage.py test trivia.test_equivalence_partitions --verbosity=2
```

**Current outcome: Blocked.** The local environment does not have Django or Django REST Framework installed. Installing dependencies was attempted, but package index access failed because DNS/network access is unavailable. No test body ran; actual results are recorded as blocked, not passed. The exact command and import error are preserved in [`evidence/equivalence-partition-results.txt`](evidence/equivalence-partition-results.txt). This is an environment blocker, not a newly observed product defect. Retest after dependencies are available and update the workbook with the actual date and output.

The equivalence classes are grounded in `QuizAttemptSerializer`, `QuizAttemptViewSet.create`, `QuizResponseViewSet.create`, `attempt_service.grade`, and the guest-attempt acceptance criteria. Existing BVA cases remain separate; these cases cover classes of values rather than only values adjacent to numeric limits.
