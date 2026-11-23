# Body Inside

Body Inside makes Korean-language vertical 3D anatomy Shorts for general
YouTube viewers. Each episode uses an original illustration to show something
viewers normally cannot see inside the body. The production target is Opus ≥9.5,
zero P0 findings, within five numbered drafts.

## Owner and CEO rules

- Use Korean captions and no narration. Start with verified real recordings.
  Fill sound gaps with Earshot. Keep BGM continuous through the loop and duck it
  by at most 6 dB.
- Open on a striking image or action at frame 0, with the shock in the first
  1.5 seconds. Cut idle holds and empty transitions. Each answered mini-hook
  sets up the next beat. End immediately after payoff with a matched picture
  and sound join back to the opening. Omit comment-bait and share-bait.
- Scope facts to cited evidence and one illustrated example. Label compressed
  time where relevant. Establish the clinical or 3D context in the opening
  caption. Keep disclaimer chips, unsupported numbers and credits out of the
  image. Put sources and attribution in the description. Use DBCLS BodyParts3D
  4.0 for new anatomy and original geometry for the rest.
- Pick one impactful, anatomy-centered thumbnail with little to no visible
  blood. Prefer a clean, legible cutaway or the tool-to-tissue payoff.
- Set animation, simulation, render and encoding to 30 fps from the start.
  Review low resolution first. Obtain owner confirmation of the passing draft
  before rendering 1080×1920.
- Obtain explicit permission for the private upload, then separate permission
  for the exact scheduled slot. Verify the video ID and visibility after
  each operation. Never delete a video. Escalate any new or disputed medical
  claim, unclear rights and every publishing decision to the owner or CEO.

## Choose a topic

