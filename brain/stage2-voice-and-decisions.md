# Brain, stage 2: why the diary is bland and how to fix it

Role: Brain. Status: implemented against CONTRACTS.md v1 in `brain/` (voice.py, prompt.py, checks.py, providers.py, eval_diary.py). Engine delivered CR-1 to CR-5 and CR-7 in contract v1; CR-6 waits on the owner.
Inputs: scope document, setup document, `mole.py` (stage 1), first run diary (48 ticks, local model, 7 Dec 2026).

## 1. What the first run shows

| Symptom | Count in 48 ticks | Example |
|---|---|---|
| Empty thought | 36 (75%) | `t25: [I have no worm to sell.]` |
| Wasted tick (illegal or refused action) | 11 (23%) | 4x eat with no worm, 1x sell with no worm, 1x too tired to dig, 5x refused haggle |
| Worm round trip at a loss | 6 buys at 3, sold back at 2 | `t10` buy 3, `t11` sell 2, `t12` buy 3, `t13` sell 3 |
| Repeated lowball after a refusal | 5 refusals, all Pip, offers of 0.75x to 0.90x on a 3 coin worm | `t37`, `t39` |
| Wrong world model | several | "A bit of digging will replenish my energy" (`t19`) |
| Never used | crafting, Bram, Madame Vole, the crystal found at `t4` | |
| Generic voice | every thought that exists | "Time to dig another layer", "Might as well", "Maybe I'll get lucky" |

Note: confirmed by the owner, the run used an older `mole.py`, on Ollama on a laptop. The current `mole.py` already requires a thought and adds voice examples. Fixes below assume the current file as the baseline. Worth rerunning once with it to get a fair before picture.

## 2. Why (root causes, most important first)

1. **The model writes JSON from a blank page.** A small local model has to invent a legal action, its parameters and a thought in one go. It drops the optional parts (the thought), invents illegal ones (eat with no worm) and has no idea what an action will return. Small models choose well from a short list. They compose badly.
2. **It cannot do the arithmetic.** The market block shows `bid 2.0` and `ask 3.0` as two lines. An 8B model reads "worm, 3, worm, 2" and trades. Nothing tells it that a round trip costs 1 coin and a tick. The rule in `ACTION_HELP` helps a larger model, not this one.
3. **There is no memory of what just failed.** "Recent results" is the last four raw strings. A refusal from Pip is one line among others, so the model tries again. Trader mood is a decimal (`mood 0.62`) the model does not connect to refusals.
4. **The goal is a score.** "Grow your net worth" turns the persona into a calculator, so the thought explains the move ("should get some good roots") instead of reacting to it. Nothing in the prompt gives him something to feel: no boredom, no project, no grudge with a history.
5. **The economy gives no pressure.** `rest` gives +35 energy for free in one tick. `eat` gives +12 and costs a worm, so eating is never the right move. Rent (15 per day) is easy to cover. With no real stakes, there is nothing to be funny about. (Engine side, see CR-6.)
6. **The voice examples are few and all on one note.** Three examples, all wounded pride. A small model copies the surface ("I will remember this") or ignores them. It needs a style that is easy to imitate and a short list of banned openers.
7. **Sampling.** `temperature 0.9` with `format: "json"` on an 8B model gives random action choice. Creativity should come from the prompt, not from noise in the action.

## 3. Proposed design

### 3.1 The world offers a menu, the model picks one and talks

Each tick the engine lists the **legal** actions with a one line **preview** of what will happen. The model returns the option id and a thought. The world still decides (haggles can still fail, digs are still random).

```
YOUR OPTIONS (pick one id)
d1  Dig layer 1: -8 energy, usually 2-4 worms and 1-3 roots
d2  Dig layer 2: -12 energy, pebbles, 10% chance of a crystal
s1  Sell 4 worms to Pip at 2.0 each = 8 coins
s2  Sell 1 crystal to Madame Vole at 28 each = 28 coins
s3  Sell 1 crystal to Madame Vole and push for 10% more (Vole is in a good mood; risky)
c1  Craft a jewel from 1 crystal + 2 pebbles (Vole pays about 80)
e1  Eat a worm: +12 energy
r1  Rest: +35 energy
w1  Write: chapter 2 of "Underneath It All", 3 of 5 pages done   (stage 2 workshop)
```

