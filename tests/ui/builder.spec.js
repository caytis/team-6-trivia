const { test, expect, openBuilder } = require('./fixtures');

test('TC-S2-UI-007 builder publishes all three question types and a new category', async ({ page, catalog, request }) => {
  await openBuilder(page, catalog);
  await page.getByLabel('Category', { exact: true }).selectOption('__new__');
  await page.getByLabel('New category name', { exact: true }).fill('UI New Category');
  await page.getByRole('button', { name: '+ True / False Question', exact: true }).click();
  const second = page.locator('#questions section').nth(1);
  await second.getByLabel('Statement', { exact: true }).fill('The Earth is flat.');
  await second.getByRole('radio', { name: 'False', exact: true }).check();
  await second.getByLabel('Points', { exact: true }).fill('20');
  await page.getByRole('button', { name: '+ Fill in the Blank', exact: true }).click();
  const third = page.locator('#questions section').nth(2);
  await third.getByLabel('Sentence', { exact: true }).fill('Water freezes at ___ degrees Celsius.');
  await third.getByPlaceholder('e.g. Paris', { exact: true }).fill('0');
  await third.getByRole('button', { name: '+ Add another accepted answer', exact: true }).click();
  await third.getByPlaceholder('Another accepted answer', { exact: true }).fill('zero');
  await third.getByLabel('Points', { exact: true }).fill('30');
  await expect(page.locator('#question-summary')).toHaveText('3 questions · 60 points');
  await page.getByRole('button', { name: 'Publish Quiz', exact: true }).click();
  await expect(page).toHaveURL(/quiz.html\?id=\d+&published=1$/);
  await expect(page.locator('#quiz-title')).toHaveText('UI Created Quiz');
  await expect(page.locator('#quiz-category')).toHaveText('UI New Category');
  const id = new URL(page.url()).searchParams.get('id');
  const response = await request.get(`/api/quizzes/${id}/play/`);
  expect(response.ok()).toBeTruthy();
  const data = await response.json();
  expect(data.questions.map(q => q.question_type)).toEqual(['MULTIPLE_CHOICE', 'TRUE_FALSE', 'FILL_IN_THE_BLANK']);
  expect(data.questions.map(q => q.points)).toEqual([10, 20, 30]);
  await page.reload();
  await expect(page.locator('#quiz-title')).toHaveText('UI Created Quiz');
});

test('TC-S2-UI-008 blank builder validates required fields without posting', async ({ page, catalog }) => {
  const posts = [];
  page.on('request', r => { if (r.method() === 'POST') posts.push(r.url()); });
  await page.goto('/create.html');
  await page.getByRole('button', { name: 'Publish Quiz', exact: true }).click();
  await expect(page.getByRole('alert')).toContainText('Give your quiz a title.');
  await expect(page.getByRole('alert')).toContainText('Choose a category.');
  await expect(page.getByRole('alert')).toContainText('enter the question text.');
  expect(posts).toEqual([]);
});

test('TC-S2-UI-009 builder requires a correct nonblank multiple-choice option', async ({ page, catalog }) => {
  const question = await openBuilder(page, catalog);
  await question.getByPlaceholder('Option 1', { exact: true }).fill('');
  await page.getByRole('button', { name: 'Publish Quiz', exact: true }).click();
  await expect(page.getByRole('alert')).toContainText("the correct option can't be blank.");
  await expect(page.getByRole('alert')).toContainText('add at least 2 options.');
});

test('TC-S2-UI-010 builder preserves question contents when reordered and removed', async ({ page, catalog }) => {
  await openBuilder(page, catalog);
  await page.getByRole('button', { name: '+ True / False Question', exact: true }).click();
  await page.getByLabel('Statement', { exact: true }).fill('Second question');
  await page.getByRole('button', { name: 'Move up', exact: true }).nth(1).click();
  await expect(page.locator('#questions section').first().getByLabel('Statement', { exact: true })).toHaveValue('Second question');
  await expect(page.locator('#questions section').nth(1).getByLabel('Question', { exact: true })).toHaveValue('Capital of France?');
  await page.locator('#questions section').first().getByRole('button', { name: 'Remove', exact: true }).click();
  await expect(page.locator('#questions section')).toHaveCount(1);
  await expect(page.getByPlaceholder('Option 1', { exact: true })).toHaveValue('Paris');
  await expect(page.getByRole('button', { name: 'Move up', exact: true })).toBeDisabled();
});

