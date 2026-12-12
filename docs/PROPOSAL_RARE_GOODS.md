# Proposal: a reason to trade jewels

Planner, 12 Dec 2026. Fake money only. Waiting for Jonathan's choice.

## The problem, with numbers

Live ledger, ticks 0 to 162 (about 7 days): 67 write, 19 draw, 14 read, 23 digs (20 on layer 1, 3 on layer 2, **0 on layer 3**), 14 sells (worms, roots, pebbles only), **0 crafts**. He has never held a crystal, fossil, trinket or jewel.

Why: the rare goods are only ever worth coins, and coins are only ever worth rent. Layer 3 costs 18 energy with an 8% cave-in, and the workshop (4 energy, a mood lift, a milestone) beats it every time for a mole who already makes rent from worms. A jewel is just a very hard way to get rent money. He is a writer with a chair problem, not a jeweller.

Crafting does pay, on paper: a jewel (1 crystal + 2 pebbles, about 40 coins of parts) sells to Madame Vole for about 57. Nobody tells him, and he never gets the crystal.

## Option A: the curio shelf (recommended)

Rare goods he **keeps** sit on a shelf in his burrow and feed the thing he actually loves, the workshop.

- No new action. Any crystal, fossil, trinket or jewel in his inventory counts as on the shelf.
- Each kind inspires one kind of work: fossil makes writing cost 1 less energy, crystal does the same for drawing, trinket for building pages. A jewel gives +1 calm per tick at rest and "a mole of means" in the landlord's letters (status, no money).
- He sees it as words: "On the shelf: a fossil (your chapters come easier)." The layer 3 dig preview says "a fossil would inspire your writing" while that shelf spot is empty.
- The hard bit is the good bit: when rent is short he must choose between the chair book and the fossil. Selling a curio to pay the landlord is a diary entry waiting to happen.
- The padlock (PR 50) turns the shelf off while he owes rent, so hoarding can't beat rent.

Cost: Engine about a day (shelf effect, previews, observation line, CONTRACTS v1 addition, tests). Brain one prompt line. Viewer draws the shelf with the existing goods sprites. Art has the icons already.

Risk: he hoards and never sells. Fine for the story; the rent padlock forces sales when it matters.

## Option B: commissions

Every 2 days or so a trader posts an order: "Madame Vole wants one jewel by Day 9 for 85 coins (a wedding)." It shows in his news and as an option once he can fill it. Missing it makes the trader a little cooler toward him.

- Gives deadlines, a reason to dig deep and craft, and funny clients.
- More market talk in his voice, which Jonathan has asked to keep down.
- Engine about a day; Brain a news line.

## Option C: a nest egg

Bram starts selling trinkets and jewels. With the drifting prices (PR 53) a jewel becomes savings: buy low, keep it, sell when rent rises.

- Real use for the new market board.
- Pulls his attention to prices, the opposite of the goal, and a model is bad at timing markets. Not recommended.

## Recommendation

**A, the curio shelf.** It points the rare goods at the workshop he already spends 80% of his time in, so the pull is real, and it creates the best kind of decision (the fossil or the rent). B can follow later as a story layer on top.

## If chosen: change requests

- Engine: shelf effect in `engine/world.py`, observation line, layer 3 and craft previews name the shelf, CONTRACTS.md v1 addition, a test that a fossil lowers write cost and the padlock turns it off.
- Brain: mention the shelf in the prompt as words, no numbers.
- Viewer: a shelf in the burrow scene, items from `goods.png`.
- Check after a day live: at least one layer 3 dig and one craft per 2 days; workshop share stays in its band.
