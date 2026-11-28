#!/bin/zsh
# Low-resolution preview plates: 270 x 480, 4 samples, every frame, plus the incoming side of each dissolve.
# Runs at nice 15 so a master render already on the GPU keeps its share.
cd "$(dirname "$0")"
B=/Applications/Blender.app/Contents/MacOS/Blender
rm -rf .cache/draft .cache/draft_alt; mkdir -p .cache
for r in "0 300" "300 600" "600 900"; do
  nice -n 15 $B -b cavity.blend -P render.py -- ${=r} --res 270 --spp 4 >> .cache/render_draft.log 2>&1
done
nice -n 15 $B -b cavity.blend -P render.py -- 0 900 --alt --res 270 --spp 4 >> .cache/render_draft.log 2>&1
echo DRAFTDONE >> .cache/render_draft.log
