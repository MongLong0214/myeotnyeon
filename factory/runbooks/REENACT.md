# REENACT: reenactment shots in a 철컹철컹 spec

Owner, 2026-11-15, on q054 v1 (reaction faces, paper cards and an empty-room stage): "too stale and not fun; it needs
a lot of reenactment and some directing." For every `result_first` episode, compile now rejects the spec unless:
- acted shots fill **at least 85% of the time** (`library.json defaults.reenact_min`), and
- no two non-acted shots (react, paper, bubble, stamp, judge, cell, ...) come **back to back**.

Shots split a line evenly. The open line may carry its own shots, and its first shot must be an act (or the stage).
The loop line has no shots. Episodes built before this rule are listed in `defaults.reenact_exempt`.

## Two ways to write an acted shot

1. **Kit shot (composable).** Combine a place, an action and a camera move:
   ```json
   {"scene":"act","set":"street","action":"shove","cam":"snap","who":"attacker","other":"passenger"}
   ```
   - `who` defaults to the line `actor` or the defendant.
   - `other` is required for give, shove, strike and argue. For arrest it defaults to `cop`.
   - Optional fields: `item`, `label` (a short top caption; its words and numbers must come from the line or its fact),
     and `night: true`.
2. **Preset act.** A hand-directed beat: `{"scene":"act","act":"caught"}`. `past` also needs a `"label"`.

## Vocabulary

**Places (`set`)**

| set | what it shows | the line, its fact or the episode stage must contain a word for |
|---|---|---|
| office | office with a shelf and a 관리사무소 door plate | office / workplace |
| bar | bar at night: bottles, neon, counter | bar / drink / party |
| road | car on a road with scrolling city | car / taxi (차, 운전, 도로, 사고) |
| bus | bus interior | bus |
| home | apartment living room at night | home / kitchen |
| street | shop street or alley | street / parking |
| factory | factory floor with conveyor | factory / workplace / work |
| court | courtroom | verdict (always allowed for plead and sentence) |
| cell | prison cell | jail |
| gate | prison wall and gate | jail |

**Actions (`action`)**

Six actions need a word in the line or its fact (list in `library.json kit.actions.*.needs`), so they never invent an act:
- **shove**: 밀치, 폭행, 몸싸움…
- **strike**: 폭행, 때리, 주먹, 걷어, 상해… The hit is suggested only: impact frame and a recoil, no blood.
- **drive**: 운전, 차량, 택시, 도로…
- **drink**: 술, 마시, 음주, 원샷…
- **arrest**: 체포, 검거, 붙잡, 적발…

The other actions need no particular word:
- **walk**
- **sneak**: crouched, glancing both ways.
- **grab**: takes `item` off a foreground counter.
- **give**: hands `item` to `other`.
- **argue**: pointing in turns.
- **plead**: at the dock; must use set `court`.
- **sentence**: the judge's gavel, then the spec sentence snaps in. Must use set `court`.
- **jailed**: a barred door slides shut, 철컹. Must use set `cell`.

**Cameras (`cam`)**
- `wide`: slow drift.
- `push`: slow push in. This is the default.
- `low`: low angle with a slight dutch tilt.
- `close`: tight on `who`, head kept above the subtitles.
- `snap`: snap zoom and shake on the key moment.
- `whip`: starts on `who`, whip-pans to `other`.
- `pov`: door-gap view, with a dark frame edge in the foreground.
- `dutch`: tilted push.

**Items (`item`):** rice, fan, cash, envelope, bottle, glass, phone, bag, box, card, document, none.

**Preset acts (`act`):** grab, sneak, reach, caught, fridge, hungry, heat, plead, gavel, bars, past, release.
`library.json acts` lists what each one shows and the words it needs.

## Example: one line with three shots

```json
{"beat":"guess","text":"같은 해 12월엔, 같은 곳에서 즉석밥 3개를 훔치려다 적발됐습니다.","fact":"F2","actor":"hoodie",
 "shots":[{"scene":"act","act":"reach"},{"scene":"act","act":"caught"},{"scene":"stamp","label":"즉석밥 3개","stamp":"미수"}]}
```

## Directing rules

- Change the action or the camera every shot.
- Two acted shots in a row must not share a set (two preset acts are exempt). The gate reads same-place cuts as
  jump cuts: the first q034 reshoot had 4 of 18. Put another place, or a card, between them. Compile and reshoot
  both check this.
- Impact flashes (inverted frames) are kept only for `strike` and `caught`; the gate allows at most one flash per second.
- The loop line replays the first act of L01 with a slow pull-out, so the loop never holds still.
- Use one `snap` per line, on its key moment.
- A violent action is allowed only when the line or its fact says it. Show it as a suggestion; never draw an injury.
- Keep cards (paper, stamp) for a number or a legal word, such as 미수 or 누범. Each card must sit between two acts.
- Check with `make_short.py validate <spec>`. Compile reports the acted share and every back-to-back non-acted pair.

## Adding a place or an action

To avoid clashes between parallel workers, put each new part in its own file.

**New place**
1. Create `episodes/quiz/batch_1107/b_format/look/v2/places/<name>.tsx` and export `place: SetDef`.
   `SetDef` is `{light, night?, Back}`. Copy one of the sets in `Kit3.tsx`.
