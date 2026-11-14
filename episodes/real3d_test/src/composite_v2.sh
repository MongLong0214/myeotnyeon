#!/bin/bash
# frames_v2 -> out/test_v2.mp4: slight chromatic aberration, vignette, film grain, "재연" label; 1 fps contact sheet.
set -euo pipefail
cd "$(dirname "$0")/.."
FONT=/System/Library/Fonts/AppleSDGothicNeo.ttc
ffmpeg -v error -y -framerate 30 -i out/frames_v2/f_%04d.png -vf "\
rgbashift=rh=-2:bh=2,vignette=PI/5,noise=alls=7:allf=t+u,\
drawbox=x=40:y=60:w=150:h=70:color=black@0.55:t=fill,drawtext=fontfile=$FONT:text='재연':x=62:y=72:fontsize=44:fontcolor=white" \
  -c:v libx264 -crf 16 -pix_fmt yuv420p -movflags +faststart out/test_v2.mp4
ffmpeg -v error -y -i out/test_v2.mp4 -vf "fps=1,scale=270:-1,tile=5x2" -frames:v 1 out/sheet_v2.jpg
ffprobe -v error -show_entries format=duration -of csv=p=0 out/test_v2.mp4
