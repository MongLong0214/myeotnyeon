#!/bin/sh
# Pose sheets for any species: action words first, identity text after (schnell weights the start). Usage: sh poses3.sh <lion|tiger> <pose[,pose]> <seed...>
set -e
cd "$(dirname "$0")"; mkdir -p gen/poses
case "$1" in
 lion) ID="same adult male African lion, tawny golden coat, very full mane that is jet black on the neck, chest and shoulders with a golden orange fringe only around the face, black tail tuft, wildlife documentary photograph, side view, whole body in frame, isolated on a plain flat light grey background";;
 tiger) ID="same adult male Bengal tiger, bright orange coat with bold black vertical stripes, white belly, cheeks and eye patches, long striped tail with black tip, wildlife documentary photograph, side view, whole body in frame, isolated on a plain flat light grey background";;
esac
S=$1; P=$2; shift 2
M="--model dhairyashil/FLUX.1-schnell-mflux-4bit --base-model schnell --steps 4 --width 1344 --height 768"
for N in $(echo "$P" | tr ',' ' '); do
 case "$N" in
  idle) A="$S standing still in strict side profile facing right, neutral pose, all four legs visible";;
  stalk) A="$S crouching very low to the ground while stalking prey, legs bent, belly almost touching the ground, head low, facing right";;
  lunge) A="$S leaping to attack, rearing up with both front legs lifted high in the air and claws extended, body raised diagonally, jaws open, facing right";;
  roar) A="$S standing and roaring with jaws wide open, long fangs and tongue visible, head raised, facing right";;
  hurt) A="$S flinching away in pain, cowering backwards, head turned away and down, eyes shut, ears pinned back, facing right";;
 esac
 mflux-generate $M --seed "$@" --prompt "$A, $ID" --output "gen/poses/${S}_${N}.png"
done
