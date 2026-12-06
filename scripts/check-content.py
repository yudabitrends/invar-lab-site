#!/usr/bin/env python3
"""Content, language and SEO gate for the built site.

Checks every generated page for:
  - required bilingual pages and a 404 page per language
  - <html lang>, exactly one <h1>, non-empty <title> and meta description
  - canonical on the primary host, reciprocal hreflang (en, zh-CN, x-default)
  - a language switch that leads to the same page in the other language
  - og:image present in the build
  - robots.txt / noindex consistent with the build environment
  - sitemap covers exactly the indexable pages
  - no placeholder text, no invented Chinese lab name, no retired subtitle
  - no mailto: address other than the confirmed contact_email in data/lab.yaml

Exit status: 0 = clean, 1 = problems found or the check could not run.
Standard library only.
"""
from __future__ import annotations

import argparse
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

REPO_ROOT = Path(__file__).resolve().parent.parent

REQUIRED_PATHS = [
    "", "about/", "research/", "programs/", "people/", "publications/",
    "projects/", "resources/", "news/", "join/", "contact/", "privacy/",
]
LANG_PREFIX = {"en": "", "zh-CN": "zh/"}

# Case-insensitive substrings that must never reach a public page.
FORBIDDEN_SUBSTRINGS = {
    "lorem ipsum": "placeholder text",
    "因瓦": "invented Chinese lab name",
    "invar 实验室": "invented Chinese lab name",
    "invar实验室": "invented Chinese lab name",
    "learning · inference · structure": "retired subtitle (must be Learning · Information · Structure)",
    "example.com": "placeholder domain",
    "example.org": "placeholder domain",
    "中文名待定": "internal placeholder",
    "待定": "internal placeholder",
    "待补充": "internal placeholder",
    "coming soon": "placeholder text",
    "敬请期待": "placeholder text",
}
# Case-sensitive whole words.
FORBIDDEN_WORDS = {"TODO": "internal marker", "TBD": "internal marker", "FIXME": "internal marker", "XXX": "internal marker"}
TEXT_ATTRS = {"alt", "title", "aria-label", "content", "placeholder"}


class Page(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.lang = None
        self.h1 = 0
        self.title = ""
        self.description = None
        self.robots = ""
        self.canonical: list[str] = []
        self.hreflang: dict[str, str] = {}
        self.og_image = None
        self.lang_switch: list[str] = []
        self.mailto: list[str] = []
        self.text: list[str] = []
        self._in_title = False
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}
        if tag == "html":
            self.lang = a.get("lang")
        elif tag == "h1":
            self.h1 += 1
        elif tag == "title":
            self._in_title = True
        elif tag in ("script", "style"):
            self._skip += 1
        elif tag == "meta":
            name = (a.get("name") or a.get("property") or "").lower()
            if name == "description":
                self.description = a.get("content", "")
            elif name == "robots":
                self.robots = a.get("content", "").lower()
            elif name == "og:image":
                self.og_image = a.get("content", "")
        elif tag == "link":
            rels = a.get("rel", "").lower().split()
            if "canonical" in rels:
                self.canonical.append(a.get("href", ""))
            if "alternate" in rels and a.get("hreflang"):
                self.hreflang[a["hreflang"]] = a.get("href", "")
        elif tag == "a":
            href = a.get("href", "")
            if "lang-switch" in a.get("class", "").split():
                self.lang_switch.append(href)
            if href.lower().startswith("mailto:"):
                self.mailto.append(href[7:].split("?")[0].strip().lower())
        for key in TEXT_ATTRS:
            if a.get(key):
                self.text.append(a[key])

    handle_startendtag = handle_starttag

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        elif tag in ("script", "style") and self._skip:
            self._skip -= 1

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        if not self._skip:
            self.text.append(data)


def read_scalar(path: Path, key: str) -> str | None:
    """Read a simple top-level `key: value` scalar from a YAML file (no YAML library needed)."""
    match = re.search(rf"^{re.escape(key)}:[ \t]*([^#\n]*)", path.read_text(encoding="utf-8"), re.M)
    if not match:
        return None
    value = match.group(1).strip().strip("\"'")
    return None if value in ("", "null", "~") else value


def url_of(rel: str) -> str:
    return "/" + (rel[: -len("index.html")] if rel.endswith("index.html") else rel)


