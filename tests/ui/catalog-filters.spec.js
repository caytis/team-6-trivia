const { test, expect } = require('./fixtures');

async function publish(request, category, title, difficulties, description = '') {
  const response = await request.post('/api/quizzes/build/', { data: {
    title, category, description,
    questions: difficulties.map(difficulty => ({ text: 'A statement.',
      question_type: 'TRUE_FALSE', correct_answer: true, difficulty })),
  } });
  expect(response.ok(), await response.text()).toBeTruthy();
  return response.json();
}

test('TC-CAT-UI-001 difficulty combines with search and category and resets independently', async ({ page, request, catalog }, testInfo) => {
  await publish(request, catalog.science.id, 'Advanced Space', ['EASY', 'HARD']);
  await page.goto('/browse.html');
  await expect(page.locator('#quiz-grid a')).toHaveCount(3);
  await page.getByLabel('Difficulty', { exact: true }).selectOption('HARD');
  await expect(page.locator('#quiz-grid a')).toHaveCount(1);
  await expect(page.locator('#quiz-grid')).toContainText('Mixed difficulty: Easy, Hard');
  await page.screenshot({ path: testInfo.outputPath('catalog-difficulty.png'), fullPage: true });
  await page.getByLabel('Search quizzes').fill('  SPACE  ');
  await page.getByLabel('Category', { exact: true }).selectOption(String(catalog.science.id));
  await expect(page.locator('#quiz-grid a')).toHaveCount(1);
  await page.getByLabel('Category', { exact: true }).selectOption(String(catalog.geography.id));
  await expect(page.locator('#quiz-grid')).toContainText('No quizzes match');
  await page.getByRole('button', { name: 'Clear all filters' }).click();
  await expect(page.getByLabel('Search quizzes')).toHaveValue('');
  await expect(page.getByLabel('Category', { exact: true })).toHaveValue('');
  await expect(page.getByLabel('Difficulty', { exact: true })).toHaveValue('');
  await expect(page.locator('#quiz-grid a')).toHaveCount(3);
  await page.getByLabel('Difficulty', { exact: true }).selectOption('HARD');
  await expect(page.locator('#quiz-grid a')).toHaveCount(1);
  await page.getByLabel('Difficulty', { exact: true }).selectOption('');
  await expect(page.locator('#quiz-grid a')).toHaveCount(3);
});

test('TC-CAT-UI-002 filters cover all pages and changing them returns to page one', async ({ page, request, catalog }) => {
  for (let i = 0; i < 26; i++) await publish(request, catalog.science.id, `Page quiz ${i}`, ['HARD']);
  await page.goto('/browse.html');
  await expect(page.locator('#quiz-grid a')).toHaveCount(24);
  await page.getByRole('button', { name: 'Next page' }).click();
  await expect(page.locator('#quiz-grid a')).toHaveCount(4);
  await expect(page.locator('#quiz-grid')).toContainText(catalog.mixed.title);
  await page.getByLabel('Search quizzes').fill('page quiz 25');
  await expect(page.locator('#quiz-grid a')).toHaveCount(1);
  await expect(page.locator('#quiz-grid')).toContainText('Page quiz 25');
  await expect(page.getByRole('button', { name: 'Next page' })).toBeDisabled();
  await page.getByLabel('Search quizzes').fill('Page quiz');
  await page.getByLabel('Difficulty', { exact: true }).selectOption('HARD');
  await expect(page.locator('#result-count')).toContainText('26 quizzes');
  await expect(page.locator('#quiz-grid a')).toHaveCount(24);
  await page.getByRole('button', { name: 'Next page' }).click();
  await expect(page.locator('#quiz-grid a')).toHaveCount(2);
  await page.getByRole('button', { name: 'Previous page' }).click();
  await expect(page.locator('#quiz-grid a')).toHaveCount(24);
});

