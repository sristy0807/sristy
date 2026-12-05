"""Poetic Echo brand v3 "Ink & Seal: Midnight Print" — all channel graphics.

Palette: Midnight #12161F (ground), Ivory #EDE6D6 (print ink), Slate #59606E (mid tone),
Crimson #C2373A (seal, accents). Portrait: 3-tone linocut. Seal: carved microphone.
Type: Atma SemiBold (Bangla titles), Hind Siliguri (Bangla body), Spectral Light (Latin logotype).
"""
import math
import os
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ink_profile as ip  # noqa: E402

MID_NIGHT = (18, 22, 31)
IVORY = (237, 230, 214)
SLATE = (89, 96, 110)
CRIMSON = (194, 55, 58)        # seal and graphics only
CRIMSON_TEXT = (255, 122, 107)  # red text: 7.1:1 on midnight (AAA)
SLATE_TEXT = (184, 189, 200)    # secondary text: 9.6:1
ip.PAPER, ip.INK, ip.MID, ip.VERM = MID_NIGHT, IVORY, SLATE, CRIMSON

FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fonts")
AUDIO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "audio")
OUT = os.path.join(os.getcwd(), "build")
for sub in ("youtube", "facebook", "instagram", "shared", "templates", "video"):
    os.makedirs(os.path.join(OUT, sub), exist_ok=True)

TAG = "কবিতার প্রতিধ্বনি"
SCHED = "প্রতিদিন রাত ৯:৩০"
CREDIT = "আবৃত্তি: Sristy"


def F(name, size):
    files = {"title": "Atma-SemiBold.ttf", "body": "HindSiliguri-Regular.ttf", "body_l": "HindSiliguri-Light.ttf",
             "body_b": "HindSiliguri-SemiBold.ttf", "latin": "Spectral-Light.ttf"}
    return ImageFont.truetype(os.path.join(FONTS, files[name]), size, layout_engine=ImageFont.Layout.RAQM)


def put(d, s, f, x, y, fill, align="c", track=0):
    if track:
        ws = [d.textbbox((0, 0), ch, font=f)[2] for ch in s]
        tw = sum(ws) + track * (len(s) - 1)
        cx = x - tw / 2 if align == "c" else x
        for ch, w in zip(s, ws):
            d.text((cx, y), ch, font=f, fill=fill)
            cx += w + track
        return d.textbbox((0, 0), "Ag", font=f)[3]
    b = d.textbbox((0, 0), s, font=f, language="bn")
    w, h = b[2] - b[0], b[3] - b[1]
    px = {"c": x - w / 2, "l": x, "r": x - w}[align]
    d.text((px - b[0], y - b[1]), s, font=f, fill=fill, language="bn")
    return h


def fit(d, s, name, maxw, size):
    while size > 30:
        f = F(name, size)
        b = d.textbbox((0, 0), s, font=f, language="bn")
        if b[2] - b[0] <= maxw:
            return f
        size -= 4
    return F(name, 30)


def ground(w, h, seed=1):
    return ip.paper(w, h, seed=seed)


def portrait_blob(size, seed=3):
    por = ip.style_lino(size)
    por.putalpha(ip.brush_mask(size, size, r_frac=.42, seed=seed, feather=22, cx=size * .45, cy=size * .47))
    return por


