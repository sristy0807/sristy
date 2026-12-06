"""Poetic Echo brand v4 "Mono Acid · Poster" (chosen by Sristy, Dec 6 2026).

Black, white and one acid lime. Sristy's photo as a flat 3-tone poster portrait.
Type: Anek Bangla Condensed (titles), Hind Siliguri (body), Space Grotesk (Latin logotype).
"""
import math
import os
import subprocess
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.environ.get("PE_FONTS", os.path.join(HERE, "..", "fonts"))
PORTRAIT = os.environ.get("PE_PORTRAIT", os.path.join(HERE, "portrait_crop.png"))
AUDIO = os.environ.get("PE_AUDIO", os.path.join(HERE, "..", "..", "audio"))

BLACK = (12, 12, 12)       # #0C0C0C ground
WHITE = (242, 242, 242)    # #F2F2F2 titles, print
GREY = (90, 90, 90)        # #5A5A5A poster mid tone (graphics only)
SILVER = (165, 165, 165)   # #A5A5A5 secondary text (8.3:1 on black)
ACID = (214, 255, 59)      # #D6FF3B accent, bands, quote tiles, poet name (17:1 on black)
CREDIT = "আবৃত্তি: Sristy"


def F(kind, size):
    spec = {"title": ("AnekBangla[wdth,wght].ttf", 750, 75), "title_w": ("AnekBangla[wdth,wght].ttf", 700, 100),
            "body": ("HindSiliguri-Regular.ttf", None, None), "body_b": ("HindSiliguri-SemiBold.ttf", None, None),
            "latin": ("SpaceGrotesk[wght].ttf", 700, None), "latin_m": ("SpaceGrotesk[wght].ttf", 500, None)}[kind]
    f = ImageFont.truetype(os.path.join(FONTS, spec[0]), size, layout_engine=ImageFont.Layout.RAQM)
    try:
        vals = []
        for ax in f.get_variation_axes():
            nm = (ax["name"] if isinstance(ax["name"], str) else ax["name"].decode()).lower()
            vals.append(spec[1] if nm.startswith("weight") and spec[1] else spec[2] if nm.startswith("width") and spec[2] else ax["default"])
        f.set_variation_by_axes(vals)
    except Exception:
        pass
    return f


def measure(d, s, f, track=0):
    if track:
        ws = [d.textbbox((0, 0), ch, font=f)[2] for ch in s]
        return sum(ws) + track * (len(s) - 1), d.textbbox((0, 0), "A", font=f)[3], (0, 0, 0, 0)
    b = d.textbbox((0, 0), s, font=f, language="bn")
    return b[2] - b[0], b[3] - b[1], b


def put(d, s, f, x, y, fill, align="l", track=0):
    w, h, b = measure(d, s, f, track)
    px = {"l": x, "c": x - w / 2, "r": x - w}[align]
    if track:
        for ch in s:
            d.text((px, y), ch, font=f, fill=fill)
            px += d.textbbox((0, 0), ch, font=f)[2] + track
        return h
    d.text((px - b[0], y - b[1]), s, font=f, fill=fill, language="bn")
    return h


def fit_lines(d, s, kind, maxw, size, min_size=40):
    """Wrap by words; shrink until every line fits."""
    while True:
        f = F(kind, size)
        words, lines, cur = s.split(" "), [], ""
        for w_ in words:
            t = (cur + " " + w_).strip()
            if measure(d, t, f)[0] > maxw and cur:
                lines.append(cur)
                cur = w_
            else:
                cur = t
        lines.append(cur)
        if all(measure(d, ln, f)[0] <= maxw for ln in lines) or size <= min_size:
            return lines, f
        size -= 6


def grain(w, h, amt=5, seed=1):
    rng = np.random.default_rng(seed)
    n = rng.normal(0, amt, (h, w, 1))
    a = np.clip(np.array(BLACK, np.float32)[None, None] + n, 0, 255).astype(np.uint8)
    return Image.fromarray(np.repeat(a, 3, 2) if a.shape[2] == 1 else a).convert("RGBA")


def poster(w, h, box=(140, 182, 750, 845), fade_right=True):
    g = Image.open(PORTRAIT).convert("L").crop(box).resize((w, h), Image.LANCZOS)
    g = ImageOps.autocontrast(g, cutoff=2).filter(ImageFilter.MedianFilter(5))
    a = np.array(g, np.float32) / 255
    if fade_right:  # the white booth panel at the right edge sinks into black
        x = np.linspace(0, 1, w)[None, :]
        a = a * np.clip((0.97 - x) / 0.30, 0, 1) ** 1.3
    idx = np.clip((a * 3).astype(int), 0, 2)
    o = np.array([BLACK, GREY, WHITE], np.float32)[idx]
    return Image.fromarray(o.astype(np.uint8)).filter(ImageFilter.GaussianBlur(.6)).convert("RGBA")


