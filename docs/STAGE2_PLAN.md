# Stage 2 plan: drivers, workshop, creator messages

Planner, 7 Dec 2026. Source of truth: the scope document. This plan only orders the work it already lists.

## What stage 2 must do (from the scope)

- Energy, mood and boredom run him. Mood moves with outcomes from the market and his projects. Boredom rises when he repeats the same kind of activity.
- A small workshop of generic actions (write, draw, build a page, read). Each saves its work as a project he can return to. No interest is named in his instructions.
- Creator messages arrive as news on his next tick. He may take them up, ignore them or twist them. Never an instruction.
- Gate: his time splits between the market and whatever he picks up, not only that the diary reads well.
- Out of stage 2: selling his work, gallery, trait sheet, messages from him, visitor notes (all stage 3 or later).

## What the first run tells us (runs/first, local model, 48 ticks)

| Symptom | Count | Cause | Fix owner |
|---|---|---|---|
| Ticks with no thought | 36 of 48 | Small local model drops the field; nothing retries | Brain |
| Bought a worm at 3, sold it back at 2 | 6 times | Results do not show his loss; nothing makes it feel bad | Engine (coin delta in results), Brain (prompt), mood |
| Same haggle refused by Pip | 5 times | Refusal has no lasting cost he can see | Engine (mood hit, visible grudge) |
| Actions that could not happen (no worm, too tired) | 6 | He acts without checking his state | Brain (prompt shows what is possible) |
| Traders used | Pip only | Never sold pebbles or crystals to Bram or Vole, never crafted | Boredom and mood should push variety |
| Thought contradicts action ("digging will replenish my energy") | several | Model confusion | Brain |

Nothing in stage 2 fixes a bland diary on its own. The drivers give him things to talk about, and the workshop gives him something other than worms.

## Ordered deliveries

Each delivery is one chat, one task. Every delivery keeps `python engine/mole.py --brain heuristic --ticks 240` passing.

| # | Role | Delivery | Needs | Done means |
|---|---|---|---|---|
| 1 | Engine | CONTRACTS.md v1, covering the stage 2 fields below (in progress) | - | Version number set, three shapes defined |
| 2 | Engine | Split mole.py: world into `engine/`, prompt and providers into `brain/`, with a small interface between them | 1 | Smoke test passes, Brain can change the prompt without touching `engine/` |
| 3 | Engine | Drivers: mood and boredom in state, the world updates them each tick, every change logged with its cause; coin delta in every trade result | 2 | Log shows mood and boredom with causes; heuristic run passes |
| 4 | Engine | Workshop: `write`, `draw`, `build_page`, `read`, saved as projects in the run folder; heuristic brain uses them when bored | 3 | Projects appear in the run folder; heuristic run uses every action at least once |
| 5 | Engine | Split report: `python engine/split.py runs/<name>` prints the time split and the gate numbers | 4 | Prints the gate table for any run |
| 6 | Brain | Prompt v2 against contract v1: drivers in plain words, the workshop actions, a retry when the thought is empty, the voice. Tuned on a local model | 1, 3, 4 | 48-tick local run with under 5% empty thoughts |
| 7 | Brain | Creator message intake: read the inbox, filter and shorten, hand to the engine as news | 1, 6 | A test message shows up as news on the next tick and is never in the system prompt |
| 8 | Review | Gate run and smoke test, then a short report | 5, 6, 7 | Report in `reviews/` |
| 9 | Planner | Gate decision, DECISIONS.md, STATUS.md, scope update if needed | 8 | Stage 3 opened or not |

Parallel tracks that stage 2 does not wait for: Art does the style board now. Viewer starts after contract v1 and the style board. Ops is not needed while runs are local.

Engine 3 and 4 can be one chat if it stays small. Brain 6 can start writing the prompt as soon as contract v1 is merged, before Engine 3 and 4 land.

## What CONTRACTS.md v1 needs for stage 2 (change request to Engine)

What: add these to v1 rather than shipping v1 now and v2 next week.
Why: Brain and Viewer would build twice otherwise.
File: `CONTRACTS.md`.

