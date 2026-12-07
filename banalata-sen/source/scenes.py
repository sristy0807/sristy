"""বনলতা সেন — pencil-sketch scenes (world coords; 16:9 frame = 1920x1080 world units)."""
import math
import random

import numpy as np

from sketch import Shot, arc, circle, cr, hatch, keyed, line, ramp, resample, wob, ease

G1 = dict(w=2.2, v=0.9)        # main line
G2 = dict(w=1.6, v=0.6)        # secondary
G3 = dict(w=1.3, v=0.32)       # shading
AC = dict(w=2.2, v=1.0, acid=True)


def stars(rng, n, x0, x1, y0, y1, seed):
    r = random.Random(seed)
    out = []
    for _ in range(n):
        x, y = r.uniform(x0, x1), r.uniform(y0, y1)
        s = r.uniform(1.5, 4.5)
        v = r.uniform(0.45, 1.0)
        if r.random() < 0.25:
            out.append((line((x - s, y), (x + s, y)), dict(w=1.4, v=v)))
            out.append((line((x, y - s), (x, y + s)), dict(w=1.4, v=v)))
        else:
            out.append((line((x, y), (x + 1.2, y + 0.6)), dict(w=2.4, v=v)))
    return out


# =================================================================== STANZA 1
# A wanderer walks a road through history; the camera travels with him.
S1_CAM = [(0, 700), (1.7, 700), (5.6, 900), (7.35, 1100), (12.6, 1900), (13.0, 2000), (18.0, 2850), (19.25, 3000), (24.85, 3700),
          (26.75, 3850), (32.7, 4450), (34.5, 4560), (38.0, 4760), (42.0, 4780)]
S1_Z, S1_CY = 1.6, 602


def road_y(x):
    return 765 + 9 * math.sin(x / 300) + 5 * math.sin(x / 97 + 1)


def s1_cam_t(x_cam):
    """first time the camera centre reaches x_cam."""
    ts = np.linspace(0, 42, 841)
    xs = np.array([keyed(S1_CAM, t) for t in ts])
    i = np.searchsorted(np.maximum.accumulate(xs), x_cam)
    return float(ts[min(i, len(ts) - 1)])


def walker_speed(t):
    if t < 1.7:
        return 0.0
    if t < 26.0:
        return 1.45
    if t < 34.0:
        return 0.95
    return max(0.0, 0.95 * (1 - (t - 34.0) / 2.2))


_PHI = np.cumsum([walker_speed(i / 50) / 50 for i in range(50 * 45)])


def walker(t, ctx, k=1.0):
    """Screen-space traveller (draw-in 1.7-4.4 s), walk cycle from the step phase."""
    if t < 1.7:
        return
    reveal = ramp(t, 1.7, 4.4)
    phi = 2 * math.pi * _PHI[min(len(_PHI) - 1, int(t * 50))]
    s = math.sin(phi)
    bob = -2.5 * abs(math.cos(phi))
    wx = keyed(S1_CAM, min(t, 36.2)) - (300 if ctx.ow == 1920 else 215)
    parts = [
        circle(4, -142, 11, -1.2),
        cr([(-9, -146), (-14, -120), (-18, -82), (-17, -42)]),
        cr([(12, -130), (16, -102), (18, -72), (14, -42)]),
        cr([(-17, -42), (-4, -38), (14, -42)]),
        circle(-24, -112, 12),
        cr([(-14, -122), (2, -118), (12, -110)]),
        line((18, -100), (28 + 6 * s, -40)),
        line((24, -152), (38 + 8 * s, 0)),
    ]
    hip = (0, -42)
    for sg in (1, -1):
        fx = -6 + 20 * s * sg
        kx = (hip[0] + fx) / 2 + 6
        parts.append(cr([hip, (kx, -21), (fx, 0)]))
        parts.append(line((fx, 0), (fx + 10, 0)))
    n = len(parts)
    S = ctx.S
    for i, P in enumerate(parts):
        p = min(1.0, max(0.0, reveal * n - i))
        if p <= 0:
            continue
        P = np.asarray(P) + [wx, 765 + bob]
        P = ctx.tx(P[: max(2, int(len(P) * p))])
        ctx.gd.line([tuple(q) for q in P], fill=235, width=max(1, round(2.0 * ctx.S)), joint="curve")


