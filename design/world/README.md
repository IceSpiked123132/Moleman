# Big world v0.1: surface + roomy underground (960×540)

![world](world-preview.png)

The world is 3 screens wide and 3 tall. The red lines in the preview are the walk paths. They are not part of the art.

- `world-960x540.png`: the street on top, the same pixels as `design/town/town-960x180.png` rows 0 to 62, so `town.json` places keep their x and y. Below it are three layers, each much deeper than before: layer 1 (y 69–200, warm), layer 2 (200–360), layer 3 (360–540, cool and dark).
- **Tunnels you can walk.** In layers 1 and 2 they are about 36 px tall, and the layer 3 cavern is about 50 px. Mortimer (27×19) and the visitor (12×14) fit with room to spare. Ramps are at most about 40°. Lamps hang along every tunnel.
- **Rooms:** Mortimer's home chamber (desk, shelf, bed, rug, gallery wall), the abandoned rival burrow (KEEP OUT), the crystal cave, and two empty caverns kept for **future underground buildings** (`site_l2`, `site_l3`).
- **Scenery with captions:** drain pipe, lost boot, giant fossil, underground stream, half-buried chest.
- `world.json`:
  - `nav`: nodes and edges along the floors (feet y). Both Mortimer and the visitor walk these. The street joins at the burrow mouth node (471, 67).
  - `home.spots`: desk, shelf, bed, rest, door.
  - `home.gallery` / `home.books`: where to put `../style-board/gallery-N.png` and `book-N.png` as he finishes drawings and chapters.
  - `dig_faces`: where his own tunnels start on each layer. They grow west.
  - Also: `rooms`, `lamps`, `scenery` (with captions), `layers`, `camera` (320×180 view, bounds) and `minimap`.
- `world.tmj`: the same map for Tiled.
- **Minimap:** `minimap.png` is 120×68, 1 px per 8 world px: sky, soil bands, tunnels in grey, home in sand. Markers are in `minimap-markers.png`, 5×5 each: Mortimer (pink), visitor (gold), home. A marker's position on the minimap is its world position / 8.

Mortimer's old home screen (`scene-bg-320x180.png`, the 960×180 town) still works as before. This map replaces both once the Viewer moves to it.

Regenerate: `python design/tools/make_underground.py`. It checks that every walk path runs through open tunnel with at least 26 px of headroom, and that the street is unchanged.