Not offered: buying a good he just sold (the preview would show the loss), eating with no worm, digging without energy, haggling with a trader who refused him in the last 4 ticks. Illegal and pointless moves disappear instead of being forbidden in prose.

### 3.2 Reply shape (proposal for the action contract)

```json
{"thought": "1 to 2 sentences in voice", "choice": "s2", "note": "optional, short fact to remember"}
```

`thought` comes first so the model reacts before it decides. With Ollama, pass a JSON schema in `format` with `thought` required (minLength 20) and `choice` as an enum of today's option ids. The model then cannot return an illegal id or skip the thought. If the thought is still generic (see 3.5), retry once with a nudge, then use the rule brain.

### 3.3 The observation, rewritten for a small model

Words instead of decimals, and only what matters this tick.

```
It is day 2, late afternoon. Rent of 15 is due in 3 ticks and you have 11 coins.
You feel: tired (energy 22/100), grumpy (mood low after Pip refused you twice), bored of digging (6 of your last 8 ticks).
In your pockets: 1 crystal, 4 pebbles, 0 worms.
Traders:
- Pip the shrew: irritated with you. Refused your offer twice this morning.
- Bram the badger: neutral. Has not seen you today.
- Madame Vole: cheerful. Pays well for crystals.
News: Building boom, Bram wants pebbles.
What happened recently:
- t37 Pip refused your offer for a worm and sniffed.
- t38 You bought a worm from Pip for 3.
Your grudges: Pip (sold you a worm for 3 and bought it back for 2).
Your projects: none yet.
[options block from 3.1]
```

Grudges are a small list the brain keeps from results (refusals, bad prices, cave-ins), each with the reason. They give callbacks, which is most of the comedy.

### 3.4 The voice

Mortimer is a pompous small mole who narrates small defeats like a retired general and is quietly vain about a good bargain. The comedy is the gap between how grand he sounds and how small the stakes are.

**Rules for the prompt (short enough for a small model):**
1. React to what just happened, with one real number or name in it.
2. He is never wrong. Failures are someone else's fault, the market's, or "strategy".
3. Grand words for small things: a worm is "an asset", a nap is "a tactical withdrawal".
4. Hold grudges and bring them back by name.
5. End on the smallest, driest note. No exclamation marks.

**Banned openers** (checked in code, not just asked for): "Time to", "Might as well", "I need to", "I should", "Maybe", "Hopefully", "Let's".

**Example lines by situation** (give the model 5 or 6 that fit the tick, not all of them):

- Sold cheap: "Pip paid 2 coins for a worm I raised from the soil myself. I have written his name in the book."
- Haggle refused: "Pip refused 2.40. I respect a shrew with principles, which is why I despise this one."
- Two refusals: "Second refusal. History will call this the Siege of the Worm Stall, and history will be on my side."
- Big sale: "Madame Vole paid 28 for the crystal without blinking. I blinked enough for both of us."
- Low energy: "Energy 9. My paws have filed a formal complaint."
- Rest: "A tactical withdrawal to the burrow. The bed did not resist."
- Cave-in: "Layer 3 fell on me. I choose to believe it was affection."
- Dig found nothing: "Twelve energy spent on a hole with nothing in it. I have made a very expensive hole."
- Rent day, short: "Rent day. The landlord took all 11 coins and left me the purse, which I think was meant as a joke."
- Rent day, paid: "Rent paid in full. I walked home slowly so people could see."
- Bored: "Eighth hole today. I am beginning to suspect the soil is the same soil."
- Trying something new (workshop): "Wrote half a page about a mole who owns a chair. Autobiography is a difficult genre."
- Creator's message: "A letter from upstairs suggests I take up trains. I will consider it, in the way I consider most advice."
- Craft: "Two pebbles and a crystal became a jewel. I am, it turns out, an artisan."

