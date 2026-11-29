Implemented and committed the template-first anatomy pipeline on `anat-kit-pipeline` in `143d723` and `e41870f`. **The factory did not meet the release target.** [Full measurement report](</Users/isaac/worktrees/verdict-kr/anat-kit-pipeline/ASTRA_FACTORY_REPORT.md>)

| Measurement | Result |
|---|---|
| Opus–Fable agreement within ±0.5 | **7/14 (50%)**, up from 5/14. Target was 80%. |
| P0 recall | **11/20 (55%)** with prior findings from the same movies. The new anchored review alone caught 9/20. Target was 100%. |
| Raw draft rendering | **2m41s** for a changed comparison scene and **6.73s** from cache. Cold builds exceeded five minutes. |
| Sonnet molar trial | Pilot scored **7.5** in **11m22s**. After template repairs, the same topic scored **7.0** in **16m32s**. Both still reviews found zero P0s and nine P1s. |

The molar trials produced **zero numbered movies**. Opus flagged the cropped dental arch and flat-looking dissolve, both outside Sonnet’s editable fields. No final qualified for Fable, so the 9.5 release score and two-hour repeatability remain unverified.

A separate neck preflight scored **8.0 with three P0s**. I fixed the duplicated comparison labels and verified all 17 affected frames. The closing skeleton and shoulder marker still move out of alignment during the dissolve.