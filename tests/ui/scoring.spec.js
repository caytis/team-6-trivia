const { test, expect, startMixed } = require('./fixtures');

// Real browser submissions and saved results must agree even when question
// display points differ from the scoring rule: +1 for a correct answer, 0 for a wrong one
// (Sprint 3; wrong answers were -1 before).
for (const scenario of [
  { id: 'TC-S3-SC-001', name: 'mixed', answers: ['Paris', 'True', 'zero'], awards: [10, 0, 30], score: 40 },
  { id: 'TC-S3-SC-002', name: 'all correct', answers: ['Paris', 'False', 'zero'], awards: [10, 20, 30], score: 60 },
  { id: 'TC-S3-SC-003', name: 'all wrong', answers: ['Rome', 'True', '100'], awards: [0, 0, 0], score: 0 },
  { id: 'TC-S3-SC-004', name: 'mostly wrong', answers: ['Rome', 'True', 'zero'], awards: [0, 0, 30], score: 30 },
]) {
  test(`${scenario.id} TRIVIA-62 ${scenario.name} results and review match saved signed awards`, async ({ page, catalog }) => {
    await startMixed(page, catalog);
    for (let index = 0; index < scenario.answers.length; index++) {
      const answer = scenario.answers[index];
      if (index < 2) await page.getByRole('radio', { name: answer, exact: true }).check();
      else await page.getByRole('textbox', { name: 'Your answer', exact: true }).fill(answer);
      await page.getByRole('button', { name: 'Submit Answer', exact: true }).click();
      const next = page.getByRole('button', { name: index === 2 ? 'See Results' : 'Next Question', exact: true });
      await expect(next).toBeVisible();
      if (index < 2) await next.click();
    }
    const completion = page.waitForResponse(response => /\/quiz-attempts\/\d+\/complete\/$/.test(response.url()));
    await page.getByRole('button', { name: 'See Results', exact: true }).click();
    const completed = await completion;
    expect(completed.ok()).toBeTruthy();
    const saved = await completed.json();
    const resultResponse = await page.request.get(`/api/quiz-attempts/${saved.id}/result/`);
    expect(resultResponse.ok()).toBeTruthy();
    const result = await resultResponse.json();
    expect(result.score).toBe(scenario.score);
    expect(result.responses.map(row => row.points_awarded)).toEqual(scenario.awards);
    await expect(page.locator('#results-score')).toHaveText(`${result.score} / 60`);
    for (const [index, award] of scenario.awards.entries()) {
      await expect(page.locator('#results-review li').nth(index)).toContainText(
        `${award > 0 ? '✓ +' : '✕ '}${award} pts`);
    }
  });
}

test('TC-S3-SC-005 TRIVIA-62 intro maximum uses the attainable server score', async ({ page, catalog }) => {
  await page.goto(`/quiz.html?id=${catalog.mixed.id}`);
  await expect(page.locator('#quiz-stats')).toHaveText('3 questions · 60 points possible · No time limit');
});

test('TC-S3-SC-006 TRIVIA-62 unanswered timeout results retain zero awards', async ({ page, catalog, request }) => {
  expect((await request.patch(`/api/quizzes/${catalog.mixed.id}/`, { data: { time_limit_seconds: 1 } })).ok()).toBeTruthy();
  const completion = page.waitForResponse(response => /\/quiz-attempts\/\d+\/complete\/$/.test(response.url()));
  await startMixed(page, catalog);
  const completed = await completion;
  expect(completed.ok()).toBeTruthy();
  const saved = await completed.json();
  const result = await (await page.request.get(`/api/quiz-attempts/${saved.id}/result/`)).json();
  expect(result.score).toBe(0);
  expect(result.responses.map(row => row.points_awarded)).toEqual([0, 0, 0]);
  await expect(page.locator('#results-score')).toHaveText('0 / 60');
  await expect(page.locator('#results-review li')).toHaveCount(3);
  for (const row of await page.locator('#results-review li').all()) await expect(row).toContainText('– 0 pts');
});
