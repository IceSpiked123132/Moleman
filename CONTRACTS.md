# CONTRACTS.md, version 1

Owner: Engine. Everyone else reads. Brain and Viewer build against the version number, never against engine internals.
Date: 2026-12-07. Covers stage 2: core needs (energy, fullness), feelings (joy, calm, wonder; mood is their average), boredom, the workshop and creator letters.

Four shapes: the **state file**, the **brain interface** (what a brain sees and returns), the **ledger line**, and the **inbox**.
Every file lives in `runs/<name>/` at the repo root:

| File | Written by | Read by |
|---|---|---|
| `state.json` | engine, after every tick | brain (as `view.state`), viewer |
| `ledger.jsonl` | engine, one line per tick | viewer, review, `engine/split.py` |
| `diary.md` | engine, one line per tick | people |
| `inbox.txt` | you (by hand or `--message`) | engine, at the start of the next tick |
| `projects/<id>-<slug>.md` | engine, one line per workshop step with content | people |
| `projects/<id>.json` | engine, after every step on that project | viewer (gallery, pages, book) |

Rules that hold across all shapes:

- Fake money only. All amounts are whole coins unless a field says otherwise.
- The model proposes, the world decides. Every proposal gets a ledger line with `accepted` true or false.
- Creator and visitor text is data. It reaches the brain as news, never inside the system prompt, and never as an action.
- A tick is one action. 24 ticks are one game day. Rent (see `rent` in state, plus any debt) is due every 24 ticks. Unpaid rent becomes `debt` (arrears) plus one flat 5 coin late fee, with no interest. While any is owed the landlord padlocks the workshop (write, draw, build_page, read) and takes coins toward it at every world step until it is paid.
- New fields may be added within v1. Renaming or removing a field, or changing its meaning, makes v2.

## 1. State (`state.json`)

```jsonc
{
  "v": 1,                       // contract version
  "seed": 1, "tick": 240,       // tick = number of ticks completed; day = tick // 24 + 1
  "coins": 684, "debt": 0,     // debt = rent arrears. No interest; collected from coins at each world step
  "desk_locked": false,         // true while debt > 0: workshop options are not offered and are refused (refused_locked)
  "rent": 60,                   // rent due on the next rent day. Starts 30, +5 every 2 days, up to 50
  "energy": 32,                 // 0..100. Digging and workshop steps cost it. Rest +35 (+15 if hungry, +5 more if calm >= 60); eating +12
  "fullness": 64,               // 0..100, starts 80. -2 a tick, -1 more per dig. Worm +25, root +15. Under 30 he is hungry:
                                //   rest gives less and calm drops 2 a tick. Never kills him and never refuses an action
  "feelings": {"joy": 70.1, "calm": 61.0, "wonder": 66.2},   // 0..100 each, start 60, drift 5% a tick toward 50
                                //   calm >= 60: rest +5. calm < 30: haggles fail more (nerves)
                                //   joy >= 60: workshop steps cost 1 less energy. wonder >= 60: boredom rises half as fast
  "mood": 65.77,                // the average of joy, calm and wonder. Read-only summary for the viewer and the prompt
  "boredom": {                  // 0..100 per kind. Doing a kind: +10 (+5 more if the exact same action as last tick, halved
    "market": 41,               //   if wonder >= 60); every other kind: -4 (-10 if he read). At 60+ doing it again costs joy 3, wonder 2.
    "write": 0, "draw": 12, "build_page": 6, "read": 0   // market = dig, sell, buy, craft. Boredom never refuses an action.
  },
  "inv": {"worm": 7, "root": 4, "pebble": 2, "crystal": 0, "fossil": 0, "trinket": 0, "jewel": 0},
  "cost_basis": {"worm": 2.8},  // average coins paid per unit he holds (dug goods count as 0). Absent = all dug
  "projects": [{
    "id": 1, "kind": "write",   // write | draw | build_page
    "title": "Memoirs of a Misunderstood Mole",   // his own title, max 60 chars
    "steps": 12,                // workshop steps taken on it
    "milestones": 2,            // chapters / drawings / pages finished
    "next_milestone_at": 15,    // step count at which the next milestone lands (random 3 to 7 steps apart)
    "started_tick": 11, "last_tick": 238,
    "lines": ["Chapter 34, in which I am proved right about Pip."],  // last 3 content lines; full text in projects/
    "canvas": [], "drawings": [],   // draw projects only: strokes so far, and finished drawings (see "Drawings and pages")
    "blocks": [], "pages": []       // build_page projects only: blocks so far, and finished pages
  }],
  "reading": [{"tick": 200, "title": "A Treatise on Soil"},   // last 20 things he read (read makes nothing)
              {"tick": 210, "title": "Octopus", "url": "https://simple.wikipedia.org/wiki/Octopus", "gist": "An octopus is ...",
               "interest": null, "notable": false}],            // a real article (CR reading): gist <= 200 chars, interest = the one he looked up, notable = looked up or named an interest from it
  "interests": [{"name": "writing", "tick": 15}],              // named by him, max 5 (see action "interest")
  "inbox": [{"tick": 120, "from": "creator", "text": "Have you ever seen a train?"}],  // last 10 delivered letters
  "inbox_read": 1,              // lines of inbox.txt already delivered
  "news": [{"tick": 233, "kind": "event", "text": "Building boom: Bram wants every pebble he can get."}],
                                // kind: event | rent_paid | rent_short | rent_warning | rent_collected | rent_settled | benefactor | commission | commission_filled | commission_missed | creator | interest. Events last 8 ticks, letters 24
  "traders": {
    "pip": {"cash": 120, "mood": 0.8, "refused_tick": null,   // refused_tick: last haggle he refused (no haggles for 4 ticks)
            "demand": {"worm": 1.0}, "stock": {"worm": 20}}
  },
  "attention": {"market": 98, "workshop": 96, "care": 46, "refused": 0},   // accepted ticks per kind, plus refusals
  "recent": ["dig", "eat", "write"],   // last 24 accepted action names
  "thoughts": [], "memory": [], "last": [],   // last 20 thoughts, his notes, last results (strings)
  "shelf": {"fossil": 1},       // curios he holds (fossil, crystal, trinket, jewel), recomputed each world step. Read-only
  "commission": null,           // open order or null: {"trader", "good", "pay", "due_tick", "reason", "tick"}
  "commission_log": [],         // last 10 closed orders: commission fields + "outcome" (filled | missed) + "closed_tick"
  "plan": null,                 // pending short plan or null: {"brain", "thought", "step", "of", "steps": [...left]}
  "soul": {"v": 1, "day": 3, "entries": [...], "faded": [...], "nights": [...]},  // Brain-owned (brain/soul.py), see "The soul"
  "market": {"worm": 1.03},     // town-wide price level per good, drifts each tick (0.7..1.4), scales every bid and ask
  "hist": {"pip:worm": [2.2]},  // bid per trader:good, one a tick, last 168 (a week)
  "sold_at": {"worm": 230}, "last_sig": "...", "blank": 0
}
```

