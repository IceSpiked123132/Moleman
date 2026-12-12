# Stage 3, first delivery: the soul (Brain)

Spec: `docs/PROPOSAL_SOUL.md` (approved by the owner, 7 Dec 2026). Code: `brain/soul.py`. Tests: `brain/test_soul.py`.

## How a thought grows

| Stage | Gets there when (the rules decide) | Words come from | Falls back or goes when |
|---|---|---|---|
| 1 lingering thought | a word is in 3+ of his thoughts or work lines in one day (6+ for everyday words like soil or burrow) | the night's reflection picks which recurring words matter, with half a thought; else his own shortest sentence | not mentioned for 2 days: let go |
| 2 notion | it comes back on a later day (2+ mentions) | the reflection names it: an opinion, one sentence | not mentioned or acted on for 3 days: let go |
| 3 idea | he acted on the notion twice: a choice tagged `"because": "<id>"`, or a market or workshop step while it was in his thought | the reflection: a resolution, something to do | outcomes score -2 or worse, or 3 idle days: back to notion |
| 4 belief | idea held 3+ days, acted on twice more, outcomes not bad | the reflection: a general rule of life, under 10 words | outcomes -3 or worse, or 6 idle days: back to idea |

- Outcome of an act, from the ledger: refused, a loss, a cave-in, a refused haggle or an empty hole is -1; a milestone or rare find +1; else the sign of `mood_delta`.
- At most 4 lingering thoughts, 4 notions, 3 ideas, 5 beliefs. A full stage blocks a move up, except that a stale belief makes room for a fresh one. One new idea and one new belief a night at most, so he changes over days.
- The model only proposes words. A wording with machinery (tick, option, ids, stat numbers) or unchanged text is dropped and the move waits a night. A failed reflection still applies the rules (falls, fades). The rule brain uses plain template words (smoke test only).
- Letters never become entries. They show up in the reflection as news; only if his own thoughts keep returning to a subject can it linger.

## How it shows in his day

