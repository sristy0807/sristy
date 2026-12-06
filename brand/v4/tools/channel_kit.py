"""Poetic Echo v4 — YouTube/Facebook channel art + milestone and launch promos."""
import os
import sys

from PIL import Image, ImageDraw

os.environ.setdefault("PE_FONTS", "/home/claude/pe-dirs/fonts")
sys.path.insert(0, "/home/claude/pe-v4")
import brand_v4 as B  # noqa: E402

OUT = "/home/claude/pe-v4/out/channel"
os.makedirs(OUT, exist_ok=True)
FACE = (190, 160, 700, 670)


import numpy as np


def soft(img, top=0, left=0, bottom=0, right=0):
    a = np.array(img).astype(np.float32)
    h, w = a.shape[:2]
    m = np.ones((h, w), np.float32)
    for n, sl in ((top, lambda r: (slice(0, n), None)),):
        pass
    if top:
        m[:top] *= (np.linspace(0, 1, top) ** 1.4)[:, None]
    if bottom:
        m[h - bottom:] *= (np.linspace(1, 0, bottom) ** 1.4)[:, None]
    if left:
        m[:, :left] *= (np.linspace(0, 1, left) ** 1.4)[None, :]
    if right:
        m[:, w - right:] *= (np.linspace(1, 0, right) ** 1.4)[None, :]
    a[..., 3] *= m
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def save(img, name, q=93):
    p = os.path.join(OUT, name)
    (img.convert("RGB").save(p, quality=q) if name.endswith(".jpg") else img.save(p))
    return p


def yt_banner():
    W, H = 2560, 1440
    c = B.grain(W, H, 4)
    s = 423  # safe strip 1546x423, centred
    por = soft(B.poster(s, s, box=(170, 120, 720, 670), fade_right=True), top=110, left=60, bottom=70)
    bl = B.band_logo(150)
    gap = 70
    gw = s + gap + bl.width
    x0 = (W - gw) // 2
    y0 = (H - s) // 2
    c.alpha_composite(por, (x0, y0))
    c.alpha_composite(bl, (x0 + s + gap, (H - bl.height) // 2))
    return c


def watermark():
    s = 150
    im = Image.new("RGBA", (s, s), B.ACID + (255,))
    d = ImageDraw.Draw(im)
    f = B.F("latin", 40)
    for i, t in enumerate(("POETIC", "ECHO")):
        bb = d.textbbox((0, 0), t, font=f)
        d.text(((s - (bb[2] - bb[0])) / 2 - bb[0], 30 + i * 48 - bb[1]), t, font=f, fill=B.BLACK)
    return im


def fb_cover():
    W, H = 1640, 924  # desktop shows the centre 1640x624
    c = B.grain(W, H, 4)
    por = soft(B.fade_bottom(B.poster(850, 924), 180), left=160)
    c.alpha_composite(por, (W - 850 - 40, 0))
    bl = B.band_logo(132)
    c.alpha_composite(bl, (150, (H - bl.height) // 2))
    return c


BN = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")


def milestone(n, story=False):
    W, H = (1080, 1920) if story else (1080, 1350)
    c = B.grain(W, H, 4)
    ph = 980 if story else 640
    por = B.fade_bottom(B.poster(W, ph), 240)
    c.alpha_composite(por, (0, 0))
    d = ImageDraw.Draw(c)
    num = f"{n:,}".translate(BN)
    y = (1000 if story else 560)
    f = B.F("title", 300 if len(num) <= 3 else 250)
    y += B.put(d, num, f, W / 2, y, B.ACID, "c") + 40
    y += B.put(d, "জন কবিতাপ্রেমী", B.F("title", 96), W / 2, y, B.WHITE, "c") + 34
    B.put(d, "আপনাদের ভালোবাসায় — ধন্যবাদ", B.F("body", 44), W / 2, y, B.SILVER, "c")
    bl = B.band_logo(84)
    c.alpha_composite(bl, ((W - bl.width) // 2, H - (300 if story else 150)))
    return c


def ig_launch(story=False):
    W, H = (1080, 1920) if story else (1080, 1350)
    c = B.grain(W, H, 4)
    ph = 1000 if story else 700
    c.alpha_composite(B.fade_bottom(B.poster(W, ph), 260), (0, 0))
    d = ImageDraw.Draw(c)
    y = 1060 if story else 690
    y += B.put(d, "Poetic Echo এখন Instagram-এ", B.F("title", 84), W / 2, y, B.WHITE, "c") + 40
    y += B.put(d, "@poeticecho.sristy", B.F("latin", 76), W / 2, y, B.ACID, "c") + 44
    B.put(d, "প্রতিদিন একটি নতুন কবিতা", B.F("body", 46), W / 2, y, B.SILVER, "c")
    bl = B.band_logo(84)
    c.alpha_composite(bl, ((W - bl.width) // 2, H - (300 if story else 150)))
    return c


if __name__ == "__main__":
    prof = B.profile(1080)
    save(prof.resize((800, 800), Image.LANCZOS), "youtube_profile_800.png")
    save(prof.resize((720, 720), Image.LANCZOS), "facebook_profile_720.png")
    save(yt_banner(), "youtube_banner_2560x1440.jpg")
    save(watermark(), "youtube_watermark_150.png")
    save(fb_cover(), "facebook_cover_1640x924.jpg")
    for n in (100, 500, 1000, 5000, 10000):
        save(milestone(n), f"milestone_{n}_post_1080x1350.jpg")
        save(milestone(n, True), f"milestone_{n}_story_1080x1920.jpg")
    save(ig_launch(), "instagram_launch_post_1080x1350.jpg")
    save(ig_launch(True), "instagram_launch_story_1080x1920.jpg")
    print("\n".join(sorted(os.listdir(OUT))))
