# Proposal: core needs and feelings (stage 2)

Planner, 7 Dec 2026. Status: **approved by Jonathan for stage 2, 7 Dec 2026**. Answers CR-6 (eating is pointless while rest is free).

## The problem

Today rest gives +35 energy for free and eating a worm gives +12, so food never matters. Mood is one number, so a good deal and a finished chapter feel the same to him.

## The shape: two core needs, three feelings, one mood

| Layer | Stat | What it means |
|---|---|---|
| Core | **Energy** (exists) | Can he act? Digging and workshop steps spend it. |
| Core | **Fullness** (new, 0..100) | Has he eaten? Drops every tick, faster when digging. |
| Feeling | **Joy** | Things going well: good deals, finished work, a nice meal. |
| Feeling | **Calm** | No pressure: rent covered, no refusals, a full belly, rest. |
| Feeling | **Wonder** | Something new: a new project, a rare find, reading, a letter. |
| Summary | **Mood** (exists) | The average of joy, calm and wonder. Kept so the contract and the viewer still have one number. |

Boredom stays as it is (per activity kind). Wonder is its opposite in spirit: novelty raises wonder, repetition raises boredom.

## What feeds what

**Fullness, the reason to eat**
- Drops 2 a tick, 3 when digging. Eating a worm +25, a root +15 (roots become food too).
- Below 30 he is hungry: rest gives +15 energy instead of +35, and calm drops 2 a tick.
- It never kills him and never refuses an action (death is out of scope). Hunger only makes everything worse.
- Buying worms from Pip now has a purpose, which ties food back into the market.

**Feelings move the core**
- Calm: at 60 or more, rest gives +5 extra energy. Under 30, haggles are more likely to fail (nerves).
- Joy: at 60 or more, workshop steps cost 1 less energy. Happy moles make things.
- Wonder: at 60 or more, boredom rises half as fast. Under 20 he is "flat", and the prompt says so.

**What moves the feelings**

| Source | Joy | Calm | Wonder |
|---|---|---|---|
| Good / poor price vs average | +3 / -3 | | |
| Selling below what he paid | -4 | -2 | |
| Haggle refused | | -4 | |
| Rent paid / short | +2 | +4 / -10 | |
| Eat (when not full) | +2 | +2 | |
| Rest | | +3 | |
| Rare find, cave-in | +2 / -2 | / -6 | +4 / |
| Project step | +2 | | +1 |
| Milestone (chapter, drawing, page) | +8 | +2 | +2 |
| Start a new project | | | +6 |
| Read | | +3 | +4 |
| Creator letter | +2 | | +5 |
| Bored of what he just did | -3 | | -2 |

All three drift toward 50 each tick. The numbers are a starting point: Engine tunes them on heuristic runs.

## Why this helps the hobbies

The market mostly pays in joy and costs calm. The workshop pays in joy and wonder, and reading in calm and wonder. So when rent pressure eats his calm, reading looks good. When he has been trading for days and wonder is flat, a new project looks good. That gives the "random but balanced" split a cause he can explain in his diary, instead of a dice roll.

## Fit with what exists

- **Contract.** Adds `fullness` and `feelings` {joy, calm, wonder} to state and the ledger, and a `stat` on each mood cause. `mood` keeps its name and becomes the average, so Brain and Viewer keep working. Rest and eat change their effects, so Engine decides whether that is v1 (added fields) or v2 (changed meaning), and says so in the changelog.
- **Engine PR 4.** Mood and boredom are built. This adds fullness, splits mood causes across three feelings, and adds the four effects on the core.
- **Brain.** Feelings and hunger appear in his prompt as words ("hungry", "rattled", "dull as a wet Tuesday"), never numbers.
- **Art.** Each feeling needs a face: joy smug, low calm twitchy whiskers, wonder wide eyes. Three bars like Pino's, plus fullness.

## Scope check

The scope's stage 2 lists energy, mood and boredom. Fullness and the three feelings are new, so this changes the scope:
- It holds the pillars: every feeling traces to an outcome, the world still decides, and no need can kill him.
- "A flat character" is a listed risk, and this is a mitigation for it.
- It does not change the stage 2 gate. Add one check: he eats at least once a day, and rest is not his only energy source.

Recommendation: approve for stage 2. If it should stay smaller, take only fullness now (fixes CR-6) and move joy, calm and wonder to stage 3.
