"""বনলতা সেন — compose pencil-sketch shots + kinetic poem text; render 16:9 full and 9:16 reel."""
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

import sketch as K
from sketch import B, ease, ramp
import scenes as SC

sys.path.insert(0, "/home/claude/sristy/brand/v4/tools/motion")
from motion_v5 import Words, paste_word, strip  # noqa: E402

FPS = 25
DUR = 138.65
WHITE, SILVER, ACID, BLACK = B.WHITE, B.SILVER, B.ACID, B.BLACK
TITLE, POET = "বনলতা সেন", "জীবনানন্দ দাশ"

STANZAS = [
    [("হাজার বছর ধরে আমি পথ হাঁটিতেছি পৃথিবীর পথে,", [(1.7, 5.6, 8)]),
     ("সিংহল সমুদ্র থেকে নিশীথের অন্ধকারে মালয় সাগরে", [(7.35, 9.3, 3), (10.4, 12.57, 4)]),
     ("অনেক ঘুরেছি আমি; বিম্বিসার অশোকের ধূসর জগতে", [(12.57, 13.9, 3), (15.55, 17.95, 4)]),
     ("সেখানে ছিলাম আমি; আরো দূর অন্ধকারে বিদর্ভ নগরে;", [(19.25, 20.7, 3), (22.3, 24.85, 5)]),
     ("আমি ক্লান্ত প্রাণ এক, চারিদিকে জীবনের সমুদ্র সফেন,", [(26.75, 28.25, 4), (30.2, 32.7, 4)]),
     ("আমারে দু-দণ্ড শান্তি দিয়েছিল নাটোরের বনলতা সেন।", [(34.5, 36.8, 4), (38.9, 40.55, 3)])],
    [("চুল তার কবেকার অন্ধকার বিদিশার নিশা,", [(44.0, 47.8, 6)]),
     ("মুখ তার শ্রাবস্তীর কারুকার্য; অতিদূর সমুদ্রের ’পর", [(50.25, 52.7, 4), (54.95, 57.55, 3)]),
     ("হাল ভেঙে যে-নাবিক হারায়েছে দিশা", [(58.1, 59.7, 3), (60.25, 61.55, 2)]),
     ("সবুজ ঘাসের দেশ যখন সে চোখে দেখে দারুচিনি-দ্বীপের ভিতর,", [(62.55, 64.35, 3), (64.85, 67.9, 6)]),
     ("তেমনি দেখেছি তারে অন্ধকারে; বলেছে সে, ‘এতদিন কোথায় ছিলেন?’", [(69.95, 71.35, 3), (73.2, 74.2, 1), (76.35, 77.55, 2), (80.0, 81.5, 3)]),
     ("পাখির নীড়ের মতো চোখ তুলে নাটোরের বনলতা সেন।", [(84.45, 87.2, 5), (89.0, 90.85, 3)])],
    [("সমস্ত দিনের শেষে শিশিরের শব্দের মতন", [(93.8, 95.8, 3), (96.7, 98.7, 3)]),
     ("সন্ধ্যা আসে; ডানার রৌদ্রের গন্ধ মুছে ফেলে চিল;", [(98.7, 99.95, 2), (101.5, 104.45, 6)]),
     ("পৃথিবীর সব রঙ নিভে গেলে পাণ্ডুলিপি করে আয়োজন", [(106.1, 108.45, 5), (109.4, 111.25, 3)]),
     ("তখন গল্পের তরে জোনাকির রঙে ঝিলমিল;", [(112.6, 116.85, 6)]),
     ("সব পাখি ঘরে আসে — সব নদী — ফুরায় এ-জীবনের সব লেনদেন;", [(118.65, 120.55, 8), (121.75, 125.65, 4)]),
     ("থাকে শুধু অন্ধকার, মুখোমুখি বসিবার বনলতা সেন।", [(127.75, 129.55, 3), (131.5, 133.05, 2), (135.0, 136.1, 2)])],
]
STANZA_END = [(41.6, 42.5), (91.7, 92.6), (137.3, 138.4)]   # text fade-out windows
KW = {"বনলতা", "সেন", "শান্তি", "নীড়ের", "সবুজ", "জোনাকির"}


# ------------------------------------------------------------------ shots
def build():
    s1, s2a, s2b, s2c = SC.build_s1(), SC.build_s2a(), SC.build_s2b(), SC.build_s2c()
    s3d, s3m, s3e = SC.build_s3d(), SC.build_s3m(), SC.build_s3e()
    s1.vscale = 1150 / 1400
    # (start, end, shot) — neighbours crossfade over their overlap
    base = [(0, 42.4, s1), (41.6, 54.9, s2a), (54.1, 70.1, s2b), (69.3, 84.2, s2a), (83.4, 92.7, s2c), (91.9, 130.3, s3d), (129.5, 140.5, s3e)]
    overlays = [(91.9, 130.3, s3m)]
    return base, overlays


