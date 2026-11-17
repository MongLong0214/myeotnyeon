#!/bin/bash
# Restart the Aside REPL (exact-PID cleanup of our own tail feeders) and load all helper functions. Prints sessionDir
# and writes it to ./session_dir (send.sh reads it after an idle-close recovery). REPL_NO_RECOVER stops send.sh from
# recursing into this script while it loads helpers.
export REPL_NO_RECOVER=1
W=$(cd "$(dirname "$0")" && pwd)
for p in $(pgrep -f "tail -f $W/in"); do kill "$p"; done
rm -f "$W/in"
SD=$("$W/repl_start.sh"); mkdir -p "$SD/files"; printf '%s\n' "$SD" > "$W/session_dir"
"$W/send.sh" 'var st = await openTab("https://studio.youtube.com/channel/UCw5vw6Yf-tV9klm05p-0O0A/videos/short"); await new Promise(r=>setTimeout(r,8000)); console.log("CH="+await st.evaluate(()=>document.querySelector("#entity-name")?.innerText?.trim()))' 14 | grep -o 'CH=.*'
for f in upfn.js upfn12.js link.js thumb.js sched.js mk2.js priv.js sw.js; do "$W/send.sh" "$(tr -d '\n' < "$W/$f")" 2 >/dev/null; done
"$W/evalload.sh" "$W/lang.js" >/dev/null
"$W/evalload.sh" "$W/upM.js" >/dev/null
echo "SD=$SD"
