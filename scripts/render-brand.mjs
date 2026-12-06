#!/usr/bin/env node
// Renders the raster brand assets from the SVG wordmark using the pinned
// Playwright Chromium. Run after changing the wordmark, then commit the output:
//
//   node scripts/render-brand.mjs
//
// Output (all under static/, committed to Git):
//   img/og.png                 1200x630 Open Graph image
//   img/wordmark-preview.png   1600x560 preview of the light wordmark
//   favicon.ico                32x32 (PNG-in-ICO)
//   apple-touch-icon.png       180x180
//
// The wordmark is typeset with SYSTEM serif fonts (no font files are shipped),
// so the exact letterforms depend on the machine that runs this script.
// See docs/BRAND.md — the wordmark is provisional until the owner approves it.
import { chromium } from '@playwright/test';
import { readFile, writeFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import { resolve } from 'node:path';

const repoRoot = resolve(fileURLToPath(new URL('..', import.meta.url)));
const staticDir = resolve(repoRoot, 'static');

const wordmark = await readFile(resolve(staticDir, 'img/wordmark.svg'), 'utf8');
const favicon = await readFile(resolve(staticDir, 'favicon.svg'), 'utf8');

const page = (body, width, height, background) => `<!doctype html><meta charset="utf-8">
<style>
  html, body { margin: 0; width: ${width}px; height: ${height}px; background: ${background}; }
  body { display: flex; flex-direction: column; align-items: center; justify-content: center; }
  svg { display: block; }
  .og svg { width: 880px; height: auto; }
  .og p { margin: 34px 0 0; font: 400 30px Charter, 'Bitstream Charter', Georgia, Cambria, 'Times New Roman', serif; color: #4a5058; letter-spacing: .02em; }
  .preview svg { width: 1600px; height: 560px; }
  .icon svg { width: ${width}px; height: ${height}px; }
</style>${body}`;

const browser = await chromium.launch();
try {
  const shot = async (html, width, height, file, omitBackground = false) => {
    const context = await browser.newContext({ viewport: { width, height }, deviceScaleFactor: 1 });
    const tab = await context.newPage();
    await tab.setContent(html, { waitUntil: 'load' });
    const buffer = await tab.screenshot({ type: 'png', omitBackground });
    await context.close();
    if (file) {
      await writeFile(resolve(staticDir, file), buffer);
      console.log(`wrote static/${file} (${buffer.length} bytes)`);
    }
    return buffer;
  };

  await shot(
    page(`<div class="og">${wordmark}</div><div class="og"><p>Mathematical Foundations and Scientific Discovery</p></div>`, 1200, 630, '#F7F8FA'),
    1200, 630, 'img/og.png',
  );
  await shot(page(`<div class="preview">${wordmark}</div>`, 1600, 560, '#F7F8FA'), 1600, 560, 'img/wordmark-preview.png');
  await shot(page(`<div class="icon">${favicon}</div>`, 180, 180, '#163961'), 180, 180, 'apple-touch-icon.png');

  // favicon.ico: a single 32x32 PNG wrapped in an ICO container.
  const png32 = await shot(page(`<div class="icon">${favicon}</div>`, 32, 32, 'transparent'), 32, 32, null, true);
  const header = Buffer.alloc(6 + 16);
  header.writeUInt16LE(0, 0); // reserved
  header.writeUInt16LE(1, 2); // type: icon
  header.writeUInt16LE(1, 4); // image count
  header.writeUInt8(32, 6); // width
  header.writeUInt8(32, 7); // height
  header.writeUInt8(0, 8); // palette
  header.writeUInt8(0, 9); // reserved
  header.writeUInt16LE(1, 10); // colour planes
  header.writeUInt16LE(32, 12); // bits per pixel
  header.writeUInt32LE(png32.length, 14); // image size
  header.writeUInt32LE(header.length, 18); // image offset
  const ico = Buffer.concat([header, png32]);
  await writeFile(resolve(staticDir, 'favicon.ico'), ico);
  console.log(`wrote static/favicon.ico (${ico.length} bytes)`);
} finally {
  await browser.close();
}
