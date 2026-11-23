#!/bin/bash
# Start one persistent `aside repl` on the owner profile, fed through a FIFO. Prints the session dir.
# Files for setInputFiles must sit inside that session dir (Aside refuses paths outside it).
set -u
W=$(cd "$(dirname "$0")" && pwd); export PATH="$HOME/.local/bin:$PATH"
rm -f "$W/in"; mkfifo "$W/in"; : > "$W/out.log"
(tail -f "$W/in" | aside repl --profile "${ASIDE_BODYINSIDE_PROFILE:-4b6c023d-0ed4-4c22-86a6-6d56aa50fd3c}" > "$W/out.log" 2>&1 &)
for i in $(seq 1 30); do grep -q '^sessionDir:' "$W/out.log" && break; sleep 0.5; done
sed -n 's/^sessionDir: //p' "$W/out.log" | head -1
