#!/usr/bin/env bash
# MegHA OS - double-click this on macOS (.command) or run ./start-megha.command
# First run: a short welcome interview, then your keys. After that: straight to work.
set -e
cd "$(dirname "$0")"

PY=""
for candidate in python3 python; do
  if command -v "$candidate" >/dev/null 2>&1; then PY="$candidate"; break; fi
done
if [ -z "$PY" ]; then
  echo "Python 3.8+ is required. Install it from https://www.python.org/downloads/ then try again."
  read -r -p "Press return to close."
  exit 1
fi

echo
echo "  MegHA OS - starting your workplace..."
echo

if [ ! -f "profile/self.md" ]; then
  echo "  First run: a few questions about you and your work, then your model keys."
  echo
  "$PY" megha.py init
fi

if ! "$PY" megha.py doctor; then
  echo
  echo "  The install check reported a problem above."
  read -r -p "Press return to close."
  exit 1
fi

echo
echo "  Opening the dashboard. Leave this window open all day."
echo "  It keeps itself alive and tidy, and only stops when you close it."
echo
exec "$PY" megha.py serve --open
