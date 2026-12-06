// Sprint 4: per-quiz leaderboard (TRIVIA-43 follow-up) and Play again from History, through the browser.
const { test, expect } = require('./fixtures');

const PASSWORD = 'Sturdy-pass-92';
let counter = 0;
const unique = () => `l${Date.now().toString(36)}${(counter += 1)}`;
const ALL_RIGHT = { MULTIPLE_CHOICE: 'Paris', TRUE_FALSE: 'false', FILL_IN_THE_BLANK: 'zero' };
const ALL_WRONG = { MULTIPLE_CHOICE: 'Rome', TRUE_FALSE: 'true', FILL_IN_THE_BLANK: 'nope' };
const TWO_RIGHT = { MULTIPLE_CHOICE: 'Paris', TRUE_FALSE: 'false', FILL_IN_THE_BLANK: 'nope' };
const ONE_RIGHT = { MULTIPLE_CHOICE: 'Paris', TRUE_FALSE: 'true', FILL_IN_THE_BLANK: 'nope' };

async function csrf(request) {
  const { csrfToken } = await (await request.get('/api/auth/csrf/')).json();
  return { 'X-CSRFToken': csrfToken };
}

// Registers through the API on any request context (page.request or a standalone one).
async function registerApi(request, name, displayName = '') {
  const headers = await csrf(request);
  const response = await request.post('/api/auth/register/', {
    headers, data: { username: name, email: `${name}@example.com`, password: PASSWORD, password_confirm: PASSWORD },
  });
  expect(response.ok(), await response.text()).toBeTruthy();
  if (displayName) {
    const saved = await request.patch('/api/auth/profile/', { headers: await csrf(request), data: { display_name: displayName } });
    expect(saved.ok(), await saved.text()).toBeTruthy();
  }
}

async function registerUi(page, name) {
  await page.goto('/register.html');
  await page.getByLabel('Username', { exact: true }).fill(name);
  await page.getByLabel('Email', { exact: true }).fill(`${name}@example.com`);
  await page.getByLabel('Password', { exact: true }).fill(PASSWORD);
  await page.getByLabel('Confirm password', { exact: true }).fill(PASSWORD);
  await page.getByRole('button', { name: 'Create account', exact: true }).click();
  await expect(page.locator('#nav-username')).toContainText('Signed in as');
}

// Plays a whole quiz through the API as whoever is signed in on `request`; returns the attempt id.
async function playApi(request, quizId, answers, shareToken = '') {
  const post = async (path, data) => {
    const response = await request.post(`/api/${path}`, { data, headers: await csrf(request) });
    expect(response.ok(), await response.text()).toBeTruthy();
    return response.json();
  };
  const attempt = await post('quiz-attempts/', { quiz: quizId, player_name: 'Player', share_token: shareToken });
  const play = await (await request.get(`/api/quizzes/${quizId}/play/`)).json();
  for (const question of play.questions) {
    const text = answers[question.question_type];
    if (text === undefined || text === null) continue;
    await post('quiz-responses/', { attempt: attempt.id, question: question.id, answer_text: String(text) });
  }
  await post(`quiz-attempts/${attempt.id}/complete/`, {});
  return attempt.id;
}

// Answers the three-question "UI Mixed Trivia" quiz in the page (quiz already started).
async function answerInPage(page, { right }) {
  await page.getByRole('radio', { name: right ? 'Paris' : 'Rome', exact: true }).check();
  await page.getByRole('button', { name: 'Submit Answer', exact: true }).click();
  await page.getByRole('button', { name: 'Next Question', exact: true }).click();
  await page.getByRole('radio', { name: right ? 'False' : 'True', exact: true }).check();
  await page.getByRole('button', { name: 'Submit Answer', exact: true }).click();
  await page.getByRole('button', { name: 'Next Question', exact: true }).click();
  await page.getByRole('textbox', { name: 'Your answer', exact: true }).fill(right ? 'zero' : 'nope');
  await page.getByRole('button', { name: 'Submit Answer', exact: true }).click();
  await page.getByRole('button', { name: 'See Results', exact: true }).click();
}

async function newPlayer(browser, name, displayName = '') {
  const context = await browser.newContext();
  const page = await context.newPage();
  await page.goto('/index.html'); // gives the context its cookies and CSRF token
  await registerApi(page.request, name, displayName);
  return page;
}

const rows = (page) => page.locator('#lb-rows tr');

// ---------------------------------------------------------------- leaderboard