def fade_bottom(img, px):
    a = np.array(img).astype(np.float32)
    h = a.shape[0]
    ramp = np.ones(h, np.float32)
    ramp[h - px:] = np.linspace(1, 0, px) ** 1.5
    a[..., :3] = a[..., :3] * ramp[:, None, None] + np.array(BLACK, np.float32) * (1 - ramp[:, None, None])
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def circle(img):
    m = Image.new("L", img.size, 0)
    ImageDraw.Draw(m).ellipse([0, 0, img.width - 1, img.height - 1], fill=255)
    o = Image.new("RGBA", img.size, (0, 0, 0, 0))
    o.paste(img, (0, 0), m)
    return o


# ---------------- identity ----------------
def profile(s=1080):
    base = poster(s, s, box=(190, 160, 700, 670), fade_right=False)
    d = ImageDraw.Draw(base)
    d.rectangle([0, s * .68, s, s * .85], fill=ACID)
    f = F("latin", int(s * .105))
    w, h, _ = measure(d, "POETIC ECHO", f)
    bb = d.textbbox((0, 0), "POETIC ECHO", font=f)
    d.text(((s - (bb[2] - bb[0])) / 2 - bb[0], s * .765 - (bb[3] - bb[1]) / 2 - bb[1]), "POETIC ECHO", font=f, fill=BLACK)
    return circle(base)


def band_logo(h=120):
    """The lime band logotype used on covers and end cards."""
    f = F("latin", int(h * .62))
    tmp = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    bb = tmp.textbbox((0, 0), "POETIC ECHO", font=f)
    w = bb[2] - bb[0] + int(h * .7)
    img = Image.new("RGBA", (w, h), ACID + (255,))
    d = ImageDraw.Draw(img)
    d.text(((w - (bb[2] - bb[0])) / 2 - bb[0], (h - (bb[3] - bb[1])) / 2 - bb[1]), "POETIC ECHO", font=f, fill=BLACK)
    return img


