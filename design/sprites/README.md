# Sprites v0.1

Built on the approved style board (palette v0.1, one key light from the upper left).

![preview](mortimer-preview.gif)

- `mortimer.png`: the sheet. 32×32 frames, one row per state, facing right. Flip horizontally for left.
- `mortimer.json`: Phaser JSON-hash atlas (`frames`), plus `animations` with frame keys, frame rate and repeat, and `meta.frame.feet_y` (row 31) for placing him on the floor.
- `mortimer-preview.png` (labelled, ×6) and `mortimer-preview.gif` (all states animated, ×4).

| State | Frames | fps | Loop | Gag |
|---|---|---|---|---|
| idle | 2 | 2 | yes | breathing |
| walk | 4 | 8 | yes | bob and paddle |
| dig | 4 | 10 | yes | dirt flies backwards |
| carry | 2 | 4 | yes | sack on his head, "oof" mouth |
| sleep | 2 | 1 | yes | Z's |
| write | 2 | 3 | yes | quill and notebook |
| draw | 2 | 3 | yes | easel, paint dabs |
| build | 2 | 4 | yes | hammer and spark |
| celebrate | 4 | 8 | no | crouch, leap holding a big coin up, sparkle, land |
| sulk | 2 | 2 | yes | the tiny violin |
| eat | 3 | 4 | no | worm: lift, chomp, crumbs |
| eat_root | 3 | 4 | no | root: same, roots are food now |

Regenerate: `python design/tools/make_mortimer_sprites.py` (checks every pixel is on the palette, every frame is filled and grounded).

## Moves
![moves](moves-preview.gif)

`moves.png` / `moves.json` (`design/tools/make_mortimer_moves.py`): 26 more moves of the same mole, 32×32, facing right.
- **What he does**: `read`, `letter`, `fish`, `haul`, `set_bone`, `haggle`, `climb` (from behind), `hop`, `bonk`, `treasure_crystal|fossil|jewel`, `gaze` (nose on the shop glass).
- **Habits**: `blink`, `polish`, `scratch`, `yawn`, `sneeze`, `count`, `stare` (he looks at you), `dance`.
- **Breaks**: `think` and `crumple` (writing), `squint` (drawing), `snore` and `sprawl` (sleeping).
- An animation's `frames` is a sequence that repeats and holds drawn frames. `meta.hat` says per frame how far his head is from the idle pose, so the top hat stays on (null: no room for it). `meta.top` is the highest row a move reaches, so the thought bubble stays clear of it.

## Feelings and stat bars (needs-and-feelings proposal, approved 7 Dec 2026)
- `feelings.png` / `feelings.json`: 2-frame loops plus a 16×16 portrait for the panel, for joy (smug, heart), calm (eyes closed, tea), wonder (wide eyes, star), rattled (calm < 30: twitchy whiskers, sweat, "!!"), flat (wonder < 20: slump, rain cloud), hungry (fullness < 30: frown, belly rumble, dreams of a worm). `meta.show_when` gives the thresholds.
- `ui.png` / `ui.json`: 9×9 icons and a 60×9 bar frame with quarter ticks, plus a 56×5 fill strip for energy (gold, lightning), fullness (pink, worm in a bowl), joy (brick, sun), calm (leaf), wonder (ice, sparkle). Fill width = round(56 × value / 100). Mood has no bar: the face shows it. Every bar has an icon, a label and ticks, so nothing relies on colour alone.
- Suggested face priority when several apply: hungry, rattled, flat, then the highest feeling at 60 or more, else idle.

## Traders, goods, tiles
- `traders.png` / `.json`: Pip the shrew (striped apron), Bram the badger (bandit stripe, blue apron, frown), Madame Vole (berry shawl, pearls, lorgnette). 24×32, idle and talk animations.
- `goods.png` / `.json`: worm, root, pebble, crystal, fossil, trinket, jewel, coin. 16×16.
- `tiles.png` / `.json`: surface, layer 1/2/3 soil (2 variants each), dithered layer edges, tunnel, crack overlay, room floor, wall, lamp, shelf, bed, framed drawing. 16×16, seamless (see `tiles-tiled-x4.png`).

Regenerate everything:
```
python design/tools/make_style_board.py
python design/tools/make_mortimer_sprites.py
python design/tools/make_world_sprites.py
python design/tools/make_feelings_ui.py
```

## Mind stages (CR-19, stage 3 soul)
- `mind.png` / `mind.json`: `mind_lingering` (wisp), `mind_notion` (cloud), `mind_idea` (lightbulb), `mind_belief` (carved stone). These are 9×9, the same size as the stat icons in `ui.png`. There is also a 16×16 thought bubble per stage, `bubble_<stage>`, for the world when a thought moves up. The lingering icon is faint on purpose: it is half a thought.

## Underground platformer tileset
- `underground.png` / `underground.json` (Phaser atlas) / `underground.tsj` (Tiled tileset), 16×16 tiles.
- Per layer (`l1_`, `l2_`, `l3_`): `fill`, `top` (floor, air above), `bottom` (ceiling), `left` (air to the left, lit), `right` (shaded), outer corners `tl tr bl br`, inner corners `itl itr ibl ibr`, and `back` (the tunnel back wall, not solid).
- Props: `plank` (one-way platform), `beam`, `beam_h`, `ladder`, `lamp`, `roots`, `crystal`.
- Outer and inner corners have a few transparent pixels, so draw `l?_back` behind them.
- `meta.solid`, `one_way`, `climb` and `layers_y` say which is which and where each layer sits in `design/world`.

Regenerate: `python design/tools/make_mind_and_tiles.py`
