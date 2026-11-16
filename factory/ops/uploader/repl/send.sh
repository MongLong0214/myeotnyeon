#!/bin/bash
# send.sh '<one line of JS>' [wait-seconds]. Aside closes a REPL session after 30 min idle (REPL_SESSION_IDLE_TTL_MS)
# and deletes its session dir. On "REPL session not found": recover ONCE via restart_all.sh (writes ./session_dir),
# re-stage REPL_STAGE="src dst ..." into <session_dir>/files/, and for channel commands switch to REPL_HANDLE and
# require #entity-name == REPL_CHANNEL_NAME (else exit 3, no re-send). Second loss -> exit 4. No keepalive.
W=$(cd "$(dirname "$0")" && pwd)
raw() { local L0; L0=$(wc -l < "$W/out.log"); printf '%s\n' "$1" > "$W/in"; sleep "${2:-4}"; sed 's/\x1b\[[0-9;]*m//g' "$W/out.log" | tail -n +$((L0 + 1)); }
OUT=$(raw "$1" "${2:-4}")
if [ -n "${REPL_NO_RECOVER:-}" ] || ! grep -q "REPL session not found" <<<"$OUT"; then printf '%s\n' "$OUT"; exit 0; fi
echo "send.sh: REPL session not found; recovering once" >&2
REPL_NO_RECOVER=1 "$W/restart_all.sh" > "$W/restart.out" 2>&1
SD=$(cat "$W/session_dir" 2>/dev/null); [ -d "$SD/files" ] || { echo "send.sh: recovery failed" >&2; exit 4; }
grep -q '\./files/' <<<"$1" && [ -z "${REPL_STAGE:-}" ] && { echo "send.sh: ./files/ used but REPL_STAGE unset" >&2; exit 3; }
CMD=$1; WAIT=${2:-4}; set -- ${REPL_STAGE:-}
while [ $# -ge 2 ]; do cp "$1" "$SD/files/$2" || exit 3; shift 2; done
if grep -qE 'upM\(|up\(|setPrivate\(|studio\.youtube' <<<"$CMD" || [ -n "${REPL_CHANNEL_NAME:-}" ]; then
  [ -n "${REPL_HANDLE:-}" ] && [ -n "${REPL_CHANNEL_ID:-}" ] && [ -n "${REPL_CHANNEL_NAME:-}" ] || { echo "send.sh: need REPL_HANDLE/REPL_CHANNEL_ID/REPL_CHANNEL_NAME" >&2; exit 3; }
  CH=$(raw "var __ok = await switchTo(\"$REPL_HANDLE\"); await st.goto(\"https://studio.youtube.com/channel/$REPL_CHANNEL_ID/videos/short\"); await new Promise(r=>setTimeout(r,8000)); console.log(\"RCH=\"+await st.evaluate(()=>document.querySelector(\"#entity-name\")?.innerText?.trim()))" 30 | sed -n 's/.*RCH=//p' | head -1)
  [ "$CH" = "$REPL_CHANNEL_NAME" ] || { echo "send.sh: identity '$CH' != '$REPL_CHANNEL_NAME'" >&2; exit 3; }
fi
OUT=$(raw "$CMD" "$WAIT"); printf '%s\n' "$OUT"
grep -q "REPL session not found" <<<"$OUT" && exit 4; exit 0
