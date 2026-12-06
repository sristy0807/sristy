"""Poetic Echo v4 "Mono Acid" — animated reel renderer (v5 motion).

Generative, poem-relevant scenes in black / white / grey / acid, voice-reactive,
with kinetic poem lines (public-domain poems only). Frames are piped to ffmpeg.
"""
import json
import math
import os
import random
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, "/home/claude/pe-v4")
os.environ.setdefault("PE_FONTS", "/home/claude/pe-dirs/fonts")
os.environ.setdefault("PE_AUDIO", "/home/claude/sristy/brand/audio")
import brand_v4 as B  # noqa: E402

W, H, FPS = 1080, 1920, 25
BLACK, WHITE, GREY, SILVER, ACID = B.BLACK, B.WHITE, B.GREY, B.SILVER, B.ACID
DIM = (38, 38, 38)


def ease(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def ramp(t, a, b):
    return ease((t - a) / (b - a)) if b > a else float(t >= a)


def bump(t, a, b, fade=1.0):
    """0 before a, 1 inside [a,b], easing in/out over `fade` seconds."""
    return ramp(t, a - fade / 2, a + fade / 2) * (1 - ramp(t, b - fade / 2, b + fade / 2))


# ---------------------------------------------------------------- base layers
def grains(n=3):
    out = []
    for s in range(n):
        g = B.grain(W, H, 5, seed=s + 3).convert("RGB")
        out.append(g)
    return out


class Stars:
    def __init__(self, n, y0, y1, seed=1, acid_frac=0.04, size=(1, 3)):
        r = random.Random(seed)
        self.s = [(r.uniform(-60, W + 60), r.uniform(y0, y1), r.uniform(*size), r.uniform(0, 6.28), r.uniform(0.6, 2.2),
                   ACID if r.random() < acid_frac else WHITE, r.uniform(0.3, 1.0)) for _ in range(n)]

    def draw(self, d, t, bright=1.0, drift=4.0, dy=0.0, flare=0.0, env=0.0):
        for x, y, sz, ph, sp, col, depth in self.s:
            xx = (x + t * drift * depth) % (W + 120) - 60
            yy = y + dy * depth
            if yy < -10 or yy > H + 10:
                continue
            tw = 0.55 + 0.45 * math.sin(t * sp + ph)
            a = bright * depth * (0.35 + 0.65 * tw) * (1 + 0.6 * env)
            a = min(1.0, a + flare * depth * 0.6)
            r = sz * (1 + flare * 0.9 * depth)
            if a <= 0.02:
                continue
            d.ellipse((xx - r, yy - r, xx + r, yy + r), fill=col + (int(255 * a),))
            if flare > 0.25 and sz > 2.2:  # silver fire: tiny cross spark
                L = r * 4 * flare
                d.line((xx - L, yy, xx + L, yy), fill=col + (int(120 * a),), width=1)
                d.line((xx, yy - L, xx, yy + L), fill=col + (int(120 * a),), width=1)


class Grass:
    def __init__(self, n, base_y, seed=2):
        r = random.Random(seed)
        self.base_y = base_y
        self.b = []
        for i in range(n):
            x = (i + r.uniform(-0.4, 0.4)) * W / n
            depth = r.uniform(0.35, 1.0)
            col = ACID if r.random() < 0.09 else (WHITE if r.random() < 0.35 else SILVER if r.random() < 0.5 else GREY)
            self.b.append((x, r.uniform(90, 260) * depth, depth, r.uniform(0, 6.28), col, r.uniform(-0.25, 0.25)))
        self.b.sort(key=lambda b: b[2])

    def draw(self, d, t, grow=1.0, wind=0.3, env=0.0, acid_boost=0.0, sink=0.0):
        if grow <= 0.01:
            return
        for x, h, depth, ph, col, lean in self.b:
            hh = h * grow
            by = self.base_y + (1 - depth) * 120 + sink
            sway = (wind * (0.6 + 0.4 * math.sin(t * 0.7 + x * 0.004)) + 0.12 * math.sin(t * 1.9 + ph) + 0.10 * env) * depth
            pts = []
            for k in range(6):
                u = k / 5
                bend = (lean + sway * 1.4) * u * u
                pts.append((x + math.sin(bend) * hh * u, by - math.cos(bend) * hh * u))
            c = col
            if col is ACID and acid_boost < 1:
                c = tuple(int(GREY[j] + (ACID[j] - GREY[j]) * (0.35 + 0.65 * acid_boost)) for j in range(3))
            a = int(255 * (0.35 + 0.65 * depth) * min(1, grow))
            d.line(pts, fill=c + (a,), width=2 if depth < 0.7 else 3, joint="curve")


def waves(d, t, y0, rows=5, amp=6, alpha=1.0, col=SILVER):
    for k in range(rows):
        y = y0 + k * (10 + k * 7)
        pts = [(x, y + amp * (1 + k * 0.4) * math.sin(x * 0.012 / (1 + k * 0.2) + t * (0.9 - k * 0.1) + k)) for x in range(-20, W + 21, 20)]
        a = int(255 * alpha * (0.9 - k * 0.13))
        if a > 4:
            d.line(pts, fill=col + (a,), width=2)


def perspective(d, t, hy, alpha):
    """Field lines receding to the horizon: দূর থেকে দূরে."""
    if alpha <= 0.02:
        return
    vx = W / 2
    for k in range(-9, 10):
        x1 = vx + k * 260
        d.line((vx, hy, x1, H), fill=GREY + (int(110 * alpha),), width=1)
    for k in range(10):
        u = ((k + (t * 0.35) % 1) / 10)
        y = hy + (H - hy) * (u ** 2.2)
        d.line((0, y, W, y), fill=GREY + (int(140 * alpha * u),), width=1)


# ---------------------------------------------------------------- kinetic text
class Words:
    """Per-word masks so each word can animate on its own (Bangla shaping stays inside the word)."""

    def __init__(self, kind, size):
        self.f = B.F(kind, size)
        self.cache = {}
        probe = Image.new("L", (10, 10))
        self.dd = ImageDraw.Draw(probe)
        self.space = self.dd.textlength(" ", font=self.f) * 1.05
        b = self.dd.textbbox((0, 0), "আকাশ", font=self.f, language="bn")
        self.asc, self.lh = -b[1], b[3] - b[1]

    def mask(self, w):
        if w not in self.cache:
            b = self.dd.textbbox((0, 0), w, font=self.f, language="bn")
            pad = 20
            m = Image.new("L", (b[2] - b[0] + 2 * pad, max(b[3], self.lh) + 2 * pad + 10), 0)
            ImageDraw.Draw(m).text((pad - b[0], pad), w, font=self.f, fill=255, language="bn")
            self.cache[w] = (m, b[2] - b[0], pad, b[0])
        return self.cache[w]

    def layout(self, text, maxw):
        words = text.split(" ")
        lines, cur, cw = [], [], 0
        for w in words:
            ww = self.mask(w)[1]
            if cur and cw + self.space + ww > maxw:
                lines.append(cur)
                cur, cw = [w], ww
            else:
                cw = cw + (self.space if cur else 0) + ww
                cur.append(w)
        lines.append(cur)
        return lines

    def width(self, ws):
        return sum(self.mask(w)[1] for w in ws) + self.space * (len(ws) - 1)


def paste_word(im, words, w, x, y, col, alpha):
    if alpha <= 0.01:
        return
    m, ww, pad, bx = words.mask(w)
    if alpha < 0.99:
        m = m.point(lambda v, a=alpha: int(v * a))
    im.paste(col, (int(x - pad), int(y - pad)), m)


def strip(w):
    return w.strip(",;:!?।—’'\"")


class KineticPoem:
    """lines: [(text, [(seg_start, seg_end, n_words_in_part), ...]), ...]"""

    def __init__(self, lines, keywords, y_cur=820, maxw=990):
        self.big = Words("title", 88)
        self.small = Words("title", 60)
        self.lines = lines
        self.kw = set(keywords)
        self.y_cur = y_cur
        self.maxw = maxw
        self.starts = [ln[1][0][0] for ln in lines]

    def word_times(self, li):
        text, parts = self.lines[li]
        ws = text.split(" ")
        times, k = [], 0
        for (a, b, n) in parts:
            for i in range(n):
                times.append(a + (i / max(1, n)) * (b - a) * 0.85)
            k += n
        while len(times) < len(ws):
            times.append(times[-1] + 0.2)
        return ws, times

    def rows(self, li):
        text, parts = self.lines[li]
        ws = text.split(" ")
        if len(parts) == 1:
            return self.big.layout(text, self.maxw)
        out, k = [], 0
        for (_, _, n) in parts:
            out += self.big.layout(" ".join(ws[k:k + n]), self.maxw)
            k += n
        return out

    def draw(self, im, t, fade_all=1.0):
        cur = -1
        for i, s in enumerate(self.starts):
            if t >= s - 0.15:
                cur = i
        if cur < 0:
            return
        # current line
        ws, times = self.word_times(cur)
        tin = t - (self.starts[cur] - 0.15)
        rows = self.rows(cur)
        lh = self.big.f.size * 1.22
        y0 = self.y_cur - (len(rows) - 1) * lh / 2
        k = 0
        for r, row in enumerate(rows):
            x = W / 2 - self.big.width(row) / 2
            for w in row:
                p = ease((t - times[k]) / 0.38)
                col = ACID if strip(w) in self.kw else WHITE
                paste_word(im, self.big, w, x, y0 + r * lh + (1 - p) * 26, col, p * fade_all)
                x += self.big.mask(w)[1] + self.big.space
                k += 1
        # previous lines drift up and dim
        move = ease(tin / 0.5)
        top_of_cur = y0 - 30
        y = top_of_cur
        for back in (1, 2, 3):
            j = cur - back
            if j < 0:
                break
            rows_p = self.small.layout(self.lines[j][0], self.maxw)
            hblock = len(rows_p) * self.small.lh * 1.35
            target_y = y - hblock - 18
            # when the line just became "previous", slide from current position
            yy = target_y if back > 1 else target_y + (1 - move) * 60
            a = {1: 0.62, 2: 0.34, 3: 0.16}[back] * (move if back == 3 else 1) * fade_all
            for r, row in enumerate(rows_p):
                x = W / 2 - self.small.width(row) / 2
                for w in row:
                    col = SILVER
                    paste_word(im, self.small, w, x, yy + r * self.small.lh * 1.35, col, a)
                    x += self.small.mask(w)[1] + self.small.space
            y = target_y


# ---------------------------------------------------------------- chrome (title, band)
def chrome_layer(title, poet):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    B.put(d, title, B.F("title", 64), W / 2, 150, WHITE, "c")
    B.put(d, poet, B.F("body_b", 36), W / 2, 238, ACID, "c")
    bl = B.band_logo(96)
    im.alpha_composite(bl, ((W - bl.width) // 2, H - 250))
    return im


def outro_layer(title, poet):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    lines, f = B.fit_lines(d, title, "title", 900, 132)
    y = 760
    for ln in lines:
        B.put(d, ln, f, W / 2, y, WHITE, "c")
        y += f.size * 1.15
    B.put(d, poet, B.F("body_b", 50), W / 2, y + 30, ACID, "c")
    B.put(d, B.CREDIT, B.F("body", 44), W / 2, y + 110, SILVER, "c")
    return im


def fade_rgba(layer, a):
    if a >= 0.99:
        return layer
    l2 = layer.copy()
    l2.putalpha(layer.getchannel("A").point(lambda v: int(v * a)))
    return l2


# ---------------------------------------------------------------- encoder
def encode(frame_fn, n, audio, out, start=0, end=None):
    end = n if end is None else end
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-maxrate", "9M", "-bufsize", "18M", "-pix_fmt", "yuv420p", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(start, end):
        p.stdin.write(frame_fn(i / FPS).tobytes())
    p.stdin.close()
    p.wait()


def mux(video_parts, audio, out, dur):
    lst = out + ".txt"
    with open(lst, "w") as fh:
        for v in video_parts:
            fh.write(f"file '{v}'\n")
    body = out + ".body.mp4"
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-i", audio,
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-t", f"{dur:.3f}", body], check=True)
    endc = out + ".end.mp4"
    B.end_card(endc)
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", body, "-i", endc, "-filter_complex",
                    "[0:v][0:a][1:v][1:a]concat=n=2:v=1:a=1[v][a]", "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast",
                    "-crf", "21", "-maxrate", "7M", "-bufsize", "14M", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out], check=True)
    for f in (lst, body, endc):
        os.remove(f)
