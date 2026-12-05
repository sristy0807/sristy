# Poetic Echo — brand kit v2 "Line & Wash" (Dec 6 2026)

The theme comes from the channel's own covers (আকাশলীনা, কেউ কথা রাখেনি): oat paper, one continuous ink line, soft watercolour washes, a terracotta sun behind the art, bold Bangla title, terracotta rule. Every colour below was sampled from those covers. v1 (concentric rings, gold-on-navy) is retired.
Full rules: project doc `claude/producer-handbook.md`, section 2.

## Tokens
| Token | Hex | Use |
|---|---|---|
| Paper | #DFD8C8 | Background, always textured |
| Ink | #231F18 | Titles, line art, logo line |
| Ink 2 | #433B31 | Poet name |
| Muted | #564E43 | Credit line |
| Terracotta | #AF533D | Hook line, rule, follow prompt |
| Sun | #C17157 | The sun disc (signature, every piece) |
| Washes (one per poem) | blush #DEC2AC · periwinkle #ACBCDA · sage #B8C4A8 · ochre #D9B882 · mauve #C9AEC0 | Second watercolour wash in the illustration |

Type: Noto Sans Bengali Bold (title), Regular/Medium (poet, credit); Cormorant Garamond SemiBold, tracked capitals (the Latin logotype only).

## Logo
Sun setting on a river; the ripples below are its echo. `logo/mark.png`, `logo_horizontal_ink.png`, `logo_stacked_ink.png`, `profile_picture_800.jpg`.

## Files
| Folder | Contents |
|---|---|
| `audio/` | `motif_open.wav` (2.0 s), `motif_end.wav` (1.5 s). Original, from `tools/pe_motif.py` |
| `endcards/` | `endcard_9x16.mp4`, `endcard_16x9.mp4`: the line draws itself, the sun rises, logotype + credit + follow prompt |
| `fonts/` | Noto Sans/Serif Bengali, Cormorant Garamond, OFL licences |
| `tools/` | `pe_brand.py` (logo, cover, thumb, title card, end card) · `pe_motif.py` |
| `samples/` | আকাশলীনা and কেউ কথা রাখেনি re-set in the system (art cropped from the originals), বনলতা সেন without art (logo as art), title card |

```
python3 tools/pe_brand.py cover --title "বনলতা সেন" --poet "জীবনানন্দ দাশ" --line "…" --art art.png --wash ochre --out cover.jpg
python3 tools/pe_brand.py thumb --title … --poet … --art art.png --out thumb.jpg
python3 tools/pe_brand.py title --title … --poet … --art art.png --ratio 9x16 --out title.mp4
```
`--line` (hook line in terracotta) is for public-domain poems only. `--art` should be a transparent PNG of the poem's line illustration.
