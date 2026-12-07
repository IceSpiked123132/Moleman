# Mortimer style board v0.1

Status: **waiting for approval** of the palette and the light direction. No sprites get drawn until both are signed off, because changing either later means redrawing everything.

![Style board](style-board.png)

## 1. Light
- One key light from the **upper left**. On the surface it is the sun; underground it is the tunnel mouth. One sprite therefore works in every room.
- Highlights sit on top-left edges, shadows on bottom-right edges.
- Cast shadows fall 2 px right and 1 px down, one ramp step darker.
- Lamps, coins and glow add a dithered pool of light. They never flip the shading on characters.
- Light and shadow move one step along a ramp (see `palette.json`, `lighter` / `darker`), never jump to another hue.

## 2. Dithering
- Ordered 4×4 Bayer, only between two neighbours on the same ramp.
- Used for soil depth, sky, lamp glow and the sun.
- Never on characters, goods or text: they use flat clusters so they read at phone size.

## 3. Palette (24 colours)
Files: `palette.hex` (Lospec / Aseprite), `palette.gpl` (GIMP, Aseprite), `palette.json` (Viewer, with ramp tables).

| Ramp | Colours |
|---|---|
| neutral | ink `#1b1423`, paper `#f4ecd6` |
| deep | night `#2a2338`, deep slate `#3b3552`, stone `#5a5672`, fog `#8d8aa3` |
| soil | clay `#5e3a2e`, loam `#8c5234`, topsoil `#c07a42`, sand `#e6b876` |
| fur | fur dark `#43333f`, fur `#6e5662`, fur light `#a3878f`, nose pink `#ea8f9b` |
| accent | berry `#a8384a`, brick `#d9533b`, gold `#f0b13b`, lamp `#ffe48f` |
| green | moss `#3e6a3e`, leaf `#74a84e`, lime `#c2dc72` |
| sky | sky deep `#2f4f86`, sky `#5c8fca`, ice `#8fe0d4` |

The palette is original to this project (not taken from Lospec), so there is no licence to track.

## 4. Depth tells the risk
- Surface: bright and saturated.
- Layer 1: warm (sand, topsoil, loam), worms and roots.
- Layer 2: neutral (loam, clay), pebbles.
- Layer 3: cool and dark (deep slate, night), crystals, fossils, and ink cracks that appear before a cave-in.

## 5. Grid and type
- The world renders at **320 × 180** and scales by whole numbers only (×4 = 1280 × 720, ×6 = 1920 × 1080).
- Tiles 16 × 16. Mortimer fits a 28 × 22 frame, traders 24 × 32, goods icons 16 × 16. Flip sprites for left and right.
- Characters and goods get a 1 px ink outline. Terrain has none.
- In-world text: a pixel font, proposed **Pixelify Sans** (OFL). Panels and diary: **Atkinson Hyperlegible** (OFL), at least 16 px. The board shows a stand-in 3×5 font for signs and DejaVu Sans for notes, because the build machine could not download fonts.
- Ink on paper is 15.2:1. Mood is never colour alone: ears, brows, posture and an emote bubble (a coin when smug, the tiny violin when sulking).

## Regenerate
```
python design/tools/make_style_board.py
```
Draws everything from code, checks that every pixel is a palette colour, and writes the PNGs and palette files into this folder.
