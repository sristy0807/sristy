"""Pencil-sketch engine for Poetic Echo (v4 Mono Acid palette).

White-pencil line art on black paper that draws itself stroke by stroke.
World-space strokes are baked into a pencil layer once finished; strokes in progress
are drawn per frame with a small pencil tip. Acid is a separate accent layer.
"""
import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

sys.path.insert(0, "/home/claude/sristy/brand/v4/tools")
os.environ["PE_FONTS"] = "/home/claude/sristy/brand/v4/fonts"
os.environ["PE_AUDIO"] = "/home/claude/sristy/brand/audio"
import brand_v4 as B  # noqa: E402

BLACK = np.array(B.BLACK, np.float32)
WHITE = np.array(B.WHITE, np.float32)
ACID = np.array(B.ACID, np.float32)


def ease(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def ramp(t, a, b):
    return ease((t - a) / (b - a)) if b > a else float(t >= a)


def keyed(keys, t):
    """keys: [(t, value), ...] eased interpolation."""
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t <= t1:
            return v0 + (v1 - v0) * ease((t - t0) / (t1 - t0))
    return keys[-1][1]


# ------------------------------------------------------------------ geometry
def cr(pts, n=10):
    """Catmull-Rom spline through control points."""
    P = np.array(pts, float)
    if len(P) == 2:
        return resample(P, 6)
    P = np.vstack([P[0], P, P[-1]])
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n):
            t = k / n
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(P[-2])
    return np.array(out)


def resample(P, step=5.0):
    P = np.asarray(P, float)
    seg = np.hypot(*np.diff(P, axis=0).T)
    L = np.concatenate([[0], np.cumsum(seg)])
    if L[-1] < 1e-6:
        return P[:1].repeat(2, 0)
    n = max(2, int(L[-1] / step) + 1)
    s = np.linspace(0, L[-1], n)
    return np.stack([np.interp(s, L, P[:, 0]), np.interp(s, L, P[:, 1])], 1)


def length(P):
    return float(np.sum(np.hypot(*np.diff(np.asarray(P), axis=0).T)))


def wob(P, amp=1.5, seed=0, wl=60.0):
    """Hand wobble: smooth displacement along the normal."""
    P = resample(P, 4)
    r = random.Random(seed)
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))])
    d = np.zeros(len(P))
    for k in range(3):
        f = r.uniform(0.6, 1.6) / wl * (k + 1)
        d += amp / (k + 1) * np.sin(2 * math.pi * f * s + r.uniform(0, 6.28))
    T = np.gradient(P, axis=0)
    N = np.stack([-T[:, 1], T[:, 0]], 1)
    N /= np.maximum(np.hypot(N[:, 0], N[:, 1])[:, None], 1e-6)
    return P + N * d[:, None]


def line(a, b):
    return resample([a, b], 4)


def arc(cx, cy, rx, ry, a0, a1, n=None):
    n = n or max(8, int(abs(a1 - a0) * max(rx, ry) / 4))
    a = np.linspace(a0, a1, n)
    return np.stack([cx + rx * np.cos(a), cy + ry * np.sin(a)], 1)


def circle(cx, cy, r, a0=0.0):
    return arc(cx, cy, r, r, a0, a0 + 2 * math.pi)


def hatch(poly, ang=0.8, gap=9, jitter=2.0, seed=0, shorten=0.0):
    """Parallel hatch segments clipped to a polygon."""
    r = random.Random(seed)
    P = np.array(poly, float)
    c, s = math.cos(ang), math.sin(ang)
    R = np.array([[c, s], [-s, c]])
    Q = P @ R.T
    y0, y1 = Q[:, 1].min(), Q[:, 1].max()
    segs = []
    y = y0 + gap / 2
    while y < y1:
        xs = []
        for i in range(len(Q)):
            (xa, ya), (xb, yb) = Q[i], Q[(i + 1) % len(Q)]
            if (ya <= y < yb) or (yb <= y < ya):
                xs.append(xa + (y - ya) * (xb - xa) / (yb - ya))
        xs.sort()
        for k in range(0, len(xs) - 1, 2):
            a, b = xs[k], xs[k + 1]
            cut = (b - a) * shorten * r.random()
            a, b = a + cut * r.random(), b - cut * r.random()
            if b - a < 3:
                continue
            yy = y + r.uniform(-jitter, jitter)
            pa = np.array([a, yy]) @ R
            pb = np.array([b, yy + r.uniform(-jitter, jitter)]) @ R
            segs.append(line(pa, pb))
        y += gap * r.uniform(0.8, 1.2)
    return segs