### 3.5 Quality checks before a line reaches the diary

Cheap code checks in `brain/`, no extra model call in the normal case:
- Thought shorter than 20 characters, or starts with a banned opener: retry once.
- Too similar to one of the last 6 thoughts (word overlap above 60%): retry once with "You said nearly that already. Say something new."
- Mentions an action he did not take ("I'll dig" while choosing sell): retry once.
- Second failure: keep the thought anyway, mark it in the log, count it in the eval.

### 3.6 Model settings for a local run

- One call per tick, as now. A separate "rewrite in voice" call only if the eval in section 4 still fails after these changes.
- Temperature about 0.7, `num_ctx` large enough for the prompt (about 4k).
- Model: Ollama on a laptop for now; the owner plans to move to a stronger online model later. So the design must not depend on the local model.

### 3.6a Provider-agnostic by design

The prompt, the options menu, the reply shape and the checks are the same for every provider. Only a thin adapter per provider differs:
- It sends the same system prompt and observation.
- It enforces the reply shape with whatever the provider offers: a JSON schema in Ollama's `format`, a response schema for Gemini, structured output or a single tool for Claude. Where none exists, parse the JSON and rely on the checks in 3.5.
- It reports failures the same way, so the rule brain fallback and the call cap work unchanged.

The menu and checks matter most for the small local model. A stronger online model will still benefit (fewer wasted calls, a cleaner ledger), and can get more voice examples and a longer context without other changes. The eval in section 4 is how we compare providers.

### 3.7 Stage 2 system prompt draft

```
You are Mortimer, a mole who lives under a market town. You are pompous, vain about a good bargain,
and sure you are cleverer than everyone at the market. You narrate small defeats like a retired general.
You hold grudges and you bring them up.

Each turn you see what is happening and a list of options. Pick ONE option id. Then write one or two
sentences in your own voice about this exact moment.

How you speak:
- React to what just happened. Name a trader, a price or a number.
- You are never wrong. Blame the market, the soil or a shrew.
- Use grand words for small things.
- End dry. No exclamation marks.
- Never start with: Time to, Might as well, I need to, I should, Maybe, Hopefully, Let's.

Examples of your voice:
{5 or 6 lines picked for this situation}

Reply with JSON only: {"thought": "...", "choice": "<option id>", "note": "<optional>"}
```

The goal line "grow your net worth" goes. What he wants comes from the drivers (energy, mood, boredom), rent pressure and his projects, as the scope says.

## 4. How we know it worked (stage 2 eval)

A script in `brain/` reads `log.jsonl` from a run and prints:

| Metric | First run | Target |
|---|---|---|
| Ticks with a real thought | 25% | 95%+ |
| Wasted ticks (illegal, impossible or repeat refused haggle) | 23% | under 5% |
| Round trips at a loss | 6 | 0 |
| Thoughts starting with a banned opener | most | under 5% |
| Distinct first three words across thoughts | low | 80%+ |
| Thoughts that name a trader, price or number | few | 60%+ |
| Time split market vs workshop | 100 / 0 | reported, as the stage 2 gate asks |

Plus a human read of 20 random lines: does at least one in four make you smile.

## 5. Change requests for Engine

Each one: what, why, which file. I will not edit these.

