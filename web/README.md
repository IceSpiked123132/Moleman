# Viewer v0.2 (web/)

Owner: Viewer. Reads `CONTRACTS.md` v1 (`ledger.jsonl`, `state.json`) and `design/` (sprites, UI kit). Nothing else.

A static page. The world is the page: Phaser draws the burrow and market at a whole-number scale and fills the screen: a wider screen shows more of the town, a taller one more sky and bedrock (no dark bars). His interesting thoughts appear as speech bubbles over him; routine ticks stay quiet. A small card shows his face, coins and bars. The diary and the chalkboard ledger open in a drawer, and the Workshop opens his drawings, books and web pages. All from Art's sprites and UI kit.

## What you see

- **Bubbles**: a thought gets one when something happened (a letter, a milestone, a refusal, a rare find, a cave-in, a sale at a loss, a new interest) or when the thought is fresh (new opening words, not "Back to…"). A bubble holds the replay until it can be read (about 3 words a second, at least 6 s at 1×; faster speeds shorten it by the square root). The diary drawer shows only those by default; tick "every tick" for all.
- **Logbook**: a small panel in the corner of the world with his five best recent thoughts (no repeats, no refusals), newest first; click one to go to that moment. Under the world on phones.
- **Workshop in the world**: the wall has three frames and the shelf five books. Each new drawing or chapter hops into the next frame or book with a note, so new work always shows. A finished piece counts even when that step had no note.
- **Tunnels** are wide enough for him, and he faces the way he goes (nose up a shaft, along a slope). Each tunnel grows a little with every dig on its layer. The engine only knows layers, not tunnel shapes, so the shape is the viewer's; the length follows his real digs.
- **Workshop**: drawings hang as framed pictures painted from his strokes (32×32, CONTRACTS.md v1 section 4; his colour names mapped to Art's palette), books open chapter by chapter, and web pages render in a little browser from his blocks (heading, text, list, quote, marquee; blink, rainbow, border). Older runs without strokes or blocks fall back to pictures composed from his notes with Art's sprites. Nothing he writes is ever put on the page as HTML.
- **Your rabbit**: Art's rabbit tourist is always in the world and the camera stays on it. Arrow keys or WASD walk it along the street and every tunnel; at a fork it takes the branch that goes most the way of the keys, and along a corridor it follows the bends. Up or down where the tunnel has no way up or down heads for the nearest one, so holding up always brings it back to the street. Click or tap anywhere and it finds the way there (`js/walk.js`, a small path graph). Space, or tapping the rabbit, hops. **Find Mortimer** walks it to him and keeps it with him until you take the keys again. Things in the soil show Art's captions when you pass them. It lives only on your screen: nothing is sent anywhere and Mortimer never sees it.
- **Minimap**: bottom left (under the world on phones): Art's map of the whole world with markers for Mortimer, you and his home, and a frame for what the screen shows. Drag the frame to look around; let go and it snaps back to your rabbit. Click a spot to walk there; click Mortimer's marker to walk to him. When he is off screen, his thought bubble waits at the screen edge nearest him and says where he is.

## How "live" works

GitHub Pages (and Cloudflare Pages later) can only serve files, so the page never talks to the simulation. It reads a run folder and re-reads `ledger.jsonl` every few seconds:

| Where | What you see | How |
|---|---|---|
| Hosted site, now | A replay of a run committed to the repo (default: `web/demo/`, made by the rule brain) | Opens at the start of the latest day, plays tick by tick, then waits for new lines |
| Your laptop, now | Truly live: each tick appears as Mortimer takes it | `py web/serve.py first`, then run him in a second terminal |
| Later (Ops) | Live for everyone | The 24/7 machine pushes `ledger.jsonl` and `state.json` somewhere public every few ticks (a commit, a bucket or Supabase); the page reads it with `?src=<url>` and nothing in `web/` changes |

## Use

- Hosted: `https://icespiked123132.github.io/Moleman/web/` once Pages is on (see below). With no `?run` or `?src` it opens the newest run Ops published (`ops/published/index.json` → `latest`), else `web/demo/`. `?run=demo` always shows the demo.
- Locally, live: `py web/serve.py first` opens `http://localhost:8000/web/?run=first&poll=3`. In a second terminal: `py engine/mole.py --brain ollama --run first --ticks 48`.
- URL options: `?run=<name>` reads `runs/<name>/`; `?src=<folder url>` reads any folder with the two files; `?t=<tick>` starts at a tick; `?poll=<seconds>` (default 10).
- Controls: arrow keys/WASD walk, Space hops, P plays and pauses, [ and ] step a tick. Speed 1× to 8×, the slider scrubs to any tick, Now jumps to the latest tick. Under ⋯: Write to him, Raw data, Less motion (no shakes or dust; also follows the system setting).

## Turn on GitHub Pages (Jonathan, once)

1. Repo **Settings → General → Danger Zone → Change visibility → Make public**.
2. **Settings → Pages → Build and deployment**: Source **Deploy from a branch**, Branch **main**, folder **/ (root)**, Save.
3. After a minute or two the site is at the address above. Every merge to main updates it.

Moving to private hosting later: Cloudflare Pages can deploy a private repo for free. Connect the repo, leave the build command empty, set the output directory to `/`, and the page works unchanged at `/web/`, because every path in it is relative.

## Files

- `index.html`, `viewer.css`: the page. World fills the screen, a slim dock below, drawers on demand; on a phone the card and the thought sit under the world.
- `js/data.js`: loads and polls the run, derives face, projects and the day's time split.
- `js/world.js`: the Phaser scene. Maps each ledger line to a short scene: walk to a dig spot or a stall, dig, trade, eat, sleep, work at the desk, celebrate or sulk. It only shows what the ledger says; it decides nothing.
- `js/walk.js`: where the visitor can walk (street, burrow mouth, chamber floor, dug tunnels) as a small graph: arrow-key steering, click routing. No Phaser; tested by `test_walk.mjs`.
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

Ops's publishing (`ops/published/`) and `.nojekyll` cover the earlier requests 1 and 2 (Ops PR 17).

Art's visitor sprite and the wider town are done in PR 14.

1. **Engine** (optional, later): persistent tunnel shapes (`state.tunnels`) if digging should ever decide where he digs. Today the viewer derives tunnel length from digs per layer, which is enough to watch.
Art's big underground (`design/world/`, 960×540, from Art PR 25) is used as soon as its files are on the site; until then the page falls back to the 960×180 town.

## The big world (`design/world/`)

- The map is drawn 320 px to the left like the town, so his street coordinates do not change; Art's coordinates are used minus 320 in x.
- Mortimer and the visitor walk Art's `nav` graph (plus the street). Art's nav shares node ids; `js/walk.js` still joins nodes within 2 px and treats two lines over the same stretch as one. `test_walk.mjs` checks that every node can be reached from the street and back with the arrow keys alone, and that holding up from anywhere reaches the street.
- His places: `home.spots` (rest, desk, shelf), the stalls on the street, and `dig_faces`. Each dig on a layer pushes that tunnel one pixel further west past its face, drawn in the tunnel's own colours, and both walkers can use it.
- A long walk (to layer 3) is paced to take at most about 3.5 s at 1×.
- The camera follows your rabbit left and right and up and down, at about 270 rows tall so you see the tunnels around you. Mortimer walks on whatever the ledger says; you can be anywhere.