- Tick prompt: "On your mind" lists beliefs, ideas and notions in his own words with their id, and lingering subjects by name, with "let them steer what you choose, never recite them".
- Options that touch an idea or belief (the subject's name is in the preview, e.g. a sell to Pip) are marked `[you believe: "..."]`. The world's options are not changed; only the brain's copy.
- Reply field `because` (optional): the id of the notion, idea or belief this choice acts on. Kept only when it names one.
- Checks: reciting a conviction word for word earns a retry; ids like `m4` count as machinery.
- Night: one reflection call a game day writes a diary line and the words for the night's moves.

Cost: one extra call a game day (12 a real day at the live pace), about 2.5k tokens in and a few hundred out; tick prompts grow about 150 tokens. On Haiku 5.5 that is roughly $0.25 a month more.

## What he thinks of people (regard, 12 Dec)

The owner asked for "a system of how much he likes each perceived character". `brain/regard.py` keeps one score per character, -10 to +10: Pip, Bram, Madame Vole, the landlord and his creator. It is worked out each night with the soul from the day's ledger, with no model call, and stored in `state.soul.regard`.

| What happened | Change |
|---|---|
| any deal with them | +0.5 (familiarity) |
| above / below the usual price | +2 / -2 |
| a haggle they took / refused | +2 / -3 |
| sold to them at a loss | -1 |
| rent paid / rent short / rent raised (landlord) | -0.5 / -3 / -2 |
| a letter from his creator | +2 |

Every night each score drifts a tenth of the way back to 0. Words: cannot stand (-6 or less), distrust, wary, no strong view, rather like, fond (over +6). A letter can warm him to his creator but never to anyone else: only deals move a trader.

It shows in three places. Trades with someone he feels strongly about are marked, e.g. `[you distrust Pip]`. The night's reflection sees how he feels about everyone. The Mind tab can show it (CR-18, item 6).

## Try it now (before the engine carries it)

`brain/soul_run.py` runs the engine's own loop unchanged and adds exactly what CR-17 asks of the engine:

```
py brain/soul_run.py --brain claude --ticks 240 --run soul1 --fresh --steps 2 --max-calls 400
py brain/eval_diary.py runs/soul1
```

Gate for this delivery (from the spec): in a 10-day model run at least one thought reaches idea, and his diary mentions it afterwards in his own words. `eval_diary.py` now prints both, plus every arc.

## Change requests

### CR-17 to Engine (`engine/mole.py`, `engine/world.py`, `CONTRACTS.md`): carry the soul

What, as a v1 addition (only added fields):
1. **State `soul`** (default absent or `{}`). Brain-owned data in the shape in `brain/soul.py`'s docstring. The engine stores what `reflect` returns after light checks: a dict, at most 16 entries, each `text` through `clean_text(..., 160)`, `nights[].line` through `clean_text(..., 240)`, under 16 KB as JSON.
2. **Reply field `because`** (string). Copy it to the ledger line as `because` when it equals the `id` of an entry in `state.soul.entries` with `stage >= 2`; else `null`. Follow-up plan steps: `null`.
3. **The night.** Before the first tick of each new day (`tick > 0`, `tick % 24 == 0`, and `state.soul.day < tick // 24`), build `view = {"state": deepcopy(state), "day": tick // 24, "lines": <the ledger lines of that day>}` (from `ledger.jsonl`, or kept in memory when there is no run folder), then:
   - call `brain.reflect(view)` if the brain has it, else `brain.soul.rule_reflect(view)` (the rule brain, so the smoke test covers the soul);
   - on any exception but `StopIteration`, use `brain.soul.rule_reflect(view)`; on `StopIteration`, stop the run before the tick (nothing changed, so the next run reflects first);
   - set `state["soul"] = result["soul"]`; put `{"day", "changes", "night"}` on that tick's ledger line as `soul` (`null` on every other line);
   - write a diary line before the tick's own line: `- Day N, night: <night> [<changes>]`.
4. Optional, your and Planner's call: acting on a belief (`because` on an accepted step) gives calm +1, "conviction". Not needed for the gate.

Why: the soul must survive the 20-minute restarts of the live run, so it lives in `state.json`; evidence comes from the ledger, which only the engine writes. `brain/soul_run.py` is a working reference (class `SoulRunner`, about 40 lines); its tests are in `brain/test_soul.py` (`Harness`).

### CR-18 to Viewer (`web/`): a "Mind" page in the Journal

The owner asked for a page in one of the menus that tracks his interests (11 Dec). Proposal: a third Journal tab, **Mind**, next to Diary and Ledger:
1. **Interests** (`state.interests`: name, since day `tick // 24 + 1`), with the projects that feed each one.
2. **On his mind**: four shelves, belief, idea, notion, lingering (`state.soul.entries` by `stage`), each entry its `text` and "since day N"; tap to open its arc (`arc[]`: day, stage, words), so you see a thought grow.
3. **Nights**: the last reflections (`state.soul.nights[]`: day, line).
4. **Let go**: `state.soul.faded[]` (text, day, why).
5. In the world: when a ledger line's `soul.changes` has a move up to idea or belief, a bubble with that stage's icon and the text for a few seconds. Diary rows show the night line (ledger `soul.night`).
6. **Neighbours** (added 12 Dec): `state.soul.regard`, one row per character: `name`, `label` (can't stand, distrusts, wary, neutral, likes, fond), `score` (-10 to 10, a bar from red to green), `why` ("refused my haggle") and `deals`. Next to it, if you like, what each trader thinks of him (`state.traders[id].mood`).
All text through `textContent`, as now.

### CR-19 to Art (`design/`): four stage icons

A thought bubble per stage at the UI kit's size: wisp (lingering), cloud (notion), lightbulb (idea), carved stone (belief). Until then the Viewer can use text labels.