def icon(kind, s, fg, bg):
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c, lw = s / 2, max(6, s // 22)
    if kind == "mic":
        d.rounded_rectangle([c - s * .11, c - s * .32, c + s * .11, c + s * .04], radius=s * .11, outline=fg, width=lw)
        d.arc([c - s * .21, c - s * .16, c + s * .21, c + s * .22], 0, 180, fill=fg, width=lw)
        d.line([(c, c + s * .22), (c, c + s * .34)], fill=fg, width=lw)
        d.line([(c - s * .13, c + s * .34), (c + s * .13, c + s * .34)], fill=fg, width=lw)
    elif kind == "love":
        d.ellipse([c - s * .27, c - s * .27, c + s * .27, c + s * .27], fill=fg)
        d.ellipse([c - s * .15, c - s * .35, c + s * .35, c + s * .15], fill=bg)
    elif kind == "desh":
        d.ellipse([c - s * .15, c - s * .33, c + s * .15, c - s * .03], fill=fg)
        for k, hw in enumerate((.32, .22, .12)):
            y = c + s * (.08 + k * .11)
            d.line([(c - s * hw, y), (c + s * hw, y)], fill=fg, width=lw)
    elif kind == "request":
        d.rectangle([c - s * .3, c - s * .2, c + s * .3, c + s * .2], outline=fg, width=lw)
        d.line([(c - s * .3, c - s * .2), (c, c + s * .04), (c + s * .3, c - s * .2)], fill=fg, width=lw, joint="curve")
    elif kind == "new":
        for a in (0, math.pi / 2):
            pts = []
            for k in range(4):
                ang = a + k * math.pi / 2
                pts += [(c + s * .34 * math.cos(ang), c + s * .34 * math.sin(ang)),
                        (c + s * .07 * math.cos(ang + math.pi / 4), c + s * .07 * math.sin(ang + math.pi / 4))]
            d.polygon(pts, fill=fg)
    return img


def highlight_cover(kind):
    W, H = 1080, 1920
    c = grain(W, H, 3)
    ic = icon(kind, 460, ACID, BLACK)
    c.alpha_composite(ic, ((W - 460) // 2, (H - 460) // 2))
    return c


# ---------------- per-poem graphics ----------------
def cover(title, poet, out=None, meter=0.55, text_only=False):
    """Reel / Shorts cover 1080x1920 (the 3:4 grid crop shows y 240..1680)."""
    W, H = 1080, 1920
    c = Image.new("RGBA", (W, H), (0, 0, 0, 0)) if text_only else grain(W, H, 4)
    if not text_only:
        por = fade_bottom(poster(W, 1180), 260)
        c.alpha_composite(por, (0, 0))
    d = ImageDraw.Draw(c)
    lines, f = fit_lines(d, title, "title", W - 120, 170)
    y = 1150
    for ln in lines:
        y += put(d, ln, f, 60, y, WHITE) + 22
    y += 16
    y += put(d, poet, F("body_b", 50), 60, y, ACID) + 40
    d.rectangle([60, y, W - 60, y + 6], fill=(40, 40, 40))
    d.rectangle([60, y, 60 + int((W - 120) * meter), y + 6], fill=ACID)
    y += 36
    put(d, CREDIT, F("body", 38), 60, y, SILVER)
    bl = band_logo(64)
    c.alpha_composite(bl, (W - 60 - bl.width, y - 8))
    if out:
        c.convert("RGB").save(out, quality=93)
    return c


def thumb(title, poet, out=None):
    W, H = 1280, 720
    c = grain(W, H, 4)
    por = poster(560, 720, box=(110, 168, 640, 850))
    c.alpha_composite(por, (0, 0))
    d = ImageDraw.Draw(c)
    lines, f = fit_lines(d, title, "title", 640, 170)
    y = 140
    for ln in lines:
        y += put(d, ln, f, 600, y, WHITE) + 18
    y += 20
    put(d, poet, F("body_b", 56), 604, y, ACID)
    bl = band_logo(66)
    c.alpha_composite(bl, (604, H - 66 - 60))
    if out:
        c.convert("RGB").save(out, quality=93)
    return c


def quote_post(text, poet, title, out=None):
    """1080x1350 feed post; public-domain lines only."""
    W, H = 1080, 1350
    c = Image.new("RGBA", (W, H), ACID + (255,))
    d = ImageDraw.Draw(c)
    lines, f = fit_lines(d, text, "title", W - 140, 108)
    y = 260
    for ln in lines:
        y += put(d, ln, f, 70, y, BLACK) + 30
    y += 40
    d.rectangle([70, y, 170, y + 10], fill=BLACK)
    put(d, f"{title} — {poet}", F("body_b", 44), 70, y + 50, BLACK)
    f2 = F("latin", 34)
    put(d, "POETIC ECHO", f2, 70, H - 110, BLACK, track=4)
    put(d, CREDIT, F("body", 34), W - 70, H - 112, BLACK, "r")
    if out:
        c.convert("RGB").save(out, quality=93)
    return c


def story_new(title, poet, out=None):
    """Story 1080x1920: 'new poem tonight' — keep text inside y 250..1650."""
    W, H = 1080, 1920
    c = grain(W, H, 4)
    por = fade_bottom(poster(W, 1300), 320)
    c.alpha_composite(por, (0, 0))
    d = ImageDraw.Draw(c)
    bl = band_logo(80)
    c.alpha_composite(bl, (60, 270))
    put(d, "নতুন কবিতা", F("title_w", 70), 60, 1250, ACID)
    lines, f = fit_lines(d, title, "title", W - 120, 160)
    y = 1350
    for ln in lines:
        y += put(d, ln, f, 60, y, WHITE) + 20
    put(d, poet, F("body_b", 48), 60, y + 20, SILVER)
    if out:
        c.convert("RGB").save(out, quality=93)
    return c


# ---------------- video ----------------
def _envelope(wav, fps, n_frames):
    import soundfile as sf
    x, sr = sf.read(wav, always_2d=True)
    x = x.mean(1)
    hop = sr / fps
    env = np.array([np.sqrt(np.mean(x[int(i * hop):int((i + 1) * hop)] ** 2) + 1e-12) for i in range(n_frames)])
    db = 20 * np.log10(env + 1e-9)
    v = np.clip((db + 42) / 30, 0, 1)
    out = np.zeros_like(v)
    a = 0.0
    for i, t in enumerate(v):  # fast attack, slow release
        a = t if t > a else a * 0.86 + t * 0.14
        out[i] = a
    return out


def end_card(out, ratio="9x16", dur=1.5, fps=25):
    W, H = (1080, 1920) if ratio == "9x16" else (1920, 1080)
    with tempfile.TemporaryDirectory() as td:
        base = grain(W, H, 4)
        bl = band_logo(150)
        for i in range(int(dur * fps)):
            t = i / fps
            fr = base.copy()
            p = min(1, t / .35)
            wv = max(2, int(bl.width * (1 - (1 - p) ** 3)))
            fr.alpha_composite(bl.crop((0, 0, wv, bl.height)), ((W - bl.width) // 2, H // 2 - 160))
            d = ImageDraw.Draw(fr)
            a = int(255 * min(1, max(0, (t - .4) / .4)))
            put(d, CREDIT, F("body_b", 52), W / 2, H // 2 + 40, WHITE + (a,), "c")
            put(d, "কবিতা ভালো লাগলে ফলো করুন", F("body", 42), W / 2, H // 2 + 120, ACID + (a,), "c")
            fr.convert("RGB").save(os.path.join(td, f"f{i:04d}.png"))
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-framerate", str(fps), "-i", os.path.join(td, "f%04d.png"),
                        "-i", os.path.join(AUDIO, "motif_end.wav"), "-af", f"apad,atrim=0:{dur}", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(fps), "-t", str(dur), out], check=True)


def reel(audio_wav, title, poet, out, fps=25):
    """9:16 reel: poster portrait with slow push-in, title block, voice-reactive acid meter, end card."""
    import soundfile as sf
    info = sf.info(audio_wav)
    dur = info.frames / info.samplerate
    n = int(dur * fps)
    W, H = 1080, 1920
    with tempfile.TemporaryDirectory() as td:
        # static layer: cover without the meter fill
        grain(W, H, 4).convert("RGB").save(os.path.join(td, "bg.png"))
        cover(title, poet, meter=0.0, text_only=True).save(os.path.join(td, "text.png"))
        por = fade_bottom(poster(W, 1180), 260)
        big = por.resize((int(W * 1.08), int(1180 * 1.08)), Image.LANCZOS)
        big.convert("RGB").save(os.path.join(td, "por.png"))
        # meter geometry: find it by re-running the layout
        d = ImageDraw.Draw(Image.new("RGBA", (W, H)))
        lines, f = fit_lines(d, title, "title", W - 120, 170)
        y = 1150
        for ln in lines:
            y += measure(d, ln, f)[1] + 22
        y += 16 + measure(d, poet, F("body_b", 50))[1] + 40
        meter_y = y
        env = _envelope(audio_wav, fps, n)
        # meter frames as raw video
        mh = 6
        raw = os.path.join(td, "meter.rgba")
        with open(raw, "wb") as fh:
            for i in range(n):
                fr = np.zeros((mh, W - 120, 4), np.uint8)
                fr[..., :3] = (40, 40, 40)
                fr[..., 3] = 255
                L = int((W - 120) * (0.04 + 0.96 * env[i]))
                fr[:, :L, :3] = ACID
                fh.write(fr.tobytes())
        body = os.path.join(td, "body.mp4")
        zoom = f"zoompan=z='1.0+0.06*on/{n}':x='(iw-iw/zoom)/2':y='(ih-ih/zoom)/3':d={n}:s={W}x1180:fps={fps}"
        fc = (f"[1:v]{zoom},format=rgba[p];"
              f"[0:v][p]overlay=0:0:shortest=1[a];"
              f"[a][2:v]overlay=0:0[b];"
              f"[b][3:v]overlay=60:{meter_y}[v]")
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                        "-loop", "1", "-framerate", str(fps), "-t", f"{dur:.3f}", "-i", os.path.join(td, "bg.png"),
                        "-loop", "1", "-framerate", str(fps), "-i", os.path.join(td, "por.png"),
                        "-loop", "1", "-framerate", str(fps), "-i", os.path.join(td, "text.png"),
                        "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W - 120}x{mh}", "-framerate", str(fps), "-i", raw,
                        "-i", audio_wav,
                        "-filter_complex", fc, "-map", "[v]", "-map", "4:a",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "-r", str(fps),
                        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-t", f"{dur:.3f}", body], check=True)
        ec = os.path.join(td, "end.mp4")
        end_card(ec, fps=fps)
        lst = os.path.join(td, "list.txt")
        open(lst, "w").write(f"file '{body}'\nfile '{ec}'\n")
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst,
                        "-c", "copy", "-movflags", "+faststart", out], check=True)
    return out
