#!/usr/bin/env bash
# MegHA OS - double-click this on macOS (.command), or run: bash start-megha.command
# First run: if the Mac has no Python of its own, this fetches a private copy into
# this folder (about 25 MB, no installer, no admin password, no Xcode), then asks a
# few questions about you, then your model keys. After that: straight to work.
set -e
set -o pipefail
cd "$(dirname "$0")"

# Where a real Python usually lives. Apple's /usr/bin/python3 is a stub whose only
# job is to offer you a 2 GB Xcode download, so it must never win on PATH. This
# line is why a python.org or Homebrew Python is found before Apple's stub.
export PATH="/usr/local/bin:/opt/homebrew/bin:/Library/Frameworks/Python.framework/Versions/Current/bin:$PATH"

# The private runtime this file fetches when a machine has no Python at all.
# Layout verified: the tarball unpacks to python/bin/python3.
RUNTIME_TAG="20261013"
RUNTIME_VER="3.12.15"

PY=""

py_works() {
  # Run it and ask its version. A stub answers nothing - which is exactly the
  # failure this guards: on a fresh Mac `command -v python3` succeeds, the
  # dashboard line prints, and then the command dies inside Xcode's installer.
  "$1" -c 'import sys; sys.exit(0 if sys.version_info[:2] >= (3, 8) else 1)' >/dev/null 2>&1
}

for candidate in python3 python python3.13 python3.12 python3.11 "$PWD/runtime/python/bin/python3"; do
  if command -v "$candidate" >/dev/null 2>&1 && py_works "$candidate"; then
    PY="$candidate"
    break
  fi
done

if [ -z "$PY" ] && [ "$(uname -s)" = "Darwin" ]; then
  case "$(uname -m)" in
    arm64)  TRIPLE="aarch64-apple-darwin" ;;
    x86_64) TRIPLE="x86_64-apple-darwin" ;;
    *)      TRIPLE="" ;;
  esac
  if [ -n "$TRIPLE" ]; then
    echo
    echo "  This Mac has no Python of its own yet, so MegHA OS is fetching one"
    echo "  into this folder: about 25 MB, one time, no installer, no admin"
    echo "  password, nothing else on your Mac touched."
    echo
    echo "  If macOS is offering to install Xcode developer tools right now, you"
    echo "  do not need them - either say no, or just let this finish first."
    echo
    ASSET="cpython-${RUNTIME_VER}+${RUNTIME_TAG}-${TRIPLE}-install_only.tar.gz"
    URL="https://github.com/astral-sh/python-build-standalone/releases/download/${RUNTIME_TAG}/${ASSET}"
    # Straight from the wire into a staging folder: no leftover tarball, and an
    # interrupted download lands somewhere harmless instead of looking like a
    # working runtime. Nothing here ever deletes anything - a previous copy is
    # moved aside, not removed.
    if mkdir -p runtime.tmp && curl -fL --progress-bar \
         "$URL" | tar -xz -C runtime.tmp; then
      if [ -e runtime ]; then mv runtime runtime.old; fi
      mv runtime.tmp runtime
      if py_works "$PWD/runtime/python/bin/python3"; then
        PY="$PWD/runtime/python/bin/python3"
      fi
    else
      rm -rf runtime.tmp
    fi
  fi
fi

if [ -z "$PY" ]; then
  echo
  echo "  MegHA OS needs Python 3.8 or newer and could not find one on this Mac."
  echo
  echo "  The easy install, no developer tools needed:"
  echo "    1. Go to python.org/downloads"
  echo "    2. Download the macOS installer and double-click it"
  echo "    3. Click Continue through the questions"
  echo "    4. Double-click this file again"
  echo
  echo "  If macOS offers the Xcode command line tools, you can decline: they are"
  echo "  about 2 GB and MegHA OS does not use them."
  echo
  read -r -p "  Press return to close."
  exit 1
fi

echo
echo "  MegHA OS - starting your workplace..."
echo

# The folder ships with a sample profile - somebody else's job. This asks the
# eight questions and moves the sample to archive/ (never deleted); --if-needed
# makes it a no-op after the first time, so it never asks twice.
"$PY" megha.py init --fresh --if-needed

if ! "$PY" megha.py doctor; then
  echo
  echo "  The install check reported a problem above."
  read -r -p "  Press return to close."
  exit 1
fi

echo
echo "  Opening the dashboard. Leave this window open all day."
echo "  It keeps itself alive and tidy, and only stops when you close it."
echo
exec "$PY" megha.py serve --open
