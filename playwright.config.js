// Browser QA runs against the real build output in public/, served by
// scripts/serve-public.mjs (no hot reload, real 404 status codes).
// Build first: `bash scripts/build.sh`, then `npx playwright test`.
import { defineConfig } from '@playwright/test';

const PORT = Number(process.env.QA_PORT || 4173);
const BASE_URL = process.env.QA_BASE_URL || `http://127.0.0.1:${PORT}`;

export default defineConfig({
  testDir: 'tests/e2e',
  outputDir: 'test-results',
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: 0,
  reporter: [['list'], ['html', { open: 'never', outputFolder: 'playwright-report' }]],
  use: {
    baseURL: BASE_URL,
    trace: 'retain-on-failure',
    serviceWorkers: 'block',
  },
  // When QA_BASE_URL points at a deployed site, no local server is started.
  webServer: process.env.QA_BASE_URL
    ? undefined
    : {
        command: `node scripts/serve-public.mjs --port ${PORT}`,
        url: `${BASE_URL}/release.json`,
        reuseExistingServer: !process.env.CI,
        timeout: 30_000,
      },
  projects: [
    {
      name: 'desktop',
      use: { browserName: 'chromium', viewport: { width: 1440, height: 900 } },
    },
    {
      name: 'mobile',
      use: {
        browserName: 'chromium',
        viewport: { width: 390, height: 844 },
        deviceScaleFactor: 2,
        isMobile: true,
        hasTouch: true,
      },
    },
  ],
});
