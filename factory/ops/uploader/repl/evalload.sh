#!/bin/bash
# evalload.sh file.js — load a multi-line JS helper into the running repl via base64 eval.
W=$(cd "$(dirname "$0")" && pwd); B=$(base64 < "$1" | tr -d '\n')
"$W/send.sh" "(0,eval)(new TextDecoder().decode(Uint8Array.from(atob('$B'),c=>c.charCodeAt(0)))); console.log('loaded $1')" 4 | grep -o 'loaded.*\|Error.*'
