# UPLOAD — queue → uploader → readback

Input: a package with `READY.txt`, `review.json` verdict PASS and `CTO_PASS` (written by the CTO after CEO review,
never by you). Output: a scheduled Short and a ledger record.

## Commands (from `/Users/isaac/projects/verdict-kr/work`)
1. `python3 factory/ops/queue.py status --channel <key>` → the package must show `approved`.
2. `python3 factory/ops/queue.py next-slots --channel <key> --n 1` → date and time (KST).
3. Upload in the Aside REPL Studio session, `factory/ops/uploader/repl/` (start with `restart_all.sh`; send JS with
   `send.sh '<js>' <secs>`; the session dir is in `repl/session_dir`, and upload files must be copied into its `files/`).
   Aside closes an idle session after 30 min and deletes its dir; `send.sh` then recovers once. For that recovery, set
   `REPL_STAGE="<src> <name> ..."` (files to re-copy) and `REPL_HANDLE`/`REPL_CHANNEL_ID`/`REPL_CHANNEL_NAME` (identity
   is re-verified against the registry name; mismatch = exit 3, nothing sent). In it, use `upM` (same arguments as
   `up` in `factory/ops/uploader/upfn_multi.js`; it also sets Video language and Title/description language per channel,
   e.g. English for Beast Clash, via `repl/lang.js`, and stops if that fails; `setLang(vid)` fixes an existing video):
   `up(channelId, file, cover, title, desc, dateStr, timeStr)` with `file = upload/pkg/<id>_B/video.mp4`,
   `cover = cover.jpg`, title and description from `meta.txt` ([제목], [설명]). `channelId` comes from
   `factory/channels/registry.json`. If the guard returns `stop`, follow its message (switch identity); never bypass it.
4. Pin the comment from `meta.txt` [고정 댓글].
5. `python3 factory/ops/queue.py record --pkg upload/pkg/<id>_B --video <VIDEO_ID> --publish-at <ISO> --channel <key>`
6. Readback: `python3 factory/ops/queue.py verify --channel <key>` must show the video `scheduled` at that time.

## Never do
- One upload per day per channel (count today's uploads first). Never upload `zz*` ids (evaluation builds).
- Never delete a video; replacing = set the old one private (`priv.js`) and `queue.py mark --state replaced`.
- Never upload without `CTO_PASS`. Never print keys or tokens.
