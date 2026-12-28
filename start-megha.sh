#!/usr/bin/env bash
# MegHA OS - double-click this on macOS (.command) or run ./start-megha.sh
# Checks Python, verifies the install, then opens the dashboard.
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
"$PY" megha.py init --fresh --if-needed
if ! "$PY" megha.py doctor; then
  echo
  echo "  The install check reported a problem above. Nothing was started."
  read -r -p "Press return to close."
  exit 1
fi

URL="http://127.0.0.1:8765"
echo
echo "  Opening $URL  -  leave this window open."
echo "  Press Ctrl-C to stop."
echo
( sleep 2; (open "$URL" 2>/dev/null || xdg-open "$URL" 2>/dev/null) & ) &
exec "$PY" megha.py serve