test('TC-CAT-UI-003 loading and failure can be recovered with retry', async ({ page, catalog }) => {
  let release;
  const pending = new Promise(resolve => { release = resolve; });
  await page.route('**/api/quizzes/catalog/**', async route => {
    await pending;
    await route.fulfill({ status: 503, json: {} });
  });
  await page.goto('/browse.html');
  await expect(page.locator('#quiz-grid')).toContainText('Loading quizzes');
  release();
  await expect(page.locator('#quiz-grid')).toContainText("Couldn't load quizzes.");
  await expect(page.locator('#quiz-grid a')).toHaveCount(0);
  await page.unroute('**/api/quizzes/catalog/**');
  await page.getByRole('button', { name: 'Retry' }).click();
  await expect(page.locator('#quiz-grid a')).toHaveCount(2);
});

test('TC-CAT-UI-004 special search text is literal and controls work by keyboard', async ({ page, request, catalog }) => {
  const title = 'Symbols %_ & <b>Space</b>';
  await publish(request, catalog.science.id, title, ['MEDIUM']);
  await page.goto('/browse.html');
  await page.getByLabel('Search quizzes').fill('%_ & <b>');
  await expect(page.locator('#quiz-grid a')).toHaveCount(1);
  await expect(page.locator('#quiz-grid')).toContainText(title);
  await expect(page.locator('#quiz-grid b')).toHaveCount(0);
  const difficulty = page.getByLabel('Difficulty', { exact: true });
  await difficulty.focus();
  await expect(difficulty).toBeFocused();
  // ArrowDown on a closed <select> changes its value on Windows and Linux but only opens the
  // menu on macOS, so the value is chosen with selectOption, which behaves the same everywhere.
  await difficulty.selectOption('EASY');
  await expect(page.locator('#quiz-grid')).toContainText('No quizzes match');
  await page.getByRole('button', { name: 'Clear all filters' }).focus();
  await page.keyboard.press('Enter');
  await expect(page.locator('#quiz-grid a')).toHaveCount(3);
});

test('TC-CAT-UI-005 latest filter response wins when requests complete out of order', async ({ page, catalog }) => {
  let release;
  const pending = new Promise(resolve => { release = resolve; });
  await page.route('**/api/quizzes/catalog/**', async route => {
    const url = new URL(route.request().url());
    if (url.searchParams.get('search') === 'slow') {
      await pending;
      await route.fulfill({ json: { count: 0, next: null, previous: null, results: [] } });
    } else await route.continue();
  });
  await page.goto('/browse.html');
  await expect(page.locator('#quiz-grid a')).toHaveCount(2);
  await page.getByLabel('Search quizzes').fill('slow');
  await expect(page.locator('#quiz-grid')).toContainText('Loading quizzes');
  await page.getByLabel('Search quizzes').fill('World');
  await expect(page.locator('#quiz-grid a')).toHaveCount(1);
  const staleResponse = page.waitForResponse(response => new URL(response.url()).searchParams.get('search') === 'slow');
  release();
  await staleResponse;
  await expect(page.locator('#quiz-grid')).toContainText(catalog.other.title);
  await expect(page.locator('#quiz-grid a')).toHaveCount(1);
});

test('TC-CAT-UI-006 category initialization finishes before filters accept changes', async ({ page, catalog }) => {
  let release;
  const pending = new Promise(resolve => { release = resolve; });
  await page.route('**/api/categories/', async route => { await pending; await route.fulfill({ status: 503, json: {} }); });
  await page.goto(`/browse.html?category=${catalog.science.id}`);
  await expect(page.getByRole('button', { name: 'Clear all filters' })).toBeDisabled();
  await expect(page.getByLabel('Search quizzes')).toBeDisabled();
  release();
  await expect(page.locator('#quiz-grid')).toContainText("Couldn't load categories.");
  await expect(page.getByRole('button', { name: 'Clear all filters' })).toBeDisabled();
  await page.unroute('**/api/categories/');
  await page.getByRole('button', { name: 'Retry' }).click();
  await expect(page.locator('#quiz-grid a')).toHaveCount(1);
  await page.getByRole('button', { name: 'Clear all filters' }).click();
  await expect(page.locator('#quiz-grid a')).toHaveCount(2);
  await expect(page.getByLabel('Category', { exact: true })).toHaveValue('');
});