2. Add one line `<name>:place_<name>,` to `places/index.ts`, plus its import.
3. Add `library.json kit.sets.<name>` (`tags` must be `tag_words` keys, and `about`).
4. Add the name to the `set` enum in `factory/schema/episode.schema.json`.

**New action**
1. Create `look/v2/moves/<name>.tsx` and export `move: ActionFn`. Build it with `base()` and `at()` from `Kit3.tsx`.
   Keep heads above y 1192: feet at y ≈ 1560 and scale ≤ 1.2; two people at x ≈ 270 and 810 with scale ≈ 1.02.
2. Register it in `moves/index.ts`.
3. Add `library.json kit.actions.<name>` with its `needs` words.
4. Add the name to the schema `action` enum.

Then run `.venv/bin/python factory/make_short.py selftest`. It fails when the library, the schema and the TSX disagree.
Render a test with `node render.cjs <qid> stills <frames>` and look at the frames. A face must never sit under a subtitle.

## Old packages: keep the approved audio, reshoot the picture

The 19 scheduled episodes (q025-q049) have no spec in `episodes/specs/`. Each one only has `upload/pkg/<qid>_B/`
(case.json, narration.wav, subs.srt), and some of them include quiz-board lines.

1. Write `{line id: [shots]}` into `episodes/reenact_shots/<qid>.json` for every line except the loop.
   Use the line ids from case.json `utterances`. Example: `episodes/reenact_shots/q034.json`.
   - Quiz lines (choices, options, answer, opinion) take shots too. The act then plays full frame, and the choices
     ride on top as one compact chip row at y 170-290, about 6% of the frame. The options line lights the option
     being read; the answer line lights the correct chip. The full-screen quiz board is no longer used.
   - The chip row sits at the top, not above the subtitles, because faces sit just above the subtitle band.
   - The loop line replays the first shot of L01.
   - A shot runs for the line duration divided by its number of shots, and must be at least 0.5 s.
   - The story for each line is in `episodes/reenact_storyboards/<qid>.md`.
2. Check: `.venv/bin/python factory/make_short.py reshoot <qid> episodes/reenact_shots/<qid>.json --dry`.
   - It prints the reenactment share of the **whole video**, loop excluded, which must be ≥ 85%.
   - It counts a quiz line left without shots as non-acted.
   - It also checks names, `other`, and action words. Old packages carry no facts, so the narration has to say the word.
3. Build: `.venv/bin/python factory/make_short.py reshoot <qid> shots.json`.
   - It backs up `case.pre_reshoot.json` and `video.pre_reshoot.mp4` once.
   - It swaps the shots, then runs render → assemble → gate → post on the same narration.
   - It prints the new sha256.
   - The narration, timing and subtitles are unchanged. Only `video.mp4`, `cover.jpg`, the sheets and the gate results change.
4. Review the 1 fps sheet yourself, then follow REVIEW.md and UPLOAD.md. The UPLOAD replacement order applies,
   because these videos are already scheduled.

## Story reenactment (2026-11-15; supersedes cut-by-cut acts for a full episode)

Owner on the kit reshoot of q034: "how is that a reenactment? there's no story." An episode is now told as 3-5
scenes in time order, for example room → courtroom → clinic → hearing → verdict.
- Inside a scene, the actors keep one blocking and one clock across all its cuts. The clock is T, frames since the
  scene began; reshoot stamps each shot with its scene start frame (`from`).
- A cut only changes the camera: wide, over-the-shoulder, close, insert or reaction. Actions continue through cuts,
  and props pass from hand to hand.
- One file per case: `look/v2/stories/<qid>.tsx`. Each scene is a component `({T, cut, f})`. Aim the camera with
  `on(X, Y, zoom, sx, sy)`. A seated face sits about 456·s above the feet, a standing face about 570·s; keep faces at
  screen y ≤ 760.
- Register the story in `B3Kit STORIES` and in `library.json stories.<qid>`, with each scene's cuts and its `interact`
  cuts (cuts where characters act on each other).
- Shot: `{"scene":"story","story":"<qid>","place":"<scene>","cut":"<cut>"}`. Example: `episodes/reenact_shots/q034.json`.
- reshoot checks: 3-6 scene runs, at least 3 cuts per run, and at least 40% interacting cuts.
- The same-set rule is removed. The gate's colour-histogram `jump_cuts` check is waived only for cuts inside one
  story scene (`post.story_scene_cuts`); any other finding still blocks.

## Framing and text fit (2026-11-15; post FAILs on any finding)

Owner: "every subject sits inside the frame, stable, nothing cut off — verify it mechanically", and "the 대법원·무기징역
text spills out of the paper".

render.cjs measures the painted bounding boxes of every head, body and boxed label on every frame. It writes
head_boxes, actor_boxes, card_boxes and text_overflow, and `factory/shorts/framing.py` checks them:
- Heads must sit fully inside a 24 px safe margin.
- Bodies may leave the frame only through the bottom edge.
- Cards must sit fully inside the frame.
- Labels must sit inside their own box. Labels shrink to fit automatically (`Kit.FitText`, `fitLines`); below the
  minimum size they wrap to two lines.
- A head may not jump more than 60 px between two frames of one shot.

An intended edge cut must be flagged on the shot with `"crop": "fg"`, `"insert"`, `"enter"`, `"exit"` or `"whip"`.
Without the flag it fails. Mark boxed labels with `data-fitgroup`, `data-fitbox` and `data-fittext` so they are measured.