- State: `energy`, `mood`, `boredom` (per activity kind), `projects` (id, kind, title he chose, steps, last tick touched), `inbox` (filtered creator messages waiting to be shown).
- Action: the four workshop actions with their fields (`project` to continue one or `new_title` to start one, and `content`, one line of his work).
- Ledger line: a `kind` field (`market`, `workshop`, `care`) so the split can be computed from the log alone, plus `mood_delta` and `cause`.

## The stage 2 gate, made measurable

Run the gate on the local model, no creator messages, fixed seed:

```
python engine/mole.py --brain ollama --ticks 120 --run gate2 --fresh
python engine/split.py runs/gate2
```

Activity kinds: market = dig, sell, buy, craft. Workshop = write, draw, build_page, read. Care = eat, rest (left out of the split).

| Check | Pass |
|---|---|
| Workshop share of non-care ticks | between 20% and 60% |
| Balance varies | across the days of the run, the daily workshop share is not the same every day, and no day is over 85% one side |
| Workshop actions tried | at least 2 of 4 |
| Return to a project | at least one project with 3 or more steps |
| Longest run of the same action | 6 ticks or fewer |
| Empty thoughts | under 5% |
| Buy then sell the same good at a loss within 3 ticks | 2 or fewer |
| Eating | eats at least once a day; rest is not his only energy source |
| Smoke test (heuristic, 240 ticks) | passes |
| Jonathan reads 20 diary lines | at least a few make him laugh |

A second run with one creator message checks intake only: the message shows up as news, and whatever he does with it is fine.

## Open questions that block stage 2

Each has a recommendation.

Questions 1 to 4 were settled by Jonathan on 7 Dec 2026 (see DECISIONS.md). Engine 3 and 4 are unblocked.

1. **Attention balance. Settled.** Random but balanced, so he is fun to watch and not just working. No fixed share: the split varies from run to run and day to day, inside the band of 20% to 60% workshop. Randomness comes from his drivers and the world (boredom, mood, prices, events), never from a dice roll that picks his action for him.
2. **Workshop actions. Settled.** All four: write, draw, build_page, read. They cost energy, and each one gives him a reason to do it: a project step lifts mood and relieves boredom, a project reaching 5 steps gives a bigger mood lift, and read relieves boredom most and lifts mood a little. His projects and their progress appear in his prompt, so he can see what he has made. Drawings are a text description.
3. **Boredom. Settled.** One boredom value per activity kind and per action. It rises when he repeats, falls when he does something else, and when high it costs mood. The world never refuses an action for boredom. The prompt shows it in words, not numbers.
4. **Mood. Settled.** Moved by trades above or below the 24-tick average, refused haggles, project steps and milestones, rent paid or missed, and creator messages. In stage 2 mood changes nothing mechanical; it shows in the prompt and the log.
5. **Exact numbers.** Engine proposes the energy costs and mood and boredom amounts (a starting point: write 4, draw 4, build_page 6, read 0 energy; no coins in stage 2), tunes them on heuristic runs, and lists them in its handoff. Supplies that cost coins wait for stage 3, when his work can also be sold.
6. **How creator messages reach him.** Recommend a text file `runs/<name>/inbox.txt`, one message per line, read at the next tick, cut to 200 characters, stripped of braces and quotes, and shown once as "A letter from your creator: ...". Never placed in the system prompt.
7. **Code split.** mole.py holds both the world and the prompt, so Brain cannot work without touching `engine/`. Recommend Engine delivery 2 above before any Brain work lands.
8. **Local model choice.** The first run's empty thoughts point at the model as much as the prompt. Recommend Brain compares two local models on the same seed for 48 ticks and picks by empty-thought rate and the split, and that the gate uses the winner. Gemini can replace it later without changing the gate.
9. **Scope wording.** The scope says stage 2 "needs one free API key", and first-week step 3 runs Gemini. We now run a local model. Recommend recording this in DECISIONS.md (done, proposed) and updating the scope document's stage 2 line. Jonathan owns the PDF, so this is a request to him.