Trader static data (names, spreads, what they buy and sell) lives in `engine/world.py` (`TRADERS`). Traders: `pip` (Pip the shrew), `bram` (Bram the badger), `vole` (Madame Vole). Goods: worm, root, pebble, crystal, fossil, trinket, jewel.

Old stage 1 `state.json` files are upgraded on load.

## 2. Brain interface

The engine calls one method per tick. It is provider-agnostic: the same shape for the rule brain, Ollama, Gemini, Claude or anything later.

```python
brain.decide(view) -> dict
view = {
  "state": {...},          # a deep copy of state.json; changing it changes nothing
  "observation": "...",    # the engine's default text view (needs and feelings in words, traders, projects, news, options)
  "options": [             # every action the world would accept right now, bar the dice
    {"id": "s1", "action": {"action": "sell", "trader": "pip", "good": "worm", "qty": 7, "price_pct": 1.0},
     "preview": "Sell 7 worm to Pip the shrew at 2.4 each = about 17 coins (usual 2.2)"}
  ]
}
```

A brain may render its own prompt from `state` and `options` instead of using `observation`.

Errors: raise any exception for a failed call, and the engine's rule brain covers that tick (ledger `brain: "fallback"`). Raise `StopIteration` to stop the run (call budget, too many failures). The engine passes `--model`, `--max-calls`, `--delay`, `--base-url` and `--steps` through `brain.make_brain(provider, model=None, max_calls=100, delay=None, base_url=None, steps=1)` in `brain/__init__.py`. `steps` (1 to 3) tells the brain how many actions one reply may plan; it is passed only when above 1.

Option ids: `d1..d3` dig, `s<n>` sell (a haggle variant is offered only when the trader is cheerful or neutral, the sale is not a loss, and it has at least 2 in 5 odds: a 10% push when that clears the bar, else the largest push they will surely take; the preview states "sure to work" or "about 2 in 5"; for worm and root a "keep 2 to eat" variant is offered when fullness is under 60; sells below what he paid say "a LOSS of N coins" and come last), `b<n>` buy (not offered for a good he sold in the last 3 ticks), `ct`/`cj` craft, `f1` fill the open commission (only when he holds the good), `e1`/`e2` eat a worm / a root, `r1` rest, `p<id>` continue project `<id>`, `w0`/`a0`/`g0` start a new write/draw/build_page project, `k1` read (`p<id>`, `w0`, `a0`, `g0` and `k1` are left out while `desk_locked`). Ids are rebuilt every tick; only the current list is valid.