def build_s1():
    sh = Shot(5600, 1080, 1.6, "s1")
    sh.cam = [(t, x, S1_CY, S1_Z) for t, x in S1_CAM if t <= 38] + [(41.6, 4985, 640, 2.15), (42.4, 4990, 642, 2.18)]
    # road: drawn just ahead of the traveller
    for x in range(0, 5600, 140):
        xs = np.arange(x, x + 150, 10.0)
        P = np.stack([xs, [road_y(v) for v in xs]], 1)
        P2 = P + [0, 30]
        tc = 1.7 + 3.0 * x / 1300 if x < 1300 else s1_cam_t(x - 420)
        sh.add(P, tc, tc + 0.35, w=2.4, v=0.85)
        sh.add(P2, tc + 0.1, tc + 0.45, w=1.4, v=0.35)
        r = random.Random(x)
        for _ in range(2):
            gx = x + r.uniform(0, 140)
            gy = road_y(gx) + 4
            sh.add(cr([(gx, gy), (gx + r.uniform(-4, 4), gy - r.uniform(8, 16))]), tc + 0.2, tc + 0.4, w=1.2, v=0.45, wobble=0)
    # opening sky
    sh.seq(stars(None, 30, 100, 1300, 285, 640, 1), 2.0, 6.5, overlap=0.0)

    # --- sea at night (L2) ---
    sh.add(line((1150, 540), (2380, 538)), 7.35, 8.4, w=1.8, v=0.7)
    sh.add(arc(1700, 405, 36, 36, -1.9, 1.9), 8.0, 8.7, **G1)
    sh.add(arc(1687, 405, 27, 32, -1.6, 1.6), 8.5, 9.1, **G2)
    sh.seq(stars(None, 40, 1150, 2400, 285, 500, 2), 8.2, 12.2, overlap=0.0)
    waves = []
    for k in range(7):
        y = 552 + k * (9 + k * 4.6)
        amp = 3 + k * 1.6
        wl = 46 + k * 16
        r = random.Random(40 + k)
        x = 1150 + r.uniform(0, wl)
        while x < 2380:
            xs = np.linspace(x, x + wl * 0.8, 9)
            ys = y - amp * np.sin(np.linspace(0, math.pi, 9))
            waves.append((np.stack([xs, ys], 1), dict(w=1.2 + 0.18 * k, v=0.35 + 0.08 * k)))
            x += wl * r.uniform(0.9, 1.25)
    waves.sort(key=lambda it: it[0][0, 0])
    sh.seq(waves, 8.4, 12.3, overlap=1.5)
    bx, by = 2060, 532
    sh.add(cr([(bx - 30, by), (bx - 18, by + 9), (bx + 18, by + 9), (bx + 32, by - 2)]), 11.2, 11.7, **G2)
    sh.add(line((bx, by), (bx, by - 50)), 11.6, 11.9, **G2)
    sh.add(cr([(bx + 2, by - 48), (bx + 24, by - 14), (bx + 2, by - 6)]), 11.8, 12.4, **G2)

    # --- Bimbisara / Asoka's grey world (L3) ---
    cx, base = 2650, 738
    sh.add(arc(cx, base, 168, 152, math.pi, 2 * math.pi), 12.8, 13.9, w=2.6, v=0.85)
    sh.add(cr([(cx - 185, base), (cx + 185, base)]), 13.2, 13.6, **G1)
    sh.add(cr([(cx - 190, base + 22), (cx + 190, base + 22)]), 13.4, 13.8, **G2)
    rail = [(line((x, base + 2), (x, base + 22)), dict(w=1.3, v=0.5)) for x in range(cx - 180, cx + 181, 16)]
    sh.seq(rail, 13.6, 14.6, overlap=1.0)
    top = base - 152
    sh.add(cr([(cx - 22, top + 2), (cx - 22, top - 20), (cx + 22, top - 20), (cx + 22, top + 2)]), 14.0, 14.4, **G1)
    sh.add(line((cx, top - 20), (cx, top - 80)), 14.3, 14.6, **G1)
    for i, (yy, ww) in enumerate([(top - 38, 44), (top - 56, 32), (top - 72, 22)]):
        sh.add(arc(cx, yy, ww, 5, 0, 2 * math.pi), 14.5 + i * 0.15, 14.8 + i * 0.15, w=1.6, v=0.75, wobble=0)
    sh.seq([(P, G3) for P in hatch([(cx + 40, base - 140), (cx + 120, base - 105), (cx + 160, base - 50), (cx + 168, base - 2), (cx + 50, base - 2)],
                 ang=1.15, gap=7, seed=6)], 14.6, 15.6, overlap=0.6)
    tx = 2415
    for px in (tx - 26, tx + 26):
        sh.add(line((px, road_y(px)), (px, 598)), 14.8, 15.2, **G1)
    for i, yy in enumerate((598, 616, 634)):
        sh.add(cr([(tx - 52, yy - 6), (tx - 20, yy + 2), (tx + 20, yy + 2), (tx + 52, yy - 6)]), 15.1 + i * 0.12, 15.4 + i * 0.12, **G2)
    px = 3070
    sh.add(line((px - 11, road_y(px - 11)), (px - 8, 478)), 15.6, 16.2, **G1)
    sh.add(line((px + 11, road_y(px + 11)), (px + 8, 478)), 15.7, 16.3, **G1)
    sh.add(cr([(px - 13, 478), (px - 16, 465), (px, 458), (px + 16, 465), (px + 13, 478)]), 16.3, 16.6, **G1)
    for dx in (-8, 0, 8):
        sh.add(line((px + dx, 476), (px + dx * 1.3, 463)), 16.5, 16.65, w=1.2, v=0.5, wobble=0)
    sh.add(cr([(px - 20, 456), (px + 20, 456), (px + 20, 446), (px - 20, 446), (px - 20, 456)]), 16.6, 16.9, **G2)
    sh.add(cr([(px - 16, 446), (px - 17, 424), (px - 8, 406), (px + 4, 398), (px + 14, 406), (px + 18, 424), (px + 17, 446)]), 16.9, 17.4, **G1)
    for a in np.linspace(0, 2 * math.pi, 9)[:-1]:
        sh.add(circle(px + 3 + 9 * math.cos(a), 410 + 8 * math.sin(a), 4), 17.3, 17.5, w=1.1, v=0.55, wobble=0)
    for rx, h in ((2930, 46), (2972, 28), (3180, 34)):
        sh.add(cr([(rx - 9, road_y(rx)), (rx - 9, road_y(rx) - h), (rx - 2, road_y(rx) - h - 6), (rx + 3, road_y(rx) - h + 2),
                   (rx + 9, road_y(rx) - h), (rx + 9, road_y(rx))]), 17.2, 17.7, **G2)

    # --- Vidarbha, farther into darkness (L4): faint silhouettes, a few lit windows ---
    city = []
    wall = [(3260, 742)]
    for i, x in enumerate(range(3260, 4140, 26)):
        h = 692 if i % 2 == 0 else 682
        wall += [(x, h), (x + 13, h)]
    wall += [(4140, 742)]
    city.append((np.array(wall, float), dict(w=1.5, v=0.42)))

    def shikhara(x, w, top):
        L = cr([(x - w / 2, 690), (x - w * 0.46, 620), (x - w * 0.3, top + 40), (x, top)])
        R = cr([(x, top), (x + w * 0.3, top + 40), (x + w * 0.46, 620), (x + w / 2, 690)])
        out = [(L, dict(w=1.7, v=0.45)), (R, dict(w=1.7, v=0.45))]
        for yy in np.linspace(top + 30, 680, 6):
            u = (yy - top) / (690 - top)
            half = w / 2 * (0.25 + 0.75 * u ** 0.6)
            out.append((line((x - half, yy), (x + half, yy)), dict(w=1.1, v=0.25)))
        out.append((arc(x, top - 4, 13, 5, 0, 2 * math.pi), dict(w=1.3, v=0.45)))
        out.append((line((x, top - 9), (x, top - 30)), dict(w=1.3, v=0.45)))
        return out

    city += shikhara(3460, 96, 520)
    city += [(arc(3585, 640, 52, 54, math.pi, 2 * math.pi), dict(w=1.7, v=0.42)), (line((3533, 640), (3533, 690)), dict(w=1.4, v=0.38)),
             (line((3637, 640), (3637, 690)), dict(w=1.4, v=0.38))]
    city += shikhara(3735, 120, 468)
    city += [(arc(3660, 742, 28, 40, math.pi, 2 * math.pi), dict(w=1.5, v=0.42))]
    city += [(arc(3860, 652, 40, 44, math.pi, 2 * math.pi), dict(w=1.6, v=0.4))]
    city += shikhara(3975, 84, 545)
    sh.seq(city, 19.3, 24.4, overlap=0.4)
    r = random.Random(9)
    for i in range(14):
        x = r.uniform(3300, 4100)
        y = r.uniform(600, 735)
        sh.add(line((x, y), (x + 1.5, y + 0.5)), 23.5 + i * 0.08, 23.7 + i * 0.08, w=3.2, v=0.85, wobble=0)

    # --- a weary soul amid the foaming sea of life (L5): curling waves rise around the road ---
    foam = []
    r = random.Random(21)
    for i, (wx, h, d) in enumerate([(4060, 95, 1), (4200, 140, 1), (4350, 115, 1), (4500, 160, 1), (4650, 110, 1),
                                    (4130, 40, -1), (4300, 55, -1), (4470, 48, -1), (4620, 40, -1)]):
        gy = road_y(wx) - 6 if d > 0 else road_y(wx) + 48
        if d > 0:
            crest = cr([(wx - 120, gy), (wx - 60, gy - 0.42 * h), (wx - 10, gy - 0.88 * h), (wx + 30, gy - h), (wx + 68, gy - 0.9 * h),
                        (wx + 84, gy - 0.66 * h), (wx + 70, gy - 0.52 * h), (wx + 56, gy - 0.6 * h)])
            inner = cr([(wx - 80, gy), (wx - 36, gy - 0.4 * h), (wx + 4, gy - 0.72 * h), (wx + 34, gy - 0.8 * h), (wx + 58, gy - 0.74 * h)])
            back = cr([(wx + 70, gy - 0.48 * h), (wx + 82, gy - 0.25 * h), (wx + 110, gy)])
            foam.append((crest, dict(w=2.3, v=0.85)))
            foam.append((inner, dict(w=1.4, v=0.45)))
            foam.append((back, dict(w=1.6, v=0.6)))
            for _ in range(10):
                u = r.uniform(0.35, 0.92)
                p = crest[int(u * (len(crest) - 1))]
                a0 = r.uniform(0, 6.28)
                foam.append((arc(p[0] + r.uniform(-4, 4), p[1] - r.uniform(3, 12), r.uniform(3, 6), r.uniform(2, 4), a0, a0 + 3.6),
                             dict(w=1.2, v=0.7, wobble=0)))
            spray = [(p[0] + r.uniform(-30, 40), p[1] - r.uniform(14, 34)) for p in [crest[int(0.55 * len(crest))]] for _ in range(6)]
            for q in spray:
                foam.append((line(q, (q[0] + 1.2, q[1] + 0.6)), dict(w=2.4, v=0.75, wobble=0)))
        else:
            body = cr([(wx - 70, gy), (wx - 20, gy - h * 0.6), (wx + 20, gy - h * 0.5), (wx + 60, gy)])
            foam.append((body, dict(w=1.5, v=0.45)))
    foam.sort(key=lambda it: it[0][0, 0])
    sh.seq(foam, 28.2, 32.7, overlap=0.6)

    # --- Natore: a lamp-lit hut, and Banalata Sen (L6) ---
    hx, hb = 5000, road_y(5000) - 2
    hut = [
        (cr([(hx - 70, hb), (hx - 70, hb - 72)]), G1), (cr([(hx + 70, hb), (hx + 70, hb - 72)]), G1),
        (cr([(hx - 98, hb - 66), (hx - 60, hb - 108), (hx, hb - 136), (hx + 60, hb - 108), (hx + 98, hb - 66)]), dict(w=2.6, v=0.9)),
        (cr([(hx - 98, hb - 66), (hx - 40, hb - 76), (hx + 40, hb - 76), (hx + 98, hb - 66)]), G1),
        (cr([(hx - 15, hb), (hx - 15, hb - 48), (hx + 15, hb - 48), (hx + 15, hb)]), G2),
        (cr([(hx - 55, hb - 26), (hx - 55, hb - 50), (hx - 30, hb - 50), (hx - 30, hb - 26), (hx - 55, hb - 26)]), G2),
    ]
    sh.seq(hut, 34.5, 36.2, overlap=0.3)
    sh.seq([(P, dict(w=1.2, v=0.45)) for P in hatch([(hx - 88, hb - 70), (hx, hb - 130), (hx + 88, hb - 70), (hx, hb - 78)], ang=1.45, gap=7, seed=3)],
           35.6, 36.6, overlap=0.5)
    sh.seq([(P, dict(w=1.6, v=1.0, acid=True)) for P in hatch([(hx - 53, hb - 28), (hx - 53, hb - 48), (hx - 32, hb - 48), (hx - 32, hb - 28)],
                                                              ang=0.7, gap=4, seed=4, jitter=0.6)], 36.4, 37.0, overlap=0.4)
    tx_, tb = 5215, road_y(5215)
    tree = [(cr([(tx_ - 8, tb), (tx_ - 4, tb - 70), (tx_ - 10, tb - 150)]), G1), (cr([(tx_ + 10, tb), (tx_ + 8, tb - 80), (tx_ + 14, tb - 150)]), G1),
            (cr([(tx_ - 6, tb - 110), (tx_ - 50, tb - 160)]), G2), (cr([(tx_ + 10, tb - 120), (tx_ + 60, tb - 170)]), G2)]
    r = random.Random(33)
    for i in range(26):
        a = r.uniform(0, 2 * math.pi)
        rr = r.uniform(30, 105)
        cx2, cy2 = tx_ + rr * math.cos(a) * 1.15, tb - 205 + rr * math.sin(a) * 0.75
        tree.append((arc(cx2, cy2, r.uniform(10, 22), r.uniform(8, 16), r.uniform(0, 3), r.uniform(3.5, 6.5)), dict(w=1.4, v=0.6, wobble=0)))
    sh.seq(tree, 36.0, 38.6, overlap=0.5)
    # Banalata at the door, a small lamp in her hand
    wx_, wb = hx + 42, hb
    woman = [
        (circle(wx_, wb - 104, 9), G1), (circle(wx_ - 9, wb - 108, 5), G2),
        (cr([(wx_ - 6, wb - 94), (wx_ - 12, wb - 60), (wx_ - 20, wb - 20), (wx_ - 24, wb)]), G1),
        (cr([(wx_ + 6, wb - 94), (wx_ + 12, wb - 66), (wx_ + 18, wb - 24), (wx_ + 22, wb)]), G1),
        (cr([(wx_ - 24, wb), (wx_, wb + 2), (wx_ + 22, wb)]), G2),
        (cr([(wx_ - 6, wb - 92), (wx_ + 10, wb - 70), (wx_ + 16, wb - 40)]), G2),
        (cr([(wx_ + 8, wb - 82), (wx_ + 18, wb - 66), (wx_ + 24, wb - 60)]), G2),
        (arc(wx_ + 28, wb - 58, 7, 3, 0, math.pi), G2),
    ]
    sh.seq(woman, 38.8, 40.3, overlap=0.3)
    sh.add(cr([(wx_ + 28, wb - 61), (wx_ + 25, wb - 66), (wx_ + 28, wb - 75), (wx_ + 31, wb - 66), (wx_ + 28, wb - 61)]), 40.2, 40.6, **AC)
    sh.dyn.append(walker)
    return sh