# ------------------------------------------------------------------ strokes
class Stroke:
    __slots__ = ("P", "t0", "t1", "w", "v", "acid", "seed", "bbox")

    def __init__(self, P, t0, t1, w=2.0, v=0.85, acid=False, seed=0):
        self.P = resample(P, 3)
        self.t0, self.t1, self.w, self.v, self.acid, self.seed = t0, max(t1, t0 + 0.04), w, v, acid, seed
        mn, mx = self.P.min(0), self.P.max(0)
        self.bbox = (mn[0] - w - 4, mn[1] - w - 4, mx[0] + w + 4, mx[1] + w + 4)


def pencil(d, P, w, val, seed, tip=False):
    """Draw one pencil stroke (already in pixel coords) onto an L image via ImageDraw."""
    if len(P) < 2:
        return
    r = random.Random(seed)
    pts = [(float(x), float(y)) for x, y in P]
    j = 0.9
    ghost = [(x + r.uniform(-j, j), y + r.uniform(-j, j)) for x, y in pts[::3]] + [pts[-1]]
    if len(ghost) > 1:
        d.line(ghost, fill=int(val * 0.42), width=max(1, round(w * 0.7)))
    d.line(pts, fill=int(val), width=max(1, round(w)), joint="curve" if w >= 2.5 else None)
    if tip:
        x, y = pts[-1]
        rr = max(1.2, w * 0.9)
        d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=255)


class Shot:
    """A drawing world with strokes, camera keys and per-frame dynamic layers."""

    def __init__(self, ww=1920, wh=1080, bs=1.0, name=""):
        self.ww, self.wh, self.bs, self.name = ww, wh, bs, name
        self.strokes = []
        self.cam = [(0.0, ww / 2, wh / 2, 1.0)]
        self.dyn = []       # fn(t, ctx)
        self.dim = [(0.0, 1.0)]
        self.dim_acid = [(0.0, 1.0)]
        self._reset()

    def _reset(self):
        self.G = Image.new("L", (int(self.ww * self.bs), int(self.wh * self.bs)), 0)
        self.A = Image.new("L", self.G.size, 0)
        self.baked = 0
        self._sorted = None
        self.t_baked = -1e9

    def add(self, P, t0, t1, w=2.0, v=0.85, acid=False, wobble=1.2):
        seed = len(self.strokes) * 7 + 3
        if wobble:
            P = wob(P, wobble, seed, wl=max(40, length(P) / 3))
        self.strokes.append(Stroke(P, t0, t1, w, v, acid, seed))

    def seq(self, items, t0, t1, overlap=0.25):
        """items: list of (P, kw) drawn one after another between t0 and t1."""
        if not items:
            return
        ls = [max(length(P), 8) ** 0.75 for P, _ in items]
        tot = sum(ls)
        span = t1 - t0
        t = t0
        for (P, kw), l in zip(items, ls):
            d = span * l / tot
            self.add(P, t, t + d * (1 + overlap), **kw)
            t += d

    def camera(self, t):
        ks = self.cam
        if t <= ks[0][0]:
            return ks[0][1:]
        for a, b in zip(ks, ks[1:]):
            if t <= b[0]:
                u = ease((t - a[0]) / (b[0] - a[0]))
                return tuple(a[i] + (b[i] - a[i]) * u for i in (1, 2, 3))
        return ks[-1][1:]

    def bake_until(self, t):
        if t < self.t_baked:
            self._reset()
        if self._sorted is None:
            self._sorted = sorted(self.strokes, key=lambda s: s.t1)
        todo = []
        while self.baked < len(self._sorted) and self._sorted[self.baked].t1 <= t:
            todo.append(self._sorted[self.baked])
            self.baked += 1
        self.t_baked = t
        if not todo:
            return
        bs = self.bs
        for layer, group in ((self.G, [s for s in todo if not s.acid]), (self.A, [s for s in todo if s.acid])):
            if not group:
                continue
            x0 = max(0, int(min(s.bbox[0] for s in group) * bs))
            y0 = max(0, int(min(s.bbox[1] for s in group) * bs))
            x1 = min(layer.width, int(max(s.bbox[2] for s in group) * bs) + 2)
            y1 = min(layer.height, int(max(s.bbox[3] for s in group) * bs) + 2)
            if x1 <= x0 or y1 <= y0:
                continue
            tmp = Image.new("L", (x1 - x0, y1 - y0), 0)
            if len(group) <= 6:
                for s in group:
                    sx0, sy0 = int(s.bbox[0] * bs) - x0, int(s.bbox[1] * bs) - y0
                    sx1, sy1 = int(s.bbox[2] * bs) - x0 + 2, int(s.bbox[3] * bs) - y0 + 2
                    sx0, sy0 = max(0, sx0), max(0, sy0)
                    sx1, sy1 = min(tmp.width, sx1), min(tmp.height, sy1)
                    if sx1 <= sx0 or sy1 <= sy0:
                        continue
                    t2 = Image.new("L", (sx1 - sx0, sy1 - sy0), 0)
                    pencil(ImageDraw.Draw(t2), s.P * bs - [x0 + sx0, y0 + sy0], s.w * bs, 255 * s.v, s.seed)
                    b2 = (sx0, sy0, sx1, sy1)
                    tmp.paste(ImageChops.screen(tmp.crop(b2), t2), b2)
            else:
                dd = ImageDraw.Draw(tmp)
                for s in sorted(group, key=lambda s: s.v):
                    pencil(dd, s.P * bs - [x0, y0], s.w * bs, 255 * s.v, s.seed)
            box = (x0, y0, x1, y1)
            layer.paste(ImageChops.screen(layer.crop(box), tmp), box)


