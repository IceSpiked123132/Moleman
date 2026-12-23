# Status

Append a note at the end of each chat: done, files changed, open questions, next step.

## Where stage 2 stands (7 Dec 2026, after PRs 1 to 15)

| # | Delivery | Owner | State |
|---|---|---|---|
| 1 | CONTRACTS.md v1, with stage 2 fields | Engine | Delivered, PR 4 (plus additions in PRs 10 and 12) |
| 2 | mole.py split into engine/ and brain/ | Engine | Delivered, PR 4 |
| 3 | Drivers: energy, fullness, joy, calm, wonder, mood, boredom | Engine | Delivered, PR 4 |
| 4 | Workshop: write, draw, build_page, read, projects | Engine | Delivered, PRs 4 and 12 |
| 5 | Split report `engine/split.py` | Engine | Delivered, PR 4. "Balance varies" row missing (Review CR-E1) |
| 6 | Prompt v2, voice, checks, tuned on a local model | Brain | Delivered, PRs 2, 9 and 11 |
| 7 | Creator message intake | Engine and Brain | Delivered, PR 4 (inbox) and PR 2 (prompt) |
| 8 | Gate run and review | Review | Heuristic review done, PR 15. **Local model gate run pending on Jonathan's laptop** |
| 9 | Gate decision | Planner | Waiting on 8 |

Outside the gate: Art delivered the style board, sprites, feelings, UI kit and town map (PRs 3, 7, 14). Viewer delivered v0.1 and v0.2 of the live page (PRs 8, 13).

Test commands:
- Smoke: `py engine/mole.py --brain heuristic --ticks 240`
- Engine: `py -m unittest discover -s engine`
- Brain: `py -m unittest discover -s brain -t .`
- Viewer: `py web/test_web.py`
- Gate: `py engine/mole.py --brain ollama --ticks 120 --run gate2 --fresh` then `py engine/split.py runs/gate2`

Open for Jonathan: run the gate on the local model and share `runs/gate2`; economy difficulty (gentle climb or real struggle, Review CR-E2); update the scope's stage 2 line (local model, fullness and feelings); how real runs reach the public site (`runs/` is gitignored, Viewer CR 1).

## 2026-12-07 Planner: stage 2 plan

- Done: stage 2 broken into ordered deliveries per role, gate made measurable, first-run diary analysed.
- Files changed: `docs/STAGE2_PLAN.md`, `docs/DECISIONS.md`, `docs/STATUS.md`.
- Open questions: 9, listed in `docs/STAGE2_PLAN.md` with a recommendation each. Questions 1 to 4 block Engine deliveries 3 and 4.
- Change request to Engine: add the stage 2 fields to CONTRACTS.md v1 (state, action, ledger), see the plan.
- Change request to Jonathan: update the scope's stage 2 line from "one free API key" to "a local model for now".
- Next step: Jonathan answers the open questions; Engine finishes contract v1, then splits mole.py.

## 2026-12-07 Planner: stage 2 questions 1 to 4 settled

- Done: Jonathan settled attention balance (random but balanced), workshop actions with an incentive, boredom and mood. Plan and DECISIONS updated, gate gains a check that the split varies across days.
- Files changed: `docs/STAGE2_PLAN.md`, `docs/DECISIONS.md`, `docs/STATUS.md`.
- Open questions: 5 to 9 in the plan, none block Engine.
- Next step: Engine finishes contract v1, splits mole.py, then builds drivers (delivery 3) and the workshop (delivery 4).

## 2026-12-07 Planner: needs and feelings proposal

- Done: proposal for fullness (core) plus joy, calm and wonder (feelings) that average into mood, answering CR-6.
- Files changed: `docs/PROPOSAL_NEEDS_AND_FEELINGS.md`, `docs/STATUS.md`.
- Open questions: Jonathan approves all of it, fullness only, or neither. It changes the scope's stage 2 driver list.
- Next step: on approval, Engine adds it to the world and the contract, Brain to the prompt, Art the faces and bars.

## 2026-12-07 Planner: needs and feelings approved

- Done: Jonathan approved fullness plus joy, calm and wonder for stage 2. DECISIONS.md and the proposal updated.
- Change request to Engine: build it per `docs/PROPOSAL_NEEDS_AND_FEELINGS.md` (world, contract, heuristic brain), decide v1 or v2. Gate adds: eats at least once a day, rest is not the only energy source.
- Change request to Brain: feelings and hunger in the prompt as words. Change request to Art: faces for joy, calm, wonder and four bars.
- Change request to Jonathan: update the scope's stage 2 driver list.

