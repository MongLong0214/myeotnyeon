#!/bin/bash
# frames_v3 (720x1280) -> out/test_v3.mp4 at 1080x1920: lanczos upscale, slight chromatic aberration, vignette, grain,
# "재연" label; out/test_v3_small.mp4 (<30 MiB for chat); out/sheet_v3.jpg = one mid frame per shot (8 shots).
set -euo pipefail
cd "$(dirname "$0")/.."
FONT=/System/Library/Fonts/AppleSDGothicNeo.ttc
ffmpeg -v error -y -framerate 30 -i out/frames_v3/f_%04d.png -vf "\
scale=1080:1920:flags=lanczos,rgbashift=rh=-2:bh=2,vignette=PI/5,noise=alls=7:allf=t+u,\
drawbox=x=40:y=60:w=150:h=70:color=black@0.55:t=fill,drawtext=fontfile=$FONT:text='재연':x=62:y=72:fontsize=44:fontcolor=white" \
  -c:v libx264 -crf 16 -pix_fmt yuv420p -movflags +faststart out/test_v3.mp4
ffmpeg -v error -y -i out/test_v3.mp4 -vf scale=720:1280 -c:v libx264 -crf 20 -pix_fmt yuv420p -movflags +faststart out/test_v3_small.mp4
ffmpeg -v error -y -i out/test_v3.mp4 -vf "select='eq(n\,40)+eq(n\,95)+eq(n\,150)+eq(n\,230)+eq(n\,326)+eq(n\,372)+eq(n\,430)+eq(n\,560)',scale=270:-1,tile=8x1" \
  -frames:v 1 -fps_mode vfr out/sheet_v3.jpg
ffprobe -v error -show_entries format=duration -of csv=p=0 out/test_v3.mp4
ls -la out/test_v3.mp4 out/test_v3_small.mp4