def brush_moon(w, h, seed=2):
    """Placeholder poem art: a dry-brush full moon over a brushed river."""
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    rng = np.random.default_rng(seed)
    r = int(min(w, h) * .26)
    cx, cy = w // 2, int(h * .40)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    dist = np.hypot(xx - cx, yy - cy) / r
    edge = np.clip((1 - dist) / .04, 0, 1)
    streak = np.array(Image.fromarray((rng.random((h // 3, w // 40 + 2)) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32) / 255
    a = edge * (0.70 + 0.30 * streak)
    a[(rng.random((h, w)) < 0.05) & (edge > 0)] *= .5
    moon = np.zeros((h, w, 4), np.uint8)
    moon[..., :3] = IVORY
    moon[..., 3] = (a * 255).astype(np.uint8)
    img.alpha_composite(Image.fromarray(moon).filter(ImageFilter.GaussianBlur(.8)))
    for k, (wf, yf) in enumerate(((.86, .72), (.56, .80), (.30, .87))):
        st = ip.brush_stroke(int(w * wf), int(h * (.07 - .015 * k)), seed=seed + k)
        img.alpha_composite(st, ((w - st.width) // 2, int(h * yf)))
    return img


def logotype(h, with_seal=True):
    """Seal + 'Poetic Echo' with a brush underline."""
    f = F("latin", int(h * .62))
    tmp = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    b = tmp.textbbox((0, 0), "Poetic Echo", font=f)
    tw, th = b[2] - b[0], b[3] - b[1]
    sz = int(h * .95) if with_seal else 0
    gap = int(h * .35) if with_seal else 0
    W, H = sz + gap + tw + 10, int(h * 1.25)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if with_seal:
        img.alpha_composite(ip.seal(sz, "mic"), (0, (H - sz) // 2))
    d = ImageDraw.Draw(img)
    d.text((sz + gap - b[0], (H - th) / 2 - b[1] - h * .06), "Poetic Echo", font=f, fill=IVORY)
    st = ip.brush_stroke(int(tw * 1.02), max(6, int(h * .07)), seed=5)
    img.alpha_composite(st, (sz + gap, int(H / 2 + th * .58)))
    return img


# ---------------- profile & watermark ----------------
def profile(size=800):
    return ip.portrait_profile(ip.style_lino, "mic").resize((size, size), Image.LANCZOS)


def watermark():
    s = ip.seal(150, "mic")
    return s


# ---------------- banners ----------------
def yt_banner():
    W, H = 2560, 1440
    c = ground(W, H, seed=11)
    # wide atmosphere for TV: faint brushed horizon strokes outside the safe strip
    for k, (y, wf) in enumerate(((300, .7), (1140, .8), (1210, .5))):
        st = ip.brush_stroke(int(W * wf), 36, seed=20 + k)
        st.putalpha(st.getchannel("A").point(lambda v: int(v * .18)))
        c.alpha_composite(st, ((W - st.width) // 2, y))
    # safe area 1546x423 centred: x 507..2053, y 508..931
    por = portrait_blob(470, seed=4)
    c.alpha_composite(por, (560, 720 - 235))
    lg = logotype(140)
    c.alpha_composite(lg, (1060, 560))
    d = ImageDraw.Draw(c)
    put(d, TAG, F("title", 74), 1070, 760, IVORY, "l")
    put(d, CREDIT + "   ·   " + SCHED, F("body_b", 52), 1072, 858, CRIMSON_TEXT, "l")
    return c


def fb_cover():
    W, H = 1640, 624
    c = ground(W, H, seed=12)
    st = ip.brush_stroke(int(W * .9), 30, seed=31)
    st.putalpha(st.getchannel("A").point(lambda v: int(v * .16)))
    c.alpha_composite(st, ((W - st.width) // 2, 560))
    # mobile shows roughly the centre 1100 px: keep content inside x 270..1370
    por = portrait_blob(440, seed=6)
    c.alpha_composite(por, (300, 92))
    lg = logotype(118)
    c.alpha_composite(lg, (770, 150))
    d = ImageDraw.Draw(c)
    put(d, TAG, F("title", 64), 780, 330, IVORY, "l")
    put(d, CREDIT + "  ·  " + SCHED, F("body_b", 44), 782, 426, CRIMSON_TEXT, "l")
    return c


# ---------------- per-poem templates ----------------
def cover(title, poet, line=None, art=None, out=None):
    W, H = 1080, 1920
    c = ground(W, H, seed=13)
    a = Image.open(art).convert("RGBA").resize((860, 860)) if art else brush_moon(860, 860)
    c.alpha_composite(a, (110, 230))
    d = ImageDraw.Draw(c)
    y = 1100
    y += put(d, title, fit(d, title, "title", 920, 150), 540, y, IVORY) + 46
    y += put(d, poet, F("body_b", 62), 540, y, CRIMSON_TEXT) + 44
    if line:
        y += put(d, line, fit(d, line, "body_l", 900, 44), 540, y, IVORY + (210,)) + 50
    y += put(d, CREDIT, F("body", 44), 540, y, SLATE_TEXT) + 50
    sz = 96
    c.alpha_composite(ip.seal(sz, "mic"), ((W - sz) // 2, min(1600 - sz, max(y, 1440))))
    return c


def thumb(title, poet, art=None):
    W, H = 1280, 720
    c = ground(W, H, seed=14)
    a = Image.open(art).convert("RGBA").resize((600, 600)) if art else brush_moon(600, 600)
    c.alpha_composite(a, (20, 60))
    d = ImageDraw.Draw(c)
    ft = fit(d, title, "title", 620, 150)
    th = put(d, title, ft, 620, 190, IVORY, "l")
    put(d, poet, F("body_b", 66), 624, 190 + th + 46, CRIMSON_TEXT, "l")
    c.alpha_composite(ip.seal(92, "mic"), (624, 470))
    put(d, CREDIT, F("body", 40), 736, 500, IVORY + (200,), "l")
    return c


def quote_post(line1, line2, poet, title):
    W, H = 1080, 1350
    c = ground(W, H, seed=15)
    d = ImageDraw.Draw(c)
    c.alpha_composite(ip.seal(120, "mic"), (480, 250))
    y = 470
    for ln in (line1, line2):
        y += put(d, ln, fit(d, ln, "title", 900, 84), 540, y, IVORY) + 44
    y += 40
    st = ip.brush_stroke(220, 14, seed=8)
    c.alpha_composite(st, ((W - 220) // 2, y))
    y += 60
    put(d, f"{title} — {poet}", F("body_b", 52), 540, y, CRIMSON_TEXT)
    lg = logotype(64)
    c.alpha_composite(lg, ((W - lg.width) // 2, 1160))
    return c


def end_screen(guides=False):
    """YouTube end-screen background (last 5-20 s). Elements are placed in YouTube Studio."""
    W, H = 1920, 1080
    c = ground(W, H, seed=16)
    d = ImageDraw.Draw(c)
    lg = logotype(96)
    c.alpha_composite(lg, ((W - lg.width) // 2, 70))
    put(d, "আরও কবিতা শুনুন", F("title", 58), 1330, 230, IVORY)
    put(d, "সাবস্ক্রাইব করুন", F("title", 50), 440, 790, IVORY)
    put(d, CREDIT + "  ·  " + SCHED, F("body", 40), W // 2, 996, SLATE_TEXT)
    if guides:
        g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dg = ImageDraw.Draw(g)
        dg.ellipse([440 - 150, 560 - 150, 440 + 150, 560 + 150], outline=CRIMSON + (255,), width=4)
        put(dg, "Subscribe element", F("body", 28), 440, 545, CRIMSON_TEXT)
        dg.rectangle([1000, 320, 1660, 691], outline=CRIMSON + (255,), width=4)
        put(dg, "Video element (best for viewer)", F("body", 28), 1330, 490, CRIMSON_TEXT)
        c.alpha_composite(g)
    return c


def highlight(kind):
    W, H = 1080, 1920
    c = ground(W, H, seed=17)
    d = ImageDraw.Draw(c)
    cx, cy, r = 540, 960, 300
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=SLATE, width=4)
    lw = 16
    if kind == "mic":
        d.rounded_rectangle([cx - 60, cy - 170, cx + 60, cy + 20], radius=60, outline=IVORY, width=lw)
        d.arc([cx - 110, cy - 80, cx + 110, cy + 110], 0, 180, fill=IVORY, width=lw)
        d.line([(cx, cy + 110), (cx, cy + 170)], fill=IVORY, width=lw)
        d.line([(cx - 70, cy + 170), (cx + 70, cy + 170)], fill=IVORY, width=lw)
    elif kind == "love":  # crescent moon
        d.ellipse([cx - 150, cy - 150, cx + 150, cy + 150], fill=IVORY)
        d.ellipse([cx - 90, cy - 190, cx + 190, cy + 90], fill=MID_NIGHT)
    elif kind == "desh":  # sun over river
        d.ellipse([cx - 90, cy - 190, cx + 90, cy - 10], fill=CRIMSON)
        for k, hw in enumerate((170, 120, 70)):
            y = cy + 40 + k * 50
            d.line([(cx - hw, y), (cx + hw, y)], fill=IVORY, width=lw)
    elif kind == "request":  # envelope
        d.rectangle([cx - 160, cy - 110, cx + 160, cy + 110], outline=IVORY, width=lw)
        d.line([(cx - 160, cy - 110), (cx, cy + 20), (cx + 160, cy - 110)], fill=IVORY, width=lw, joint="curve")
    elif kind == "new":
        c.alpha_composite(ip.seal(260, "mic"), (cx - 130, cy - 130))
    return c


# ---------------- motion ----------------
def _encode(frames, fps, audio, out, dur):
    with tempfile.TemporaryDirectory() as td:
        for i, fr in enumerate(frames):
            fr.convert("RGB").save(os.path.join(td, f"f{i:04d}.png"))
        cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-framerate", str(fps), "-i", os.path.join(td, "f%04d.png"),
               "-i", audio, "-af", f"apad,atrim=0:{dur}", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
               "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-t", str(dur), "-movflags", "+faststart", out]
        subprocess.run(cmd, check=True)


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return 1 - (1 - t) ** 3


def end_card(ratio):
    W, H = (1080, 1920) if ratio == "9x16" else (1920, 1080)
    fps, dur = 30, 1.5
    base = ground(W, H, seed=18)
    sz = 220
    seal_img = ip.seal(sz, "mic")
    f_logo = F("latin", 96)
    frames = []
    cy = H // 2 - 120
    for i in range(int(fps * dur)):
        t = i / fps
        fr = base.copy()
        # the seal is stamped: drops from 1.35x to 1x, opacity up, slight settle
        p = ease(t / 0.32)
        s = int(sz * (1.35 - .35 * p))
        si = seal_img.resize((s, s), Image.LANCZOS)
        si.putalpha(si.getchannel("A").point(lambda v: int(v * p)))
        fr.alpha_composite(si, ((W - s) // 2, cy - s // 2))
        d = ImageDraw.Draw(fr)
        a = int(255 * ease((t - .35) / .4))
        put(d, "Poetic Echo", f_logo, W // 2, cy + sz // 2 + 50, IVORY + (a,))
        st = ip.brush_stroke(int(520 * ease((t - .45) / .45)) + 2, 14, seed=5)
        fr.alpha_composite(st, ((W - 520) // 2, cy + sz // 2 + 185))
        a2 = int(255 * ease((t - .6) / .4))
        put(d, CREDIT, F("body_b", 54), W // 2, cy + sz // 2 + 236, CRIMSON_TEXT + (a2,))
        put(d, "কবিতা ভালো লাগলে ফলো করুন", F("body", 40), W // 2, cy + sz // 2 + 320, IVORY + (a2,))
        frames.append(fr)
    _encode(frames, fps, os.path.join(AUDIO, "motif_end.wav"), os.path.join(OUT, "video", f"endcard_{ratio}.mp4"), dur)


def title_card(title, poet, out, art=None):
    W, H = 1080, 1920
    fps, dur = 30, 2.0
    base = ground(W, H, seed=19)
    art_img = Image.open(art).convert("RGBA").resize((860, 860)) if art else brush_moon(860, 860)
    frames = []
    for i in range(int(fps * dur)):
        t = i / fps
        fr = base.copy()
        ai = art_img.copy()
        ai.putalpha(ai.getchannel("A").point(lambda v: int(v * ease(t / .9))))
        fr.alpha_composite(ai, (110, 230))
        d = ImageDraw.Draw(fr)
        a = int(255 * ease((t - .35) / .5))
        h = put(d, title, fit(d, title, "title", 920, 150), 540, 1110 + int(18 * (1 - a / 255)), IVORY + (a,))
        put(d, poet, F("body_b", 62), 540, 1110 + h + 46, CRIMSON_TEXT + (int(255 * ease((t - .7) / .5)),))
        frames.append(fr)
    _encode(frames, fps, os.path.join(AUDIO, "motif_open.wav"), out, dur)


if __name__ == "__main__":
    P = lambda *a: os.path.join(OUT, *a)
    prof = profile(800)
    prof.save(P("shared", "profile_picture_800.png"))
    prof.resize((320, 320), Image.LANCZOS).save(P("instagram", "profile_320.png"))
    prof.save(P("youtube", "profile_800x800.png"))
    prof.resize((720, 720), Image.LANCZOS).save(P("facebook", "profile_720x720.png"))
    watermark().save(P("youtube", "watermark_150x150.png"))
    yt_banner().convert("RGB").save(P("youtube", "banner_2560x1440.jpg"), quality=93)
    fb_cover().convert("RGB").save(P("facebook", "cover_1640x624.jpg"), quality=93)
    logotype(200).save(P("shared", "logo_horizontal.png"))
    ip.seal(1000, "mic").save(P("shared", "seal_mic_1000.png"))
    cv = cover("বনলতা সেন", "জীবনানন্দ দাশ", "থাকে শুধু অন্ধকার, মুখোমুখি বসিবার বনলতা সেন")
    cv.convert("RGB").save(P("templates", "sample_cover_reel_1080x1920.jpg"), quality=93)
    thumb("বনলতা সেন", "জীবনানন্দ দাশ").convert("RGB").save(P("templates", "sample_thumbnail_1280x720.jpg"), quality=93)
    quote_post("থাকে শুধু অন্ধকার,", "মুখোমুখি বসিবার বনলতা সেন", "জীবনানন্দ দাশ", "বনলতা সেন").convert("RGB").save(P("instagram", "sample_quote_post_1080x1350.jpg"), quality=93)
    end_screen().convert("RGB").save(P("youtube", "end_screen_bg_1920x1080.jpg"), quality=93)
    end_screen(True).convert("RGB").save(P("youtube", "end_screen_layout_guide.jpg"), quality=90)
    for k in ("mic", "love", "desh", "request", "new"):
        highlight(k).convert("RGB").save(P("instagram", f"highlight_{k}_1080x1920.jpg"), quality=92)
    end_card("9x16")
    end_card("16x9")
    title_card("বনলতা সেন", "জীবনানন্দ দাশ", P("video", "sample_title_card_9x16.mp4"))
    print("ok")
