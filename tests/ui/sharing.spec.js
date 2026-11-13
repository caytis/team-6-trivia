// User story: publish a quiz publicly and/or share it by link so other people can play it (SRS-P-003, P-012 to P-016).
const { test, expect, openBuilder } = require('./fixtures');

const PASSWORD = 'Sturdy-pass-92';
let counter = 0;
const unique = () => `s${Date.now().toString(36)}${(counter += 1)}`;

async function signUp(page) {
  const name = unique();
  await page.goto('/register.html');
  await page.getByLabel('Username', { exact: true }).fill(name);
  await page.getByLabel('Email', { exact: true }).fill(`${name}@example.com`);
  await page.getByLabel('Password', { exact: true }).fill(PASSWORD);
  await page.getByLabel('Confirm password', { exact: true }).fill(PASSWORD);
  await page.getByRole('button', { name: 'Create account', exact: true }).click();
  await expect(page.locator('#nav-username')).toHaveText(`Signed in as ${name}`);
}

async function publishUnlisted(page, catalog) {
  await openBuilder(page, catalog);
  await page.getByRole('radio', { name: /Unlisted/ }).check();
  await page.getByRole('button', { name: 'Publish Quiz', exact: true }).click();
  await expect(page).toHaveURL(/quiz\.html\?share=[A-Za-z0-9_-]{12,}&published=1$/);
  await expect(page.locator('#publish-banner')).toContainText('unlisted');
  return page.locator('#share-link').inputValue();
}

test('TC-S3-SH-UI-001 guest can publish only publicly; Unlisted is disabled with a sign-in hint', async ({ page, catalog }) => {
  await openBuilder(page, catalog);
  await expect(page.getByRole('radio', { name: /Unlisted/ })).toBeDisabled();
  await expect(page.getByRole('radio', { name: /Public/ })).toBeChecked();
  await expect(page.locator('#visibility-hint')).toBeVisible();
  await page.getByRole('button', { name: 'Publish Quiz', exact: true }).click();
  await expect(page).toHaveURL(/quiz\.html\?id=\d+&published=1$/);
  await expect(page.locator('#share-link')).toHaveValue(/quiz\.html\?id=\d+$/);
  await expect(page.locator('#owner-controls')).toBeHidden();
});

test('TC-S3-SH-UI-002 unlisted quiz is shared by link, playable by a guest, and absent from Browse', async ({ page, browser, catalog }) => {
  await signUp(page);
  const link = await publishUnlisted(page, catalog);
  await page.getByRole('button', { name: 'Copy link', exact: true }).click();
  await expect(page.locator('#share-status')).toHaveText(/Link copied\.|Press Ctrl\+C/);

  const guestContext = await browser.newContext();
  const guest = await guestContext.newPage();
  await guest.goto(link);
  await expect(guest.locator('#quiz-title')).toHaveText('UI Created Quiz');
  await expect(guest.locator('#owner-controls')).toBeHidden();
  await guest.getByRole('button', { name: 'Start Quiz', exact: true }).click();
  await guest.getByRole('radio', { name: 'Paris', exact: true }).check();
  await guest.getByRole('button', { name: 'Submit Answer', exact: true }).click();
  await expect(guest.locator('#feedback')).toContainText('Correct');

  await guest.goto('/browse.html');
  await expect(guest.locator('#quiz-grid')).toContainText('UI Mixed Trivia');
  await expect(guest.locator('#quiz-grid')).not.toContainText('UI Created Quiz');
  await guestContext.close();
});

test('TC-S3-SH-UI-003 owner resets the link (old link stops working) and makes the quiz public', async ({ page, browser, catalog }) => {
  await signUp(page);
  const oldLink = await publishUnlisted(page, catalog);
  await page.getByRole('button', { name: 'Reset link', exact: true }).click();
  await expect(page.locator('#share-status')).toHaveText('New link created. The old link no longer works.');
  const newLink = await page.locator('#share-link').inputValue();
  expect(newLink).not.toBe(oldLink);

  const guestContext = await browser.newContext();
  const guest = await guestContext.newPage();
  await guest.goto(oldLink);
  await expect(guest.locator('#error-message')).toContainText("This share link doesn't work");
  await guest.goto(newLink);
  await expect(guest.locator('#quiz-title')).toHaveText('UI Created Quiz');

  await page.getByLabel('Who can see this quiz?').selectOption('PUBLIC');
  await expect(page.locator('#share-status')).toHaveText('Public: listed in Browse for everyone.');
  await expect(page.locator('#share-link')).toHaveValue(/quiz\.html\?id=\d+$/);
  await guest.goto('/browse.html');
  await expect(guest.locator('#quiz-grid')).toContainText('UI Created Quiz');
  await guestContext.close();
});

test('TC-S3-SH-UI-004 My quizzes lists the owner\'s public and unlisted quizzes with share links', async ({ page, catalog }) => {
  await signUp(page);
  await publishUnlisted(page, catalog);
  await page.getByRole('link', { name: 'My quizzes', exact: true }).click();
  const card = page.locator('#my-quizzes article', { hasText: 'UI Created Quiz' });
  await expect(card).toContainText('Unlisted');
  await expect(card.getByRole('textbox')).toHaveValue(/quiz\.html\?share=/);
  await expect(page.locator('#my-quizzes')).not.toContainText('UI Mixed Trivia'); // created by a guest fixture
});
