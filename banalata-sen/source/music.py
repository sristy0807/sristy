"""Original score for বনলতা সেন: tanpura drone + bansuri alap in Raga Puriya Dhanashri (the sunset raga),
tuned to Sa = E, plus ambience drawn from the poem (night sea, wind, dusk crickets, dew, the kite, birds coming home).
Music sits in the pauses and ducks under the voice."""
import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt, fftconvolve

SR = 48000
DUR = 138.65
N = int(DUR * SR)
rng = np.random.default_rng(7)
SA = 82.41 * 4          # E4 for the flute; drone uses E2/E3/B2


def lp(x, f, o=2):
    return sosfilt(butter(o, f, "low", fs=SR, output="sos"), x)


def hp(x, f, o=2):
    return sosfilt(butter(o, f, "high", fs=SR, output="sos"), x)


def bp(x, lo, hi, o=2):
    return sosfilt(butter(o, [lo, hi], "band", fs=SR, output="sos"), x)


def place(buf, sig, t):
    i = int(t * SR)
    if i >= len(buf):
        return
    j = min(len(buf), i + len(sig))
    buf[i:j] += sig[: j - i]


# ------------------------------------------------------------ tanpura
def pluck(f0, dur=7.0, seed=0):
    r = np.random.default_rng(seed)
    t = np.arange(int(dur * SR)) / SR
    out = np.zeros_like(t)
    for k in range(1, 34):
        fk = f0 * k * (1 + 0.0004 * r.standard_normal())
        if fk > 9000:
            break
        # jawari: a spectral bump that rises through the harmonics as the note rings
        centre = 4 + 10 * (1 - np.exp(-t / 1.6))
        amp = (1.0 / k ** 0.9) * (0.35 + 1.2 * np.exp(-((k - centre) ** 2) / 18.0))
        dec = np.exp(-t / (3.2 / (1 + 0.05 * k)))
        out += amp * dec * np.sin(2 * np.pi * fk * t + r.uniform(0, 6.28))
    att = np.minimum(1, t / 0.012)
    return out * att


def tanpura():
    buf = np.zeros(N + SR * 8)
    strings = [123.47, 164.81, 164.81, 82.41]   # Pa(low) Sa Sa Sa(low)
    cache = {i: pluck(f, seed=i) for i, f in enumerate(strings)}
    t, i = 0.2, 0
    while t < DUR:
        s = i % 4
        g = [0.8, 0.62, 0.62, 1.0][s] * rng.uniform(0.85, 1.05)
        place(buf, cache[s] * g, t)
        t += [0.95, 0.95, 0.95, 1.55][s] * rng.uniform(0.97, 1.03)
        i += 1
    x = lp(buf[:N], 5000)
    return x


# ------------------------------------------------------------ bansuri
SW = {-5: "P", -4: "d", -1: "N", 0: "S", 1: "r", 4: "G", 6: "M", 7: "P", 8: "d", 11: "N", 12: "S'", 13: "r'"}


def flute(phrase, t0):
    """phrase: [(semitone, dur), ...] — continuous breath with meend between notes."""
    total = sum(d for _, d in phrase) + 0.5
    n = int(total * SR)
    t = np.arange(n) / SR
    tgt = np.zeros(n)
    edges = []
    tt = 0
    for s, d in phrase:
        a, b = int(tt * SR), int((tt + d) * SR)
        tgt[a:b] = s
        edges.append(tt)
        tt += d
    tgt[int(tt * SR):] = phrase[-1][0]
    # meend: smooth the pitch steps (~90 ms glide)
    k = int(0.09 * SR)
    ker = np.hanning(2 * k + 1)
    ker /= ker.sum()
    semi = np.convolve(np.pad(tgt, k, mode="edge"), ker, mode="valid")
    vib = np.zeros(n)
    tt = 0
    for s, d in phrase:   # vibrato blooms late in each held note
        a, b = int(tt * SR), int((tt + d) * SR)
        u = np.arange(b - a) / SR
        vib[a:b] = 0.13 * np.clip((u - 0.25) / 0.4, 0, 1) * np.sin(2 * np.pi * 5.2 * u)
        tt += d
    f = SA * 2 ** ((semi + vib) / 12)
    ph = 2 * np.pi * np.cumsum(f) / SR
    tone = np.sin(ph) + 0.22 * np.sin(2 * ph + 0.3) + 0.07 * np.sin(3 * ph + 1.1)
    breath = bp(rng.standard_normal(n), 900, 3800) * 0.05
    env = np.minimum(1, t / 0.18) * np.clip((total - 0.15 - t) / 0.55, 0, 1)
    # small accent at each note start
    for e in edges[1:]:
        env *= 1 - 0.18 * np.exp(-((t - e) ** 2) / (2 * 0.03 ** 2))
    sig = (tone + breath * (1 + 2 * np.exp(-t / 0.2))) * env
    return lp(sig, 6000), t0


