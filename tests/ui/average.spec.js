// User story: see the average quiz score with my score to compare with others (SRS-G-012).
const { test, expect, startMixed } = require('./fixtures');

async function playMixed(page, answers) {
  for (let index = 0; index < answers.length; index++) {
    if (index < 2) await page.getByRole('radio', { name: answers[index], exact: true }).check();
    else await page.getByRole('textbox', { name: 'Your answer', exact: true }).fill(answers[index]);
    await page.getByRole('button', { name: 'Submit Answer', exact: true }).click();
    await page.getByRole('button', { name: index === 2 ? 'See Results' : 'Next Question', exact: true }).click();
  }
}

test('TC-S3-AVG-UI-001 first finisher sees their score as the average; a later player sees how they compare', async ({ page, catalog }) => {
  await startMixed(page, catalog);
  await playMixed(page, ['Paris', 'False', 'zero']); // all correct: +3
  await expect(page.locator('#results-score')).toHaveText('60 / 60');
  await expect(page.locator('#results-average-line')).toHaveText(
    "Average score: 60.0 (you're the first to finish this quiz)");

  await page.getByRole('button', { name: 'Play Again', exact: true }).click();
  await playMixed(page, ['Rome', 'True', '100']); // all wrong: 0
  await expect(page.locator('#results-score')).toHaveText('0 / 60');
  await expect(page.locator('#results-average-line')).toHaveText('Average score: 30.0 across 2 completed attempts');
  await expect(page.locator('#results-average-compare')).toHaveText('You scored 30.0 below the average.');
});

test('TC-S3-AVG-UI-002 results still show when the average cannot be loaded', async ({ page, catalog }) => {
  await page.route('**/api/quiz-attempts/*/complete/', route => route.fulfill({ status: 503, json: {} }));
  await startMixed(page, catalog);
  await playMixed(page, ['Paris', 'False', 'zero']);
  await expect(page.locator('#results-score')).toHaveText('60 / 60');
  await expect(page.locator('#results-average-line')).toHaveText("The average score isn't available right now.");
});
