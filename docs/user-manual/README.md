# Team 6 Trivia user manual

Sprint 2 draft, 2026-10-24. This guide covers the implemented local guest interface. Yellow numbered highlights in screenshots identify the controls described in the numbered steps. Screenshots show real pages with sample data, not UI mockups. Your quiz titles, IDs and category list may differ.

**Teammate walkthrough is pending.** Follow the guide and complete [the validation checklist](teammate-walkthrough.md) before closing [TRIVIA-13](https://uvu-team-6-trivia.atlassian.net/browse/TRIVIA-13).

## 1. Start the local application

The normal development environment is Django/Python with Django REST Framework and MySQL **8.4**, served locally with Docker Compose. The frontend uses HTML/CSS/JavaScript and loads Tailwind from a CDN, so internet access is needed for its styling. There is no hosted deployment or account requirement for the guest workflows below.

1. Install Docker Desktop with Docker Compose and start Docker Desktop. **Expected:** Docker reports that its engine is running.
2. Open a terminal in your local `team-6-trivia` repository, the folder containing `docker-compose.yml`. **Expected:** `docker compose config --services` lists `db` and `web`.
3. Run:

   ```sh
   docker compose up --build
   ```

   **Expected:** Compose builds the backend, starts MySQL, applies migrations, attempts to create the configured development admin, and starts Django. Wait for the application-startup logs; migrations/building can take time.
4. Open [http://localhost:8000/](http://localhost:8000/). **Expected:** the Team 6 Trivia home page appears. Keep the terminal/containers running while using the app.
5. If needed, inspect startup output with `docker compose logs web` or `docker compose logs db`. A working web page is the readiness check; merely starting a container is not proof that startup succeeded.

To stop the application, press Ctrl+C in the foreground Compose terminal, then run `docker compose down` if containers remain. Normal stopping preserves the named MySQL data volume. Do not remove that volume as part of this walkthrough.

See the [project README](../README.md) for manual Python/MySQL setup, admin commands and troubleshooting. UI-test setup (`npm ci`, Playwright and `.venv-ui`) is separate from normal application startup; it is not required to use the Docker app.

## 2. Find a quiz

![Home page with Browse, Create and a featured quiz highlighted](images/01-home.png)

1. Choose **Browse** in the top navigation (highlight 1). **Expected:** the quiz list opens at `browse.html`.
2. To create your own instead, choose **Create** (highlight 2). **Expected:** the quiz builder opens; continue with section 3.
3. To play a featured quiz immediately, choose its card (highlight 3). **Expected:** the quiz introduction opens; continue with section 5.

![Browse page with search, category and a quiz card highlighted](images/02-browse.png)

1. Type part of a quiz title or description into **Search quizzes…** (highlight 1). **Expected:** the visible list and result count update. Search ignores capitalization and surrounding spaces.
2. Choose a category (highlight 2). **Expected:** only quizzes matching both the search and category remain. Clear search and select **All categories** to reset the filters. Only categories with quizzes are listed here.
3. Choose a quiz card (highlight 3). **Expected:** its title, category, question count and possible points appear on the introduction page.

If no quizzes exist yet, use **Create**. If filters return no matches, clear or change them. If the page says it cannot load quizzes, verify that the backend is still running and reload.

## 3. Enter quiz details

![Quiz builder details with title and category controls highlighted](images/03-quiz-details.png)

1. Enter **Title** (highlight 1), for example `World & Science Practice`. Optionally enter a description. **Expected:** the form retains your text; the title is required and limited to 255 characters.
2. Choose an existing **Category**, or choose **+ New category** (highlight 2). **Expected:** selecting the new-category option reveals additional fields.
3. Enter **New category name**, for example `General Knowledge` (highlight 3). The category description is optional. **Expected:** the quiz can be saved under this new category when you publish it.

No account or admin login is required for this builder. Leaving required details empty produces the validation message shown in section 7.

## 4. Add questions

The builder starts with one Multiple Choice question. Buttons below the question list add **Multiple Choice Question**, **True / False Question**, or **Fill in the Blank**. Scroll down to reach them as the form grows.

### Multiple choice

![Multiple-choice question with question text, correct-answer radio and points highlighted](images/04-multiple-choice.png)

1. Enter the question (highlight 1), such as `What is the capital of France?`. **Expected:** the question text appears in that question's editor.
2. Fill at least two options, such as `Paris` and `Rome`, and select the radio circle next to the correct one (highlight 2). **Expected:** exactly one option is marked correct. Blank unused options are omitted on save. **Add option** and remove controls support 2–6 option rows.
3. Set positive whole-number **Points** (highlight 3), such as `10`, and choose a difficulty. **Expected:** the question summary reflects the points. An optional Image URL may be added; the sample walkthrough leaves it blank.

### True / False

![True-false question with statement, False choice and points highlighted](images/05-true-false.png)

1. Choose **+ True / False Question**, then enter a statement (highlight 1), such as `The Earth is flat.` **Expected:** a new numbered question appears.
2. Select its correct answer, **False** for this example (highlight 2). **Expected:** the selected True/False circle is marked.
3. Set **Points** to `20` (highlight 3). **Expected:** the form summary includes this question's points.

### Fill in the blank

![Fill-in-the-blank question with sentence, accepted answer and points highlighted](images/06-fill-blank.png)

1. Choose **+ Fill in the Blank** and enter `Water freezes at ___ degrees Celsius.` (highlight 1). Use exactly one blank marker consisting of at least three underscores. **Expected:** the sentence has one answer location.
2. Enter `0` as an accepted answer (highlight 2). Choose **+ Add another accepted answer** and enter `zero`. **Expected:** either answer can be graded correct; capitalization and extra spaces are ignored. At least one nonblank answer is required; the UI supports up to five answer rows.
3. Set **Points** to `30` (highlight 3). **Expected:** the three-question example totals **60 points**.

Use **Move up**, **Move down** and **Remove** in a question's header to organize the list. Review the correct answer and question order before saving. Choose **Publish Quiz** below the list. **Expected:** the saved quiz introduction opens with 3 questions and 3 points possible for this example. The builder's configured point values are question attributes; saved attempts score +1 for a correct answer and -1 for a wrong answer. If the save fails, read the error, correct the form or restore the server connection, and retry.

The current **Publish Quiz** button creates a playable quiz in the local application. It does not offer separate private/public visibility settings. A local `localhost` link works on that computer; sending it to a friend does not make the app publicly hosted.

## 5. Play a quiz as a guest

![Quiz introduction with title, possible points and Start Quiz highlighted](images/07-quiz-intro.png)

1. Check the title/category (highlight 1) to confirm the selected quiz. **Expected:** the saved details match your choice.
2. Review the question count and possible points (highlight 2). **Expected:** the sample quiz shows **3 questions · 3 points possible**. The screenshots retain earlier point displays; use the scoring values described here.
3. Choose **Start Quiz** (highlight 3). **Expected:** the first question and its answer controls appear. A quiz with no questions cannot be started.

![A quiz question with progress, choices and Submit Answer highlighted](images/08-answer-question.png)

1. Read the question number and progress indicator (highlight 1). **Expected:** progress advances as you move through questions. This indicator is not a countdown timer.
2. Choose an option (highlight 2), or type an answer for a fill-in-the-blank question. **Expected:** **Submit Answer** becomes enabled after a nonblank answer is supplied.
3. Choose **Submit Answer** (highlight 3). **Expected:** the server checks the answer, the controls lock after success, and feedback appears. For the sample's first question, select `Paris` to earn 1 point.

![Incorrect-answer feedback with correct answer and Next Question highlighted](images/09-feedback.png)

1. Read the feedback (highlight 1). **Expected:** correct answers show awarded points; incorrect answers show the correct answer. Selecting `True` for the false statement deducts 1 point.
2. Choose **Next Question** (highlight 2), or **See Results** after the final answer. **Expected:** the next question or the results page appears. Enter `zero` on the final sample question to earn 1 point.

If checking an answer fails, the page asks you to try again and re-enables the controls. Restore the backend connection before retrying. The current browser run is not a saved game-history feature; refreshing or leaving gameplay can lose the run.

## 6. Review results and play again

![Results with final score, Play Again and answer review highlighted](images/11-results.png)

1. Read the score and summary (highlight 1). **Expected:** the sample choices above produce **1 / 3**, with **2 of 3** answers correct. The score follows the saved server result: correct answers add 1, wrong answers subtract 1, and unanswered/timed-out questions receive 0. Negative totals are possible. The maximum is 1 point per question, regardless of configured question point attributes. The review shows each answer's signed award.
2. Choose **Play Again** (highlight 2) to restart, or **Browse More Quizzes** to return to discovery. **Expected:** replay starts at question 1 with a fresh score/review; browsing opens the quiz list.
3. Review each recorded answer (highlight 3). **Expected:** you see your answer and the correct answer for missed questions. This is a summary of the current browser run, not a saved account history or comparison against average scores.

## 7. Understand validation and unavailable workflows

![Builder validation errors and Publish Quiz retry control highlighted](images/10-validation.png)

1. Read **Please fix the following** (highlight 1). **Expected:** missing or invalid values are listed, such as title, category, question text or correct-answer selection.
2. Correct the listed fields and choose **Publish Quiz** again (highlight 2). **Expected:** a valid form saves and opens the quiz introduction. A backend validation/network error also appears here; retain your entries while correcting/retrying.

| Situation | What to do / current limitation |
|---|---|
| No quiz selected / quiz not found | Use **Browse Quizzes** on the error page and choose an existing quiz |
| Unstyled interface | Check internet access to the current Tailwind CDN dependency, then reload |
| Cannot load/save/check | Confirm the Django container is running and inspect its logs |
| Admin management needed | Open `/admin/`; the current Compose development setup configures `admin` / `admin`. This is local development access, separate from guest play |
| Legacy terminal game | `docker compose exec web python manage.py play_quiz` is the historical command, but it currently fails on the removed `UserAnswer` import (BUG-S2-001 / TRIVIA-28). Use browser gameplay; no successful CLI walkthrough is claimed |
| Accounts, saved history, averages, multiplayer, countdown timer | Not covered as completed workflows by this guide |

Keep terminal startup/admin instructions in the project README. Do not enter an unreported workaround as a successful step: record failures/corrections in the teammate checklist. Confirmed product bugs should be logged in Jira without fixing them as part of the manual work.

## 8. Screenshot provenance and review status

Images were captured from the actual frontend and Django API using sample quiz data in a fresh disposable SQLite environment on port **8765**. The normal Compose environment above uses MySQL on port **8000**. Screenshots demonstrate the UI flow; they do not prove Docker/MySQL startup succeeded. Yellow control highlights are documentation annotations only, not application features.

[Capture evidence](capture-evidence.json) records time, browser version, viewport, filenames and observed flows. To regenerate screenshots without overwriting the main QA report, use the [UI test environment setup](../sprint2/ui-testing.md), then run:

```powershell
$env:UI_TEST_PYTHON = (Resolve-Path .venv-ui/Scripts/python.exe).Path
npx playwright test --config tools/manual/playwright.config.js
```

Agent verification of screenshots/links is separate from the required teammate walkthrough. See [validation checklist](teammate-walkthrough.md) for the pending independent check.

## Hosting setup status (2026-11-07)

The [Azure/CI/CD runbook](../deployment/README.md) describes proposed public hosting and team release operations. No verified public URL is available yet; use this manual's local instructions until public verification is recorded. The development admin credentials shown above are not production credentials and must not be used on a hosted site.

### Admin question creation

Use the quiz builder for complete question creation. In Django admin, create
questions through the Multiple choice, True/false or Fill-in-the-blank sections;
each form assigns its matching question type. The generic Questions list and
quiz question inline support inspection, not creation or editing of parent-only
questions. Existing deletion permissions still apply. For multiple-choice
questions, add options through Choices and select the correct option on the
question; legacy correct-choice flags are also supported by gameplay grading.
The terminal game rejects unsupported parent-only question rows before recording
an attempt; recreate those questions through the builder or concrete subtype admin.

## Accounts (new)

Select **Create account** in the top bar, enter a username, email, and a password twice, and you are signed in. Your name appears in the top bar and stays after a refresh; **Log out** ends the session. Guests can still browse and play without an account. See `docs/accounts.md` for rules and limits. (Screenshots of the two new pages are still to be added.)

## Saved account results and quiz rankings — 2026-11-14

These steps supersede earlier statements that history, countdowns or averages are only planned. Existing screenshots and walkthrough results remain historical evidence.

1. Register or sign in, open a quiz and choose **Start Quiz**. The address now includes an attempt identifier. Keep that address to resume or review. Reload resumes recorded progress. Timed quizzes have one whole-quiz deadline; reloading does not grant extra time.
2. Submit each answer and read feedback, then choose **Next Question** or **See Results**. Correct answers earn that question's points; wrong answers earn zero. On timeout, unanswered questions earn zero and are shown in review.
3. Wait for **Result saved** before relying on history. If saving cannot be confirmed, choose **Retry saving result**. The retry uses the original attempt, including when the first request saved but its response was lost. Do not choose Play Again to retry a save.
4. Open **My history** in signed-in navigation. Choose a completed row to reopen its score/ordered review, or an incomplete row to resume. Use Next/Previous for more than 20 attempts. A signed-out visitor is told to sign in; an empty account has an honest empty message. Guest history belongs to the browser session and is not transferred into a later account.
5. Choose **Quiz leaderboard** from the quiz. It shows your account username publicly, rank and best earned/possible score for this quiz content version. Equal scores share rank (1,1,3); lower repeat scores do not replace your best. Your row says “(you)”. Next/Previous pages contain 20 players each. No-score/empty/error states explain what happened. Quiz edits create a distinct content version; scores from unrelated versions/quizzes are not combined.

![Saved result review after re-login, Chromium, 2026-11-14](images/saved-review-2026-11-14.png)

The saved review above is reopened through My history after logout/login, showing all three supported question types and the server's point total.

![Per-quiz leaderboard with viewer marked, Chromium, 2026-11-14](images/quiz-ranking-2026-11-14.png)

The leaderboard above uses synthetic browser-test data. These screenshots illustrate tested engine behavior, not branded-browser or real-device certification. For a database restart demonstration, exact current results and known limitations see [verification](../sprint3/saved-results-verification.md).
