// Backlog User Story 2 (History) and the basic Profile story, through the browser.
const { test, expect, startMixed } = require('./fixtures');

const PASSWORD = 'Sturdy-pass-92';
let counter = 0;
const unique = () => `h${Date.now().toString(36)}${(counter += 1)}`;

async function register(page, name) {
  await page.goto('/register.html');
  await page.getByLabel('Username', { exact: true }).fill(name);
  await page.getByLabel('Email', { exact: true }).fill(`${name}@example.com`);
  await page.getByLabel('Password', { exact: true }).fill(PASSWORD);
  await page.getByLabel('Confirm password', { exact: true }).fill(PASSWORD);
  await page.getByRole('button', { name: 'Create account', exact: true }).click();
  await expect(page.locator('#nav-username')).toHaveText(`Signed in as ${name}`);
}

// Plays a quiz through the API with the page's own cookies, so the attempt belongs to whoever is signed in.
async function playViaApi(page, quizId, answers = { MULTIPLE_CHOICE: 'Paris', TRUE_FALSE: 'false', FILL_IN_THE_BLANK: 'zero' }) {
  const request = page.request;
  const post = async (path, data) => {
    const response = await request.post(`/api/${path}`, { data });
    expect(response.ok(), await response.text()).toBeTruthy();
    return response.json();
  };
  const attempt = await post('quiz-attempts/', { quiz: quizId, player_name: 'Player' });
  const play = await (await request.get(`/api/quizzes/${quizId}/play/`)).json();
  for (const question of play.questions) {
    const text = answers[question.question_type];
    if (text === undefined || text === null) continue;
    await post('quiz-responses/', { attempt: attempt.id, question: question.id, answer_text: String(text) });
  }
  await post(`quiz-attempts/${attempt.id}/complete/`, {});
  return attempt.id;
}

// Cookie-authenticated writes need Django's CSRF token, exactly as the pages send it.
async function csrfHeaders(page) {
  const { csrfToken } = await (await page.request.get('/api/auth/csrf/')).json();
  return { 'X-CSRFToken': csrfToken };
}

test('TC-HIS-UI-001 finished quiz appears in History with a saved summary', async ({ page, catalog }) => {
  await register(page, unique());
  await startMixed(page, catalog);
  await page.getByRole('radio', { name: 'Paris', exact: true }).check();
  await page.getByRole('button', { name: 'Submit Answer', exact: true }).click();
  await page.getByRole('button', { name: 'Next Question', exact: true }).click();
  await page.getByRole('radio', { name: 'True', exact: true }).check();
  await page.getByRole('button', { name: 'Submit Answer', exact: true }).click();
  await page.getByRole('button', { name: 'Next Question', exact: true }).click();
  await page.getByRole('textbox', { name: 'Your answer', exact: true }).fill('zero');
  await page.getByRole('button', { name: 'Submit Answer', exact: true }).click();
  await page.getByRole('button', { name: 'See Results', exact: true }).click();
  await expect(page.locator('#results-score')).toHaveText('2 / 3');

  await page.getByRole('link', { name: 'History', exact: true }).click();
  const rows = page.locator('#history-list li');
  await expect(rows).toHaveCount(1);
  await expect(rows.first()).toContainText('UI Mixed Trivia');
  await expect(rows.first()).toContainText('2 / 3 points · 67%');
  await rows.first().getByRole('link').click();
  await expect(page.locator('#detail-title')).toHaveText('UI Mixed Trivia');
  await expect(page.locator('#detail-score')).toHaveText('Final score: 2 / 3 points · 67%');
  const detail = page.locator('#detail-rows li');
  await expect(detail).toHaveCount(3);
  await expect(detail.nth(0)).toContainText('Capital of France?');
  await expect(detail.nth(0)).toContainText('Your answer: Paris');
  await expect(detail.nth(0)).toContainText('Correct · 1 point');
  await expect(detail.nth(1)).toContainText('Incorrect · 0 points');
  await expect(detail.nth(1)).toContainText('Correct answer: False');
  await expect(detail.nth(2)).toContainText('Your answer: zero');
});

test('TC-HIS-UI-002 guests are prompted to sign in and get no data', async ({ page, request }) => {
  await page.goto('/index.html');
  await expect(page.getByRole('link', { name: 'History', exact: true })).toHaveCount(0);
  await page.goto('/history.html');
  await expect(page.getByRole('link', { name: 'Sign in', exact: true }).last()).toBeVisible();
  await expect(page.locator('#history-list li')).toHaveCount(0);
  expect((await request.get('/api/history/')).status()).toBe(401);
  expect((await request.get('/api/history/1/')).status()).toBe(401);
});