test('TC-S2-UI-011 builder limits multiple-choice options to two through six', async ({ page, catalog }) => {
  const question = await openBuilder(page, catalog);
  await question.getByRole('button', { name: '+ Add option', exact: true }).click();
  await question.getByRole('button', { name: '+ Add option', exact: true }).click();
  await expect(question.getByRole('radio')).toHaveCount(6);
  await expect(question.getByRole('button', { name: '+ Add option', exact: true })).toHaveCount(0);
  for (let i = 0; i < 4; i++) await question.getByRole('button', { name: 'Remove option', exact: true }).last().click();
  await expect(question.getByRole('radio')).toHaveCount(2);
  await expect(question.getByRole('button', { name: 'Remove option', exact: true })).toHaveCount(0);
});

test('TC-S2-UI-012 builder rejects missing or multiple blank markers', async ({ page, catalog }) => {
  await openBuilder(page, catalog);
  await page.getByRole('button', { name: '+ Fill in the Blank', exact: true }).click();
  await page.getByLabel('Sentence', { exact: true }).fill('No marker');
  await page.getByRole('button', { name: 'Publish Quiz', exact: true }).click();
  await expect(page.getByRole('alert')).toContainText('add a blank (___)');
  await expect(page.getByRole('alert')).toContainText('add at least one accepted answer.');
  await page.getByLabel('Sentence', { exact: true }).fill('___ and ___');
  await page.getByRole('button', { name: 'Publish Quiz', exact: true }).click();
  await expect(page.getByRole('alert')).toContainText('use only one blank');
});

test('TC-S2-UI-013 server validation error preserves builder values and permits retry', async ({ page, catalog }) => {
  await openBuilder(page, catalog);
  await page.route('**/api/quizzes/build/', route => route.fulfill({ status: 400, json: { title: ['Rejected test title.'] } }), { times: 1 });
  await page.getByRole('button', { name: 'Publish Quiz', exact: true }).click();
  await expect(page.getByRole('alert')).toContainText('title: Rejected test title.');
  await expect(page.getByLabel('Title', { exact: true })).toHaveValue('UI Created Quiz');
  await expect(page.getByRole('button', { name: 'Publish Quiz', exact: true })).toBeEnabled();
  await page.getByRole('button', { name: 'Publish Quiz', exact: true }).click();
  await expect(page).toHaveURL(/quiz.html\?id=\d+&published=1$/);
});

test('TC-S2-UI-014 category loading failure still allows a new category', async ({ page, catalog }) => {
  await page.route('**/api/categories/', route => route.fulfill({ status: 503, json: {} }));
  await page.goto('/create.html');
  await expect(page.locator('#category')).toContainText("Couldn't load categories");
  await page.locator('#category').selectOption('__new__');
  await expect(page.getByLabel('New category name', { exact: true })).toBeVisible();
});

test('TC-S2-UI-022 builder rejects zero points and an unselected true-false answer', async ({ page, catalog }) => {
  const first = await openBuilder(page, catalog);
  await first.getByLabel('Points', { exact: true }).fill('0');
  await page.getByRole('button', { name: '+ True / False Question', exact: true }).click();
  await page.getByLabel('Statement', { exact: true }).fill('A statement');
  await page.getByRole('button', { name: 'Publish Quiz', exact: true }).click();
  await expect(page.getByRole('alert')).toContainText('points must be at least 1.');
  await expect(page.getByRole('alert')).toContainText('choose True or False as the correct answer.');
});

test('TC-S2-UI-023 accepted-answer controls enforce one through five entries', async ({ page, catalog }) => {
  await openBuilder(page, catalog);
  await page.getByRole('button', { name: '+ Fill in the Blank', exact: true }).click();
  const question = page.locator('#questions section').nth(1);
  for (let i = 0; i < 4; i++) await question.getByRole('button', { name: '+ Add another accepted answer', exact: true }).click();
  await expect(question.locator('[data-field="accepted_answer"]')).toHaveCount(5);
  await expect(question.getByRole('button', { name: '+ Add another accepted answer', exact: true })).toHaveCount(0);
  for (let i = 0; i < 4; i++) await question.getByRole('button', { name: 'Remove answer', exact: true }).last().click();
  await expect(question.locator('[data-field="accepted_answer"]')).toHaveCount(1);
  await expect(question.getByRole('button', { name: 'Remove answer', exact: true })).toHaveCount(0);
});

test('TC-S2-UI-024 failed publish preserves data and allows successful retry', async ({ page, catalog }) => {
  await openBuilder(page, catalog);
  await page.route('**/api/quizzes/build/', route => route.abort(), { times: 1 });
  await page.getByRole('button', { name: 'Publish Quiz', exact: true }).click();
  await expect(page.getByRole('alert')).toContainText("Couldn't save the quiz.");
  await expect(page.getByPlaceholder('Option 1', { exact: true })).toHaveValue('Paris');
  await page.getByRole('button', { name: 'Publish Quiz', exact: true }).click();
  await expect(page).toHaveURL(/quiz.html\?id=\d+&published=1$/);
});
