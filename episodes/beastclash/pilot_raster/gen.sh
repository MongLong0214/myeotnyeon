#!/bin/sh
# Generates the three lion style variants with FLUX.1-schnell (Apache-2.0) via mflux on Apple Silicon.
# Weights: dhairyashil/FLUX.1-schnell-mflux-4bit (4-bit MLX re-quantisation of black-forest-labs/FLUX.1-schnell, Apache-2.0),
# stored in the HF cache (~/.cache/huggingface), never in the repo. Usage: sh gen.sh <variant a|b|c|roar_<v>> <seed...>
set -e
cd "$(dirname "$0")"; mkdir -p gen
M="--model dhairyashil/FLUX.1-schnell-mflux-4bit --base-model schnell --steps 4 --width 1344 --height 768"
POSE="adult male African lion standing in strict side profile facing right, whole body in frame from nose to tail tip with margin, all four legs visible and clearly separated, neutral standing pose, head level, tail hanging down, mouth closed, isolated on a plain flat light grey background, no ground texture, no shadow"
case "$1" in
 a) P="wildlife documentary photograph, $POSE, full thick dark brown and black mane covering head, neck and chest, with real volume, accurate musculature, detailed short tawny fur, soft natural daylight, sharp focus, 85mm lens";;
 b) P="detailed gouache painting on textured paper, natural history museum illustration plate, $POSE, anatomically accurate, loose visible brush strokes in the fur and mane, muted earthy palette, soft directional light, hand-painted, not a photograph";;
 c) P="realistic digital painting with a thin dark ink outline around the silhouette and every limb, $POSE, realistic anatomy and proportions, detailed painted fur texture and voluminous mane, soft realistic shading and lighting, natural colours";;
 roar) P="wildlife documentary photograph, adult male African lion in strict side profile facing right, roaring aggressively, jaws opened extremely wide, upper and lower fangs and tongue visible, head raised, same lion, same pose, isolated on a plain flat light grey background"; M="$M --image-path gen/$2.png --image-strength $3"; V="roar_$2_$3"; shift 2;;
 *) echo "variant a|b|c"; exit 1;;
esac
[ -z "$V" ] && V=$1; shift
/usr/bin/time -p mflux-generate $M --seed "$@" --prompt "$P" --output "gen/${V}.png"