## 2026-12-07 Engine: stage 2 world, CONTRACTS.md v1, brain split (PR 4)

- Done: CONTRACTS.md v1, mole.py split into engine/ and brain/, energy, fullness, feelings, boredom, workshop, options with previews, creator inbox, split report, tests. Needs and feelings built as a v1 amendment before merge.
- Files changed: `CONTRACTS.md`, `engine/{world,mole,heuristic,split,test_engine}.py`, `brain/{__init__,prompt,providers}.py`, `.gitignore`.
- Open questions: should project lines go into the gallery or the diary in stage 3?
- Next step: Brain prompt v2 against the options list.

## 2026-12-07 Brain: stage 2 voice, checks, providers and diary eval (PR 2)

- Done: voice rules, new system prompt, reply checks with one retry, provider-agnostic adapters (Ollama with a JSON schema), diary eval, 16 tests. Hunger and feelings shown in words.
- Files changed: `brain/{voice,prompt,checks,providers,eval_diary,test_brain}.py`, `brain/stage2-voice-and-decisions.md`.
- Open questions: none beyond the gate run.
- Next step: a real Ollama run on Jonathan's laptop, then `py brain/eval_diary.py runs/<name>`.

## 2026-12-07 Engine and Brain: `py` in usage text (PRs 5, 6)

- Done: command examples say `py` (Windows launcher), per Jonathan. Text only.

## 2026-12-07 Art: style board, sprites, feelings, traders, goods and tiles (PR 3)

- Done: style board v0.1 (24 colours, upper-left light), approved by Jonathan. Mortimer sprite sheet (12 states incl. eat), feelings faces, stat bars, traders, goods, tiles.
- Files changed: `design/style-board/*`, `design/sprites/*`, `design/tools/*`.
- Open questions: fonts proposed (Pixelify Sans, Atkinson Hyperlegible, both OFL).
- Next step: UI kit and mockups (done in PR 7).

## 2026-12-07 Art: UI kit v0.1 and mockups (PR 7)

- Done: 9-slice panels, chalkboard ledger, diary notebook, buttons, kind chips, `tokens.css`, desktop and phone mockups, world background without Mortimer, gallery and book overlays.
- Files changed: `design/ui/*`, `design/tools/make_ui_kit.py`, `design/style-board/scene-bg*`, `gallery-*`, `book-*`.
- Open questions: self-host the fonts or load them from Google Fonts.
- Next step: Viewer builds from `design/ui/README.md`.

## 2026-12-07 Viewer: live Mortimer page v0.1 (PR 8)

- Done: Phaser world, side panel, diary, chalkboard ledger, gallery, playback, polling, local live server (`py web/serve.py <run>`). Run text only via `textContent`.
- Files changed: `web/` only.
- Open questions: how a real run reaches the public site (`runs/` is gitignored); keep the repo public after testing; root `.nojekyll` (Ops).
- Next step: Jonathan turns on GitHub Pages.

## 2026-12-07 Brain: memory of facts, topic steering, food-first options (PR 9)

- Done: fixes from the first Ollama run on contract v1. Memory of facts not sentences, steer off traders, options grouped food and bed first, retries on copying and on not eating while hungry. 22 tests.
- Files changed: `brain/{memory,prompt,checks,providers}.py`, `brain/stage2-voice-and-decisions.md` section 8.
- Next step: Engine CR-8 to CR-11 (done in PR 10).

## 2026-12-07 Engine: Brain CR-8 to CR-11 (PR 10)

- Done: sell options keep 2 food back when peckish, losses say so and come last, 20 notes, observation no longer quotes his thoughts. Contract stays v1.
- Files changed: `engine/world.py`, `engine/test_engine.py`, `CONTRACTS.md`.

## 2026-12-07 Brain: drawings as shapes, pages as blocks (PR 11)

- Done: `brain/workshop.py` (32x32 canvas shapes, page blocks, sanitising), prompt shows his work so far, retries on empty or repeated workshop steps, steer off prices sooner. 26 tests.
- Files changed: `brain/{workshop,prompt,checks,providers,memory}.py`.
- Next step: Engine CR-12 and CR-13 (done in PR 12).

