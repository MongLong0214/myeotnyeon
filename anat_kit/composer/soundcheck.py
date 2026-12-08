"""What a film's sound may do, checked on its cue log (audio.py writes it to audio_metrics.json), no audio needed.

A mix is refused when one recording is used more than MAX_USES times in the film, or when a recording comes back at a regular interval: the owner's ruling of 1 December
2026 on the fishhook-style mix ("반복되는 퓨슈슉 소리 거슬려"), where one wet recording fired every 34 frames through every step. Sound follows visible events and is sparse;
silence under the music is allowed. `RECORDINGS` is the one place a cue name is tied to its recording (audio.py reads it).
"""
import math

MAX_USES = 4          # per MAX_USES_SECONDS of film
MAX_USES_SECONDS = 30
REGULAR = .12          # relative spread of the gaps below which three or more uses count as a metronome

RECORDINGS = dict(wet='211605', fizz='212178', rush='680616', gurgle='209576',                       # the tube films' cues
                  heart='332816', sizzle='212178', pop='574752', weld='211605', dab='481075', tick='481935',
                  slice='595795', fibres='704771',
                  drill='707344', pierce='456772', snap='640672')      # the brain-implant film: a dental slow handpiece (a drill turning in bone), a pin pushed through cloth, tongs clicked shut      # the sound of a throbbing fingertip, a hot wire, a pierced plate, welling blood, cotton; the carpal-tunnel film: a blade drawn through gammon, fibres tearing (both CC0, anat_kit/assets/sfx_cc0)


MAX_CUE_SECONDS = 3.      # owner, 8 Dec 2026 (brain-implant draft, 'Zerg hatchery'): a wet recording held through a whole step lay under the film as a squelching bed; no effect sounds longer than this at a time
TRAIN = ('heart',)      # a train of single beats, each a short recording: its span is not one recording held


def log_of(cues):
    """[{cue, recording, f0, f1}] of a state's (first frame, last frame, cue) list."""
    return [dict(cue=c, recording=RECORDINGS[c], f0=int(a), f1=int(b)) for a, b, c in cues]


def max_uses(seconds=MAX_USES_SECONDS):
    """The most times one recording may be used in a film of this length: MAX_USES for each 30 s, rounded down so the rate is never looser (30 s: 4; 120 s: 16), and never fewer than MAX_USES."""
    return max(MAX_USES, math.floor(round(MAX_USES * seconds / MAX_USES_SECONDS, 9)))


def misses(log, seconds=MAX_USES_SECONDS):
    """Why this cue log is refused, one line each; [] when it passes. `seconds` is the film's length (plan.duration_s)."""
    out = []; by = {}; limit = max_uses(seconds)
    for c in log: by.setdefault(c['recording'], []).append(c)
    for c in log:
        if c['cue'] not in TRAIN and (c['f1'] - c['f0']) / 30 > MAX_CUE_SECONDS: out.append(f"cue {c['cue']} (recording {c['recording']}) sounds for {(c['f1'] - c['f0']) / 30:.1f} s from frame {c['f0']} (at most {MAX_CUE_SECONDS:g} s at a time)")
    for rec, uses in sorted(by.items()):
        starts = sorted(u['f0'] for u in uses)
        if len(uses) > limit: out.append(f"recording {rec} is used {len(uses)} times in {seconds:g} s (at most {limit}{'' if seconds == MAX_USES_SECONDS else f'; {MAX_USES} per {MAX_USES_SECONDS} s'}): {sorted({u['cue'] for u in uses})}")
        if len(starts) >= 3:
            gaps = [b - a for a, b in zip(starts, starts[1:])]; mean = sum(gaps) / len(gaps)
            if mean > 0 and all(abs(g - mean) <= REGULAR * mean for g in gaps): out.append(f"recording {rec} recurs every {round(mean)} frames, a metronome, not a sound for something on screen")
    return out
