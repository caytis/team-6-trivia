const { test, expect } = require('@playwright/test');
const fs = require('node:fs/promises');
const path = require('node:path');
const root = path.resolve(__dirname, '../..');
const output = path.join(root, 'docs/user-manual/images');

// Mark controls in the live DOM only during capture; no application file changes.
async function capture(page, filename, marks, { element, fullPage = false } = {}) {
  const boxes = [];
  for (const [selector, number] of marks) {
    const target = page.locator(selector);
    await expect(target).toBeVisible();
    boxes.push({ box: await target.boundingBox(), number });
  }
  await page.evaluate(boxes => {
    const layer = document.createElement('div');
    layer.id = 'manual-annotations';
    layer.style.cssText = 'position:absolute;top:0;left:0;z-index:2147483647;pointer-events:none';
    for (const { box, number } of boxes) {
      const rect = document.createElement('div');
      rect.style.cssText = `position:absolute;left:${box.x + scrollX - 3}px;top:${box.y + scrollY - 3}px;width:${box.width + 6}px;height:${box.height + 6}px;border:3px solid #fbbf24;border-radius:6px;box-sizing:border-box`;
      const badge = document.createElement('span');
      badge.textContent = number;
      badge.style.cssText = 'position:absolute;left:-14px;top:-16px;background:#fbbf24;color:#111827;border:2px solid #111827;border-radius:50%;width:28px;height:28px;display:flex;align-items:center;justify-content:center;font:bold 16px Arial';
      rect.append(badge);layer.append(rect);
    }
    document.body.append(layer);
  }, boxes);
  if (element) await page.locator(element).screenshot({ path: path.join(output, filename) });
  else await page.screenshot({ path: path.join(output, filename), fullPage });
  await page.locator('#manual-annotations').evaluate(node => node.remove());
}