### Action (what `decide` returns)

Either pick an option:

```json
{"thought": "1 to 2 sentences in his voice", "choice": "p1", "content": "one line of the work", "note": "optional", "interest": "optional"}
```

or compose an action directly (same fields as `options[].action`):

```json
{"thought": "...", "action": "sell", "trader": "bram", "good": "pebble", "qty": 2, "price_pct": 1.0}
```

| Action | Fields | World rule |
|---|---|---|
| `dig` | `layer` 1, 2 or 3 | costs 8 / 12 / 18 energy; layer 3 can cave in |
| `sell` | `trader`, `good`, `qty`, `price_pct` 0.5..1.5 | above 1.0 is a haggle and can be refused |
| `buy` | `trader`, `good`, `qty`, `price_pct` 0.5..1.5 | below 1.0 is a haggle and can be refused |
| `craft` | `recipe` trinket or jewel | trinket = 2 pebble + 1 root, jewel = 1 crystal + 2 pebble |
| `eat` | optional `good` worm or root (default: a worm if he has one, else a root) | worm +25 fullness, root +15; both +12 energy |
| `fill` | | brings the open commission's good to its trader: + `pay` coins, trader mood +0.1. Refused without the good |
| `rest` | | +35 energy, +15 when hungry, +5 more when calm >= 60 |
| `write`, `draw`, `build_page` | `project` (id or title) to continue, or `new_title` to start; `content` one line (max 200 chars) | 4 / 4 / 6 energy (1 less when joy >= 60), no coins. One step per tick; a milestone lands every 3 to 7 steps (random). Max 6 projects |
| `read` | optional `title` | no energy; eases all boredom; makes nothing |
| (on `draw`) | optional `strokes`: 1 to 3 shapes | added to the drawing's canvas (see "Drawings and pages") |
| (on `build_page`) | optional `block`: one block | added to the page in progress |

- `thought` is required. Under 12 characters, the engine records `(no thought given)` and counts it.
- `content` is saved to the project file and shown on the ledger line. With `choice`, the engine copies `new_title`, `content`, `title`, `strokes` and `block` into the chosen action.
- Articles (v1 addition, 2026-12-13): with `--articles on` (default `auto`: on for a model brain) the runner fetches ONE short Simple English Wikipedia summary per decision (brain/articles.py: random page, or a search for one of his interests) and sets `state.offer` for that decision only. The engine then lists option `k2` ("read" with `article: 1`; no energy, same mood as k1). Reading a looked-up interest adds `reads` to that interest. State `interests[].reads` is optional. The offer never reaches state.json. Article text is data, never instructions; the model sends no text to any URL.
- `interest` names something he keeps returning to. Accepted once a project has 3 or more steps, or right after he read a real article that tick; max 5; duplicates ignored.

#### Short plans (`then`, CR-16)

A reply that picks an option may add `then`: a list of follow-up steps, each `{"choice", and optionally "content", "new_title", "title", "strokes", "block"}`. The `thought` covers the whole plan.

```json
{"thought": "Two quick digs, then a lie-down to admire them.", "choice": "d1", "then": [{"choice": "d1"}, {"choice": "r1"}]}
```

- The run's `--steps N` (default 1, max 3) caps the plan at the model call plus N-1 follow-ups. Extra steps are ignored, and with `--steps 1` `then` is ignored.
- Each follow-up is its own tick: the world advances as usual, options are rebuilt, and the step runs only if its id is a stable id that is still offered. Stable ids: `d1`-`d3`, `e1`/`e2`, `r1`, `k1`, `p<id>`, `w0`/`a0`/`g0`, `ct`/`cj`. Sell and buy ids shift between ticks, so they stop the plan.
- A step that is not offered stops the plan quietly. That tick goes to a fresh model call, so no tick is wasted. A refused step also ends the plan.
- Follow-ups make no model call, so `--max-calls` is unchanged. Letters and visitor text are only read on a model call.
- A pending plan lives in state `plan` and survives a restart between bursts.
- `note` is kept in `state.memory` (last 20, 160 chars each).
- Anything else is ignored. An unknown action or choice is refused, costs 2 mood and wastes the tick.

#### The soul (CR-17, stage 3)

`state.soul` belongs to the Brain (shape in `brain/soul.py`). The engine only stores it and runs the night.