def sketch_layers(base, overlays, t, ow, oh, view_w):
    act = [(a, b, s) for a, b, s in base if a <= t < b]
    gs, as_ = [], []
    ws = []
    for a, b, s in act:
        w = 1.0
        for a2, b2, s2 in act:
            if (a2, b2) == (a, b):
                continue
            if a2 > a:      # the other one is newer: I fade out across the overlap (a2..b)
                w = 1 - ease((t - a2) / (b - a2))
            else:           # I am newer: fade in across (a..b2)
                w = ease((t - a) / (b2 - a))
        vw = view_w * (getattr(s, "vscale", 1.0) if view_w != 1920 else 1.0)
        g, ac = K.render_layers(s, t, ow, oh, vw)
        gs.append(g * w)
        as_.append(ac * w)
        ws.append(w)
    g = gs[0] if len(gs) == 1 else gs[0] + gs[1]
    ac = as_[0] if len(as_) == 1 else as_[0] + as_[1]
    for a, b, s in overlays:
        if a <= t < b:
            w = min(1.0, ease((t - a) / 0.8))
            g2, a2 = K.render_layers(s, t, ow, oh, view_w)
            g = 1 - (1 - g) * (1 - g2 * w)
            ac = np.maximum(ac, a2 * w)
    return np.clip(g, 0, 1), np.clip(ac, 0, 1)


# ------------------------------------------------------------------ text
class Poem:
    def __init__(self, big, small, maxw):
        self.big = Words("title", big)
        self.small = Words("title", small)
        self.maxw = maxw
        self.lines = []  # (stanza, idx, text, parts)
        for si, st in enumerate(STANZAS):
            for li, (tx, parts) in enumerate(st):
                self.lines.append((si, li, tx, parts))

    def word_times(self, parts, n):
        times = []
        for a, b, k in parts:
            for i in range(k):
                times.append(a + (i / max(1, k)) * (b - a) * 0.85)
        while len(times) < n:
            times.append(times[-1] + 0.2)
        return times

    def rows(self, text, parts, words):
        return words.layout(text, self.maxw)

    def draw(self, im, t, cx, y_cur, prev_gap=26):
        cur = None
        for i, (si, li, tx, parts) in enumerate(self.lines):
            if t >= parts[0][0] - 0.15:
                cur = i
        if cur is None:
            return
        si, li, tx, parts = self.lines[cur]
        fa, fb = STANZA_END[si]
        fade = 1 - ramp(t, fa, fb)
        if fade <= 0.01:
            return
        ws = tx.split(" ")
        times = self.word_times(parts, len(ws))
        rows = self.rows(tx, parts, self.big)
        lh = self.big.f.size * 1.25
        y0 = y_cur - (len(rows) - 1) * lh / 2
        k = 0
        for r, row in enumerate(rows):
            x = cx - self.big.width(row) / 2
            for w in row:
                p = ease((t - times[k]) / 0.4)
                col = ACID if strip(w) in KW else WHITE
                paste_word(im, self.big, w, x, y0 + r * lh + (1 - p) * 18, col, p * fade)
                x += self.big.mask(w)[1] + self.big.space
                k += 1
        if li == 0:
            return
        psi, pli, ptx, pparts = self.lines[cur - 1]
        move = ease((t - (parts[0][0] - 0.15)) / 0.5)
        prow = self.small.layout(ptx, self.maxw + 200)
        hblock = len(prow) * self.small.lh * 1.3
        yy = y0 - prev_gap - hblock + (1 - move) * 40
        for r, row in enumerate(prow):
            x = cx - self.small.width(row) / 2
            for w in row:
                paste_word(im, self.small, w, x, yy + r * self.small.lh * 1.3, SILVER, 0.62 * fade * (0.4 + 0.6 * move))
                x += self.small.mask(w)[1] + self.small.space


def chrome_169():
    im = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    B.put(d, TITLE, B.F("title", 52), 72, 56, WHITE)
    B.put(d, POET, B.F("body_b", 28), 74, 128, ACID)
    bl = B.band_logo(52)
    im.alpha_composite(bl, (1920 - 72 - bl.width, 60))
    return im


def intro_169():
    im = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    B.put(d, TITLE, B.F("title", 170), 960, 380, WHITE, "c")
    B.put(d, POET, B.F("body_b", 54), 960, 600, ACID, "c")
    B.put(d, B.CREDIT, B.F("body", 40), 960, 680, SILVER, "c")
    return im