Read the numbered [queue](research/viral_refs/VIRAL_REFS.md#top-5-topics-for-body-inside).
Topic 1 has the [root canal source](episodes/anat_rootcanal/). Topic 3 maps to
`crown_lengthening` in the [operative step library](anat_kit/templates/operative/library.json).
Topics 2, 4 and 5 need their own source-scoped case and geometry. For a new case,
reuse appropriate registered steps from the library, document the scope and
sources, and have the template maintainer verify the new geometry and shots.
Use other channels' videos as editorial references for original work.

[Operative templates](anat_kit/templates/operative/) include the data-only
recipes and the [comparison evidence](anat_kit/templates/operative/evidence/).
A case is certified only when the existing factory accepts its matching
`trial.py CASE --work WORK --recipe EPISODE.json` lookup. Topic 3 has a
recorded Sonnet recipe and prior trials with certification still open.
[Legacy templates](anat_kit/templates/) and the [kit runbook](anat_kit/RUNBOOK.md)
retain the historical wisdom and neck production paths, including their earlier
voice rules. Follow this README for new Body Inside episodes.

## Set up and run topic #3 preflight

Run from this worktree root. The workstation needs `uv`, Blender, FFmpeg,
ffprobe and, for live authoring and review, an authenticated Claude CLI. Set
`BLENDER` to its executable path if Blender is installed outside the standard
macOS application location. Use a workstation shell that can launch background Blender. On macOS
a restricted shell can fail at Blender startup even when Cycles uses the CPU.
Fresh renders queue on the shared Blender lock.

```sh
uv venv --allow-existing --python 3.12 .bodyinside-venv
uv pip install --python .bodyinside-venv/bin/python numpy Pillow scipy PyYAML soundfile jsonschema
export PY="$PWD/.bodyinside-venv/bin/python"
export ANAT_EPISODES="$PWD/episodes" ANAT_SHARED_KIT="$PWD/anat_kit"
export ANAT_BLENDER_DEVICE=METAL  # Match the recorded topic #3 draft plates.
scripts/fetch_assets.sh --group operative
scripts/fetch_assets.sh --group topic3-replay
CASE=crown_lengthening
WORK="${BODYINSIDE_WORK:-$PWD/.bodyinside/operative}"
TAG=draft1
mkdir -p "$WORK/cache"
cp -R -n .astra-work/operative/replay-cache/. "$WORK/cache/"
"$PY" anat_kit/templates/operative/stage.py preflight "$CASE" --work "$WORK" --tag "$TAG" --replay-author
# For a requested low-res draft, run this in the same shell as preflight.
# "$PY" anat_kit/templates/operative/stage.py draft "$CASE" --work "$WORK" --tag "$TAG"
```

The recipe, claims and licence receipt is in
`$WORK/$CASE/gates/recipe_preflight.json`. The stills are 270×480.
The preflight passes when `$WORK/$CASE/gates/draft1_preflight.json` contains
`"pass_stills": true` and an empty `errors` array. For a **preflight-only**
assignment, report that receipt. If the assignment also asks for a low-res
draft, use the same `WORK` and stop at the draft MP4. The replay uses the
recorded recipe and verified plates and reruns preflight and compositing. For a fresh render, skip the replay restore and
copy, omit `--replay-author`, and use a new `WORK`. Use `CPU` or `METAL` for Cycles. The asset script also accepts
repo-relative paths, `--verify` and `--mirror /path/to/asset-backup`.
Keep review references internal and use the per-edition sources and audits. See [manifest](assets/MANIFEST.json) and
[asset rights](anat_kit/ASSETS_RIGHTS.md).

## Draft, gates, comparison, HQ and post

For an approved production assignment continue in order with the same variables.
See [rubric](anat_kit/rubric.md), [defects](anat_kit/defects.yaml) and
[thresholds](anat_kit/gates/thresholds.json). If a stage fails, inspect its
receipts, fix the defect and use a new numbered draft. Keep thresholds and
prior cuts intact. A development reference can give a comparative diagnosis
while certification is open. The HQ command requires a certified reference
and the passing draft's owner-confirmed SHA-256. The template maintainer can
run `"$PY" anat_kit/templates/operative/certify.py --work "$WORK" --section-detail`
to audit a repair. First run `scripts/fetch_assets.sh episodes/anat_wisdom/astra_surgery/draft5/renders`.
Start a new case work directory to use a different reference.

```sh
STAGE=anat_kit/templates/operative/stage.py
scripts/fetch_assets.sh --group review
"$PY" "$STAGE" draft   "$CASE" --work "$WORK" --tag "$TAG"
"$PY" "$STAGE" gates   "$CASE" --work "$WORK" --tag "$TAG"
"$PY" "$STAGE" compare "$CASE" --work "$WORK" --tag "$TAG"
# Set APPROVED_SHA256 to the draft digest explicitly confirmed by the owner.
"$PY" "$STAGE" hq "$CASE" --work "$WORK" --tag "$TAG" --confirmed "$APPROVED_SHA256"
"$PY" "$STAGE" post "$CASE" --work "$WORK" --tag "$TAG"
```

For `seam_ok: false`, use the existing phase-lock repair in the next tag
(`gates/draft2_settings.json` with `{"_audio":{"phase_lock":true}}`, for example).

Post checks the encoded loop and the final Opus review and refreshes the
claim, provenance and licence receipts. Inspect the rendered captions,
last-to-first picture and sound, thumbnail and final description before
requesting permission to upload. The [root canal production brief](episodes/anat_rootcanal/ASTRA_BRIEF_PROD.md)
and [wisdom post brief](episodes/anat_wisdom/SOL_BRIEF_POSTFINAL.md) show
the episode-specific editorial checks.

## Private upload, schedule and readback

Run these in order after the separate authorizations above. Use the authenticated
Body Inside Aside profile and read-only Body Inside OAuth in Keychain. Start
the uploader REPL once per session with the command below, or reuse the
running worktree session. The local Aside profile must be on Body Inside.
Set `ASIDE_BODYINSIDE_PROFILE` if you use a different profile ID.
`VIDEO_ID` is the ID returned by the private upload. Set `PUBLISH_AT` to the
owner-approved future ISO 8601 time with the `+09:00` offset. The [channel
registry](factory/channels/registry.json) records the usual 09:00 KST slot.

```sh
uv pip install --python "$PY" google-api-python-client google-auth-oauthlib
REPL=factory/ops/uploader/repl
"$REPL/repl_start.sh" > "$REPL/session_dir"
"$PY" scripts/bodyinside_publish.py private "$WORK/$CASE" "${TAG}_hq"
"$PY" scripts/bodyinside_publish.py readback "$VIDEO_ID"
"$PY" scripts/bodyinside_publish.py schedule "$VIDEO_ID" "$PUBLISH_AT"
"$PY" scripts/bodyinside_publish.py readback "$VIDEO_ID" --publish-at "$PUBLISH_AT"
```

If an operation times out, read back the existing ID or inspect Studio before
retrying. [Data API readback](https://developers.google.com/youtube/data/reference/rest/v3/videos)
checks visibility, licence and the scheduled time. [Analytics scripts](channel/analytics/) and the
[channel queue](factory/ops/queue.py) use the same registry.

See [REPO_REPORT.md](REPO_REPORT.md) for the consolidation and cold-start results.