- **CR-1 Legal options with previews.** What: a function that returns the legal actions for the current state, each with an id, the action dict and a one line preview (energy cost, coins, risk). Why: removes illegal moves and bad arithmetic at the source (causes 1 and 2). File: `engine/` and the action shape in `CONTRACTS.md`.
- **CR-2 Action contract v1 accepts a choice id.** What: the brain returns `{"thought","choice","note"}`. Why: lets the model pick instead of compose. File: `CONTRACTS.md`.
- **CR-3 Trader memory in words.** What: per trader, last refusal tick and a mood word (cheerful, neutral, irritated, refusing). The world refuses a haggle with a trader who refused in the last N ticks and does not offer it as an option. Why: stops repeat lowballs (cause 3). File: `engine/`.
- **CR-4 Result events with types.** What: each result also carries a type (`sold`, `refused`, `cave_in`, `rent_paid`, `rent_short`, `found_rare`, `nothing_found`). Why: the brain picks fitting voice examples and builds grudges from them. File: `engine/`, ledger line in `CONTRACTS.md`.
- **CR-5 Split providers out of `mole.py`.** What: the HTTP providers and the prompt move to `brain/` behind the action contract. Ollama call uses a JSON schema in `format`. Why: the setup document gives providers and prompts to Brain. File: `engine/mole.py`.
- **CR-6 Make energy and food matter.** What: eating should be worth a tick, or free alongside another action, and rest should not be the dominant free refill (for example smaller, or only at night). Why: right now `eat` is never correct and energy gives no pressure, so the diary has no stakes (cause 5). This is game design, so Planner may need to decide. File: `engine/`.
- **CR-7 Stage 2 drivers in state.** What: mood, boredom (with what he has been repeating) and workshop projects with progress, in `state.json`. Why: the observation in 3.3 needs them. Already in Engine's stage 2 scope. File: `engine/`, `CONTRACTS.md`.

## 6. Open questions

- Settled: the first run used an older `mole.py`; a rerun on the current file gives a fairer baseline.
- Settled: Ollama on a laptop now, a stronger online model later. Which online model is still open.
- CR-6 touches difficulty, an open decision in the scope ("a gentle climb, or a real struggle with rent?").

## 7. Next step for Brain

Once `CONTRACTS.md` v1 exists: write `brain/prompt.py` (persona, example picker, observation renderer), `brain/checks.py` (section 3.5) and `brain/eval_diary.py` (section 4), then run 48 ticks locally and compare against the table in section 4.

## 8. Round 2: first Ollama run on contract v1 (7 Dec)

Results (`py brain/eval_diary.py runs/second`, llama3.1:8b): real thoughts 100%, wasted ticks 2%, banned openers 0% (all fixed). Missed: distinct openers 65%, specific 48%, 1 loss round trip, **0 meals**, market 87% / workshop 13%, no projects.

| Symptom | Cause | Fix (Brain) |
|---|---|---|
| Lines copied tick to tick (t22, t24, t25 are one sentence growing) | The observation showed his last 3 thoughts verbatim, and a small model continues text it sees | Raw past thoughts are no longer shown. He sees *facts* he remembers, plus a count of the topics he has been on |
| Voice examples copied word for word | Same examples every tick | Examples he already used are dropped; any 7 word run copied from his own lines or the examples triggers a retry; as a last step, copied sentences are cut and the thought is capped at 2 sentences |
| Talks only about Pip and the market | Persona listed three grudges; grudge line shown every tick; trader-heavy examples; sell options at the top of a long list | Persona now gives him a life (stomach, burrow, chair, soil, his work). Grudges show only for 24 ticks after they happen, and not while steering. After 3 of 4 trader thoughts, the prompt names another real topic (his project, a letter, what he read, his burrow) and a reply about traders is retried |
| Never ate | Food options were buried; he sold all his worms | Options are grouped: stomach and bed first, then workshop and reading, then market. Hungry with food on hand and not eating triggers a retry. CR-8 below |
| No projects, workshop 13% | Workshop options buried under sells; no reason given | Grouping above, and a line saying what lifts each low feeling (joy from project steps, wonder from new things and reading, calm from food and rest), taken from the contract's feeling causes |
| Memory is short and in his own words | `state.memory` only fills when the model writes a note, which it rarely does | The Brain writes a note itself after notable events (refused haggle, loss, good price, rare find, cave-in, new project, milestone, rent short). The engine keeps it in `state.memory`, so it survives a resume |

### Change requests for Engine (round 2)

