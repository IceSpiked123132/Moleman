"""Stage icons for the Mind tab (CR-19) and a platformer tileset for the underground.

Usage:  python design/tools/make_mind_and_tiles.py [--out design/sprites]
Writes:
  mind.png / mind.json            9x9 stage icons (UI kit size) + 16x16 in-world bubbles, per stage:
                                  lingering (wisp), notion (cloud), idea (lightbulb), belief (carved stone)
  mind-preview.png
  underground.png / .json         16x16 platformer tiles for layers 1, 2, 3: fill, 4 edges, 4 outer and
                                  4 inner corners, tunnel back wall; plus props: plank (one-way), beam, ladder,
                                  lamp, roots, crystal. Phaser atlas (JSON hash) + Tiled tileset (.tsj)
  underground-preview.png         the tiles, and a small platformer room built from them per layer
"""
import argparse
import json
import os
import random
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(__file__))
from make_style_board import C, DARKER, HEX, LIGHTER, bayer, font, outline  # noqa: E402


def blank(w, h):
    return [[None] * w for _ in range(h)]


def put(g, pts, c):
    for x, y in pts:
        if 0 <= y < len(g) and 0 <= x < len(g[0]):
            g[y][x] = c


def rect(x0, y0, x1, y1):
    return [(x, y) for y in range(y0, y1) for x in range(x0, x1)]


def to_rgba(g):
    h, w = len(g), len(g[0])
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    img.putdata([(*C[c], 255) if c else (0, 0, 0, 0) for row in g for c in row])
    return img


def entry(x, y, w, h):
    return {"frame": {"x": x, "y": y, "w": w, "h": h}, "rotated": False, "trimmed": False,
            "spriteSourceSize": {"x": 0, "y": 0, "w": w, "h": h}, "sourceSize": {"w": w, "h": h}}


# ================================================================== Mind stage icons (CR-19)
STAGES = ["lingering", "notion", "idea", "belief"]  # growth order, 1 to 4


def icon9(stage):
    """9x9, same grid and light as ui.png's stat icons."""
    g = blank(9, 9)
    if stage == "lingering":  # a wisp: a faint curl of smoke, half there
        put(g, [(2, 7), (3, 6), (3, 5), (4, 4), (5, 3), (5, 2), (4, 1), (6, 4), (6, 5)], "fog")
        put(g, [(4, 4), (5, 2)], "paper")
        put(g, [(1, 8), (2, 8)], "stone")
    elif stage == "notion":  # a small cloud
        put(g, rect(1, 4, 8, 7) + rect(2, 3, 5, 4) + rect(4, 2, 7, 4), "paper")
        put(g, [(2, 3), (4, 2), (1, 4)], "lamp")  # lit upper left
        put(g, rect(2, 6, 8, 7) + [(7, 5)], "fog")
        put(g, [(0, 5), (0, 6), (8, 5), (8, 6), (1, 7), (7, 7)], "ink")
        put(g, [(1, 3), (2, 2), (3, 2), (3, 1), (4, 1), (5, 1), (6, 1), (7, 2), (7, 3), (8, 4)], "ink")
        put(g, rect(2, 7, 7, 8), "ink")
    elif stage == "idea":  # a lightbulb, lit
        put(g, rect(2, 1, 7, 5) + rect(3, 0, 6, 1) + rect(3, 5, 6, 6), "gold")
        put(g, [(3, 1), (3, 2), (4, 1)], "lamp")
        put(g, [(6, 3), (6, 4), (5, 5)], "topsoil")
        put(g, rect(3, 6, 6, 8), "stone"); put(g, [(3, 6)], "fog")
        put(g, [(4, 8)], "ink")
        put(g, [(0, 1), (8, 1), (0, 4), (8, 4)], "lamp")  # little rays
    else:  # belief: a carved stone tablet
        put(g, rect(1, 1, 8, 9), "stone")
        put(g, rect(2, 0, 7, 1), "stone")
        put(g, [(1, 1), (1, 2), (2, 0), (2, 1)], "fog")
        put(g, [(7, 2), (7, 8), (2, 8), (6, 8)], "deep slate")
        put(g, [(3, 3), (4, 3), (5, 3), (3, 5), (4, 5), (5, 5), (3, 7), (4, 7)], "ink")  # carved lines
        put(g, [(3, 4), (4, 4), (5, 4), (3, 6), (4, 6), (5, 6)], "fog")  # lit lower lip of each groove
    return g