class Ctx:
    def __init__(self, gd, ad, S, x0, y0, ow, oh, t):
        self.gd, self.ad, self.S, self.x0, self.y0, self.ow, self.oh, self.t = gd, ad, S, x0, y0, ow, oh, t

    def tx(self, P):
        P = np.asarray(P, float)
        return (P - [self.x0, self.y0]) * self.S

    def draw(self, P, w=2.0, v=0.85, acid=False, seed=1, tip=False):
        pencil(self.ad if acid else self.gd, self.tx(P), w * self.S, 255 * v, seed, tip)

    def dot(self, x, y, r, v=1.0, acid=False):
        (sx, sy), = self.tx([(x, y)])
        rr = r * self.S
        (self.ad if acid else self.gd).ellipse((sx - rr, sy - rr, sx + rr, sy + rr), fill=int(255 * v))


_TOOTH = {}


def tooth(ow, oh):
    if (ow, oh) not in _TOOTH:
        rng = np.random.default_rng(11)
        n = rng.random((oh, ow)).astype(np.float32)
        img = Image.fromarray((n * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7))
        n = np.asarray(img, np.float32) / 255
        n = (n - n.mean()) / (n.std() + 1e-6)
        t = np.clip(0.80 + 0.22 * n, 0.45, 1.0)
        bgn = rng.normal(0, 4.5, (oh, ow)).astype(np.float32)
        bg = np.clip(BLACK[None, None] + bgn[..., None], 0, 255)
        _TOOTH[(ow, oh)] = (t, bg)
    return _TOOTH[(ow, oh)]


def to_rgb(gv, av, ow, oh):
    T, bg = tooth(ow, oh)
    rgb = bg + gv[..., None] * (WHITE - bg)
    return rgb * (1 - av[..., None]) + ACID * av[..., None]


def render_shot(shot, t, ow, oh, view_w):
    gv, av = render_layers(shot, t, ow, oh, view_w)
    return to_rgb(gv, av, ow, oh)


def render_layers(shot, t, ow, oh, view_w):
    """Return (graphite, acid) intensity arrays (oh, ow) of the shot at time t."""
    shot.bake_until(t)
    cx, cy, z = shot.camera(t)
    S = ow / view_w * z
    vw, vh = ow / S, oh / S
    x0 = min(max(cx - vw / 2, 0), shot.ww - vw)
    y0 = min(max(cy - vh / 2, 0), shot.wh - vh)
    bs = shot.bs
    box = (x0 * bs, y0 * bs, (x0 + vw) * bs, (y0 + vh) * bs)
    g = shot.G.resize((ow, oh), Image.BILINEAR, box=box)
    a = shot.A.resize((ow, oh), Image.BILINEAR, box=box)
    gd, ad = ImageDraw.Draw(g), ImageDraw.Draw(a)
    ctx = Ctx(gd, ad, S, x0, y0, ow, oh, t)
    for s in shot.strokes:
        if s.t0 <= t < s.t1:
            p = (t - s.t0) / (s.t1 - s.t0)
            k = max(2, int(len(s.P) * p))
            ctx.draw(s.P[:k], s.w, s.v, s.acid, s.seed, tip=True)
    for fn in shot.dyn:
        fn(t, ctx)
    T, bg = tooth(ow, oh)
    gv = np.asarray(g, np.float32) / 255 * T * keyed(shot.dim, t)
    av = np.asarray(a, np.float32) / 255 * np.sqrt(T) * keyed(shot.dim_acid, t)
    return gv, av
