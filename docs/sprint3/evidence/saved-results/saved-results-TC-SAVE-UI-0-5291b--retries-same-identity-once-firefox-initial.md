# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: saved-results.spec.js >> TC-SAVE-UI-002 lost finalization response retries same identity once
- Location: tests/ui/saved-results.spec.js:51:1

# Error details

```
Error: expect(received).toBe(expected) // Object.is equality

Expected: null
Received: "1"
```

# Page snapshot

```yaml
- generic [active] [ref=f2e1]:
  - navigation "Main" [ref=f2e2]:
    - generic [ref=f2e3]:
      - link "Team 6 Trivia" [ref=f2e4] [cursor=pointer]:
        - /url: index.html
      - generic [ref=f2e5]:
        - link "Home" [ref=f2e6] [cursor=pointer]:
          - /url: index.html
        - link "Browse" [ref=f2e7] [cursor=pointer]:
          - /url: browse.html
        - link "Create" [ref=f2e8] [cursor=pointer]:
          - /url: create.html
        - generic [ref=f2e9]:
          - link "My quizzes" [ref=f2e10] [cursor=pointer]:
            - /url: my-quizzes.html
          - link "My history" [ref=f2e11] [cursor=pointer]:
            - /url: /history.html
          - generic [ref=f2e12]: Signed in as savedmwg5lorm
          - button "Log out" [ref=f2e13] [cursor=pointer]
  - link "Quiz leaderboard" [ref=f2e14] [cursor=pointer]:
    - /url: /leaderboard.html?id=1
  - main [ref=f2e15]:
    - link "← Back to Browse" [ref=f2e16] [cursor=pointer]:
      - /url: browse.html
    - generic [ref=f2e17]:
      - generic [ref=f2e18]:
        - paragraph [ref=f2e19]: Quiz Complete
        - paragraph [ref=f2e20]: Perfect score! 🏆
        - paragraph [ref=f2e21]: Your score
        - paragraph [ref=f2e22]: 60 / 60
        - paragraph [ref=f2e23]: You answered 3 of 3 correctly (100%).
        - status [ref=f2e24]: Result saved. You can reopen this result from this page.
        - status [ref=f2e25]:
          - paragraph [ref=f2e26]: "Average score: 60.0 (you're the first to finish this quiz)"
          - paragraph [ref=f2e27]: Your score sets the average for now.
        - generic [ref=f2e28]:
          - button "Play Again" [ref=f2e29] [cursor=pointer]
          - link "Browse More Quizzes" [ref=f2e30] [cursor=pointer]:
            - /url: browse.html
      - generic [ref=f2e31]:
        - generic [ref=f2e32]:
          - heading "Review Your Answers" [level=2] [ref=f2e33]
          - generic [ref=f2e34]: 3 right · 0 wrong
        - list [ref=f2e35]:
          - listitem [ref=f2e36]:
            - generic [ref=f2e37]:
              - paragraph [ref=f2e38]: 1.Capital of France?
              - generic [ref=f2e39]: ✓ +10 pts
            - generic [ref=f2e40]:
              - term [ref=f2e41]: Your answer
              - definition [ref=f2e42]: Paris
          - listitem [ref=f2e43]:
            - generic [ref=f2e44]:
              - paragraph [ref=f2e45]: 2.The Earth is flat.
              - generic [ref=f2e46]: ✓ +20 pts
            - generic [ref=f2e47]:
              - term [ref=f2e48]: Your answer
              - definition [ref=f2e49]: "false"
          - listitem [ref=f2e50]:
            - generic [ref=f2e51]:
              - paragraph [ref=f2e52]: 3.Water freezes at degrees Celsius.
              - generic [ref=f2e54]: ✓ +30 pts
            - generic [ref=f2e55]:
              - term [ref=f2e56]: Your answer
              - definition [ref=f2e57]: zero
  - contentinfo [ref=f2e58]: Team 6 Trivia
```

# Test source

