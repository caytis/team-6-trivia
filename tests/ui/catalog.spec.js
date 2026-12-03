const { test, expect } = require('./fixtures');

test('TC-S2-UI-001 home cards navigate to quiz intro without login', async ({ page, catalog }) => {
  await page.goto('/');
  const card = page.locator('#featured-quizzes a').filter({ hasText: catalog.mixed.title });
  await expect(card).toContainText('3 questions');
  await card.click();
  await expect(page).toHaveURL(new RegExp(`quiz.html\\?id=${catalog.mixed.id}$`));
  await expect(page.locator('#quiz-title')).toHaveText(catalog.mixed.title);
  await expect(page.locator('#quiz-stats')).toHaveText('3 questions · 3 points possible · No time limit');
});

test('TC-S2-UI-002 browse combines case-insensitive search and category filtering', async ({ page, catalog }) => {
  await page.goto('/browse.html');
  await expect(page.locator('#quiz-grid a')).toHaveCount(2);
  await page.locator('#search').fill('  CAPITALS  ');
  await expect(page.locator('#quiz-grid a')).toHaveCount(2);
  await page.locator('#category').selectOption(String(catalog.geography.id));
  await expect(page.locator('#result-count')).toHaveText('Showing 1 quiz');
  await expect(page.locator('#quiz-grid')).toContainText(catalog.other.title);
  await page.locator('#search').fill('no-such-quiz');
  await expect(page.locator('#quiz-grid')).toContainText('No quizzes match your search and filters.');
  await page.locator('#search').fill('');
  await page.locator('#category').selectOption('');
  await expect(page.locator('#quiz-grid a')).toHaveCount(2);
});

test('TC-S2-UI-003 category deep link preselects and filters browse', async ({ page, catalog }) => {
  await page.goto(`/browse.html?category=${catalog.science.id}`);
  await expect(page.locator('#category')).toHaveValue(String(catalog.science.id));
  await expect(page.locator('#quiz-grid a')).toHaveCount(1);
  await expect(page.locator('#quiz-grid')).toContainText(catalog.mixed.title);
});

test('TC-S2-UI-004 empty catalog has useful home and browse messages', async ({ page, catalog }) => {
  await page.route('**/api/quizzes/', route => route.fulfill({ json: [] }));
  await page.route('**/api/quizzes/catalog/**', route => route.fulfill({ json: { count: 0, next: null, previous: null, results: [] } }));
  await page.goto('/');
  await expect(page.locator('#featured-quizzes')).toContainText('No quizzes yet.');
  await page.goto('/browse.html');
  await expect(page.locator('#quiz-grid')).toHaveText('No quizzes yet.');
  await expect(page.locator('#result-count')).toHaveText('Showing 0 quizzes');
});

test('TC-S2-UI-005 catalog request failure displays recovery message', async ({ page, catalog }) => {
  await page.route('**/api/quizzes/', route => route.fulfill({ status: 503, json: {} }));
  await page.route('**/api/quizzes/catalog/**', route => route.fulfill({ status: 503, json: {} }));
  for (const [path, container] of [['/', '#featured-quizzes'], ['/browse.html', '#quiz-grid']]) {
    await page.goto(path);
    await expect(page.locator(container)).toContainText("Couldn't load quizzes.");
    await expect(page.locator(`${container} a`)).toHaveCount(0);
  }
});

test('TC-S2-UI-006 catalog text is escaped rather than executed as HTML', async ({ page, catalog, request }) => {
  const title = '<img src=x onerror="window.uiInjected=true">';
  expect((await request.patch(`/api/quizzes/${catalog.mixed.id}/`, { data: { title } })).ok()).toBeTruthy();
  await page.goto('/browse.html');
  await expect(page.locator('#quiz-grid')).toContainText(title);
  await expect(page.locator('#quiz-grid img')).toHaveCount(0);
  expect(await page.evaluate(() => window.uiInjected)).toBeUndefined();
});

test('TC-S2-UI-021 mobile navigation and quiz controls remain usable without horizontal overflow', async ({ page, catalog }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto('/');
  await page.locator('nav').getByRole('link', { name: 'Browse', exact: true }).click();
  await page.locator('#quiz-grid a').filter({ hasText: catalog.mixed.title }).click();
  await page.getByRole('button', { name: 'Start Quiz', exact: true }).click();
  await page.getByRole('radio', { name: 'Paris', exact: true }).check();
  await page.getByRole('button', { name: 'Submit Answer', exact: true }).click();
  await expect(page.getByRole('status')).toHaveText('Correct! +1 point');
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
});