test('TC-LB-UI-001 leaderboard is reachable from the quiz and shows rank, name and best score', async ({ browser, catalog }) => {
  const a = await newPlayer(browser, unique(), 'Quiz Whiz');
  await playApi(a.request, catalog.mixed.id, TWO_RIGHT);
  const guest = await (await browser.newContext()).newPage();
  await guest.goto(`/quiz.html?id=${catalog.mixed.id}`);
  await guest.getByRole('link', { name: 'View leaderboard', exact: true }).click();
  await expect(guest).toHaveURL(new RegExp(`leaderboard\\.html\\?id=${catalog.mixed.id}`));
  await expect(guest.locator('#lb-quiz')).toHaveText('UI Mixed Trivia');
  await expect(rows(guest)).toHaveCount(1);
  await expect(rows(guest).first().locator('td').nth(0)).toHaveText('1');
  await expect(rows(guest).first().locator('td').nth(1)).toHaveText('Quiz Whiz');
  await expect(rows(guest).first().locator('td').nth(2)).toHaveText('2 / 3');
  await expect(guest.locator('#lb-rows [aria-current]')).toHaveCount(0); // guests have no highlighted row
  await guest.getByRole('link', { name: 'Play this quiz', exact: true }).click();
  await expect(guest).toHaveURL(new RegExp(`quiz\\.html\\?id=${catalog.mixed.id}`));
  await expect(guest.getByRole('button', { name: 'Start Quiz', exact: true })).toBeVisible();
  await guest.goBack();
  await guest.getByRole('link', { name: /Back to the quiz/ }).click();
  await expect(guest).toHaveURL(new RegExp(`quiz\\.html\\?id=${catalog.mixed.id}`));
  await a.context().close();
  await guest.context().close();
});

test('TC-LB-UI-002 a quiz nobody has finished shows an empty state with a way to play', async ({ page, catalog }) => {
  await page.goto(`/leaderboard.html?id=${catalog.other.id}`);
  await expect(page.locator('#lb-empty')).toContainText('Nobody has a finished score');
  await page.locator('#lb-empty').getByRole('link', { name: 'Play the quiz' }).click();
  await expect(page).toHaveURL(new RegExp(`quiz\\.html\\?id=${catalog.other.id}`));
});

test('TC-LB-UI-003 best scores, shared ranks and the current player highlighted after finishing', async ({ browser, catalog }) => {
  const amy = await newPlayer(browser, unique(), 'Amy');
  const bob = await newPlayer(browser, unique(), 'Bob');
  await playApi(amy.request, catalog.mixed.id, ALL_RIGHT);
  await playApi(bob.request, catalog.mixed.id, ALL_RIGHT);
  await playApi(bob.request, catalog.mixed.id, ALL_WRONG); // a lower later score never replaces the best
  const cat = await newPlayer(browser, unique(), 'Cat');
  await cat.goto(`/quiz.html?id=${catalog.mixed.id}`);
  await cat.getByRole('button', { name: 'Start Quiz', exact: true }).click();
  await answerInPage(cat, { right: false }); // Cat finishes 0 / 3 in the browser
  await expect(cat.locator('#results-score')).toHaveText('0 / 3');
  await cat.getByRole('link', { name: 'View leaderboard', exact: true }).click();
  await expect(rows(cat)).toHaveCount(3);
  const text = await rows(cat).evaluateAll((trs) => trs.map((tr) => [...tr.querySelectorAll('td')].map((td) => td.textContent.trim()).join('|')));
  expect(text).toEqual(['1|Amy|3 / 3', '1|Bob|3 / 3', '3|Cat(you)|0 / 3']);
  await expect(cat.locator('#lb-rows [aria-current="true"]')).toHaveCount(1);
  await expect(cat.locator('#lb-rows [aria-current="true"]')).toContainText('Cat');
  for (const page of [amy, bob, cat]) await page.context().close();
});

test('TC-LB-UI-004 names are shown as plain text and a blank display name falls back to the username', async ({ browser, catalog }) => {
  const markup = '<img src=x onerror=window.__pwned=1>';
  const a = await newPlayer(browser, unique(), markup);
  const plain = unique();
  const b = await newPlayer(browser, plain);
  await playApi(a.request, catalog.mixed.id, ALL_RIGHT);
  await playApi(b.request, catalog.mixed.id, TWO_RIGHT);
  await a.goto(`/leaderboard.html?id=${catalog.mixed.id}`);
  await expect(rows(a)).toHaveCount(2);
  await expect(rows(a).nth(0).locator('td').nth(1)).toContainText(markup);
  await expect(a.locator('#lb-rows img')).toHaveCount(0);
  expect(await a.evaluate(() => window.__pwned)).toBeUndefined();
  await expect(rows(a).nth(1).locator('td').nth(1)).toHaveText(plain);
  const body = await (await a.request.get(`/api/quizzes/${catalog.mixed.id}/leaderboard/`)).text();
  expect(body).not.toContain('@example.com');
  await a.context().close();
  await b.context().close();
});

