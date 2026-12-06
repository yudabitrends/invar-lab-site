#!/usr/bin/env python3
"""Write release.json into the built site and a SHA-256 manifest beside it.

  release-manifest.py public                      # write public/release.json + build/release-manifest.json
  release-manifest.py public --verify MANIFEST    # recompute hashes and compare with MANIFEST

public/release.json is served by the site (non-sensitive: commit, schema,
tool version). The manifest lists every file in the output directory with its
size and SHA-256; it lives OUTSIDE the output directory, so it never hashes
itself. Only stable inputs are used (commit id and commit time), never the
wall clock or random values, so the same commit produces the same output.

Exit status: 0 = written / verified, 1 = error or verification mismatch.
Standard library only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

SCHEMA = 1
REPO_ROOT = Path(__file__).resolve().parent.parent


def git(*args: str) -> str | None:
    try:
        out = subprocess.run(["git", *args], cwd=REPO_ROOT, capture_output=True, text=True, check=True)
    except (OSError, subprocess.CalledProcessError):
        return None
    return out.stdout.strip()


def release_info() -> dict:
    commit = os.environ.get("GITHUB_SHA") or git("rev-parse", "HEAD")
    commit_time = git("show", "-s", "--format=%cI", commit) if commit else None
    status = git("status", "--porcelain")
    hugo_version = (REPO_ROOT / ".hugo-version").read_text(encoding="utf-8").strip()
    return {
        "schema": SCHEMA,
        "site": "invar-lab-site",
        "commit": commit or "uncommitted",
        "commit_short": commit[:12] if commit else "uncommitted",
        "commit_time": commit_time,
        # True when the working tree had uncommitted changes at build time.
        # Production deploys require a clean tree (see deploy workflow).
        "dirty": bool(status) if status is not None else True,
        "hugo_version": hugo_version,
    }


def hash_tree(root: Path) -> list[dict]:
    files = []
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        data = path.read_bytes()
        files.append({
            "path": path.relative_to(root).as_posix(),
            "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
        })
    return files


def tree_digest(files: list[dict]) -> str:
    digest = hashlib.sha256()
    for entry in files:
        digest.update(f"{entry['sha256']}  {entry['path']}\n".encode("utf-8"))
    return digest.hexdigest()


def write(root: Path, out: Path) -> int:
    if not root.is_dir() or not any(root.iterdir()):
        print(f"release-manifest: ERROR: {root} is missing or empty", file=sys.stderr)
        return 1
    info = release_info()
    (root / "release.json").write_text(json.dumps(info, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    files = hash_tree(root)
    manifest = {
        "schema": SCHEMA,
        "release": info,
        "file_count": len(files),
        "total_bytes": sum(f["bytes"] for f in files),
        "tree_sha256": tree_digest(files),
        "files": files,
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    print(f"release-manifest: OK — commit {info['commit_short']}{' (dirty tree)' if info['dirty'] else ''}, "
          f"{manifest['file_count']} files, {manifest['total_bytes']} bytes, tree {manifest['tree_sha256'][:16]}… -> {out.as_posix()}")
    return 0


def verify(root: Path, manifest_path: Path) -> int:
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        expected = {f["path"]: f["sha256"] for f in manifest["files"]}
    except Exception as exc:
        print(f"release-manifest: ERROR: cannot read manifest {manifest_path}: {exc}", file=sys.stderr)
        return 1
    if not root.is_dir():
        print(f"release-manifest: ERROR: {root} is not a directory", file=sys.stderr)
        return 1
    actual = {f["path"]: f["sha256"] for f in hash_tree(root)}
    problems = []
    for path in sorted(set(expected) | set(actual)):
        if path not in actual:
            problems.append(f"missing: {path}")
        elif path not in expected:
            problems.append(f"unexpected: {path}")
        elif actual[path] != expected[path]:
            problems.append(f"changed: {path}")
    if problems:
        for p in problems:
            print(p)
        print(f"release-manifest: FAIL — {len(problems)} difference(s) from {manifest_path.as_posix()}", file=sys.stderr)
        return 1
    print(f"release-manifest: VERIFIED — {len(actual)} files match {manifest_path.as_posix()} "
          f"(commit {manifest.get('release', {}).get('commit_short', '?')})")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("root", type=Path, help="built site directory, e.g. public")
    ap.add_argument("--out", type=Path, default=REPO_ROOT / "build" / "release-manifest.json",
                    help="manifest path (must be outside the site directory)")
    ap.add_argument("--verify", type=Path, metavar="MANIFEST", help="verify the directory against a manifest")
    args = ap.parse_args(argv)
    if args.verify:
        return verify(args.root, args.verify)
    if args.root.resolve() in [args.out.resolve(), *args.out.resolve().parents]:
        print("release-manifest: ERROR: --out must be outside the site directory", file=sys.stderr)
        return 1
    return write(args.root, args.out)


if __name__ == "__main__":
    sys.exit(main())
