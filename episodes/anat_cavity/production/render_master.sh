#!/bin/zsh
# Master plates: 1080 x 1920, 24 samples + OIDN, depth of field, 900 frames plus the incoming side of the five dissolves.
# Fresh Blender process per 150 frames; --skip makes it resumable.
cd "$(dirname "$0")"
B=/Applications/Blender.app/Contents/MacOS/Blender
for r in "0 150" "150 300" "300 450" "450 600" "600 750" "750 900"; do
  nice -n 5 $B -b cavity.blend -P render.py -- ${=r} --res 1080 --spp 24 --skip --out $PWD/.cache/final >> .cache/render_master.log 2>&1
done
nice -n 5 $B -b cavity.blend -P render.py -- 0 900 --alt --res 1080 --spp 24 --skip --out $PWD/.cache/final_alt >> .cache/render_master.log 2>&1
echo MASTERDONE >> .cache/render_master.log
