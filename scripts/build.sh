#!/usr/bin/env bash
# Reproducible build + static QA for the INVAR Lab site.
# Works on Linux CI and on local Bash (Git Bash / WSL / macOS).
#
#   scripts/build.sh                         production build (indexable)
#   HUGO_ENVIRONMENT=preview scripts/build.sh    preview build (noindex, robots closed)
#   PYTHON=/path/to/python scripts/build.sh      choose the Python interpreter
#
# Fails on: wrong Hugo version, any Hugo warning, external dependencies,
# broken internal links, content/SEO rule violations, missing key pages.
set -euo pipefail
cd "$(dirname "$0")/.."

export TZ=UTC
export HUGO_ENVIRONMENT="${HUGO_ENVIRONMENT:-production}"

# --- tools ------------------------------------------------------------------
PYTHON="${PYTHON:-}"
if [ -z "$PYTHON" ]; then
  for candidate in python3 python; do
    if command -v "$candidate" >/dev/null 2>&1 \
       && "$candidate" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' >/dev/null 2>&1; then
      PYTHON="$candidate"
      break
    fi
  done
fi
if [ -z "$PYTHON" ]; then
  echo "build: ERROR: Python >= 3.10 not found. Install it or set PYTHON=/path/to/python." >&2
  exit 1
fi

if ! command -v hugo >/dev/null 2>&1; then
  echo "build: ERROR: hugo not found on PATH (need version $(cat .hugo-version))." >&2
  exit 1
fi
want="$(tr -d '[:space:]' < .hugo-version)"
have="$(hugo version | sed -E 's/^hugo v([0-9]+\.[0-9]+\.[0-9]+).*/\1/')"
if [ "$want" != "$have" ]; then
  echo "build: ERROR: Hugo $have is installed but .hugo-version locks $want. Refusing an unlocked build." >&2
  exit 1
fi

# --- build ------------------------------------------------------------------
# public/ is inside this repository, so --cleanDestinationDir cannot touch user files.
# Drafts and future-dated pages are deliberately excluded (no --buildDrafts/--buildFuture).
echo "build: Hugo $have, environment=$HUGO_ENVIRONMENT, python=$("$PYTHON" -c 'import platform; print(platform.python_version())')"
hugo --gc --minify --cleanDestinationDir --destination public --panicOnWarning --printPathWarnings

# --- static QA ----------------------------------------------------------------
"$PYTHON" scripts/release-manifest.py public
"$PYTHON" scripts/check-deps.py public
"$PYTHON" scripts/check-links.py public
"$PYTHON" scripts/check-content.py public --environment "$HUGO_ENVIRONMENT"
test -s public/index.html
test -s public/zh/index.html
test -s public/404.html
test -s public/release.json

echo "build: OK — public/ is ready ($(find public -type f | wc -l | tr -d ' ') files)"
