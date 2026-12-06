#!/usr/bin/env python3
"""Fail the build if generated pages depend on anything outside the site.

Rendering resources (scripts, stylesheets, images, fonts, frames, media, CSS
url()/@import, SVG references) must be same-origin and written as relative or
root-relative URLs, so that the China mirror never loads from another host.

Ordinary hyperlinks (<a href>), canonical/hreflang/OG metadata and JSON-LD may
be absolute; they are checked by meaning instead (https only, no tracking
attributes).

Exit status: 0 = clean, 1 = violations found or the check could not run.
Standard library only.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

# Diagnostics only: the parser rules below are what enforce the policy.
KNOWN_THIRD_PARTIES = {
    "fonts.googleapis.com": "Google Fonts",
    "fonts.gstatic.com": "Google Fonts",
    "googletagmanager.com": "Google Tag Manager",
    "google-analytics.com": "Google Analytics",
    "analytics.google.com": "Google Analytics",
    "doubleclick.net": "Google ads",
    "recaptcha.net": "reCAPTCHA",
    "google.com/recaptcha": "reCAPTCHA",
    "gstatic.com": "Google static CDN",
    "youtube.com": "YouTube embed",
    "youtube-nocookie.com": "YouTube embed",
    "ytimg.com": "YouTube",
    "cloudflareinsights.com": "Cloudflare Web Analytics",
    "cdn.jsdelivr.net": "jsDelivr CDN",
    "unpkg.com": "unpkg CDN",
    "cdnjs.cloudflare.com": "cdnjs CDN",
    "ajax.googleapis.com": "Google Hosted Libraries",
    "bootstrapcdn.com": "Bootstrap CDN",
    "code.jquery.com": "jQuery CDN",
    "polyfill.io": "polyfill.io",
    "hm.baidu.com": "Baidu Tongji",
    "cnzz.com": "CNZZ analytics",
    "umeng.com": "Umeng analytics",
    "51.la": "51.la analytics",
    "facebook.net": "Facebook SDK",
    "connect.facebook.com": "Facebook SDK",
    "platform.twitter.com": "Twitter widgets",
    "hotjar.com": "Hotjar",
    "clarity.ms": "Microsoft Clarity",
    "plausible.io": "Plausible analytics",
    "segment.com": "Segment",
    "sentry.io": "Sentry",
    "typekit.net": "Adobe Fonts",
    "use.fontawesome.com": "Font Awesome CDN",
    "mathjax.org": "MathJax CDN",
}

# <link rel> values that make the browser fetch or connect.
FETCHING_LINK_RELS = {
    "stylesheet", "preload", "modulepreload", "prefetch", "preconnect",
    "dns-prefetch", "prerender", "icon", "shortcut", "apple-touch-icon",
    "apple-touch-icon-precomposed", "mask-icon", "manifest",
}
# <link rel> values that are metadata only.
METADATA_LINK_RELS = {"canonical", "alternate", "author", "license", "me", "help", "next", "prev", "search"}

# (tag, attribute) pairs whose URL is fetched while rendering.
RESOURCE_ATTRS = {
    ("script", "src"), ("img", "src"), ("iframe", "src"), ("frame", "src"),
    ("embed", "src"), ("object", "data"), ("video", "src"), ("video", "poster"),
    ("audio", "src"), ("source", "src"), ("track", "src"), ("input", "src"),
    ("image", "href"), ("image", "xlink:href"), ("use", "href"), ("use", "xlink:href"),
    ("feimage", "href"), ("feimage", "xlink:href"), ("portal", "src"),
}
SRCSET_ATTRS = {("img", "srcset"), ("source", "srcset"), ("img", "data-srcset"), ("source", "data-srcset")}

CSS_URL_RE = re.compile(r"url\(\s*(?:\"([^\"]*)\"|'([^']*)'|([^)\s]*))\s*\)", re.I)
CSS_IMPORT_RE = re.compile(r"@import\s+(?:url\(\s*)?(?:\"([^\"]*)\"|'([^']*)'|([^;)\s]+))", re.I)
CSS_COMMENT_RE = re.compile(r"/\*.*?\*/", re.S)

# Dynamic network APIs. The site ships none, so any use is a violation.
JS_NETWORK_APIS = [
    (re.compile(r"\bfetch\s*\("), "fetch()"),
    (re.compile(r"\bXMLHttpRequest\b"), "XMLHttpRequest"),
    (re.compile(r"\bWebSocket\s*\("), "WebSocket"),
    (re.compile(r"\bEventSource\s*\("), "EventSource"),
    (re.compile(r"\bsendBeacon\s*\("), "navigator.sendBeacon"),
    (re.compile(r"\bimportScripts\s*\("), "importScripts"),
    (re.compile(r"\bimport\s*\("), "dynamic import()"),
    (re.compile(r"\bnew\s+Image\s*\("), "new Image() (possible tracking pixel)"),
    (re.compile(r"\bRTCPeerConnection\b"), "WebRTC"),
    (re.compile(r"\bserviceWorker\s*\.\s*register\b"), "service worker registration"),
]
JS_URL_RE = re.compile(r"""(?:["'`])((?:https?:|wss?:)?//[A-Za-z0-9][^"'`\s]*)""")


@dataclass(frozen=True)
class Violation:
    file: str
    line: int
    rule: str
    detail: str

    def format(self) -> str:
        where = f"{self.file}:{self.line}" if self.line else self.file
        return f"{where}: [{self.rule}] {self.detail}"


def known_third_party(url: str) -> str:
    lowered = url.lower()
    for needle, label in KNOWN_THIRD_PARTIES.items():
        if needle in lowered:
            return f" (known third party: {label})"
    return ""


def classify(url: str) -> str:
    """Return one of: empty, fragment, data, relative, external-http, external, scheme."""
    u = url.strip()
    if not u:
        return "empty"
    if u.startswith("#"):
        return "fragment"
    lowered = u.lower()
    if lowered.startswith("data:"):
        return "data"
    if u.startswith("//") or u.startswith("\\\\"):
        return "external"
    parts = urlsplit(u)
    if parts.scheme:
        if parts.scheme.lower() == "http":
            return "external-http"
        if parts.scheme.lower() in ("https", "ws", "wss", "ftp"):
            return "external"
        return "scheme"
    return "relative"


def parse_srcset(value: str) -> list[str]:
    urls = []
    for candidate in value.split(","):
        candidate = candidate.strip()
        if candidate:
            urls.append(candidate.split()[0])
    return urls


def css_urls(css: str) -> list[tuple[str, str]]:
    """Return (kind, url) for every url() and @import in a CSS text."""
    css = CSS_COMMENT_RE.sub("", css)
    found: list[tuple[str, str]] = []
    import_spans: list[tuple[int, int]] = []
    for match in CSS_IMPORT_RE.finditer(css):
        found.append(("@import", next(g for g in match.groups() if g is not None)))
        import_spans.append(match.span())
    for match in CSS_URL_RE.finditer(css):
        # "@import url(x)" was already reported as an @import
        if any(start <= match.start() < end for start, end in import_spans):
            continue
        found.append(("url()", next(g for g in match.groups() if g is not None)))
    return found


class PageParser(HTMLParser):
    def __init__(self, rel_file: str, sink: list[Violation]):
        super().__init__(convert_charrefs=True)
        self.rel_file = rel_file
        self.sink = sink
        self._text_tag: str | None = None
        self._text_type = ""
        self._text_line = 0
        self._buffer: list[str] = []

    # -- helpers -----------------------------------------------------------
    def report(self, rule: str, detail: str, line: int | None = None) -> None:
        self.sink.append(Violation(self.rel_file, line if line is not None else self.getpos()[0], rule, detail))

    def check_resource(self, what: str, url: str, allow_data: bool = True) -> None:
        kind = classify(url)
        if kind in ("empty", "fragment", "relative"):
            return
        if kind == "data":
            if not allow_data:
                self.report("inline-data-script", f"{what} uses a data: URL")
            return
        if kind == "external-http":
            self.report("mixed-content", f"{what} loads over plain http: {url}{known_third_party(url)}")
        elif kind == "external":
            self.report("external-resource", f"{what} loads from another origin: {url}{known_third_party(url)}")
        else:
            self.report("unexpected-scheme", f"{what} uses an unexpected URL scheme: {url}")

    def check_css(self, what: str, css: str, line: int | None = None) -> None:
        for kind, url in css_urls(css):
            k = classify(url)
            if k in ("external", "external-http", "scheme"):
                rule = "mixed-content" if k == "external-http" else "external-css"
                self.report(rule, f"{what} {kind} references {url}{known_third_party(url)}", line)

    # -- parser callbacks --------------------------------------------------
    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = {name.lower(): (value or "") for name, value in attrs}

        for name, value in a.items():
            if (tag, name) in RESOURCE_ATTRS:
                self.check_resource(f"<{tag} {name}>", value, allow_data=(tag != "script"))
            elif (tag, name) in SRCSET_ATTRS:
                for url in parse_srcset(value):
                    self.check_resource(f"<{tag} {name}>", url)
            elif name == "style":
                self.check_css(f"<{tag} style>", value)
            elif name == "background":
                self.check_resource(f"<{tag} background>", value)
            elif name == "ping":
                self.report("tracking-attribute", f"<{tag} ping> sends tracking requests: {value}")
            elif name.startswith("on"):
                self.check_script(f"<{tag} {name}>", value, self.getpos()[0])

        if tag == "link":
            rels = set(a.get("rel", "").lower().split())
            href = a.get("href", "")
            if rels & FETCHING_LINK_RELS:
                self.check_resource(f"<link rel={' '.join(sorted(rels))}>", href)
                for url in parse_srcset(a.get("imagesrcset", "")):
                    self.check_resource("<link imagesrcset>", url)
            elif rels & METADATA_LINK_RELS:
                if classify(href) == "external-http":
                    self.report("insecure-metadata", f"<link rel={' '.join(sorted(rels))}> must use https: {href}")
            elif rels:
                self.report("unknown-link-rel", f"<link rel={' '.join(sorted(rels))}> is not on the reviewed list (href={href})")

        elif tag == "a" or tag == "area":
            href = a.get("href", "")
            kind = classify(href)
            if kind == "external-http":
                self.report("insecure-link", f"<{tag} href> should use https: {href}")
            elif kind == "scheme" and urlsplit(href).scheme.lower() not in ("mailto", "tel"):
                self.report("unexpected-scheme", f"<{tag} href> uses an unexpected URL scheme: {href}")

        elif tag == "form":
            self.report("form-not-allowed", f"the site must not contain forms (action={a.get('action', '')!r})")

        elif tag == "base":
            if classify(a.get("href", "")) not in ("empty", "relative"):
                self.report("external-base", f"<base href> points outside the site: {a.get('href', '')}")

        elif tag == "meta":
            if a.get("http-equiv", "").lower() == "refresh":
                match = re.search(r"url\s*=\s*['\"]?([^'\";]+)", a.get("content", ""), re.I)
                if match and classify(match.group(1)) != "relative":
                    self.report("cross-origin-redirect", f"<meta refresh> redirects to an absolute URL: {match.group(1)}")
            prop = (a.get("property") or a.get("name") or "").lower()
            if prop in ("og:image", "og:image:url", "og:url", "twitter:image"):
                if classify(a.get("content", "")) != "external":
                    self.report("metadata-url", f"<meta {prop}> must be an absolute https URL: {a.get('content', '')!r}")

        if tag in ("script", "style"):
            self._text_tag = tag
            self._text_type = a.get("type", "").lower()
            self._text_line = self.getpos()[0]
            self._buffer = []
            if tag == "script" and a.get("src"):
                self._text_tag = None  # external file; scanned separately

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)
        if tag in ("script", "style"):
            self._text_tag = None

    def handle_data(self, data: str) -> None:
        if self._text_tag:
            self._buffer.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag != self._text_tag:
            return
        text = "".join(self._buffer)
        if tag == "style":
            self.check_css("<style>", text, self._text_line)
        elif self._text_type in ("application/ld+json", "application/json"):
            try:
                json.loads(text)
            except ValueError as exc:
                self.report("invalid-json", f"<script type={self._text_type}> is not valid JSON: {exc}", self._text_line)
        elif self._text_type in ("", "text/javascript", "module", "application/javascript"):
            self.check_script("inline <script>", text, self._text_line)
        self._text_tag = None

    def check_script(self, what: str, code: str, line: int) -> None:
        for violation in scan_js(code):
            self.report(violation[0], f"{what}: {violation[1]}", line)


def scan_js(code: str) -> list[tuple[str, str]]:
    """Return (rule, detail) for network use found in JavaScript source."""
    found: list[tuple[str, str]] = []
    for pattern, label in JS_NETWORK_APIS:
        if pattern.search(code):
            found.append(("dynamic-request", f"uses {label}"))
    for match in JS_URL_RE.finditer(code):
        url = match.group(1)
        if url.startswith(("http://www.w3.org/", "https://www.w3.org/")):
            continue  # XML namespace identifiers, never fetched
        found.append(("external-url-in-script", f"contains an absolute URL: {url}{known_third_party(url)}"))
    return found


def check_html_text(text: str, rel_file: str = "<memory>") -> list[Violation]:
    sink: list[Violation] = []
    parser = PageParser(rel_file, sink)
    parser.feed(text)
    parser.close()
    return sink


def check_css_text(text: str, rel_file: str = "<memory>") -> list[Violation]:
    sink: list[Violation] = []
    for kind, url in css_urls(text):
        k = classify(url)
        if k in ("external", "external-http", "scheme"):
            rule = "mixed-content" if k == "external-http" else "external-css"
            sink.append(Violation(rel_file, 0, rule, f"{kind} references {url}{known_third_party(url)}"))
    return sink


def check_js_text(text: str, rel_file: str = "<memory>") -> list[Violation]:
    return [Violation(rel_file, 0, rule, detail) for rule, detail in scan_js(text)]


def check_tree(root: Path) -> tuple[list[Violation], dict[str, int]]:
    if not root.is_dir():
        raise RuntimeError(f"{root} is not a directory")
    counts = {"html": 0, "css": 0, "js": 0, "svg": 0}
    violations: list[Violation] = []
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        rel = path.relative_to(root).as_posix()
        suffix = path.suffix.lower()
        if suffix in (".html", ".htm"):
            counts["html"] += 1
            violations.extend(check_html_text(path.read_text(encoding="utf-8"), rel))
        elif suffix == ".css":
            counts["css"] += 1
            violations.extend(check_css_text(path.read_text(encoding="utf-8"), rel))
        elif suffix in (".js", ".mjs"):
            counts["js"] += 1
            violations.extend(check_js_text(path.read_text(encoding="utf-8"), rel))
        elif suffix == ".svg":
            counts["svg"] += 1
            # SVG can embed scripts, styles and external references of its own.
            violations.extend(check_html_text(path.read_text(encoding="utf-8"), rel))
    if counts["html"] == 0:
        raise RuntimeError(f"{root} contains no HTML files; nothing was checked")
    return violations, counts


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("root", type=Path, help="built site directory, e.g. public")
    args = ap.parse_args(argv)
    try:
        violations, counts = check_tree(args.root)
    except Exception as exc:  # any failure to check is a failed check
        print(f"check-deps: ERROR: {exc}", file=sys.stderr)
        return 1
    summary = ", ".join(f"{n} {kind}" for kind, n in counts.items())
    if violations:
        for v in violations:
            print(v.format())
        print(f"check-deps: FAIL — {len(violations)} violation(s) in {summary}", file=sys.stderr)
        return 1
    print(f"check-deps: OK — {summary}; no external rendering dependencies")
    return 0


if __name__ == "__main__":
    sys.exit(main())