test('TC-LB-UI-005 the board is paged 20 players at a time', async ({ browser, playwright, baseURL, catalog }) => {
  test.setTimeout(180000);
  for (let i = 0; i < 21; i += 1) {
    const ctx = await playwright.request.newContext({ baseURL });
    await ctx.get('/api/categories/');
    await registerApi(ctx, `pg${unique()}`);
    await playApi(ctx, catalog.other.id, { MULTIPLE_CHOICE: 'Paris' });
    await ctx.dispose();
  }
  const page = await (await browser.newContext()).newPage();
  await page.goto(`/leaderboard.html?id=${catalog.other.id}`);
  await expect(rows(page)).toHaveCount(20);
  await expect(page.locator('#lb-page-label')).toHaveText('Page 1 of 2');
  await expect(page.getByRole('button', { name: 'Previous', exact: true })).toBeDisabled();
  await page.getByRole('button', { name: 'Next', exact: true }).click();
  await expect(page.locator('#lb-page-label')).toHaveText('Page 2 of 2');
  await expect(rows(page)).toHaveCount(1);
  await expect(rows(page).first().locator('td').first()).toHaveText('1'); // all tied, so the shared rank carries over
  await expect(page.getByRole('button', { name: 'Next', exact: true })).toBeDisabled();
  await page.getByRole('button', { name: 'Previous', exact: true }).click();
  await expect(rows(page)).toHaveCount(20);
  await page.context().close();
});

test('TC-LB-UI-006 loading, failed request with retry, and an unavailable quiz', async ({ page, catalog }) => {
  let release;
  const gate = new Promise((resolve) => { release = resolve; });
  await page.route(`**/api/quizzes/${catalog.mixed.id}/leaderboard/**`, async (route) => { await gate; await route.continue(); }, { times: 1 });
  await page.goto(`/leaderboard.html?id=${catalog.mixed.id}`);
  await expect(page.locator('#lb-status')).toBeVisible();
  await expect(page.locator('#lb-status')).toContainText('Loading');
  release();
  await expect(page.locator('#lb-empty')).toBeVisible();

  await page.route(`**/api/quizzes/${catalog.mixed.id}/leaderboard/**`, (route) => route.fulfill({ status: 503, json: {} }), { times: 1 });
  await page.goto(`/leaderboard.html?id=${catalog.mixed.id}`);
  await expect(page.getByRole('alert')).toContainText("Couldn't load the leaderboard");
  const retry = page.getByRole('button', { name: 'Try again', exact: true });
  await expect(retry).toBeFocused();
  await retry.click();
  await expect(page.locator('#lb-empty')).toBeVisible();

  await page.goto('/leaderboard.html?id=2147483647');
  await expect(page.locator('#lb-unavailable')).toContainText("isn't available");
  await page.goto('/leaderboard.html');
  await expect(page.locator('#lb-unavailable')).toBeVisible();
});

test('TC-LB-UI-007 an unlisted quiz has a leaderboard only through its share link or for its owner', async ({ browser, catalog }) => {
  const owner = await newPlayer(browser, unique(), 'Owner');
  const built = await owner.request.post('/api/quizzes/build/', {
    headers: await csrf(owner.request),
    data: { title: 'Hidden Quiz', description: 'd', category: catalog.science.id,
            questions: [{ text: 'Capital of France?', question_type: 'MULTIPLE_CHOICE', points: 1, options: ['Paris', 'Rome'], correct_index: 0 }] },
  });
  const quiz = await built.json();
  const shared = await owner.request.patch(`/api/quizzes/${quiz.id}/sharing/`, { headers: await csrf(owner.request), data: { visibility: 'UNLISTED' } });
  const token = (await shared.json()).share_token;
  await playApi(owner.request, quiz.id, { MULTIPLE_CHOICE: 'Paris' }, token);

  const guest = await (await browser.newContext()).newPage();
  await guest.goto(`/leaderboard.html?id=${quiz.id}`);
  await expect(guest.locator('#lb-unavailable')).toBeVisible(); // looks the same as a missing quiz
  await guest.goto(`/quiz.html?share=${token}`);
  await guest.getByRole('link', { name: 'View leaderboard', exact: true }).click();
  await expect(rows(guest)).toHaveCount(1);
  await expect(rows(guest).first().locator('td').nth(1)).toHaveText('Owner');
  await owner.goto(`/leaderboard.html?id=${quiz.id}`);
  await expect(rows(owner)).toHaveCount(1);
  await owner.context().close();
  await guest.context().close();
});

