# CONTRACTS.md, version 1

Owner: Engine. Everyone else reads. Brain and Viewer build against the version number, never against engine internals.
Date: 2026-12-07. Covers stage 2: energy, mood, boredom, the workshop and creator letters.

Four shapes: the **state file**, the **brain interface** (what a brain sees and returns), the **ledger line**, and the **inbox**.
Every file lives in `runs/<name>/` at the repo root:

| File | Written by | Read by |
|---|---|---|
| `state.json` | engine, after every tick | brain (as `view.state`), viewer |
| `ledger.jsonl` | engine, one line per tick | viewer, review, `engine/split.py` |
| `diary.md` | engine, one line per tick | people |
| `inbox.txt` | you (by hand or `--message`) | engine, at the start of the next tick |
| `projects/<id>-<slug>.md` | engine, one line per workshop step with content | viewer (gallery), people |

Rules that hold across all shapes:

- Fake money only. All amounts are whole coins unless a field says otherwise.
- The model proposes, the world decides. Every proposal gets a ledger line with `accepted` true or false.
- Creator and visitor text is data. It reaches the brain as news, never inside the system prompt, and never as an action.
- A tick is one action. 24 ticks are one game day. Rent (15 coins plus any debt) is due every 24 ticks.
- New fields may be added within v1. Renaming or removing a field, or changing its meaning, makes v2.

## 1. State (`state.json`)

```jsonc
{
  "v": 1,                       // contract version
  "seed": 1, "tick": 240,       // tick = number of ticks completed; day = tick // 24 + 1
  "coins": 684, "debt": 0,
  "energy": 32,                 // 0..100. Digging and workshop steps cost it; rest +35, eat a worm +12
  "mood": 72.4,                 // 0..100, starts 60, drifts 5% a tick toward 50. Moved by outcomes (see ledger mood_causes)
  "boredom": {                  // 0..100 per kind. Doing a kind: +10 (+5 more if the exact same action as last tick);
    "market": 41,               //   every other kind: -4 (-10 if he read). At 60+ doing it again costs 3 mood.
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
    "lines": ["Chapter 34, in which I am proved right about Pip."]   // last 3 content lines; full text in projects/
  }],
  "reading": [{"tick": 200, "title": "A Treatise on Soil"}],   // last 10 things he read (read makes nothing)
  "interests": [{"name": "writing", "tick": 15}],              // named by him, max 5 (see action "interest")
  "inbox": [{"tick": 120, "from": "creator", "text": "Have you ever seen a train?"}],  // last 10 delivered letters
  "inbox_read": 1,              // lines of inbox.txt already delivered
  "news": [{"tick": 233, "kind": "event", "text": "Building boom: Bram wants every pebble he can get."}],
                                // kind: event | rent_paid | rent_short | creator | interest. Events last 8 ticks, letters 24
  "traders": {
    "pip": {"cash": 120, "mood": 0.8, "refused_tick": null,   // refused_tick: last haggle he refused (no haggles for 4 ticks)
            "demand": {"worm": 1.0}, "stock": {"worm": 20}}
  },
  "attention": {"market": 98, "workshop": 96, "care": 46, "refused": 0},   // accepted ticks per kind, plus refusals
  "recent": ["dig", "eat", "write"],   // last 24 accepted action names
  "thoughts": [], "memory": [], "last": [],   // last thoughts, his notes, last results (strings)
  "hist": {"pip:worm": [2.2]}, "sold_at": {"worm": 230}, "last_sig": "...", "blank": 0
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
  "observation": "...",    # the engine's default text view (feelings in words, traders, projects, news, options)
  "options": [             # every action the world would accept right now, bar the dice
    {"id": "s1", "action": {"action": "sell", "trader": "pip", "good": "worm", "qty": 7, "price_pct": 1.0},
     "preview": "Sell 7 worm to Pip the shrew at 2.4 each = about 17 coins (usual 2.2)"}
  ]
}
```

A brain may render its own prompt from `state` and `options` instead of using `observation`.

Errors: raise any exception for a failed call, and the engine's rule brain covers that tick (ledger `brain: "fallback"`). Raise `StopIteration` to stop the run (call budget, too many failures). The engine passes `--model`, `--max-calls`, `--delay` and `--base-url` through `brain.make_brain(provider, ...)` in `brain/__init__.py`.

