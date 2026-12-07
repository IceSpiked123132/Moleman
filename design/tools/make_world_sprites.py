"""Traders, goods icons, soil tiles and room tiles for Mortimer's world.

Usage:  python design/tools/make_world_sprites.py [--out design/sprites]
Same palette and upper-left light as the style board. Writes, per sheet, a PNG (1x),
a Phaser JSON-hash atlas, and a labelled preview (x6):
  traders.png   24x32 frames: pip, bram, vole x (idle 2, talk 2), facing right
  goods.png     16x16 icons: worm, root, pebble, crystal, fossil, trinket, jewel, coin
  tiles.png     16x16 tiles: surface, soil per layer (2 variants each), tunnel, crack, room pieces
"""
import argparse
import json
import math
import os
import random
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(__file__))
from make_style_board import C, DARKER, HEX, LIGHTER, bayer, font, lit_blobs, outline  # noqa: E402


def blank(w, h):
    return [[None] * w for _ in range(h)]


def put(g, pts, c):
    for x, y in pts:
        if 0 <= y < len(g) and 0 <= x < len(g[0]):
            g[y][x] = c


def over(base, top):
    return [[t if t is not None else b for b, t in zip(rb, rt)] for rb, rt in zip(base, top)]


def rect(x0, y0, x1, y1):
    return [(x, y) for y in range(y0, y1) for x in range(x0, x1)]


def lit(blobs, ramp, w, h):
    return lit_blobs(blobs, ramp, w, h)


# ================================================================== traders (24 x 32, facing right)
TW, TH = 24, 32


