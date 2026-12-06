#!/usr/bin/env bash
# Install the exact Hugo version from .hugo-version on Linux x86_64 (CI),
# verifying the archive against the checksum pinned in scripts/hugo-checksums.txt.
# No third-party GitHub Action is involved.
set -euo pipefail
cd "$(dirname "$0")/.."

version="$(tr -d '[:space:]' < .hugo-version)"
platform="$(uname -s)-$(uname -m)"
case "$platform" in
  Linux-x86_64) asset="hugo_${version}_linux-amd64.tar.gz" ;;
  *)
    echo "install-hugo: unsupported platform $platform. Install Hugo $version manually (see README.md)." >&2
    exit 1
    ;;
esac

expected="$(awk -v file="$asset" '$2 == file { print $1 }' scripts/hugo-checksums.txt)"
if [ -z "$expected" ]; then
  echo "install-hugo: no pinned checksum for $asset in scripts/hugo-checksums.txt" >&2
  exit 1
fi

dest="${HUGO_INSTALL_DIR:-$HOME/.local/bin}"
mkdir -p "$dest"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

curl -fsSL --retry 3 --retry-delay 2 -o "$tmp/$asset" \
  "https://github.com/gohugoio/hugo/releases/download/v${version}/${asset}"
echo "${expected}  ${tmp}/${asset}" | sha256sum --check --strict -
tar -xzf "$tmp/$asset" -C "$tmp" hugo
install -m 0755 "$tmp/hugo" "$dest/hugo"

if [ -n "${GITHUB_PATH:-}" ]; then
  echo "$dest" >> "$GITHUB_PATH"
fi
"$dest/hugo" version