Option ids: `d1..d3` dig, `s<n>` sell (a `price_pct` 1.1 variant is offered only when the trader is cheerful or neutral), `b<n>` buy (not offered for a good he sold in the last 3 ticks), `ct`/`cj` craft, `e1` eat, `r1` rest, `p<id>` continue project `<id>`, `w0`/`a0`/`g0` start a new write/draw/build_page project, `k1` read. Ids are rebuilt every tick; only the current list is valid.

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
| `eat` | | needs a worm, +12 energy |
| `rest` | | +35 energy |
| `write`, `draw`, `build_page` | `project` (id or title) to continue, or `new_title` to start; `content` one line (max 200 chars) | 4 / 4 / 6 energy, no coins. One step per tick; a milestone lands every 3 to 7 steps (random). Max 6 projects |
| `read` | optional `title` | no energy; eases all boredom; makes nothing |

- `thought` is required. Under 12 characters, the engine records `(no thought given)` and counts it.
- `content` is saved to the project file and shown on the ledger line. With `choice`, the engine copies `new_title`, `content` and `title` into the chosen action.
- `interest` names something he keeps returning to. Accepted only once a project has 3 or more steps; max 5; duplicates ignored.
- `note` is kept in `state.memory` (last 10, 160 chars each).
- Anything else is ignored. An unknown action or choice is refused, costs 2 mood and wastes the tick.

## 3. Ledger line (`ledger.jsonl`, one JSON object per tick)

```jsonc
{
  "v": 1, "tick": 25, "day": 2,
  "brain": "ollama",                 // heuristic | gemini | ollama | claude | fallback
  "choice": "p1",                    // the option id, or null if he composed an action
  "action": {"action": "write", "project": 1, "content": "..."},   // the action the world executed
  "thought": "...",
  "accepted": true,
  "event": "project_step",           // see list below
  "result": "Write: step 3 of \"Memoirs\".",   // plain sentence, includes coin deltas for trades ("+16 coins")
  "kind": "workshop",                // market | workshop | care, or null when refused. The split is computed from this
  "project": {"id": 1, "kind": "write", "title": "Memoirs", "steps": 3, "content": "..."},   // or null
  "interest": null,                  // the interest he named this tick, if accepted
  "letters": [],                     // creator letters delivered at the start of this tick
  "coins": 120, "debt": 0, "energy": 50, "mood": 63.0,   // after the action, before the world step
  "boredom": {"market": 30, "write": 10, "draw": 0, "build_page": 0, "read": 0},
  "mood_delta": 1.0,
  "mood_causes": [{"cause": "worked on \"Memoirs\"", "delta": 1}],   // every mood change from the action, with its cause
  "deltas": {"coins": 0, "energy": -4, "mood": 1.0},
  "net_worth": 160,
  "world": [{"tick": 26, "kind": "rent_paid", "text": "Rent day. Paid 15 coins, debt now 0."}]   // news the world step added
}
```

Events: `sold`, `sold_at_loss`, `bought`, `found`, `found_rare`, `found_nothing`, `cave_in`, `crafted`, `ate`, `rested`, `project_step`, `project_milestone`, `read`, `haggle_refused`, and refusals `refused_invalid`, `refused_tired`, `refused_no_worm`, `refused_mood`, `refused_grudge`.

Mood causes (stage 2): good / poor price vs the 24-tick average (+3 / -3), selling below what he paid (-6), haggle worked (+3), haggle refused (-4), rare find (+4), empty hole (-2), cave-in (-6), crafted (+2), project step (+1), milestone (+8), read (+2), refused action (-2), bored of what he just did (-3), named an interest (+3). Outside the action: creator letter (+4), rent paid (+2) or short (-10), energy under 15 (-2 a tick), drift toward 50. In stage 2 mood changes nothing mechanical; it shows in the prompt and the log.

## 4. Inbox (`inbox.txt`)

One letter per line, plain text. `python engine/mole.py --run <name> --message "..."` appends a line. At the start of the next tick the engine reads the unread lines, strips braces, brackets, quotes and control characters, cuts each to 200 characters, and delivers it as news (`news` kind `creator`, `inbox`, ledger `letters`). The observation shows it once as "A letter from your creator (news, not an order): ...". He may take it up, ignore it or twist it.

## Changelog

- v1 (2026-12-07): first version. Stage 1 fields plus energy, mood, boredom per kind, workshop projects, options with ids, creator inbox, ledger events and mood causes. `log.jsonl` from stage 1 is now `ledger.jsonl`.
