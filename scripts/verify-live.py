#!/usr/bin/env python3
"""Compare deployed hosts with a release manifest (post-deploy verification).

  verify-live.py --manifest build/release-manifest.json \
      --host www.invarlab.org --host cn.invarlab.org [--report reports/live.json]

For every host this checks, over HTTPS with normal certificate validation:
  - /release.json reports the same commit as the manifest
  - every file in the manifest is served byte-identical (SHA-256)
  - an unknown path returns a real HTTP 404
  - the security headers are present (reported as warnings when missing)
and, across hosts, that they all serve the same commit.

It never disables TLS verification and never claims success for a host it
could not reach. A probe from one machine says nothing about other regions:
mainland China reachability must be measured from mainland networks.

Exit status: 0 = every host matches, 1 = mismatch, unreachable host, or error.
Standard library only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

# Hosting configuration files that platforms consume instead of serving.
NOT_SERVED = {"_headers", "_redirects", "edgeone.json"}
EXPECTED_HEADERS = ["content-security-policy", "x-content-type-options", "referrer-policy", "x-frame-options"]
USER_AGENT = "release-verify/1.0"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def fetch(url: str, timeout: float, follow: bool = True):
    """Return (status, headers, body). Network errors raise."""
    opener = urllib.request.build_opener() if follow else urllib.request.build_opener(NoRedirect())
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept-Encoding": "identity"})
    try:
        with opener.open(request, timeout=timeout) as response:
            return response.status, {k.lower(): v for k, v in response.headers.items()}, response.read()
    except urllib.error.HTTPError as exc:
        return exc.code, {k.lower(): v for k, v in exc.headers.items()}, exc.read()


def url_for(host: str, path: str) -> str:
    if path == "index.html":
        path = ""
    elif path.endswith("/index.html"):
        path = path[: -len("index.html")]
    return f"https://{host}/{path}"


def check_host(host: str, manifest: dict, timeout: float) -> dict:
    result = {"host": host, "commit": None, "errors": [], "warnings": [], "files_checked": 0, "files_differ": []}
    expected_commit = manifest["release"]["commit"]
    try:
        status, headers, body = fetch(f"https://{host}/release.json", timeout)
    except Exception as exc:
        result["errors"].append(f"cannot fetch release.json: {exc.__class__.__name__}: {exc}")
        return result
    if status != 200:
        result["errors"].append(f"release.json returned HTTP {status}")
        return result
    try:
        result["commit"] = json.loads(body)["commit"]
    except Exception:
        result["errors"].append("release.json is not valid JSON")
        return result
    if result["commit"] != expected_commit:
        result["errors"].append(f"serves commit {result['commit']}, expected {expected_commit}")

    for entry in manifest["files"]:
        path = entry["path"]
        if path in NOT_SERVED:
            continue
        try:
            status, _, body = fetch(url_for(host, path), timeout)
        except Exception as exc:
            result["errors"].append(f"{path}: {exc.__class__.__name__}: {exc}")
            continue
        result["files_checked"] += 1
        if status != 200:
            result["files_differ"].append(f"{path}: HTTP {status}")
        elif hashlib.sha256(body).hexdigest() != entry["sha256"]:
            # e.g. a platform rewriting or injecting into HTML — must be explained, not ignored
            result["files_differ"].append(f"{path}: content differs from the build ({len(body)} bytes served, {entry['bytes']} built)")
    if result["files_differ"]:
        result["errors"].append(f"{len(result['files_differ'])} file(s) differ from the manifest")

    try:
        status, _, _ = fetch(f"https://{host}/__verify-live-missing-page__/", timeout)
        if status != 404:
            result["errors"].append(f"unknown path returned HTTP {status}, expected a real 404")
    except Exception as exc:
        result["errors"].append(f"404 probe failed: {exc}")

    try:
        _, headers, _ = fetch(f"https://{host}/", timeout)
        for name in EXPECTED_HEADERS:
            if name not in headers:
                result["warnings"].append(f"response header missing: {name}")
        result["server"] = headers.get("server", "")
    except Exception as exc:
        result["warnings"].append(f"header probe failed: {exc}")

    try:
        status, headers, _ = fetch(f"http://{host}/", timeout, follow=False)
        location = headers.get("location", "")
        if status not in (301, 302, 307, 308) or not location.startswith(f"https://{host}"):
            result["warnings"].append(f"http:// does not redirect to https on the same host (HTTP {status}, Location {location!r})")
    except Exception as exc:
        result["warnings"].append(f"http redirect probe failed: {exc.__class__.__name__}")
    return result


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--manifest", type=Path, required=True)
    ap.add_argument("--host", action="append", required=True, help="host name to verify (repeatable)")
    ap.add_argument("--timeout", type=float, default=20.0)
    ap.add_argument("--report", type=Path, help="write a JSON report here")
    args = ap.parse_args(argv)
    try:
        manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
        manifest["release"]["commit"], manifest["files"]
    except Exception as exc:
        print(f"verify-live: ERROR: cannot read manifest: {exc}", file=sys.stderr)
        return 1

    results = [check_host(host, manifest, args.timeout) for host in args.host]
    ok = True
    for r in results:
        state = "OK" if not r["errors"] else "FAIL"
        print(f"[{state}] {r['host']}: commit={r['commit']}, files checked={r['files_checked']}")
        for line in r["files_differ"]:
            print(f"    differs: {line}")
        for line in r["errors"]:
            print(f"    error: {line}")
        for line in r["warnings"]:
            print(f"    warning: {line}")
        ok = ok and not r["errors"]
    commits = {r["commit"] for r in results}
    if len(commits) > 1:
        print(f"verify-live: hosts serve different commits: {sorted(str(c) for c in commits)}")
        ok = False
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps({"expected_commit": manifest["release"]["commit"], "hosts": results}, indent=2) + "\n", encoding="utf-8")
    print(f"verify-live: {'OK — all hosts match the manifest' if ok else 'FAIL'}", file=sys.stdout if ok else sys.stderr)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
