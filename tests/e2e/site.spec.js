// Site-level behaviour: 404, SEO files, navigation, theme, no-JS, budget.
import { test, expect } from '@playwright/test';
import { mkdirSync, writeFileSync } from 'node:fs';
import { watch, expectClean } from './helpers.js';

test('unknown URLs return a real HTTP 404 with a helpful page', async ({ page, request }) => {
  const en = await request.get('/this-page-does-not-exist/');
  expect(en.status()).toBe(404);
  expect(await en.text()).toContain('Page not found');

  const cn = await request.get('/zh/this-page-does-not-exist/');
  expect(cn.status()).toBe(404);
  expect(await cn.text()).toContain('页面不存在');

  const response = await page.goto('/this-page-does-not-exist/');
  expect(response.status()).toBe(404);
  await expect(page.locator('h1')).toHaveText('Page not found');
  await expect(page.locator('meta[name="robots"]')).toHaveAttribute('content', /noindex/);
  // links on the 404 page work from any depth because they are root-relative
  await page.locator('main a[href="/research/"]').click();
  await expect(page).toHaveURL(/\/research\/$/);
});

test('robots.txt, sitemap, RSS and release.json are served', async ({ request }) => {
  const robots = await request.get('/robots.txt');
  expect(robots.status()).toBe(200);
  expect(await robots.text()).toContain('Sitemap: https://www.invarlab.com/sitemap.xml');

  const index = await request.get('/sitemap.xml');
  expect(index.status()).toBe(200);
  const indexText = await index.text();
  expect(indexText).toContain('/en/sitemap.xml');
  expect(indexText).toContain('/zh/sitemap.xml');

  for (const lang of ['en', 'zh']) {
    const sitemap = await request.get(`/${lang}/sitemap.xml`);
    expect(sitemap.status()).toBe(200);
    const text = await sitemap.text();
    expect(text).toContain('hreflang="zh-CN"');
    expect(text).toContain('hreflang="en"');
    expect(text).not.toContain('404');
  }

  for (const feed of ['/news/index.xml', '/zh/news/index.xml']) {
    const rss = await request.get(feed);
    expect(rss.status()).toBe(200);
    expect(await rss.text()).toContain('<item>');
  }

  const release = await request.get('/release.json');
  expect(release.status()).toBe(200);
  const info = await release.json();
  expect(info.schema).toBe(1);
  expect(typeof info.commit).toBe('string');
  expect(info.commit.length).toBeGreaterThan(0);
});

test('security headers from _headers are applied, including a strict CSP', async ({ request }) => {
  test.skip(!!process.env.QA_BASE_URL, 'header values on deployed hosts are checked by scripts/verify-live.py');
  const response = await request.get('/');
  const headers = response.headers();
  expect(headers['x-content-type-options']).toBe('nosniff');
  expect(headers['x-frame-options']).toBe('DENY');
  expect(headers['referrer-policy']).toBe('strict-origin-when-cross-origin');
  const csp = headers['content-security-policy'];
  expect(csp).toContain("default-src 'self'");
  expect(csp).toContain("script-src 'self'");
  expect(csp).toContain("frame-ancestors 'none'");
  expect(csp).not.toContain('unsafe-inline');
  expect(csp).not.toContain('unsafe-eval');
  expect(headers['strict-transport-security'], 'HSTS stays off until HTTPS is proven stable').toBeUndefined();
  // the hosting configuration file itself is not a page
  expect((await request.get('/_headers')).status()).toBe(404);
});

test('canonical and hreflang point at the primary host while links stay relative', async ({ page }) => {
  await page.goto('/zh/research/');
  await expect(page.locator('link[rel="canonical"]')).toHaveAttribute('href', 'https://www.invarlab.com/zh/research/');
  await expect(page.locator('link[hreflang="en"]')).toHaveAttribute('href', 'https://www.invarlab.com/research/');
  await expect(page.locator('link[hreflang="zh-CN"]')).toHaveAttribute('href', 'https://www.invarlab.com/zh/research/');
  await expect(page.locator('link[hreflang="x-default"]')).toHaveAttribute('href', 'https://www.invarlab.com/research/');
  const absolute = await page.locator('a[href^="http"], img[src^="http"], script[src^="http"], link[rel="stylesheet"][href^="http"]').count();
  expect(absolute, 'no absolute URLs in links or resources').toBe(0);
});

test('skip link is the first focus stop and moves focus to main', async ({ page, isMobile }) => {
  test.skip(isMobile, 'keyboard order is checked on desktop');
  await page.goto('/');
  await page.keyboard.press('Tab');
  const skip = page.locator('.skip-link');
  await expect(skip).toBeFocused();
  await expect(skip).toBeInViewport();
  await page.keyboard.press('Enter');
  await expect(page.locator('main')).toBeFocused();
});