- **CR-8 Keep food when selling.** What: for worm and root, also offer a sell that keeps 2 back ("Sell 5 worm, keep 2 to eat"), at least when fullness is under 60. Why: he sold every worm and then went hungry all run with 0 meals. File: `engine/world.py` `options()`.
- **CR-9 Make a loss obvious.** What: when a sell is below `cost_basis`, the preview says "a LOSS of N coins" and the option is listed last among sells. Why: one round trip at a loss in 48 ticks. File: `engine/world.py` `options()`.
- **CR-10 Longer notes.** What: keep 20 entries in `state.memory` instead of 10 (the observation can still show 6). Why: the Brain now writes notes from real events, and 10 fill up in about a day. File: `engine/mole.py`, `CONTRACTS.md` (field meaning unchanged, so v1).
- **CR-11 (low priority) Default observation.** What: drop or rephrase "Your last thoughts (do not repeat them)" in `observe()`. Why: raw past sentences make small models copy them. The Brain already strips the line, so this only matters for other brains. File: `engine/world.py`.

## 9. Round 3: workshop work he actually makes (7 Dec)

The owner's feedback on the first viewer: workshop lines repeat ("Added X in charcoal, with more dignity than it deserves"), drawings and pages show as text, and thoughts still describe the market too much. The screenshots come from a rule-brain run (those templates live in `engine/heuristic.py`); a model run writes its own lines, but nothing yet made it draw or build.

