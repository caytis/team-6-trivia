const { defineConfig, devices } = require('@playwright/test');

// Branded browsers (SRS-Q-013) drive the locally installed Google Chrome / Microsoft Edge,
// not Playwright's bundled engines, so they are opt-in and CI is unaffected:
//   $env:BRANDED_BROWSERS = "msedge,chrome"; npm run test:ui -- --project=branded-edge
// Branded Mozilla Firefox cannot be driven by Playwright; it is verified manually
// (docs/sprint3/browser-compatibility.md).
const BRANDED_PROJECTS = {
  chrome: { name: 'branded-chrome', use: { ...devices['Desktop Chrome'], channel: 'chrome' } },
  msedge: { name: 'branded-edge', use: { ...devices['Desktop Edge'], channel: 'msedge' } },
};
const brandedProjects = (process.env.BRANDED_BROWSERS || '')
  .split(',').map((name) => name.trim()).filter(Boolean)
  .map((name) => {
    if (!BRANDED_PROJECTS[name]) throw new Error(`Unknown BRANDED_BROWSERS entry "${name}" (use chrome, msedge)`);
    return BRANDED_PROJECTS[name];
  });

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
    ...brandedProjects,
  ],
  webServer: {
    command: `"${process.env.UI_TEST_PYTHON || 'python'}" tools/ui_tests/server.py`,
    url: 'http://127.0.0.1:8765/api/categories/',
    reuseExistingServer: false,
    timeout: 120000,
  },
});
