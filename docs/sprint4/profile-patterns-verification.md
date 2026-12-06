# Profile statistics and design patterns — review and demonstration

Date: 2026-12-06. Scope: the two Sprint 4 tickets supplied for review; no unrelated behavior changes. Source is the supplied repository archive, not a live Git branch. No PR or Jira issue was created because no authorized Jira/project write target or target Git branch was supplied.

## Verification

See [dated command output](evidence/profile-patterns-2026-12-06.txt). Django/DRF are absent and package installation failed because DNS/network access to the package registries was unavailable. The configured Playwright command was attempted for Chromium, Firefox and WebKit, but the Node test runner could not start. MySQL verification also could not start. **All runtime cases below are blocked/not run, not failed assertions and not passes.** Existing earlier sprint evidence is unchanged.

From the repository root, in the documented development environment, install the pinned dependencies and browsers (`python -m pip install -r tools/ui_tests/requirements.txt`, `npm ci`, `npx playwright install chromium firefox webkit`). Use the normal MySQL environment and migrate with `docker compose exec web python manage.py migrate` after rebuilding/restarting the updated app if needed. For backend verification use:

```sh
python src/backend/manage.py test trivia.test_design_patterns trivia.test_profile_statistics trivia.test_history trivia.test_profile trivia.test_quiz_attempts trivia.test_anonymous_attempt_state trivia.test_gameplay_contracts trivia.test_sprint2
python src/backend/manage.py test
npm run test:ui -- tests/ui/history-profile.spec.js --project=chromium --project=firefox --project=webkit
```

For MySQL 8.4, configure the existing CI MySQL settings/credentials and run `python src/backend/manage.py test --settings=backend.ci_mysql_settings trivia.test_design_patterns trivia.test_profile_statistics`. Use the existing Playwright JSON reporter (`test-results/ui-results.json`) and store the dated raw output plus per-browser results in `docs/sprint4/evidence/`. Update the register with actual outcomes, versions, date and commit. Run the full configured UI suite if preparing the cumulative submission.

## Reproducible demonstration

1. Sign in; open Profile. Expect 0 completed attempts, unavailable average/best, and a Browse quizzes link.
2. Publish a quiz with MC, TF and blank questions and category A. Show `QuizBuilderSerializer.create`, `QuizPublicationService.publish` and `QuestionFactory.create`; identify the three concrete question products and atomic publication boundary.
3. Play it with all answers wrong (0/3). Show `submit_response`, `grade`, `strategy_for`, and each concrete strategy's `evaluate`. Complete it; reload Profile and expect 1 attempt, 0%.
4. Publish a one-question category B quiz and complete it correctly twice. Reload Profile: 3 attempts, 67% average, category B 100% (2 attempts). Start a retake but do not finish; totals stay the same.
5. Change the quiz's category or delete it using the existing supported admin workflow. Reload Profile: saved category and attempt totals remain. Sign out and sign in with a separate account: no first-account results. For the failure demo use the focused Playwright route interception rather than altering production services.
6. Run the focused automated cases and show Section 5.6, the class/interaction diagrams, the test register and actual dated evidence. Submit the changed files as a branch/PR with the two ticket links; no historical proposal is counted.

## Defect disposition

No new unrelated product defect was confirmed in the attempted runtime checks (they never started). Missing packages and unavailable network are environment blockers, not product bugs. If the local runs reveal defects, document actual reproduction and expected/actual output in the team's defect log and create separate Jira bugs per the team rule. Do not silently fix unrelated issues in this PR.
