"""আকাশলীনা (Jibanananda Das, public domain) — animated v4 reel with kinetic lines."""
import json
import sys

import numpy as np

from PIL import Image, ImageDraw

from motion_v5 import *  # noqa: F401,F403
import motion_v5 as M

AUDIO = "/home/claude/pe-v4/out/audio/akashlina.wav"
S = json.load(open("/home/claude/pe-v5/ak_segs.json"))
DUR = 81.92


def sg(i, n):
    return (S[i][0], S[i][1], n)


LINES = [
    ("সুরঞ্জনা, ওইখানে যেয়োনাকো তুমি,", [sg(0, 1), sg(1, 3)]),
    ("বোলোনাকো কথা ওই যুবকের সাথে;", [sg(2, 5)]),
    ("ফিরে এসো সুরঞ্জনা:", [sg(3, 3)]),
    ("নক্ষত্রের রুপালি আগুন ভরা রাতে;", [sg(4, 5)]),
    ("ফিরে এসো এই মাঠে, ঢেউয়ে;", [sg(5, 5)]),
    ("ফিরে এসো হৃদয়ে আমার;", [sg(6, 4)]),
    ("দূর থেকে দূরে— আরো দূরে", [sg(7, 3), sg(8, 2)]),
    ("যুবকের সাথে তুমি যেয়োনাকো আর।", [sg(9, 5)]),
    ("কী কথা তাহার সাথে? তার সাথে!", [sg(10, 4), sg(11, 2)]),
    ("আকাশের আড়ালে আকাশে", [sg(12, 3)]),
    ("মৃত্তিকার মতো তুমি আজ:", [sg(13, 4)]),
    ("তার প্রেম ঘাস হ’য়ে আসে।", [sg(14, 5)]),
    ("সুরঞ্জনা,", [sg(15, 1)]),
    ("তোমার হৃদয় আজ ঘাস:", [sg(16, 4)]),
    ("বাতাসের ওপারে বাতাস—", [sg(17, 3)]),
    ("আকাশের ওপারে আকাশ।", [sg(18, 3)]),
]
KW = ["সুরঞ্জনা", "নক্ষত্রের", "আগুন", "ঢেউয়ে", "হৃদয়ে", "দূরে", "আকাশে", "আকাশের", "ঘাস", "বাতাস", "বাতাসের", "আকাশ", "হৃদয়"]

T = lambda i: S[i][0]  # noqa: E731
HY = 1430  # horizon

grain = grains(3)
stars_far = Stars(260, -300, HY - 40, seed=4, acid_frac=0.03, size=(0.8, 2.2))
stars_near = Stars(70, -500, HY - 120, seed=9, acid_frac=0.08, size=(1.6, 3.2))
grass = Grass(170, HY + 40, seed=5)
poem = KineticPoem(LINES, KW, y_cur=800)
chrome = chrome_layer("আকাশলীনা", "জীবনানন্দ দাশ")
outro = outro_layer("আকাশলীনা", "জীবনানন্দ দাশ")
ENV = np.nan_to_num(B._envelope(AUDIO, FPS, int(DUR * FPS) + 2))

# Suranjana: one acid star that goes away, comes back, and finally merges into the sky
KEYS = [(0.0, 540, 1300, 0), (T(0) + .4, 540, 1290, 7), (S[2][1] + .6, 930, 1395, 2.5), (T(3) + 1.4, 560, 1250, 7.5),
        (T(5), 540, 1240, 7), (T(7) - .2, 540, 1250, 7), (S[9][1], 545, 1408, 1.6), (T(10) + 1.5, 540, 1270, 6.5),
        (T(16), 540, 1260, 7), (T(18) - .3, 540, 1260, 7.5), (T(18) + 4.5, 560, 330, 2.2), (DUR, 560, 300, 2.2)]


def star_at(t):
    for (t0, x0, y0, r0), (t1, x1, y1, r1) in zip(KEYS, KEYS[1:]):
        if t0 <= t <= t1:
            u = ease((t - t0) / (t1 - t0))
            return x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, r0 + (r1 - r0) * u
    return KEYS[-1][1:]
OUT_T = S[18][1] + 1.6  # outro starts


