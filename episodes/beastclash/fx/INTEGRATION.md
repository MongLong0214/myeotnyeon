# Beast Clash extreme FX: integration note (Film.tsx / choreo)

Opt-in. Nothing here edits Film.tsx, Rig.tsx or art/*. Import from `./fx` (index.ts). Tone and techniques only; no borrowed designs.
Species with a face overlay: lion, tiger, grizzly, gorilla. Other kinds still get squash/flat/boil/aura. No blood or gore anywhere.

## Minimal swap
1. In Film.tsx replace `<Animal ...>` with `<ExtremeAnimal ... fx={fxFor(side,f)}>` (same props plus `fx`). `fx` undefined renders exactly `<Animal>`.
2. Per frame build `fx` (all fields optional, all pure functions of frame):
   `expr` shock|rage|deadpan|dazed|smug|cry|mad|smash, `k` 0..1 (>1 overshoots pop), `drool`, `sweat`, `sweatSlow` (0..1, -1 off), `steam`, `spray`, `wobble` (0..1 manic knob, also raises line-boil amplitude), `twitch`, `look`,
   `lag` (use `eyeLag(kind,poseAt,f)` for whip turns), `facePress` (`facePress(f,t0)`), `flat` (`paperFlat(f,t0,hold,rec)`, negative = overshoot), `boil`/`boilAmp`, `aura:{k}`.
3. World-space layers, drawn after the animals: `Teeth`, `Whiskers`, `Dust`, `Spit`, `SweatSpray` (props x,y,t,t0,dir,n,s). Spawn points: `mouthPoint(kind,p,t,{x,y,s,flip})`, `headPoint(...)`.
4. Scene-level: wrap the whole scene in `<ZoomInvert z invert>` with `zoomPunch(f,t0,dur,Z)`; behind the beasts `AuraRays`, `SpeedTunnel`; global `LineBoil` is also usable standalone.
5. Cutaway: render `<Cutaway kind p t f fx flip/>` instead of the wide shot for 8..18 frames (hard cut). Timing presets: `deadpanToChaos(f, TIMING.standard)` (hold 10 frames, then burst), `twitchAt`, `slowDrop`.
6. choreo.json suggestion: per beat add `fx:{expr,k,...}` and event list `{f, type:'press'|'flat'|'teeth'|'whiskers'|'dust'|'zoom'|'cutaway'}`; Film maps events to the helpers above.

## Cautions
- Overlay hides the stock eye/mouth (jaw, grit, tongue, sweat are zeroed while `k>0`). Rendering cost: boil/aura are SVG filters; keep them off wide shots that are not featured.
- `facePress` renders the animal twice for 2..3 frames (soft radial mask at the neck; slight ghosting seam is expected).
- sq/tilt/vel are replicated from Animal; ghost is approximate. Re-check if Animal's transform stack changes.
- Gross-out is limited to drool, sweat, tears, spit, dust. No blood, no wounds, no fart gags.

## Suggested beats per episode
- Opening: 8..12 frame deadpan cutaway on the underdog (twitch, slow sweat), then wide hold, then explosive charge.
- First clash: facePress on the attacker + paperFlat on the defender (3 frames), teeth/whiskers, dust, 1 invert frame.
- Aftermath: dazed (spiral, stars, tongue) or smug on the winner, sweat spray.
- Mid-episode reversal: cutaway shock (jaw drop), then wobble 0.6..1.0 manic rage with steam.
- Finisher: aura + AuraRays + SpeedTunnel + slow zoom, rage with spit flecks; loser ugly-cries.
- Use at most one invert frame per episode; keep boil on featured beasts only.

Proof harness: `node fx/render.cjs still XSHEET <kind> 0 out.png`, `node fx/render.cjs video IMPACT - 0 out.mp4` (set FX_BUNDLE to a scratch dir). Proofs in fx/proof/.