## 2026-12-07 Engine: drawings and pages as data, varied rule-brain workshop (PR 12)

- Done: `strokes` on draw and `block` on build_page, whitelisted; projects keep canvas and pages; `runs/<name>/projects/<id>.json`; varied rule-brain pieces. Contract stays v1 (section 4 added). 33 tests.
- Files changed: `engine/{world,rule_pieces,test_engine}.py`, `CONTRACTS.md`.

## 2026-12-07 Art: wide walkable town map and visitor sprite (PR 14)

- Done: 960x180 town map (Tiled), 15 surface places with captions, visitor sprite.
- Files changed: `design/town/*`, `design/sprites/visitor.*`, `design/tools/make_town_map.py`, `design/tools/make_style_board.py`.
- Open questions: should Mortimer ever reach the new places (chest, rival burrow)? That would be an Engine change.

## 2026-12-07 Viewer: v0.2, world first (PR 13)

- Done: world fills the page, thought bubbles for interesting ticks, drawings, book and pages rendered from his data, tunnels that grow with digs, a visitor only you can see walking the whole town. 11 tests.
- Files changed: `web/` only.
- Open questions: real runs on the site (Ops); persistent tunnel shapes (Engine, optional).
- Next step: Jonathan publishes a model run to see real thoughts in bubbles.

## 2026-12-07 Review: stage 2 deliveries (PR 15)

- Done: smoke, engine (33), brain (26) and viewer (12) tests pass; heuristic split passes every printed gate check; a creator letter arrives as news once; viewer renders on desktop and phone.
- Files changed: `reviews/2026-12-07-stage2.md`, `reviews/2026-12-07-stage2/*.png`.
- Change requests: CR-E1 and CR-E2 (Engine), CR-V1 to CR-V4 (Viewer), CR-A1 (Art), CR-P1 (Planner, this update).
- Next step: Jonathan runs the Ollama gate run and the letter run; Review checks them; Planner decides the gate.

## 2026-12-07 Planner: STATUS.md caught up (Review CR-P1)

- Done: handoffs for PRs 2 to 15 added, and a "Where stage 2 stands" table at the top.
- Files changed: `docs/STATUS.md`.
- Open questions: economy difficulty (Review CR-E2), for Jonathan.
- Next step: the local model gate run.

## 2026-12-07 Planner: rent difficulty and soul proposal

- Done: Jonathan's call on economy difficulty recorded in DECISIONS.md (harder, rent must bite). Soul proposal written for stage 3.
- Files changed: `docs/DECISIONS.md`, `docs/PROPOSAL_SOUL.md`, `docs/STATUS.md`.
- Change request to Engine (`engine/world.py`): tune rent so the 10-day heuristic run ends with net worth 150 to 500, rent short at least once, no debt spiral. Keep the smoke test passing.
- Change request to Viewer or Engine: new drawings, pages and chapters no longer show in the gallery since PR 12/13 (Jonathan). Find which side dropped them.
- Soul approved by Jonathan as the first stage 3 delivery.
- Next step: Engine tunes rent; Jonathan runs the local model gate run after that.

## 2026-12-12 Viewer: market prices screen (Mole Street Exchange)

- Done: a big pixel screen on posts in town (between the town hall and Pip) cycles through the goods with price, day change and a 2-day line, plus a crawl of headlines; tap it, or the new Market button, for the Mole Street Exchange dialog: a row per good (ticker, sparkline, best price, change over a day), a big chart of every trader's price for the chosen good with his own deals as coins, a ticker tape (world events, his trades, a quip per good) and his portfolio at today's prices. Looking back cuts the newest prices off, so no spoilers.
- Files changed: `web/js/market.js` (new), `web/js/main.js`, `web/js/world.js`, `web/index.html`, `web/viewer.css`, `web/test_market.mjs` (new), `web/test_web.py`, `docs/STATUS.md`.
- Data: only `state.hist` (48 bid prices per trader:good, already in CONTRACTS v1) and ledger trade lines. No contract change.
- Change request to Engine (optional, file `engine/world.py`, CONTRACTS.md state `hist`): keep more than 48 ticks of `hist` (say 168, a week) so the charts can show longer trends; and consider a little daily price drift, because prices now only dip when he sells and creep back, which makes most lines flat.
- Test: `py web/test_web.py` (17 tests, OK).
- Next step: Jonathan looks at it on Pages after merge.

## 2026-12-12 Viewer: ready for visitors (launch fixes, How it works page, video mode, Moments)

