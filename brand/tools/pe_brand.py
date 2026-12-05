"""Poetic Echo brand kit v2 — theme "Line & Wash".

Derived from the channel's own covers (আকাশলীনা, কেউ কথা রাখেনি): oat paper, one
continuous ink line, soft watercolour washes, a terracotta sun disc behind the
art, bold Bangla title, terracotta rule. Palette values were sampled from those
covers.

Usage (from the brand/ folder):
  python3 tools/pe_brand.py logo
  python3 tools/pe_brand.py cover   --title "বনলতা সেন" --poet "জীবনানন্দ দাশ" --out x.jpg [--art art.png] [--line "…"] [--wash blush]
  python3 tools/pe_brand.py thumb   --title … --poet … --out x.jpg [--art art.png] [--line "…"] [--wash …]
  python3 tools/pe_brand.py title   --title … --poet … --out x.mp4 [--ratio 9x16|16x9] [--art art.png] [--wash …]
  python3 tools/pe_brand.py endcard --ratio 9x16|16x9 --out x.mp4
--art: a transparent PNG (or a paper-background crop) of the poem's line illustration.
"""
import argparse
import math
import os
import subprocess
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FONTS = os.path.join(ROOT, "fonts")
AUDIO = os.path.join(ROOT, "audio")

# ---- tokens (sampled from the existing covers) ----
PAPER = (223, 216, 200)       # #DFD8C8 oat paper
INK = (35, 31, 24)            # #231F18 titles, line art
INK_2 = (67, 59, 49)          # #433B31 poet name
MUTED = (86, 78, 67)          # #564E43 credit line
TERRACOTTA = (175, 83, 61)    # #AF533D accent text, rule
SUN = (193, 113, 87)          # #C17157 sun disc wash
WASHES = {                    # second wash, one per poem
    "blush": (222, 194, 172),     # #DEC2AC  (আকাশলীনা)
    "periwinkle": (172, 188, 218),  # #ACBCDA (কেউ কথা রাখেনি lotus)
    "sage": (184, 196, 168),      # #B8C4A8
    "ochre": (217, 184, 130),     # #D9B882
    "mauve": (201, 174, 192),     # #C9AEC0
}
CREDIT = "আবৃত্তি: Sristy  ·  Poetic Echo"


def font(name, size, wght=None):
    files = {
        "bn": "NotoSansBengali[wdth,wght].ttf",
        "bn_serif": "NotoSerifBengali[wdth,wght].ttf",
        "latin": "CormorantGaramond[wght].ttf",
    }
    f = ImageFont.truetype(os.path.join(FONTS, files[name]), size, layout_engine=ImageFont.Layout.RAQM)
    vals = []
    for ax in f.get_variation_axes():
        nm = ax["name"] if isinstance(ax["name"], str) else ax["name"].decode()
        vals.append(wght if (nm.lower().startswith("weight") and wght) else ax["default"])
    if vals:
        f.set_variation_by_axes(vals)
    return f


def measure(d, s, f):
    b = d.textbbox((0, 0), s, font=f, language="bn")
    return b[2] - b[0], b[3] - b[1], b


def put(d, s, f, cx, y, fill, align="center"):
    w, h, b = measure(d, s, f)
    x = cx - w // 2 if align == "center" else cx
    d.text((x - b[0], y - b[1]), s, font=f, fill=fill, language="bn")
    return h


def fit(d, s, name, max_w, start, wght, min_size=48):
    size = start
    while size > min_size and measure(d, s, font(name, size, wght))[0] > max_w:
        size -= 4
    return font(name, size, wght)


def wrap_title(d, s, f, max_w):
    if measure(d, s, f)[0] <= max_w or " " not in s:
        return [s]
    words = s.split(" ")
    best = None
    for i in range(1, len(words)):
        a, b = " ".join(words[:i]), " ".join(words[i:])
        m = max(measure(d, a, f)[0], measure(d, b, f)[0])
        if best is None or m < best[0]:
            best = (m, [a, b])
    return best[1]