PHRASES = [
    (5.75, [(-1, 0.45), (1, 0.4), (4, 0.75)]),
    (24.95, [(6, 0.45), (4, 0.4), (1, 0.85)]),
    (36.95, [(4, 0.35), (6, 0.35), (8, 0.45), (7, 0.65)]),
    (40.7, [(7, 0.55), (6, 0.3), (4, 0.45), (6, 0.35), (1, 0.45), (4, 0.35), (1, 0.3), (0, 0.8)]),
    (47.95, [(11, 0.5), (13, 0.45), (12, 0.95)]),
    (68.0, [(7, 0.45), (8, 0.4), (7, 0.85)]),
    (77.65, [(4, 0.55), (1, 0.55), (4, 0.85)]),
    (81.65, [(6, 0.45), (8, 0.45), (11, 0.45), (12, 1.05)]),
    (90.95, [(12, 0.45), (11, 0.35), (8, 0.45), (7, 0.55), (6, 0.35), (4, 0.6)]),
    (104.55, [(7, 0.4), (6, 0.35), (4, 0.6)]),
    (111.3, [(11, 0.4), (12, 0.65)]),
    (125.75, [(4, 0.5), (1, 0.55), (0, 0.75)]),
    (136.3, [(-1, 0.5), (1, 0.5), (0, 1.2)]),
]


def bansuri():
    buf = np.zeros(N + SR * 4)
    for t0, ph in PHRASES:
        sig, _ = flute(ph, t0)
        place(buf, sig, t0)
    return buf[:N]


# ------------------------------------------------------------ ambience
def window(t0, t1, fade=1.5):
    t = np.arange(N) / SR
    return np.clip((t - t0) / fade, 0, 1) * np.clip((t1 - t) / fade, 0, 1)


def sea():
    t = np.arange(N) / SR
    base = lp(rng.standard_normal(N), 500, 2)
    hiss = bp(rng.standard_normal(N), 1500, 6000)
    swell = 0.5 + 0.5 * np.sin(2 * np.pi * t / 6.5) ** 3
    crash = np.clip(np.sin(2 * np.pi * t / 6.5 - 0.6), 0, 1) ** 6
    x = base * (0.4 + 0.6 * swell) + 0.35 * hiss * crash
    w = 0.6 * window(7.0, 13.6, 1.5) + 1.0 * window(27.8, 33.6, 1.2) + 0.75 * window(54.4, 68.8, 1.5)
    return x * w


def wind():
    t = np.arange(N) / SR
    x = bp(rng.standard_normal(N), 180, 900)
    g = 0.6 + 0.4 * np.sin(2 * np.pi * t / 4.3) * np.sin(2 * np.pi * t / 2.7)
    return x * g * window(18.8, 25.5, 1.5)


def crickets():
    buf = np.zeros(N)
    for c in range(4):
        f = rng.uniform(4300, 5200)
        t = 93.0 + rng.uniform(0, 1.5)
        while t < 128.5:
            for p in range(3):
                n = int(0.018 * SR)
                u = np.arange(n) / SR
                place(buf, np.sin(2 * np.pi * f * u) * np.hanning(n) * rng.uniform(0.6, 1.0), t + p * 0.035)
            t += rng.uniform(0.55, 1.1)
    return buf * window(93.5, 128.5, 2.5)


def dew():
    buf = np.zeros(N)
    t = 95.6
    while t < 99.8:
        f = rng.uniform(1800, 2900)
        n = int(0.25 * SR)
        u = np.arange(n) / SR
        place(buf, np.sin(2 * np.pi * f * u * (1 - 0.06 * u)) * np.exp(-u / 0.05), t)
        t += rng.uniform(0.35, 0.8)
    return buf


