"""Poetic Echo signature motif — original, synthesized from scratch.

Four notes A4-E5-D5-A5 (open, rising) and the mirror A5-D5-E5-A4 (end, falling),
a soft bell/felt-piano timbre, a tape-style echo (the "Echo" in the name) and a
short room reverb. Output: 48 kHz stereo 24-bit WAV.
"""
import sys
import numpy as np
from scipy.signal import fftconvolve, butter, sosfilt
import soundfile as sf

SR = 48000
RNG = np.random.default_rng(7)


def note(freq, dur):
    t = np.arange(int(dur * SR)) / SR
    partials = [(1.0, 1.00, 1.8), (2.0, 0.38, 0.9), (3.0, 0.12, 0.55), (4.17, 0.06, 0.3), (5.43, 0.025, 0.18)]
    x = np.zeros_like(t)
    for ratio, amp, decay in partials:
        x += amp * np.sin(2 * np.pi * freq * ratio * t + RNG.uniform(0, 2 * np.pi)) * np.exp(-t / decay)
    att = np.minimum(1.0, t / 0.006)
    hammer = RNG.normal(0, 1, len(t)) * np.exp(-t / 0.012) * 0.04
    hammer = sosfilt(butter(2, 2500, "low", fs=SR, output="sos"), hammer)
    return (x * att + hammer) * 0.25


def echo(x, delay=0.21, fb=0.38, taps=4):
    out = x.copy()
    lp = butter(2, 3000, "low", fs=SR, output="sos")
    d = int(delay * SR)
    tap = x.copy()
    for k in range(1, taps + 1):
        tap = sosfilt(lp, tap) * fb
        shifted = np.zeros_like(out)
        shifted[k * d:] = tap[: len(out) - k * d]
        out += shifted
    return out


def reverb(x, rt=0.9):
    n = int(rt * SR)
    t = np.arange(n) / SR
    ir = RNG.normal(0, 1, (n, 2)) * np.exp(-t * 6.9 / rt)[:, None]
    ir = sosfilt(butter(2, 5000, "low", fs=SR, output="sos"), ir, axis=0)
    ir /= np.abs(ir).sum(axis=0) ** 0.5 * 4
    wet = np.stack([fftconvolve(x[:, c], ir[:, c])[: len(x)] for c in range(2)], axis=1)
    return 0.82 * x + 0.35 * wet


def motif(freqs, starts, total, pans):
    n = int(total * SR)
    mono_l = np.zeros(n)
    mono_r = np.zeros(n)
    for f, s, p in zip(freqs, starts, pans):
        seg = note(f, total - s)
        i = int(s * SR)
        mono_l[i:i + len(seg)] += seg * np.cos((p + 1) * np.pi / 4)
        mono_r[i:i + len(seg)] += seg * np.sin((p + 1) * np.pi / 4)
    x = np.stack([echo(mono_l), echo(mono_r, delay=0.23)], axis=1)
    x = reverb(x)
    fade = int(0.25 * SR)
    x[-fade:] *= np.linspace(1, 0, fade)[:, None] ** 2
    x /= np.abs(x).max()
    return x * 10 ** (-1.5 / 20)  # peak -1.5 dBFS


A4, D5, E5, A5 = 440.0, 587.33, 659.26, 880.0

if __name__ == "__main__":
    out = sys.argv[1]
    sf.write(f"{out}/motif_open.wav", motif([A4, E5, D5, A5], [0.0, 0.26, 0.52, 0.80], 2.0, [-0.3, 0.2, -0.1, 0.3]), SR, subtype="PCM_24")
    sf.write(f"{out}/motif_end.wav", motif([A5, D5, E5, A4], [0.0, 0.2, 0.4, 0.62], 1.5, [0.3, -0.1, 0.2, -0.3]), SR, subtype="PCM_24")
    print("ok")
