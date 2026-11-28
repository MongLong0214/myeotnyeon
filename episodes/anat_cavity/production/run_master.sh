#!/bin/zsh
# Unattended master. Starts only when the owner has approved the low-res draft (.cache/OWNER_OK, created by the coordinator)
# and no other background Blender render is running (the GPU is not shared at full resolution).
# Then: plates, sound, composite, bar verdict (anat_kit/gates/approved_bar.py). The limits are never edited here.
cd "$(dirname "$0")"
PY=/Users/isaac/projects/verdict-kr/work/.venv/bin/python
BAR=/Users/isaac/worktrees/verdict-kr/anat-kit-pipeline/anat_kit/gates/approved_bar.py
OK="$PWD/.cache/OWNER_OK"
echo "WAITING for $OK and an idle GPU $(date)" >> .cache/run_master.log
until [ -f "$OK" ] && ! pgrep -f 'Blender.app/Contents/MacOS/Blender -b' > /dev/null; do sleep 30; done
echo "START $(date)" >> .cache/run_master.log
./render_master.sh
n=$(ls .cache/final | grep -c '^[0-9]*\.png$'); a=$(ls .cache/final_alt | grep -c '^[0-9]*\.png$')
echo "PLATES $n main $a alt $(date)" >> .cache/run_master.log
if [ "$n" -ne 900 ] || [ "$a" -ne 82 ]; then ./render_master.sh; fi
$PY audio.py >> .cache/run_master.log 2>&1
nice -n 5 $PY compose.py final >> .cache/run_master.log 2>&1
$PY $BAR judge ../cavity_master_v1.mp4 > .cache/bar_master.json 2>> .cache/run_master.log
echo "END $(date)" >> .cache/run_master.log