// ---------------------------------------------------------------- Play again

async function historyWithOneResult(browser, catalog, answers = ALL_RIGHT) {
  const page = await newPlayer(browser, unique());
  const attemptId = await playApi(page.request, catalog.mixed.id, answers);
  await page.goto('/history.html');
  await expect(page.locator('#history-list li')).toHaveCount(1);
  return { page, attemptId };
}

test('TC-RT-UI-001 Play again starts a fresh attempt; the finished retake is a new history entry and the original is unchanged', async ({ browser, catalog }) => {
  const { page, attemptId } = await historyWithOneResult(browser, catalog);
  const before = await (await page.request.get(`/api/history/${attemptId}/`)).json();
  const button = page.getByRole('button', { name: 'Play again: UI Mixed Trivia' });
  await expect(button).toBeEnabled();
  await button.click();
  await expect(page).toHaveURL(new RegExp(`quiz\\.html\\?id=${catalog.mixed.id}&retake=${attemptId}`));
  await expect(page.locator('#retake-notice')).toContainText('Your last score was 3 / 3');
  await expect(page.locator('#retake-notice')).toContainText('saved result stays as it was');
  await expect(page.locator('#retake-notice')).not.toContainText('has changed');
  await page.getByRole('button', { name: 'Start Quiz', exact: true }).click();
  await expect(page.locator('#progress-label')).toContainText('Question 1 of 3'); // fresh progress
  await expect(page.locator('#question-text')).toContainText('Capital of France?');
  await answerInPage(page, { right: false });
  await expect(page.locator('#results-score')).toHaveText('0 / 3'); // fresh score, not the old 3 / 3

  await page.goto('/history.html');
  const items = page.locator('#history-list li');
  await expect(items).toHaveCount(2);
  await expect(items.nth(0)).toContainText('0 / 3 points');
  await expect(items.nth(1)).toContainText('3 / 3 points');
  expect(await (await page.request.get(`/api/history/${attemptId}/`)).json()).toEqual(before);
  await page.context().close();
});

test('TC-RT-UI-002 starting a retake without finishing it adds nothing to history or the leaderboard', async ({ browser, catalog }) => {
  const { page } = await historyWithOneResult(browser, catalog, TWO_RIGHT);
  await page.getByRole('button', { name: /^Play again/ }).click();
  await page.getByRole('button', { name: 'Start Quiz', exact: true }).click();
  await expect(page.locator('#question-text')).toBeVisible();
  await page.goto('/history.html');
  await expect(page.locator('#history-list li')).toHaveCount(1);
  const board = await (await page.request.get(`/api/quizzes/${catalog.mixed.id}/leaderboard/`)).json();
  expect(board.results.map((r) => r.score)).toEqual([2]);
  await page.context().close();
});

test('TC-RT-UI-003 a quiz that changed since the result is explained and the old result keeps its title', async ({ browser, catalog }) => {
  const { page } = await historyWithOneResult(browser, catalog);
  // Only a quiz's owner may change it through the API, so the test server changes it (see tools/ui_tests/urls.py).
  const renamed = await page.request.post(`/__test__/quiz/${catalog.mixed.id}/`, { data: { title: 'UI Mixed Trivia v2' } });
  expect(renamed.status()).toBe(204);
  await page.goto('/history.html');
  await expect(page.locator('#history-list li').first()).toContainText('UI Mixed Trivia'); // snapshot title
  await page.getByRole('button', { name: /^Play again/ }).click();
  await expect(page.locator('#quiz-title')).toHaveText('UI Mixed Trivia v2');
  await expect(page.locator('#retake-notice')).toContainText('This quiz has changed since then');
  await expect(page.locator('#retake-notice')).toContainText('it was called "UI Mixed Trivia"');
  await expect(page.locator('#retake-notice')).toContainText('uses the current version');
  await page.context().close();
});

