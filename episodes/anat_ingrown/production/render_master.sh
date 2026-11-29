#!/bin/zsh
# HQ master plates: 1080x1920, 24 samples + OIDN, depth of field on, 900 output frames (30.000 s).
# Fresh Blender process per batch of 150 frames; --skip makes the script resumable.
cd "$(dirname "$0")"
B=/Applications/Blender.app/Contents/MacOS/Blender
for r in "0 150" "150 300" "300 450" "450 600" "600 750" "750 900"; do
  nice -n 5 $B -b ingrown.blend -P anim.py -- render ${=r} --res 1080 --spp 24 --dof --skip --out $PWD/.cache/final >> .cache/render_master.log 2>&1
done
nice -n 5 $B -b ingrown.blend -P anim.py -- render 0 1 --alt --res 1080 --spp 24 --dof --skip --out $PWD/.cache/final_alt >> .cache/render_master.log 2>&1
echo MASTERDONE >> .cache/render_master.log
