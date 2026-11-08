// Backlog User Story 1: create accounts and sign in securely through the web UI.
const { test, expect } = require('./fixtures');

const PASSWORD = 'Sturdy-pass-92';
let counter = 0;
const unique = () => `u${Date.now().toString(36)}${(counter += 1)}`;

async function register(page, name, { email = `${name}@example.com`, password = PASSWORD, confirm = password } = {}) {
  await page.goto('/register.html');
  await page.getByLabel('Username', { exact: true }).fill(name);
  await page.getByLabel('Email', { exact: true }).fill(email);
  await page.getByLabel('Password', { exact: true }).fill(password);
  await page.getByLabel('Confirm password', { exact: true }).fill(confirm);
  await page.getByRole('button', { name: 'Create account', exact: true }).click();
}

test('TC-ACC-UI-001 register, see identity in nav, stay signed in on reload, log out', async ({ page }) => {
  const name = unique();
  await register(page, name);
  await expect(page).toHaveURL(/index\.html$|\/$/);
  await expect(page.locator('#nav-username')).toHaveText(`Signed in as ${name}`);
  await page.reload();
  await expect(page.locator('#nav-username')).toHaveText(`Signed in as ${name}`);
  await page.goto('/browse.html');
  await expect(page.locator('#nav-username')).toHaveText(`Signed in as ${name}`);
  await page.getByRole('button', { name: 'Log out', exact: true }).click();
  await expect(page.getByRole('link', { name: 'Sign in', exact: true })).toBeVisible();
  const me = await (await page.request.get('/api/auth/me/')).json();
  expect(me.authenticated).toBe(false);
});

test('TC-ACC-UI-002 field errors are readable and keep non-secret values', async ({ page }) => {
  const name = unique();
  await register(page, name, { email: 'not-an-email', password: '12345678', confirm: 'different' });
  await expect(page).toHaveURL(/register\.html$/);
  await expect(page.getByRole('alert')).toContainText('Enter a valid email address.');
  await expect(page.locator('#password-error')).not.toBeEmpty();
  await expect(page.locator('#password_confirm-error')).toHaveText('The two passwords do not match.');
  await expect(page.getByLabel('Username', { exact: true })).toHaveValue(name);
  await expect(page.getByLabel('Email', { exact: true })).toHaveValue('not-an-email');
  await expect(page.getByLabel('Password', { exact: true })).toHaveValue('');
  await expect(page.getByLabel('Email', { exact: true })).toHaveAttribute('aria-invalid', 'true');
  await expect(page.getByRole('button', { name: 'Create account', exact: true })).toBeEnabled();
});

test('TC-ACC-UI-003 duplicate username is refused ignoring case', async ({ page, context }) => {
  const name = unique();
  await register(page, name);
  await expect(page.locator('#nav-username')).toBeVisible();
  await context.clearCookies();
  await register(page, name.toUpperCase(), { email: `${name}-2@example.com` });
  await expect(page.locator('#username-error')).toHaveText('That username is already taken.');
});

test('TC-ACC-UI-004 double submit creates only one account', async ({ page, browser }) => {
  const name = unique();
  await page.goto('/register.html');
  await page.getByLabel('Username', { exact: true }).fill(name);
  await page.getByLabel('Email', { exact: true }).fill(`${name}@example.com`);
  await page.getByLabel('Password', { exact: true }).fill(PASSWORD);
  await page.getByLabel('Confirm password', { exact: true }).fill(PASSWORD);
  const button = page.getByRole('button', { name: 'Create account', exact: true });
  let posts = 0;
  page.on('request', (r) => { if (r.method() === 'POST' && r.url().endsWith('/api/auth/register/')) posts += 1; });
  await button.dblclick();
  await expect(page.locator('#nav-username')).toHaveText(`Signed in as ${name}`);
  expect(posts).toBe(1);
});

test('TC-ACC-UI-005 invalid credentials give one generic error and no sign-in', async ({ page }) => {
  const name = unique();
  await register(page, name);
  await page.getByRole('button', { name: 'Log out', exact: true }).click();
  await expect(page.getByRole('link', { name: 'Sign in', exact: true })).toBeVisible();
  for (const who of [name, `${name}-nobody`]) {
    await page.goto('/login.html');
    await page.getByLabel('Username or email', { exact: true }).fill(who);
    await page.getByLabel('Password', { exact: true }).fill('Wrong-pass-123');
    await page.getByRole('button', { name: 'Sign in', exact: true }).click();
    await expect(page.getByRole('alert')).toHaveText('Incorrect username or password.');
    await expect(page.getByLabel('Password', { exact: true })).toHaveValue('');
  }
  await page.getByLabel('Username or email', { exact: true }).fill(`${name}@EXAMPLE.com`);
  await page.getByLabel('Password', { exact: true }).fill(PASSWORD);
  await page.getByRole('button', { name: 'Sign in', exact: true }).click();
  await expect(page.locator('#nav-username')).toHaveText(`Signed in as ${name}`);
});