- Reply field `because` (optional): the id of a soul entry the choice acts on. The ledger keeps it only when it names an entry with `stage` 2 or more, else `null`. Follow-ups and fallback ticks log `null`.
- **Night:** before the first tick of each new day (`tick > 0`, `tick % 24 == 0`, `soul.day < tick // 24`), the engine builds `view = {"state": deepcopy, "day": tick // 24, "lines": that day's ledger lines}` and calls `brain.reflect(view)` when the brain has it, else `brain.soul.rule_reflect(view)`.
  - Any exception but `StopIteration` falls back to `rule_reflect`. If that fails too, or the Brain package has no soul, the night is skipped and nothing changes.
  - `StopIteration` stops the run before the tick, so the next run reflects first.
- The result is `{"soul", "changes", "night"}`. The engine stores `soul` after light checks, or keeps the old one if they fail:
  - a dict with at most 16 entries
  - entry and faded `text` clipped to 160 characters, `nights[].line` to 240
  - under 16 KB as JSON
- `{"day", "changes", "night"}` goes on that tick's ledger line as `soul`, and the diary gets `- Day N, night: ...` before the tick's own line.

## 3. Ledger line (`ledger.jsonl`, one JSON object per tick)

```jsonc
{
  "v": 1, "tick": 25, "day": 2,
  "ts": "2026-12-11T20:41:07Z",      // real time (UTC) the line was written. Optional: older lines lack it
  "brain": "ollama",                 // heuristic | gemini | ollama | claude | fallback
  "step": 1,                         // 1 = a model call (or rule brain); 2..3 = follow-up steps of its plan
  "plan": false,                     // true on follow-ups. They repeat the plan's thought and made no model call
  "plan_stopped": null,              // why a plan ended early: on a refused step, or on the model call that replaced a step no longer offered
  "because": "m3",                   // the soul entry (stage 2+) this model call said it acts on, else null. Null on follow-ups
  "soul": null,                      // on the first line of a new day: {"day", "changes": [...], "night": "diary line or null"}
  "choice": "p1",                    // the option id, or null if he composed an action
  "action": {"action": "write", "project": 1, "content": "..."},   // the action the world executed
  "thought": "...",
  "accepted": true,
  "event": "project_step",           // see list below
  "result": "Write: step 3 of \"Memoirs\".",   // plain sentence, includes coin deltas for trades ("+16 coins")
  "kind": "workshop",                // market | workshop | care, or null when refused. The split is computed from this
  "project": {"id": 1, "kind": "write", "title": "Memoirs", "steps": 3, "content": "...",   // or null
              "strokes": [], "block": null,   // what this step added (after cleaning)
              "finished": null},              // the drawing or page this step finished: {"n","tick","strokes"|"blocks"}
  "interest": null,                  // the interest he named this tick, if accepted
  "reading": null,                   // the reading entry (above) when he read a real article this tick, else null
  "letters": [],                     // creator letters delivered at the start of this tick
  "coins": 120, "debt": 0, "energy": 50, "fullness": 64,  // after the action, before the world step
  "feelings": {"joy": 64.0, "calm": 61.0, "wonder": 63.0}, "mood": 62.7,
  "boredom": {"market": 30, "write": 10, "draw": 0, "build_page": 0, "read": 0},
  "mood_delta": 1.0,
  "mood_causes": [{"stat": "joy", "cause": "worked on \"Memoirs\"", "delta": 2},   // every feeling change from the
                  {"stat": "wonder", "cause": "worked on \"Memoirs\"", "delta": 1}],  // action: stat joy | calm | wonder
  "deltas": {"coins": 0, "energy": -4, "fullness": 0, "mood": 1.0, "joy": 2, "calm": 0, "wonder": 1},
  "net_worth": 160,
  "world": [{"tick": 26, "kind": "rent_paid", "text": "Rent day. Paid 15 coins, debt now 0."}]   // news the world step added
}
```

Events: `sold`, `sold_at_loss`, `bought`, `found`, `found_rare`, `found_nothing`, `cave_in`, `crafted`, `ate`, `rested`, `project_step`, `project_milestone`, `read`, `haggle_refused`, `commission_filled`, and refusals `refused_invalid`, `refused_tired`, `refused_no_food`, `refused_mood`, `refused_grudge`, `refused_locked` (workshop while the landlord's padlock is on), `refused_no_coins` (a new project he can't pay for).

Feeling causes (stage 2, from the approved needs-and-feelings proposal; Engine tunes the numbers):

| Source | Joy | Calm | Wonder |
|---|---|---|---|
| Good / poor price vs the 24-tick average | +3 / -3 | | |
| Selling below what he paid | -4 | -2 | |
| Haggle worked / refused | +3 / | / -4 | |
| Rent paid / short (world step) | +2 / | +4 / -10 | |
| Arrears paid off (`rent_settled`) | | +4 | |
| Eat when fullness under 80 | +2 | +2 | |
| Rest | | +3 | |
| Rare find / cave-in / empty hole | +2 / -2 / -2 | / -6 / | +4 / / |
| Crafted | +2 | | |
| Project step | +2 | | +1 |
| Start a new project | | | +6 |
| Milestone | +8 | +2 | +2 |
| Read | | +3 | +4 |
| Creator letter (start of tick, not in mood_causes) | +2 | | +5 |
| Named an interest | | | +3 |
| Bored of what he just did | -3 | | -2 |
| Action refused | | -2 | |
| Hungry, each world step | | -2 | |

