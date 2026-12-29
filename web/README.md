# Viewer v0.3 (web/)

Owner: Viewer. Reads `CONTRACTS.md` v1 (`ledger.jsonl`, `state.json`) and `design/` (sprites, UI kit). Nothing else.

A static page. The world is the page: Phaser draws the burrow and market at a whole-number scale and fills the screen: a wider screen shows more of the town, a taller one more sky and bedrock (no dark bars). His interesting thoughts appear as speech bubbles over him; routine ticks stay quiet. The bar has his card (face, mood, coins, five meters) and four buttons: **His life**, Write to him, Find him and ⋯. Write to him is a letter in the same leather and paper: words on the left, a gift or a drawing on the right, and a ribbon for the letters this browser sent. Gifts are our own pixel stickers (`STICKERS` in `js/icons.js`, 16 by 16); a letter only stores the gift's id, so a redrawn sticker also shows on old letters. No emoji in the interface. All from Art's sprites and UI kit.

## What you see

- **His life** (`js/life.js`): one book beside the world (a sheet on a phone) with five ribbons. *Diary*: the good bits or every single move, with Share on the best lines. *Works*: what he is on now, then drawings, books and web pages. *Letters*, *Mind*, and *Money*: purse, rent, the jar, prices with the Mole Street Exchange graphs, and every coin in and out (`coinMoves`). It remembers the last ribbon (`moleman.journal`); arrow keys change ribbon, Esc goes back or closes. The camera keeps your rabbit in the part of the world you can still see.
- **The bar**: tap his card for what each meter means. The meters are corked glass tubes painted in whole pixels (`js/gauges.js`); the little icons are in `js/icons.js`. Under ⋯: Is he real? (`how.html`), share, coffee, small print, less motion.
- **Taken-back works**: his projects are numbered in order, so a number that starts over as something else means the works from there on were wiped; `projectsUpTo` drops them.
- **Bubbles**: a thought gets one when something happened (a letter, a milestone, a refusal, a rare find, a cave-in, a sale at a loss, a new interest) or when the thought is fresh (new opening words, not "Back to…"). A bubble holds the replay until it can be read (about 3 words a second, at least 6 s at 1×; faster speeds shorten it by the square root). The diary shows only those by default ("The good bits").
- **Logbook**: a live feed of what he says in full, newest first (no repeats), the time shown once per burst, the bubble-worthy ones edged in gold; click one to go to that moment. Each line shows the real time he said it, from the ledger field `ts` (ISO 8601) when the engine writes it, else his world clock (CR to Engine). It fades while your rabbit or Mortimer is under it.
- **Thought bubble**: only by his head while he is on screen; off screen his thoughts are in the logbook. Bubbles and captions keep their width near edges and slide or flip to stay off the logbook, map and HUD.
- **Workshop in the world**: the wall has three frames and the shelf five books. Each new drawing or chapter hops into the next frame or book with a note, so new work always shows. A finished piece counts even when that step had no note.
- **Tunnels** are wide enough for him, and he faces the way he goes (nose up a shaft, along a slope). Each tunnel grows a little with every dig on its layer. The engine only knows layers, not tunnel shapes, so the shape is the viewer's; the length follows his real digs.
- **Workshop**: drawings hang as framed pictures painted from his strokes (32×32, CONTRACTS.md v1 section 4; his colour names mapped to Art's palette), books open chapter by chapter, and web pages render in a little browser from his blocks (heading, text, list, quote, marquee; blink, rainbow, border). Each shelf has its own page, newest or oldest first. Older runs without strokes or blocks fall back to pictures composed from his notes with Art's sprites. Nothing he writes is ever put on the page as HTML.
- **Your rabbit**: Art's rabbit tourist is always in the world and the camera stays on it, a little ahead of where it faces. The underground is a platformer: arrow keys or WASD run, Space (or Up, or Z) jumps (hold it for a higher jump), Up and Down climb ladders and root ropes, Down drops through a plank. There are one-way planks and fossil bones to jump up through, a pool to swim in (tap Space to swim up), and a mushroom that throws you high. Click or tap anywhere and the rabbit makes its own way there. **Find Mortimer** walks it to him and keeps it with him until you take the keys again. On a touch screen a pad of buttons appears. Things you pass show a caption. It lives only on your screen: nothing is sent anywhere and Mortimer never sees it.
- **Secrets**: seven of them, behind false walls (look for a hairline crack), up plank stairs and at the bottom of the pool. A secret's room is soil until your rabbit walks in; then it opens, says what it is, and the counter by the map goes up. Found secrets are remembered in your browser only. Every plank, bone and ice step can be stood on and leads somewhere (checked by `test_physics_reach.mjs`).
- **Phones**: on-screen pad (◀ ▶ ▼ ▲ JUMP). Upright: world on top, map, logbook and dock below. On its side: the wide layout with one slim dock row, a closer camera (about 130 rows), the logbook folded and the pad over the world.
- **Mind** (a page of His life, Brain CR-18): his interests and the projects feeding them; beliefs, ideas, notions and lingering thoughts from `state.soul.entries`, each opening to how it grew (`arc`); his last nights; what he let go. From `state.json`, so it is his mind now. When a ledger line's `soul.changes` moves a thought up to an idea or a belief, that is his bubble ("New idea" / "New belief", with Art's lightbulb or stone). Each entry carries Art's stage icon (`design/sprites/mind.*`: wisp, cloud, lightbulb, stone). Diary rows show `soul.night`. **Neighbours** (CR-18 item 6, Brain PR 48): from `state.soul.regard`, one row per character with his feeling (`label`), a bar from -10 to 10, `why` and `deals`, and beside each trader what they think of him (`state.traders[id].mood`: cheerful, so-so, grumpy, not speaking). Fixture: `web/fixtures/soul/` (a 240-tick rule-brain run of `brain/soul_run.py`), open with `?src=fixtures/soul/`.
- **First visit**: one strip at the foot of the world (`#welcome`): who he is, that the words are AI-made, and one button, **Go to him**. It never covers him and goes after the first thing the visitor does (`moleman.welcome`).
- **One day count** (`js/days.js`): Day N is real days since his first line, everywhere. The engine's game days (about an hour each) are only looked up as the real moment they happened; the ledger is untouched. He counts game days himself, so the diary says so once, at the top.
- **His words on a phone** show in one place at a time: the bubble by his head. The logbook is a handle at the foot of the world (tap, or pull up); while he is off screen the handle carries his latest words.
- **Stats in the dock**: Puff, Belly, Smugness, Composure and Genius (the engine's energy, fullness, joy, calm and wonder; only the visitor's words differ, `STAT_NAMES` in `js/data.js`), each with its icon, a word for how it is (Winded, Stuffed, Smug…), a tube, and a tooltip on what moves it. A low one blinks. The word shows on wide screens, and always on the card you get by tapping his face.
- **Live pacing**: the engine writes a burst of ticks at once (6 an hour). The page lets them out one at a time, spread over the gap to the next burst (default 5 min: runs come every 20 min with 4 ticks; `?spread=<seconds>`, 0 = all at once), so he lives through the hour. The HUD says `LIVE · next in N min`; the logbook shows the time each tick was let out. Between ticks he keeps at his work (writing, drawing, sleeping) or potters about his rooms; that is looks only, never a ledger action. Plan follow-up steps (`plan: true`, Engine PR 35) get no second bubble. Test: `node web/test_pace.mjs`.
- **Habits** (`js/habits.js`): between ticks, every ten seconds or so, he does something on the spot that suits him: thinks or bins a page while writing, squints at a drawing, snores, polishes his spectacles, counts his coins, yawns when tired, dances when pleased and out of debt. Looks only, never a ledger action, and none with less motion on. Test: `node web/test_habits.mjs`.
- **Less motion** (in the ⋯ menu): the camera sits centred on the rabbit, no look-ahead.
- **Scale**: the world is shown at a whole-number scale with about 180 rows of it on screen (6× on a 1080p screen, 4× on 720p), so the rabbit and Mortimer read clearly. Phones show about 150 rows.
- **Minimap**: bottom left (under the world on phones): the whole level small, drawn from the same cells (a secret stays soil on it until found), with Art's markers for Mortimer, you and his home, and a frame for what the screen shows. Drag the frame to look around; let go and it snaps back to your rabbit. Click a spot to walk there; click Mortimer's marker to walk to him. When he is off screen, his thought bubble waits at the screen edge nearest him and says where he is.

