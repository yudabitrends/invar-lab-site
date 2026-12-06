#!/usr/bin/env node
// Minimal static file server for QA of the built site (public/).
// Behaves like a static host: directory -> index.html, unknown path -> the
// nearest 404.html with a real HTTP 404 status (never an SPA-style 200).
// No dependencies. Not for production use.
//
//   node scripts/serve-public.mjs [--port 4173] [--root public]
import { createServer } from 'node:http';
import { readFile, stat } from 'node:fs/promises';
import { extname, join, normalize, resolve, sep } from 'node:path';
import { fileURLToPath } from 'node:url';

const args = process.argv.slice(2);
const option = (name, fallback) => {
  const i = args.indexOf(`--${name}`);
  return i >= 0 && args[i + 1] ? args[i + 1] : fallback;
};
const repoRoot = resolve(fileURLToPath(new URL('..', import.meta.url)));
const root = resolve(repoRoot, option('root', 'public'));
const port = Number(option('port', process.env.PORT || 4173));

const TYPES = {
  '.html': 'text/html; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.mjs': 'text/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.xml': 'application/xml; charset=utf-8',
  '.txt': 'text/plain; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.ico': 'image/x-icon',
  '.webp': 'image/webp',
  '.avif': 'image/avif',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.woff2': 'font/woff2',
  '.pdf': 'application/pdf',
};

async function isFile(path) {
  try {
    return (await stat(path)).isFile();
  } catch {
    return false;
  }
}

async function isDirectory(path) {
  try {
    return (await stat(path)).isDirectory();
  } catch {
    return false;
  }
}

// Apply the path rules from public/_headers (Cloudflare Pages syntax) so QA runs
// under the production security headers, CSP included. Host-specific rules
// (https://...) and Cache-Control are ignored locally.
async function loadHeaderRules() {
  let text;
  try {
    text = await readFile(join(root, '_headers'), 'utf8');
  } catch {
    return [];
  }
  const rules = [];
  let current = null;
  for (const line of text.split(/\r?\n/)) {
    if (!line.trim() || line.trim().startsWith('#')) continue;
    if (!/^\s/.test(line)) {
      current = { pattern: line.trim(), headers: {} };
      if (current.pattern.startsWith('/')) rules.push(current);
    } else if (current) {
      const i = line.indexOf(':');
      const name = line.slice(0, i).trim();
      if (i > 0 && name.toLowerCase() !== 'cache-control') current.headers[name] = line.slice(i + 1).trim();
    }
  }
  return rules;
}
const headerRules = await loadHeaderRules();

function headersFor(pathname) {
  const out = {};
  for (const rule of headerRules) {
    const matches = rule.pattern.endsWith('*')
      ? pathname.startsWith(rule.pattern.slice(0, -1))
      : pathname === rule.pattern;
    if (matches) Object.assign(out, rule.headers);
  }
  return out;
}

async function send(res, status, file, method, pathname) {
  const body = await readFile(file);
  res.writeHead(status, {
    'Content-Type': TYPES[extname(file).toLowerCase()] || 'application/octet-stream',
    'Content-Length': body.length,
    'Cache-Control': 'no-store',
    ...headersFor(pathname),
  });
  res.end(method === 'HEAD' ? undefined : body);
}

const server = createServer(async (req, res) => {
  try {
    if (req.method !== 'GET' && req.method !== 'HEAD') {
      res.writeHead(405, { Allow: 'GET, HEAD' });
      res.end();
      return;
    }
    let pathname;
    try {
      pathname = decodeURIComponent(new URL(req.url, 'http://localhost').pathname);
    } catch {
      res.writeHead(400);
      res.end();
      return;
    }
    const target = normalize(join(root, pathname));
    if (target !== root && !target.startsWith(root + sep)) {
      res.writeHead(403);
      res.end();
      return;
    }

    if (await isDirectory(target)) {
      if (!pathname.endsWith('/')) {
        // same-origin, path-preserving redirect, like static hosts do
        const search = new URL(req.url, 'http://localhost').search;
        res.writeHead(308, { Location: `${pathname}/${search}` });
        res.end();
        return;
      }
      const index = join(target, 'index.html');
      if (await isFile(index)) {
        await send(res, 200, index, req.method, pathname);
        return;
      }
    } else if (pathname !== '/_headers' && (await isFile(target))) {
      // _headers is hosting configuration; Cloudflare Pages does not serve it either
      await send(res, 200, target, req.method, pathname);
      return;
    }

    // Real 404: serve the nearest 404.html walking up from the requested path.
    const segments = pathname.split('/').filter(Boolean);
    for (let depth = segments.length; depth >= 0; depth -= 1) {
      const candidate = join(root, ...segments.slice(0, depth), '404.html');
      if (candidate.startsWith(root) && (await isFile(candidate))) {
        await send(res, 404, candidate, req.method, pathname);
        return;
      }
    }
    res.writeHead(404, { 'Content-Type': 'text/plain; charset=utf-8' });
    res.end('404 Not Found');
  } catch (error) {
    res.writeHead(500, { 'Content-Type': 'text/plain; charset=utf-8' });
    res.end('500 Internal Server Error');
    console.error(error);
  }
});

server.listen(port, '127.0.0.1', () => {
  console.log(`Serving ${root} at http://127.0.0.1:${port}/`);
});
