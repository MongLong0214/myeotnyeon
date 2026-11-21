# Astra anatomy pipeline report

Measured on 21 November 2026 on the local Apple Metal host. **The branch does not meet the owner’s release bar.** The gates stopped both new episodes before their first movie. The archive also shows that Opus can miss a blocking defect and can disagree substantially with Fable.

| Owner measure | Target | Measured |
|---|---|---|
| New topic, Sonnet alone with Opus review | A passing movie within five submissions and about two hours | Zero movies. The replacement reached 13 still preflights in 1h54m45s across two Sonnet invocations. Best still score 7.0. |
| Opus score agreement | Each movie within ±0.5 of Fable | 11/30 overall (36.7%) and 5/14 held out (35.7%). |
| Labelled P0 recall | Every historical P0 | 24/47, including all three in neck review14. |
| Draft render | 300 seconds or less | 503.02 seconds (8m23s) for all 1,080 frames of the shipped neck example. |
| Repeatability at 9.5 | Every episode on one frozen revision | No qualifying release. The archive’s highest Fable score was 9.0. |

## What changed

- Merged `anat-kit-neck` at `b9bc0e8` into the branch based on `5c21c57` and reconciled the live Astra character, anchor data, retargeting, camera projection, render presets, compositor, narration, audio assembly and video gates. Large meshes, Blender scenes and mocap stay in the shared read-only asset pack. `ANAT_SHARED_KIT` can point to another installation. The rights record, source allowlist and spine integration already matched the live copies.
- New episodes use DBCLS BodyParts3D Release 4.0 and put the CC BY 4.0 attribution in `description.txt`. The scene check verifies source digests for DBCLS parts and the character and mocap. The worked neck and jaw scenes passed provenance with 112 and 16 DBCLS part references respectively. The legacy Z-Anatomy importer is disabled. The jaw release supplies a mandible, gingiva and fourteen lower teeth. I used those meshes to locate the wisdom-tooth eruption site behind the second molar. The separate 32-second sectioning plan still requires a rights-cleared third molar and measured tool contacts. [DBCLS archive](https://dbarchive.biosciencedbc.jp/en/bodyparts3d/) · [NHS wisdom-tooth guidance](https://www.nhs.uk/tests-and-treatments/wisdom-tooth-removal/)
- The runbook starts the clock at topic assignment, holds an opaque person for the opening two seconds, and runs the scene, measurements, composited stills and Opus before authorizing the first movie. The neck and jaw examples schedule 88 and 43 stills across 36 and 32 seconds. Every beat, cited evidence frame and label window contributes to the schedule. Static visual findings block preflight even when the P0 count is zero. Continuous motion, soundtrack and phone playback require evidence from the movie.
- The owner’s wording and audio directions are in the templates, runbook, rubric and gates. The compositor omits credits, illustration disclaimers, model-estimate chips and kg figures. Sohee speaks the model qualifier and reads C자 as 씨짜. Verb endings carry uncertainty. The live narration changes include the onset offset, mix gain and pronunciation attempts for 하중 and 눌린. The gate now also rejects the exact visible disclaimer that the dental dry run exposed, including nested labels and caption text.
- Numbered movies are immutable review inputs. The runner locks the episode, checks preflight and render signatures, verifies the assembled movie digest on resume, propagates subprocess errors and rejects an over-300-second render. It requires a passing draft, confirmation and a phone-listening receipt bound to the movie before a full-resolution run. The final assembler preserves the confirmed AAC stream. A synthetic remux produced the same audio packet hash, stale render and movie receipts failed, and starting final-fast without confirmation failed. No high-resolution episode was rendered.

## Does enforcement catch a recurrence?

| Evidence | Observed result |
|---|---|
| Historical source coverage | All 14 neck reviews and all 21 wisdom reviews have registry references. |
| Registry | 136 entries. 60 use a machine gate or failing fixture, 66 use automated class-specific Opus inspection, and 10 alias an enforced entry. |
| Meta gate | Zero registry errors. Three injected defects, a missing check, an unwired visual class and a dangling alias, each failed. |
| Opening face | The scene check inspects renderable facial bones during opaque person shots. An independent crop inspection of the archived neck film identified the skull breakthrough. |
| Degenerate transition | At f840 the largest connected subject measured 4.40% on neck draft21 and 10.81% on the draft22 control. The locked minimum is 6.5%. The cord gate also checks its actual rest-height and linked shader mask. The worked cord ends at 1.41939 m at T1. |
| Ear and shoulder dots | All 214 camera-side measurements passed across 127 active frames. The probe uses skin and shirt while the person is visible, then registered temporal and acromion surfaces. The earlier rig lacked the near-side girdle. |
| Teeth and adjacent gingiva | All 908 named-surface rays passed across 590 active dental-label frames. The earlier camera failed all four rays checked at f614 and f839 because the mandible occluded the intended surfaces. |
| Single-frame flashes | The all-frame detector found the historical flashes on wisdom draft10 f122 and draft11 f135/f138. Three comparison films had no detection. |

The registry count measures executable coverage. The blinded movie replay below measures detection on past defects. A model can return “clear” incorrectly or identify the wrong feature despite a complete checklist.

## Opus against Fable

The calibration used 30 complete movies with original scores, nine neck and 21 wisdom. Neck drafts 12, 18 and 20 had no independent overall label in the requested window. Wisdom drafts 25 and 25b share a report and stayed together. An additional first wisdom review covered a partial anatomy band. Independent Opus readings on its surviving partial visual evidence were 4.5 and 5.5 against Fable 3.0. Opus produced three P0 entries, including repeated tool findings, against seven labelled items. This partial case is excluded from the full-film statistics.

The original movie bytes were identified by digest. Opus saw the reference, native crops, motion and sound evidence with historical answers and mutable episode sidecars withheld. Sixty base movie reviews supplied two raw overall scores per film. Close-view and severity inspections were added to the recorded reviews. Fable reports were split by report number, 16 development films and 14 held out. The nonnegative fit uses the raw overall plus seven diagnostics. Ridge selection used leave-one-report-out error on development films only. Release still requires raw and calibrated scores of at least 9.5, the existing 7.5 diagnostic composite floor, class clearance and zero P0s.

| Split | Movies | Raw within ±0.5 | Raw MAE | Calibrated within ±0.5 | Calibrated MAE | Largest calibrated error |
|---|---:|---:|---:|---:|---:|---:|
| Development | 16 | 6/16 | 1.156 | 6/16 | 0.750 | 1.5 |
| Held out | 14 | 4/14 | 1.321 | 5/14 | 0.964 | 2.0 |
| All | 30 | 10/30 | 1.233 | 11/30 | 0.850 | 2.0 |

Wisdom draft31 had the largest calibrated miss, 6.5 against Fable 8.5. No Fable-labelled complete film reached 9.5, and the holdout consists of later and earlier edits of the same two subjects. The archive run was incremental. Earlier base judgements were retained when late close-view checks were added. A separate, fresh run of the final movie-review procedure on neck draft21 gave raw scores of 6 and 6 and a final 6.0, against Fable 9.0. It took 662 seconds and returned 28 P0 entries, including all three review14 defects. Fable had judged that film as variant B, treating the kg labels and estimate chip as absent. The fresh run is reported separately from the 8.0 calibrated result in the table. The 30 main saved reviews reported approximately $81.83 in CLI cost estimates, excluding separate adjudication and spot checks.

### Historical P0s

After scoring, a separate Opus matcher compared the numbered findings with the historical labels. Strict comparison required the reported defect at the relevant feature and time. Compound findings required both headline defects. The blinded model inspections recovered 22 of 47 explicit P0s. The flash detector recovered two more, giving **24/47 (51.1%)**, with 23 missed. Neck draft21 recovered all three, including the closing jaw breakthrough and wrong shoulder landmark. Misses included the early neck plumb line, wisdom gum and flap problems, tool finish, root geometry, extraction path and material errors. All 16 complete films without an explicit Fable P0 still received at least one Opus P0. The 247 P0 entries across all films include duplicates. Unlabelled findings were not independently classified as false positives.

Each row gives the original movie digest prefix. Parentheses give the numbered historical P0s matched. A dash means that the source supplied no explicit P0 for the film.

| Episode | Draft | File MD5 prefix | Split | Fable | Raw Opus mean | Calibrated | Labelled P0s caught |
|---|---|---|---|---:|---:|---:|---|
| Neck | 10 | `1dc0a8d6138b` | development | 7.5 | 6.00 | 8.0 | 0/1 |
| Neck | 11 | `8d60d1467ecd` | heldout | 8.0 | 6.25 | 8.0 | — |
| Neck | 13 | `7d417a3dce42` | development | 8.5 | 6.25 | 7.5 | — |
| Neck | 14 | `2fb9133f1285` | heldout | 8.5 | 6.75 | 7.5 | — |
| Neck | 15 | `66eacbfe9792` | development | 9.0 | 6.25 | 7.5 | — |
| Neck | 16 | `7dafea6ab1c5` | heldout | 9.0 | 6.25 | 7.5 | — |
| Neck | 17 | `69302efa4281` | development | 8.5 | 7.00 | 8.0 | — |
| Neck | 19 | `0c7636f0e72f` | heldout | 8.5 | 6.50 | 7.0 | — |
| Neck | 21 | `cdd8a51cffe9` | development | 9.0 | 6.50 | 8.0 | 3/3 (1, 2, 3) |
| Wisdom | 10 | `efb8b834a932` | development | 4.0 | 4.75 | 4.0 | 3/6 (1, 3, 6) |
| Wisdom | 11 | `8a9960decd3e` | heldout | 4.0 | 5.50 | 5.0 | 5/6 (1, 3, 4, 5, 6) |
| Wisdom | 12 | `d810daa0eec1` | development | 5.0 | 6.75 | 6.0 | 4/4 (1, 2, 3, 4) |
| Wisdom | 13 | `5b8e359a1c6f` | heldout | 6.0 | 6.25 | 5.5 | 2/4 (3, 4) |
| Wisdom | 14 | `f10c50fe2f0f` | development | 6.0 | 7.25 | 7.0 | 3/4 (2, 3, 4) |
| Wisdom | 16 | `800bf6e391fb` | heldout | 6.0 | 7.50 | 7.5 | 0/3 |
| Wisdom | 18 | `15de4c889c67` | development | 6.5 | 7.25 | 6.5 | 2/3 (1, 2) |
| Wisdom | 20 | `c3ff616c862e` | heldout | 7.0 | 7.50 | 7.5 | 1/3 (2) |
| Wisdom | 21 | `48b9a6d65001` | development | 7.0 | 7.25 | 7.0 | 0/4 |
| Wisdom | 22 | `9cec517c83c7` | heldout | 7.0 | 7.50 | 7.0 | 1/2 (2) |
| Wisdom | 23 | `becba4146b67` | development | 7.5 | 7.75 | 7.5 | 0/2 |
| Wisdom | 24 | `4cb7fa6dfa0b` | heldout | 7.5 | 6.75 | 6.5 | 0/2 |
| Wisdom | 25 | `c4cdeb4ac8ee` | development | 7.0 | 7.75 | 8.5 | — |
| Wisdom | 25b | `8fee52b8c394` | development | 8.0 | 7.50 | 7.0 | — |
| Wisdom | 26 | `917542a48bbf` | heldout | 8.0 | 8.00 | 8.0 | — |
| Wisdom | 27 | `453b5bb34d11` | development | 8.0 | 7.00 | 7.0 | — |
| Wisdom | 28 | `00097df2db5a` | heldout | 8.5 | 7.25 | 7.0 | — |
| Wisdom | 29 | `6cbb5989a435` | development | 8.5 | 7.50 | 7.5 | — |
| Wisdom | 31 | `b44dc7022e4d` | heldout | 8.5 | 7.25 | 6.5 | — |
| Wisdom | 33 | `d7c49535309e` | development | 8.5 | 7.50 | 7.5 | — |
| Wisdom | 34 | `3f6f4d9a8f6b` | heldout | 9.0 | 7.50 | 7.5 | — |

## Render time and worked examples

The shipped neck scene is 1,080 frames at 30 fps. The measured draft preset renders at 25% linear resolution, starts at four Cycles samples, uses Metal and denoising, and raises sampling on translucent transitions. The build took 16.5 seconds. Rendering the 88 selected stills took 44.96 seconds. A separate, uninterrupted Blender process rendered all 1,080 raw frames in **503.02 seconds**, 203.02 seconds over budget. Compositing, narration and Opus are additional. This benchmark did not count as a submitted movie.

Two earlier full renders took 9m04.84s at 25% and 8m52.85s at 20%. Another intermediate scene completed in 7m48.63s. Load and scene revisions differed. A 16% / two-sample probe failed the locked noise check. Checking every frame then exposed failures at f753, f824–826 and f839 that once-per-second sampling missed. The full-movie gate now checks every raw frame. With the shipped sampling windows, all 1,080 frames were examined. Fifty-seven had enough translucent pixels to score. The worst relative noise was **0.079** at f81 against the locked **0.080** ceiling. All 62 dissolve frames passed connected subject area, with a minimum of **8.09%** at f850 against **6.5%**. The threshold lock passed.

| Worked example | Still checks | Opus result | Unresolved findings |
|---|---|---|---|
| Neck, 36 s | 20/20 deterministic still checks, 88 frames in the shot inspection | 6.5, three P0s, 13 P1s | Opus called a clavicle-like rod at f800, dark geometry during the disc-to-muscle transition at f752, and a low-confidence isolated tick below the scapula at f1033. It also flagged disc material and the length of the muscle beat. |
| Wisdom eruption site, 32 s | 16/16 deterministic still checks, 43 frames in the shot inspection | 6.5, zero P0s, seven P1s | The payoff label ended early, the dissolve showed panels and the opening framing did not clearly introduce the jaw. Visible class failures blocked submission. |

## Two Sonnet measurements

The first pilot used a 36-second cervical-nerve-root topic on an earlier kit. It ran from 11:23:32 to 12:11:02 UTC (47m30s). It produced 44 stills, no movie, a still score of 5.0 and six P0 entries. Findings included premature skull visibility and a nerve ending in empty space. The pilot created `/tmp/nerve_prof` outside the worktree. I stopped the pilot, let the pending review finish, moved all six confirmed profiling files into the worktree and verified that the external directory was gone. Standalone fixture tests also used automatically removed OS temporary directories. The final fixture checks ran with the worktree as their temporary root.

The replacement was a new 32-second short, **“앞니와 큰어금니는 왜 모양이 다를까?”**, about lower incisor edges and molar chewing surfaces. The builder ran `claude -p --model sonnet` with the original gates and actual Opus calls. A macOS filesystem sandbox restricted writes to its episode, temp, cache and process-state directories inside the worktree. Both the branch kit and the live kit were read-only. The frozen kit SHA-256 was `99949aab9dcfee6608b1d098ace27f075663e34628af9e66b801d46a7d1868d1`. The frozen trial and the branch changes made during it are distinct measurements.

The first uninterrupted Sonnet invocation ran from 12:23:13 to 13:54:16 UTC (91m03s). It chose to stop after pf11 because it judged that a full movie and review would no longer fit. Its nine graded preflights and two build failures are recorded below. A second invocation of the same Sonnet model picked up its saved episode at 14:02:44 UTC. It received the original brief, the original deadline and an instruction to continue even if only another still preflight fit. It received no visual repair from another builder. The intervening 8m27s count toward the two-hour episode clock.

Opus scores in this table apply only to the composited still packet. Elapsed time runs from the original topic assignment. Multiple P0 entries can point to the same frame. “Open defect classes” counts classes marked as visibly defective by Opus. Silent stills also have movie-only checks awaiting playback.

| Attempt | Elapsed | Stills | Render seconds | Opus | P0 | P1 | Open defect classes | P0 frames or build failure |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| pf01 | 0:16:23 | 40 | 261.1 | 6.0 | 2 | 10 | 11 | f84, f614 |
| pf02 | 0:27:34 | 44 | 60.6 | 6.5 | 0 | 12 | 12 | — |
| pf03 | 0:37:27 | 47 | 86.4 | 6.5 | 1 | 8 | 11 | f944 |
| pf04 | 0:46:57 | 50 | 101.7 | 6.5 | 0 | 11 | 11 | — |
| pf05 | 0:50:20 | — | — | — | — | — | — | AttributeError: 'Action' object has no attribute 'fcurves' |
| pf06 | 0:58:35 | 50 | 69.3 | 6.5 | 0 | 10 | 11 | — |
| pf07 | 1:00:10 | — | — | — | — | — | — | StopIteration |
| pf08 | 1:06:45 | 50 | 97.9 | 6.5 | 1 | 5 | 6 | f72 |
| pf09 | 1:14:43 | 50 | 96.1 | 6.5 | 2 | 8 | 8 | f72, f72 |
| pf10 | 1:22:03 | 50 | 67.0 | 7.0 | 0 | 10 | 10 | — |
| pf11 | 1:29:36 | 50 | 87.3 | 6.5 | 1 | 7 | 8 | f78 |
| pf12 | 1:47:03 | 49 | 59.5 | 6.5 | 1 | 6 | 7 | f69 |
| pf13 | 1:53:58 | 49 | 56.7 | 6.5 | 2 | 8 | 7 | f69, f66 |

The final builder response arrived at **14:17:58 UTC**, 1h54m45s after the topic was assigned. The continuation itself ran for 15m14s. It stopped at step 4 after pf13 with 5m15s remaining, estimating another complete preflight would take about six minutes. The two-hour cutoff snapshot contained 13 attempts, 11 graded packets, two build failures and **zero movie files**. There is no complete-draft Opus score or movie P0 count. The builder produced a Korean script and dry-run geometry, but never reached Sohee synthesis, movie sound or phone playback.

The first two attempts also failed the machine wording and caption-evidence checks. Every subsequently graded packet passed its frozen machine checks. The early P0s concerned the jaw moving out of the fading head and a clipped callout. Later reviews alternately reported pale disc and wire artefacts at the face-to-jaw dissolve. The best still result, pf10, was 7.0 with zero P0s and ten open visual classes. The phone-person opener also failed to introduce the dental action. The screenshot checks could block a visibly defective movie. The run shows the cost of that block when the builder cannot resolve the cause.

I separately regraded the immutable pf11 and pf13 still packets with the branch rubric. The digests matched the original inputs in both cases. Pf11 changed from 6.5 with one P0 to 6.0 with two (f69 and f74). Pf13 stayed at 6.5 while its P0 count changed from two to zero, with six visibly defective classes still open. These are repeat readings of the same pixels, outside the timed trial. The final branch also rejects the on-screen “단순화한 3D 그림” notice that the frozen builder inserted. A fresh end-to-end solo episode on the shipped code remains unmeasured.

## Remaining production gaps

1. The five-draft, 9.5 release target has no successful timed episode on this branch. The dental run never reached scored motion, narration or audio. A zero-P0 still packet alone did not qualify for submission.
2. The scorer missed 23 historical P0s and exceeded the half-point tolerance on 19 of 30 movies. The archive has no 9.5 positive and covers two subjects. The independent neck21 replay and the two identical-still regrades show how much individual findings can move.
3. The full renderer exceeds five minutes on the measured Mac. The 16% / two-sample experiment failed the existing speckle limit at f530. Cutting resolution further without checking opacity transitions would trade elapsed time for visible noise.
4. The worked examples remain editorially blocked. The jaw example needs a more legible opening and payoff, a cleaner dissolve and verified geometry before it can depict a third-molar extraction. The neck example still needs a satisfactory disc, nerve and muscle sequence under visual review. The sparse still gate cannot establish the quality of the complete temporal sequence.

## Reproducing the checks

From the repository root on the measured Mac, use the shared Python environment, the installed Blender/Metal renderer, the read-only source pack and a configured Claude CLI. The normal production entry points and confirmation step are in [the Sonnet runbook](anat_kit/RUNBOOK.md). The archive command writes new blinded reviews to the directory given as its second argument. Fresh model scores can vary.

```sh
export PY=/Users/isaac/projects/verdict-kr/work/.venv/bin/python
export TMPDIR="$PWD/.astra-work/tmp" PYTHONDONTWRITEBYTECODE=1
mkdir -p "$TMPDIR"
"$PY" anat_kit/gates/thresholds.py check
"$PY" anat_kit/gates/defects_meta.py
"$PY" anat_kit/gates/calibrate.py \
  /Users/isaac/projects/verdict-kr/work/episodes .astra-work/new-replay
```

The local evidence is under `.astra-work/`. The archive measurements are in `calibration/replay/agreement.json`, `calibration/strict-matches/` and `calibration/fresh-neck21/`. The timed builder evidence is in `validated/`. The shipped neck stills and full render measurements are in `shipped/neck/gates/` and `shipped-render/`; the worked jaw packet is in `locked-scenes/wisdom/gates/`. The report retains the per-film and per-attempt measurements in version control. Generated media and model transcripts remain local.
