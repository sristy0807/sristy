# Poetic Echo — brand

**Current: v3 "Ink & Seal: Midnight Print" (Dec 6 2026), chosen by Sristy.** Files in `v3/`. Overview: `v3/Poetic_Echo_channel_kit_v3.jpg`.
Retired: v1 (rings, gold on navy) and v2 "Line & Wash" (oat paper, terracotta sun); the files in this folder's root are v2, kept for history. `audio/` (signature motif) is still current.

## v3 tokens
| Token | Hex | Use |
|---|---|---|
| Midnight | #12161F | Ground (always lightly textured) |
| Ivory | #EDE6D6 | Print ink: portrait highlights, titles, line art, logotype |
| Slate | #59606E | Mid tone in the linocut (graphics only, too dark for text) |
| Crimson | #C2373A | The seal and graphics only (never text) |
| Vermilion text | #FF7A6B | All red text: poet name, credit/schedule lines (7.1:1 on midnight, AAA) |
| Silver text | #B8BDC8 | Secondary text, credit lines (9.6:1) |

- **Portrait:** Sristy's photo as a 3-tone linocut (ivory / slate / midnight) with brush-torn edges. Source crop: `v3/tools/portrait_crop.png`.
- **Seal:** hand-carved crimson square with a microphone (Seal D). No Bangla glyph.
- **Type:** Atma SemiBold (Bangla titles), Hind Siliguri (Bangla body), Spectral Light (Latin logotype "Poetic Echo").
- **Channel graphics show only the name** (portrait + seal + "Poetic Echo"): no tagline, no posting time (Sristy, Dec 6).

## v3 files
| Folder | Contents |
|---|---|
| `v3/shared/` | profile_picture_800.png, logo_horizontal.png, seal_mic_1000.png |
| `v3/youtube/` | profile_800x800, banner_2560x1440 (safe area 1546×423 centred), watermark_150x150, end_screen_bg_1920x1080, end_screen_layout_guide |
| `v3/facebook/` | profile_720x720, cover_1640x624 (content kept in the centre 1100 px for mobile) |
| `v3/instagram/` | profile_320, highlight covers (আবৃত্তি, প্রেম, দেশ, অনুরোধ, নতুন), sample quote post 1080×1350 |
| `v3/templates/` | sample Reel/Shorts cover 1080×1920, sample thumbnail 1280×720 |
| `v3/video/` | endcard_9x16.mp4, endcard_16x9.mp4 (seal stamps in, 1.5 s, motif_end), sample title card (2 s, motif_open) |
| `v3/tools/` | `brand_v3.py` (all templates), `ink_profile.py` (linocut, seal, brush) |

```
cd anywhere && python3 -c "import sys; sys.path.insert(0,'brand/v3/tools'); import brand_v3 as b; b.cover('বনলতা সেন','জীবনানন্দ দাশ', line='…', art='art.png').convert('RGB').save('cover.jpg')"
```
Output goes to `./build`. `line=` (a hook line) is for public-domain poems only. `art=` is a transparent PNG of the poem's illustration in ivory (and optionally crimson) on transparent background; without it a placeholder brush moon is used.