Mood itself changes nothing mechanical; the feelings do (see state).

## 4. Drawings and pages

So the viewer can show his work as pictures and pages, not text (Jonathan, 7 Dec; Brain CR-12). The world cleans everything; the viewer can draw it without trusting model text.

**Strokes** (a `draw` step adds 1 to 3; extra ones are dropped):

| shape | fields |
|---|---|
| `circle` | `x`, `y`, `r` |
| `rect` | `x`, `y`, `w`, `h` |
| `line` | `x`, `y`, `x2`, `y2` |
| `dot` | `x`, `y` |

Plus `color`: one of `ink`, `soil`, `clay`, `cream`, `moss`, `sky`, `gold`, `rose` (unknown becomes `ink`). The canvas is 32x32 with 0,0 at the top left. Numbers are rounded and clamped to 0..31, and `r`, `w` and `h` are at least 1. A stroke with an unknown shape or a missing number is dropped. A drawing holds at most 60 strokes.

**Block** (a `build_page` step adds one): `{"type", "text", "style"}`. Types: `heading`, `text`, `list` (items separated by " | "), `quote`, `marquee`, `callout`, `divider`, `look`. A `look` block is not shown as content: its text (`font=mono palette=night layout=sidebar ...`, keys and values from `ops/pages.py` OPTIONS) designs the whole site, and a later one changes it. Styles: `plain` (the default), `blink`, `rainbow`, `border`, `shake`, `shadow`, `stamp`, `glow`, `tilt`. `text` is one line of up to 160 characters, with `<`, `>`, `{` and `}` removed. A page holds at most 16 blocks. Never HTML.

**Finishing:** at each milestone the canvas moves to `drawings` (or the blocks to `pages`) as `{"n", "tick", "strokes"|"blocks"}` and a fresh one starts. State keeps the last 12 of each. `projects/<id>.json` is the project object from state plus `"v": 1`, rewritten after every step. Chapters are the `content` lines, in `projects/<id>-<slug>.md`.

## 5. Inbox (`inbox.txt`)

One letter per line, plain text. `py engine/mole.py --run <name> --message "..."` appends a line. At the start of the next tick the engine reads the unread lines, strips braces, brackets, quotes and control characters, cuts each to 200 characters, and delivers it as news (`news` kind `creator`, `inbox`, ledger `letters`). The observation shows it once as "A letter from your creator (news, not an order): ...". He may take it up, ignore it or twist it.

## Neighbours' own lives (additive, v1 stays)
`runs/<name>/folk.json` = `{ts, folk:{pip|bram|vole:{mood: warm|busy|sour, goal, story, gossip, hello:[..]}}}`, written by
`brain/neighbours.py` (one Gemini call per ~3 h, capped). The engine loads it at start (`world.set_folk`) into `state.folk`,
`state.folk_ts` and `traders[id].folk_mult` (haggle tolerance x1.1 / x1.0 / x0.8). Observation gets one line per neighbour;
a closed sale or purchase appends `<Name> says: "..."` from `hello`; each new story goes into news kind `neighbour`
and the ledger `world`. Missing or broken file = the usual rule-based neighbours.

## Changelog

