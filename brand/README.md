# Poetic Echo — brand

**Current: v4 "Mono Acid · Poster" (chosen by Sristy, Dec 6 2026).** Files in `v4/`.
It applies to Instagram (@poeticecho.sristy) now and to every future YouTube and Facebook video.
Retired: v1 (rings, gold on navy), v2 "Line & Wash" (files in this folder's root), v3 "Ink & Seal: Midnight Print" (`v3/`, superseded the same day). The YouTube banner and Facebook cover still use v3 until they're redone in v4. `audio/` (signature motif) is still current.

## v4 tokens
| Token | Hex | Use |
|---|---|---|
| Black | #0C0C0C | Ground, lightly grained |
| White | #F2F2F2 | Titles, the poster portrait's highlights |
| Grey | #5A5A5A | Poster mid tone (graphics only, never text) |
| Silver | #A5A5A5 | Secondary text, credit line (8.3:1 on black) |
| Acid | #D6FF3B | The accent: name band, poet name, meter, quote tiles, icons (17:1 on black) |

- **Portrait:** Sristy's photo as a flat 3-tone poster (black / grey / white), right edge fading to black. Source: `v4/tools/portrait_crop.png`.
- **Logo:** the acid band with **POETIC ECHO** in black Space Grotesk Bold. Profile picture = poster portrait with the band across it.
- **Type:** Anek Bangla Condensed (wght 750, wdth 75) for Bangla titles · Hind Siliguri for Bangla body · Space Grotesk for Latin.
- **Motion:** slow 6% push-in on the portrait, a voice-reactive acid meter under the poet name, end card where the band wipes in (1.5 s, motif_end). No particles, glows or waveforms.
- **Rules:** no "পর্ব"; in-copyright poems get title, poet and credit only (no lines on screen or in captions); text inside the central 1080×1440 on 9:16, bottom 320 px clear.

## v4 files
| Path | Contents |
|---|---|
| `v4/instagram/` | profile_picture_1080.png · highlight covers (আবৃত্তি, প্রেম, দেশ, অনুরোধ, নতুন) |
| `v4/templates/` | quote post 1080×1350 · "নতুন কবিতা" story 1080×1920 · sample thumbnail 1280×720 |
| `v4/tools/brand_v4.py` | profile(), highlight_cover(), cover(), thumb(), quote_post(), story_new(), reel(audio_wav, title, poet, out), end_card() |
| `<poem>/reel_v4.mp4`, `<poem>/cover_v4.jpg` | Remade full reels (original audio, new visuals): mone-thakbe, akashlina, keu-kotha-rakheni |

```
PE_FONTS=brand/v4/fonts PE_AUDIO=brand/audio python3 -c "import sys; sys.path.insert(0,'brand/v4/tools'); import brand_v4 as b; b.reel('poem.wav','বনলতা সেন','জীবনানন্দ দাশ','reel.mp4'); b.cover('বনলতা সেন','জীবনানন্দ দাশ','cover.jpg')"
```
