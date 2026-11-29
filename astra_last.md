Committed `34d540a` locally on `anat-kit-pipeline`, including the `anat-kit-neck` merge and [ASTRA_PIPELINE_REPORT.md](/Users/isaac/worktrees/verdict-kr/anat-kit-pipeline/ASTRA_PIPELINE_REPORT.md).

**The pipeline did not meet the 9.5 release bar.**

| Measure | Result |
|---|---|
| Defect coverage | All 35 historical reviews represented. All 136 registry entries passed the enforcement check. |
| Opus agreement with Fable | Within ±0.5 on 11/30 movies overall and 5/14 held out. Detected 24/47 labelled P0s, including all three from neck review14. |
| Full draft render | 8m23s for 1,080 frames against the five-minute target. All frames passed the noise check. |
| New Sonnet episode | 13 preflight attempts across two invocations in 1h54m45s. Best still score 7.0. No movie qualified for submission. |

The solo run used a frozen kit. I regraded its final stills after the branch changes. A full solo run on the committed revision remains unverified.

An earlier pilot wrote six profiling files outside the worktree. I moved them back, verified the external directory was gone, and enforced worktree-only writes for the replacement run.