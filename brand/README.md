# Poetic Echo — brand kit v1 (Dec 5 2026)

Rules: project doc `claude/producer-handbook.md`, section 2.

| Folder | Contents |
|---|---|
| `audio/` | `motif_open.wav` (2.0 s, rising A4-E5-D5-A5, under the opening title) · `motif_end.wav` (1.5 s, falling mirror, under the end card). Original, synthesized by `tools/pe_motif.py`. Both −16 LUFS, peak −7 dBFS |
| `logo/` | `wordmark_gold.png`, `wordmark_ink.png`, `wordmark_paper.png` (transparent) |
| `endcards/` | `endcard_9x16.mp4`, `endcard_16x9.mp4` (1.5 s, with motif_end) |
| `fonts/` | Noto Serif Bengali, Noto Sans Bengali, Cormorant Garamond (+ italic), OFL licences |
| `tools/` | `pe_brand.py` (cover, thumb, title card, end card, wordmark) · `pe_motif.py` |
| `samples/` | বনলতা সেন cover, thumbnail and title card; ফেরীঅলা cover (in-copyright layout) |

Palette: ink #1B1B2F · paper #F3EBDD · gold #C9A227. Mood colours: dusk #2F5D62 · rose #B5525C · indigo #3B4C8C · ochre #B7791F · forest #3F6B3A · plum #6B3E75 · flag #006A4E.

```
python3 tools/pe_brand.py cover --title "বনলতা সেন" --poet "জীবনানন্দ দাশ" --mood dusk --line "…" --art art.png --out cover.jpg
python3 tools/pe_brand.py thumb --title … --poet … --mood … --out thumb.jpg
python3 tools/pe_brand.py title --title … --poet … --mood … --ratio 9x16 --out title.mp4
```
`--line` (a hook line on the cover) is for public-domain poems only. `--art` replaces the placeholder circle with the poem's illustration.