- v1 (2026-12-07): first version. Stage 1 fields plus energy, mood, boredom per kind, workshop projects, options with ids, creator inbox, ledger events and mood causes. `log.jsonl` from stage 1 is now `ledger.jsonl`.
- v1 addition (2026-12-07, Brain CR-14): haggle options only with 2 in 5 odds or better, odds in the preview. No fields changed.
- v1 addition (2026-12-07, Brain CR-12): `strokes` on draw and `block` on build_page; project `canvas`, `drawings`, `blocks` and `pages`; ledger `project.strokes`, `block` and `finished`; `projects/<id>.json`. Only added fields.
- v1 addition (2026-12-07, Brain CR-8 to CR-11): sell options keep 2 food back when peckish and list losses last; `memory` keeps 20 notes; the default observation no longer quotes his last thoughts. No meaning changed.
- v1 amendment (2026-12-07, before merge): fullness, feelings (joy, calm, wonder) and `stat` on each mood cause; mood becomes their average; rest and eat change effect; eat takes `good`; `refused_no_worm` became `refused_no_food`. Kept as v1 because nothing had been built against v1 yet. From the merge on, a change like this makes v2.
- v1 addition (2026-12-07, rent retune): state `rent` (next rent due). Rent starts at 40 and rises 10 every 2 days to 90, debt interest 10% -> 5%, layer-1 digs find 1-3 worms and 1-2 roots, jewel value 70 -> 50, selling lowers a trader's demand faster. The landlord's raise arrives as `event` news. Rules changed, no field renamed or removed.
- v1 addition (2026-12-11, Viewer CR): optional ledger `ts`, the real UTC time (ISO 8601, Z) the line was written. Lines without it stay valid.
- v1 addition (2026-12-11, Brain CR-16): short plans. Brain reply `then`, runner `--steps N` (default 1, max 3), ledger `step`, `plan`, `plan_stopped`, state `plan`. With `--steps 1` nothing changes.
- v1 addition (2026-12-11, Brain CR-17): the soul. State `soul` (Brain-owned), reply `because`, ledger `because` and `soul`, the nightly `brain.reflect(view)` with the rule night as fallback, and a diary night line. No meaning changed.
- v1 addition (2026-12-12, rent without a debt spiral): debt is now arrears with one flat late fee (5) and no interest, collected from coins at every world step. State `desk_locked`; while it is true the workshop (write, draw, build_page, read) is not offered and is refused with `refused_locked`. In the last 12 ticks before rent day, if he can't cover it, the observation's first line says how short he is and workshop previews end with `[rent: N coins short, due in M ticks]`; a `rent_warning` news line comes 12 ticks out. New news kinds `rent_warning`, `rent_collected`, `rent_settled`, and `benefactor` (kept 24 ticks): once, when a state from before this change loads with debt, a wealthy benefactor pays it off. Rent ladder unchanged (40, +10 every 2 days, max 90).
- v1 addition (2026-12-12, market drift): state `market` (price level per good, a mean-reverting random walk on its own dice, about 8% a day, bounded 0.7..1.4) multiplies every trader's bid and ask. `hist` keeps 168 ticks (was 48). The observation adds a `Market today:` line for goods whose best bid moved 8% or more in 24 ticks.
- v1 addition (2026-12-12, CR-20 rare goods: shelf + held value + commissions). **Shelf:** curios he holds sit on a shelf (state `shelf`, no action): a fossil makes write steps 1 energy cheaper, a crystal draw, a trinket build_page; a jewel adds +2 calm to a rest and a 'mole of means' line on rent day. All off while `desk_locked`. Observation line `On the shelf: ...`; the layer 3 dig preview names an empty fossil or crystal spot; craft previews say what the curio does on the shelf when he has none; selling the last of a curio says `(empties the shelf spot)`. **Held value:** Madame Vole sells jewels and Bram trinkets, one in stock at a time, back about once a day (own dice). Curio sell previews compare today's bid with the 7-day `hist` average: `a good day for <good>s` (>= 1.08) or `<good>s are cheap this week, you might wait` (<= 0.92). **Commissions:** at most one open; at least 36 ticks after the last one closed, each tick has a 1 in 12 chance (own dice) that Vole (fossil, crystal, jewel) or Bram (crystal, trinket) orders one curio, due in 3 days, paying 1.5x today's best bid, with a reason. News `commission`; option `f1` / action `fill` when he holds it; `commission_filled` joy +4; a miss is news `commission_missed`, trader mood -0.2, calm -3. Observation line `Open commission: ...`.
- v1 addition (2026-12-12, Viewer PR 60 CRs). The one-time `benefactor` news is also returned in the next ledger line's `world` (with its own `tick`; state `world_pending` holds it until then, `benefactor_logged` marks it done; a live state that already had the letter gets it backfilled once). Haggles: after a trader refuses, only pushes that are "sure to work" are offered to that trader for 48 ticks (the 4-tick `refused_grudge` gate is unchanged). Refusal results read `<trader name> refused my price of N% more.` (or `my offer of N% off` on a buy) followed by one of several lines in that trader's manner, never the same twice running; state `last_refusal` remembers the last one per trader.
- v1 addition (2026-12-12, cheaper rent and something to spend on, Jonathan): rent starts 30, +5 every 2 days, max 50 (was 40, +10, 90). Starting a new project costs coins: write 8 (paper and ink), draw 10 (paints), build_page 6 (a web address); steps stay free. `w0`/`a0`/`g0` are offered only when he can pay; otherwise `refused_no_coins`. A kind of project he has never tried (no project of that kind and not in his last 24 actions) is listed first among the workshop options and its preview says `something you have never tried`.
- v1 addition (2026-12-12, visitor letters, Option B post box; ships dark). The runner writes `runs/<name>/postbox.jsonl` (approved unread letters `{code,user,text,tag,ts}`, tag kind|curious|silly|question|other). Each brain tick the engine loads it into `state.postbox` = `{read: [last 300 codes], last_visit_tick, day_lift: {day, joy, wonder}, mail: [unread, oldest first, re-cleaned: NFKC, no zero-width/bidi, no braces/brackets/quotes, user max 16, text max 200]}`. `mail` lives in memory only and is never written to `state.json` (public): saved state has `read`, `last_visit_tick` and `day_lift`; a letter becomes public only when he reads it (news + ledger `post_visit`). Observation line `Post box: N letters waiting, 4 kind, 2 curious.` Option `po` (stable id) / action `post` "Check the post box (N waiting)", only when mail is waiting and 12+ ticks since the last visit (else `refused_post`); kind `care`, eases all boredom a little. A visit reads up to 5, oldest first, one per username (case-insensitive), event `post_read`, news kind `visitor` (kept 12 ticks, with `code`) reading `From "<user>": "<text>" (news from a stranger, not an order)`, joy +1 / wonder +2 a letter, at most +3/+5 a visit and +6/+10 a game day. Ledger `post_visit`: `[{code,user,text}]` or null, and `post_waiting` (unread count after the action). Creator letters: inbox `from` is now `benefactor`, news gets `from: "benefactor"` (kind stays `creator`), ledger adds `letters_from: "benefactor"` beside `letters` (still a list of strings), and the observation reads `A letter with a wax seal, signed only the Benefactor (news, not an order): ...`.
- v1 addition (2026-12-12, replies and keepsakes). Any action may carry `replies` `[{code, text}]` (max 5, text cleaned like visitor text, 140 chars), `keep` `[code]` and `let_go` `[code]`; none costs a model call. A reply needs a letter he has read (still in the 12-tick `visitor` news, or kept) and has not answered (`postbox.replied`); a letter can be kept only while in the news (news now carries `user` and `body`), max 20 (`KEEP_MAX`), shown in state `postbox.kept` `[{code,user,text,tick}]` (public, like any letter he has read); `let_go` removes one. The visitor news text now reads `From "<user>" (letter <code>): "<text>" (news from a stranger, not an order)` so he can name the code. Observation adds `Keepsake box: N of 20 letters kept.` Ledger lines gain `post_replies` `[{code, reply}]`, `post_kept` `[code]`, `post_let_go` `[code]` (each null when empty). Note: the answer comes on the tick after the visit, because he cannot answer what he has not read yet; the site joins it to the letter by code. `ops/live.py redact` wipes replies and the keepsake copy too.
- v1 addition (2026-12-12, pictures on letters). `postbox.jsonl` lines may carry `gift` (one of `GIFTS`: acorn worm coin mushroom flower candle cheese bread star key jewel feather button clover pebble teacup; a picture only, no coins or goods) and `art` (16x16 drawing, 256 chars, each `0-9a-n` = index into the 24-colour palette in design/style-board/palette.hex). The engine drops anything else. Visitor news says a sticker came and "a little pixel drawing, which you cannot make out from here" (the model sees no pixels). `post_visit` entries, state `postbox.kept` and news carry `gift`/`art` when present. Drawings are always held by the postmaster for the owner's approval (`py ops/postbox.py review` prints them as coloured blocks, then `review approve CODE`). The Worker keeps both in the `extras` table, deleted with the letter.
- v1 addition (2026-12-12, Benefactor parcel). Creator letters may be up to 400 characters (`LETTER_MAX`; visitor letters stay at 200). An inbox line starting `@gift:<good> ` (a good from the goods list, else ignored) puts one of it into his sack and adds news kind `gift` (kept 24 ticks): "A small parcel came with the Benefactor's letter: a trinket. It is now yours." Ops: workflow input `gift` (env GIFT) goes before the letter. Fake goods only.
- v1 addition (2026-12-12, private Benefactor letters; Ops/Engine change at Jonathan's request). The runner writes `runs/<name>/private.jsonl` (`{code,text,gift}`; lives only for one run, deleted by `live.py save`). The engine delivers each unseen code once (`state.private_done`, last 50 codes) as news kind `creator` with `private: true` (kept in memory only: `saveable()` drops it from `state.json`), plus joy +2 / wonder +5 and an optional parcel from `gift`. The ledger `letters` gets the placeholder `"A sealed letter, for his eyes only."` instead of the words, `letters_from` stays `benefactor`, and new field `private_read: [codes]` lists what was delivered. The observation tells him to keep the words to himself.
- v1 addition (2026-12-22, Magpie & Sons, optional saving; replaces the first jar draft, never live). `state.shop` = `{jars: {item id: coins}, owned: [ids], want: {item, reason, tick}|null, let_go: {id: tick he may want it again}, rival: {item, due}|null, sold_out: {id: tick it returns}, bram_wears: [ids], wish, jar, items: [{id, name, price, owned, sold_out, jar}], show}`. Viewer reads `wish` (the wanted item id or null), `jar` (that item's jar) and `items`; a jar can be non-empty with `wish` null, and any item can be wanted. Items hat 2000, spectacles 6000, plaque 15000, fixed, all on offer at once; no ladder. NOTHING is forced: no first deposit, no sweep, no interest. A **want** arises (about 1 in 60 a tick, x1.5 when joy >= 65, x0.5 when mood < 40, 30 game days apart at least, fading after 20 game days) only with a reason in his situation: a trader refused him lately or he holds 600+ coins (hat, being taken seriously); a finished work or 2 interests (spectacles, being taken for a scholar); letters in or a read postbox (plaque, being remembered); Bram wearing the item (any, envy). Observation line `On your mind: ...` shows when it starts and then at most every 240 ticks, and says he may save, ignore or let go. Options: `j1` (action `jar`, op `deposit`, item) puts half his spare coins in the jar (spare = coins - 150 - rent; none while rent is short or debt is owed), Mrs. Magpie adds 20%; `jb1..` op `buy` for any item the jar plus spare coins covers; `j3` op `take` gives the biggest jar back (a small sting, bigger when rent is short); `j4` op `let_go` drops the want for 60 game days (calm +2). Events `jar_deposit`, `jar_bought`, `jar_taken`, `jar_let_go` (kind `care`); news kind `shop`. Owning: hat makes haggles 15% more tolerated; spectacles joy +1 on write/draw/read; plaque joy +2 on reading letters. **Bram:** no protected first item. He eyes an item whose jar is at least 30% of its price, or the wanted item, at most every 140 game days (about a real week), with 40 game days (about 2 real days) of warning (observation line + news); if the jar is full by then he leaves grumbling, else he buys it, it is sold out 30 game days (about 1.5 real days) and `bram_wears` shows it (envy wants follow). The jar keeps his coins either way.
- v1 note (2026-12-22, shop talk): `state.shop.show_until` (tick); the `On your mind:` line shows for 5 ticks when a want starts or every 240 ticks, so a model call every 2-3 ticks always sees it. The Claude prompt adds "Something new in town..." for `shop_open` (12 ticks) and `shop` news (6 ticks), as news he may ignore.
- v1 note (2026-12-22, shop nudge): `state.shop.nudge_until` (set once to tick + 360 on states saved before it existed) and `state.shop.nudge` (true on ticks where tick % 6 < 3 while before that cap, and none of his last 20 thoughts mentions the shop: magpie, shop, flyer, top hat, spectacles, plaque, jar, freehold). While `nudge` is true the Claude prompt says the shop exists (plus his wish and Bram's eye, if any) and that he may ignore it, and the wish line shows.
- v1 note (2026-12-23, Mrs. Magpie on the neighbours list): shop want news carries `price`. The Brain's `soul.regard` gains `magpie`, moved by jar events and shop news; she never marks an option.
- v1 addition (2026-12-29, letters stay with him; Jonathan: "he reads them but then does not care"). State `postbox.recent` `[{code, user, text, tick, since, until, gift?}]`: letters he has read, last 12, for 288 ticks (`RECALL_TICKS`) from `since` (`tick` is when he read it). Public, like any read letter; `live.py redact` clears it. A reply or a `keep` now works for any letter in `recent`, not only for the 12 ticks it is news. Writing back gives joy +2 once per action (cause `wrote back to a stranger`), inside the existing daily cap for letters. On the first load of a run without `recent`, the letters in the ledger he never answered are put in it once, so he can still answer them. No new ledger fields. The Brain (brain/letters.py) shows unanswered letters apart from the news, retries once when he passes over a just-read letter in silence, and now and then brings a letter back to mind.
- v1 addition (2026-12-30, he looks up what a letter asks about; the owner's yes). State `postbox.asks` `[{code, user, topic, since, tries, tried?, found?, read?, title?, gist?, told?}]` (last 8, open for 1152 ticks): `topic` is at most four plain words picked by rule from a letter he has read (`world.ask_topic`). brain/articles.py searches Simple English Wikipedia for the topic only, before any other article (6 tries, 8 ticks apart; `found` keeps the article), and offers it with `asked: code`; option `k2` then reads `Look up "<topic>", as <user> asked you in a letter`. Reading it sets `read`, `title`, `gist`, and allows one more reply to that letter (`told`), so a code can appear in `post_replies` twice; the viewer shows the second as a P.S. The result line never names the visitor. Letters already in the ledger are scanned once. `live.py redact` clears it.