test('capture actual guest workflows for TRIVIA-13 user manual', async ({ page, request, browser }) => {
  await fs.mkdir(output, { recursive: true });
  const screenshots = [];
  const save = async (...args) => { await capture(page, ...args); screenshots.push(args[0]); };
  const category = await request.post('/api/categories/', { data: { name: 'Science', description: 'Science practice quizzes' } });
  expect(category.ok()).toBeTruthy();
  const categoryId = (await category.json()).id;
  const seed = await request.post('/api/quizzes/build/', { data: {
    title: 'World Capitals', description: 'A quick geography warm-up.', category: categoryId,
    questions: [{ text: 'What is the capital of France?', question_type: 'MULTIPLE_CHOICE', options: ['Paris', 'Rome'], correct_index: 0 }],
  } });
  expect(seed.ok()).toBeTruthy();

  await page.goto('/');
  await expect(page.locator('#featured-quizzes a')).toHaveCount(1);
  await save('01-home.png', [['nav a[href="browse.html"]', '1'], ['nav a[href="create.html"]', '2'], ['#featured-quizzes a', '3']]);
  await page.locator('nav a[href="browse.html"]').click();
  await expect(page.locator('#quiz-grid a')).toHaveCount(1);
  await page.locator('#search').fill('capital');
  await page.locator('#category').selectOption(String(categoryId));
  await save('02-browse.png', [['#search', '1'], ['#category', '2'], ['#quiz-grid a', '3']]);

  await page.locator('nav a[href="create.html"]').click();
  await page.getByRole('button', { name: 'Publish Quiz', exact: true }).click();
  await expect(page.getByRole('alert')).toContainText('Give your quiz a title.');
  await page.locator('#form-errors').scrollIntoViewIfNeeded();
  await save('10-validation.png', [['#form-errors', '1'], ['#publish-btn', '2']]);
  await page.goto('/create.html');
  await page.getByLabel('Title', { exact: true }).fill('World & Science Practice');
  await page.locator('#description').fill('Try three question types and review your answers.');
  await page.getByLabel('Category', { exact: true }).selectOption('__new__');
  await page.getByLabel('New category name', { exact: true }).fill('General Knowledge');
  await page.locator('#new-category-description').fill('Mixed-topic practice.');
  await page.evaluate(() => scrollTo(0, 0));
  await save('03-quiz-details.png', [['#title', '1'], ['#category', '2'], ['#new-category-fields', '3']]);

  const mc = page.locator('#questions section').first();
  await mc.getByLabel('Question', { exact: true }).fill('What is the capital of France?');
  await mc.getByPlaceholder('Option 1', { exact: true }).fill('Paris');
  await mc.getByPlaceholder('Option 2', { exact: true }).fill('Rome');
  await mc.getByRole('radio').first().check();
  await mc.scrollIntoViewIfNeeded();
  await save('04-multiple-choice.png', [['#q-text-1','1'], ['input[name="mc-1"][value="0"]','2'], ['#q-points-1','3']]);
  await page.getByRole('button', { name: '+ True / False Question', exact: true }).click();
  const tf = page.locator('#questions section').nth(1);
  await tf.getByLabel('Statement', { exact: true }).fill('The Earth is flat.');
  await tf.getByRole('radio', { name: 'False', exact: true }).check();
  await tf.getByLabel('Points', { exact: true }).fill('20');
  await tf.scrollIntoViewIfNeeded();
  await save('05-true-false.png', [['#q-text-2','1'], ['input[name="tf-2"][value="false"]','2'], ['#q-points-2','3']]);
  await page.getByRole('button', { name: '+ Fill in the Blank', exact: true }).click();
  const blank = page.locator('#questions section').nth(2);
  await blank.getByLabel('Sentence', { exact: true }).fill('Water freezes at ___ degrees Celsius.');
  await blank.getByPlaceholder('e.g. Paris', { exact: true }).fill('0');
  await blank.getByRole('button', { name: '+ Add another accepted answer', exact: true }).click();
  await blank.getByPlaceholder('Another accepted answer', { exact: true }).fill('zero');
  await blank.getByLabel('Points', { exact: true }).fill('30');
  await blank.scrollIntoViewIfNeeded();
  await save('06-fill-blank.png', [['#q-text-3','1'], ['[data-field="accepted_answer"][data-a="0"]','2'], ['#q-points-3','3']]);
  await page.getByRole('button', { name: 'Publish Quiz', exact: true }).click();
  await expect(page).toHaveURL(/quiz.html\?id=\d+$/);
  await expect(page.locator('#quiz-stats')).toHaveText('3 questions · 60 points possible');
  await save('07-quiz-intro.png', [['#quiz-title','1'], ['#quiz-stats','2'], ['#start-btn','3']]);
  await page.reload();
  await expect(page.locator('#quiz-title')).toHaveText('World & Science Practice');
  await page.getByRole('button', { name: 'Start Quiz', exact: true }).click();
  await page.getByRole('radio', { name: 'Paris', exact: true }).check();
  await save('08-answer-question.png', [['#progress-label','1'], ['#options','2'], ['#submit-btn','3']]);
  await page.getByRole('button', { name: 'Submit Answer', exact: true }).click();
  await expect(page.getByRole('status')).toHaveText('Correct! +10 points');
  await page.getByRole('button', { name: 'Next Question', exact: true }).click();
  await page.getByRole('radio', { name: 'True', exact: true }).check();
  await page.getByRole('button', { name: 'Submit Answer', exact: true }).click();
  await expect(page.getByRole('status')).toHaveText('Incorrect. The correct answer was "False".');
  await save('09-feedback.png', [['#feedback','1'], ['#next-btn','2']]);
  await page.getByRole('button', { name: 'Next Question', exact: true }).click();
  await page.getByRole('textbox', { name: 'Your answer', exact: true }).fill('zero');
  await page.getByRole('button', { name: 'Submit Answer', exact: true }).click();
  await expect(page.getByRole('status')).toHaveText('Correct! +30 points');
  await page.getByRole('button', { name: 'See Results', exact: true }).click();
  await expect(page.locator('#results-score')).toHaveText('40 / 60');
  await expect(page.locator('#results-review li')).toHaveCount(3);
  await save('11-results.png', [['#results-score','1'], ['#play-again-btn','2'], ['#results-review','3']], { fullPage: true });
  await fs.writeFile(path.join(root, 'docs/user-manual/capture-evidence.json'), JSON.stringify({
    capturedAtUTC: new Date().toISOString(), browser: 'Chromium', browserVersion: browser.version(),
    viewport: { width:1280, height:900 }, database:'Disposable SQLite via tools/ui_tests/server.py',
    source:'Actual frontend and Django REST APIs; no mocked API responses',
    annotations:'Numbered yellow outlines added to live DOM for screenshots only; application source unchanged',
    screenshots, verified:['home/browse navigation and filtering','build all 3 question types/new category','saved quiz reload','guest feedback/results 40/60'],
    limitations:['Docker/MySQL startup not independently exercised in this capture','teammate walkthrough pending'],
  }, null, 2)+'\n');
});