- Done: first-visit card ("This is Mortimer", Find him / How he works / Just look; once per browser) and the rabbit sets off to find him on load; `web/how.html` "How Mortimer works" (loop, soul ladder, neighbours, market, rent, curio shelf, fine print) linked from a "?" door and the ⋯ menu; link previews (og/twitter tags, `web/share.png` 1200x630, `web/favicon.png`, made by `web/tools/make_share.py`); "Write to him" no longer shows strangers the creator's laptop command; polling revalidates with ETag (`cache: 'no-cache'`, no cache-buster) every 30 s instead of re-downloading the ledger every 10 s; "Mortimer is napping" sign when the newest ledger line is over an hour old; `?video=1` (no rabbit or panels, camera on Mortimer, big bubble, site watermark) and `?video=1&frame=9x16`; Journal tab "Moments" (clip-worthy bits from the ledger) with a 1080x1080 quote card to save or copy.
- Files changed: `index.html` (new, repo root: forwards to `web/`, relative so it works on a custom domain), `web/index.html`, `web/how.html`, `web/js/main.js`, `web/js/moments.js` (new), `web/js/data.js`, `web/js/world.js` (camOnMole), `web/viewer.css`, `web/share.png`, `web/favicon.png`, `web/tools/make_share.py`, `web/test_moments.mjs`, `web/test_web.py`, `docs/STATUS.md`.
- Address: https://mortimerthemole.com/ (custom domain, 12 Dec); og tags and the quote cards use it (video watermark: PR 67).
- Open questions: On phones, Mortimer at the market can sit under his bubble and the stall caption.
- Change requests: Ops (`ops/live.py` / `ops/publish.py`): publish a trimmed live ledger (say the last 3 days) plus totals, since it grows ~400 KB a day and every first visit loads it whole (viewer must then read dig and project totals from state). Brain/Engine: he asked Pip for 1.10x and was refused 4 times in 7 days with the same move; viewers will notice. Engine: the one-time benefactor letter is in state news, not the ledger's `world`, so Moments can't see it.
- Test: `py web/test_web.py` (19 tests, OK).
- Also: reads the sliding live window from Ops PR 62: polls ledger.jsonl by tick (a window moving forward is not a new life), then backfills older days from totals.full_ledger (ledger-all.jsonl) 3 s after the page opens, so tunnels, the workshop and Moments keep his whole life; HUD day counts from totals.first_ts. Test: web/test_window.mjs.
- Next step: Jonathan reviews the PR, then records the first video with `?video=1`.

## 2026-12-22 Art + Viewer: depth behind the street

- Done: the sky and far town are four layers that follow the camera more slowly than the street (sky with sun, drifting clouds, hills with a windmill and Mount Molehill, far rooftops with a church). Less motion: the town moves with the street and the clouds hold still.
- Files: `design/tools/make_parallax.py` (new), `design/world/parallax/*`, `design/tools/make_style_board.py` and `make_town_map.py` (a `backdrop=False` switch; their own output is unchanged), `web/js/world.js`, `web/test_web.py`.
- Test: `py web/test_web.py`. Redraw the layers: `py design/tools/make_parallax.py`.
- Next step: Jonathan looks at it on the live site and says what to push further.

## 2026-12-22 Art + Viewer: Magpie & Sons, the shop you can walk into

- Done: shopfront past TOWN LIMIT with goods and prices; a room your rabbit enters ("Go in" or E) and leaves by the door; glass case with what he wishes for, coin jar, Mrs. Magpie, Mortimer and Bram visiting; the top hat on his head once owned. All from `state.shop` (PR 119); without it nothing is shown.
- Files: `design/tools/make_shop.py`, `design/shop/*`, `web/js/shop.js` (new), `web/js/world.js`, `web/js/main.js`, `web/index.html`, `web/viewer.css`, `web/test_shop.mjs`, `web/test_web.py`.
- Test: `py web/test_web.py`.
- Open: the Freehold is only a "one day" sign; no furniture (reserved for the video).
- Next step: merge together with PR 119 after Jonathan has looked.

