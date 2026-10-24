const path = require('node:path');
const { defineConfig } = require('@playwright/test');
const base = require('../../playwright.config');

// Separate reporter/output keeps manual capture from overwriting QA evidence.
module.exports = defineConfig({
  ...base,
  testDir: __dirname,
  testMatch: 'capture.spec.js',
  timeout: 90000,
  reporter: [['list']],
  outputDir: path.resolve(__dirname, '../../test-results/manual-capture'),
  projects: [{ name: 'manual-chromium', use: { browserName: 'chromium', viewport: { width: 1280, height: 900 } } }],
  webServer: { ...base.webServer, cwd: path.resolve(__dirname, '../..') },
});