def bottom_shade(ow, oh, y0, y1, amax):
    a = np.zeros((oh, ow), np.float32)
    ys = np.arange(oh)
    ramp_ = np.clip((ys - y0) / (y1 - y0), 0, 1) ** 1.4 * amax
    a[:] = ramp_[:, None]
    return a


class Frame169:
    def __init__(self):
        self.base, self.over = build()
        self.poem = Poem(64, 40, 1640)
        self.chrome = chrome_169()
        self.intro = intro_169()
        self.shade = bottom_shade(1920, 1080, 700, 1080, 0.82)[..., None]

    def __call__(self, t):
        g, a = sketch_layers(self.base, self.over, t, 1920, 1080, 1920)
        rgb = K.to_rgb(g, a, 1920, 1080)
        rgb = rgb * (1 - self.shade) + np.array(BLACK, np.float32) * self.shade
        im = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).convert("RGBA")
        ia = 1 - ramp(t, 1.3, 2.0)
        if ia > 0.01:
            im.alpha_composite(K_fade(self.intro, ia))
        ca = ramp(t, 1.7, 2.5)
        if ca > 0.01:
            im.alpha_composite(K_fade(self.chrome, ca))
        txt = Image.new("RGBA", im.size, (0, 0, 0, 0))
        self.poem.draw(txt, t, 960, 968)
        im.alpha_composite(txt)
        return im.convert("RGB")


REEL_OFF = 42.0          # reel t = master t - 42.0
REEL_DUR = 92.4 - 42.0   # visuals to master 92.4


class FrameReel:
    PANEL = (1080, 790, 452)   # w, h, top y

    def __init__(self, off=REEL_OFF, gate=43.2):
        self.off, self.gate = off, gate
        self.base, self.over = build()
        self.poem = Poem(68, 42, 960)
        im = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        B.put(d, TITLE, B.F("title", 78), 540, 262, WHITE, "c")
        B.put(d, POET, B.F("body_b", 38), 540, 362, ACID, "c")
        self.top = im
        bl = B.band_logo(58)
        self.band = (bl, ((1080 - bl.width) // 2, 1582))
        pw, ph, py = self.PANEL
        m = np.ones((ph, pw), np.float32)
        e = 90
        m[:e] *= np.linspace(0, 1, e)[:, None] ** 1.5
        m[-e:] *= np.linspace(1, 0, e)[:, None] ** 1.5
        self.mask = m[..., None]
        T, bg = K.tooth(1080, 1920)
        self.bg = bg

    def __call__(self, tr):
        t = tr + self.off
        pw, ph, py = self.PANEL
        g, a = sketch_layers(self.base, self.over, t, pw, ph, 1400)
        rgb = K.to_rgb(g, a, pw, ph)
        canvas = self.bg.copy()
        canvas[py:py + ph] = canvas[py:py + ph] * (1 - self.mask) + rgb * self.mask
        im = Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8)).convert("RGBA")
        im.alpha_composite(self.top)
        im.alpha_composite(self.band[0], self.band[1])
        txt = Image.new("RGBA", im.size, (0, 0, 0, 0))
        if t >= self.gate:
            self.poem.draw(txt, t, 540, 1400, prev_gap=30)
        im.alpha_composite(txt)
        return im.convert("RGB")


def K_fade(layer, a):
    if a >= 0.99:
        return layer
    l2 = layer.copy()
    l2.putalpha(layer.getchannel("A").point(lambda v: int(v * a)))
    return l2


# ------------------------------------------------------------------ encode
def encode(kind, i0, i1, out):
    fr = Frame169() if kind == "169" else FrameReel(1.5, 0) if kind == "reelfull" else FrameReel()
    W, H = (1920, 1080) if kind == "169" else (1080, 1920)
    tmp = out[:-4] + ".part.mp4"
    p = subprocess.Popen(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", tmp],
                         stdin=subprocess.PIPE)
    for i in range(i0, i1):
        p.stdin.write(fr(i / FPS).tobytes())
        if i % 250 == 0:
            print(kind, i, flush=True)
    p.stdin.close()
    if p.wait() == 0:
        os.replace(tmp, out)


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "stills":
        kind = sys.argv[2]
        fr = Frame169() if kind == "169" else FrameReel(1.5, 0) if kind == "reelfull" else FrameReel()
        for ts in sys.argv[3:]:
            fr(float(ts)).save(f"stills2/{kind}_{float(ts):07.2f}.jpg", quality=90)
    elif cmd == "chunk":
        encode(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5])