### Viewer: the shop is a real place
- Done: going into Magpie & Sons is now a walk through the door into its own map (no dialog). Same keys, tap-to-walk, camera and scale as outside; Mortimer, Bram and Mrs. Magpie are in it with bubbles; prices and captions are read by walking up; a ladder leads to her hoard. Leave by the door (walk, tap it, Up, Escape, or the phone's back button). `web/js/indoor.js` `ROOMS` takes further indoor places.
- Files changed: `web/js/{indoor,world,main,shop}.js`, `web/index.html`, `web/viewer.css`, `web/test_{indoor,web}`, `design/tools/make_shop.py`, `design/shop/`.
- Test: `py web/test_web.py`.
- Next step: Jonathan looks at the clip and decides on the merge.

## 2026-12-22 Art and Viewer: the Fossil Dig and the Deep Stream (PR 122)

- Done: the two deep places have rules (Engine: `bone`, `bottle`) and a new look Jonathan approved from stills. The skeleton is a giant ancestral mole that grows bone by bone from a chalk sketch; the stream has a spring, a waterfall, a lit grotto, glow-worms, a daily bottle and a shelf for the ones he keeps. Less motion holds all of it still.
- Files: `design/tools/make_beast.py`, `design/tools/make_deep.py` (writes `design/deep/`), `web/js/deep.js`, `web/js/deepview.js`, `web/js/levelart.js` (cave walls stamped into the level), `web/js/world.js`, `web/js/level.js`, tests; `engine/world.py`, `engine/mole.py`.
- Test: `py web/test_web.py`, `py -m unittest discover -s engine`.
- Change request to Engine: add to CONTRACTS.md the actions `bone` (op `sell`) and `bottle`, options `x1/x2/x3`, events `bone_set`, `skeleton_done`, `skeleton_sold`, `bottle_fetched`, news kinds `bottle` and `deep`, state `deep` and the runner-set `wall`.
- Next step: around 25 December, check in the live ledger whether he ever picks `x1` or `x3`. If not, make it more rewarding, never forced.

## 2026-12-22 Viewer: one book for his life, a new bar and new meters

- Done: "His life" (Diary, Works, Letters, Mind, Money) replaces the Journal, Workshop, Market and gallery windows; the bar has his card and four buttons; the five meters are corked glass tubes; the explainer page is now "Is he real?". Works that were wiped (their numbers were used again) no longer show.
- Files: `web/js/life.js`, `gauges.js`, `icons.js` (new), `web/js/{main,panel,data,world,workshop,market}.js`, `web/index.html`, `web/viewer.css`, `web/how.html`, `web/legal.html`, `web/README.md`, `web/test_life.mjs` (new), `web/test_web.py`.
- Test: `py web/test_web.py`.
- Next step: Jonathan looks and decides on the merge.

## 2026-12-22 Art and Viewer: Mortimer's new moves

- Done: 26 new moves (99 frames). He climbs ladders hand over hand, reads a real book, opens his post, fishes the bottle out, sets bones, haggles, holds up what he found, gets bonked by a cave-in, and fogs up the shop glass. Between ticks he has habits (`web/js/habits.js`). Filling an order now shows him walking to that trader, collecting post shows him at the post box, and a finished work gets a dance; none of these were shown before. Fixed: a walk that was called off by a jump in time went on moving him.
- Files: `design/tools/make_mortimer_moves.py`, `design/sprites/moves*` (new), `design/tools/make_mortimer_sprites.py` (option to take his spectacles off; the old sheet is unchanged), `web/js/habits.js`, `web/test_habits.mjs` (new), `web/js/{world,main,indoor}.js`, `web/test_web.py`, READMEs.
- Test: `py web/test_web.py`.
- Next step: Jonathan looks at the clip and decides on the merge.

## 2026-12-22 Art + Viewer: the upper world, lifted to the deep's level
- Done: the street, his home, the top tunnels and the whole middle layer repainted (palette only, light from the upper left, soil kept as it was plus buried odds and ends). Middle layer now has the Old Root, the Mole Street line (one train, never opened) and a mushroom cellar; the abandoned burrow has a conspiracy board. Traders stand behind their counters; windows and lamps light up at night. No change to the level map, collisions or the engine.
- Files: `design/tools/make_upper.py` -> `design/upper/`; `design/tools/make_street.py` -> `design/world/parallax/{street,counters,lights}.png`; `design/tools/make_parallax.py`; `web/js/{levelart,world,level,upperview}.js`; `web/test_web.py`.
- Test: `py web/test_web.py`.
- Open: the Christmas look (PR 116) hangs its wreaths and lights on the old house fronts and needs its positions moved. His bed, desk and shelf are the same ones, drawn better; no new furniture.
- Next: Jonathan's word on the look.

## 2026-12-22 Viewer: a new letter window, our own stickers, a smaller book on phones

- Done: "Write to him" looks like "His life" (leather, paper, ribbons "Write" and "Yours"). The 16 gift emoji are now pixel stickers in our palette, also on letters already sent (the ids did not change). Every postcard has a stamp with his face. On phones "His life" uses smaller text and tighter rows, so more fits in one view.
- Files: `web/js/{icons,letters,life,main}.js`, `web/index.html`, `web/viewer.css`, `web/test_letters.mjs`, `web/README.md`.
- Test: `py web/test_web.py`.
- Open: the share card still has the old purple look.
- Next step: Jonathan looks and decides on the merge.

## 2026-12-22 Art + Viewer: a calmer background, the drain is back, a steady curio shelf
- Done: everything behind the figures is quieter: soil and back walls mixed with a neutral umber, the sky, hills and far houses seen through haze, his wallpaper almost plain. People, stalls, signs, lamps and furniture keep their full colours. The old drain (lost by accident when the street got its depth) is back as a bigger cast-iron one with a valve, a sock for a bandage and a drip. The curios on his shelf and on the WANTED note were 16 px pictures shrunk to 10 and 8; they are now drawn at 10 px.
- How: `design/tools/quiet.py` holds the quiet colours and how far they go (CALM 1 = softer, 2 = quiet). `make_upper.py` writes them to `upper.json` ("soft"), where `web/js/levelart.js` reads them. After changing them run `make_upper.py` and `make_parallax.py`.
- Files: `design/tools/{quiet,make_upper,make_parallax}.py`, `design/upper/`, `design/world/parallax/`, `web/js/{levelart,world,level,upperview}.js`, `web/test_web.py`.
- Test: `py web/test_web.py`.
- Decided: Jonathan picked 1, softer (the default in quiet.py).

## 2026-12-23 Ops: Mortimer on X, switched off
- Done: up to four times a day he can post his best recent diary thought on X, in his own words, without a model call. Off until the repo variable `X_POSTING` is `on` and four `X_*` secrets exist. He never replies or mentions anyone, and nothing near or about a letter goes out.
- Files: `ops/tweets.py`, `ops/test_tweets.py`, `ops/TWEETS.md`, `ops/README.md`, `.github/workflows/mortimer.yml`.
- Test: `py -m unittest discover -s ops -t .`
- Open: Jonathan makes the X account, the app and the credit (steps in `ops/TWEETS.md`). Real sending is untested until then.
- Next step: Jonathan reads the week of samples and decides.

## 2026-12-23 Viewer: talking to the neighbours, redesigned
- Done: a paper sign with a T key (a speech bubble to tap on phones) over whoever your rabbit stands by, and the same sign on the shop door. Talking opens a leather and paper box at the foot of the world: their picture at their own stall, their mood, their words letter by letter, and things to ask (What's new? Any gossip? Need anything? And Mortimer?). They greet the rabbit as a rabbit; lines written for Mortimer are quoted. Walking off, Esc or the cross ends it. Works for Pip, Bram, Madame Vole and Mrs. Magpie. No model calls.
- Keys: T starts and goes on, 1 to 4 ask, Esc says goodbye.
- Files: `web/js/{talk,main,world,icons}.js`, `web/index.html`, `web/viewer.css`, `web/how.html`, `web/test_talk.mjs`, `web/test_web.py`, `web/README.md`.
- Test: `py web/test_web.py`.
- Open: while Bram has his eye on something in the shop (`state.shop.rival`), `inShop()` keeps him there all the time, so his own stall stands empty until the rival date. Not changed here.
- Next step: Jonathan looks and decides on the merge.

## 2026-12-23 Viewer: Bram walks between his stall and the shop
- Done: Bram no longer stands in the shop for days. He walks along the street to Magpie & Sons and back every 4 minutes: half the time away while he has his eye on something, a quarter otherwise. You can stop him for a chat anywhere on the way. When Mortimer comes to trade he hurries back, and the deal waits for him (about 4 s at most).
- Files: `web/js/{errand,world,indoor}.js`, `web/test_errand.mjs`, `web/test_web.py`, `web/README.md`.
- Test: `py web/test_web.py`.
- Open: none. Looks only, no rules or prices changed.
- Next step: Jonathan decides on the merge.
