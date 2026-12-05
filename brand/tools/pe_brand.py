"""Poetic Echo brand kit generator.

Usage (from the brand/ folder):
  python3 tools/pe_brand.py wordmark
  python3 tools/pe_brand.py cover   --title "বনলতা সেন" --poet "জীবনানন্দ দাশ" --mood dusk --out x.jpg [--art art.png] [--line "…"]
  python3 tools/pe_brand.py thumb   --title … --poet … --mood … --out x.jpg [--art art.png]
  python3 tools/pe_brand.py title   --title … --poet … --mood … --out x.mp4 [--ratio 9x16|16x9] [--art art.png]
  python3 tools/pe_brand.py endcard --ratio 9x16|16x9 --out x.mp4

Brand rules live in the project doc claude/producer-handbook.md (section 2).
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

INK = (27, 27, 47)
PAPER = (243, 235, 221)
GOLD = (201, 162, 39)
MOODS = {
    "dusk": (47, 93, 98),      # teal: longing, night, Jibanananda
    "rose": (181, 82, 92),     # love, tenderness
    "indigo": (59, 76, 140),   # sorrow, memory
    "ochre": (183, 121, 31),   # nostalgia, village, autumn
    "forest": (63, 107, 58),   # nature, homeland
    "plum": (107, 62, 117),    # mystery, separation
    "flag": (0, 106, 78),      # national days (Bangladesh green)
}
CREDIT = "আবৃত্তি: Sristy"


def font(name, size, wght=None, wdth=None):
    files = {
        "serif_bn": "NotoSerifBengali[wdth,wght].ttf",
        "sans_bn": "NotoSansBengali[wdth,wght].ttf",
        "latin": "CormorantGaramond[wght].ttf",
        "latin_i": "CormorantGaramond-Italic[wght].ttf",
    }
    f = ImageFont.truetype(os.path.join(FONTS, files[name]), size, layout_engine=ImageFont.Layout.RAQM)
    axes = f.get_variation_axes()
    vals = []
    for ax in axes:
        nm = ax["name"] if isinstance(ax["name"], str) else ax["name"].decode()
        if nm.lower().startswith("weight") and wght:
            vals.append(wght)
        elif nm.lower().startswith("width") and wdth:
            vals.append(wdth)
        else:
            vals.append(ax["default"])
    if vals:
        f.set_variation_by_axes(vals)
    return f


def text_w(draw, s, f):
    b = draw.textbbox((0, 0), s, font=f, language="bn")
    return b[2] - b[0], b[3] - b[1], b


def fit_font(draw, s, name, max_w, start, wght, min_size=40):
    size = start
    while size > min_size:
        f = font(name, size, wght)
        if text_w(draw, s, f)[0] <= max_w:
            return f
        size -= 4
    return font(name, min_size, wght)


def paper(w, h, base=PAPER, seed=3):
    rng = np.random.default_rng(seed)
    n = rng.normal(0, 1, (h // 4, w // 4))
    n = np.array(Image.fromarray(((n - n.min()) / (n.max() - n.min()) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), dtype=np.float32) / 255
    fine = rng.normal(0, 1, (h, w)).astype(np.float32)
    yy, xx = np.mgrid[0:h, 0:w]
    vig = 1 - 0.10 * (((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
    img = np.array(base, dtype=np.float32)[None, None, :] * vig[..., None]
    img += ((n - 0.5) * 10 + fine * 2.5)[..., None]
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB")


def echo_rings(size, cx, cy, r0, color, rings=6, step=None, width=3, alpha0=200):
    """The brand graphic: concentric 'echo' rings fading outwards."""
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    step = step or r0 * 0.32
    for i in range(rings):
        r = r0 + i * step
        a = int(alpha0 * (1 - i / rings) ** 1.6)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=color + (a,), width=max(1, int(width * (1 - i / (rings * 1.5)))))
    return layer


def draw_wordmark(color, height=120, ghosts=True):
    """'Poetic Echo' with three fading echo arcs after 'Echo' (the ring motif)."""
    f1 = font("latin", int(height * 0.9), 500)
    f2 = font("latin_i", int(height * 0.9), 600)
    tmp = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    w1 = tmp.textbbox((0, 0), "Poetic ", font=f1)[2]
    b2 = tmp.textbbox((0, 0), "Echo", font=f2)
    w2 = b2[2]
    arc_w = int(height * 0.55) if ghosts else 0
    W = w1 + w2 + arc_w + 20
    H = int(height * 1.25)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.text((0, 0), "Poetic ", font=f1, fill=color + (255,))
    d.text((w1, 0), "Echo", font=f2, fill=color + (255,))
    if ghosts:
        cy = (b2[1] + b2[3]) / 2
        cx = w1 + w2 - height * 0.05
        lw = max(2, int(height * 0.045))
        for k, a in ((1, 230), (2, 150), (3, 80)):
            r = height * (0.16 + 0.15 * k)
            d.arc([cx - r, cy - r, cx + r, cy + r], start=-38, end=38, fill=color + (a,), width=lw)
    return img.crop(img.getbbox())


def paste_art(canvas, art_path, box):
    art = Image.open(art_path).convert("RGBA")
    art.thumbnail((box[2] - box[0], box[3] - box[1]))
    x = box[0] + (box[2] - box[0] - art.width) // 2
    y = box[1] + (box[3] - box[1] - art.height) // 2
    canvas.alpha_composite(art, (x, y))


def cover(title, poet, mood, out, art=None, line=None):
    W, H = 1080, 1920
    mc = MOODS[mood]
    c = paper(W, H).convert("RGBA")
    # safe zone: text y 240..1600, art centred around y~760
    c.alpha_composite(echo_rings((W, H), W // 2, 760, 210, mc, rings=7, width=4))
    if art:
        paste_art(c, art, (240, 470, 840, 1050))
    else:
        d0 = ImageDraw.Draw(c)
        d0.ellipse([W // 2 - 150, 610, W // 2 + 150, 910], fill=mc + (235,))
    d = ImageDraw.Draw(c)
    ft = fit_font(d, title, "serif_bn", 900, 150, 700)
    tw, th, tb = text_w(d, title, ft)
    ty = 1150
    d.text(((W - tw) // 2 - tb[0], ty - tb[1]), title, font=ft, fill=INK, language="bn")
    y = ty + th + 40
    d.line([(W // 2 - 70, y), (W // 2 + 70, y)], fill=GOLD, width=4)
    fp = font("sans_bn", 52, 500)
    pw, ph, pb = text_w(d, poet, fp)
    d.text(((W - pw) // 2 - pb[0], y + 40 - pb[1]), poet, font=fp, fill=mc, language="bn")
    if line:
        fl = fit_font(d, line, "serif_bn", 880, 44, 400, 30)
        lw, lh, lb = text_w(d, line, fl)
        d.text(((W - lw) // 2 - lb[0], 330 - lb[1]), line, font=fl, fill=INK + (220,), language="bn")
    fc = font("sans_bn", 38, 400)
    cw, ch, cb = text_w(d, CREDIT, fc)
    cy = max(1440, y + 40 + ph + 55)
    d.text(((W - cw) // 2 - cb[0], cy - cb[1]), CREDIT, font=fc, fill=INK, language="bn")
    wm = draw_wordmark(GOLD, 64)
    c.alpha_composite(wm, ((W - wm.width) // 2, min(1600 - wm.height, cy + ch + 45)))
    c.convert("RGB").save(out, quality=93)


def thumb(title, poet, mood, out, art=None):
    W, H = 1280, 720
    mc = MOODS[mood]
    c = paper(W, H).convert("RGBA")
    c.alpha_composite(echo_rings((W, H), 960, 360, 150, mc, rings=7, width=5))
    if art:
        paste_art(c, art, (770, 170, 1150, 550))
    else:
        ImageDraw.Draw(c).ellipse([960 - 110, 250, 960 + 110, 470], fill=mc + (235,))
    d = ImageDraw.Draw(c)
    ft = fit_font(d, title, "serif_bn", 640, 150, 800)
    tw, th, tb = text_w(d, title, ft)
    d.text((80 - tb[0], 230 - tb[1]), title, font=ft, fill=INK, language="bn")
    y = 230 + th + 34
    d.line([(84, y), (224, y)], fill=GOLD, width=5)
    fp = font("sans_bn", 54, 600)
    pw, ph, pb = text_w(d, poet, fp)
    d.text((80 - pb[0], y + 30 - pb[1]), poet, font=fp, fill=mc, language="bn")
    wm = draw_wordmark(GOLD, 52)
    c.alpha_composite(wm, (80, H - 60 - wm.height))
    c.convert("RGB").save(out, quality=93)


def _encode(frames_dir, fps, audio, out, dur):
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-framerate", str(fps), "-i", os.path.join(frames_dir, "f%04d.png")]
    if audio:
        cmd += ["-i", audio, "-af", f"apad,atrim=0:{dur}", "-c:a", "aac", "-b:a", "192k", "-ar", "48000"]
    cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(fps), "-t", str(dur), "-movflags", "+faststart", out]
    subprocess.run(cmd, check=True)


def ease(t):
    return 1 - (1 - min(max(t, 0), 1)) ** 3


def endcard(ratio, out, dur=1.5, fps=30):
    W, H = (1080, 1920) if ratio == "9x16" else (1920, 1080)
    base = Image.new("RGBA", (W, H), INK + (255,))
    wm_full = draw_wordmark(GOLD, 120 if ratio == "9x16" else 110)
    f_credit = font("sans_bn", 48, 500)
    f_follow = font("sans_bn", 38, 400)
    follow = "কবিতা ভালো লাগলে ফলো করুন"
    cy = H // 2 - 40
    with tempfile.TemporaryDirectory() as td:
        n = int(dur * fps)
        for i in range(n):
            t = i / fps
            fr = base.copy()
            # echo rings expanding from centre
            p = ease(t / 1.2)
            fr.alpha_composite(echo_rings((W, H), W // 2, cy, 120 + 200 * p, GOLD, rings=6, step=70 + 40 * p, width=3, alpha0=int(110 * (1 - 0.5 * p))))
            a = ease(t / 0.35)
            wm = wm_full.copy()
            wm.putalpha(wm.getchannel("A").point(lambda v: int(v * a)))
            fr.alpha_composite(wm, ((W - wm.width) // 2, cy - wm.height // 2))
            d = ImageDraw.Draw(fr)
            a2 = int(255 * ease((t - 0.2) / 0.4))
            cw, ch, cb = text_w(d, CREDIT, f_credit)
            d.text(((W - cw) // 2 - cb[0], cy + wm.height // 2 + 50 - cb[1]), CREDIT, font=f_credit, fill=PAPER + (a2,), language="bn")
            a3 = int(255 * ease((t - 0.45) / 0.4))
            fw, fh, fb = text_w(d, follow, f_follow)
            d.text(((W - fw) // 2 - fb[0], cy + wm.height // 2 + 140 - fb[1]), follow, font=f_follow, fill=GOLD + (a3,), language="bn")
            fr.convert("RGB").save(os.path.join(td, f"f{i:04d}.png"))
        _encode(td, fps, os.path.join(AUDIO, "motif_end.wav"), out, dur)


def title_card(title, poet, mood, out, ratio="9x16", art=None, dur=2.0, fps=30):
    W, H = (1080, 1920) if ratio == "9x16" else (1920, 1080)
    mc = MOODS[mood]
    bg = paper(W, H).convert("RGBA")
    cx, cy = (W // 2, 760) if ratio == "9x16" else (W // 2, 400)
    ft = font("serif_bn", 140 if ratio == "9x16" else 120, 700)
    fp = font("sans_bn", 52, 500)
    with tempfile.TemporaryDirectory() as td:
        n = int(dur * fps)
        for i in range(n):
            t = i / fps
            fr = bg.copy()
            p = ease(t / 1.6)
            fr.alpha_composite(echo_rings((W, H), cx, cy, 150 + 70 * p, mc, rings=7, width=4, alpha0=int(60 + 140 * p)))
            if art:
                paste_art(fr, art, (cx - 300, cy - 290, cx + 300, cy + 290))
            else:
                r = int(120 + 30 * p)
                ImageDraw.Draw(fr).ellipse([cx - r, cy - r, cx + r, cy + r], fill=mc + (int(235 * p),))
            d = ImageDraw.Draw(fr)
            a = int(255 * ease((t - 0.15) / 0.5))
            tw, th, tb = text_w(d, title, ft)
            ty = cy + (390 if ratio == "9x16" else 300)
            d.text(((W - tw) // 2 - tb[0], ty - tb[1] + int(20 * (1 - a / 255))), title, font=ft, fill=INK + (a,), language="bn")
            a2 = int(255 * ease((t - 0.5) / 0.5))
            pw, ph, pb = text_w(d, poet, fp)
            d.text(((W - pw) // 2 - pb[0], ty + th + 50 - pb[1]), poet, font=fp, fill=mc + (a2,), language="bn")
            fr.convert("RGB").save(os.path.join(td, f"f{i:04d}.png"))
        _encode(td, fps, os.path.join(AUDIO, "motif_open.wav"), out, dur)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["wordmark", "cover", "thumb", "title", "endcard"])
    ap.add_argument("--title")
    ap.add_argument("--poet")
    ap.add_argument("--mood", default="dusk", choices=list(MOODS))
    ap.add_argument("--art")
    ap.add_argument("--line")
    ap.add_argument("--ratio", default="9x16", choices=["9x16", "16x9"])
    ap.add_argument("--out")
    a = ap.parse_args()
    if a.what == "wordmark":
        for name, col in (("gold", GOLD), ("ink", INK), ("paper", PAPER)):
            draw_wordmark(col, 240).save(os.path.join(ROOT, "logo", f"wordmark_{name}.png"))
    elif a.what == "cover":
        cover(a.title, a.poet, a.mood, a.out, a.art, a.line)
    elif a.what == "thumb":
        thumb(a.title, a.poet, a.mood, a.out, a.art)
    elif a.what == "title":
        title_card(a.title, a.poet, a.mood, a.out, a.ratio, a.art)
    elif a.what == "endcard":
        endcard(a.ratio, a.out)
    print("ok", a.out or "logo/")
