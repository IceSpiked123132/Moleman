# Town map v0.1 (wide, walkable)

![town](town-preview.png)

- `town-960x180.png`: three screens wide, one screen tall. Opaque, palette only.
  - x 0..320 **Old Town**: bakery (BREAD), sock shop, the LOST notice board, wishing well, Town Hall, a bench. Underground: an old drain pipe, a lost boot, a giant fossil, an underground stream.
  - x 320..640 **Mortimer's home screen**: exactly `design/style-board/scene-bg-320x180.png`. Every viewer coordinate there gets `+home_x` (320).
  - x 640..960 **Edge of town**: TEA house, TOWN LIMIT, fence, pond, meadow, MORE DIRT sign. Underground: an abandoned rival burrow (KEEP OUT), a half-buried chest, a crystal cave.
- `town.json`: `home_x`, `ground_y`, the visitor's walk line, a blocked span (the pond), camera bounds and start, and `places` (surface, with a funny caption to show when the visitor is close) and `underground` spots (for later reveals).
- `town.tmj`: the same as a Tiled map (60×12 tiles of 16 px, image layer + object layer) for editing in Tiled.
- Visitor sprite: `design/sprites/visitor.png` / `.json`, a rabbit tourist with a sun hat, a loud shirt and a camera. 12×14, facing right, `visitor_idle` (2) and `visitor_walk` (4).

The underground spots are scenery only: nothing in the engine knows about them. If Mortimer should ever find the chest, that is an Engine change.

Regenerate: `python design/tools/make_town_map.py`