def bubble16(stage):
    """16x16 thought bubble for the world: paper bubble, trailing dots (thought, not speech), icon inside."""
    g = blank(16, 16)
    put(g, rect(2, 1, 14, 11) + rect(1, 2, 15, 10), "paper")
    put(g, [(4, 12), (5, 12), (4, 13), (5, 13)], "paper")   # thought dots toward the speaker (lower left)
    put(g, [(2, 14), (2, 15)], "paper")
    g = outline(g)
    ic = icon9(stage)
    for y in range(9):
        for x in range(9):
            if ic[y][x]:
                g[1 + y][4 + x - 1] = ic[y][x]
    if stage == "lingering":  # faint: the bubble itself is dotted
        for x in range(1, 16):
            for y in (0, 11):
                if g[y][x] == "ink" and x % 2:
                    g[y][x] = "fog"
    return g


# ================================================================== platformer tileset
LAYERS = {  # base, light step, dark step, specks
    1: ("topsoil", "sand", "loam", [("sand", 4), ("loam", 3)]),
    2: ("loam", "topsoil", "clay", [("stone", 3), ("fog", 1)]),
    3: ("deep slate", "stone", "night", [("stone", 4), ("ice", 1)]),
}
EDGE_NAMES = ["fill", "top", "bottom", "left", "right", "tl", "tr", "bl", "br", "itl", "itr", "ibl", "ibr", "back"]
# "top" = air above this solid tile (a floor you stand on); "left" = air to the left (wall that faces the light);
# tl/tr/bl/br = outer corners (air on two sides); itl..ibr = inner corners (air only diagonally).


def soil16(layer, seed):
    base, lit, dark, specks = LAYERS[layer]
    g = [[base] * 16 for _ in range(16)]
    for y in range(16):
        for x in range(16):
            if bayer(x, y) < 0.12:
                g[y][x] = dark
    rnd = random.Random(seed * 31 + layer)
    for c, n in specks:
        for _ in range(n):
            x, y = rnd.randrange(16), rnd.randrange(16)
            g[y][x] = c
            if c == "stone":
                g[y][(x + 1) % 16] = "stone"; g[(y + 1) % 16][(x + 1) % 16] = "deep slate"
    return g


def edge_tile(layer, name):
    base, lit, dark, _ = LAYERS[layer]
    g = soil16(layer, EDGE_NAMES.index(name))
    if name == "back":  # tunnel back wall: one to two steps darker, dithered, no edges
        return [[DARKER[c] if bayer(x, y) < 0.7 else DARKER[DARKER[c]] for x, c in enumerate(row)] for y, row in enumerate(g)]
    top = name in ("top", "tl", "tr")
    bottom = name in ("bottom", "bl", "br")
    left = name in ("left", "tl", "bl")
    right = name in ("right", "tr", "br")
    air = None
    if top:  # walkable floor: packed, lit, two rows
        for x in range(16):
            g[0][x] = "sand" if layer < 3 else "fog"
            g[1][x] = lit
            g[2][x] = lit if bayer(x, 2) < 0.5 else g[2][x]
    if bottom:  # ceiling: overhang shadow, with a few hanging roots in layer 1
        for x in range(16):
            g[15][x] = "ink" if layer == 3 else DARKER[dark]
            g[14][x] = dark
            g[13][x] = dark if bayer(x, 13) < 0.5 else g[13][x]
        if layer == 1:
            put(g, [(5, 15), (11, 15)], "loam")
    if left:  # faces the light: lit rim
        for y in range(16):
            g[y][0] = lit
            g[y][1] = lit if bayer(1, y) < 0.5 else g[y][1]
    if right:  # in shade
        for y in range(16):
            g[y][15] = DARKER[dark]
            g[y][14] = dark
    # rounded outer corners: cut 3 px to air
    cut = {"tl": [(0, 0), (1, 0), (0, 1)], "tr": [(15, 0), (14, 0), (15, 1)],
           "bl": [(0, 15), (1, 15), (0, 14)], "br": [(15, 15), (14, 15), (15, 14)]}
    if name in cut:
        put(g, cut[name], air)
    # inner corners: solid everywhere, a small notch of air diagonal
    inner = {"itl": (0, 0, 1, 1), "itr": (15, 0, -1, 1), "ibl": (0, 15, 1, -1), "ibr": (15, 15, -1, -1)}
    if name in inner:
        x0, y0, dx, dy = inner[name]
        put(g, [(x0, y0), (x0 + dx, y0), (x0, y0 + dy)], air)
        if name in ("ibl", "ibr"):  # the floor continues into the corner
            put(g, [(x0 + dx * 2, y0), (x0 + dx, y0 + dy)], "sand" if layer < 3 else "fog")
        if name in ("itl", "itr"):
            put(g, [(x0 + dx * 2, y0), (x0 + dx, y0 + dy)], DARKER[dark])
    return g