test('desktop navigation is visible without a menu button', async ({ page, isMobile }) => {
  test.skip(isMobile, 'desktop only');
  await page.goto('/research/');
  await expect(page.locator('.nav-toggle')).toBeHidden();
  await expect(page.locator('#site-nav a[href="/programs/"]')).toBeVisible();
  await expect(page.locator('#site-nav a[aria-current="page"]')).toHaveText('Research');
  await page.goto('/programs/ica-source-separation/');
  await expect(page.locator('#site-nav a[aria-current="true"]')).toHaveText('Programs');
});

test('mobile menu works with the keyboard', async ({ page, isMobile }) => {
  test.skip(!isMobile, 'mobile only');
  await page.goto('/');
  const toggle = page.locator('.nav-toggle');
  const firstLink = page.locator('#site-nav a').first();
  await expect(toggle).toBeVisible();
  await expect(toggle).toHaveAttribute('aria-expanded', 'false');
  await expect(firstLink).toBeHidden();

  await toggle.focus();
  await page.keyboard.press('Enter');
  await expect(toggle).toHaveAttribute('aria-expanded', 'true');
  await expect(firstLink).toBeVisible();

  await page.keyboard.press('Tab');
  await expect(firstLink).toBeFocused();

  await page.keyboard.press('Escape');
  await expect(toggle).toHaveAttribute('aria-expanded', 'false');
  await expect(firstLink).toBeHidden();
  await expect(toggle).toBeFocused();

  // tap targets are at least 44 CSS px tall
  const box = await toggle.boundingBox();
  expect(box.height).toBeGreaterThanOrEqual(44);
});

test('theme follows the system and the switch persists a choice', async ({ page }) => {
  const background = () => page.evaluate(() => getComputedStyle(document.body).backgroundColor);

  await page.emulateMedia({ colorScheme: 'light' });
  await page.goto('/');
  expect(await background()).toBe('rgb(247, 248, 250)');

  await page.emulateMedia({ colorScheme: 'dark' });
  expect(await background()).toBe('rgb(15, 22, 32)');

  const toggle = page.locator('.nav-toggle');
  if (await toggle.isVisible()) await toggle.click();
  const themeButton = page.locator('.theme-toggle');
  await expect(themeButton).toHaveAttribute('aria-pressed', 'true');
  await themeButton.click();
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'light');
  await expect(themeButton).toHaveAttribute('aria-pressed', 'false');
  expect(await background()).toBe('rgb(247, 248, 250)');

  await page.goto('/research/');
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'light');
  expect(await background()).toBe('rgb(247, 248, 250)');
});

test('content is readable and navigable with JavaScript disabled', async ({ browser, baseURL }, testInfo) => {
  const context = await browser.newContext({ ...testInfo.project.use, javaScriptEnabled: false });
  const page = await context.newPage();
  await page.goto(`${baseURL}/zh/`);
  await expect(page.locator('h1')).toBeVisible();
  await expect(page.locator('.mission')).toBeVisible();
  // without JS there is no menu button and the navigation is simply shown
  await expect(page.locator('.nav-toggle')).toBeHidden();
  await expect(page.locator('#site-nav a[href="/zh/research/"]')).toBeVisible();
  await page.locator('#site-nav a[href="/zh/research/"]').click();
  await expect(page).toHaveURL(/\/zh\/research\/$/);
  await expect(page.locator('h1')).toHaveText('研究');
  await context.close();
});

test('home page stays within the transfer budget', async ({ page, baseURL }, testInfo) => {
  const log = watch(page, baseURL);
  await page.goto('/', { waitUntil: 'networkidle' });
  expectClean(log);
  const rows = [];
  for (const response of log.responses) {
    const body = await response.body().catch(() => Buffer.alloc(0));
    rows.push({ url: new URL(response.url()).pathname, status: response.status(), bytes: body.length });
  }
  const total = rows.reduce((sum, row) => sum + row.bytes, 0);
  const css = rows.filter((row) => row.url.endsWith('.css')).reduce((sum, row) => sum + row.bytes, 0);
  const js = rows.filter((row) => row.url.endsWith('.js')).reduce((sum, row) => sum + row.bytes, 0);

  mkdirSync('reports/logs', { recursive: true });
  writeFileSync(
    `reports/logs/home-budget-${testInfo.project.name}.json`,
    `${JSON.stringify({ note: 'uncompressed bytes as served by the local QA server', total, css, js, requests: rows }, null, 2)}\n`,
  );

  expect(total, 'home page total (uncompressed) must stay under 1 MiB').toBeLessThan(1024 * 1024);
  expect(css, 'CSS must stay under 60 KiB uncompressed').toBeLessThan(60 * 1024);
  expect(js, 'JS must stay under 20 KiB uncompressed').toBeLessThan(20 * 1024);
});
