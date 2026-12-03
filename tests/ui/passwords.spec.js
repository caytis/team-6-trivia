const { test, expect } = require('./fixtures');

// Use disposable credentials and keep the mailbox link out of failure artifacts.
test.use({ trace: 'off', screenshot: 'off' });

const username = 'mapreader';
const email = 'mapreader@example.test';
const oldPassword = 'Zesty-Granite_58';
const newPassword = 'Copper-Maple_746';

async function createAccount(page) {
  const csrf = await (await page.request.get('/api/auth/csrf/')).json();
  const response = await page.request.post('/api/auth/register/', {
    headers: { 'X-CSRFToken': csrf.csrfToken },
    data: { username, email, password: oldPassword, password_confirm: oldPassword },
  });
  expect(response.status()).toBe(201);
}

async function fillNewPassword(page, password, confirmation = password) {
  await page.getByLabel('New password', { exact: true }).fill(password);
  await page.getByLabel('Confirm new password').fill(confirmation);
}

async function signIn(page, password) {
  await page.getByLabel('Username or email').fill(username);
  await page.getByLabel('Password', { exact: true }).fill(password);
  await page.getByRole('button', { name: 'Sign in' }).click();
}

test('TC-PW-UI-001 profile denies guests and reports a loading network error', async ({ page }) => {
  await page.goto('/profile.html');
  await expect(page.locator('#profile-guest')).toContainText('Sign in to see and edit your profile.');
  await expect(page.getByRole('button', { name: 'Change password' })).toBeHidden();
  await page.route('**/api/auth/profile/', route => route.abort());
  await page.reload();
  await expect(page.locator('#profile-load-error')).toContainText("Couldn't load your profile. Please try again.");
});

test('TC-PW-UI-002 change validates empty and wrong current password, then retains session', async ({ page }) => {
  await createAccount(page);
  await page.goto('/');
  await page.getByRole('link', { name: 'Profile' }).click();
  const current = page.getByLabel('Current password');
  const submit = page.getByRole('button', { name: 'Change password' });
  await submit.click();
  await expect(current).toBeFocused();
  await expect(current).toHaveAttribute('aria-invalid', 'true');
  await current.fill('incorrect');
  await fillNewPassword(page, newPassword);
  await submit.click();
  await expect(page.locator('#current_password-error')).toHaveText('The current password is incorrect.');
  await expect(current).toHaveValue('');
  await current.fill(oldPassword);
  await fillNewPassword(page, newPassword, 'mismatch');
  await submit.click();
  await expect(page.getByLabel('Confirm new password')).toBeFocused();
  await current.fill(oldPassword);
  await fillNewPassword(page, newPassword);
  await submit.click();
  await expect(page.locator('#password-status')).toHaveText('Password changed.');
  await page.reload();
  await expect(page.getByRole('button', { name: 'Change password' })).toBeVisible();
});

test('TC-PW-UI-003 forgot password handles empty, network, and unknown email states', async ({ page }) => {
  await page.goto('/login.html');
  const forgotLink = page.getByRole('link', { name: 'Forgot password?' });
  await expect(forgotLink).toHaveAttribute('href', 'forgot-password.html');
  let releaseScript;
  const scriptReady = new Promise(resolve => { releaseScript = resolve; });
  await page.route('**/js/password.js', async route => {
    await scriptReady;
    await route.continue();
  });
  await page.goto('/forgot-password.html', { waitUntil: 'commit' });
  try {
    await expect(page.locator('#password-form')).toBeAttached();
    await expect(page.locator('#password-form')).toBeHidden();
  } finally {
    releaseScript();
  }
  const submit = page.getByRole('button', { name: 'Send reset link' });
  const address = page.getByLabel('Account email');
  await submit.click();
  await expect(address).toBeFocused();
  await expect(address).toHaveAttribute('aria-invalid', 'true');
  const route = '**/api/auth/password/request/';
  await page.route(route, intercepted => intercepted.abort());
  await address.fill('missing@example.test');
  await submit.click();
  await expect(page.locator('[data-error-summary]')).toHaveText('Could not reach the server. Please try again.');
  await expect(address).toHaveValue('missing@example.test');
  await page.unroute(route);
  await submit.click();
  await expect(page.getByRole('status')).toHaveText('If an active account uses that email, a password reset link will be sent.');
});

test('TC-PW-UI-004 recover through the controlled mailbox, reject reused link and old sign-in', async ({ page, context }) => {
  await createAccount(page);
  await context.clearCookies();
  await page.goto('/forgot-password.html');
  await page.getByLabel('Account email').fill(email);
  await page.getByRole('button', { name: 'Send reset link' }).click();
  await expect(page.getByRole('status')).toHaveText('If an active account uses that email, a password reset link will be sent.');
  const { messages } = await (await page.request.get('/__test__/mailbox/', { params: { email } })).json();
  expect(messages.length).toBe(1);
  const link = messages[0].match(/http:\/\/[^\s]+/)[0];
  await page.goto(link);
  await expect(page).toHaveURL(/\/reset-password\.html$/);
  const submit = page.getByRole('button', { name: 'Reset password' });
  await fillNewPassword(page, '12345678');
  await submit.click();
  await expect(page.getByLabel('New password', { exact: true })).toHaveAttribute('aria-invalid', 'true');
  await fillNewPassword(page, newPassword);
  await submit.click();
  await expect(page.getByRole('status')).toHaveText('Password reset. Sign in with your new password.');
  await page.goto(link);
  await expect(page.getByRole('alert')).toHaveText('This reset link is invalid or expired. Request a new link.');
  await expect(submit).toHaveCount(0);
  await page.getByRole('link', { name: 'Sign in' }).click();
  await signIn(page, oldPassword);
  await expect(page.getByRole('alert')).toHaveText('Incorrect username or password.');
  await signIn(page, newPassword);
  await expect(page.locator('#nav-username')).toHaveText('Signed in as mapreader');
});

test('TC-PW-UI-005 missing reset credentials show a recovery path', async ({ page }) => {
  await page.goto('/reset-password.html');
  await expect(page.getByRole('alert')).toHaveText('This reset link is invalid or expired. Request a new link.');
  await expect(page.getByRole('button', { name: 'Reset password' })).toHaveCount(0);
  await page.getByRole('link', { name: 'Request a new reset link' }).click();
  await expect(page.getByRole('heading', { name: 'Forgot password' })).toBeVisible();
});
