const { test: base, expect } = require('@playwright/test');

const mixedQuestions = () => [
  { text: 'Capital of France?', question_type: 'MULTIPLE_CHOICE', points: 10,
    options: ['Paris', 'Rome'], correct_index: 0 },
  { text: 'The Earth is flat.', question_type: 'TRUE_FALSE', points: 20, correct_answer: false },
  { text: 'Water freezes at ___ degrees Celsius.', question_type: 'FILL_IN_THE_BLANK',
    points: 30, accepted_answers: ['0', 'zero'] },
];

const test = base.extend({
  catalog: async ({ request }, use) => {
    // Each test owns its data; cleanup includes categories created through the UI.
    const create = async (path, data) => {
      const response = await request.post(`/api/${path}/`, { data });
      expect(response.ok(), await response.text()).toBeTruthy();
      return response.json();
    };
    const science = await create('categories', { name: 'UI Science', description: 'UI test science' });
    const geography = await create('categories', { name: 'UI Geography', description: 'UI test geography' });
    const mixed = await create('quizzes/build', { title: 'UI Mixed Trivia',
      description: 'Capitals and everyday science', category: science.id, questions: mixedQuestions() });
    const other = await create('quizzes/build', { title: 'UI World Capitals',
      description: 'Travel knowledge', category: geography.id, questions: [mixedQuestions()[0]] });
    await use({ science, geography, mixed, other });
    // This API context is hard-coded by the config to the disposable server.
    const response = await request.get('/api/categories/');
    expect(response.ok()).toBeTruthy();
    for (const category of await response.json()) {
      expect((await request.delete(`/api/categories/${category.id}/`)).ok()).toBeTruthy();
    }
  },
});

async function openBuilder(page, catalog) {
  await page.goto('/create.html');
  await page.getByLabel('Title', { exact: true }).fill('UI Created Quiz');
  await page.getByLabel('Category', { exact: true }).selectOption(String(catalog.science.id));
  const question = page.locator('#questions section').first();
  await question.getByLabel('Question', { exact: true }).fill('Capital of France?');
  await question.getByPlaceholder('Option 1', { exact: true }).fill('Paris');
  await question.getByPlaceholder('Option 2', { exact: true }).fill('Rome');
  await question.getByRole('radio').first().check();
  return question;
}

async function startMixed(page, catalog) {
  await page.goto(`/quiz.html?id=${catalog.mixed.id}`);
  await page.getByRole('button', { name: 'Start Quiz', exact: true }).click();
}

module.exports = { test, expect, openBuilder, startMixed };