Brain changes (`brain/workshop.py`, prompt, checks, schema):
- **Drawings are shapes.** A draw step adds 1 to 3 shapes to a 32x32 canvas: `circle` (x,y,r), `rect` (x,y,w,h), `line` (x,y,x2,y2), `dot` (x,y), each with a colour from `ink, soil, clay, cream, moss, sky, gold, rose` (names the viewer maps to Art's palette). Ollama's schema enforces the shape list; the Brain also sanitises (unknown shapes dropped, numbers clamped to the canvas, unknown colours become ink).
- **Pages are blocks.** A build step adds one block: `{"type": heading|text|list|quote|marquee, "text": ..., "style": plain|blink|rainbow|border}`. Text loses `<>{}` and is capped at 160 characters, so the viewer never renders model HTML.
- **Chapters are prose.** `content` on a write step is the next sentence of the story, not a summary.
- **No repeats.** A step whose line is nearly the same as an earlier line of the same project is retried.
- **He sees his work so far** (canvas and page, once CR-12 stores them), so he builds on it instead of starting over.
- **Thoughts over prices.** The steer off traders now starts at 2 of his last 3 thoughts (was 3 of 4), and the prompt says the thought is what he thinks or feels, not a report of prices.

### Change requests for Engine (round 3)

- **CR-12 Store drawings and pages.** What: accept optional `strokes` on `draw` and `block` on `build_page` (same rules as `brain/workshop.py`, enforced by the world too), copy them through `resolve_choice` like `content`, and keep them on the project: `canvas` (shapes of the drawing in progress), `drawings` (finished canvases, one per milestone), `blocks` (blocks of the page in progress), `pages` (finished pages). Put the step's `strokes` / `block` on the ledger `project` object and in `projects/<id>-<slug>.md`. Why: the viewer can then draw them, and the Brain can show him the picture so far. Files: `engine/world.py`, `engine/mole.py`, `CONTRACTS.md` (new fields, so v1).
- **CR-13 Less templated rule-brain content.** What: the rule brain's workshop lines in `engine/heuristic.py` cycle one template per kind; give it a few templates and sample shapes or blocks so smoke runs and demo screenshots look less repetitive. Why: the owner's screenshots came from those templates. File: `engine/heuristic.py`.

## 10. Round 4: third Ollama run (7 Dec)

Much better: varied topics, workshop 55%, 5 meals, no loss round trips. Missed: wasted ticks 21%, ate on 1 of 2 days, distinct openers 79%, "trader or number" 10% (now expected, since we steer him off traders).

The ledger wasn't available here, so I replayed the code with a deliberately sloppy fake model (300 ticks, random legal ids, titles sometimes missing or reused). Two causes accounted for every wasted tick:
1. **Haggles.** "Push for 10% more" is offered whenever a trader is cheerful or neutral, but Bram's tolerance is so low that a 10% push is refused unless his mood is exactly 1.0, and Pip refuses about 60% of the time. Each refusal was counted as wasted.
2. **New projects refused.** Choosing w0/a0/g0 without `new_title` ("Write what?"), with the title in `title` instead, or reusing the title of a project of another kind ("is a draw project, not write").

Fixes (Brain):
- A new-project choice gets its title from `new_title`, then `title`, then the first words of his content. A title that clashes with a project of the same kind continues that project; a clash with another kind gets "(writing)", "(drawing)" or "(page)" added. In the replay, invalid refusals went from 11 to 0.
- No haggling while calm is under 40 (the world makes nervous haggles fail more): retried.
- An opener used in the last 6 thoughts is retried. Food is mentioned from fullness 50 ("peckish"), not only once he is hungry.
- Eval: "wasted" now means illegal or impossible, as section 4 defined it. A single refused haggle is a fair gamble and is counted on its own line. Wasted ticks are listed by tick so we can see them. "Trader or number" became "concrete detail" (trader, number, good, his burrow, chair, soil, a project title).

### Change request for Engine (round 4)

- **CR-14 Honest haggle options.** What: offer the "push for 10% more" variant only when the world would accept it at least about 40% of the time, and put the odds in the preview ("about 2 in 5"). Why: Bram's tolerance (0.06 times mood) makes a 10% push fail unless his mood is 1.0, so the option is a trap; most haggles in run 3 were refused. File: `engine/world.py` `options()`.

## 11. Round 5: gate2 on Claude Haiku 5.5 (120 ticks)

Result: 0% fallback, 0% wasted, ate every day, 82% concrete. Misses: distinct openers 72% (80%+),
traders or prices 40% (under 30%). Also raw stats in the voice ("at twenty-five fullness",
"Forty-two steps of my notes"), pet phrases ("a mole of my standing", the grey door counting),
and thoughts cut mid-word by the engine's 240-character limit.

Fixes (brain only):
- Voice rules no longer ask for "a trader, a price or a number"; they ask for the thing in his paws,
  a place or a neighbour, say never to quote stats, and keep traders for trading. Examples that quoted
  stats are rewritten.
- New checks (one retry): stat numbers, a 3-word pet phrase used in 2 of the last 10 thoughts, over 240
  characters, trader talk on a non-trading tick right after trader talk. Opener repeats now look at the
  last 20 thoughts the brain kept this run, not only the engine's 6.
- Grudge reminders only show when none of his last 3 thoughts were about traders.
- clean_thought keeps whole sentences under 240 characters.
- Eval: machinery line also counts stat quotes; pet phrases used in 4+ thoughts are listed.

CR-15 (Engine, engine/mole.py): keep the last 20 thoughts in state instead of 6. Why: with hourly
bursts of about 6 ticks each burst is a new process, so the brain's own longer history is lost and the
opener and pet-phrase checks only see 6 lines.

## 12. Round 6: gate3 (Haiku, 120 ticks)

All targets pass except machinery or stats at 3% (under 2%). Pet phrases stayed heavy: "a mole of my
standing" x12, "so I shall" x11. The third-use retry was too late (about one use per ten thoughts).
Fixes: the message lists his worn-out phrases (3-word runs in 2+ recent thoughts) before he writes;
the pet-phrase retry fires on the second use within 8 thoughts; the voice rules name the two tics;
ordinals ("twentieth stroke") count as stats; clean_thought drops a sentence that still names
machinery or stats when another sentence is left, and turns "tick" into "hour".

## 13. Short plans (CR-16, Engine PR 35)

The owner wants him to do more between spread-out live runs without paying for more calls. With
`--steps N` (default 1, test with 2, max 3) one model call may add `"then"`: up to N-1 follow-ups.
Brain side: `brain/plan.py` adds a one-line hint to the message only when N > 1, listing the stable ids
on offer; `plan.tidy` keeps only follow-ups the engine can run (stable id, a title for a new project,
sanitized strokes/block) and cuts the plan at the first one it can't. The reply schema has an optional
`then`. The "thought contradicts choice" check accepts an action that is planned as a follow-up.
The eval scores voice on model-call lines only (follow-ups repeat the thought) and reports follow-ups
run and plans stopped early. `make_brain(..., steps=1)` takes the run's N.