```ts
  1  | const { test, expect, startMixed } = require('./fixtures');
  2  | 
  3  | async function signUp(page) {
  4  |   const name = `saved${Date.now().toString(36)}`;
  5  |   await page.goto('/register.html');
  6  |   await page.getByLabel('Username', { exact: true }).fill(name);
  7  |   await page.getByLabel('Email', { exact: true }).fill(`${name}@example.com`);
  8  |   await page.getByLabel('Password', { exact: true }).fill('Sturdy-pass-92');
  9  |   await page.getByLabel('Confirm password', { exact: true }).fill('Sturdy-pass-92');
  10 |   await page.getByRole('button', { name: 'Create account', exact: true }).click();
  11 |   await expect(page.locator('#nav-username')).toBeVisible();
  12 |   return name;
  13 | }
  14 | async function finishMixed(page) {
  15 |   for (const answer of ['Paris', 'False']) {
  16 |     await page.getByRole('radio', { name: answer, exact: true }).check();
  17 |     await page.locator('#submit-btn').click();
  18 |     await page.locator('#next-btn').click();
  19 |   }
  20 |   await page.getByRole('textbox', { name: 'Your answer', exact: true }).fill('ZERO');
  21 |   await page.locator('#submit-btn').click();
  22 |   await page.locator('#next-btn').click();
  23 | }
  24 | 
  25 | test('TC-SAVE-UI-001 browser result survives reload and logout/login; leaderboard identifies viewer', async ({ page, catalog }, testInfo) => {
  26 |   const name = await signUp(page);
  27 |   await startMixed(page, catalog);
  28 |   await finishMixed(page);
  29 |   await expect(page.getByText('Result saved.', { exact: false })).toBeVisible();
  30 |   await expect(page.locator('#results-score')).toHaveText('60 / 60');
  31 |   const url = page.url();
  32 |   await page.reload();
  33 |   await expect(page.locator('#results-score')).toHaveText('60 / 60');
  34 |   await expect(page.getByText('Saved result loaded.')).toBeVisible();
  35 |   await page.getByRole('button', { name: 'Log out', exact: true }).click();
  36 |   await page.goto(url);
  37 |   await expect(page.locator('#error-view')).toBeVisible();
  38 |   await page.goto('/login.html');
  39 |   await page.getByLabel('Username or email', { exact: true }).fill(name);
  40 |   await page.getByLabel('Password', { exact: true }).fill('Sturdy-pass-92');
  41 |   await page.getByRole('button', { name: 'Sign in', exact: true }).click();
  42 |   await expect(page.locator('#nav-username')).toBeVisible();
  43 |   await page.getByRole('link', { name: 'My history', exact: true }).click();
  44 |   await page.getByRole('link', { name: /Completed: 60 \/ 60/ }).click();
  45 |   await expect(page.locator('#results-review li')).toHaveCount(3);
  46 |   if (testInfo.project.name === 'chromium') await page.screenshot({ path: 'docs/user-manual/images/saved-review-2026-11-14.png', fullPage: true });
  47 |   await page.getByRole('link', { name: 'Quiz leaderboard', exact: true }).click();
  48 |   await expect(page.locator('#ranking-rows')).toContainText(`${name} (you)`);
  49 |   await expect(page.locator('#ranking-rows')).toContainText('60 / 60');
  50 |   if (testInfo.project.name === 'chromium') await page.screenshot({ path: 'docs/user-manual/images/quiz-ranking-2026-11-14.png', fullPage: true });
  51 | });
  52 | 
  53 | test('TC-SAVE-UI-002 lost finalization response retries same identity once', async ({ page, catalog }) => {
  54 |   await signUp(page);
  55 |   await startMixed(page, catalog);
  56 |   await expect(page).toHaveURL(/attempt=\d+/);
  57 |   const id = new URL(page.url()).searchParams.get('attempt');
  58 |   await page.route('**/complete/', async route => {
  59 |     await route.fetch(); // commit succeeded but browser did not receive it
  60 |     await route.fulfill({ status: 503, json: {} });
  61 |   }, { times: 1 });
  62 |   await finishMixed(page);
> 63 |   await expect(page.getByText("Couldn't confirm your result was saved.", { exact: false })).toBeVisible();
     |                                                           ^ Error: expect(received).toBe(expected) // Object.is equality
  64 |   await page.getByRole('button', { name: 'Retry saving result', exact: true }).click();
  65 |   await expect(page.getByText('Result saved.', { exact: false })).toBeVisible();
  66 |   expect(new URL(page.url()).searchParams.get('attempt')).toBe(id);
  67 |   await page.goto('/history.html');
  68 |   await expect(page.locator('#history-list li')).toHaveCount(1);
  69 | });
  70 | 
  71 | test('TC-SAVE-UI-003 reload resumes partial attempt; history and ranking empty/error states', async ({ page, catalog }) => {
  72 |   await signUp(page);
  73 |   await page.goto('/history.html');
  74 |   await expect(page.locator('#history-status')).toContainText('No saved attempts');
  75 |   await page.goto(`/leaderboard.html?id=${catalog.mixed.id}`);
  76 |   await expect(page.locator('#ranking-status')).toContainText('No completed scores');
  77 |   await startMixed(page, catalog);
  78 |   await page.getByRole('radio', { name: 'Paris', exact: true }).check();
  79 |   await page.locator('#submit-btn').click();
  80 |   await expect(page.locator('#next-btn')).toBeVisible();
  81 |   await page.reload();
  82 |   await expect(page.locator('#progress-label')).toHaveText('Question 2 of 3');
  83 |   await page.route('**/quiz-attempts/mine/**', route => route.fulfill({ status: 503, json: {} }), { times: 1 });
  84 |   await page.goto('/history.html');
  85 |   await expect(page.locator('#history-status')).toContainText("Couldn't load history");
  86 |   await page.getByRole('button', { name: 'Retry loading history' }).click();
  87 |   await expect(page.locator('#history-list')).toContainText('Incomplete');
  88 | });
  89 | 
```