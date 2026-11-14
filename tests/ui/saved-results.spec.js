const { test, expect, startMixed } = require('./fixtures');

async function signUp(page) {
  const name = `saved${Date.now().toString(36)}`;
  await page.goto('/register.html');
  await page.getByLabel('Username', { exact: true }).fill(name);
  await page.getByLabel('Email', { exact: true }).fill(`${name}@example.com`);
  await page.getByLabel('Password', { exact: true }).fill('Sturdy-pass-92');
  await page.getByLabel('Confirm password', { exact: true }).fill('Sturdy-pass-92');
  await page.getByRole('button', { name: 'Create account', exact: true }).click();
  await expect(page.locator('#nav-username')).toBeVisible();
  return name;
}
async function finishMixed(page) {
  for (const answer of ['Paris', 'False']) {
    await page.getByRole('radio', { name: answer, exact: true }).check();
    await page.locator('#submit-btn').click();
    await page.locator('#next-btn').click();
  }
  await page.getByRole('textbox', { name: 'Your answer', exact: true }).fill('ZERO');
  await page.locator('#submit-btn').click();
  await page.locator('#next-btn').click();
}

test('TC-SAVE-UI-001 browser result survives reload and logout/login; leaderboard identifies viewer', async ({ page, catalog }, testInfo) => {
  const name = await signUp(page);
  await startMixed(page, catalog);
  await finishMixed(page);
  await expect(page.getByText('Result saved.', { exact: false })).toBeVisible();
  await expect(page.locator('#results-score')).toHaveText('60 / 60');
  const url = page.url();
  await page.reload();
  await expect(page.locator('#results-score')).toHaveText('60 / 60');
  await expect(page.getByText('Saved result loaded.')).toBeVisible();
  await page.getByRole('button', { name: 'Log out', exact: true }).click();
  await page.goto(url);
  await expect(page.locator('#error-view')).toBeVisible();
  await page.goto('/login.html');
  await page.getByLabel('Username or email', { exact: true }).fill(name);
  await page.getByLabel('Password', { exact: true }).fill('Sturdy-pass-92');
  await page.getByRole('button', { name: 'Sign in', exact: true }).click();
  await expect(page.locator('#nav-username')).toBeVisible();
  await page.getByRole('link', { name: 'My history', exact: true }).click();
  await page.getByRole('link', { name: /Completed: 60 \/ 60/ }).click();
  await expect(page.locator('#results-review li')).toHaveCount(3);
  if (testInfo.project.name === 'chromium') await page.screenshot({ path: 'docs/user-manual/images/saved-review-2026-11-14.png', fullPage: true });
  await page.getByRole('link', { name: 'Quiz leaderboard', exact: true }).click();
  await expect(page.locator('#ranking-rows')).toContainText(`${name} (you)`);
  await expect(page.locator('#ranking-rows')).toContainText('60 / 60');
  if (testInfo.project.name === 'chromium') await page.screenshot({ path: 'docs/user-manual/images/quiz-ranking-2026-11-14.png', fullPage: true });
});

test('TC-SAVE-UI-002 lost finalization response retries same identity once', async ({ page, catalog }) => {
  await signUp(page);
  await startMixed(page, catalog);
  await expect(page).toHaveURL(/attempt=\d+/);
  const id = new URL(page.url()).searchParams.get('attempt');
  await page.route('**/complete/', async route => {
    await route.fetch(); // commit succeeded but browser did not receive it
    await route.fulfill({ status: 503, json: {} });
  }, { times: 1 });
  await finishMixed(page);
  await expect(page.getByText("Couldn't confirm your result was saved.", { exact: false })).toBeVisible();
  await page.getByRole('button', { name: 'Retry saving result', exact: true }).click();
  await expect(page.getByText('Result saved.', { exact: false })).toBeVisible();
  expect(new URL(page.url()).searchParams.get('attempt')).toBe(id);
  await page.goto('/history.html');
  await expect(page.locator('#history-list li')).toHaveCount(1);
});

test('TC-SAVE-UI-003 reload resumes partial attempt; history and ranking empty/error states', async ({ page, catalog }) => {
  await signUp(page);
  await page.goto('/history.html');
  await expect(page.locator('#history-status')).toContainText('No saved attempts');
  await page.goto(`/leaderboard.html?id=${catalog.mixed.id}`);
  await expect(page.locator('#ranking-status')).toContainText('No completed scores');
  await startMixed(page, catalog);
  await page.getByRole('radio', { name: 'Paris', exact: true }).check();
  await page.locator('#submit-btn').click();
  await expect(page.locator('#next-btn')).toBeVisible();
  await page.reload();
  await expect(page.locator('#progress-label')).toHaveText('Question 2 of 3');
  await page.route('**/quiz-attempts/mine/**', route => route.fulfill({ status: 503, json: {} }), { times: 1 });
  await page.goto('/history.html');
  await expect(page.locator('#history-status')).toContainText("Couldn't load history");
  await page.getByRole('button', { name: 'Retry loading history' }).click();
  await expect(page.locator('#history-list')).toContainText('Incomplete');
});
