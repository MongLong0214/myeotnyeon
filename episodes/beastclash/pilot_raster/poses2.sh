#!/bin/sh
# Pose library round 2: action words first (schnell weights the start of the prompt), identity text after. Usage: sh poses2.sh <seed...>
set -e
cd "$(dirname "$0")"; mkdir -p gen/poses
ID="same adult male African lion, tawny golden coat, very full mane black on the neck and chest and golden orange around the face, black tail tuft, wildlife documentary photograph, side view, whole body in frame, isolated on a plain flat light grey background"
M="--model dhairyashil/FLUX.1-schnell-mflux-4bit --base-model schnell --steps 4 --width 1344 --height 768"
for P in "stalk:lion crouching very low to the ground while stalking prey, legs bent, belly almost touching the ground, head low" \
         "lunge:lion leaping to attack, rearing up with both front legs lifted high in the air and claws extended, body raised diagonally, jaws open" \
         "hurt:lion flinching away in pain, cowering backwards, head turned away and down, eyes shut, ears pinned back"; do
 N=${P%%:*}; A=${P#*:}
 mflux-generate $M --seed "$@" --prompt "$A, $ID" --output "gen/poses/r2_${N}.png"
done