def kite():
    buf = np.zeros(N)
    for t0 in (101.9, 103.3):
        d = 0.9
        n = int(d * SR)
        u = np.arange(n) / SR
        f = 2600 - 700 * u / d + 120 * np.sin(2 * np.pi * 14 * u) * (u > 0.25)
        ph = 2 * np.pi * np.cumsum(f) / SR
        env = np.minimum(1, u / 0.05) * np.clip((d - u) / 0.3, 0, 1)
        place(buf, np.sin(ph) * env, t0)
    return buf


def birds():
    buf = np.zeros(N)
    t = 118.7
    while t < 121.6:
        for k in range(rng.integers(2, 4)):
            d = rng.uniform(0.06, 0.12)
            n = int(d * SR)
            u = np.arange(n) / SR
            f0 = rng.uniform(3200, 4600)
            f = f0 + rng.choice([-1, 1]) * 1200 * u / d
            place(buf, np.sin(2 * np.pi * np.cumsum(f) / SR) * np.hanning(n), t + k * 0.13)
        t += rng.uniform(0.35, 0.7)
    return buf


def reverb(x, rt=2.4, mix=0.3):
    n = int(rt * SR)
    t = np.arange(n) / SR
    ir = rng.standard_normal(n) * np.exp(-6.9 * t / rt)
    ir = lp(ir, 5000)
    ir /= np.sqrt(np.sum(ir ** 2))
    wet = fftconvolve(x, ir)[: len(x)]
    return x * (1 - mix) + wet * mix


def rms_db(x):
    return 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-12)


def voice_env(v):
    hop = int(0.02 * SR)
    e = np.sqrt(np.convolve(v ** 2, np.ones(hop) / hop, mode="same"))
    db = 20 * np.log10(e + 1e-9)
    act = np.clip((db + 42) / 12, 0, 1)
    out = np.zeros_like(act)
    a = 0.0
    att, rel = np.exp(-1 / (0.03 * SR)), np.exp(-1 / (0.45 * SR))
    for i in range(0, len(act), 48):        # control-rate smoothing, then interpolate
        x = act[i]
        a = x + (a - x) * (att ** 48 if x > a else rel ** 48)
        out[i:i + 48] = a
    return out


if __name__ == "__main__":
    voice, sr = sf.read("work/master.wav", always_2d=True)
    v = voice.mean(1)[:N]
    v = np.pad(v, (0, N - len(v)))
    duck = voice_env(v)
    t = np.arange(N) / SR

    dr = tanpura()
    dr = dr / np.sqrt(np.mean(dr ** 2)) * 10 ** (-29 / 20)
    dr *= np.clip(t / 3.0, 0, 1) * np.clip((DUR - t) / 2.5, 0, 1)
    fl = bansuri()
    fl = fl / np.max(np.abs(fl)) * 10 ** (-11 / 20)
    amb = (sea() * 0.9 + wind() * 0.5)
    amb = amb / (np.sqrt(np.mean(amb[amb != 0] ** 2)) + 1e-9) * 10 ** (-35 / 20)
    sfx = crickets() * 10 ** (-38 / 20) / 0.3 + dew() * 10 ** (-33 / 20) + kite() * 10 ** (-30 / 20) + birds() * 10 ** (-34 / 20)

    music = reverb(dr * (1 - 0.35 * duck) + fl * (1 - 0.8 * duck), 2.6, 0.32)
    amb_all = reverb(amb + sfx, 1.6, 0.2) * (1 - 0.5 * duck)
    bed = music + amb_all
    # gentle stereo: decorrelate with a short delay on one side
    d = int(0.011 * SR)
    L = bed
    R = np.concatenate([np.zeros(d), bed[:-d]]) * 0.92 + bed * 0.08
    st = np.stack([L, R], 1)
    sf.write("work/bed.wav", st.astype(np.float32), SR)
    mix = np.stack([v, v], 1) + st
    sf.write("work/mix_pre.wav", mix.astype(np.float32), SR)
    print("bed rms dB", rms_db(bed), "voice rms dB", rms_db(v))
