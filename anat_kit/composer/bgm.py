"""A quiet pad for under a film: four warm chords turning round (Fmaj9, Cadd9, Dm9, B flat maj7: it opens on the major), made here from sines, so it is ours to use anywhere.

    pad(n, rate) -> (n, 2) float32, seamless when repeated (the last chord's release runs into the first)
    chord_at(t, n, rate) -> the pitch classes sounding at sample t (for a note laid over the pad)

Owner, 8 Dec 2026, on the brain-implant draft: "Bgm을 좀 어울리는걸 은은하게 깔아". The score before it was one low drone, which a listening model reads as
"a low ominous drone" (z +3.2, first of 322 descriptions) and not as music.
"""
import numpy as np
from scipy.signal import butter, sosfiltfilt

CHORDS = ((53, 57, 60, 64, 67), (48, 55, 60, 62, 64), (50, 57, 60, 64, 65), (58, 62, 65, 69, 53))      # MIDI notes, none below C3: a pad lower than that read as a drone
CLASSES = ({5, 9, 0, 4, 7}, {0, 4, 7, 2}, {2, 5, 9, 0, 4}, {10, 2, 5, 9})
TURNS = 16                 # chords in the film: four times round
PARTIALS = ((1, 1.), (2, .30), (3, .14), (4, .05))


def _spans(n):
    edges = np.linspace(0, n, TURNS + 1).round().astype(int)
    return [(int(a), int(b), k % len(CHORDS)) for k, (a, b) in enumerate(zip(edges, edges[1:]))]


def chord_at(t, n, rate=48000):
    return next(CLASSES[c] for a, b, c in _spans(n) if a <= t % n < b)


def pad(n, rate=48000):
    out = np.zeros((n, 2)); fade = round(1.3 * rate); rng = np.random.default_rng(7)
    for a, b, c in _spans(n):
        m = b - a + fade; t = np.arange(m) / rate
        env = np.ones(m); w = .5 - .5 * np.cos(np.linspace(0, np.pi, fade)); env[:fade] = w; env[-fade:] = w[::-1]      # each chord comes up under the one before it
        voice = np.zeros((m, 2))
        for i, note in enumerate(CHORDS[c]):
            f0 = 440. * 2 ** ((note - 69) / 12); level = 1. / (1. + .28 * i)
            for cents, pan in ((-2.2, -.55), (0., 0.), (2.2, .55)):      # a wider detune beat like something under water
                f = f0 * 2 ** (cents / 1200); ph = rng.uniform(0, 2 * np.pi)
                tone = sum(g * np.sin(2 * np.pi * f * h * t + ph * h) for h, g in PARTIALS)
                swell = 1. + .04 * np.sin(2 * np.pi * (.09 + .011 * i) * t + ph)      # each voice breathes at its own slow rate
                voice[:, 0] += level * (1 - pan) * .5 * tone * swell; voice[:, 1] += level * (1 + pan) * .5 * tone * swell
        voice *= env[:, None]
        idx = (a - fade // 2 + np.arange(m)) % n
        np.add.at(out, idx, voice)
    # A few soft notes over the chords, one to each quarter of a chord, taken from the chord and never the same twice running: it is music, not a held tone.
    step = n / (TURNS * 4); last = None
    for k in range(TURNS * 4):
        c = (k // 4) % len(CHORDS); tones = [x + 12 for x in CHORDS[c] if x >= 57]
        note = tones[(k * 2 + k // 4) % len(tones)]
        if note == last: note = tones[(k * 2 + k // 4 + 1) % len(tones)]
        last = note; f = 440. * 2 ** ((note - 69) / 12); m = round(2.6 * rate); t = np.arange(m) / rate
        tone = (np.sin(2 * np.pi * f * t) + .22 * np.sin(4 * np.pi * f * t)) * np.exp(-t / .75) * np.minimum(1., t / .012)
        pan = (-.3, .25, -.1, .35)[k % 4]; level = (.50, .34, .42, .30)[k % 4]
        idx = (round(k * step) + np.arange(m)) % n
        np.add.at(out, idx, level * tone[:, None] * np.array([1 - pan, 1 + pan]))
    sos = butter(2, [110, 2100], 'bandpass', fs=rate, output='sos')
    out = sosfiltfilt(sos, np.concatenate([out[-rate:], out, out[:rate]]), axis=0)[rate:-rate]      # filtered round the loop, so the join stays clean
    return (out / np.max(np.abs(out))).astype('float32')
