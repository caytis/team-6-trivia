const { test, expect, startMixed } = require('./fixtures');

test('TC-S2-UI-015 guest plays mixed quiz with feedback, review, scoring and replay', async ({ page, catalog }) => {
  await startMixed(page, catalog);
  await expect(page.locator('#progress-label')).toHaveText('Question 1 of 3');
  await expect(page.locator('#progress-bar')).toHaveAttribute('style', 'width: 33%;');
  await expect(page.getByRole('button', { name: 'Submit Answer', exact: true })).toBeDisabled();
  await page.getByRole('radio', { name: 'Paris', exact: true }).check();
  await page.getByRole('button', { name: 'Submit Answer', exact: true }).click();
  await expect(page.locator('#feedback')).toHaveText('Correct! +10 points');
  await expect(page.getByRole('radio', { name: 'Paris', exact: true })).toBeDisabled();
  await page.getByRole('button', { name: 'Next Question', exact: true }).click();
  await expect(page.locator('#progress-label')).toHaveText('Question 2 of 3');
  await page.getByRole('radio', { name: 'True', exact: true }).check();
  await page.getByRole('button', { name: 'Submit Answer', exact: true }).click();
  await expect(page.locator('#feedback')).toHaveText('Incorrect. The correct answer was "False".');
  await page.getByRole('button', { name: 'Next Question', exact: true }).click();
  await expect(page.locator('#progress-percent')).toHaveText('100%');
  await page.getByRole('textbox', { name: 'Your answer', exact: true }).fill('  ZERO  ');
  await expect(page.locator('#blank-preview')).toHaveText('ZERO');
  await page.getByRole('button', { name: 'Submit Answer', exact: true }).click();
  await expect(page.locator('#feedback')).toHaveText('Correct! +30 points');
  await page.getByRole('button', { name: 'See Results', exact: true }).click();
  await expect(page.locator('#results-score')).toHaveText('40 / 60'); // +1, 0, +1
  await expect(page.locator('#results-summary')).toHaveText('You answered 2 of 3 correctly (67%).');
  await expect(page.locator('#results-review li')).toHaveCount(3);
  await expect(page.locator('#results-review li').nth(1)).toContainText('Correct answer');
  await expect(page.locator('#results-review li').nth(1)).toContainText('False');
  await expect(page.locator('#review-tally')).toHaveText('2 right · 1 wrong');
  await page.getByRole('button', { name: 'Play Again', exact: true }).click();
  await expect(page.locator('#progress-label')).toHaveText('Question 1 of 3');
  await expect(page.getByRole('radio', { name: 'Paris', exact: true })).not.toBeChecked();
  await page.getByRole('radio', { name: 'Rome', exact: true }).check();
  await page.getByRole('button', { name: 'Submit Answer', exact: true }).click();
  await expect(page.locator('#feedback')).toContainText('Incorrect.');
  await page.getByRole('button', { name: 'Next Question', exact: true }).click();
  await page.getByRole('radio', { name: 'True', exact: true }).check();
  await page.getByRole('button', { name: 'Submit Answer', exact: true }).click();
  await page.getByRole('button', { name: 'Next Question', exact: true }).click();
  await page.getByRole('textbox', { name: 'Your answer', exact: true }).fill('100');
  await page.getByRole('button', { name: 'Submit Answer', exact: true }).click();
  await expect(page.locator('#feedback')).toContainText('0 / zero');
  await page.getByRole('button', { name: 'See Results', exact: true }).click();
  await expect(page.locator('#results-score')).toHaveText('0 / 60');
  await expect(page.locator('#results-review li')).toHaveCount(3);
});

test('TC-S2-UI-016 answer request failure unlocks selection and can retry once', async ({ page, catalog }) => {
  await startMixed(page, catalog);
  await page.route('**/api/quiz-responses/', route => route.fulfill({ status: 503, json: {} }), { times: 1 });
  await page.getByRole('radio', { name: 'Paris', exact: true }).check();
  await page.getByRole('button', { name: 'Submit Answer', exact: true }).click();
  await expect(page.locator('#feedback')).toHaveText("Couldn't check your answer. Please try again.");
  await expect(page.getByRole('radio', { name: 'Paris', exact: true })).toBeEnabled();
  await expect(page.getByRole('button', { name: 'Submit Answer', exact: true })).toBeEnabled();
  await page.getByRole('button', { name: 'Submit Answer', exact: true }).click();
  await expect(page.locator('#feedback')).toHaveText('Correct! +10 points');
});

test('TC-S2-UI-017 missing and nonexistent quiz IDs show helpful errors', async ({ page, catalog }) => {
  await page.goto('/quiz.html');
  await expect(page.locator('#error-message')).toHaveText('No quiz was selected.');
  await page.goto('/quiz.html?id=2147483647');
  await expect(page.locator('#error-message')).toHaveText("That quiz doesn't exist, or it is only available through its share link.");
  await page.locator('#error-view').getByRole('link', { name: 'Browse Quizzes', exact: true }).click();
  await expect(page).toHaveURL(/browse.html$/);
});

test('TC-S2-UI-018 quiz loading state transitions to a network error', async ({ page, catalog }) => {
  let release;
  const gate = new Promise(resolve => { release = resolve; });
  await page.route('**/api/quizzes/*/play/', async route => { await gate; await route.fulfill({ status: 503, json: {} }); });
  await page.goto(`/quiz.html?id=${catalog.mixed.id}`);
  await expect(page.locator('#loading-view')).toBeVisible();
  release();
  await expect(page.locator('#error-message')).toHaveText("Couldn't load this quiz. Is the backend running?");
  await expect(page.locator('#loading-view')).toBeHidden();
});

test('TC-S2-UI-019 quiz with no questions cannot start', async ({ page, catalog, request }) => {
  const response = await request.post('/api/quizzes/', { data: { title: 'UI Empty Quiz', category: catalog.science.id } });
  expect(response.ok()).toBeTruthy();
  const quiz = await response.json();
  await page.goto(`/quiz.html?id=${quiz.id}`);
  await expect(page.getByRole('button', { name: 'This quiz has no questions yet', exact: true })).toBeDisabled();
});

test('TC-S2-UI-020 whitespace-only free response cannot submit', async ({ page, catalog }) => {
  await startMixed(page, catalog);
  for (const answer of ['Paris', 'False']) {
    await page.getByRole('radio', { name: answer, exact: true }).check();
    await page.getByRole('button', { name: 'Submit Answer', exact: true }).click();
    await page.getByRole('button', { name: 'Next Question', exact: true }).click();
  }
  await page.getByRole('textbox', { name: 'Your answer', exact: true }).fill('   ');
  await expect(page.getByRole('button', { name: 'Submit Answer', exact: true })).toBeDisabled();
});
