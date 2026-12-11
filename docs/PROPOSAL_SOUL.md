# Proposal: a soul that grows thoughts into beliefs

Planner, 7 Dec 2026. Status: **approved by Jonathan as the first stage 3 delivery, 7 Dec 2026**.

## The idea

A thought that keeps coming back lingers. If it keeps coming back, it becomes an idea he plans around, and an idea he acts on and is rewarded for becomes a belief. Beliefs then colour how he decides and how he writes. Four stages:

| Stage | What it is | How it gets there | Example |
|---|---|---|---|
| 1. Lingering thought | Something on his mind | A topic shows up in 3 of his notes or thoughts in a day | "Pip's worms are always short." |
| 2. Notion | He has put it into words | The nightly reflection names it in one line | "Pip cheats on weight." |
| 3. Idea | Something to do about it | He acts on it at least twice (a project, a trade, a refusal) | "Sell worms to anyone but Pip." |
| 4. Belief | Part of who he is | The idea held for 3 days and the outcomes were not bad | "Shrews cannot be trusted." |

Ideas and beliefs that stop paying off fade back a stage. At most 3 ideas and 5 beliefs at once.

## Scope check

- The scope puts a "trait sheet with a locked core and a nightly rewrite" and "daily memory summaries" in **stages 3 to 5**, and stage 2's brain is "one action per tick, short notes memory". So the soul is not stage 2. It is the natural shape of the stage 3 trait sheet: the locked core is his persona (`brain/prompt.py`), and the editable part is his beliefs.
- It holds the pillars. Beliefs are his own words, shown in public, and the world still decides every action. A belief changes how he weighs options, never what the world allows. A creator or visitor letter can start a lingering thought, but it reaches him only as news, so it can never become an order.
- It helps the "flat character" risk and gives interests a reason: an interest can grow out of a belief ("the moon is worth drawing").

## How it maps to what exists

- **Notes** (`state.memory`, 20 facts written by the Brain) are the raw material for stage 1.
- **Interests** (`state.interests`, named by him) stay as they are. A belief can lead him to name one.
- **Nightly reflection** is new: one extra model call per game day, at night. It reads the day's notes and the current soul and returns promotions, demotions and one-line wordings. That is 1 call a day against 144, so the cost barely moves.
- The **rule brain** gets a simple version (a topic repeated 3 times becomes a notion) so the smoke test still covers it.

## Smallest first version (stage 3, first delivery)

1. Engine: a `soul` list in state (text, stage, since tick, evidence count), a ledger event when a stage changes, a 1-a-day `reflect` hook. Contract v2 or a v1 addition, Engine's call.
2. Brain: the nightly reflection prompt, and his current ideas and beliefs in the tick prompt as his own words.
3. Viewer: a small "On his mind" panel with the four stages. Art: a thought bubble per stage (wisp, cloud, lightbulb, carved stone).
4. Gate for this delivery: in a 10-day model run, at least one thought reaches stage 3, and his diary mentions it in his own words.

## Recommendation

Approve it for **stage 3**, as the first delivery once the stage 2 gate passes. Nothing in stage 2 waits on it. Brain can start writing the reflection prompt now, since it is prompt work, without building it into the world.