test('TC-ACC-UI-006 registration form works by keyboard with visible focus', async ({ page }) => {
  const name = unique();
  await page.goto('/register.html');
  await page.getByLabel('Username', { exact: true }).focus();
  const outline = await page.getByLabel('Username', { exact: true }).evaluate((el) => getComputedStyle(el).outlineStyle);
  expect(outline).not.toBe('none');
  await page.keyboard.type(name);
  await page.keyboard.press('Tab');
  await page.keyboard.type(`${name}@example.com`);
  await page.keyboard.press('Tab');
  await page.keyboard.type(PASSWORD);
  await page.keyboard.press('Tab');
  await page.keyboard.type(PASSWORD);
  await page.keyboard.press('Enter');
  await expect(page.locator('#nav-username')).toHaveText(`Signed in as ${name}`);
});

test('TC-ACC-UI-007 server error shows feedback and allows retry', async ({ page }) => {
  await page.route('**/api/auth/login/', (route) => route.fulfill({ status: 500, body: 'boom' }));
  await page.goto('/login.html');
  await page.getByLabel('Username or email', { exact: true }).fill('someone');
  await page.getByLabel('Password', { exact: true }).fill('whatever-123');
  await page.getByRole('button', { name: 'Sign in', exact: true }).click();
  await expect(page.getByRole('alert')).toContainText('Something went wrong on our side');
  await expect(page.getByRole('button', { name: 'Sign in', exact: true })).toBeEnabled();
  await expect(page.getByLabel('Username or email', { exact: true })).toHaveValue('someone');
});

test('TC-ACC-UI-008 guests can still browse and the API protects account data', async ({ page, request }) => {
  await page.goto('/browse.html');
  await expect(page.getByRole('link', { name: 'Create account', exact: true })).toBeVisible();
  expect((await request.get('/api/categories/')).status()).toBe(200);
  for (const path of ['/api/users/', '/api/game-results/']) {
    expect([401, 403]).toContain((await request.get(path)).status());
  }
});

test('TC-ACC-UI-009 one signed-in user cannot see another user in the API', async ({ browser }) => {
  const a = await (await browser.newContext()).newPage();
  const b = await (await browser.newContext()).newPage();
  const nameA = unique();
  const nameB = unique();
  await register(a, nameA);
  await expect(a.locator('#nav-username')).toBeVisible();
  await register(b, nameB);
  await expect(b.locator('#nav-username')).toBeVisible();
  const listB = await (await b.request.get('/api/users/')).json();
  const rows = listB.results || listB;
  expect(rows.map((u) => u.username)).toEqual([nameB]);
  const idA = (await (await a.request.get('/api/auth/me/')).json()).user.id;
  expect((await b.request.get(`/api/users/${idA}/`)).status()).toBe(404);
  await a.context().close();
  await b.context().close();
});

test('TC-ACC-UI-010 state-changing auth requests without a CSRF token are rejected', async ({ page }) => {
  await page.goto('/login.html');
  const response = await page.request.post('/api/auth/login/', {
    data: { username: 'x', password: 'y' },
    headers: { 'Content-Type': 'application/json' },
  });
  expect(response.status()).toBe(403);
});

test('TC-ACC-UI-011 signed-in mobile navigation wraps a long username without overflow', async ({ page, catalog }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  const name = `mobile${unique()}`.padEnd(30, 'x');
  await register(page, name);
  await expect(page.locator('#nav-username')).toHaveText(`Signed in as ${name}`);
  for (const path of ['/', '/browse.html', `/quiz.html?id=${catalog.mixed.id}`]) {
    await page.goto(path);
    await expect(page.locator('#nav-username')).toHaveText(`Signed in as ${name}`);
    await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
    for (const link of await page.locator('nav a, nav button').all()) {
      const bounds = await link.boundingBox();
      expect(bounds.x).toBeGreaterThanOrEqual(0);
      expect(bounds.x + bounds.width).toBeLessThanOrEqual(390);
    }
  }
  await page.getByRole('button', { name: 'Log out', exact: true }).click();
  await expect(page.getByRole('link', { name: 'Sign in', exact: true })).toBeVisible();
});