test('TC-HIS-UI-003 a new account sees an actionable empty state', async ({ page }) => {
  await register(page, unique());
  await page.goto('/history.html');
  await expect(page.locator('#history-status')).toContainText("haven't finished any quizzes");
  await page.locator('#history-status').getByRole('link', { name: 'Browse quizzes' }).click();
  await expect(page).toHaveURL(/browse\.html$/);
});

test('TC-HIS-UI-004 history is paged 20 at a time with next and previous', async ({ page, catalog }) => {
  test.setTimeout(120000);
  await register(page, unique());
  for (let i = 0; i < 21; i += 1) await playViaApi(page, catalog.other.id, { MULTIPLE_CHOICE: 'Paris' });
  await page.goto('/history.html');
  await expect(page.locator('#history-list li')).toHaveCount(20);
  await expect(page.locator('#history-page-label')).toHaveText('Page 1 of 2');
  await expect(page.getByRole('button', { name: 'Previous', exact: true })).toBeDisabled();
  await page.getByRole('button', { name: 'Next', exact: true }).click();
  await expect(page.locator('#history-page-label')).toHaveText('Page 2 of 2');
  await expect(page.locator('#history-list li')).toHaveCount(1);
  await expect(page.getByRole('button', { name: 'Next', exact: true })).toBeDisabled();
  await page.getByRole('button', { name: 'Previous', exact: true }).click();
  await expect(page.locator('#history-list li')).toHaveCount(20);
});

test('TC-HIS-UI-005 one user cannot open another user\'s result', async ({ browser, catalog }) => {
  const a = await (await browser.newContext()).newPage();
  const b = await (await browser.newContext()).newPage();
  await register(a, unique());
  const attemptId = await playViaApi(a, catalog.mixed.id);
  await register(b, unique());
  await b.goto('/history.html');
  await expect(b.locator('#history-list li')).toHaveCount(0);
  await b.goto(`/history.html?attempt=${attemptId}`);
  await expect(b.locator('#detail-meta')).toHaveText('That result was not found.');
  expect((await b.request.get(`/api/history/${attemptId}/`)).status()).toBe(404);
  await a.context().close();
  await b.context().close();
});

test('TC-HIS-UI-006 results stay readable after the quiz is renamed or deleted', async ({ page, catalog }) => {
  await register(page, unique());
  const attemptId = await playViaApi(page, catalog.mixed.id);
  // Only a quiz's owner may change it through the API, so the test server changes it (see tools/ui_tests/urls.py).
  const renamed = await page.request.post(`/__test__/quiz/${catalog.mixed.id}/`, { data: { title: 'Renamed Later' } });
  expect(renamed.status()).toBe(204);
  await page.goto('/history.html');
  await expect(page.locator('#history-list li').first()).toContainText('UI Mixed Trivia');
  const removed = await page.request.delete(`/__test__/quiz/${catalog.mixed.id}/`);
  expect(removed.status()).toBe(204);
  await page.goto('/history.html');
  await expect(page.locator('#history-list li').first()).toContainText('(quiz deleted)');
  await page.goto(`/history.html?attempt=${attemptId}`);
  await expect(page.locator('#detail-title')).toHaveText('UI Mixed Trivia');
  await expect(page.locator('#detail-note')).toContainText('since been deleted');
  await expect(page.locator('#detail-rows li')).toHaveCount(3);
  await expect(page.locator('#detail-rows li').first()).toContainText('Correct answer: Paris');
});

test('TC-HIS-UI-007 a failed load shows an error and Try again works; reload changes nothing', async ({ page, catalog }) => {
  await register(page, unique());
  const attemptId = await playViaApi(page, catalog.mixed.id);
  await page.route('**/api/history/?page=1', (route) => route.fulfill({ status: 503, json: {} }), { times: 1 });
  await page.goto('/history.html');
  await expect(page.getByRole('alert')).toContainText("Couldn't load your history");
  const retry = page.getByRole('button', { name: 'Try again', exact: true });
  await expect(retry).toBeFocused();
  await retry.click();
  await expect(page.locator('#history-list li')).toHaveCount(1);
  const before = await (await page.request.get(`/api/history/${attemptId}/`)).json();
  await page.goto(`/history.html?attempt=${attemptId}`);
  await page.reload();
  await expect(page.locator('#detail-score')).toHaveText('Final score: 3 / 3 points · 100%');
  expect(await (await page.request.get(`/api/history/${attemptId}/`)).json()).toEqual(before);
});