# =================================================================== STANZA 2
def build_s2a():
    """Her portrait: hair the night of Vidisha, face the carving of Sravasti."""
    sh = Shot(1920, 1080, 1.0, "s2a")
    sh.cam = [(0, 960, 540, 1.0), (69.5, 960, 540, 1.0), (83.9, 1000, 505, 1.08)]
    hx, hy = 950, 395
    r = random.Random(5)
    strands = []
    # a river of hair flowing back from the head and widening into the night sky
    spine = resample(cr([(905, 372), (760, 352), (600, 402), (440, 368), (280, 400), (110, 360)], n=14), 6)
    T = np.gradient(spine, axis=0)
    Nrm = np.stack([-T[:, 1], T[:, 0]], 1)
    Nrm /= np.hypot(Nrm[:, 0], Nrm[:, 1])[:, None]
    M = len(spine)
    N = 42
    for i in range(N):
        u = i / (N - 1) - 0.5
        a = math.radians(-70 + (u + 0.5) * 165)
        start = np.array([hx - 4 + 86 * math.cos(a + math.pi), hy - 8 + 86 * math.sin(a + math.pi)])
        L = int(M * r.uniform(0.6, 1.0))
        ph, amp = r.uniform(0, 6.28), r.uniform(4, 12)
        pts = []
        for j in range(0, L, 3):
            f = j / M
            off = u * (150 + 330 * f ** 1.2) + amp * math.sin(j * 0.09 + ph) * f
            p = spine[j] + Nrm[j] * off
            if j == 0:
                p = start
            elif j < 18:
                w = j / 18
                p = start * (1 - w) + p * w
            pts.append(p)
        P = cr(pts, n=3)
        cut = int(len(P) * r.uniform(0.55, 0.72))
        strands.append((P[: cut + 1], dict(w=r.uniform(1.5, 2.3), v=r.uniform(0.6, 0.92))))
        strands.append((P[cut:], dict(w=1.2, v=r.uniform(0.16, 0.3))))
    sh.add(cr([(1000, 262), (960, 243), (905, 260), (872, 303), (866, 348), (872, 400), (892, 430)]), 43.6, 44.4, **G1)
    comb = []
    for j in range(9):
        f = j / 8
        comb.append((cr([(1002 - 10 * f, 268 + 26 * f), (962 - 6 * f, 252 + 30 * f), (918, 268 + 34 * f), (888, 300 + 34 * f), (874, 346 + 26 * f)]),
                     dict(w=1.5, v=0.6 - 0.25 * f)))
    sh.seq(strands + comb, 44.2, 47.6, overlap=2.5)
    sh.seq(stars(None, 70, 80, 860, 170, 720, 7), 46.0, 49.6, overlap=0.0)
    sh.add(arc(250, 640, 30, 30, 1.2, 5.1), 46.5, 47.2, **G1)
    sh.add(arc(239, 640, 23, 27, 1.4, 4.9), 47.0, 47.4, **G2)
    hor = cr([(60, 735), (300, 732), (560, 736)])
    sh.add(hor, 47.4, 48.0, w=1.3, v=0.3)
    for dx, rr in ((150, 34), (250, 22), (410, 28)):
        sh.add(arc(dx, 734, rr, rr * 0.9, math.pi, 2 * math.pi), 48.0, 48.8, w=1.3, v=0.3)
    # face profile + head
    prof = cr([(1000, 262), (1032, 298), (1046, 338), (1040, 356), (1062, 404), (1048, 417), (1053, 435), (1043, 444), (1050, 456),
               (1033, 474), (1039, 494), (1006, 515), (986, 540), (982, 622)], n=8)
    head = cr([(1000, 262), (960, 243), (905, 260), (872, 303), (866, 348)])
    nape = cr([(866, 372), (892, 430), (908, 470), (912, 560), (870, 610), (800, 650), (740, 690)])
    front = cr([(982, 622), (1046, 652), (1120, 690), (1170, 712)])
    sh.seq([(prof, dict(w=2.6, v=0.95)), (nape, G1), (front, G1)], 49.9, 51.9, overlap=0.15)
    det = [
        (cr([(1014, 344), (1028, 338), (1043, 341)]), dict(w=2.0, v=0.85)),
        (cr([(1018, 368), (1028, 373), (1039, 370)]), dict(w=1.8, v=0.9)),
        (line((1022, 371), (1018, 378)), dict(w=1.2, v=0.6)), (line((1029, 373), (1027, 381)), dict(w=1.2, v=0.6)),
        (line((1035, 372), (1035, 380)), dict(w=1.2, v=0.6)),
        (arc(952, 398, 11, 19, 1.5, 4.9), G2),
        (line((947, 418), (947, 430)), dict(w=1.2, v=0.7)), (arc(947, 440, 8, 10, math.pi, 2 * math.pi), G2),
        (line((939, 440), (955, 440)), dict(w=1.2, v=0.7)),
    ]
    sh.seq(det, 51.6, 52.8, overlap=0.2)
    orn = [(arc(950, 420, 300, 300, math.radians(196), math.radians(344)), dict(w=2.0, v=0.5)),
           (arc(950, 420, 322, 322, math.radians(198), math.radians(342)), dict(w=1.4, v=0.35))]
    for a in np.arange(200, 341, 6.5):
        aa = math.radians(a)
        orn.append((circle(950 + 311 * math.cos(aa), 420 + 311 * math.sin(aa), 4.2), dict(w=1.1, v=0.42, wobble=0)))
    neck = arc(946, 560, 52, 22, 0.15, 2.95)
    orn.append((neck, dict(w=1.4, v=0.6)))
    for u in np.linspace(0.1, 0.9, 9):
        p = neck[int(u * (len(neck) - 1))]
        orn.append((circle(p[0], p[1] + 5, 3.4), dict(w=1.1, v=0.6, wobble=0)))
    sh.seq(orn, 52.2, 54.1, overlap=0.4)
    shade = hatch([(912, 470), (990, 520), (982, 600), (912, 560)], ang=1.0, gap=7, seed=8)
    sh.seq([(P, G3) for P in shade], 53.0, 53.9, overlap=0.5)
    # back in the dark: "তেমনি দেখেছি তারে অন্ধকারে" ... then her eyes open to speak
    sh.dim = [(0, 1.0), (70.0, 1.0), (73.6, 0.3), (76.2, 0.32), (77.2, 0.82), (90, 0.82)]
    sh.add(cr([(1017, 361), (1028, 355), (1041, 360)]), 76.5, 77.0, w=2.0, v=1.0)
    sh.add(arc(1032, 365, 5, 6, -1.2, 2.0), 77.0, 77.5, w=2.0, v=1.0, acid=True, wobble=0)
    sh.dim_acid = [(0, 1.0)]
    return sh


