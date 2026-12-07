# Mortimer sprite sheet v0.1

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
| celebrate | 4 | 8 | no | jump, coins pop |
| sulk | 2 | 2 | yes | the tiny violin |

Regenerate: `python design/tools/make_mortimer_sprites.py` (checks every pixel is on the palette, every frame is filled and grounded).
