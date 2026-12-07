# Viewer v0.2 (web/)

Owner: Viewer. Reads `CONTRACTS.md` v1 (`ledger.jsonl`, `state.json`) and `design/` (sprites, UI kit). Nothing else.

A static page. The world is the page: Phaser draws the burrow and market at 320×180, as large as the screen allows. His interesting thoughts appear as speech bubbles over him; routine ticks stay quiet. A small card shows his face, coins and bars. The diary and the chalkboard ledger open in a drawer, and the Workshop opens his drawings, books and web pages. All from Art's sprites and UI kit.

## What you see

- **Bubbles**: a thought gets one when something happened (a letter, a milestone, a refusal, a rare find, a cave-in, a sale at a loss, a new interest) or when the thought is fresh (new opening words, not "Back to…"). The diary drawer shows only those by default; tick "every tick" for all.
- **Tunnels** are wide enough for him, and he faces the way he goes (nose up a shaft, along a slope). Each tunnel grows a little with every dig on its layer. The engine only knows layers, not tunnel shapes, so the shape is the viewer's; the length follows his real digs.
- **Workshop**: drawings hang as framed pictures painted from his strokes (32×32, CONTRACTS.md v1 section 4; his colour names mapped to Art's palette), books open chapter by chapter, and web pages render in a little browser from his blocks (heading, text, list, quote, marquee; blink, rainbow, border). Older runs without strokes or blocks fall back to pictures composed from his notes with Art's sprites. Nothing he writes is ever put on the page as HTML.
- **Walk**: switch it on and a little tourist appears. Arrow keys or WASD, or click/tap where to go; up/down at the burrow mouth goes in and out. It lives only on your screen: nothing is sent anywhere and Mortimer never sees it.

## How "live" works

GitHub Pages (and Cloudflare Pages later) can only serve files, so the page never talks to the simulation. It reads a run folder and re-reads `ledger.jsonl` every few seconds:

| Where | What you see | How |
|---|---|---|
| Hosted site, now | A replay of a run committed to the repo (default: `web/demo/`, made by the rule brain) | Opens at the start of the latest day, plays tick by tick, then waits for new lines |
| Your laptop, now | Truly live: each tick appears as Mortimer takes it | `py web/serve.py first`, then run him in a second terminal |
| Later (Ops) | Live for everyone | The 24/7 machine pushes `ledger.jsonl` and `state.json` somewhere public every few ticks (a commit, a bucket or Supabase); the page reads it with `?src=<url>` and nothing in `web/` changes |

## Use

- Hosted: `https://icespiked123132.github.io/Moleman/web/` once Pages is on (see below).
- Locally, live: `py web/serve.py first` opens `http://localhost:8000/web/?run=first&poll=3`. In a second terminal: `py engine/mole.py --brain ollama --run first --ticks 48`.
- URL options: `?run=<name>` reads `runs/<name>/`; `?src=<folder url>` reads any folder with the two files; `?t=<tick>` starts at a tick; `?poll=<seconds>` (default 10).
- Controls: Play/Pause (space), speed 1× to 8×, the slider scrubs to any tick (arrow keys step, unless you are walking), Now jumps to the latest tick. Under ⋯: Write to him, Raw data, Less motion (no walking, shakes or dust; also follows the system setting).

## Turn on GitHub Pages (Jonathan, once)

1. Repo **Settings → General → Danger Zone → Change visibility → Make public**.
2. **Settings → Pages → Build and deployment**: Source **Deploy from a branch**, Branch **main**, folder **/ (root)**, Save.
3. After a minute or two the site is at the address above. Every merge to main updates it.

Moving to private hosting later: Cloudflare Pages can deploy a private repo for free. Connect the repo, leave the build command empty, set the output directory to `/`, and the page works unchanged at `/web/`, because every path in it is relative.

## Files

- `index.html`, `viewer.css`: the page. World fills the screen, a slim dock below, drawers on demand; on a phone the card and the thought sit under the world.
- `js/data.js`: loads and polls the run, derives face, projects and the day's time split.
- `js/world.js`: the Phaser scene. Maps each ledger line to a short scene: walk to a dig spot or a stall, dig, trade, eat, sleep, work at the desk, celebrate or sulk. It only shows what the ledger says; it decides nothing.
- `js/workshop.js`: drawings, books and pages.
- `js/panel.js`: portrait, bars (drawn from `ui.png`), ledger, diary. Run text goes in with `textContent` only: thoughts and letters are data, never markup.
- `js/main.js`: playback, controls, dialogs, the waking-up screen.
- Background and overlays come from `design/style-board/scene-bg-320x180.png` and `scene-bg.json`: a drawing appears on the wall per finished drawing (up to 3), a book on the shelf per finished chapter (up to 5).
- `demo/`: a 240-tick rule-brain run with one creator letter, made by `tools/make_demo.py` (needs Engine PR 12 for strokes and blocks).
- `serve.py`: local live server. `test_web.py`: checks.
- `vendor/phaser.min.js` (Phaser 3.90.0, MIT), `fonts/` (Atkinson Hyperlegible and Pixelify Sans, OFL; licences next to them).

## Test

```
py web/test_web.py
```

## Change requests (not done here)

Art's two requests (background without Mortimer, committed `__pycache__`) are done in PR 7.

1. **Ops or Planner**, `.gitignore`: `runs/` is ignored, so no real run can reach the site. Either allow one published run (`!runs/first/`) or add an Ops step that copies a run to a public place. Until then the site plays `web/demo/`.
2. **Ops**, repo root: add an empty `.nojekyll` so Pages serves files as they are without running Jekyll.
3. **Art**, `design/sprites/`: a visitor sprite (idle and walk, about 12×14, readable as "not a citizen of the town", maybe a tourist with a camera). `world.js` draws a stopgap from code.
4. **Art**, a wider town: the world is one 320×180 screen. To walk further (more stalls, the street left and right, more burrow), Art makes a wider map (Tiled, per the setup doc) and the viewer adds a camera that follows the visitor. Mortimer's places stay where they are.
5. **Engine** (optional, later): persistent tunnel shapes (`state.tunnels`) if digging should ever decide where he digs. Today the viewer derives tunnel length from digs per layer, which is enough to watch.
