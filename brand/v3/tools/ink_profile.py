"""Ink & Seal profile pictures and logos for Poetic Echo (no Bangla glyph in the seal)."""
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "..", "fonts")
OUT = os.path.join(os.getcwd(), "build")
os.makedirs(OUT, exist_ok=True)

PAPER = (244, 241, 234)
INK = (24, 22, 20)
VERM = (196, 52, 32)
MID = (120, 112, 104)
S = 800


def fnt(name, size, wght=None):
    f = ImageFont.truetype(os.path.join(FONTS, name), size, layout_engine=ImageFont.Layout.RAQM)
    try:
        f.set_variation_by_axes([wght or ax["default"] for ax in f.get_variation_axes()])
    except Exception:
        pass
    return f


def paper(w, h, seed=1):
    rng = np.random.default_rng(seed)
    low = rng.normal(0, 1, (h // 5, w // 5))
    low = (low - low.min()) / np.ptp(low)
    low = np.array(Image.fromarray((low * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32) / 255
    fib = np.array(Image.fromarray((rng.random((h, w)) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.8)), np.float32) / 255
    img = np.array(PAPER, np.float32)[None, None] + ((low - .5) * 6 + (fib - .5) * 7)[..., None]
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert("RGBA")


def brush_mask(w, h, r_frac=0.44, seed=3, feather=18, cx=None, cy=None):
    """Irregular, brush-edged round mask (white = keep)."""
    rng = np.random.default_rng(seed)
    cx = w / 2 if cx is None else cx
    cy = h / 2 if cy is None else cy
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    ang = np.arctan2(yy - cy, xx - cx)
    rad = np.hypot(xx - cx, yy - cy)
    wob = np.zeros_like(ang)
    for k, a in ((3, .035), (7, .02), (17, .012), (41, .008)):
        wob += a * np.sin(k * ang + rng.uniform(0, 6.28))
    R = w * r_frac * (1 + wob)
    m = np.clip((R - rad) / feather, 0, 1)
    grain = rng.random((h, w)) < 0.35
    edge = (m > 0) & (m < 1)
    m = np.where(edge & grain, m * 0.5, m)
    return Image.fromarray((m * 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(1.2))


def load_portrait(size):
    im = Image.open(os.path.join(HERE, "portrait_crop.png")).convert("L").resize((size, size), Image.LANCZOS)
    return im


def duotone(gray, dark, light, gamma=1.0, lift=0, crush=0):
    g = np.array(gray, np.float32) / 255
    g = np.clip((g - crush) / (1 - crush - lift + 1e-6), 0, 1) ** gamma
    out = np.array(dark, np.float32)[None, None] * (1 - g[..., None]) + np.array(light, np.float32)[None, None] * g[..., None]
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).convert("RGBA")


def style_wash(size):
    g = load_portrait(size)
    g = ImageOps.autocontrast(g, cutoff=1)
    return duotone(g, INK, PAPER, gamma=0.85, crush=0.05)


def style_sketch(size):
    g = load_portrait(size).filter(ImageFilter.MedianFilter(5)).filter(ImageFilter.GaussianBlur(1.2))
    inv = ImageOps.invert(g).filter(ImageFilter.GaussianBlur(size / 90))
    a = np.array(g, np.float32)
    b = np.array(inv, np.float32)
    dodge = np.clip(a * 255 / (255 - b + 1), 0, 255)
    dodge = np.clip((dodge - 40) / (255 - 40), 0, 1) ** 1.8 * 255
    shade = np.array(g.filter(ImageFilter.GaussianBlur(3)), np.float32)
    mix = dodge * 0.72 + np.clip(shade * 1.25, 0, 255) * 0.28
    return duotone(Image.fromarray(mix.astype(np.uint8)), INK, PAPER, gamma=1.0)


def style_engrave(size, pitch=5):
    g = np.array(ImageOps.autocontrast(load_portrait(size), cutoff=1).filter(ImageFilter.GaussianBlur(1)), np.float32) / 255
    h, w = g.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    wave = np.sin(xx / 40 + yy / 160) * 1.6
    phase = ((yy + wave) % pitch) / pitch          # 0..1 across a line
    dist = np.abs(phase - 0.5) * 2                  # 0 at line centre
    thick = np.clip((1 - g ** 0.7) * 0.85, 0, 1) ** 1.2                          # darker = thicker line
    ink = (dist < thick).astype(np.float32)
    ink = np.array(Image.fromarray((ink * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.6)), np.float32) / 255
    out = np.array(PAPER, np.float32)[None, None] * (1 - ink[..., None]) + np.array(INK, np.float32)[None, None] * ink[..., None]
    return Image.fromarray(out.astype(np.uint8)).convert("RGBA")


def style_lino(size):
    g = ImageOps.autocontrast(load_portrait(size), cutoff=1).filter(ImageFilter.MedianFilter(7)).filter(ImageFilter.GaussianBlur(1.5))
    a = np.array(g, np.float32) / 255
    lum = lambda c: 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]
    dark_bg = lum(PAPER) < lum(INK)
    out = np.empty(a.shape + (3,), np.float32)
    mid = np.array(MID, np.float32)
    if dark_bg:   # print the light areas in the light ink on a dark ground
        out[:] = np.array(PAPER, np.float32)
        out[a > .38] = mid
        out[a > .62] = np.array(INK, np.float32)
        return Image.fromarray(out.astype(np.uint8)).filter(ImageFilter.GaussianBlur(.7)).convert("RGBA")
    out[:] = np.array(PAPER, np.float32)
    out[a < .62] = mid
    out[a < .30] = np.array(INK, np.float32)
    img = Image.fromarray(out.astype(np.uint8)).filter(ImageFilter.GaussianBlur(.7))
    return img.convert("RGBA")


def style_verm(size):
    g = ImageOps.autocontrast(load_portrait(size), cutoff=1)
    a = np.array(g, np.float32) / 255
    a = a ** 0.9
    dark, mid, light = np.array(INK, np.float32), np.array((150, 45, 30), np.float32), np.array(PAPER, np.float32)
    lo = np.clip(a * 2, 0, 1)[..., None]
    hi = np.clip(a * 2 - 1, 0, 1)[..., None]
    out = np.where(a[..., None] < .5, dark * (1 - lo) + mid * lo, mid * (1 - hi) + light * hi)
    return Image.fromarray(out.astype(np.uint8)).convert("RGBA")


# ---------------- seals (no text glyph) ----------------
def seal(size, kind="drop", seed=7):
    """Hand-carved vermilion seal: irregular edge, carved inner border, wobbly cut lines."""
    rng = np.random.default_rng(seed)
    c = size / 2
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    pts = []
    half = size * .45
    for side in range(4):
        for i in range(24):
            t = i / 24
            x, y = [(-1 + 2 * t, -1), (1, -1 + 2 * t), (1 - 2 * t, 1), (-1, 1 - 2 * t)][side]
            pts.append((c + x * half + rng.normal(0, size * .006), c + y * half + rng.normal(0, size * .006)))
    d.polygon(pts, fill=VERM + (255,))
    carve = Image.new("L", (size, size), 0)
    dc = ImageDraw.Draw(carve)
    lw = max(3, int(size * .045))

    def wl(points, width=lw):
        jit = [(x + rng.normal(0, size * .004), y + rng.normal(0, size * .004)) for x, y in points]
        dc.line(jit, fill=255, width=width, joint="curve")

    b = size * .37  # carved inner border
    wl([(c - b, c - b), (c + b, c - b), (c + b, c + b), (c - b, c + b), (c - b, c - b)], max(2, int(size * .028)))
    if kind == "drop":        # a falling drop (point up) and the ripples it makes
        cx0, top, bot = c, c - size * .27, c - size * .02
        drop = []
        for a in np.linspace(0, 2 * math.pi, 60):
            t = (1 - math.cos(a)) / 2          # 0 at tip, 1 at bottom
            drop.append((cx0 + size * .085 * math.sin(a) * (t ** .6), top + (bot - top) * t))
        dc.polygon(drop, fill=255)
        yc = c + size * .17
        for k, (rx, ry) in enumerate(((.09, .025), (.18, .05), (.27, .075))):
            ell = [(c + size * rx * math.cos(a), yc + size * ry * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 60)]
            wl(ell + [ell[0]], max(2, int(lw * (.75 - .1 * k))))
    elif kind == "sun":
        r = size * .12
        dc.ellipse([c - r, c - size * .14 - r, c + r, c - size * .14 + r], fill=255)
        for k, hw in enumerate((.26, .18, .1)):
            y = c + size * (.06 + k * .09)
            wl([(x, y + size * .012 * math.sin(x / (size * .04))) for x in np.linspace(c - size * hw, c + size * hw, 30)])
    elif kind == "pe":
        f = fnt("PlayfairDisplay[wght].ttf", int(size * .42), 600)
        bb = dc.textbbox((0, 0), "PE", font=f)
        dc.text((c - (bb[2] - bb[0]) / 2 - bb[0], c - (bb[3] - bb[1]) / 2 - bb[1]), "PE", font=f, fill=255)
    elif kind == "mic":
        dc.rounded_rectangle([c - size * .08, c - size * .25, c + size * .08, c + size * .04], radius=size * .08, fill=255)
        wl([(c + size * .15 * math.cos(a), c - size * .03 + size * .15 * math.sin(a)) for a in np.linspace(0, math.pi, 30)])
        wl([(c, c + size * .12), (c, c + size * .22)])
        wl([(c - size * .1, c + size * .22), (c + size * .1, c + size * .22)])
    carve = carve.filter(ImageFilter.GaussianBlur(size * .003))
    a = np.array(img)
    cv = np.array(carve, np.float32) / 255
    a[..., 3] = (a[..., 3] * (1 - cv)).astype(np.uint8)
    speck = rng.random(a.shape[:2]) < 0.08
    a[..., 3] = np.where(speck & (a[..., 3] > 0), (a[..., 3] * .4).astype(np.uint8), a[..., 3])
    press = np.array(Image.fromarray((rng.random((6, 6)) * 255).astype(np.uint8)).resize((size, size), Image.BICUBIC), np.float32) / 255
    a[..., 3] = (a[..., 3] * (0.78 + 0.22 * press)).astype(np.uint8)
    return Image.fromarray(a, "RGBA")


def brush_stroke(w, h, seed=4):
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    rng = np.random.default_rng(seed)
    for k in range(10):
        y = h / 2 + rng.normal(0, h * .06)
        x0, x1 = w * (.02 + .02 * k), w * (.98 - .035 * k)
        pts = [(x, y + h * .08 * math.sin((x - x0) / (w * .3)) + rng.normal(0, h * .01)) for x in np.linspace(x0, x1, 90)]
        d.line(pts, fill=INK + (int(95 + 15 * k),), width=max(2, int(h * .14)))
    return layer.filter(ImageFilter.GaussianBlur(.8))


def circle_crop(img):
    m = Image.new("L", img.size, 0)
    ImageDraw.Draw(m).ellipse([0, 0, img.width - 1, img.height - 1], fill=255)
    out = Image.new("RGBA", img.size, (0, 0, 0, 0))
    out.paste(img, (0, 0), m)
    return out


def portrait_profile(style_fn, seal_kind="drop", text=False, seed=3):
    base = paper(S, S, seed=seed)
    por = style_fn(int(S * .96))
    mask = brush_mask(por.width, por.height, r_frac=.40 if not text else .37, seed=seed, feather=22, cx=por.width * .44, cy=por.height * (.47 if not text else .43))
    por.putalpha(mask)
    base.alpha_composite(por, ((S - por.width) // 2 + int(S * .05), (S - por.height) // 2 + (10 if not text else -10)))
    if text:
        d = ImageDraw.Draw(base)
        f = fnt("Spectral-Light.ttf", 62)
        b = d.textbbox((0, 0), "Poetic Echo", font=f)
        d.text(((S - (b[2] - b[0])) / 2 - b[0], S * .80), "Poetic Echo", font=f, fill=INK)
    sz = int(S * .17)
    base.alpha_composite(seal(sz, seal_kind), (int(S * .64), int(S * (.60 if not text else .56))))
    return circle_crop(base)


def seal_profile(kind="drop"):
    base = paper(S, S, seed=9)
    st = brush_stroke(int(S * .62), int(S * .10))
    base.alpha_composite(st, ((S - st.width) // 2, int(S * .64)))
    sz = int(S * .40)
    base.alpha_composite(seal(sz, kind), ((S - sz) // 2, int(S * .24)))
    return circle_crop(base)


def lockup(kind="drop", h=220, stacked=False):
    f = fnt("Spectral-Light.ttf", int(h * .42))
    tmp = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    b = tmp.textbbox((0, 0), "Poetic Echo", font=f)
    tw, th = b[2] - b[0], b[3] - b[1]
    sz = int(h * .62)
    if stacked:
        W, H = max(tw, sz) + 120, sz + th + int(h * .9)
        img = paper(W, H, seed=12)
        img.alpha_composite(seal(sz, kind), ((W - sz) // 2, int(h * .25)))
        d = ImageDraw.Draw(img)
        d.text(((W - tw) / 2 - b[0], int(h * .25) + sz + int(h * .25) - b[1]), "Poetic Echo", font=f, fill=INK)
    else:
        W, H = sz + int(h * .3) + tw + int(h * .6), h
        img = paper(W, H, seed=12)
        img.alpha_composite(seal(sz, kind), (int(h * .25), (H - sz) // 2))
        d = ImageDraw.Draw(img)
        st = brush_stroke(int(tw * 1.02), int(h * .08))
        img.alpha_composite(st, (sz + int(h * .5), int(H / 2 + th * .62)))
        d.text((sz + int(h * .55) - b[0], (H - th) / 2 - b[1] - h * .04), "Poetic Echo", font=f, fill=INK)
    return img


if __name__ == "__main__":
    items = [
        ("P1_ink_wash", portrait_profile(style_wash, "sun"), "P1 · Ink wash portrait"),
        ("P2_ink_sketch", portrait_profile(style_sketch, "sun"), "P2 · Pen sketch portrait"),
        ("P3_linocut", portrait_profile(style_lino, "sun"), "P3 · Linocut (3-tone ink)"),
        ("P4_vermilion", portrait_profile(style_verm, "sun"), "P4 · Ink + vermilion portrait"),
        ("P5_wash_name", portrait_profile(style_wash, "sun", text=True), "P5 · Ink wash + name"),
        ("P6_seal_only", seal_profile("sun"), "P6 · Seal only (no photo)"),
    ]
    for slug, im, _ in items:
        im.save(os.path.join(OUT, slug + ".png"))
    # sheet 1: profiles
    cs, pad, lab = 460, 40, 60
    sheet = Image.new("RGB", (3 * cs + 4 * pad, 2 * (cs + lab) + 3 * pad), (238, 236, 232))
    d = ImageDraw.Draw(sheet)
    fl = fnt("HindSiliguri-SemiBold.ttf", 30)
    for i, (_, im, label) in enumerate(items):
        x = pad + (i % 3) * (cs + pad)
        y = pad + (i // 3) * (cs + lab + pad)
        sheet.paste(im.resize((cs, cs), Image.LANCZOS), (x, y), im.resize((cs, cs), Image.LANCZOS))
        d.text((x, y + cs + 12), label, font=fl, fill=(30, 30, 30))
    sheet.save(os.path.join(OUT, "Poetic_Echo_profile_samples.jpg"), quality=92)
    # sheet 2: seal options + logo lockups
    kinds = [("drop", "Drop & ripples"), ("sun", "Sun over water"), ("pe", "PE monogram"), ("mic", "Microphone")]
    W2 = 4 * 300 + 5 * 40
    lk = lockup("sun", 220)
    lk2 = lockup("sun", 200, stacked=True)
    H2 = 40 + 300 + 70 + 40 + max(lk.height, lk2.height) + 80
    s2 = Image.new("RGB", (W2, H2), (238, 236, 232))
    d2 = ImageDraw.Draw(s2)
    for i, (k, lab2) in enumerate(kinds):
        x = 40 + i * 340
        tile = paper(300, 300, seed=i)
        tile.alpha_composite(seal(220, k), (40, 40))
        s2.paste(tile.convert("RGB"), (x, 40))
        d2.text((x, 352), f"Seal {chr(65 + i)} · {lab2}", font=fl, fill=(30, 30, 30))
    y = 40 + 300 + 70 + 40
    scale = min(1.0, (W2 - 120 - lk2.width) / lk.width)
    lk_r = lk.resize((int(lk.width * scale), int(lk.height * scale)))
    s2.paste(lk_r.convert("RGB"), (40, y))
    s2.paste(lk2.convert("RGB"), (W2 - 40 - lk2.width, y))
    s2.save(os.path.join(OUT, "Poetic_Echo_seal_and_logo.jpg"), quality=92)
    print("ok")
