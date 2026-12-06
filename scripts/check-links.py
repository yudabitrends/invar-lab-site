#!/usr/bin/env python3
"""Check every internal link, resource and anchor in the built site.

- <a href>, resources (script/link/img/source/...) and srcset entries that point
  inside the site must resolve to a file in the output directory.
- #fragments must match an id (or <a name>) in the target page.
- sitemap <loc> and RSS <link> entries on the site's own host must exist.
- External links are counted, never fetched by default. With --external they
  are requested and failures are reported as WARNINGS only, because many
  academic sites refuse automated clients.

Exit status: 0 = all internal references resolve, 1 = broken reference or the
check could not run. Standard library only.
"""
from __future__ import annotations

import argparse
import re
import sys
import urllib.error
import urllib.request
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit

URL_ATTRS = {
    "a": ["href"], "area": ["href"], "link": ["href"], "script": ["src"],
    "img": ["src"], "source": ["src"], "video": ["src", "poster"], "audio": ["src"],
    "track": ["src"], "iframe": ["src"], "embed": ["src"], "object": ["data"],
    "use": ["href", "xlink:href"], "image": ["href", "xlink:href"], "input": ["src"],
}
SRCSET_TAGS = {"img", "source"}
LOC_RE = re.compile(r"<(?:loc|link|guid)>\s*([^<\s]+)\s*</(?:loc|link|guid)>")


class Collector(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.ids: set[str] = set()
        self.refs: list[tuple[int, str, str]] = []  # (line, description, url)

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}
        if a.get("id"):
            self.ids.add(a["id"])
        if tag == "a" and a.get("name"):
            self.ids.add(a["name"])
        if tag == "link":
            rels = set(a.get("rel", "").lower().split())
            if rels & {"canonical", "alternate"} and urlsplit(a.get("href", "")).scheme:
                return  # absolute metadata on the primary host; verified by check-content.py
        for attr in URL_ATTRS.get(tag, []):
            if attr in a:
                self.refs.append((self.getpos()[0], f"<{tag} {attr}>", a[attr]))
        if tag in SRCSET_TAGS and a.get("srcset"):
            for candidate in a["srcset"].split(","):
                candidate = candidate.strip()
                if candidate:
                    self.refs.append((self.getpos()[0], f"<{tag} srcset>", candidate.split()[0]))

    handle_startendtag = handle_starttag


def url_path_of(file_rel: PurePosixPath) -> PurePosixPath:
    """URL path served for a file: a/index.html -> /a/ ; b.html -> /b.html."""
    if file_rel.name == "index.html":
        parent = file_rel.parent.as_posix()
        return PurePosixPath("/" if parent == "." else f"/{parent}/")
    return PurePosixPath(f"/{file_rel.as_posix()}")


def resolve(root: Path, page_rel: PurePosixPath, raw_path: str) -> Path | None:
    """Map a URL path (root-relative or relative to the page) to a file, or None."""
    path = unquote(raw_path)
    if path.startswith("/"):
        target = PurePosixPath(path)
    else:
        base_dir = PurePosixPath("/") / page_rel.parent
        target = base_dir / path
    parts: list[str] = []
    for part in target.parts[1:]:
        if part == "..":
            if not parts:
                return None  # escapes the site root
            parts.pop()
        elif part != ".":
            parts.append(part)
    candidate = root.joinpath(*parts) if parts else root
    if path.endswith("/") or candidate.is_dir():
        candidate = candidate / "index.html"
    return candidate if candidate.is_file() else None


