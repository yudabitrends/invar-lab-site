// Every page, both languages, both viewports: loads cleanly from this origin only.
import { test, expect } from '@playwright/test';
import { ALL_PATHS, PATHS, zh, watch, expectClean, openNav, expectNoHorizontalOverflow } from './helpers.js';

for (const path of ALL_PATHS) {
  test(`loads cleanly: ${path}`, async ({ page, baseURL }) => {
    const log = watch(page, baseURL);
    const response = await page.goto(path, { waitUntil: 'load' });
    expect(response.status()).toBe(200);

    const isZh = path.startsWith('/zh/');
    await expect(page.locator('html')).toHaveAttribute('lang', isZh ? 'zh-CN' : 'en');
    await expect(page).toHaveTitle(/INVAR Lab/);
    await expect(page.locator('h1')).toHaveCount(1);
    await expect(page.locator('h1')).toBeVisible();
    await expect(page.locator('main')).toBeVisible();
    await expect(page.locator('footer')).toBeVisible();

    // every image decoded
    const brokenImages = await page.evaluate(() =>
      Array.from(document.images).filter((img) => !img.complete || img.naturalWidth === 0).map((img) => img.src),
    );
    expect(brokenImages, 'images that failed to load').toEqual([]);

    await expectNoHorizontalOverflow(page);
    expectClean(log);
  });
}

for (const path of PATHS) {
  test(`language switch round-trip: ${path}`, async ({ page }) => {
    await page.goto(path);
    await openNav(page);
    await page.locator('.lang-switch').click();
    await expect(page).toHaveURL(new RegExp(`${zh(path).replace(/\//g, '\\/')}$`));
    await expect(page.locator('html')).toHaveAttribute('lang', 'zh-CN');

    await openNav(page);
    await page.locator('.lang-switch').click();
    await expect(page).toHaveURL(new RegExp(`[0-9a-z]${path.replace(/\//g, '\\/')}$`));
    await expect(page.locator('html')).toHaveAttribute('lang', 'en');
  });
}

test('every navigation and footer link stays on this origin and resolves', async ({ page, request, baseURL }) => {
  for (const start of ['/', '/zh/']) {
    await page.goto(start);
    const hrefs = await page.locator('header a[href], footer a[href]').evaluateAll((links) => links.map((a) => a.getAttribute('href')));
    expect(hrefs.length).toBeGreaterThan(10);
    for (const href of new Set(hrefs)) {
      expect(href.startsWith('/'), `${href} must be root-relative`).toBe(true);
      const response = await request.get(new URL(href, baseURL).toString());
      expect(response.status(), href).toBe(200);
    }
  }
});

test('home page: wordmark, tagline and join call-to-action', async ({ page }) => {
  await page.goto('/');
  await expect(page.locator('h1')).toContainText('INVAR');
  await expect(page.locator('h1')).toContainText('Lab');
  await expect(page.locator('h1')).toContainText('Learning · Information · Structure');
  await expect(page.locator('.hero-tagline')).toHaveText('Many domains. One structure.');
  await page.locator('.cta a.button').click();
  await expect(page).toHaveURL(/\/join\/$/);
  await expect(page.locator('h1')).toHaveText('Join');
});

test('Chinese home page uses INVAR Lab and the Chinese motto, with no invented Chinese name', async ({ page }) => {
  await page.goto('/zh/');
  await expect(page.locator('h1')).toContainText('INVAR');
  await expect(page.locator('h1')).toContainText('学习 · 信息 · 结构');
  await expect(page.locator('.hero-tagline')).toHaveText('生命不息，理论不止');
  const body = await page.locator('body').innerText();
  expect(body).not.toContain('因瓦');
  expect(body).not.toContain('待定');
  await page.locator('.cta a.button').click();
  await expect(page).toHaveURL(/\/zh\/join\/$/);
});

test('contact and join pages publish no email address until one is confirmed', async ({ page }) => {
  for (const path of ['/contact/', '/join/', '/zh/contact/', '/zh/join/']) {
    await page.goto(path);
    // Either confirmed channels are listed, or the neutral pending note is shown — never both, never neither.
    const channels = await page.locator('.contact-list').count();
    const pending = await page.locator('.empty-state').count();
    expect(channels + pending, `${path} shows exactly one contact state`).toBe(1);
    await expect(page.locator('form')).toHaveCount(0);
  }
});
