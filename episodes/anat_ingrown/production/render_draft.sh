#!/bin/zsh
# Cheap preview plates: 270x480, 4 samples, every frame, plus the incoming side of each dissolve.
cd "$(dirname "$0")"
B=/Applications/Blender.app/Contents/MacOS/Blender
rm -rf .cache/draft .cache/draft_alt
for r in "0 300" "300 600" "600 900"; do
  nice -n 15 $B -b ingrown.blend -P anim.py -- render ${=r} --res 270 --spp 4 --dof >> .cache/render_draft3.log 2>&1
done
nice -n 15 $B -b ingrown.blend -P anim.py -- render 0 1 --alt --res 270 --spp 4 --dof >> .cache/render_draft3.log 2>&1
echo DRAFTDONE >> .cache/render_draft3.log