def check_tree(root: Path, site_hosts: set[str]):
    if not root.is_dir():
        raise RuntimeError(f"{root} is not a directory")
    pages: dict[PurePosixPath, Collector] = {}
    for path in sorted(root.rglob("*.html")):
        collector = Collector()
        collector.feed(path.read_text(encoding="utf-8"))
        collector.close()
        pages[PurePosixPath(path.relative_to(root).as_posix())] = collector
    if not pages:
        raise RuntimeError(f"{root} contains no HTML files; nothing was checked")

    broken: list[str] = []
    external: dict[str, list[str]] = {}
    checked = 0

    for page_rel, collector in pages.items():
        for line, what, url in collector.refs:
            url = url.strip()
            parts = urlsplit(url)
            if parts.scheme in ("mailto", "tel", "data"):
                continue
            if parts.scheme or url.startswith("//"):
                host = (parts.hostname or "").lower()
                if host in site_hosts:
                    broken.append(f"{page_rel}:{line}: {what} uses an absolute URL to this site ({url}); "
                                  "use a root-relative path so the mirror stays on its own host")
                else:
                    external.setdefault(url, []).append(f"{page_rel}:{line}")
                continue
            checked += 1
            target_rel = page_rel
            if parts.path:
                target = resolve(root, page_rel, parts.path)
                if target is None:
                    broken.append(f"{page_rel}:{line}: {what} -> {url} (no such file)")
                    continue
                target_rel = PurePosixPath(target.relative_to(root).as_posix())
            if parts.fragment and target_rel in pages:
                if unquote(parts.fragment) not in pages[target_rel].ids:
                    broken.append(f"{page_rel}:{line}: {what} -> {url} (no element with id \"{parts.fragment}\")")

    # sitemap and feed entries must exist as files
    for xml in sorted(root.rglob("*.xml")):
        rel = xml.relative_to(root).as_posix()
        for loc in LOC_RE.findall(xml.read_text(encoding="utf-8")):
            parts = urlsplit(loc)
            if (parts.hostname or "").lower() not in site_hosts:
                continue
            checked += 1
            if resolve(root, PurePosixPath("index.html"), parts.path or "/") is None:
                broken.append(f"{rel}: lists {loc} but the site has no such page")

    return broken, external, checked, len(pages)


def probe_external(external: dict[str, list[str]], timeout: float) -> list[str]:
    warnings = []
    for url in sorted(external):
        if not url.startswith("https://"):
            warnings.append(f"{url}: not https (first used at {external[url][0]})")
            continue
        request = urllib.request.Request(url, method="GET", headers={"User-Agent": "link-check/1.0"})
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                if response.status >= 400:
                    warnings.append(f"{url}: HTTP {response.status} (first used at {external[url][0]})")
        except urllib.error.HTTPError as exc:
            warnings.append(f"{url}: HTTP {exc.code} (first used at {external[url][0]})")
        except Exception as exc:  # network errors are warnings, never failures
            warnings.append(f"{url}: {exc.__class__.__name__}: {exc} (first used at {external[url][0]})")
    return warnings


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("root", type=Path, help="built site directory, e.g. public")
    ap.add_argument("--site-host", action="append", default=[],
                    help="host name(s) of this site; default www.invarlab.com, cn.invarlab.com, invarlab.com")
    ap.add_argument("--external", action="store_true", help="also request external links (warnings only)")
    ap.add_argument("--timeout", type=float, default=15.0)
    args = ap.parse_args(argv)
    hosts = {h.lower() for h in args.site_host} or {"www.invarlab.com", "cn.invarlab.com", "invarlab.com"}
    try:
        broken, external, checked, page_count = check_tree(args.root, hosts)
    except Exception as exc:
        print(f"check-links: ERROR: {exc}", file=sys.stderr)
        return 1
    if args.external:
        for warning in probe_external(external, args.timeout):
            print(f"WARNING external: {warning}")
    if broken:
        for item in broken:
            print(item)
        print(f"check-links: FAIL — {len(broken)} broken internal reference(s)", file=sys.stderr)
        return 1
    print(f"check-links: OK — {page_count} pages, {checked} internal references resolved, "
          f"{len(external)} distinct external link(s) "
          f"{'probed (warnings only)' if args.external else 'not fetched'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
