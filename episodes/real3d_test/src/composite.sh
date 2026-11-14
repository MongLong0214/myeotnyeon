#!/bin/bash
# frames -> out/test.mp4 with a small "재연" label top-left, plus a 1 fps contact sheet.
set -euo pipefail
cd "$(dirname "$0")/.."
FONT=/System/Library/Fonts/AppleSDGothicNeo.ttc
ffmpeg -v error -y -framerate 30 -i out/frames/f_%04d.png \
  -vf "drawbox=x=40:y=60:w=150:h=70:color=black@0.55:t=fill,drawtext=fontfile=$FONT:text='재연':x=62:y=72:fontsize=44:fontcolor=white" \
  -c:v libx264 -crf 16 -pix_fmt yuv420p -movflags +faststart out/test.mp4
ffmpeg -v error -y -i out/test.mp4 -vf "fps=1,scale=270:-1,tile=5x2" -frames:v 1 out/sheet.jpg
ffprobe -v error -show_entries format=duration -of csv=p=0 out/test.mp4
