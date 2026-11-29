#!/bin/zsh
# Unattended master. Two conditions, both required: the tracheostomy HQ render has written MASTERDONE to its log
# (the GPU is not shared) and the owner has approved the draft (.cache/OWNER_OK exists). Then render the plates, finish and judge. Writes .cache/INGROWN_DONE when the master run has ended.
cd "$(dirname "$0")"
PY=/Users/isaac/projects/verdict-kr/work/.venv/bin/python
TRACH=/Users/isaac/projects/verdict-kr/work/episodes/anat_trach/production/.cache/render_master.log
rm -f .cache/INGROWN_DONE
OK="$PWD/.cache/OWNER_OK"   # created by the coordinator only after the owner approves the low-res draft
echo "WAITING for MASTERDONE in $TRACH and for $OK $(date)" >> .cache/run_master.log
until grep -q MASTERDONE "$TRACH" 2>/dev/null && [ -f "$OK" ]; do sleep 30; done
echo "START $(date)" >> .cache/run_master.log
./render_master.sh
n=$(ls .cache/final | grep -c '^[0-9]*\.png$'); a=$(ls .cache/final_alt | grep -c '^[0-9]*\.png$')
echo "PLATES $n main $a alt $(date)" >> .cache/run_master.log
if [ "$n" -ne 900 ] || [ "$a" -ne 52 ]; then ./render_master.sh; fi     # one resume pass; --skip keeps finished frames
$PY audio.py >> .cache/run_master.log 2>&1
nice -n 5 $PY finish_master.py >> .cache/run_master.log 2>&1
echo "END $(date)" >> .cache/run_master.log
if [ -f ../RESULT.json ]; then cp ../RESULT.json .cache/INGROWN_DONE; else echo "FAILED: no RESULT.json, see run_master.log" > .cache/INGROWN_DONE; fi