def run(root: Path, base_url: str, environment: str) -> list[str]:
    if not root.is_dir():
        raise RuntimeError(f"{root} is not a directory")
    base = base_url.rstrip("/")
    host = urlsplit(base).hostname or ""
    problems: list[str] = []
    pages: dict[str, Page] = {}
    for path in sorted(root.rglob("*.html")):
        page = Page()
        page.feed(path.read_text(encoding="utf-8"))
        page.close()
        pages[path.relative_to(root).as_posix()] = page
    if not pages:
        raise RuntimeError(f"{root} contains no HTML files; nothing was checked")

    # required pages
    for lang, prefix in LANG_PREFIX.items():
        for p in REQUIRED_PATHS:
            if f"{prefix}{p}index.html" not in pages:
                problems.append(f"missing required page: /{prefix}{p} ({lang})")
        if f"{prefix}404.html" not in pages:
            problems.append(f"missing 404 page: /{prefix}404.html ({lang})")

    contact_email = read_scalar(REPO_ROOT / "data" / "lab.yaml", "contact_email")
    allowed_mail = {contact_email.lower()} if contact_email else set()
    indexable: set[str] = set()

    for rel, page in pages.items():
        is_zh = rel.startswith("zh/")
        is_404 = rel.endswith("404.html")
        expected_lang = "zh-CN" if is_zh else "en"
        url = url_of(rel)

        if page.lang != expected_lang:
            problems.append(f"{rel}: <html lang> is {page.lang!r}, expected {expected_lang!r}")
        if page.h1 != 1:
            problems.append(f"{rel}: has {page.h1} <h1> elements, expected exactly 1")
        if not page.title.strip():
            problems.append(f"{rel}: empty <title>")
        if not (page.description or "").strip():
            problems.append(f"{rel}: missing meta description")

        noindex = "noindex" in page.robots
        if is_404:
            if not noindex:
                problems.append(f"{rel}: 404 page must be noindex")
            if page.canonical:
                problems.append(f"{rel}: 404 page must not declare a canonical URL")
        else:
            if environment == "production" and noindex:
                problems.append(f"{rel}: production page is marked noindex")
            if environment != "production" and not noindex:
                problems.append(f"{rel}: non-production build must be noindex")
            if page.canonical != [base + url]:
                problems.append(f"{rel}: canonical is {page.canonical}, expected [{base + url!r}]")
            else:
                indexable.add(base + url)

            # hreflang: both languages + x-default, reciprocal
            other_rel = rel[3:] if is_zh else "zh/" + rel
            expected = {
                "en": base + url_of(other_rel if is_zh else rel),
                "zh-CN": base + url_of(rel if is_zh else other_rel),
            }
            expected["x-default"] = expected["en"]
            if other_rel not in pages:
                problems.append(f"{rel}: no translation at {other_rel}")
            elif page.hreflang != expected:
                problems.append(f"{rel}: hreflang is {page.hreflang}, expected {expected}")

            # language switch goes to the same page in the other language, root-relative
            if page.lang_switch != [url_of(other_rel)]:
                problems.append(f"{rel}: language switch is {page.lang_switch}, expected [{url_of(other_rel)!r}]")

            # og:image must exist in this build
            og = urlsplit(page.og_image or "")
            if og.scheme != "https" or (og.hostname or "") != host:
                problems.append(f"{rel}: og:image must be an absolute https URL on {host}: {page.og_image!r}")
            elif not (root / og.path.lstrip("/")).is_file():
                problems.append(f"{rel}: og:image file is missing from the build: {og.path}")

        for address in page.mailto:
            if address not in allowed_mail:
                problems.append(f"{rel}: mailto:{address} is not the confirmed contact_email in data/lab.yaml")

        text = "\n".join(page.text)
        lowered = text.lower()
        for needle, why in FORBIDDEN_SUBSTRINGS.items():
            if needle in lowered:
                problems.append(f"{rel}: contains \"{needle}\" ({why})")
        for word, why in FORBIDDEN_WORDS.items():
            if re.search(rf"\b{word}\b", text):
                problems.append(f"{rel}: contains \"{word}\" ({why})")

    # robots.txt
    robots_path = root / "robots.txt"
    if not robots_path.is_file():
        problems.append("robots.txt is missing")
    else:
        robots = robots_path.read_text(encoding="utf-8")
        blanket_block = re.search(r"^Disallow:\s*/\s*$", robots, re.M) is not None
        if environment == "production":
            if blanket_block:
                problems.append("robots.txt blocks the whole site in a production build")
            if f"Sitemap: {base}/sitemap.xml" not in robots:
                problems.append(f"robots.txt does not reference {base}/sitemap.xml")
        elif not blanket_block:
            problems.append("robots.txt must disallow everything in a non-production build")

    # sitemap covers exactly the indexable pages
    sitemap_urls: set[str] = set()
    index = root / "sitemap.xml"
    if not index.is_file():
        problems.append("sitemap.xml is missing")
    else:
        for xml in sorted(root.rglob("sitemap.xml")):
            if xml == index:
                continue
            sitemap_urls.update(re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", xml.read_text(encoding="utf-8")))
        if environment == "production":
            for missing in sorted(indexable - sitemap_urls):
                problems.append(f"sitemap: indexable page not listed: {missing}")
            for extra in sorted(sitemap_urls - indexable):
                problems.append(f"sitemap: lists a URL that is not an indexable page: {extra}")

    return problems


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("root", type=Path, help="built site directory, e.g. public")
    ap.add_argument("--base-url", help="site base URL; default: baseURL from hugo.yaml")
    ap.add_argument("--environment", default="production", help="build environment (production = indexable)")
    args = ap.parse_args(argv)
    try:
        base_url = args.base_url or read_scalar(REPO_ROOT / "hugo.yaml", "baseURL")
        if not base_url:
            raise RuntimeError("cannot determine the base URL")
        problems = run(args.root, base_url, args.environment)
    except Exception as exc:
        print(f"check-content: ERROR: {exc}", file=sys.stderr)
        return 1
    if problems:
        for p in problems:
            print(p)
        print(f"check-content: FAIL — {len(problems)} problem(s)", file=sys.stderr)
        return 1
    print(f"check-content: OK — pages, languages, metadata, sitemap and content rules ({args.environment})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