test('TC-RT-UI-004 deleted and unpublished quizzes show an unavailable state and cannot be started directly', async ({ browser, catalog }) => {
  // a quiz built by a signed-in owner, so the owner can unpublish it
  const owner = await newPlayer(browser, unique());
  const built = await owner.request.post('/api/quizzes/build/', {
    headers: await csrf(owner.request),
    data: { title: 'Soon Hidden', description: 'd', category: catalog.science.id,
            questions: [{ text: 'Capital of France?', question_type: 'MULTIPLE_CHOICE', points: 1, options: ['Paris', 'Rome'], correct_index: 0 }] },
  });
  const hidden = await built.json();
  const player = await newPlayer(browser, unique());
  const attemptId = await playApi(player.request, hidden.id, { MULTIPLE_CHOICE: 'Paris' });
  const gone = await playApi(player.request, catalog.other.id, { MULTIPLE_CHOICE: 'Paris' });
  await player.goto('/history.html');
  await expect(player.getByRole('button', { name: /^Play again/ })).toHaveCount(2);

  // the list is already open when the owner unpublishes: clicking explains it and keeps the list
  await owner.request.patch(`/api/quizzes/${hidden.id}/sharing/`, { headers: await csrf(owner.request), data: { visibility: 'UNLISTED' } });
  await player.getByRole('button', { name: 'Play again: Soon Hidden' }).click();
  const entry = player.locator('#history-list li', { hasText: 'Soon Hidden' });
  await expect(entry.getByRole('alert')).toContainText('no longer published');
  await expect(entry.getByRole('button')).toBeDisabled();
  await expect(player.locator('#history-list li')).toHaveCount(2);

  // reloaded: the unavailable entry has no Play again button; the other still does
  await player.reload();
  await expect(player.locator('#history-list li', { hasText: 'Soon Hidden' }).locator('[data-unavailable]')).toHaveText('No longer published');
  await expect(player.getByRole('button', { name: /^Play again/ })).toHaveCount(1);
  await player.getByRole('link', { name: /Soon Hidden/ }).click();
  await expect(player.locator('#detail-play-again')).toBeDisabled();
  await expect(player.locator('#detail-play-msg')).toContainText('No longer published');

  // bypassing the page: the server refuses to start an unlisted quiz without its link, and a deleted quiz does not exist
  const direct = await player.request.post('/api/quiz-attempts/', { headers: await csrf(player.request), data: { quiz: hidden.id } });
  expect(direct.status()).toBe(400);
  expect((await player.request.get(`/api/history/${attemptId}/play-again/`)).status()).toBe(409);
  const removed = await player.request.delete(`/__test__/quiz/${catalog.other.id}/`);
  expect(removed.status()).toBe(204);
  await player.goto('/history.html');
  await expect(player.locator('#history-list li', { hasText: 'UI World Capitals' })).toContainText('Quiz deleted');
  expect((await player.request.get(`/api/history/${gone}/play-again/`)).status()).toBe(409);
  const startDeleted = await player.request.post('/api/quiz-attempts/', { headers: await csrf(player.request), data: { quiz: catalog.other.id } });
  expect(startDeleted.status()).toBe(400);
  await owner.context().close();
  await player.context().close();
});

test('TC-RT-UI-005 a failed start keeps the history view, and repeated clicks send one request', async ({ browser, catalog }) => {
  const { page, attemptId } = await historyWithOneResult(browser, catalog);
  let checks = 0;
  await page.route('**/api/history/*/play-again/', async (route) => {
    checks += 1;
    if (checks === 1) await route.fulfill({ status: 503, json: {} });
    else await route.continue();
  });
  const button = page.getByRole('button', { name: 'Play again: UI Mixed Trivia' });
  await button.click();
  await expect(page.locator('#history-list li').first().getByRole('alert')).toContainText("Couldn't start the quiz. Your history is unchanged");
  await expect(page.locator('#history-list li')).toHaveCount(1); // history is still there
  await expect(button).toBeEnabled();
  await button.dblclick(); // two quick clicks
  await expect(page).toHaveURL(new RegExp(`retake=${attemptId}`));
  expect(checks).toBe(2); // one failed, then exactly one for the double click
  await page.goto('/history.html');
  await expect(page.locator('#history-list li')).toHaveCount(1); // no accidental attempt completed
  await page.context().close();
});

test('TC-RT-UI-006 history access stays private: guests and other users cannot use a result', async ({ browser, request, catalog }) => {
  const { page, attemptId } = await historyWithOneResult(browser, catalog);
  expect((await request.get(`/api/history/${attemptId}/play-again/`)).status()).toBe(401);
  const other = await newPlayer(browser, unique());
  expect((await other.request.get(`/api/history/${attemptId}/play-again/`)).status()).toBe(404);
  expect((await other.request.get(`/api/history/${attemptId}/`)).status()).toBe(404);
  await other.goto(`/history.html?attempt=${attemptId}`);
  await expect(other.locator('#detail-meta')).toHaveText('That result was not found.');
  await expect(other.locator('#detail-play-again')).toBeHidden();
  await page.context().close();
  await other.context().close();
});
