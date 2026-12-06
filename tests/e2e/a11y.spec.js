// Automated accessibility scan (axe-core) plus QA screenshots.
// Passing this scan does NOT mean the site conforms to WCAG; it only means no
// automatically detectable violations were found. See docs/QA.md for the
// manual review checklist.
import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
import { mkdirSync } from 'node:fs';
import { ALL_PATHS, openNav } from './helpers.js';

const TAGS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa', 'best-practice'];

const summarize = (violations) =>
  violations.map((v) => `${v.id} (${v.impact}): ${v.help} — ${v.nodes.length} node(s), e.g. ${v.nodes[0]?.target}`);

for (const scheme of ['light', 'dark']) {
  for (const path of ALL_PATHS) {
    test(`axe ${scheme}: ${path}`, async ({ page }) => {
      await page.emulateMedia({ colorScheme: scheme, reducedMotion: 'reduce' });
      await page.goto(path);
      const closed = await new AxeBuilder({ page }).withTags(TAGS).analyze();
      expect(summarize(closed.violations)).toEqual([]);

      // scan again with the mobile menu open, when there is one
      if (await page.locator('.nav-toggle').isVisible()) {
        await openNav(page);
        const open = await new AxeBuilder({ page }).withTags(TAGS).analyze();
        expect(summarize(open.violations)).toEqual([]);
      }
    });
  }
}

test('axe: 404 page', async ({ page }) => {
  await page.goto('/no-such-page/');
  const results = await new AxeBuilder({ page }).withTags(TAGS).analyze();
  expect(summarize(results.violations)).toEqual([]);
});

const SHOTS = [
  ['home', '/'],
  ['research', '/research/'],
  ['join', '/join/'],
  ['programs', '/programs/'],
];

for (const [name, path] of SHOTS) {
  for (const lang of ['en', 'zh']) {
    test(`screenshot: ${name} ${lang}`, async ({ page }, testInfo) => {
      mkdirSync('reports/screenshots', { recursive: true });
      await page.emulateMedia({ colorScheme: 'light', reducedMotion: 'reduce' });
      await page.goto(lang === 'zh' ? `/zh${path}` : path);
      await page.screenshot({ path: `reports/screenshots/${testInfo.project.name}-${lang}-${name}.png`, fullPage: true });
    });
  }
}

test('screenshot: home dark', async ({ page }, testInfo) => {
  mkdirSync('reports/screenshots', { recursive: true });
  await page.emulateMedia({ colorScheme: 'dark', reducedMotion: 'reduce' });
  await page.goto('/');
  await page.screenshot({ path: `reports/screenshots/${testInfo.project.name}-en-home-dark.png`, fullPage: true });
});