## How "live" works

GitHub Pages (and Cloudflare Pages later) can only serve files, so the page never talks to the simulation. It reads a run folder and re-reads `ledger.jsonl` every few seconds:

| Where | What you see | How |
|---|---|---|
| Hosted site, now | A replay of a run committed to the repo (default: `web/demo/`, made by the rule brain) | Opens at the start of the latest day, plays tick by tick, then waits for new lines |
| Your laptop, now | Truly live: each tick appears as Mortimer takes it | `py web/serve.py first`, then run him in a second terminal |
| Later (Ops) | Live for everyone | The 24/7 machine pushes `ledger.jsonl` and `state.json` somewhere public every few ticks (a commit, a bucket or Supabase); the page reads it with `?src=<url>` and nothing in `web/` changes |

## Use

- Hosted: `https://mortimerthemole.com/` (custom domain; the root forwards to `web/`). With no `?run` or `?src` it opens the newest run Ops published (`ops/published/index.json` → `latest`), else `web/demo/`. `?run=demo` always shows the demo.
- Locally, live: `py web/serve.py first` opens `http://localhost:8000/web/?run=first&poll=3`. In a second terminal: `py engine/mole.py --brain ollama --run first --ticks 48`.
- URL options: `?run=<name>` reads `runs/<name>/`; `?src=<folder url>` reads any folder with the two files; `?t=<tick>` starts at a tick; `?poll=<seconds>` (default 10).
- Controls: arrow keys/WASD run and climb, Space jumps, Down drops through planks. **⏪ Rewind** (only with `?rewind=1`, for recording videos; R toggles it, also with `?video=1`) opens a bar with a slider over his whole life (older days come from ledger-all), ‹ › one thought at a time, « » a day at a time, his words at that moment, and the world as it was; time stops while you look. **Back to live** (or Esc) returns. **▶ Play** (P) plays on from that moment, H hides the bar while it plays, C moves the camera between Mortimer and your rabbit. Logbook clicks only expand a line. `?t=<tick>` opens at an older tick and plays up to now. Less motion (under ⋯; no shakes or dust) also follows the system setting. The raw data is linked at the foot of `how.html`.

