const { defineConfig, devices } = require('@playwright/test');

// Always start our isolated server. Never reuse a developer's application/database.
module.exports = defineConfig({
  testDir: './tests/ui',
  fullyParallel: false,
  workers: 1,
  retries: 0,
  forbidOnly: !!process.env.CI,
  reporter: [['list'], ['html', { open: 'never' }], ['json', { outputFile: 'test-results/ui-results.json' }]],
  use: {
    baseURL: 'http://127.0.0.1:8765',
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
  },
  projects: [
    { name: 'chromium', use: { ...devices['Desktop Chrome'] } },
    { name: 'firefox', use: { ...devices['Desktop Firefox'] } },
    { name: 'webkit', use: { ...devices['Desktop Safari'] } },
  ],
  webServer: {
    command: `"${process.env.UI_TEST_PYTHON || 'python'}" tools/ui_tests/server.py`,
    url: 'http://127.0.0.1:8765/api/categories/',
    reuseExistingServer: false,
    timeout: 120000,
  },
});
