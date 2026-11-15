#!/bin/zsh
# Exit when the CEO posts in the myeotnyeon Buzz room after SINCE (unix ts).
# ACP-ROLE-WAKE is disabled for the CTO session (acp-ops-manual §10), so nothing
# wakes the session when a CEO reply lands. Start this with run_in_background
# right after every CEO request; its exit is the wake signal. One shell, no model
# tokens while waiting.
# Usage: await_ceo.sh [since_ts=now] [max_hours=12]
CH=be82cbde-f6b5-48f9-9386-1de7cf995e40
CEO=2adaf98f7619e39d9640faf2557040e75b6de6024b26847ac9dcc94b1961284d
SINCE=${1:-$(date +%s)}
END=$(( $(date +%s) + ${2:-12} * 3600 ))
while (( $(date +%s) < END )); do
  OUT=$(BUZZ_IDENTITY=cto-myeotnyeon buzz messages get --channel $CH --since $SINCE --limit 20 2>/dev/null | python3 -c "
import sys,json
try: ms=json.loads(sys.stdin.read())
except Exception: sys.exit(1)
for m in (ms if isinstance(ms,list) else []):
    if m.get('pubkey')=='$CEO' and int(m.get('created_at',0))>$SINCE:
        print('CEO_REPLY', m['id'][:12], m['content'][:200].replace(chr(10),' ')); sys.exit(0)
sys.exit(1)")
  if [[ $? == 0 ]]; then echo "$OUT"; echo "NEXT: drain role_owner_message_claim until hasMore=false"; exit 0; fi
  sleep 60
done
echo "TIMEOUT no CEO reply since $SINCE"; exit 3
