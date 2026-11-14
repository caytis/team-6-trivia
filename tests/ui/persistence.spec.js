// Actual browser play, disk persistence and application process restart.
const { test, expect } = require('./fixtures');
const { spawn } = require('node:child_process');
const { mkdtemp, rm } = require('node:fs/promises');
const { tmpdir } = require('node:os');
const { join } = require('node:path');

test('TC-SAVE-UI-004 completed browser result survives application process restart with same file database', async ({ browser }) => {
  test.setTimeout(60000);
  const folder = await mkdtemp(join(tmpdir(), 'trivia-restart-'));
  let process;
  let logs = '';
  async function start() {
    process = spawn(global.process.env.UI_TEST_PYTHON || 'python', ['tools/ui_tests/restart_server.py'], {
      env: { ...global.process.env, TRIVIA_UI_TEST_DB: join(folder, 'restart.sqlite3') },
      stdio: ['ignore', 'pipe', 'pipe'],
    });
    process.stdout.on('data', data => { logs += data; });
    process.stderr.on('data', data => { logs += data; });
    for (let i = 0; i < 100; i++) {
      if (process.exitCode !== null) throw new Error(logs);
      try { if ((await fetch('http://127.0.0.1:8766/api/categories/')).ok) return; } catch {}
      await new Promise(resolve => setTimeout(resolve, 100));
    }
    throw new Error(`Restart server not ready: ${logs}`);
  }
  async function stop() {
    if (process && process.exitCode === null) {
      const ended = new Promise(resolve => process.once('exit', resolve));
      process.kill('SIGTERM');
      await ended;
    }
  }
  const context = await browser.newContext({ baseURL: 'http://127.0.0.1:8766' });
  try {
    await start();
    const page = await context.newPage();
    await page.goto('/register.html');
    for (const [label, value] of [['Username', 'restartplayer'], ['Email', 'restart@example.com'], ['Password', 'Sturdy-pass-92'], ['Confirm password', 'Sturdy-pass-92']]) {
      await page.getByLabel(label, { exact: true }).fill(value);
    }
    await page.getByRole('button', { name: 'Create account', exact: true }).click();
    await expect(page.locator('#nav-username')).toBeVisible();
    const result = await page.evaluate(async () => api.createQuiz({ title: 'Restart fixture', new_category_name: 'Persistence', questions: [{text: 'Sky is blue.', question_type: 'TRUE_FALSE', correct_answer: true, points: 7}] }));
    await page.goto(`/quiz.html?id=${result.id}`);
    await page.locator('#start-btn').click();
    await page.getByRole('radio', { name: 'True', exact: true }).check();
    await page.locator('#submit-btn').click();
    await page.locator('#next-btn').click();
    await expect(page.getByText('Result saved.', { exact: false })).toBeVisible();
    const url = page.url();
    await stop();
    await start();
    await page.goto('/history.html');
    await expect(page.locator('#history-list')).toContainText('Completed: 7 / 7');
    await page.goto(url);
    await expect(page.locator('#results-score')).toHaveText('7 / 7');
    await expect(page.locator('#results-review li')).toContainText('Sky is blue.');
    await expect(page.locator('#results-review li')).toContainText('true');
  } finally {
    await stop();
    await context.close();
    await rm(folder, { recursive: true, force: true });
  }
});