test('TC-PRO-UI-001 profile shows own account details and guests are sent to sign in', async ({ page }) => {
  await page.goto('/profile.html');
  await expect(page.locator('#profile-guest')).toContainText('Sign in');
  await expect(page.locator('#profile-card')).toBeHidden();
  const name = unique();
  await register(page, name);
  await page.getByRole('link', { name: 'Profile', exact: true }).click();
  await expect(page.locator('#profile-username')).toHaveText(name);
  await expect(page.locator('#profile-email')).toHaveText(`${name}@example.com`);
  await expect(page.getByLabel('Display name', { exact: true })).toHaveValue(name); // fallback until one is set
});

test('TC-PRO-UI-002 saving a display name shows confirmation and persists across reload and re-login', async ({ page }) => {
  const name = unique();
  await register(page, name);
  await page.goto('/profile.html');
  await page.getByLabel('Display name', { exact: true }).fill('  Trivia   Titan ');
  await page.getByRole('button', { name: 'Save', exact: true }).click();
  await expect(page.locator('#profile-saved')).toHaveText('Saved. Your display name is now Trivia Titan.');
  await expect(page.locator('#nav-username')).toHaveText('Signed in as Trivia Titan');
  await page.reload();
  await expect(page.getByLabel('Display name', { exact: true })).toHaveValue('Trivia Titan');
  await page.getByRole('button', { name: 'Log out', exact: true }).click();
  // Let the logout request and its redirect finish before navigating again.
  await expect(page.getByRole('link', { name: 'Sign in' }).first()).toBeVisible();
  await page.goto('/login.html');
  await page.getByLabel('Username or email', { exact: true }).fill(name);
  await page.getByLabel('Password', { exact: true }).fill(PASSWORD);
  await page.getByRole('button', { name: 'Sign in', exact: true }).click();
  await expect(page.locator('#nav-username')).toHaveText('Signed in as Trivia Titan');
});

test('TC-PRO-UI-003 invalid display names show readable errors and keep the typed value', async ({ page }) => {
  await register(page, unique());
  await page.goto('/profile.html');
  const input = page.getByLabel('Display name', { exact: true });
  await input.fill('A');
  await page.getByRole('button', { name: 'Save', exact: true }).click();
  await expect(page.locator('#display_name-error')).toHaveText('Display name must be 2-40 characters.');
  await expect(input).toHaveValue('A');
  await expect(input).toHaveAttribute('aria-invalid', 'true');
  await input.fill('   ');
  await page.getByRole('button', { name: 'Save', exact: true }).click();
  await expect(page.locator('#display_name-error')).toHaveText('Enter a display name.');
  await expect(page.locator('#profile-saved')).toHaveText('');
});

test('TC-PRO-UI-004 server error keeps input and allows a retry that saves once', async ({ page }) => {
  await register(page, unique());
  await page.goto('/profile.html');
  await page.route('**/api/auth/profile/', (route) => {
    if (route.request().method() === 'PATCH') return route.fulfill({ status: 500, body: 'boom' });
    return route.continue();
  }, { times: 2 });
  const input = page.getByLabel('Display name', { exact: true });
  await input.fill('Retry Rita');
  await page.getByRole('button', { name: 'Save', exact: true }).click();
  await expect(page.getByRole('alert').first()).toContainText('Something went wrong on our side');
  await expect(input).toHaveValue('Retry Rita');
  await expect(page.getByRole('button', { name: 'Save', exact: true })).toBeEnabled();
  await page.unroute('**/api/auth/profile/');
  let patches = 0;
  page.on('request', (r) => { if (r.method() === 'PATCH' && r.url().endsWith('/api/auth/profile/')) patches += 1; });
  await page.getByRole('button', { name: 'Save', exact: true }).dblclick();
  await expect(page.locator('#profile-saved')).toContainText('Retry Rita');
  expect(patches).toBe(1);
});

