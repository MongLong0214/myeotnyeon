#!/bin/sh
# Pose library for the lion: same identity text + per-pose action, txt2img (t) and img2img from the reference sheet (i, init strength 0.2).
# Usage: sh poses.sh <t|i> <seed...>
set -e
cd "$(dirname "$0")"; mkdir -p gen/poses
ID="wildlife documentary photograph of the same adult male African lion: tawny golden coat, very full mane that is black on the neck and chest and golden orange around the face, black tail tuft, muscular build, strict side view facing right, whole body in frame, isolated on a plain flat light grey background, no shadow"
M="--model dhairyashil/FLUX.1-schnell-mflux-4bit --base-model schnell --steps 4 --width 1344 --height 768"
MODE=$1; shift
[ "$MODE" = i ] && M="$M --image-path gen/a_seed_1.png --image-strength 0.2"
for P in "stalk:low crouching stalk, belly close to the ground, head low and forward, eyes fixed ahead" \
         "lunge:lunging forward and upward, forelegs raised off the ground with claws out, hind legs pushing off, mouth open" \
         "roar:standing, roaring with jaws wide open, long fangs and tongue visible, head raised" \
         "hurt:recoiling backwards in pain, head pulled back and turned down, eyes squeezed shut, ears flattened, mouth grimacing" \
         "win:proud victory stance, chest out, head held high, mouth closed, calm" \
         "q34:three-quarter view walking towards the camera and to the right"; do
 N=${P%%:*}; A=${P#*:}
 mflux-generate $M --seed "$@" --prompt "$ID, $A" --output "gen/poses/${MODE}_${N}.png"
done
