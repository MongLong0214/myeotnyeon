#!/bin/sh
# --single-process made any renderer crash (e.g. V8 DCHECK in JSObject::MigrateToMap, 2026-11-15 18:01) kill the whole browser silently. Opt back in with B3_SINGLE_PROCESS=1.
if [ "$B3_SINGLE_PROCESS" = 1 ]; then X="--single-process --in-process-gpu --no-zygote"; else X="${B3_X:---no-zygote}"; fi
exec "$(dirname "$0")/../../node_modules/.remotion/chrome-headless-shell/mac-arm64/chrome-headless-shell-mac-arm64/chrome-headless-shell" "$@" $X --use-angle=swiftshader --enable-unsafe-swiftshader --disable-gpu-compositing --disable-gpu-rasterization --disable-features=SkiaGraphite
