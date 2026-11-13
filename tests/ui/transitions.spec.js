const { test, expect, startMixed, openBuilder } = require('./fixtures');

const CHECK_URL = '**/api/quiz-responses/';
const BUILD_URL = '**/api/quizzes/build/';

// Holds a request until release() is called, so the page stays in Checking or Publishing.
function gate() {
  let release;
  const open = new Promise(resolve => { release = resolve; });
  return { open, release };
}

const submitButton = page => page.getByRole('button', { name: 'Submit Answer', exact: true });
const nextButton = page => page.getByRole('button', { name: 'Next Question', exact: true });

test('TC-S2-ST-001 answers are locked while checking and a second submit sends no second request', async ({ page, catalog }) => {
  await startMixed(page, catalog);
  const held = gate();
  let checkRequests = 0;
  await page.route(CHECK_URL, async route => {
    checkRequests += 1;
    await held.open;
    await route.continue();
  });
  await page.getByRole('radio', { name: 'Paris', exact: true }).check();
  await submitButton(page).click();
  // Checking state: the button is renamed and disabled, and every option is locked.
  const checking = page.getByRole('button', { name: 'Checking...', exact: true });
  await expect(checking).toBeDisabled();
  await expect(page.getByRole('radio', { name: 'Paris', exact: true })).toBeDisabled();
  await expect(page.getByRole('radio', { name: 'Rome', exact: true })).toBeDisabled();
  // A forced click on the disabled button must not send a second request.
  await checking.click({ force: true });
  held.release();
  await expect(page.getByRole('status')).toHaveText('Correct! +1 point');
  expect(checkRequests).toBe(1);
  await expect(submitButton(page)).toBeHidden();
  await expect(nextButton(page)).toBeVisible();
});

test('TC-S2-ST-002 the next question starts with nothing selected and Submit disabled', async ({ page, catalog }) => {
  await startMixed(page, catalog);
  await page.getByRole('radio', { name: 'Paris', exact: true }).check();
  await submitButton(page).click();
  await expect(page.getByRole('status')).toHaveText('Correct! +1 point');
  await nextButton(page).click();
  await expect(page.locator('#progress-label')).toHaveText('Question 2 of 3');
  await expect(page.getByRole('radio', { name: 'True', exact: true })).not.toBeChecked();
  await expect(page.getByRole('radio', { name: 'False', exact: true })).not.toBeChecked();
  await expect(submitButton(page)).toBeDisabled();
  await page.getByRole('radio', { name: 'False', exact: true }).check();
  await expect(submitButton(page)).toBeEnabled();
});

test('TC-S2-ST-003 reloading during play discards progress and returns to the intro', async ({ page, catalog }) => {
  await startMixed(page, catalog);
  await page.getByRole('radio', { name: 'Paris', exact: true }).check();
  await submitButton(page).click();
  await expect(page.getByRole('status')).toHaveText('Correct! +1 point');
  await nextButton(page).click();
  await expect(page.locator('#progress-label')).toHaveText('Question 2 of 3');
  await page.reload();
  await expect(page.locator('#intro-view')).toBeVisible();
  await expect(page.locator('#question-view')).toBeHidden();
  await expect(page.locator('#quiz-title')).toHaveText(catalog.mixed.title);
  await page.getByRole('button', { name: 'Start Quiz', exact: true }).click();
  await expect(page.locator('#progress-label')).toHaveText('Question 1 of 3');
  await expect(page.getByRole('radio', { name: 'Paris', exact: true })).not.toBeChecked();
  await expect(submitButton(page)).toBeDisabled();
});

test('TC-S2-ST-004 a second Publish while saving creates only one quiz', async ({ page, catalog, request }) => {
  await openBuilder(page, catalog);
  const held = gate();
  let saveRequests = 0;
  await page.route(BUILD_URL, async route => {
    if (route.request().method() === 'POST') saveRequests += 1;
    await held.open;
    await route.continue();
  });
  const publish = page.getByRole('button', { name: 'Publish Quiz', exact: true });
  await publish.click();
  await publish.click({ force: true, timeout: 2000 }).catch(() => {});
  held.release();
  await expect(page).toHaveURL(/quiz.html\?id=\d+&published=1$/);
  expect(saveRequests).toBe(1);
  const body = await (await request.get('/api/quizzes/')).json();
  const quizzes = Array.isArray(body) ? body : body.results;
  expect(quizzes.filter(q => q.title === 'UI Created Quiz')).toHaveLength(1);
});

test('TC-S2-ST-005 after feedback the answer is final: options stay locked and Submit is gone', async ({ page, catalog }) => {
  await startMixed(page, catalog);
  await page.getByRole('radio', { name: 'Rome', exact: true }).check();
  await submitButton(page).click();
  await expect(page.getByRole('status')).toContainText('Incorrect.');
  await expect(page.getByRole('radio', { name: 'Paris', exact: true })).toBeDisabled();
  await expect(page.getByRole('radio', { name: 'Rome', exact: true })).toBeDisabled();
  await expect(page.getByRole('radio', { name: 'Rome', exact: true })).toBeChecked();
  await expect(submitButton(page)).toBeHidden();
  await expect(nextButton(page)).toBeVisible();
});
