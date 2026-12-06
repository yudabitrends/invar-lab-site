import { expect } from '@playwright/test';

// English paths; the Chinese version of each lives under /zh.
export const PATHS = [
  '/',
  '/about/',
  '/research/',
  '/programs/',
  '/programs/ica-source-separation/',
  '/people/',
  '/publications/',
  '/projects/',
  '/resources/',
  '/news/',
  '/news/invar-lab-established/',
  '/join/',
  '/contact/',
  '/privacy/',
];
export const zh = (path) => `/zh${path}`;
export const ALL_PATHS = [...PATHS, ...PATHS.map(zh)];

// Schemes that never leave the browser.
const LOCAL_SCHEMES = ['data:', 'blob:', 'about:'];

/**
 * Records everything a page does on the network and in the console.
 * Call before page.goto(); assert with expectClean() afterwards.
 */
export function watch(page, baseURL) {
  const origin = new URL(baseURL).origin;
  const log = { offOrigin: [], failed: [], consoleErrors: [], pageErrors: [], bytes: 0, responses: [] };
  page.on('request', (request) => {
    const url = request.url();
    if (LOCAL_SCHEMES.some((scheme) => url.startsWith(scheme))) return;
    if (new URL(url).origin !== origin) log.offOrigin.push(url);
  });
  page.on('requestfailed', (request) => log.failed.push(`${request.url()} — ${request.failure()?.errorText}`));
  page.on('response', (response) => log.responses.push(response));
  page.on('console', (message) => {
    if (message.type() === 'error') log.consoleErrors.push(message.text());
  });
  page.on('pageerror', (error) => log.pageErrors.push(String(error)));
  return log;
}

export function expectClean(log) {
  expect(log.offOrigin, 'requests to other origins').toEqual([]);
  expect(log.failed, 'failed requests').toEqual([]);
  expect(log.consoleErrors, 'console errors').toEqual([]);
  expect(log.pageErrors, 'uncaught page errors').toEqual([]);
}

/** On narrow viewports the navigation is collapsed behind a button; open it. */
export async function openNav(page) {
  const toggle = page.locator('.nav-toggle');
  if ((await toggle.isVisible()) && (await toggle.getAttribute('aria-expanded')) !== 'true') {
    await toggle.click();
  }
}

export async function expectNoHorizontalOverflow(page) {
  const overflow = await page.evaluate(() => {
    const root = document.documentElement;
    return { scroll: root.scrollWidth, client: root.clientWidth };
  });
  expect(overflow.scroll, 'page must not scroll horizontally').toBeLessThanOrEqual(overflow.client);
}