def props():
    p = {}
    g = blank(16, 16)  # one-way wooden plank platform (stand on it, jump through it)
    put(g, rect(0, 0, 16, 4), "topsoil"); put(g, rect(0, 0, 16, 1), "sand"); put(g, rect(0, 3, 16, 4), "clay")
    put(g, [(3, 1), (11, 2)], "loam"); put(g, [(1, 1), (14, 1)], "ink")
    p["plank"] = g
    g = blank(16, 16)  # support beam (vertical, 16 tall, repeat)
    put(g, rect(5, 0, 11, 16), "loam"); put(g, rect(5, 0, 6, 16), "topsoil"); put(g, rect(10, 0, 11, 16), "clay")
    put(g, [(7, 4), (8, 11)], "clay")
    p["beam"] = g
    g = blank(16, 16)  # cross beam (horizontal, repeat)
    put(g, rect(0, 0, 16, 5), "loam"); put(g, rect(0, 0, 16, 1), "topsoil"); put(g, rect(0, 4, 16, 5), "clay")
    p["beam_h"] = g
    g = blank(16, 16)  # ladder (repeat vertically)
    put(g, rect(2, 0, 4, 16) + rect(12, 0, 14, 16), "loam"); put(g, rect(2, 0, 3, 16) + rect(12, 0, 13, 16), "topsoil")
    for y in (2, 7, 12):
        put(g, rect(4, y, 12, y + 2), "topsoil"); put(g, rect(4, y + 1, 12, y + 2), "clay")
    p["ladder"] = g
    g = blank(16, 16)  # hanging lamp
    put(g, [(8, y) for y in range(0, 7)], "ink")
    put(g, rect(6, 7, 11, 12), "gold"); put(g, [(6, 7), (7, 7), (6, 8)], "lamp"); put(g, rect(5, 12, 12, 13), "ink")
    p["lamp"] = outline(g)
    g = blank(16, 16)  # hanging roots
    for x0, ln in [(3, 9), (7, 13), (12, 7)]:
        for y in range(ln):
            put(g, [(x0 + (y // 4) % 2, y)], "loam" if y % 3 else "topsoil")
    p["roots"] = g
    g = blank(16, 16)  # crystal cluster (layer 3 floor decoration)
    for cx, h in [(5, 8), (9, 12), (12, 6)]:
        for dy in range(h):
            half = min(dy // 2, 2)
            for dx in range(-half, half + 1):
                put(g, [(cx + dx, 16 - h + dy)], "ice" if dx < 0 else ("sky" if dx == 0 else "sky deep"))
        put(g, [(cx, 15 - h)], "paper")
    p["crystal"] = g
    return p


# ================================================================== export
def export(out):
    os.makedirs(out, exist_ok=True)
    # --- mind
    sheet = Image.new("RGBA", (4 * 9 + 4 * 16, 16), (0, 0, 0, 0))
    atlas = {"frames": {}, "meta": {"image": "mind.png", "size": {"w": sheet.width, "h": sheet.height}, "scale": "1",
                                    "format": "RGBA8888",
                                    "stages": {s: i + 1 for i, s in enumerate(STAGES)},
                                    "use": "mind_<stage> (9x9) beside entries on the Mind tab, like the stat icons; "
                                           "bubble_<stage> (16x16) over Mortimer when soul.changes moves a thought up. "
                                           "Lingering is drawn faint on purpose."}}
    for i, s in enumerate(STAGES):
        g = icon9(s)
        assert {c for r in g for c in r if c} <= set(HEX)
        sheet.paste(to_rgba(g), (i * 9, 0))
        atlas["frames"][f"mind_{s}"] = entry(i * 9, 0, 9, 9)
        b = bubble16(s)
        assert {c for r in b for c in r if c} <= set(HEX)
        sheet.paste(to_rgba(b), (36 + i * 16, 0))
        atlas["frames"][f"bubble_{s}"] = entry(36 + i * 16, 0, 16, 16)
    sheet.save(os.path.join(out, "mind.png"))
    with open(os.path.join(out, "mind.json"), "w") as f:
        json.dump(atlas, f, indent=2); f.write("\n")
    prev = Image.new("RGB", (4 * 200 + 20, 330), C["paper"])
    d = ImageDraw.Draw(prev)
    d.text((14, 12), "Mind stages v0.1 · 9×9 icons (×8) and 16×16 bubbles (×6)", font=font(22, True), fill=C["ink"])
    labels = {"lingering": "1 lingering (wisp)", "notion": "2 notion (cloud)", "idea": "3 idea (lightbulb)", "belief": "4 belief (stone)"}
    for i, s in enumerate(STAGES):
        x = 20 + i * 200
        prev.paste(to_rgba(icon9(s)).resize((72, 72), Image.NEAREST), (x, 56), to_rgba(icon9(s)).resize((72, 72), Image.NEAREST))
        dk = Image.new("RGB", (110, 110), C["night"])
        bb = to_rgba(bubble16(s)).resize((96, 96), Image.NEAREST)
        dk.paste(bb, (7, 7), bb)
        prev.paste(dk, (x, 150))
        d.text((x, 270), labels[s], font=font(16, True), fill=C["ink"])
    prev.save(os.path.join(out, "mind-preview.png"))

    # --- underground tileset
    names = []
    tiles = {}
    for layer in (1, 2, 3):
        for n in EDGE_NAMES:
            k = f"l{layer}_{n}"
            tiles[k] = edge_tile(layer, n)
            names.append(k)
    for k, g in props().items():
        tiles[k] = g
        names.append(k)
    cols = len(EDGE_NAMES)
    rows = (len(names) + cols - 1) // cols
    ts = Image.new("RGBA", (cols * 16, rows * 16), (0, 0, 0, 0))
    uatlas = {"frames": {}, "meta": {"image": "underground.png", "size": {"w": ts.width, "h": ts.height}, "scale": "1",
                                     "format": "RGBA8888", "tile": 16,
                                     "edges": "top = air above (floor you stand on), bottom = air below (ceiling), left/right = air on that side; "
                                              "tl/tr/bl/br = outer corners; itl/itr/ibl/ibr = inner corners (air only diagonally); "
                                              "back = tunnel back wall (not solid)",
                                     "solid": [f"l{l}_{n}" for l in (1, 2, 3) for n in EDGE_NAMES if n != "back"],
                                     "one_way": ["plank"], "climb": ["ladder"], "decor": ["beam", "beam_h", "lamp", "roots", "crystal"],
                                     "layers_y": {"1": [69, 200], "2": [200, 360], "3": [360, 540]}}}
    tsj_tiles = []
    for i, k in enumerate(names):
        g = tiles[k]
        assert len(g) == 16 and all(len(r) == 16 for r in g), k
        assert {c for r in g for c in r if c} <= set(HEX), k
        x, y = (i % cols) * 16, (i // cols) * 16
        ts.paste(to_rgba(g), (x, y))
        uatlas["frames"][k] = entry(x, y, 16, 16)
        props_ = [{"name": "name", "type": "string", "value": k}]
        if k in uatlas["meta"]["solid"]:
            props_.append({"name": "solid", "type": "bool", "value": True})
        if k == "plank":
            props_.append({"name": "one_way", "type": "bool", "value": True})
        if k == "ladder":
            props_.append({"name": "climb", "type": "bool", "value": True})
        tsj_tiles.append({"id": i, "properties": props_})
    ts.save(os.path.join(out, "underground.png"))
    with open(os.path.join(out, "underground.json"), "w") as f:
        json.dump(uatlas, f, indent=2); f.write("\n")
    with open(os.path.join(out, "underground.tsj"), "w") as f:
        json.dump({"type": "tileset", "version": "1.10", "tiledversion": "1.10.2", "name": "underground",
                   "image": "underground.png", "imagewidth": ts.width, "imageheight": ts.height,
                   "tilewidth": 16, "tileheight": 16, "columns": cols, "tilecount": len(names), "margin": 0, "spacing": 0,
                   "tiles": tsj_tiles}, f, indent=2)
        f.write("\n")
    # seam check: fill tiles repeat cleanly (bayer period 4 divides 16)
    for layer in (1, 2, 3):
        g = tiles[f"l{layer}_fill"]
        assert g[0][0] is not None and g[15][15] is not None

    # --- preview: the sheet, plus a small platformer room per layer built from the tiles
    room = [
        "################",
        "#bbbbbbbbbbbbbb#",
        "#bbbbbbbbbbbbbb#",
        "#bbbbb===bbbbbb#",
        "#bbbbbbbbbbbH#b#",
        "#bbbbbbbbbbbH##b",
        "####bbbbbbbbH###",
        "####bbbbbbbbbbb#",
        "################",
    ]

    def solid(r, c):
        if r < 0 or c < 0 or r >= len(room) or c >= len(room[0]):
            return True
        return room[r][c] == "#"

    def pick(r, c):
        a_up, a_dn, a_l, a_r = not solid(r - 1, c), not solid(r + 1, c), not solid(r, c - 1), not solid(r, c + 1)
        if a_up and a_l: return "tl"
        if a_up and a_r: return "tr"
        if a_dn and a_l: return "bl"
        if a_dn and a_r: return "br"
        if a_up: return "top"
        if a_dn: return "bottom"
        if a_l: return "left"
        if a_r: return "right"
        if not solid(r - 1, c - 1): return "itl"
        if not solid(r - 1, c + 1): return "itr"
        if not solid(r + 1, c - 1): return "ibl"
        if not solid(r + 1, c + 1): return "ibr"
        return "fill"

    s = 3
    rw, rh = len(room[0]) * 16, len(room) * 16
    pv = Image.new("RGB", (max(ts.width * 4, 3 * (rw * s // 2) + 40) + 40, ts.height * 4 + 90 + rh * s // 2 + 60), C["paper"])
    d = ImageDraw.Draw(pv)
    d.text((20, 12), "Underground platformer tiles v0.1 · 16×16 (sheet ×4, rooms ×1.5)", font=font(22, True), fill=C["ink"])
    big = ts.resize((ts.width * 4, ts.height * 4), Image.NEAREST)
    pv.paste(big, (20, 50), big)
    for layer in (1, 2, 3):
        img = Image.new("RGBA", (rw, rh))
        for r, row in enumerate(room):
            for c, ch in enumerate(row):
                if ch == "#":
                    t = tiles[f"l{layer}_{pick(r, c)}"]
                else:
                    t = tiles[f"l{layer}_back"]
                img.paste(to_rgba(t), (c * 16, r * 16))
                if ch == "=":
                    p = to_rgba(tiles["plank"]); img.alpha_composite(p, (c * 16, r * 16))
                if ch == "H":
                    p = to_rgba(tiles["ladder"]); img.alpha_composite(p, (c * 16, r * 16))
        img.alpha_composite(to_rgba(tiles["lamp"]), (5 * 16, 16))
        if layer == 1:
            img.alpha_composite(to_rgba(tiles["roots"]), (9 * 16, 16))
        if layer == 3:
            img.alpha_composite(to_rgba(tiles["crystal"]), (2 * 16, 7 * 16 - 16 + 16))
        im = img.resize((rw * s // 2, rh * s // 2), Image.NEAREST)
        x = 20 + (layer - 1) * (im.width + 20)
        y = 60 + big.height + 20
        pv.paste(im, (x, y), im)
        d.text((x, y + im.height + 6), f"layer {layer}", font=font(16, True), fill=C["ink"])
    pv.save(os.path.join(out, "underground-preview.png"))
    return len(names)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(os.path.dirname(__file__), "..", "sprites"))
    a = ap.parse_args()
    n = export(a.out)
    print(f"OK: 4 mind stages (9x9 icons + 16x16 bubbles), underground tileset {n} tiles "
          f"(3 layers x {len(EDGE_NAMES)} + 7 props), all on palette.")


if __name__ == "__main__":
    main()