test('TC-PRO-UI-005 profile form works by keyboard with visible focus and labels', async ({ page }) => {
  await register(page, unique());
  await page.goto('/profile.html');
  const input = page.getByLabel('Display name', { exact: true });
  await expect(input).toBeVisible(); // the form stays hidden until the profile has loaded
  await input.focus();
  await expect(input).toBeFocused();
  expect(await input.evaluate((el) => getComputedStyle(el).outlineStyle)).not.toBe('none');
  await page.keyboard.press('Control+A');
  await page.keyboard.type('Keyboard Kim');
  await page.keyboard.press('Enter');
  await expect(page.locator('#profile-saved')).toContainText('Keyboard Kim');
  await expect(input).toHaveAttribute('aria-describedby', /display_name-error/);
});

test('TC-PRO-UI-006 markup in a display name is shown as text and another user\'s profile stays private', async ({ browser }) => {
  const a = await (await browser.newContext()).newPage();
  const b = await (await browser.newContext()).newPage();
  let dialogs = 0;
  a.on('dialog', async (d) => { dialogs += 1; await d.dismiss(); });
  const nameA = unique();
  await register(a, nameA);
  await a.goto('/profile.html');
  const markup = '<img src=x onerror=alert(1)>';
  await a.getByLabel('Display name', { exact: true }).fill(markup);
  await a.getByRole('button', { name: 'Save', exact: true }).click();
  await expect(a.locator('#nav-username')).toHaveText(`Signed in as ${markup}`);
  await expect(a.locator('#nav-username img')).toHaveCount(0);
  await a.reload();
  await expect(a.locator('#nav-username')).toHaveText(`Signed in as ${markup}`);
  expect(dialogs).toBe(0);
  const nameB = unique();
  await register(b, nameB);
  const idA = (await (await a.request.get('/api/auth/me/')).json()).user.id;
  const mine = await (await b.request.get(`/api/auth/profile/?id=${idA}`)).json();
  expect(mine.user.username).toBe(nameB);
  expect(JSON.stringify(mine)).not.toContain(nameA);
  await a.context().close();
  await b.context().close();
});

// Profile statistics use the real saved history and never another account's results.
test('TC-STAT-UI-001 new profile and guest statistics states', async ({ page }) => {
  await page.goto('/profile.html');
  await expect(page.locator('#profile-guest')).toBeVisible();
  await expect(page.locator('#stats-attempts')).toBeHidden();
  await register(page, unique());
  await page.goto('/profile.html');
  await expect(page.locator('#stats-attempts')).toHaveText('0');
  await expect(page.locator('#stats-average')).toHaveText('Not available yet');
  await expect(page.locator('#stats-best')).toHaveText('Not available yet');
  await expect(page.getByRole('link', { name: 'Browse quizzes', exact: true })).toHaveAttribute('href', 'browse.html');
});

test('TC-STAT-UI-002 refresh, differently sized retakes, and private totals', async ({ page, browser, catalog }) => {
  await register(page, unique());
  await playViaApi(page, catalog.mixed.id, { MULTIPLE_CHOICE: 'Rome', TRUE_FALSE: 'true', FILL_IN_THE_BLANK: 'wrong' });
  await page.goto('/profile.html');
  await expect(page.locator('#stats-average')).toHaveText('0% (1 scored attempt)');
  await playViaApi(page, catalog.other.id);
  await playViaApi(page, catalog.other.id);
  await page.reload();
  await expect(page.locator('#stats-attempts')).toHaveText('3');
  await expect(page.locator('#stats-average')).toHaveText('67% (3 scored attempts)');
  await expect(page.locator('#stats-best')).toHaveText('UI Geography: 100% (2 attempts)');
  const context = await browser.newContext();
  try {
    const second = await context.newPage();
    await register(second, unique());
    await second.goto('/profile.html');
    await expect(second.locator('#stats-attempts')).toHaveText('0');
    await expect(second.locator('#stats-best')).toHaveText('Not available yet');
  } finally { await context.close(); }
});

test('TC-STAT-UI-003 loading, failed request and retry without fabricated statistics', async ({ page }) => {
  await register(page, unique());
  let release;
  const gate = new Promise(resolve => { release = resolve; });
  await page.route('**/api/auth/profile/', async route => {
    await gate;
    await route.fulfill({ status: 503, body: 'Unavailable' });
  }, { times: 1 });
  await page.goto('/profile.html');
  await expect(page.locator('#profile-status')).toContainText('Loading');
  await expect(page.locator('#stats-attempts')).toBeHidden();
  release();
  await expect(page.locator('#profile-load-error')).toBeVisible();
  await expect(page.locator('#stats-average')).toBeHidden();
  await page.getByRole('button', { name: 'Try again' }).click();
  await expect(page.locator('#stats-attempts')).toHaveText('0');
});