def frame(t):
    i = int(t * FPS)
    env = float(ENV[min(i, len(ENV) - 1)])
    im = grain[0].copy()
    d = ImageDraw.Draw(im, "RGBA")
    # scene parameters keyed to the lines being recited
    flare = 0.9 * ramp(t, T(4) - .3, T(4) + 1.2) * (1 - 0.6 * ramp(t, T(4) + 3, T(5) + 1))
    field = ramp(t, T(5) - .4, T(5) + 2.2)
    dist = bump(t, T(7) - .3, S[9][1] + .8, 1.4)
    tilt = 140 * ramp(t, T(12) - .5, T(12) + 3) + 260 * ramp(t, T(18) - .5, T(18) + 4)
    layer2 = ramp(t, T(12) - .5, T(12) + 2.5)
    grow = field * (1 + 0.55 * ramp(t, T(14), T(14) + 2.5))
    acid = ramp(t, T(14), T(14) + 2) + bump(t, T(16), S[16][1] + 1, 1)
    wind = 0.25 + 0.75 * bump(t, T(17) - .2, S[17][1] + 1.5, 1.2)
    sink = 260 * ramp(t, T(18) + .5, T(18) + 5)
    heart = bump(t, T(6) - .2, S[6][1] + .6, .6)

    # sky
    stars_far.draw(d, t, bright=0.85, drift=3, dy=tilt * 0.6, flare=flare, env=env * 0.5)
    if layer2 > 0:
        stars_near.draw(d, t, bright=layer2, drift=7, dy=tilt * 1.2, flare=flare * 0.5, env=env)
    # horizon line (pulses with the voice on "হৃদয়ে")
    hy = HY + tilt * 0.9 + sink * 0.2
    ha = 0.35 + 0.25 * field
    hcol = ACID if heart > 0.05 else SILVER
    d.line((0, hy, W, hy), fill=hcol + (int(255 * (ha + heart * 0.5 * env)),), width=2 + int(3 * heart * env))
    # wind streaks: বাতাসের ওপারে বাতাস
    if wind > 0.3:
        for k in range(9):
            y = 560 + k * 95 + 30 * math.sin(k * 2.3)
            x = (t * (340 + 60 * k) + k * 211) % (W + 600) - 300
            ln = 160 + 40 * (k % 3)
            d.line((x, y, x + ln, y - 6), fill=WHITE + (int(150 * (wind - 0.3) / 0.7),), width=2)
    # Suranjana star + trail
    for k in range(14, -1, -1):
        sx, sy, sr = star_at(max(0, t - k * 0.07))
        sy += tilt * 0.9 * (1 - ramp(t, T(18), T(18) + 1))
        rr = sr * (1 - k / 18) * (1 + (0.35 * env if k == 0 else 0))
        if rr > 0.3:
            d.ellipse((sx - rr, sy - rr, sx + rr, sy + rr), fill=ACID + (int(255 * (1 - k / 15) ** 1.6),))
    # field: grass + waves + receding lines
    perspective(d, t, hy, dist * field)
    waves(d, t, hy + 18, rows=4, amp=5 + 6 * wind, alpha=field * 0.8 * (1 - ramp(t, T(18), T(18) + 4)))
    grass.draw(d, t, grow=grow, wind=wind, env=env, acid_boost=min(1, acid), sink=sink + tilt * 0.9)

    # text
    fade_text = 1 - ramp(t, OUT_T - .2, OUT_T + .6)
    poem.draw(im, t, fade_all=fade_text)
    im = im.convert("RGBA")
    if t < OUT_T + .6:
        im.alpha_composite(fade_rgba(chrome, fade_text))
    oa = ramp(t, OUT_T + .4, OUT_T + 1.4)
    if oa > 0:
        im.alpha_composite(fade_rgba(outro, oa))
    return im.convert("RGB")


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "frames":
        for t in map(float, sys.argv[2:]):
            frame(t).save(f"/home/claude/pe-v5/qa/ak_{t:05.1f}.jpg", quality=88)
    else:
        n = int(DUR * FPS)
        a, b = int(sys.argv[2]), int(sys.argv[3])
        encode(frame, n, AUDIO, f"/home/claude/pe-v5/parts/ak_{a:05d}.mp4", a, min(b, n))
