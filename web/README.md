# Viewer v0.1 (web/)

Owner: Viewer. Reads `CONTRACTS.md` v1 (`ledger.jsonl`, `state.json`) and `design/` (sprites, UI kit). Nothing else.

A static page: Phaser draws the burrow and market at 320×180 (scaled by whole numbers), and HTML draws the panel, the chalkboard ledger, the diary notebook and the gallery from Art's UI kit.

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
- Controls: Play/Pause (space), speed 1× to 8×, the slider scrubs to any tick (arrow keys step), Now jumps to the latest tick, Less motion turns off walking, shakes and dust (also follows the system setting).

## Turn on GitHub Pages (Jonathan, once)

1. Merge Art's UI kit (PR 7) first, then this PR: the page loads `design/ui/tokens.css`.
2. Repo **Settings → General → Danger Zone → Change visibility → Make public**.
3. **Settings → Pages → Build and deployment**: Source **Deploy from a branch**, Branch **main**, folder **/ (root)**, Save.
4. After a minute or two the site is at the address above. Every merge to main updates it.

Moving to private hosting later: Cloudflare Pages can deploy a private repo for free. Connect the repo, leave the build command empty, set the output directory to `/`, and the page works unchanged at `/web/`, because every path in it is relative.

## Files

- `index.html`, `viewer.css`: the page. Layout follows `design/ui/mockup-desktop.png` and `mockup-phone.png` (side panel on desktop, bottom sheet with Diary / Ledger / Gallery tabs below 900 px).
- `js/data.js`: loads and polls the run, derives face, projects and the day's time split.
- `js/world.js`: the Phaser scene. Maps each ledger line to a short scene: walk to a dig spot or a stall, dig, trade, eat, sleep, work at the desk, celebrate or sulk. It only shows what the ledger says; it decides nothing.
- `js/panel.js`: portrait, bars (drawn from `ui.png`), ledger, diary, gallery. Run text goes in with `textContent` only: thoughts and letters are data, never markup.
- `js/main.js`: playback, controls, dialogs, the waking-up screen.
- `assets/scene-bg.png`: stopgap background, made by `tools/make_scene_bg.py` from Art's style-board scene with Mortimer left out.
- `demo/`: a 240-tick rule-brain run with one creator letter, made by `tools/make_demo.py`.
- `serve.py`: local live server. `test_web.py`: checks.
- `vendor/phaser.min.js` (Phaser 3.90.0, MIT), `fonts/` (Atkinson Hyperlegible and Pixelify Sans, OFL; licences next to them).

## Test

```
py web/test_web.py
```

## Change requests (not done here)

1. **Art**, `design/`: export the world background without Mortimer (`scene-bg-320x180.png`) from `make_style_board.py`, ideally with the gallery frames and books as separate overlays so the viewer can add them as he finishes drawings and chapters. Then `web/assets/scene-bg.png` goes away.
2. **Art**, `design/tools/__pycache__/`: `.pyc` files are committed; running the tools changes them. Remove them from git (`.gitignore` already lists them).
3. **Ops or Planner**, `.gitignore`: `runs/` is ignored, so no real run can reach the site. Either allow one published run (`!runs/first/`) or add an Ops step that copies a run to a public place. Until then the site plays `web/demo/`.
4. **Ops**, repo root: add an empty `.nojekyll` so Pages serves files as they are without running Jekyll.
