# Sol: consolidate Body Inside into ONE clean, self-explaining repo branch

Goal (owner): "너 없이 내가 소넷이나 codex 띄워서 레포만 던져주고 작업 지시해도 9.5 퀄리티 보장돼야."
Today it would fail. The knowledge is scattered:
- the main tree /Users/isaac/projects/verdict-kr/work is on branch `beastclash-e4-r2` with 411 uncommitted paths (anat_kit, episodes/anat_*, channel/analytics, upload)
- the factory lives on branch `anat-kit-pipeline` (worktree /Users/isaac/worktrees/verdict-kr/anat-kit-pipeline)
- and in many brief or report .md files.

## Do (do NOT disturb running jobs)
- Astra jobs are writing in episodes/anat_rootcanal and in the anat-kit-pipeline worktree. Read them, but do not modify, move or delete anything there or in the main tree.
- Never kill processes you didn't start.

1. Create a new worktree ~/worktrees/verdict-kr/bodyinside on a new branch `bodyinside`, from the repo's integration branch (`dev` if present, else `main`). Check which is current.
2. Bring in by COPY, with a git history note recording where each file came from:
   - anat_kit: code, gates, rubric, defects.yaml, thresholds, RUNBOOK, layout and blender scripts, the templates/operative and step library from anat-kit-pipeline. Merge the anat-kit-pipeline branch properly if that is cleaner.
   - The episode SOURCE files for anat_wisdom (surgery), anat_rootcanal and anat_neck(_v3/_v4/_long): episode.json, build and render scripts, captions, SOURCES, REFERENCES, description, licence audits, briefs and reports.
   - The channel registry, analytics scripts and the uploader (including the uncommitted private-only upload mode: find it in upload/ or factory/).
   - Large binaries (.blend, .abc, renders, mp4, wav, mocap, asset packs) are NOT committed. Write assets/MANIFEST.json with path, sha256, size, licence and source URL for each one, plus scripts/fetch_assets.sh that restores them from their sources or verifies the local copies.
3. Write ONE entry point, README.md (≤150 lines), for a cold agent (Sonnet or codex) with no memory. It must cover:
   - the channel goal and audience
   - the binding owner and CEO rules: no narration; real recordings first; continuous BGM; first 1.5 s shock; loop; breathless edit; mini-hooks; no comment-bait; no on-screen disclaimer chips; facts scoped to sources; thumbnail rules; 30 fps; low-res drafts before HQ; upload private, THEN schedule separately; never delete videos
   - the exact commands for each stage (preflight → draft → gates → Opus comparator → HQ → post (captions, loop, licence) → private upload → schedule → readback)
   - where the certified templates and the step library live
   - how to add a topic from the queue (research/viral_refs/VIRAL_REFS.md, topics 1–5)
   - the escalation rule: what the agent must NOT decide alone (medical claims beyond sources, rights, publishing)

   Link to deeper docs; don't duplicate them.
4. Cold-start test:
   - Run `claude -p --model sonnet` and, separately, `codex exec -m gpt-6.2-sol`, each given ONLY this worktree path and the instruction "read README.md and run the preflight for topic #3 from the queue, low-res draft only, stop before rendering HQ".
   - Record whether each could follow it without asking: where it got stuck and what was missing.
   - Fix README until both pass the preflight.
5. Commit on `bodyinside`. Do NOT push. Do not merge into dev/main. Report what's needed for that (CEO agreement).

Write REPO_REPORT.md, ≤20 lines: the branch, what's in it, the manifest size, the cold-start results for Sonnet and codex, and the remaining gaps.