def build_s2b():
    """The rudderless sailor sights the grass-green cinnamon isle."""
    sh = Shot(1920, 1080, 1.0, "s2b")
    sh.cam = [(54, 960, 540, 1.0), (70, 960, 525, 1.05)]
    sh.add(line((110, 470), (1810, 468)), 54.9, 55.7, w=1.8, v=0.7)
    r = random.Random(12)
    clouds = []
    for i in range(16):
        cx2, cy2 = r.uniform(150, 1250), r.uniform(120, 360)
        clouds.append((arc(cx2, cy2, r.uniform(40, 110), r.uniform(14, 34), math.pi * r.uniform(0.95, 1.1), math.pi * r.uniform(1.8, 2.05)),
                       dict(w=1.4, v=0.35)))
    sh.seq(clouds, 55.0, 57.0, overlap=1.0)
    rows = []
    for k in range(10):
        y = 486 + k * (8 + k * 3.4)
        amp = 3 + k * 2.2
        x = 110 + r.uniform(0, 40)
        while x < 1800:
            n = r.randint(3, 9)
            sp = 16 + k * 4
            pts = []
            for j in range(n):
                pts.append((x + j * sp * r.uniform(0.8, 1.25), y + (amp if j % 2 else -amp) * r.uniform(0.3, 1.0) + r.uniform(-2, 2)))
            rows.append((cr(pts, n=4), dict(w=1.1 + 0.14 * k, v=0.28 + 0.06 * k)))
            x = pts[-1][0] + sp * r.uniform(0.6, 2.2)
    rows.sort(key=lambda it: (it[0][0, 1] // 30, it[0][0, 0]))
    sh.seq(rows, 55.3, 57.6, overlap=1.0)
    boat = [
        (cr([(720, 600), (780, 638), (900, 650), (1020, 638), (1080, 596)]), dict(w=2.6, v=0.95)),
        (cr([(720, 600), (900, 606), (1080, 596), (1094, 574)]), G1),
        (cr([(903, 603), (905, 470), (907, 332)]), G1),
        (cr([(908, 338), (968, 392), (1004, 428), (986, 452), (1002, 474), (984, 500), (1010, 540), (909, 556)]), G1),
    ]
    sh.seq(boat, 58.1, 59.8, overlap=0.15)
    sh.seq([(P, G3) for P in hatch([(912, 345), (995, 430), (980, 455), (996, 476), (980, 500), (1000, 536), (912, 548)], ang=0.6, gap=8, seed=13)],
           59.2, 60.0, overlap=0.5)
    man = [(circle(962, 560, 8), G1), (line((961, 568), (960, 600)), G1), (cr([(961, 576), (976, 572), (990, 566)]), G2),
           (line((960, 600), (952, 606)), G2), (line((960, 600), (967, 606)), G2)]
    sh.seq(man, 59.6, 60.3, overlap=0.2)
    rud = [(cr([(722, 602), (704, 618), (700, 632), (708, 628), (712, 640)]), G1),
           (cr([(612, 650), (668, 636), (676, 654), (622, 670), (612, 650)]), G1),
           (cr([(600, 676), (640, 684), (690, 676)]), G2), (arc(560, 640, 24, 10, 3.6, 6.0), G3), (arc(700, 690, 30, 9, 0.4, 2.8), G3)]
    sh.seq(rud, 60.25, 61.6, overlap=0.3)
    isl = cr([(1330, 472), (1420, 446), (1540, 432), (1660, 442), (1780, 472)])
    sh.add(isl, 62.55, 63.2, **G1)
    grass = []
    for x in np.arange(1350, 1765, 9):
        yb = np.interp(x, isl[:, 0], isl[:, 1])
        h = r.uniform(8, 20)
        grass.append((line((x, yb), (x + r.uniform(-5, 5), yb - h)), dict(w=1.6, v=1.0, acid=True, wobble=0)))
    sh.seq(grass, 62.9, 64.4, overlap=2.0)
    trees = []
    for tx_, th in ((1455, 118), (1565, 152), (1688, 104)):
        tb = np.interp(tx_, isl[:, 0], isl[:, 1])
        trunk = cr([(tx_, tb), (tx_ + 6, tb - th * 0.5), (tx_ + 2, tb - th)])
        trees.append((trunk, G1))
        top = trunk[-1]
        for a in np.linspace(-2.9, -0.2, 7):
            L = r.uniform(34, 52)
            end = (top[0] + L * math.cos(a), top[1] + L * math.sin(a) + 18)
            mid = (top[0] + L * 0.5 * math.cos(a), top[1] + L * 0.5 * math.sin(a) - 6)
            trees.append((cr([tuple(top), mid, end]), G2))
    sh.seq(trees, 64.85, 67.6, overlap=0.3)
    return sh


def build_s2c():
    """Eyes raised like a bird's nest."""
    sh = Shot(1920, 1080, 1.0, "s2c")
    sh.cam = [(83.5, 960, 540, 1.0), (92.6, 960, 525, 1.06)]
    r = random.Random(17)
    twigs = []
    for i in range(170):
        lower = r.random() < 0.72
        a = r.uniform(0.05, math.pi - 0.05) if lower else r.uniform(math.pi + 0.15, 2 * math.pi - 0.15)
        rf = r.uniform(0.86, 1.18)
        cx2, cy2 = 960 + 430 * rf * math.cos(a), 470 + 200 * rf * math.sin(a) + (25 if lower else 0)
        tang = a + math.pi / 2 + r.uniform(-0.45, 0.45)
        L = r.uniform(60, 150)
        bend = r.uniform(-14, 14)
        p0 = (cx2 - L / 2 * math.cos(tang), cy2 - L / 2 * math.sin(tang))
        p2 = (cx2 + L / 2 * math.cos(tang), cy2 + L / 2 * math.sin(tang))
        pm = (cx2 + bend * math.sin(tang), cy2 - bend * math.cos(tang))
        twigs.append(((a if lower else a + 10), (cr([p0, pm, p2]), dict(w=r.uniform(1.3, 2.4), v=r.uniform(0.45, 0.9), wobble=0.8))))
    twigs.sort(key=lambda it: it[0])
    sh.seq([it[1] for it in twigs], 84.4, 87.3, overlap=2.0)
    sh.add(cr([(700, 472), (820, 516), (960, 532), (1100, 516), (1220, 468)]), 85.4, 86.0, w=2.4, v=0.9)
    sh.add(cr([(735, 420), (840, 350), (960, 326), (1090, 350), (1185, 418)]), 85.7, 86.2, w=1.6, v=0.5)

    def eye(t, ctx):
        op = ramp(t, 86.0, 87.3)
        if t < 85.6:
            return
        k = ramp(t, 85.6, 86.0)
        closed = np.array([(700, 472), (820, 500), (960, 512), (1100, 500), (1220, 468)], float)
        opened = np.array([(700, 472), (800, 396), (960, 364), (1120, 396), (1220, 466)], float)
        P = cr(closed + (opened - closed) * op)
        P = P[: max(2, int(len(P) * k))]
        ctx.draw(P, 2.8, 0.95, seed=3)
        for j, u in enumerate(np.linspace(0.12, 0.88, 13)):
            if k < 1:
                break
            p = P[int(u * (len(P) - 1))]
            ang = -math.pi / 2 + (u - 0.5) * 2.0
            L = 18 + 10 * math.sin(u * math.pi)
            ctx.draw(cr([tuple(p), (p[0] + L * 0.6 * math.cos(ang) - 4, p[1] + L * 0.6 * math.sin(ang)),
                         (p[0] + L * math.cos(ang) - 2, p[1] + L * math.sin(ang) - 3)]), 1.4, 0.75, seed=10 + j)
        if op > 0.25:
            vis = ramp(op, 0.25, 1.0)
            top_y = 512 + (364 - 512) * op
            rr = 76
            def clip(Q):
                ys = np.array([np.interp(q[0], P[:, 0], P[:, 1]) for q in Q])
                low = np.array([np.interp(q[0], cr(closed)[:, 0], cr(closed)[:, 1]) for q in Q]) + 22
                m = (Q[:, 1] > ys + 3) & (Q[:, 1] < low)
                return Q, m
            for rad, w, v, ac in ((rr, 2.6, 1.0, True), (rr - 8, 1.2, 0.5, False), (30, 2.2, 0.9, False)):
                Q = arc(960, 452, rad, rad, 0, 2 * math.pi * vis, n=90)
                Q, m = clip(Q)
                runs, cur = [], []
                for q, ok in zip(Q, m):
                    if ok:
                        cur.append(q)
                    elif cur:
                        runs.append(cur)
                        cur = []
                if cur:
                    runs.append(cur)
                for run in runs:
                    if len(run) > 1:
                        ctx.draw(np.array(run), w, v, acid=ac, seed=5)
            for j, a in enumerate(np.linspace(0, 2 * math.pi, 22)[:-1]):
                if j / 21 > vis:
                    break
                Q = np.array([(960 + 34 * math.cos(a), 452 + 34 * math.sin(a)), (960 + 64 * math.cos(a), 452 + 64 * math.sin(a))])
                Q, m = clip(resample(Q, 4))
                Q = Q[m]
                if len(Q) > 1:
                    ctx.draw(Q, 1.1, 0.4, seed=20 + j)
            if vis > 0.6:
                ctx.dot(985, 430, 7, 1.0)
    sh.dyn.append(eye)
    return sh


# =================================================================== STANZA 3
SUN = (1330, 560)


def river_banks():
    lb = cr([(948, 562), (930, 590), (960, 630), (900, 690), (760, 760), (690, 860), (720, 960), (640, 1080)])
    rb = cr([(985, 562), (975, 594), (1030, 640), (1010, 700), (900, 775), (860, 870), (930, 970), (900, 1080)])
    return lb, rb


def build_s3d():
    sh = Shot(1920, 1080, 1.3, "s3d")
    sh.cam = [(92, 960, 520, 1.2), (131, 960, 505, 1.26)]
    r = random.Random(23)
    sh.add(line((0, 560), (1920, 558)), 93.8, 94.6, w=1.8, v=0.75)
    bumps = []
    for x0, x1 in ((40, 720), (1480, 1900)):
        x = x0
        while x < x1:
            w = r.uniform(30, 80)
            bumps.append((arc(x + w / 2, 560, w / 2, r.uniform(8, 22), math.pi, 2 * math.pi), dict(w=1.3, v=0.35)))
            x += w * r.uniform(0.7, 1.1)
    sh.seq(bumps, 94.2, 95.8, overlap=1.0)
    sh.add(arc(SUN[0], SUN[1], 80, 80, math.pi, 2 * math.pi), 94.6, 95.4, w=2.4, v=0.9)
    lb, rb = river_banks()
    sh.add(lb, 95.0, 96.4, **G1)
    sh.add(rb, 95.2, 96.6, **G1)
    rip = []
    for j in range(26):
        f = (j + 0.5) / 26
        pl, pr = lb[int(f * (len(lb) - 1))], rb[int(f * (len(rb) - 1))]
        for m in (r.uniform(0.15, 0.4), r.uniform(0.55, 0.85)):
            c = pl + (pr - pl) * m
            L = 6 + 60 * f
            rip.append((line((c[0] - L / 2, c[1]), (c[0] + L / 2, c[1] + r.uniform(-1, 1))), dict(w=1.2, v=0.4, wobble=0)))
    sh.seq(rip, 96.0, 98.0, overlap=1.0)
    sh.seq([(line((SUN[0] - 60 + 10 * j * (1 if j % 2 else -1) * 0.3, 580 + j * 9), (SUN[0] + 60 - 8 * j, 580 + j * 9)), dict(w=1.3, v=0.5, wobble=0))
            for j in range(5)], 95.4, 96.0, overlap=0.5)
    tx_ = 330
    tree = [(cr([(300, 720), (318, 600), (306, 480), (318, 380)]), dict(w=2.6, v=0.9)), (cr([(352, 720), (340, 600), (350, 480), (340, 380)]), dict(w=2.6, v=0.9))]
    for (x0, y0, x1, y1) in ((318, 470, 220, 360), (340, 450, 460, 350), (325, 400, 270, 300), (338, 395, 410, 290), (330, 380, 330, 250)):
        tree.append((cr([(x0, y0), ((x0 + x1) / 2 + r.uniform(-15, 15), (y0 + y1) / 2), (x1, y1)]), G2))
    for i in range(40):
        a = r.uniform(0, 2 * math.pi)
        rr = r.uniform(40, 175)
        cx2, cy2 = tx_ + rr * math.cos(a) * 1.1, 300 + rr * math.sin(a) * 0.62
        tree.append((arc(cx2, cy2, r.uniform(14, 30), r.uniform(10, 20), r.uniform(0, 3), r.uniform(3.6, 6.4)), dict(w=1.4, v=0.55, wobble=0)))
    sh.seq(tree, 95.6, 98.6, overlap=0.6)
    grass = []
    dews = []
    for x in list(np.arange(40, 700, 11)) + list(np.arange(1240, 1880, 11)):
        yb = 700 + 30 * math.sin(x / 140) + r.uniform(-6, 6)
        h = r.uniform(14, 34)
        tip = (x + r.uniform(-8, 8), yb - h)
        grass.append((cr([(x, yb), ((x + tip[0]) / 2 + 2, yb - h * 0.55), tip]), dict(w=1.3, v=0.55, wobble=0)))
        if r.random() < 0.3:
            dews.append((circle(tip[0], tip[1] - 3, 2.6), dict(w=1.2, v=1.0, wobble=0)))
    sh.seq(grass, 96.0, 98.4, overlap=2.0)
    sh.seq(dews, 96.7, 98.7, overlap=1.0)
    sh.dim = [(0, 1.0), (106.2, 1.0), (108.4, 0.3), (121.8, 0.3), (125.6, 0.14), (127.8, 0.14), (129.6, 0.0)]

    def dew_fall(t, ctx):
        if not (95.5 < t < 100.5):
            return
        rr = random.Random(3)
        for i in range(26):
            x = rr.uniform(80, 1850)
            st = rr.uniform(95.5, 99.5)
            u = (t - st) / 1.4
            if 0 <= u <= 1:
                y = 120 + u * rr.uniform(300, 520)
                ctx.dot(x, y, 2.2, 0.9 * (1 - u))

    def sun_rays(t, ctx):
        if t < 98.7 or t > 107:
            return
        n = 9
        for i in range(n):
            a = math.radians(196 + i * (148 / (n - 1)))
            p0 = (SUN[0] + 100 * math.cos(a), SUN[1] + 100 * math.sin(a))
            p1 = (SUN[0] + 165 * math.cos(a), SUN[1] + 165 * math.sin(a))
            grow = ramp(t, 98.7 + i * 0.08, 99.6 + i * 0.08)
            kx = kite_pos(t)[0]
            wipe = 1 - ramp(kx, p0[0] - 30, p0[0] + 90) if t > 101.5 else 1.0
            v = 0.85 * wipe
            if v > 0.02 and grow > 0:
                P = resample([p0, p1], 4)
                ctx.draw(P[: max(2, int(len(P) * grow))], 2.0, v, seed=40 + i)

    sh.dyn += [dew_fall, sun_rays]
    return sh


def kite_pos(t):
    u = (t - 101.3) / 4.2
    x = -120 + u * 2160
    y = 330 - 90 * math.sin(u * math.pi) + 10 * math.sin(t * 3)
    return x, y


def build_s3m():
    """Overlay: kite, the night's manuscript, fireflies, birds and rivers coming home."""
    sh = Shot(1920, 1080, 1.3, "s3m")
    sh.cam = [(92, 960, 520, 1.2), (131, 960, 505, 1.26)]
    rules = []
    for k in range(8):
        y = 205 + k * 43
        rules.append((line((420, y), (1620, y + 2)), dict(w=1.3, v=0.38)))
    rules.insert(0, (line((490, 180), (488, 530)), dict(w=1.3, v=0.38)))
    sh.seq(rules, 109.4, 111.3, overlap=0.6)
    sh.dim = [(0, 1.0), (121.8, 1.0), (125.6, 0.45), (127.8, 0.45), (129.6, 0.0)]
    sh.dim_acid = [(0, 1.0), (121.8, 1.0), (125.6, 0.6), (127.8, 0.5), (129.4, 0.0)]

    def kite(t, ctx):
        if not (101.3 < t < 105.6):
            return
        x, y = kite_pos(t)
        flap = 0.5 + 0.5 * math.sin(t * 5.5)
        k = 1.5
        wing = [(-62, 4 + 6 * flap), (-40, -8 - 4 * flap), (-18, -6), (0, 0), (18, -6), (40, -8 - 4 * flap), (62, 4 + 6 * flap)]
        P = cr([(x + k * a, y + k * b) for a, b in wing])
        ctx.draw(P, 2.6, 0.95, seed=7)
        for sx in (-1, 1):
            tipx, tipy = x + k * 62 * sx, y + k * (4 + 6 * flap)
            for j in range(3):
                ctx.draw(np.array([(tipx, tipy), (tipx + sx * (6 + j * 2) * k, tipy + (3 + j * 3) * k)]), 1.4, 0.7, seed=8 + j)
        ctx.draw(cr([(x, y), (x - 9 * k, y + 16 * k), (x + 9 * k, y + 16 * k), (x, y)]), 1.8, 0.85, seed=9)

    rng = random.Random(31)
    flies = []
    for i in range(70):
        on_rule = i < 34
        if on_rule:
            k = rng.randrange(8)
            x, y = rng.uniform(520, 1580), 205 + k * 43 - 10
        else:
            x, y = rng.uniform(200, 1740), rng.uniform(200, 760)
        flies.append((x, y, rng.uniform(112.6, 115.8), rng.uniform(0, 6.28), rng.uniform(1.5, 3.4), rng.uniform(2.4, 4.6), rng.uniform(121.8, 128.6)))

    def fireflies(t, ctx):
        if t < 112.6:
            return
        for x, y, st, ph, sp, rr, end in flies:
            if t < st or t > end + 0.6:
                continue
            a = ramp(t, st, st + 0.5) * (1 - ramp(t, end, end + 0.6))
            tw = 0.55 + 0.45 * math.sin(t * sp + ph)
            xx = x + 8 * math.sin(t * 0.6 + ph)
            yy = y + 5 * math.cos(t * 0.8 + ph)
            ctx.dot(xx, yy, rr * (0.8 + 0.3 * tw), a * tw, acid=True)

    birds = [(rng.uniform(1300, 1950), rng.uniform(60, 300), rng.uniform(118.6, 120.4), rng.uniform(0, 6)) for _ in range(11)]

    def homebirds(t, ctx):
        for bx, by, st, ph in birds:
            u = (t - st) / 3.2
            if not (0 <= u <= 1):
                continue
            tx_, ty = 330 + 60 * math.sin(ph), 300 + 30 * math.cos(ph)
            x = bx + (tx_ - bx) * ease(u)
            y = by + (ty - by) * ease(u) - 60 * math.sin(u * math.pi)
            s = 12 * (1 - 0.6 * u)
            f = 0.5 + 0.5 * math.sin(t * 9 + ph)
            P = cr([(x - s, y - s * 0.2 * f), (x - s * 0.5, y - s * 0.55), (x, y), (x + s * 0.5, y - s * 0.55), (x + s, y - s * 0.2 * f)])
            ctx.draw(P, 1.8, 0.9 * (1 - ramp(u, 0.85, 1.0)), seed=11)

    lb, rb = river_banks()
    lbR, rbR = resample(lb, 2), resample(rb, 2)

    def river(t, ctx):
        if not (119.0 < t < 127.8):
            return
        a = ramp(t, 119.0, 120.0) * (1 - ramp(t, 125.5, 127.8))
        for j in range(12):
            u = ((t * 0.12 + j / 12) % 1.0)
            f = 1 - u
            i1, i2 = int(f * (len(lbR) - 1)), int(f * (len(rbR) - 1))
            pl, pr = lbR[i1], rbR[i2]
            for m in (0.3, 0.55, 0.78):
                c = pl + (pr - pl) * m
                L = 4 + 30 * f
                ctx.draw(np.array([(c[0] - L / 2, c[1]), (c[0] + L / 2, c[1])]), 1.2, 0.45 * a * (0.4 + 0.6 * f), seed=j)

    sh.dyn += [kite, fireflies, homebirds, river]
    return sh


def build_s3e():
    """Only darkness remains, and Banalata Sen, face to face."""
    sh = Shot(1920, 1080, 1.0, "s3e")
    sh.cam = [(129.6, 960, 540, 1.0), (138.7, 960, 530, 1.05)]
    man = [(circle(800, 470, 22), G1), (cr([(786, 492), (776, 540), (772, 600), (782, 642)]), G1), (cr([(812, 492), (822, 540), (832, 590)]), G2),
           (cr([(782, 642), (822, 612), (862, 590)]), G1), (cr([(862, 590), (868, 620), (872, 650)]), G1), (line((872, 650), (898, 652)), G2),
           (cr([(796, 506), (832, 556), (858, 588)]), G2), (line((740, 652), (900, 654)), dict(w=1.2, v=0.3))]
    wom = [(circle(1120, 468, 21), G1), (circle(1143, 462, 11), G2), (cr([(1135, 490), (1146, 545), (1150, 600), (1144, 642)]), G1),
           (cr([(1108, 490), (1100, 545), (1086, 600)]), G2), (cr([(1144, 642), (1100, 636), (1056, 644)]), G1),
           (cr([(1152, 652), (1100, 656), (1048, 652)]), G2), (cr([(1124, 506), (1096, 560), (1072, 600)]), G2),
           (cr([(1132, 498), (1116, 550), (1100, 604)]), G3), (line((1030, 654), (1190, 654)), dict(w=1.2, v=0.3))]
    def big(items):
        out = []
        for P, kw in items:
            P = (np.asarray(P, float) - [960, 600]) * 1.75 + [960, 560]
            kw = dict(kw)
            kw["w"] = kw.get("w", 2) * 1.25
            out.append((P, kw))
        return out
    man, wom = big(man), big(wom)
    sh.seq(man, 131.4, 132.7, overlap=0.2)
    sh.seq(wom, 132.2, 133.7, overlap=0.2)
    sh.dim = [(0, 1.0), (136.6, 1.0), (138.5, 0.0)]

    def lamp(t, ctx):
        if t < 135.0:
            return
        a = ramp(t, 135.0, 135.8) * (1 - 0.6 * ramp(t, 138.0, 138.65))
        p = 0.85 + 0.15 * math.sin(t * 2.4)
        lx, ly = 960 + 6 * 1.75, 560 - 34 * 1.75
        ctx.dot(lx, ly, 16 * p, 0.16 * a, acid=True)
        ctx.dot(lx, ly, 7 * p, a, acid=True)

    sh.dyn.append(lamp)
    return sh
