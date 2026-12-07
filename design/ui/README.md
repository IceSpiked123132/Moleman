# UI kit v0.1 and screen mockups

For the Viewer (web, GitHub Pages). Everything here is web-ready: plain PNGs at 1x plus CSS.

![desktop](mockup-desktop.png)

## Use
```html
<link rel="stylesheet" href="design/ui/tokens.css">
<div class="ui-panel">…</div>          <!-- dark side panel / bottom sheet -->
<div class="ui-chalkboard">…</div>     <!-- the ledger -->
<div class="ui-notebook">…</div>       <!-- the diary, one line of text per ruled line -->
<button class="ui-button">Gallery</button>
```
- Pieces are 24×24 9-slice PNGs with an 8 px slice, drawn with CSS `border-image` at `--ui-scale` (whole numbers: 2 on phones, 3 or 4 on desktop). Keep `image-rendering: pixelated`.
- Textures repeat as backgrounds: `notebook-rule.png` (8×8, line-height = 8 px × scale) and `chalk-dust.png`.
- Ledger kind chips: `tag-market` (gold), `tag-workshop` (sky), `tag-care` (leaf). Each row also says what happened in words, so colour is never the only signal.
- Colours, fonts, sizes and spacing are in `tokens.css` (custom properties) and `tokens.json`.
- Fonts: Pixelify Sans for in-world and chalk text, Atkinson Hyperlegible for panels and the diary (both OFL, Google Fonts). The mockups use DejaVu as a stand-in.

## Layout
**Desktop (1920×1080, `mockup-desktop.png`)**: world at 320×180 ×4 top left, the chalkboard ledger under it, and a side panel on the right with portrait (face follows his top feeling), coins and current project, five stat bars, the diary notebook, and buttons for Gallery, Write to him and Raw data.

**Phone (390×844 logical, `mockup-phone.png` at 3×)**: world at 1× logical (320 wide) on top, then a bottom sheet with portrait, the five bars, tabs for Diary / Ledger / Gallery, and the active tab.

Data comes from `runs/<name>/state.json` and `ledger.jsonl` (CONTRACTS.md v1): `energy`, `fullness`, `feelings.{joy,calm,wonder}`, `mood`, `coins`, `projects`, and ledger `tick`, `kind`, `result`, `thought`.
Face choice: hungry (fullness < 30), rattled (calm < 30), flat (wonder < 20), else the highest feeling ≥ 60, else idle. See `design/sprites/feelings.json` → `meta.show_when`.

Motion: every effect under 1 s; with `prefers-reduced-motion`, no shake and no coin pops.

Regenerate: `python design/tools/make_ui_kit.py`