## Turn on GitHub Pages (Jonathan, once)

1. Repo **Settings → General → Danger Zone → Change visibility → Make public**.
2. **Settings → Pages → Build and deployment**: Source **Deploy from a branch**, Branch **main**, folder **/ (root)**, Save.
3. After a minute or two the site is at the address above. Every merge to main updates it.

Moving to private hosting later: Cloudflare Pages can deploy a private repo for free. Connect the repo, leave the build command empty, set the output directory to `/`, and the page works unchanged at `/web/`, because every path in it is relative.

## Files

- `index.html`, `viewer.css`: the page. World fills the screen, the bar below, the book on demand.
- `js/data.js`: loads and polls the run, derives face, projects and the day's time split.
- `js/level.js`: **the underground level**, one character per 8×8 px cell (120×60), with a legend at the top: soil, open, planks, ladders, root ropes, false walls, bones, crystal blocks, the mushroom, water. Also Mortimer's places, his three dig faces, the secrets and the captions. Edit the map here; the tests replay it.
- `js/platform.js`: the rabbit's physics (gravity, jump with a little grace at edges, one-way planks, ladders, swimming, the mushroom) and the routes through the cells that Mortimer walks (he climbs ladders and steps over narrow holes, never jumps) and that your rabbit takes when it walks itself. No Phaser.
- `js/levelart.js`: paints the level the way Art paints the big world (`design/tools/make_underground.py`): Art's palette, soil bands with a 4×4 ordered dither, tunnels one or two steps darker than the soil, lit floors and shaded ceilings, lamps with dithered pools of light, his home's furniture, and the props. The street on top is Art's own pixels from `design/world/world-960x540.png`, and the drain pipe is cut from it too. Also the minimap.
- `js/world.js`: the Phaser scene. Maps each ledger line to a short scene: walk to a dig face or a stall, dig, trade, eat, sleep, work at the desk, celebrate or sulk. It only shows what the ledger says; it decides nothing. Each dig on a layer pushes that layer's tunnel a pixel further west past its dig face; the rabbit can follow him in.
- `js/workshop.js`: drawings, books and pages.
- `js/life.js`: the book, His life. `js/gauges.js`, `js/icons.js`: the meters and the icons.
- `js/errand.js`: Bram's walk between his stall and the shop, by the clock. Looks only.
- `js/talk.js`: talking to a neighbour: the box, their pictures, their set phrases, and the sign over their head. Their news comes from `state.folk`.
- `js/panel.js`: his card, the meters, the logbook, cards and small graphs the book uses. Run text goes in with `textContent` only: thoughts and letters are data, never markup.
- `js/main.js`: playback, controls, the touch pad, the minimap, dialogs, the waking-up screen.
- `demo/`: a 240-tick rule-brain run with one creator letter, made by `tools/make_demo.py`.
- `serve.py`: local live server. `test_web.py`: checks. `test_platform.mjs` and `test_physics_reach.mjs`: the level checks (below).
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
2. **Art** (optional): tiles for the platformer in `design/` (ladder, root rope, plank, bone, crystal block, mushroom, false-wall crack, water surface; 8×8 or 16×16), so the level can be drawn from Art's own sprites instead of `js/levelart.js`'s painting. The level's cells (`js/level.js`) stay as they are.

## The level and the tests

- The map is drawn 320 px to the left like the town, so his street coordinates do not change: Art's x is ours + 320.
- `test_platform.mjs` (run by `test_web.py` when node is there): the map's shape and legend; from the street your rabbit can reach every place it can stand and get back to the street from each one; every secret and dig face can be reached; Mortimer can walk from his home to every place he uses (street, stalls, bed, shelf, desk, each dig face) and back, before and after a lot of digging; and the physics basics (a full jump is about 4 cells, a tap is a hop, ladders up and down, walls stop you, planks drop you, the mushroom bounces, water floats).
- `test_physics_reach.mjs`: plays the level with the real physics, trying every simple move (walk, run-up jumps, short hops, climbing, dropping, swimming) from everywhere it gets to, and checks that every secret and dig face is reached and that the street can be reached again from everywhere. About a second.

## Christmas look (on until the date in christmas.json)
`web/christmas.json` holds the switch: `{"on": false, "until": "2027-01-06"}`. Set `"on": true` to show snow, fairy lights, wreaths and
a decorated tree to everyone; it switches itself off after `until`. Preview without switching on: add `?xmas=1` to the address
(`?xmas=0` forces it off). Code: `web/js/christmas.js`. "Less motion" freezes the snow and keeps the lights steady. No model calls.