# ---- textures ----
def paper(w, h, seed=3):
    rng = np.random.default_rng(seed)
    low = rng.normal(0, 1, (max(2, h // 6), max(2, w // 6)))
    low = (low - low.min()) / (np.ptp(low) + 1e-9)
    low = np.array(Image.fromarray((low * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32) / 255
    fibre = np.array(Image.fromarray((rng.random((h, w)) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7)), np.float32) / 255
    img = np.array(PAPER, np.float32)[None, None] + ((low - 0.5) * 7 + (fibre - 0.5) * 6)[..., None]
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB").convert("RGBA")


def wash_disc(diam, color, alpha=1.0, seed=1):
    """Soft watercolour disc: uneven pigment, slightly darker rim, soft edge."""
    rng = np.random.default_rng(seed)
    pad = int(diam * 0.08)
    S = diam + 2 * pad
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    r = np.hypot(xx - S / 2, yy - S / 2) / (diam / 2)
    edge = np.clip((1.0 - r) / 0.025, 0, 1)
    rim = np.exp(-((1 - r) / 0.06) ** 2) * 0.18
    blot = rng.normal(0, 1, (S // 24 + 2, S // 24 + 2))
    blot = np.array(Image.fromarray(((blot - blot.min()) / (np.ptp(blot) + 1e-9) * 255).astype(np.uint8)).resize((S, S), Image.BICUBIC), np.float32) / 255
    a = edge * (0.78 + 0.22 * blot + rim) * alpha
    rgba = np.zeros((S, S, 4), np.uint8)
    rgba[..., :3] = color
    rgba[..., 3] = np.clip(a * 255, 0, 255).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA").filter(ImageFilter.GaussianBlur(diam * 0.004 + 0.6))


def horizon(w, h, color, stroke, progress=1.0, seed=4):
    """The brand line: a hand-drawn river horizon with three echoing ripples below."""
    rng = np.random.default_rng(seed)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    segs = [(0.0, 1.0, 0.0, 0.0), (0.28, 0.72, 0.13, 0.007), (0.37, 0.63, 0.21, 0.006), (0.45, 0.55, 0.29, 0.005)]
    total = sum(b - a for a, b, _, _ in segs)
    budget = progress * total
    ph = rng.uniform(0, 6.28, 8)
    for k, (a, b, dy, amp) in enumerate(segs):
        if budget <= 0:
            break
        L = min(b - a, budget)
        budget -= L
        pts = []
        for i in range(161):
            t = a + L * i / 160
            wob = 0.004 * math.sin(t * 23 + ph[k]) + 0.003 * math.sin(t * 57 + ph[k + 1])
            y = 0.56 + dy + amp * math.sin((t - a) / max(b - a, 1e-6) * 2 * math.pi * 3) + wob
            pts.append((t * w, y * h))
        width = stroke if k == 0 else max(1, int(stroke * (0.85 - 0.12 * k)))
        d.line(pts, fill=color + (255 if k == 0 else int(255 * (1 - 0.18 * k)),), width=width, joint="curve")
    return img


def sun_over_water(w, h, alpha=1.0, seed=11):
    """Terracotta sun; the part below the horizon is a faint reflection."""
    dsz = int(h * 0.60)
    disc = wash_disc(dsz, SUN, alpha, seed=seed)
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    layer.alpha_composite(disc, (w // 2 - disc.width // 2, int(h * 0.56) - int(disc.height * 0.62)))
    a = np.array(layer)
    hz = int(h * 0.56)
    a[hz:, :, 3] = (a[hz:, :, 3] * 0.28).astype(np.uint8)
    return Image.fromarray(a, "RGBA")


def mark(size, progress=1.0):
    """Logo symbol: sun over a river, its echo in the ripples."""
    w = int(size * 1.5)
    img = sun_over_water(w, size)
    img.alpha_composite(horizon(w, size, INK, max(2, min(size // 55, 5)), progress))
    return img


def logo_lockup(height=200, stacked=False, color=INK):
    m = mark(height)
    f = font("latin", int(height * (0.36 if stacked else 0.40)), 600)
    word = "POETIC ECHO"
    tmp = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    track = int(height * 0.06)
    widths = [tmp.textbbox((0, 0), ch, font=f)[2] for ch in word]
    tw = sum(widths) + track * (len(word) - 1)
    th = tmp.textbbox((0, 0), "PE", font=f)[3]
    if stacked:
        W, H = max(m.width, tw) + 20, m.height + th + int(height * 0.25)
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        img.alpha_composite(m, ((W - m.width) // 2, 0))
        x, y = (W - tw) // 2, m.height + int(height * 0.12)
    else:
        W, H = m.width + int(height * 0.25) + tw + 10, m.height
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        img.alpha_composite(m, (0, 0))
        x, y = m.width + int(height * 0.25), (H - th) // 2 - int(height * 0.04)
    d = ImageDraw.Draw(img)
    for ch, cw in zip(word, widths):
        d.text((x, y), ch, font=f, fill=color + (255,))
        x += cw + track
    return img.crop(img.getbbox())


def paste_art(canvas, art_path, box, wash, sun=True):
    """Sun disc (+ optional second wash) behind the poem's line art."""
    x0, y0, x1, y1 = box
    bw, bh = x1 - x0, y1 - y0
    if art_path and Image.open(art_path).convert("RGBA").getextrema()[3][0] == 255:
        sun = False  # an opaque crop already carries its own washes
    if sun and art_path:
        dsz = int(min(bw, bh) * 0.62)
        canvas.alpha_composite(wash_disc(dsz, WASHES[wash], 0.55, seed=5), (x0 + bw // 2 - dsz // 2, y0 + bh // 2 - dsz // 2 + int(bh * 0.04)))
        s2 = int(min(bw, bh) * 0.30)
        canvas.alpha_composite(wash_disc(s2, SUN, 0.92, seed=9), (x0 + bw // 2 - s2 // 2 + int(bw * 0.04), y0 + int(bh * 0.06)))
    if art_path:
        art = Image.open(art_path).convert("RGBA")
        art.thumbnail((bw, bh), Image.LANCZOS)
        if art.getextrema()[3][0] == 255:   # opaque crop on paper: multiply it in
            base = canvas.crop((x0, y0, x0 + art.width, y0 + art.height)).convert("RGB")
            arr = np.array(base, np.float32) * np.array(art.convert("RGB"), np.float32) / np.array(PAPER, np.float32)
            art = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
            fm = Image.new("L", art.size, 0)
            bd = int(min(art.size) * 0.10)
            ImageDraw.Draw(fm).rectangle([bd, bd, art.width - bd, art.height - bd], fill=255)
            art.putalpha(fm.filter(ImageFilter.GaussianBlur(bd * 0.6)))
            canvas.alpha_composite(art, (x0 + (bw - art.width) // 2, y0 + (bh - art.height) // 2))
        else:
            canvas.alpha_composite(art, (x0 + (bw - art.width) // 2, y0 + (bh - art.height) // 2))
    else:
        m = mark(int(min(bw / 1.5, bh) * 0.9))
        canvas.alpha_composite(m, (x0 + (bw - m.width) // 2, y0 + (bh - m.height) // 2))


def text_block(d, cx, y, title, poet, line, max_w, title_size, align="center"):
    ft = font("bn", title_size, 700)
    lines = wrap_title(d, title, ft, max_w)
    if len(lines) == 1:
        ft = fit(d, title, "bn", max_w, title_size, 700)
    for ln in lines:
        y += put(d, ln, ft, cx, y, INK, align) + int(title_size * 0.22)
    y += int(title_size * 0.12)
    y += put(d, poet, font("bn", int(title_size * 0.40), 450), cx, y, INK_2, align) + int(title_size * 0.42)
    if line:
        fl = fit(d, line, "bn", max_w, int(title_size * 0.36), 500, 28)
        y += put(d, line, fl, cx, y, TERRACOTTA, align) + int(title_size * 0.36)
    rw = int(title_size * 0.62)
    rx = cx - rw // 2 if align == "center" else cx
    d.line([(rx, y), (rx + rw, y)], fill=TERRACOTTA, width=max(3, title_size // 40))
    y += int(title_size * 0.40)
    y += put(d, CREDIT, font("bn", int(title_size * 0.28), 400), cx, y, MUTED, align)
    return y


def cover(title, poet, out, art=None, line=None, wash="blush"):
    W, H = 1080, 1920
    c = paper(W, H)
    paste_art(c, art, (150, 250, 930, 1030), wash)
    d = ImageDraw.Draw(c)
    text_block(d, W // 2, 1090, title, poet, line, 900, 128)
    c.convert("RGB").save(out, quality=93)


def thumb(title, poet, out, art=None, line=None, wash="blush"):
    W, H = 1280, 720
    c = paper(W, H)
    paste_art(c, art, (40, 40, 600, 680), wash)
    d = ImageDraw.Draw(c)
    ft = font("bn", 104, 700)
    n = len(wrap_title(d, title, ft, 600))
    est = n * 126 + 42 + 40 + (44 if line else 0) + 80
    text_block(d, 650, (H - est) // 2, title, poet, line, 600, 104, align="left")
    c.convert("RGB").save(out, quality=93)


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return 1 - (1 - t) ** 3


def _encode(td, fps, audio, out, dur):
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-framerate", str(fps), "-i", os.path.join(td, "f%04d.png")]
    if audio:
        cmd += ["-i", audio, "-af", f"apad,atrim=0:{dur}", "-c:a", "aac", "-b:a", "192k", "-ar", "48000"]
    cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-t", str(dur), "-movflags", "+faststart", out]
    subprocess.run(cmd, check=True)


def endcard(ratio, out, dur=1.5, fps=30):
    W, H = (1080, 1920) if ratio == "9x16" else (1920, 1080)
    base = paper(W, H, seed=21)
    msz = 230 if ratio == "9x16" else 200
    f_word = font("latin", int(msz * 0.30), 600)
    follow = "কবিতা ভালো লাগলে ফলো করুন"
    cy = H // 2 - (120 if ratio == "9x16" else 90)
    with tempfile.TemporaryDirectory() as td:
        for i in range(int(dur * fps)):
            t = i / fps
            fr = base.copy()
            a = ease(t / 0.4)
            mw = int(msz * 1.5)
            sun = sun_over_water(mw, msz, a)
            fr.alpha_composite(sun, ((W - mw) // 2, cy - msz // 2))
            fr.alpha_composite(horizon(mw, msz, INK, max(2, msz // 40), ease(t / 0.9)), ((W - mw) // 2, cy - msz // 2))
            d = ImageDraw.Draw(fr)
            a2 = int(255 * ease((t - 0.35) / 0.4))
            word = "P O E T I C   E C H O"
            put(d, word, f_word, W // 2, cy + msz // 2 + 40, INK + (a2,))
            a3 = int(255 * ease((t - 0.55) / 0.4))
            put(d, "আবৃত্তি: Sristy", font("bn", 46, 500), W // 2, cy + msz // 2 + 130, INK_2 + (a3,))
            put(d, follow, font("bn", 38, 500), W // 2, cy + msz // 2 + 210, TERRACOTTA + (a3,))
            fr.convert("RGB").save(os.path.join(td, f"f{i:04d}.png"))
        _encode(td, fps, os.path.join(AUDIO, "motif_end.wav"), out, dur)


def title_card(title, poet, out, ratio="9x16", art=None, wash="blush", dur=2.0, fps=30):
    W, H = (1080, 1920) if ratio == "9x16" else (1920, 1080)
    base = paper(W, H)
    box = (150, 250, 930, 1030) if ratio == "9x16" else (140, 120, 900, 960)
    art_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    tmp = paper(W, H)
    paste_art(tmp, art, box, wash)
    art_layer = tmp
    with tempfile.TemporaryDirectory() as td:
        for i in range(int(dur * fps)):
            t = i / fps
            fr = Image.blend(base, art_layer, ease(t / 0.8))
            d = ImageDraw.Draw(fr)
            a = int(255 * ease((t - 0.3) / 0.5))
            ft = fit(d, title, "bn", 900 if ratio == "9x16" else 860, 128, 700)
            if ratio == "9x16":
                h = put(d, title, ft, W // 2, 1110 + int(16 * (1 - a / 255)), INK + (a,))
                put(d, poet, font("bn", 52, 450), W // 2, 1110 + h + 44, INK_2 + (int(255 * ease((t - 0.6) / 0.5)),))
            else:
                h = put(d, title, ft, 1000, 420 + int(16 * (1 - a / 255)), INK + (a,), "left")
                put(d, poet, font("bn", 52, 450), 1000, 420 + h + 44, INK_2 + (int(255 * ease((t - 0.6) / 0.5)),), "left")
            fr.convert("RGB").save(os.path.join(td, f"f{i:04d}.png"))
        _encode(td, fps, os.path.join(AUDIO, "motif_open.wav"), out, dur)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["logo", "cover", "thumb", "title", "endcard"])
    ap.add_argument("--title")
    ap.add_argument("--poet")
    ap.add_argument("--art")
    ap.add_argument("--line")
    ap.add_argument("--wash", default="blush", choices=list(WASHES))
    ap.add_argument("--ratio", default="9x16", choices=["9x16", "16x9"])
    ap.add_argument("--out")
    a = ap.parse_args()
    if a.what == "logo":
        os.makedirs(os.path.join(ROOT, "logo"), exist_ok=True)
        mark(512).save(os.path.join(ROOT, "logo", "mark.png"))
        logo_lockup(200).save(os.path.join(ROOT, "logo", "logo_horizontal_ink.png"))
        logo_lockup(240, stacked=True).save(os.path.join(ROOT, "logo", "logo_stacked_ink.png"))
        av = paper(800, 800)
        m = mark(380)
        av.alpha_composite(m, ((800 - m.width) // 2, (800 - m.height) // 2))
        av.convert("RGB").save(os.path.join(ROOT, "logo", "profile_picture_800.jpg"), quality=95)
    elif a.what == "cover":
        cover(a.title, a.poet, a.out, a.art, a.line, a.wash)
    elif a.what == "thumb":
        thumb(a.title, a.poet, a.out, a.art, a.line, a.wash)
    elif a.what == "title":
        title_card(a.title, a.poet, a.out, a.ratio, a.art, a.wash)
    elif a.what == "endcard":
        endcard(a.ratio, a.out)
    print("ok", a.out or "logo/")
