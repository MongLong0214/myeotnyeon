# Reference audio

- The owner’s [first Short](https://www.youtube.com/shorts/nlFa690wPbU) and [second Short](https://www.youtube.com/shorts/pcY9WAneCdw) were fetched with `yt-dlp`. Their decoded PCM hashes match `ref.webm` and `ref2.webm` respectively, so the five files contain three distinct audio mixes.
- `ref` (32.25 s) measures −13.2 LUFS-I, −1.3 dBTP, 5.6 LU LRA. The cool documentary bed uses light pizzicato and percussion, with a low bed at 19.60–20.15 s (≈−39 LUFS) and a 0.50 s quiet tail.
- `ref2` (57.43 s) measures −11.2 LUFS-I, +0.2 dBTP, 3.5 LU LRA. Electronic and pizzicato cues give way to a funkier bed under narration. Eight drops last 0.30–0.70 s, typically around −34 to −40 LUFS.
- `ref3` (75.87 s) measures −14.0 LUFS-I, +0.4 dBTP, 8.8 LU LRA. A tense orchestral opening gives way to lighter documentary music and a dark trap-like outro. The last 5.47 s average ≈−65 LUFS.
- Mixed-track tempo estimates are 110, 92 and 115 BPM respectively. Speech, cue changes and stop-downs make the beat grids low-confidence.
- Foreground narration and underscore dominate. Short pops, sweeps, bass hits and occasional Foley sit above the bed. Mixed-track low-level floors are roughly −31, −32 and −36 dBFS. These masters give limited evidence for isolated room tone and the recording provenance of individual effects.
- Tagged SFX candidates per successive 10 s window, including partial tails, are `ref` 7/5/12/1, `ref2` 5/5/3/5/4/6, `ref3` 3/6/3/2/3/6/13/1. Estimates use detected effects at least 6 dB above the local bed and exclude speech and music tags.
- Against detected hard cuts, `ref2` has 3/3 nearest onsets within 100 ms (50 ms median absolute offset) and `ref3` has 4/8 (51 ms median within that window). Neither has a strong accent inside one frame of a cut. No hard cut registered in `ref` at the same threshold.

## Draft 5 mix

- A plucked suspense bed with an estimated 111 BPM pulse, short gaps and contact-driven accents follows the references’ documentary pacing. The music ducks for cutting, suction, rinsing and closure.
- A sparse first act gives way to denser layers at 12.50–22.10 s, with longer quiet stretches around the socket and specimen. The OR recording stays low and the monitor appears intermittently.
- Both crown cracks peak on the visible split at 1.20 s and 23.30 s after short stop-downs. Instrument, tissue, fluid and closure effects follow picture contacts inside the shots.
- The delivered AAC measures −14.0 LUFS-I, −2.3 dBTP and 9.5 LU LRA. The opening crack is the loudest sample peak. The H.264 picture stream and packet timing match draft 5 across all 1,053 frames.