def trader(kind, talk=False, breathe=0):
    b = breathe
    if kind == "pip":  # Pip the shrew: small, quick, long twitchy nose, striped apron
        g = lit([(11, 23 + b, 6.5, 8 - b), (12, 12 + b, 5, 4.6), (17.5, 13 + b, 3.4, 1.6)],
                ["clay", "loam", "topsoil"], TW, TH)
        put(g, [(9, 7 + b), (10, 7 + b), (9, 8 + b), (10, 8 + b)], "loam")  # round ear
        put(g, [(9, 7 + b)], "topsoil")
        for y in range(18 + b, 31):  # apron, brick and paper stripes like his awning
            for x in range(9, 17):
                if g[y][x]:
                    g[y][x] = "brick" if (x // 2) % 2 == 0 else "paper"
        put(g, [(21, 13 + b), (21, 12 + b if talk else 13 + b)], "nose pink")
        put(g, [(8, 31), (9, 31), (13, 31), (14, 31)], "nose pink")
        paw = [(17, 21 + b), (18, 21 + b)] if not talk else [(18, 17 + b), (19, 16 + b)]
        put(g, paw, "nose pink")
        g = outline(g)
        put(g, [(14, 11 + b)], "ink")
        put(g, [(13, 10 + b), (14, 10 + b)] if not talk else [(13, 9 + b), (14, 10 + b)], "clay")  # brow
        put(g, [(16, 15 + b), (17, 15 + b)] if not talk else [(16, 15 + b), (17, 15 + b), (16, 16 + b)], "ink")
        put(g, [(20, 11 + b), (19, 10 + b)], "paper")  # whiskers
    elif kind == "bram":  # Bram the badger: big, grumpy, striped face, blue apron, NO REFUNDS
        g = lit([(11, 22 + b, 9, 9.5 - b)], ["deep slate", "stone", "fog"], TW, TH)
        head = lit([(12, 10 + b, 6, 5.5), (17.5, 11.5 + b, 3, 2.4)], ["fog", "paper", "paper"], TW, TH)
        g = over(g, head)
        for y in range(TH):  # the badger stripe: from the ear, through the eye, toward the nose
            for x in range(TW):
                if head[y][x] and 8 + b <= y - (x - 8) * 0.12 <= 11 + b and x < 19:
                    g[y][x] = "ink" if x < 15 else "night"
        put(g, [(7, 5 + b), (8, 5 + b), (7, 6 + b), (8, 4 + b)], "ink")  # ear
        for y in range(17 + b, 31):
            for x in range(7, 18):
                if g[y][x]:
                    g[y][x] = "sky deep" if x > 8 else "sky"
        put(g, [(9, y) for y in range(15 + b, 18 + b)], "sky deep")  # apron strap
        put(g, [(20, 12 + b), (21, 12 + b), (21, 11 + b)], "ink")  # nose
        paw = [(17, 22 + b), (18, 22 + b), (19, 22 + b)] if not talk else [(19, 18 + b), (20, 17 + b), (20, 18 + b)]
        put(g, paw, "night")
        put(g, [(6, 31), (7, 31), (8, 31), (13, 31), (14, 31), (15, 31)], "night")
        g = outline(g)
        put(g, [(14, 10 + b)], "paper"); put(g, [(15, 10 + b)], "paper")  # eye glints in the stripe
        put(g, [(15, 10 + b)], "ink") if not talk else None
        put(g, [(12, 7 + b), (13, 7 + b), (14, 8 + b), (15, 8 + b)], "night")  # heavy frown brow
        put(g, [(16, 14 + b), (17, 14 + b)] if not talk else [(16, 14 + b), (17, 14 + b), (17, 15 + b)], "ink")
    else:  # Madame Vole: plump and grand, berry shawl, pearls, lorgnette
        g = lit([(11, 22 + b, 8.5, 9 - b), (13, 11 + b, 5.5, 5), (18, 12.5 + b, 2.4, 1.8)],
                ["loam", "topsoil", "sand"], TW, TH)
        put(g, [(10, 6 + b), (11, 6 + b), (10, 7 + b)], "topsoil")
        for y in range(15 + b, 24 + b):  # shawl
            for x in range(3, 20):
                if g[y][x] and y - (15 + b) < 6 - abs(x - 11) * 0.35 + 3:
                    g[y][x] = "berry" if x > 6 else "brick"
        put(g, [(x, 16 + b + (x % 2)) for x in range(10, 17, 2)], "paper")  # pearls
        put(g, [(20, 12 + b), (20, 13 + b)], "nose pink")
        put(g, [(7, 31), (8, 31), (14, 31), (15, 31)], "loam")
        g = outline(g)
        # lorgnette: gold ring on a stick, held up when talking
        if talk:
            put(g, [(16, 9 + b), (17, 9 + b), (15, 10 + b), (18, 10 + b), (16, 11 + b), (17, 11 + b), (19, 12 + b), (20, 13 + b)], "gold")
            put(g, [(16, 10 + b)], "paper"); put(g, [(17, 10 + b)], "ink")
            put(g, [(18, 14 + b), (19, 14 + b)], "ink")
        else:
            put(g, [(16, 10 + b)], "ink")
            put(g, [(15, 9 + b), (16, 8 + b), (17, 9 + b)], "loam")
            put(g, [(16, 14 + b), (17, 14 + b), (18, 13 + b)], "ink")
            put(g, [(12, 21 + b), (13, 22 + b), (14, 23 + b)], "gold")  # lorgnette resting on the shawl
    return g


TRADERS = ["pip", "bram", "vole"]


# ================================================================== goods (16 x 16)
def goods(kind):
    g = blank(16, 16)
    if kind == "worm":
        path = [(2, 10), (3, 9), (4, 8), (5, 8), (6, 9), (7, 10), (8, 10), (9, 9), (10, 8), (11, 7), (12, 7), (13, 8)]
        for i, (x, y) in enumerate(path):
            put(g, [(x, y), (x, y + 1)], "nose pink")
            put(g, [(x, y)], "paper" if i in (4, 10) else "nose pink")
            put(g, [(x, y + 1)], "berry")
        g = outline(g)
        put(g, [(12, 7)], "ink")
    elif kind == "root":
        pts = [(8, 2), (8, 3), (7, 4), (8, 4), (7, 5), (8, 5), (7, 6), (8, 6), (6, 7), (7, 7), (8, 7), (6, 8), (7, 8),
               (5, 9), (6, 9), (7, 10), (8, 10), (9, 11), (4, 10), (3, 11), (5, 11), (9, 8), (10, 9), (11, 10), (6, 12)]
        put(g, pts, "topsoil")
        put(g, [(7, 4), (7, 5), (7, 6), (6, 7), (6, 8), (5, 9)], "sand")
        put(g, [(8, 6), (8, 7), (7, 8), (11, 10), (9, 11)], "loam")
        put(g, [(7, 1), (9, 0), (8, 1)], "leaf"); put(g, [(10, 1)], "lime")
        g = outline(g)
    elif kind == "pebble":
        g = outline(lit([(8, 9, 5.5, 4)], ["deep slate", "stone", "fog"], 16, 16))
    elif kind == "crystal":
        for y in range(2, 14):
            half = min(y - 1, 13 - y + 2, 4) // 1
            for x in range(8 - half, 8 + half + 1):
                put(g, [(x, y)], "ice" if x < 8 else ("sky" if x == 8 else "sky deep"))
        put(g, [(6, 6), (6, 7), (7, 5)], "paper")
        g = outline(g)
    elif kind == "fossil":  # a spiral ammonite
        g = outline(lit([(8, 8, 6, 6)], ["fog", "paper", "paper"], 16, 16))
        for a in range(0, 520, 18):
            r = 5.2 - a / 120
            put(g, [(int(8 + r * math.cos(math.radians(a))), int(8 + r * math.sin(math.radians(a))))], "stone")
    elif kind == "trinket":  # a pebble-and-root charm on a string
        put(g, [(4, 2), (5, 3), (6, 4), (7, 5), (11, 2), (10, 3), (9, 4), (8, 5)], "topsoil")
        h = lit([(8, 10, 4.5, 4)], ["deep slate", "stone", "fog"], 16, 16)
        g = over(g, h)
        put(g, [(7, 9), (8, 10), (9, 9)], "brick")
        g = outline(g)
    elif kind == "jewel":
        pts = rect(4, 6, 12, 8) + rect(5, 8, 11, 10) + rect(6, 10, 10, 12) + rect(7, 12, 9, 13) + rect(5, 4, 11, 6)
        put(g, pts, "berry")
        put(g, rect(5, 4, 11, 6), "brick")
        put(g, [(6, 4), (7, 4), (5, 6), (6, 7)], "nose pink")
        put(g, [(6, 5)], "paper")
        put(g, rect(4, 13, 12, 14) + [(3, 12), (12, 12)], "gold")
        g = outline(g)
    elif kind == "coin":
        for y in range(16):
            for x in range(16):
                if (x + 0.5 - 8) ** 2 + (y + 0.5 - 8) ** 2 < 30:
                    put(g, [(x, y)], "lamp" if x + y < 11 else ("topsoil" if x + y > 20 else "gold"))
        put(g, [(8, 5), (8, 6), (7, 7), (8, 7), (8, 8), (9, 8), (8, 9), (7, 10), (8, 10), (8, 11)], "topsoil")
        g = outline(g)
    return g


GOODS = ["worm", "root", "pebble", "crystal", "fossil", "trinket", "jewel", "coin"]


# ================================================================== tiles (16 x 16, seamless)
def soil_tile(top, bottom, mix, seed, specks):
    """Dithered soil. Bayer 4x4 divides 16, so tiles repeat without seams."""
    g = blank(16, 16)
    for y in range(16):
        for x in range(16):
            g[y][x] = bottom if bayer(x, y) < mix else top
    rnd = random.Random(seed)
    for c, n, shape in specks:
        for _ in range(n):
            x, y = rnd.randrange(16), rnd.randrange(16)
            for dx, dy, cc in shape:
                g[(y + dy) % 16][(x + dx) % 16] = cc or c
    return g


PEBBLE = [(0, 0, "fog"), (1, 0, "stone"), (0, 1, "stone"), (1, 1, "deep slate")]
ROOTLET = [(0, 0, "loam"), (1, 1, "loam"), (2, 1, "loam"), (3, 2, "clay")]
GRAIN = [(0, 0, None)]


def tiles():
    t = {}
    # surface: grass lip over topsoil
    g = soil_tile("topsoil", "loam", 0.15, 1, [("sand", 4, GRAIN)])
    for x in range(16):
        g[0][x] = "lime" if x % 4 == 0 else "leaf"
        g[1][x] = "leaf"; g[2][x] = "moss"
        g[3][x] = "moss" if bayer(x, 3) < 0.5 else g[3][x]
    t["surface"] = g
    t["layer1_a"] = soil_tile("topsoil", "loam", 0.15, 2, [("sand", 5, GRAIN), ("loam", 2, ROOTLET)])
    t["layer1_b"] = soil_tile("topsoil", "loam", 0.15, 3, [("sand", 3, GRAIN), ("nose pink", 1, [(0, 0, None), (1, 1, None), (2, 1, None), (3, 0, "berry")])])
    t["layer2_a"] = soil_tile("loam", "clay", 0.25, 4, [("stone", 3, PEBBLE)])
    t["layer2_b"] = soil_tile("loam", "clay", 0.25, 5, [("stone", 2, PEBBLE), ("topsoil", 3, GRAIN)])
    t["layer3_a"] = soil_tile("deep slate", "night", 0.3, 6, [("stone", 4, GRAIN)])
    g = soil_tile("deep slate", "night", 0.3, 7, [("stone", 2, GRAIN)])
    put(g, [(7, 8), (6, 9), (7, 9), (8, 9), (6, 10), (7, 10), (8, 10)], "sky"); put(g, [(6, 9), (6, 10)], "ice")
    put(g, [(7, 7)], "paper"); put(g, [(8, 10)], "sky deep")
    t["layer3_crystal"] = g
    # transitions: dithered band between layers (top half one layer, bottom half the next)
    for name, (a, b) in {"edge_1_2": ("topsoil", "loam"), "edge_2_3": ("clay", "deep slate")}.items():
        g = blank(16, 16)
        for y in range(16):
            for x in range(16):
                g[y][x] = b if (y + 0.5) / 16 > bayer(x, y) else a
        t[name] = g
    # tunnel: dug-out air, darker toward the bottom right (light from the upper left)
    g = blank(16, 16)
    for y in range(16):
        for x in range(16):
            g[y][x] = "fur dark" if bayer(x, y) < 0.75 else "clay"
    t["tunnel"] = g
    # crack overlay: transparent except the crack, drawn over layer 3 before a cave-in
    g = blank(16, 16)
    path = [(1, 4), (2, 5), (3, 5), (4, 6), (5, 6), (6, 7), (7, 9), (8, 9), (9, 10), (10, 10), (11, 11), (12, 12), (14, 12)]
    put(g, path, "ink"); put(g, [(6, 8), (5, 9), (5, 10), (9, 11), (9, 12)], "ink")
    t["crack"] = g
    # room pieces
    g = blank(16, 16)
    for y in range(16):
        for x in range(16):
            g[y][x] = "topsoil" if y % 4 == 0 else ("sand" if y % 4 == 1 and x % 8 != 0 else "loam")
            if x % 8 == 7 and y % 4:
                g[y][x] = "clay"
    t["room_floor"] = g
    g = blank(16, 16)
    for y in range(16):
        for x in range(16):
            g[y][x] = "loam" if bayer(x, y) < 0.3 else "clay"
    put(g, [(3, 4), (4, 4), (11, 10), (12, 10)], "fur dark")
    t["room_wall"] = g
    g = [row[:] for row in t["room_wall"]]  # lamp on the wall, dithered pool
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 8, y - 6)
            if d < 9 and bayer(x, y) < (9 - d) / 9:
                g[y][x] = LIGHTER[g[y][x]]
    put(g, [(8, 0), (8, 1), (8, 2)], "ink")
    put(g, rect(7, 3, 10, 7), "gold"); put(g, [(7, 3), (7, 4)], "lamp"); put(g, rect(6, 7, 11, 8), "ink")
    t["room_lamp"] = g
    g = [row[:] for row in t["room_wall"]]  # bookshelf: the book he writes grows here
    put(g, rect(1, 14, 15, 16), "topsoil"); put(g, rect(1, 14, 15, 15), "sand")
    put(g, rect(1, 6, 15, 7), "topsoil")
    for i, c in enumerate(["berry", "sky deep", "moss", "gold", "berry", "stone"]):
        h = 6 + (i * 3) % 3
        put(g, rect(2 + i * 2, 14 - h, 4 + i * 2, 14), c)
        put(g, [(2 + i * 2, 14 - h)], LIGHTER[c])
    t["room_shelf"] = g
    g = [row[:] for row in t["room_wall"]]  # bed: a sock-stuffed nest with a pillow
    put(g, rect(0, 9, 16, 16), "loam"); put(g, rect(0, 9, 16, 10), "topsoil")
    put(g, rect(1, 6, 7, 10), "paper"); put(g, [(1, 6), (2, 6)], "lamp"); put(g, rect(5, 8, 7, 10), "fog")
    put(g, rect(7, 8, 16, 12), "sky deep"); put(g, [(x, 8) for x in range(7, 16)], "sky")
    put(g, [(9, 10), (12, 10), (15, 10)], "gold")
    t["room_bed"] = g
    g = [row[:] for row in t["room_wall"]]  # framed drawing: his gallery
    put(g, rect(3, 3, 13, 12), "sand"); put(g, rect(4, 4, 12, 11), "paper")
    put(g, [(5, 8), (6, 7), (7, 8), (8, 7), (9, 8), (10, 7)], "berry"); put(g, rect(9, 5, 11, 6), "gold")
    put(g, [(13, y) for y in range(4, 13)] + [(x, 12) for x in range(4, 14)], "fur dark")
    t["room_frame"] = g
    return t


