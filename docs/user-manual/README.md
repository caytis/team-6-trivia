# Team 6 Trivia user manual

Current-behavior text reviewed against repository source on 2026-12-06; original illustrated walkthrough captured for Sprint 2 on 2026-10-24. Yellow numbered highlights identify the controls described in the numbered steps. Screenshots show real pages with sample data from that earlier version, not UI mockups or new production captures. Your quiz titles, IDs and category list may differ; current scoring and account behavior are described in the text. This text review does not claim a new hosted or fresh-install walkthrough.

Use the [root README user manual](../../README.md) for the running environment, complete startup steps and current workflows. This illustrated guide supplements it; older screenshots may omit newer controls. The [Sprint 4 verification record](sprint4-readme-validation.md) tracks the remaining fresh-environment and final-release walkthrough. The [earlier teammate checklist](teammate-walkthrough.md) is retained as historical evidence, not a completed new walkthrough.

## Use the hosted site

Open [Team 6 Trivia](https://t6trivia.northcentralus.cloudapp.azure.com) in your browser. You do not need Docker or a local server. Choose **Browse** or **Create** and continue with section 2. Guests can create and play quizzes; accounts are optional for the signed-in features described at the end of this guide.

Jordan reported that public access, home, creation, play, results and styling worked on [November 14, 2026](../deployment/evidence/2026-11-14.md). A separate [November 30 agent walkthrough](sprint4-readme-validation.md) verified hosted guest search/play/results/replay and a fresh local Docker/MySQL launch; independent teammate sign-off remains pending. Hosting is scheduled through December 13, 2026, 07:00 UTC (midnight in Denver).

For hosted-site problems, retry and report the page/action and error to the team. Operators use the [deployment runbook](../deployment/README.md); visitors do not need to run terminal commands. Do not use the development admin credentials on the public site.

## 1. Start the local application (optional for development)

The development environment is Django/Python with Django REST Framework and MySQL **8.4**, served locally with Docker Compose. The frontend uses HTML/CSS/JavaScript and loads Tailwind from a CDN, so internet access is needed for its styling. Follow these steps only when running your own local copy; the hosted site above is already running.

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

See the [root README](../../README.md) for manual Python/MySQL setup, admin commands and troubleshooting. UI-test setup (`npm ci`, Playwright and `.venv-ui`) is separate from normal application startup; it is not required to use the Docker app.

## 2. Find a quiz

![Home page with Browse, Create and a featured quiz highlighted](images/01-home.png)

1. Choose **Browse** in the top navigation (highlight 1). **Expected:** the quiz list opens at `browse.html`.
2. To create your own instead, choose **Create** (highlight 2). **Expected:** the quiz builder opens; continue with section 3.
3. To play a featured quiz immediately, choose its card (highlight 3). **Expected:** the quiz introduction opens; continue with section 5.

![Browse page with search, category and a quiz card highlighted](images/02-browse.png)

1. Type part of a quiz title or description into **Search quizzes…** (highlight 1). **Expected:** the visible list and result count update. Search ignores capitalization and surrounding spaces.
2. Choose a **Category** and/or **Difficulty**. **Expected:** only public quizzes matching all selected filters remain. Difficulty matches at least one question; cards labeled **Mixed difficulty** list all included levels. The older screenshot predates the difficulty control. Categories include all saved categories; one with no public quizzes returns no matches.
3. Choose a quiz card (highlight 3). **Expected:** its title, category, question count and possible points appear on the introduction page.

Choose **All categories** or **All difficulties** to clear one filter, or **Clear all filters** to reset search and both filters. Use **Next page** and **Previous page** when more than 24 quizzes match. Filtering covers the full catalog and returns to page 1 after a change. If no quizzes exist yet, use **Create**. If filters return no matches, use the reset control. If quizzes cannot load, check your connection/backend and choose **Retry**. See the [catalog specification and API](../catalog.md).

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

Use **Move up**, **Move down** and **Remove** in a question's header to organize the list. Review the correct answer and question order before saving. Choose **Publish Quiz** below the list. **Expected:** the saved quiz introduction opens with 3 questions and 3 points possible for this example. The builder's configured point values are question attributes; saved attempts score 1 for a correct answer and 0 for a wrong or timed-out answer. If the save fails, read the error, correct the form or restore the server connection, and retry.

Before publishing, choose **Public** for Browse visibility, or sign in and choose **Unlisted** for link-only discovery. Unlisted is not account-restricted: anyone with the link can open it. **Publish Quiz** opens the introduction with **Share this quiz** and **Copy link**. Signed-in owners can use **My quizzes** to reopen their quizzes, change visibility and reset an unlisted link (invalidating the old link). Guests can publish publicly but should sign in before creating to retain owner management. A `localhost` link works only on that computer; local and hosted databases are separate. See [publish and share instructions](../../README.md#publish-and-share-quizzes).

## 5. Play a quiz as a guest

![Quiz introduction with title, possible points and Start Quiz highlighted](images/07-quiz-intro.png)

1. Check the title/category (highlight 1) to confirm the selected quiz. **Expected:** the saved details match your choice.
2. Review the question count and possible points (highlight 2). **Expected:** the sample quiz shows **3 questions · 3 points possible**. The screenshots retain earlier point displays; use the scoring values described here.
3. Choose **Start Quiz** (highlight 3). **Expected:** the first question and its answer controls appear. A quiz with no questions cannot be started.

![A quiz question with progress, choices and Submit Answer highlighted](images/08-answer-question.png)

1. Read the question number and progress indicator (highlight 1). **Expected:** progress advances as you move through questions. The progress indicator is independent of the optional whole-quiz countdown. In the builder, **Add a time limit** enables Minutes/Seconds or a preset. Once started, the countdown continues across questions; expiry ends the quiz and unanswered questions count as zero. The older screenshot shows an untimed example.
2. Choose an option (highlight 2), or type an answer for a fill-in-the-blank question. **Expected:** **Submit Answer** becomes enabled after a nonblank answer is supplied.
3. Choose **Submit Answer** (highlight 3). **Expected:** the server checks the answer, the controls lock after success, and feedback appears. For the sample's first question, select `Paris` to earn 1 point.

![Incorrect-answer feedback with correct answer and Next Question highlighted](images/09-feedback.png)

1. Read the feedback (highlight 1). **Expected:** correct answers show awarded points; incorrect answers show the correct answer. Selecting `True` for the false statement earns 0 points.
2. Choose **Next Question** (highlight 2), or **See Results** after the final answer. **Expected:** the next question or the results page appears. Enter `zero` on the final sample question to earn 1 point.

If checking an answer fails, the page asks you to try again and re-enables the controls. Restore the backend connection before retrying. Answers and attempt progress are stored by the server and tied to your browser session. Keep the same session while playing; guest attempts are not added to account history. Only completed attempts started while signed in appear in **History**.

## 6. Review results and play again

![Results with final score, Play Again and answer review highlighted](images/11-results.png)

1. Read the score and summary (highlight 1). **Expected:** the sample choices above produce **2 / 3**, with **2 of 3** answers correct. The score follows the saved server result: correct answers earn 1, and wrong or unanswered/timed-out questions earn 0. Scores cannot be negative. The maximum is 1 point per question, regardless of configured question-point attributes. Earlier screenshot totals may differ from this current rule.
2. Choose **Play Again** (highlight 2) to restart, or **Browse More Quizzes** to return to discovery. **Expected:** replay starts at question 1 with a fresh score/review; browsing opens the quiz list.
3. Review each recorded answer (highlight 3). **Expected:** you see your answer and the correct answer for missed questions. Completed results can include the average over completed attempts for the quiz. Signed-in users can also reopen completed attempts from **History**; see the history section below.

## 7. Understand validation and unavailable workflows

![Builder validation errors and Publish Quiz retry control highlighted](images/10-validation.png)

1. Read **Please fix the following** (highlight 1). **Expected:** missing or invalid values are listed, such as title, category, question text or correct-answer selection.
2. Correct the listed fields and choose **Publish Quiz** again (highlight 2). **Expected:** a valid form saves and opens the quiz introduction. A backend validation/network error also appears here; retain your entries while correcting/retrying.

| Situation | What to do / current limitation |
|---|---|
| No quiz selected / quiz not found | Use **Browse Quizzes** on the error page and choose an existing quiz |
| Unstyled interface | Check internet access to the current Tailwind CDN dependency, then reload |
| Cannot load/save/check | Hosted site: retry and report the error to the team. Local copy: confirm the Django container is running and inspect its logs |
| Admin management needed | Open `/admin/`; the current Compose development setup configures `admin` / `admin`. This is local development access, separate from guest play |
| Terminal game | Local development: `docker compose exec web python manage.py play_quiz`. The former import/schema blocker has been repaired; no new manual CLI walkthrough is claimed here |
| Accounts, saved history and profile | See the current sections below; screenshots for these newer pages are still pending |
| Leaderboards, replay, filters and passwords | Available now: see Browse above and the current account, leaderboard/replay and password sections below |
| Multiplayer and profile statistics | Multiplayer rooms, friends and ghost-score play are unavailable in the current browser UI. Profile statistics are not displayed in the current source; use History for individual results |

Keep terminal startup/admin instructions in the project README. Do not enter an unreported workaround as a successful step: record failures/corrections in the teammate checklist. Confirmed product bugs should be logged in Jira without fixing them as part of the manual work.

## 8. Screenshot provenance and review status

Images were captured from the actual frontend and Django API using sample quiz data in a fresh disposable SQLite environment on port **8765**. The normal Compose environment above uses MySQL on port **8000**. Screenshots demonstrate the UI flow; they do not prove Docker/MySQL startup succeeded. Yellow control highlights are documentation annotations only, not application features.

[Capture evidence](capture-evidence.json) records time, browser version, viewport, filenames and observed flows. To regenerate screenshots without overwriting the main QA report, use the [UI test environment setup](../sprint2/ui-testing.md), then run:

```powershell
$env:UI_TEST_PYTHON = (Resolve-Path .venv-ui/Scripts/python.exe).Path
npx playwright test --config tools/manual/playwright.config.js
```

Agent verification and automated regression are separate from independent customer validation. Use the [Sprint 4 verification record](sprint4-readme-validation.md) for the current release; the earlier checklist retains its historical status.

## Hosting evidence (November 2026)

The public site is [https://t6trivia.northcentralus.cloudapp.azure.com](https://t6trivia.northcentralus.cloudapp.azure.com). The [November 14 walkthrough record](../deployment/evidence/2026-11-14.md) documents Jordan's successful public guest-flow checks. The [Azure/CI/CD runbook](../deployment/README.md) describes release and recovery operations. Local development credentials are separate from hosted credentials. Existing screenshots retain their original capture provenance; this update does not claim new production screenshots or verification of every optional account feature.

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

## Accounts

Select **Create account** in the top bar, enter a username (3–30 characters), email, and a password twice, and you are signed in. To return, choose **Sign in** and enter your username or email and password. Your name appears in the top bar and stays after a refresh; **Log out** ends the session. Guests can still browse and play without an account. See the [account guide](../accounts.md) for rules and limits. Screenshots of the account pages have not been added to this illustrated guide.

## History and profile

When signed in, the top bar also shows **My quizzes**, **History** and **Profile**. **History** lists your finished quizzes, newest first, with points and percent; select one to see each question, your answer, the correct answer and the points. Quizzes you leave unfinished are not listed, and a quiz that was later edited or deleted still shows its saved result. **Profile** shows your username and email (read-only) and lets you change your display name (2–40 characters), which appears in navigation and publicly on leaderboards. Choose **Save** and check for the confirmation. The current Profile page does not show quiz statistics; use History to review individual results. If profile loading fails, choose **Try again**. Password changes use the separate form below. See the [history/profile guide](../history-and-profile.md) for the data contract; its statistics section describes work not present in this source revision. Screenshots of these pages have not been added to this illustrated guide.

## Leaderboard and Play again

**Leaderboard.** On any quiz page, choose **View leaderboard** (also on the results screen). The table lists each signed-in player once with their rank, display name and best score out of the points possible for that quiz version. Adding or removing questions starts a separate board; renaming the quiz does not. Players with the same score share a rank. Only quizzes finished while signed in count; a lower later score never replaces your best. If you are signed in, your row is marked "(you)". Your display name (or your username if you have not set one) is public here; your email and answers are never shown. Use **Previous** and **Next** for more than 20 players and **Play this quiz** to go back and play. A quiz nobody has finished shows an empty message, and an unavailable quiz or a failed load shows a message with **Try again** where it helps.

**Play again.** In **History**, choose **Play again** next to a finished quiz, or on its saved summary. The quiz page opens with a note about your last score, and tells you if the quiz changed since. Press **Start Quiz** to begin a fresh attempt. Your saved result stays exactly as it was; the finished retake is added as its own History entry. If the quiz was deleted, is no longer accessible or has no questions, the entry explains why replay is unavailable. See the [leaderboard/replay guide](../leaderboard-and-play-again.md). Screenshots of these screens have not been added to this illustrated guide.

## Change or recover your password

1. To change a password you know, sign in and open **Profile**. Enter your current password, a different new password, and the same new password again. Select **Change password** and wait for **Password changed.** The current browser stays signed in; other sessions must sign in again.
2. If you forgot your password on the hosted site, open **Sign in**, select **Forgot password?**, enter your saved account email and select **Send reset link**. Check your inbox and spam folder. The same confirmation appears for any valid email format, so it does not prove that mail was delivered. Repeated requests are limited.
3. Open the email's link within one hour, enter and confirm a different new password, and select **Reset password**. Use **Sign in** to return with the new password. Existing sessions must sign in again; a used link cannot be reused. Request a new link if yours is invalid or expired.
4. Choose 8–128 characters and avoid common passwords, all digits, and passwords similar to your username or email. After an error, re-enter password fields. If the service cannot check the link due to a connection problem, reopen it from your email and retry.

The default **local** setup writes reset messages into private `src/backend/.reset-mail/*.log` files instead of sending inbox email. Open the newest file in a text editor and use its link at `http://localhost:8000`. See the [root manual's local recovery instructions](../../README.md#change-or-recover-your-password) for Docker commands and address settings. Do not publish these messages or reset links.

See the [profile guide](../history-and-profile.md) and [hosted delivery setup](../deployment/README.md#password-recovery-email).

## Staff QA dashboard

Authorized staff can sign in at `/admin/` and open **QA dashboard** (`/admin/trivia/qaimport/`). It shows imported test results, pass rate and defect counts; these are snapshots, not live GitHub/Jira data. Opening the page does not run tests. Staff with import permission can choose **Refresh**, upload `qa-report.json` and `bugs.csv`, then choose **Import snapshot**. Ordinary player accounts do not have dashboard access. Follow the [dashboard guide](../sprint4/qa-dashboard.md) for report downloads, permissions and stale/error indicators.
