# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: catalog.spec.js >> TC-S2-UI-001 home cards navigate to quiz intro without login
- Location: tests/ui/catalog.spec.js:3:1

# Error details

```
Error: expect(locator).toHaveText(expected) failed

Locator:  locator('#quiz-stats')
Expected: "3 questions · 3 points possible · No time limit"
Received: "3 questions · 60 points possible · No time limit"
Timeout:  5000ms

Call log:
  - Expect "toHaveText" locator('#quiz-stats') with timeout 5000ms
  - waiting for locator('#quiz-stats')
    14 × locator resolved to <p id="quiz-stats" class="text-sm font-medium mb-8">3 questions · 60 points possible · No time limit</p>
       - unexpected value "3 questions · 60 points possible · No time limit"

```

```yaml
- paragraph: 3 questions · 60 points possible · No time limit
```

# Test source

```ts
  1  | const { test, expect } = require('./fixtures');
  2  | 
  3  | test('TC-S2-UI-001 home cards navigate to quiz intro without login', async ({ page, catalog }) => {
  4  |   await page.goto('/');
  5  |   const card = page.locator('#featured-quizzes a').filter({ hasText: catalog.mixed.title });
  6  |   await expect(card).toContainText('3 questions');
  7  |   await card.click();
  8  |   await expect(page).toHaveURL(new RegExp(`quiz.html\\?id=${catalog.mixed.id}$`));
  9  |   await expect(page.locator('#quiz-title')).toHaveText(catalog.mixed.title);
> 10 |   await expect(page.locator('#quiz-stats')).toHaveText('3 questions · 60 points possible · No time limit');
     |                                             ^ Error: expect(locator).toHaveText(expected) failed
  11 | });
  12 | 
  13 | test('TC-S2-UI-002 browse combines case-insensitive search and category filtering', async ({ page, catalog }) => {
  14 |   await page.goto('/browse.html');
  15 |   await expect(page.locator('#quiz-grid a')).toHaveCount(2);
  16 |   await page.locator('#search').fill('  CAPITALS  ');
  17 |   await expect(page.locator('#quiz-grid a')).toHaveCount(2);
  18 |   await page.locator('#category').selectOption(String(catalog.geography.id));
  19 |   await expect(page.locator('#result-count')).toHaveText('Showing 1 quiz');
  20 |   await expect(page.locator('#quiz-grid')).toContainText(catalog.other.title);
  21 |   await page.locator('#search').fill('no-such-quiz');
  22 |   await expect(page.locator('#quiz-grid')).toHaveText('No quizzes match your search.');
  23 |   await page.locator('#search').fill('');
  24 |   await page.locator('#category').selectOption('');
  25 |   await expect(page.locator('#quiz-grid a')).toHaveCount(2);
  26 | });
  27 | 
  28 | test('TC-S2-UI-003 category deep link preselects and filters browse', async ({ page, catalog }) => {
  29 |   await page.goto(`/browse.html?category=${catalog.science.id}`);
  30 |   await expect(page.locator('#category')).toHaveValue(String(catalog.science.id));
  31 |   await expect(page.locator('#quiz-grid a')).toHaveCount(1);
  32 |   await expect(page.locator('#quiz-grid')).toContainText(catalog.mixed.title);
  33 | });
  34 | 
  35 | test('TC-S2-UI-004 empty catalog has useful home and browse messages', async ({ page, catalog }) => {
  36 |   await page.route('**/api/quizzes/', route => route.fulfill({ json: [] }));
  37 |   await page.goto('/');
  38 |   await expect(page.locator('#featured-quizzes')).toContainText('No quizzes yet.');
  39 |   await page.goto('/browse.html');
  40 |   await expect(page.locator('#quiz-grid')).toHaveText('No quizzes yet.');
  41 |   await expect(page.locator('#result-count')).toHaveText('Showing 0 quizzes');
  42 | });
  43 | 
  44 | test('TC-S2-UI-005 catalog request failure displays recovery message', async ({ page, catalog }) => {
  45 |   await page.route('**/api/quizzes/', route => route.fulfill({ status: 503, json: {} }));
  46 |   for (const [path, container] of [['/', '#featured-quizzes'], ['/browse.html', '#quiz-grid']]) {
  47 |     await page.goto(path);
  48 |     await expect(page.locator(container)).toContainText("Couldn't load quizzes.");
  49 |     await expect(page.locator(`${container} a`)).toHaveCount(0);
  50 |   }
  51 | });
  52 | 
  53 | test('TC-S2-UI-006 catalog text is escaped rather than executed as HTML', async ({ page, catalog, request }) => {
  54 |   const title = '<img src=x onerror="window.uiInjected=true">';
  55 |   expect((await request.patch(`/api/quizzes/${catalog.mixed.id}/`, { data: { title } })).ok()).toBeTruthy();
  56 |   await page.goto('/browse.html');
  57 |   await expect(page.locator('#quiz-grid')).toContainText(title);
  58 |   await expect(page.locator('#quiz-grid img')).toHaveCount(0);
  59 |   expect(await page.evaluate(() => window.uiInjected)).toBeUndefined();
  60 | });
  61 | 
  62 | test('TC-S2-UI-021 mobile navigation and quiz controls remain usable without horizontal overflow', async ({ page, catalog }) => {
  63 |   await page.setViewportSize({ width: 390, height: 844 });
  64 |   await page.goto('/');
  65 |   await page.locator('nav').getByRole('link', { name: 'Browse', exact: true }).click();
  66 |   await page.locator('#quiz-grid a').filter({ hasText: catalog.mixed.title }).click();
  67 |   await page.getByRole('button', { name: 'Start Quiz', exact: true }).click();
  68 |   await page.getByRole('radio', { name: 'Paris', exact: true }).check();
  69 |   await page.getByRole('button', { name: 'Submit Answer', exact: true }).click();
  70 |   await expect(page.locator('#feedback')).toHaveText('Correct! +10 points');
  71 |   expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
  72 | });
  73 | 
```