#!/bin/zsh
# Daily X bookmark sync (launchd ai.xb.daily). Starts Ollama only if it is not already up,
# and stops only the server this script started.
set -u
XB="$(cd "$(dirname "$0")" && pwd)/xb.py"
started=""
if ! curl -s -m 3 http://127.0.0.1:11434/api/version >/dev/null; then
  /opt/homebrew/bin/ollama serve >/dev/null 2>&1 &
  started=$!
  for i in {1..30}; do curl -s -m 2 http://127.0.0.1:11434/api/version >/dev/null && break; sleep 1; done
fi
/usr/bin/env python3 "$XB" daily
rc=$?
[ -n "$started" ] && kill "$started" 2>/dev/null
exit $rc