# ================================================================== export
def to_rgba(g):
    h, w = len(g), len(g[0])
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    img.putdata([(*C[c], 255) if c else (0, 0, 0, 0) for row in g for c in row])
    return img


def export_sheet(out, name, items, fw, fh, cols, title, anims=None):
    rows = math.ceil(len(items) / cols)
    sheet = Image.new("RGBA", (cols * fw, rows * fh), (0, 0, 0, 0))
    atlas = {"frames": {}, "meta": {"image": f"{name}.png", "size": {"w": sheet.width, "h": sheet.height},
                                    "scale": "1", "format": "RGBA8888", "frame": {"w": fw, "h": fh}}}
    for i, (key, g) in enumerate(items):
        x, y = (i % cols) * fw, (i // cols) * fh
        sheet.paste(to_rgba(g), (x, y))
        atlas["frames"][key] = {"frame": {"x": x, "y": y, "w": fw, "h": fh}, "rotated": False, "trimmed": False,
                                "spriteSourceSize": {"x": 0, "y": 0, "w": fw, "h": fh}, "sourceSize": {"w": fw, "h": fh}}
    if anims:
        atlas["animations"] = anims
    sheet.save(os.path.join(out, f"{name}.png"))
    with open(os.path.join(out, f"{name}.json"), "w") as f:
        json.dump(atlas, f, indent=2)
        f.write("\n")
    # preview
    s, gap = 6, 14
    cw, ch = fw * s + gap, fh * s + 34
    prev = Image.new("RGB", (cols * cw + gap, 64 + rows * ch), C["paper"])
    d = ImageDraw.Draw(prev)
    d.text((gap, 16), title, font=font(24, True), fill=C["ink"])
    for i, (key, g) in enumerate(items):
        x, y = gap + (i % cols) * cw, 60 + (i // cols) * ch
        im = to_rgba(g).resize((fw * s, fh * s), Image.NEAREST)
        d.rectangle([x - 1, y - 1, x + fw * s, y + fh * s], outline=C["fog"])
        prev.paste(im, (x, y), im)
        d.text((x, y + fh * s + 4), key, font=font(15), fill=C["stone"])
    prev.save(os.path.join(out, f"{name}-preview.png"))


def tiled_preview(t, out):
    """A 6x4 patch of each soil tile repeated, to show the seams are invisible."""
    keys = ["surface", "layer1_a", "layer1_b", "edge_1_2", "layer2_a", "layer2_b", "edge_2_3", "layer3_a", "layer3_crystal"]
    cols = 20
    rows_of = [["surface"] * cols, ["layer1_a" if i % 3 else "layer1_b" for i in range(cols)],
               ["layer1_a"] * cols, ["edge_1_2"] * cols, ["layer2_a" if i % 4 else "layer2_b" for i in range(cols)],
               ["edge_2_3"] * cols, ["layer3_a" if i % 5 else "layer3_crystal" for i in range(cols)], ["layer3_a"] * cols]
    img = Image.new("RGBA", (cols * 16, len(rows_of) * 16))
    for r, row in enumerate(rows_of):
        for c, k in enumerate(row):
            img.paste(to_rgba(t[k]), (c * 16, r * 16))
    crack = to_rgba(t["crack"])
    img.alpha_composite(crack, (5 * 16, 7 * 16))
    img.convert("RGB").resize((img.width * 4, img.height * 4), Image.NEAREST).save(os.path.join(out, "tiles-tiled-x4.png"))
    assert set(keys) <= set(t)


def check(groups):
    for name, items, fw, fh in groups:
        for key, g in items:
            assert len(g) == fh and all(len(r) == fw for r in g), key
            used = {c for r in g for c in r if c}
            assert used <= set(HEX), (key, used - set(HEX))
            assert used, f"{key} is empty"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(os.path.dirname(__file__), "..", "sprites"))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    tr = []
    anims = {}
    for k in TRADERS:
        frames = [(f"{k}_idle_0", trader(k)), (f"{k}_idle_1", trader(k, breathe=1)),
                  (f"{k}_talk_0", trader(k, talk=True)), (f"{k}_talk_1", trader(k, talk=False, breathe=0))]
        tr += frames
        anims[f"{k}_idle"] = {"frames": [f"{k}_idle_0", f"{k}_idle_1"], "frameRate": 2, "repeat": -1}
        anims[f"{k}_talk"] = {"frames": [f"{k}_talk_0", f"{k}_talk_1"], "frameRate": 4, "repeat": -1}
    gd = [(k, goods(k)) for k in GOODS]
    t = tiles()
    tl = list(t.items())
    check([("traders", tr, TW, TH), ("goods", gd, 16, 16), ("tiles", tl, 16, 16)])
    # tiles must be opaque except the crack overlay
    for k, g in tl:
        if k != "crack":
            assert all(c for r in g for c in r), f"tile {k} has holes"
    export_sheet(a.out, "traders", tr, TW, TH, 4, "Traders v0.1 · 24×32, facing right · Pip, Bram, Madame Vole", anims)
    export_sheet(a.out, "goods", gd, 16, 16, 8, "Goods icons v0.1 · 16×16")
    export_sheet(a.out, "tiles", tl, 16, 16, 9, "Tiles v0.1 · 16×16, seamless")
    tiled_preview(t, a.out)
    print(f"OK: {len(TRADERS)} traders ({len(tr)} frames), {len(gd)} goods, {len(tl)} tiles, all on palette, tiles opaque.")


if __name__ == "__main__":
    main()
