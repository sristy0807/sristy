"""কেউ কথা রাখেনি (Sunil Gangopadhyay, in copyright) — animated v4 reel, NO poem text on screen.
Scene: night বিল, moon, boat drifting, far festival lights; a lotus blooms on every recited line."""
import json
import math
import random
import sys

import numpy as np
from PIL import Image, ImageDraw

from motion_v5 import *  # noqa: F401,F403

AUDIO = "/home/claude/pe-v4/out/audio/keu-kotha-rakheni.wav"
S = json.load(open("/home/claude/pe-v5/keu_segs.json"))
DUR = 203.84
HY = 1030
grain = grains(1)[0]
stars = Stars(170, 380, HY - 60, seed=11, acid_frac=0.02, size=(0.8, 2.0))
chrome = Image.new("RGBA", (W, H), (0, 0, 0, 0))
_d = ImageDraw.Draw(chrome)
B.put(_d, "কেউ কথা রাখেনি", B.F("title", 112), W / 2, 150, WHITE, "c")
B.put(_d, "সুনীল গঙ্গোপাধ্যায়", B.F("body_b", 44), W / 2, 300, ACID, "c")
_bl = B.band_logo(96)
chrome.alpha_composite(_bl, ((W - _bl.width) // 2, H - 250))
outro = outro_layer("কেউ কথা রাখেনি", "সুনীল গঙ্গোপাধ্যায়")
ENV = np.nan_to_num(B._envelope(AUDIO, FPS, int(DUR * FPS) + 2))
OUT_T = S[-1][1] + 1.2
r = random.Random(7)

# far shore: low treeline silhouette
shore = []
for x in range(-10, W + 11, 10):
    h = 22 + 14 * math.sin(x * 0.013) + 10 * math.sin(x * 0.041 + 1) + 6 * math.sin(x * 0.11)
    if 120 < x < 260 or 640 < x < 700:
        h += 30 * math.sin(math.pi * ((x - 120) / 140 if x < 300 else (x - 640) / 60))
    shore.append((x, HY - max(6, h)))
lights = [(r.uniform(40, W - 40), r.uniform(0.0, 6.28), r.uniform(1.5, 3.5)) for _ in range(16)]
lights = [(x, ph, sp, HY - 8 - r.uniform(0, 14)) for x, ph, sp in lights]

# water rows (perspective)
rows = []
y = HY + 8
k = 0
while y < H + 20:
    depth = (y - HY) / (H - HY)
    dashes = [(r.uniform(-60, W + 60), r.uniform(12, 40) * (0.5 + depth * 1.6)) for _ in range(int(10 + 10 * (1 - depth)))]
    rows.append((y, depth, dashes, r.uniform(0.2, 0.6) * (1 if k % 2 else -1)))
    y += 7 + depth * 34
    k += 1


# lotus sprites (line art, bloom stages)
def lotus_sprite(stage, size, col=ACID):
    s = 4
    Wd, Hd = int(size * 1.6 * s), int(size * 1.25 * s)
    im = Image.new("RGBA", (Wd, Hd), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx, by = Wd / 2, Hd * 0.80
    # pad
    d.ellipse((cx - size * .75 * s, by - size * .10 * s, cx + size * .75 * s, by + size * .14 * s), outline=GREY + (255,), width=2 * s)
    b = ease(stage)
    spec = [(-58 * b - 6, .62), (58 * b + 6, .62), (-30 * b - 3, .84), (30 * b + 3, .84), (0, 1.0)]
    for ang, ln in spec:
        L = size * ln * s * (0.55 + 0.45 * b)
        pw = L * 0.30
        pts_l, pts_r = [], []
        for i in range(13):
            u = i / 12
            w = math.sin(math.pi * u) ** 0.9 * pw
            pts_l.append((-w, -u * L))
            pts_r.append((w, -u * L))
        poly = pts_l + pts_r[::-1]
        a = math.radians(ang)
        P = [(cx + px * math.cos(a) - py * math.sin(a), by + px * math.sin(a) + py * math.cos(a)) for px, py in poly]
        d.polygon(P, fill=BLACK + (255,), outline=col + (255,), width=int(2.4 * s))
        d.line([(cx, by), ((P[6][0] + P[19][0]) / 2, (P[6][1] + P[19][1]) / 2)], fill=col + (90,), width=s)
    return im.resize((Wd // s, Hd // s), Image.LANCZOS)


SPR = {}


OLD = (112, 134, 30)


def sprite(stage, size, old=0.0):
    key = (round(stage * 12), int(size // 6) * 6, round(old * 4))
    if key not in SPR:
        c = tuple(int(ACID[j] + (OLD[j] - ACID[j]) * key[2] / 4) for j in range(3))
        SPR[key] = lotus_sprite(key[0] / 12, max(18, key[1]), c)
    return SPR[key]


# one lotus per recited line, placed with spacing
lot = []
for a, b in S:
    for _ in range(80):
        y = r.uniform(HY + 130, H - 300)
        depth = (y - HY) / (H - HY)
        x = r.uniform(70, W - 70)
        if all((x - L[1]) ** 2 + ((y - L[2]) * 2.2) ** 2 > (70 * (0.4 + depth)) ** 2 for L in lot):
            break
    lot.append((a, x, y, 30 + 95 * depth, r.uniform(0, 6.28)))
lot.sort(key=lambda L: L[2])


def boat(d, x, y, sc, alpha, reflect=False):
    sgn = -1 if reflect else 1
    col = (WHITE if not reflect else GREY) + (int(255 * alpha),)
    hull = [(x - 90 * sc + i * 9 * sc, y + sgn * (14 * sc * math.sin(math.pi * i / 20) - 4 * sc)) for i in range(21)]
    d.line(hull, fill=col, width=3)
    d.line((x - 90 * sc, y - sgn * 4 * sc, x - 100 * sc, y - sgn * 14 * sc), fill=col, width=3)
    d.line((x + 90 * sc, y - sgn * 4 * sc, x + 102 * sc, y - sgn * 16 * sc), fill=col, width=3)
    # boatman with pole
    fx = x + 30 * sc
    d.line((fx, y - sgn * 2 * sc, fx, y - sgn * 46 * sc), fill=col, width=3)
    d.ellipse((fx - 6 * sc, y - sgn * 58 * sc - 6 * sc, fx + 6 * sc, y - sgn * 58 * sc + 6 * sc), outline=col, width=2)
    d.line((fx - 40 * sc, y + sgn * 30 * sc, fx + 22 * sc, y - sgn * 74 * sc), fill=col, width=2)


def frame(t):
    i = int(t * FPS)
    env = float(ENV[min(i, len(ENV) - 1)])
    im = grain.copy()
    d = ImageDraw.Draw(im, "RGBA")
    stars.draw(d, t, bright=0.7, drift=2, env=env * 0.3)
    # crescent moon
    mx, my, mr = 790, 640, 66
    d.ellipse((mx - mr, my - mr, mx + mr, my + mr), fill=WHITE + (255,))
    d.ellipse((mx - mr + 28, my - mr - 12, mx + mr + 28, my + mr - 12), fill=BLACK + (255,))
    # far shore + festival lights
    d.polygon(shore + [(W + 10, HY), (-10, HY)], fill=(26, 26, 26, 255))
    for x, ph, sp, ly in lights:
        a = 0.45 + 0.55 * (0.5 + 0.5 * math.sin(t * sp + ph)) ** 2
        d.ellipse((x - 2.2, ly - 2.2, x + 2.2, ly + 2.2), fill=ACID + (int(255 * a),))
        d.line((x, HY + 6, x, HY + 6 + 26 * a), fill=ACID + (int(70 * a),), width=2)
    d.line((0, HY, W, HY), fill=SILVER + (90,), width=1)
    # water dashes; moonlight column brighter
    for y, depth, dashes, sp in rows:
        for x0, ln in dashes:
            x = (x0 + t * sp * 30 * (0.4 + depth)) % (W + 120) - 60
            wob = 2 * math.sin(t * 1.3 + x0)
            near = math.exp(-((x - mx) / (60 + 160 * depth)) ** 2)
            col = WHITE if near > 0.45 else (SILVER if near > 0.15 else GREY)
            a = (0.25 + 0.55 * depth) * (0.6 + 0.4 * near) + 0.25 * env * near
            d.line((x, y + wob, x + ln, y + wob), fill=col + (int(255 * min(1, a)),), width=1 if depth < 0.35 else 2)
    # boat drifting across the বিল
    bx = -160 + (W + 320) * (t / DUR)
    by = HY + 34 + 3 * math.sin(t * 0.9)
    boat(d, bx, by + 36, 0.9, 0.55, reflect=True)
    boat(d, bx, by, 0.9, 1.0)
    # lotuses: each recited line leaves one on the water
    for a, x, y, size, ph in lot:
        if t < a - 0.1:
            continue
        st = min(1.0, (t - a) / 1.6)
        bob = 3 * math.sin(t * 0.8 + ph) * (0.4 + (y - HY) / (H - HY))
        # bloom ripple (a single widening ellipse, fades)
        if t - a < 2.4:
            rr = (t - a) / 2.4
            rw, rh = size * (0.4 + 1.6 * rr), size * (0.08 + 0.3 * rr)
            d.ellipse((x - rw, y - rh, x + rw, y + rh), outline=SILVER + (int(150 * (1 - rr)),), width=2)
        spr = sprite(st, size, ramp(t, a + 6, a + 14))
        mask = spr.getchannel("A")
        im.paste(spr.convert("RGB"), (int(x - spr.width / 2), int(y + bob - spr.height * 0.80)), mask)
    fade_c = 1 - ramp(t, OUT_T - .2, OUT_T + .6)
    im = im.convert("RGBA")
    if fade_c > 0:
        im.alpha_composite(fade_rgba(chrome, fade_c))
    oa = ramp(t, OUT_T + .4, OUT_T + 1.4)
    if oa > 0:
        dark = Image.new("RGBA", (W, H), BLACK + (int(170 * oa),))
        im.alpha_composite(dark)
        im.alpha_composite(fade_rgba(outro, oa))
    return im.convert("RGB")


if __name__ == "__main__":
    if sys.argv[1] == "frames":
        for t in map(float, sys.argv[2:]):
            frame(t).save(f"/home/claude/pe-v5/qa/keu_{t:06.1f}.jpg", quality=88)
    else:
        n = int(DUR * FPS)
        a, b = int(sys.argv[2]), int(sys.argv[3])
        encode(frame, n, AUDIO, f"/home/claude/pe-v5/parts/keu_{a:05d}.mp4", a, min(b, n))
