"""Sounds synthesised here (licence 'original'): Freesound needs a token this machine does not hold, and no CC0 library with an
unauthenticated per-file API was found, so a sound is made from its description or refused. 48 kHz mono, 16 bit.

    make(words) -> (name of the recipe, samples in -1..1) or None
"""
import numpy as np

RATE = 48000


def _noise(n, low, high, seed=3):
    spectrum = np.fft.rfft(np.random.default_rng(seed).normal(size=n)); f = np.fft.rfftfreq(n, 1 / RATE)
    spectrum[(f < low) | (f > high)] = 0
    out = np.fft.irfft(spectrum, n); return out / (np.abs(out).max() + 1e-9)


def heartbeat(seconds=3.0):
    t = np.arange(int(seconds * RATE)) / RATE; out = np.zeros_like(t)
    for start in np.arange(0.1, seconds, 0.85):
        for offset, pitch, gain in ((0, 55, 1.0), (0.3, 70, 0.7)):
            d = t - start - offset; out += gain * np.where(d > 0, np.sin(2 * np.pi * pitch * d) * np.exp(-d * 28), 0)
    return out


def whine(seconds=2.0):
    t = np.arange(int(seconds * RATE)) / RATE; pitch = 5200 + 300 * np.sin(2 * np.pi * 1.3 * t)
    return (0.6 * np.sin(2 * np.pi * np.cumsum(pitch) / RATE) + 0.4 * _noise(len(t), 3000, 12000)) * np.minimum(1, t * 8) * np.minimum(1, (seconds - t) * 8)


def hiss(seconds=2.0):
    t = np.arange(int(seconds * RATE)) / RATE
    return _noise(len(t), 800, 9000) * (0.7 + 0.3 * np.sin(2 * np.pi * 3 * t)) * np.minimum(1, t * 6) * np.minimum(1, (seconds - t) * 6)


def click(seconds=0.4):
    t = np.arange(int(seconds * RATE)) / RATE
    return (np.sin(2 * np.pi * 1800 * t) + _noise(len(t), 1500, 9000)) * np.exp(-t * 90)


def squelch(seconds=1.5):
    t = np.arange(int(seconds * RATE)) / RATE
    return _noise(len(t), 120, 1400) * np.abs(np.sin(2 * np.pi * 2.2 * t)) ** 3 * np.minimum(1, (seconds - t) * 5)


def beep(seconds=2.0):
    t = np.arange(int(seconds * RATE)) / RATE
    return np.sin(2 * np.pi * 880 * t) * ((t % 1.0) < 0.12)


RECIPES = {heartbeat: 'heartbeat heart beat pulse thump', whine: 'drill whine ultrasonic scaler saw buzz bur handpiece laser', hiss: 'suction hiss air breath aspirator spray irrigation',
           click: 'click snap staple stapler clip cut snip', squelch: 'squelch wet slosh drip blood fluid tissue', beep: 'beep monitor alarm'}


def make(words):
    scored = max(((len(set(words) & set(keys.split())), recipe) for recipe, keys in RECIPES.items()), key=lambda s: s[0])
    if not scored[0]:
        return None
    out = scored[1](); return scored[1].__name__, 0.8 * out / (np.abs(out).max() + 1e-9)
