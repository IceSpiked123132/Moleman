"""The wide town: three screens (960x180) with Mortimer's home screen in the middle, plus the visitor sprite.

Usage:  python design/tools/make_town_map.py [--out design/town]
Writes:
  design/town/town-960x180.png   the map, opaque, palette only
  design/town/town.json          size, home offset, walk lines, places (with captions for the visitor)
  design/town/town.tmj           the same as a Tiled map (image layer + object layer), for editing in Tiled
  design/town/town-preview.png   the map at x2 with places marked
  design/sprites/visitor.png/.json   the tourist, 12x14: idle 2, walk 4, facing right
Mortimer's home screen is exactly scene-bg-320x180.png at x 320..640, so every existing viewer
coordinate on that screen just gets +320 (HOME_X in town.json).
"""
import argparse
import json
import math
import os
import random
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(__file__))
from make_style_board import (C, DARKER, GROUND, HEX, L2, L3, LIGHTER, Canvas, bayer, build_scene,  # noqa: E402
                              font, outline, stall, text, text_w)

TW, TH = 960, 180
HOME_X = 320


# ------------------------------------------------------------------ shared ground, continuous across screens
def base(cv, backdrop=True):
    if backdrop:
        cv.dither_v(0, TW, 0, 22, "sky deep", "sky")
        cv.rect(0, 22, TW, 40, "sky")
        cv.dither_v(0, TW, 40, GROUND, "sky", "ice")
    cv.rect(0, GROUND - 2, TW, GROUND, "leaf")
    for x in range(0, TW, 3):
        cv.set(x, GROUND - 3, "lime" if x % 6 == 0 else "leaf")
    cv.rect(0, GROUND, TW, GROUND + 2, "moss")
    cv.rect(0, GROUND + 2, TW, L2, "topsoil")
    cv.dither_v(0, TW, GROUND + 2, GROUND + 8, "moss", "topsoil")
    cv.dither_v(0, TW, 86, 104, "topsoil", "loam")
    cv.rect(0, L2, TW, L3, "loam")
    cv.dither_v(0, TW, 120, 140, "loam", "clay")
    cv.rect(0, L3, TW, TH, "deep slate")
    cv.dither_v(0, TW, L3 - 4, L3 + 4, "clay", "deep slate")
    cv.dither_v(0, TW, 160, TH, "deep slate", "night")


def strata(cv, x0, x1, seed):
    rnd = random.Random(seed)
    w = x1 - x0
    for _ in range(w // 8):
        x, y = rnd.randrange(x0, x1), rnd.randrange(GROUND + 8, L2 - 4)
        if rnd.random() < 0.5:
            for i in range(rnd.randint(3, 7)):
                cv.set(x + i, y + (i % 3 == 1), "loam")
        else:
            cv.set(x, y, "sand"); cv.set(x + 1, y, "sand")
    for _ in range(w // 50):
        x, y = rnd.randrange(x0 + 10, x1 - 10), rnd.randrange(GROUND + 10, L2 - 6)
        for i, dy in enumerate([0, -1, -1, 0, 1, 1, 0]):
            cv.set(x + i, y + dy, "nose pink")
        cv.set(x + 6, y, "berry")
    for _ in range(w // 12):
        x, y = rnd.randrange(x0, x1 - 3), rnd.randrange(L2 + 2, L3 - 4)
        cv.rect(x, y, x + 3, y + 2, "stone")
        cv.set(x, y, "fog"); cv.set(x + 2, y + 1, "deep slate")
    for _ in range(w // 80):
        x, y = rnd.randrange(x0 + 10, x1 - 20), rnd.randrange(L3 + 8, TH - 8)
        crystal(cv, x, y)


def crystal(cv, x, y, h=6):
    for dy in range(h):
        for dx in range(-(dy // 2), dy // 2 + 1):
            cv.set(x + dx, y + dy, "ice" if dx < 0 else ("sky" if dx == 0 else "sky deep"))
    cv.set(x, y - 1, "paper")


def house(cv, x, w, h, wall, roof, sign=None, door="clay"):
    """Front-facing house on the street. Lit from the upper left: left edges lighter, shadow to the right."""
    top = GROUND - h
    for y in range(GROUND, GROUND + 3):
        for xx in range(x + 3, x + w + 4):
            cv.shift(xx, y, DARKER)
    cv.rect(x, top, x + w, GROUND, wall)
    cv.rect(x, top, x + 1, GROUND, LIGHTER[wall])
    cv.rect(x + w - 1, top, x + w, GROUND, DARKER[wall])
    for i in range(w // 2 + 3):  # gable roof
        y = top - 1 - i // 1
        if i > (w + 4) // 2:
            break
        for xx in range(x - 2 + i, x + w + 2 - i):
            cv.set(xx, y, roof if xx > x - 2 + i else LIGHTER[roof])
        cv.set(x + w + 1 - i, y, DARKER[roof])
    # windows with a warm lamp and a lit top-left pixel
    for wx in range(x + 3, x + w - 5, 9):
        for wy in (top + 4, top + 13):
            if wy + 5 > GROUND - 20:
                continue
            cv.rect(wx, wy, wx + 5, wy + 5, "night")
            cv.rect(wx + 1, wy + 1, wx + 4, wy + 4, "lamp" if (wx + wy) % 3 else "gold")
            cv.set(wx + 2, wy + 1, "night"); cv.rect(wx + 1, wy + 2, wx + 4, wy + 3, "night")
    dx = x + w // 2 - 3
    cv.rect(dx, GROUND - 11, dx + 7, GROUND, "ink")
    cv.rect(dx + 1, GROUND - 10, dx + 6, GROUND, door)
    cv.rect(dx + 1, GROUND - 10, dx + 2, GROUND, LIGHTER[door])
    cv.set(dx + 5, GROUND - 5, "gold")
    if sign:
        tw = text_w(sign)
        sx = x + (w - tw) // 2
        cv.rect(sx - 2, GROUND - 19, sx + tw + 2, GROUND - 12, "night")
        cv.rect(sx - 2, GROUND - 19, sx + tw + 2, GROUND - 18, "stone")
        text(cv, sx, GROUND - 17, sign, "paper")


def tree(cv, x, h=26):
    cv.rect(x, GROUND - h // 2, x + 3, GROUND, "clay")
    cv.rect(x, GROUND - h // 2, x + 1, GROUND, "loam")
    cx, cy, r = x + 1, GROUND - h // 2 - 7, 9
    for y in range(cy - r, cy + r):
        for xx in range(cx - r - 2, cx + r + 2):
            d = ((xx - cx) / (r + 2)) ** 2 + ((y - cy) / r) ** 2
            if d < 1:
                lit = (xx - cx) + (y - cy) < -4
                dark = (xx - cx) + (y - cy) > 5
                c = "lime" if lit and bayer(xx, y) < 0.6 else ("moss" if dark and bayer(xx, y) < 0.7 else "leaf")
                cv.set(xx, y, c)
    # roots below the street, they stay where Mortimer can find them
    for i in range(18):
        cv.set(x + 1 - i // 2, GROUND + 4 + i, "loam"); cv.set(x + 2 + i // 3, GROUND + 4 + i, "loam")


def post_sign(cv, x, msg, board="sand", ink="clay"):
    cv.rect(x, GROUND - 14, x + 1, GROUND, "loam")
    tw = text_w(msg)
    cv.rect(x - tw // 2 - 2, GROUND - 21, x + tw // 2 + 3, GROUND - 14, board)
    cv.rect(x - tw // 2 - 2, GROUND - 15, x + tw // 2 + 3, GROUND - 14, DARKER[board])
    text(cv, x - tw // 2, GROUND - 20, msg, ink)


def lamp_post(cv, x):
    cv.rect(x, GROUND - 20, x + 1, GROUND, "night")
    cv.rect(x - 1, GROUND - 23, x + 2, GROUND - 20, "gold")
    cv.set(x - 1, GROUND - 23, "lamp")
    cv.rect(x - 2, GROUND - 24, x + 3, GROUND - 23, "night")


# ------------------------------------------------------------------ left screen: Old Town (x 0..320)
def old_town(cv, backdrop=True):
    # far rooftops
    for rx, ry, rw in ([(8, 44, 24), (60, 40, 20), (150, 46, 28), (230, 42, 22), (282, 45, 26)] if backdrop else []):
        for x in range(rx, rx + rw):
            peak = ry - min(x - rx, rx + rw - 1 - x) // 2
            for y in range(peak, GROUND):
                cv.set(x, y, "fog" if y < ry else "stone")
    house(cv, 6, 40, 30, "sand", "brick", "BREAD")
    house(cv, 52, 34, 36, "fog", "sky deep", "SOCKS")
    tree(cv, 98)
    # notice board
    nx = 118
    cv.rect(nx, GROUND - 22, nx + 34, GROUND - 6, "loam")
    cv.rect(nx + 1, GROUND - 21, nx + 33, GROUND - 7, "topsoil")
    for i, (px, py, w, h) in enumerate([(3, 2, 12, 6), (17, 3, 13, 5), (5, 9, 9, 4), (16, 9, 14, 4)]):
        cv.rect(nx + px, GROUND - 22 + py, nx + px + w, GROUND - 22 + py + h, "paper")
        cv.set(nx + px + 1, GROUND - 22 + py, "brick")
    text(cv, nx + 3, GROUND - 19, "LOST", "ink")
    cv.rect(nx + 2, GROUND - 6, nx + 3, GROUND, "clay"); cv.rect(nx + 31, GROUND - 6, nx + 32, GROUND, "clay")
    # the well
    wx = 168
    cv.rect(wx, GROUND - 9, wx + 18, GROUND, "stone")
    for i in range(0, 18, 4):
        cv.set(wx + i, GROUND - 9, "fog"); cv.set(wx + i + 2, GROUND - 5, "deep slate")
    cv.rect(wx + 1, GROUND - 22, wx + 2, GROUND - 9, "loam"); cv.rect(wx + 16, GROUND - 22, wx + 17, GROUND - 9, "clay")
    for i in range(12):
        cv.rect(wx - 2 + i, GROUND - 24 - (i if i < 6 else 11 - i) // 2, wx + 22 - i, GROUND - 23, "berry")
    cv.rect(wx + 8, GROUND - 21, wx + 9, GROUND - 13, "stone")
    cv.rect(wx + 6, GROUND - 13, wx + 11, GROUND - 10, "loam")
    lamp_post(cv, 196)
    house(cv, 206, 44, 32, "topsoil", "berry", "TOWN HALL", door="sky deep")
    cv.rect(256, GROUND - 6, 274, GROUND - 4, "loam"); cv.rect(256, GROUND - 6, 274, GROUND - 5, "topsoil")  # bench
    cv.rect(257, GROUND - 4, 258, GROUND, "clay"); cv.rect(272, GROUND - 4, 273, GROUND, "clay")
    cv.rect(256, GROUND - 11, 274, GROUND - 9, "loam")
    post_sign(cv, 296, "MARKET ->")
    # underground: an old drain pipe, a lost boot, a bone giant in layer 3, the underground stream
    for x in range(20, 140):
        cv.set(x, 80, "fog"); cv.set(x, 81, "stone"); cv.set(x, 82, "stone"); cv.set(x, 83, "deep slate")
    for x in range(30, 140, 18):
        cv.rect(x, 79, x + 2, 85, "stone"); cv.set(x, 79, "fog")
    bx, by = 210, 95  # the boot
    cv.rect(bx, by, bx + 6, by + 8, "clay"); cv.rect(bx, by + 6, bx + 11, by + 9, "clay")
    cv.rect(bx, by, bx + 1, by + 9, "loam"); cv.rect(bx + 1, by + 8, bx + 11, by + 9, "ink")
    cv.set(bx + 2, by + 2, "sand"); cv.set(bx + 2, by + 4, "sand")
    # giant fossil (ribs and a skull)
    fx, fy = 40, 150
    for i in range(6):
        for dy in range(9 - abs(i - 3)):
            cv.set(fx + 6 + i * 5, fy - dy + 6, "paper")
        cv.set(fx + 7 + i * 5, fy + 1, "fog")
    for x in range(fx, fx + 40):
        cv.set(x, fy + 7, "paper"); cv.set(x, fy + 8, "fog")
    for y in range(fy - 2, fy + 8):
        for x in range(fx + 40, fx + 52):
            if ((x - fx - 46) / 6) ** 2 + ((y - fy - 3) / 5) ** 2 < 1:
                cv.set(x, y, "paper")
    cv.set(fx + 48, fy + 1, "ink"); cv.rect(fx + 45, fy + 5, fx + 51, fy + 6, "fog")
    # underground stream, dithered water
    for x in range(130, 320):
        top = 166 + int(2 * math.sin(x / 9))
        for y in range(top, top + 6):
            cv.set(x, y, "sky" if bayer(x, y) < 0.5 + (y - top) * 0.08 else "ice")
        cv.set(x, top, "paper" if x % 7 == 0 else "ice")
    strata(cv, 0, 320, 11)


# ------------------------------------------------------------------ right screen: the edge of town (x 640..960)
def town_edge(cv, backdrop=True):
    o = 640
    for hx, hy, hw in ([(0, 48, 120), (100, 44, 140), (220, 50, 120)] if backdrop else []):  # rolling hills
        for x in range(o + hx, min(TW, o + hx + hw)):
            t = (x - o - hx) / hw
            top = hy + int(10 * (1 - math.sin(t * math.pi)))
            for y in range(top, GROUND - 2):
                cv.set(x, y, "leaf" if bayer(x, y) < 0.4 and y < top + 3 else "moss" if y > top + 6 else "leaf")
    house(cv, o + 6, 36, 28, "paper", "moss", "TEA", door="berry")
    post_sign(cv, o + 62, "TOWN LIMIT")
    # fence
    for x in range(o + 80, o + 150):
        cv.set(x, GROUND - 8, "sand"); cv.set(x, GROUND - 4, "topsoil")
        if (x - o) % 7 == 0:
            cv.rect(x, GROUND - 10, x + 2, GROUND, "sand"); cv.set(x + 1, GROUND - 10, "topsoil")
    tree(cv, o + 160, 30)
    # pond with a lily pad, dithered surface
    px0, px1 = o + 178, o + 236
    for x in range(px0, px1):
        depth = int(4 * math.sin((x - px0) / (px1 - px0) * math.pi))
        for y in range(GROUND - 1, GROUND + depth + 1):
            cv.set(x, y, "sky" if bayer(x, y) < 0.55 else "sky deep")
        cv.set(x, GROUND - 1, "ice" if x % 5 else "paper")
    cv.rect(o + 200, GROUND - 1, o + 205, GROUND, "leaf"); cv.set(o + 200, GROUND - 1, "lime")
    # flowers in the meadow
    rnd = random.Random(3)
    for _ in range(26):
        x = rnd.randrange(o + 240, TW - 4)
        cv.set(x, GROUND - 4, rnd.choice(["brick", "gold", "paper", "nose pink"])); cv.set(x, GROUND - 3, "moss")
    post_sign(cv, o + 290, "MORE DIRT ->")
    # underground: an abandoned rival burrow, a treasure chest, a crystal cave
    cx0, cx1, cy0, cy1 = o + 40, o + 120, 96, 118
    ccx, ccy = (cx0 + cx1) / 2, (cy0 + cy1) / 2
    for y in range(cy0, cy1):
        for x in range(cx0, cx1):
            if ((x - ccx) / ((cx1 - cx0) / 2)) ** 2 + ((y - ccy) / ((cy1 - cy0) / 2)) ** 2 < 1:
                cv.set(x, y, "fur dark" if bayer(x, y) < 0.7 else "clay")
    cv.rect(o + 66, 104, o + 92, 111, "sand")
    text(cv, o + 67, 105, "KEEP OUT", "brick")
    cv.rect(o + 78, 111, o + 79, 116, "loam")
    for i in range(10):  # cobwebs
        cv.set(o + 50 + i, 100 + i // 2, "fog")
    chx, chy = o + 200, 150  # treasure chest, half buried
    cv.rect(chx, chy, chx + 14, chy + 9, "loam"); cv.rect(chx, chy - 3, chx + 14, chy, "topsoil")
    cv.rect(chx, chy - 3, chx + 1, chy + 9, "sand"); cv.rect(chx + 6, chy - 1, chx + 8, chy + 2, "gold")
    cv.rect(chx - 1, chy + 9, chx + 15, chy + 10, "ink")
    for i in range(5):
        cv.set(chx + 3 + i * 2, chy - 4 - i % 2, "gold")
    for x, y, h in [(o + 260, 156, 8), (o + 268, 160, 6), (o + 276, 154, 10), (o + 286, 159, 6)]:  # crystal cave
        crystal(cv, x, y, h)
    strata(cv, o, TW, 13)


# ------------------------------------------------------------------ the map
PLACES = [  # name, x (global), y, caption a visitor reads when close
    ("bakery", 26, GROUND - 10, "BREAD. Mortimer cannot afford it. He has checked."),
    ("sock_shop", 69, GROUND - 10, "SOCKS. Every mole has wondered."),
    ("notice_board", 135, GROUND - 10, "LOST: one dignity. Last seen near Bram's stall."),
    ("well", 177, GROUND - 10, "Wishing well. Mostly worms down there."),
    ("town_hall", 228, GROUND - 10, "Town Hall. Rent goes in, nothing comes out."),
    ("bench", 265, GROUND - 10, "A bench. Pip naps here between bad offers."),
    ("pip", HOME_X + 54, GROUND - 10, "Pip the shrew sells worms. Prices negotiable, feelings not."),
    ("rent_board", HOME_X + 82, GROUND - 10, "RENT 15c. Due every day, like a bad joke."),
    ("burrow", HOME_X + 151, GROUND - 10, "Mortimer's front door. Please knock. He will not answer."),
    ("bram", HOME_X + 186, GROUND - 10, "Bram the badger. NO REFUNDS, no smiles, good pebbles."),
    ("vole", HOME_X + 256, GROUND - 10, "Madame Vole buys the fancy things. Bring a fossil, not small talk."),
    ("tea_house", 640 + 24, GROUND - 10, "TEA. Calm is sold by the cup."),
    ("town_limit", 640 + 62, GROUND - 10, "TOWN LIMIT. Rent does not apply past this sign. Nothing does."),
    ("pond", 640 + 206, GROUND - 10, "A pond. A frog is judging you."),
    ("more_dirt", 640 + 290, GROUND - 10, "MORE DIRT ->. Mortimer's idea of a holiday."),
]
UNDERGROUND = [  # not walkable by the visitor; things the viewer can point at or reveal later
    ("drain_pipe", 80, 81, "An old drain. Mortimer avoids it on principle."),
    ("lost_boot", 215, 99, "A boot. Nobody has ever come back for it."),
    ("giant_fossil", 66, 154, "Something enormous died here. Madame Vole would pay a fortune."),
    ("stream", 225, 168, "An underground stream. The deepest, coldest bath in town."),
    ("rival_burrow", 640 + 80, 107, "An abandoned burrow. KEEP OUT. Whose was it?"),
    ("treasure", 640 + 207, 150, "A chest, half buried. Not on any ledger. Yet."),
    ("crystal_cave", 640 + 272, 158, "A crystal cave in layer 3."),
]


def build_map(backdrop=True):
    cv = Canvas(TW, TH, "sky" if backdrop else None)
    base(cv, backdrop)
    old_town(cv, backdrop)
    town_edge(cv, backdrop)
    home = build_scene(mortimer_in=False, frames=0, books=0, backdrop=backdrop)
    for y in range(TH):
        for x in range(320):
            cv.px[y][HOME_X + x] = home.px[y][x]
    return cv


# ------------------------------------------------------------------ the visitor (12x14), a rabbit tourist
VIS = {
    "idle": [
        ["....k..k....",
         "...kwk.kwk..",
         "...kwk.kwk..",
         "..khhhhhhk..",
         ".khhhhhhhhk.",
         "...kwwwwwk..",
         "...kwwkwwnk.",
         "...kwwwwwk..",
         "..kBBbBBBk..",
         ".kwBbBBcckk.",
         "..kBBBBcck..",
         "...kssssk...",
         "...ks..sk...",
         "...kk..kk..."],
    ],
}


def visitor_frames():
    """Idle 2, walk 4. Sun hat, camera, a loud shirt: clearly not from around here."""
    body = [
        "....k..k....",
        "...kwk.kwk..",
        "...kwk.kwk..",
        "..khhhhhhk..",
        ".khHhhhhhhk.",
        "...kwwwwwk..",
        "...kwwkwwnk.",
        "...kwwwwwk..",
        "..kBrBBrBk..",
        ".kwBBrBcckk.",
        "..kBBBBcCk..",
        "...kssssk...",
    ]
    legs = {
        "stand": ["...ks..sk...", "...kk..kk..."],
        "a": ["..ks....sk..", "..kk....kk.."],
        "b": ["...ks.sk....", "...kkkk.....",],
        "c": ["....ks.sk...", ".....kkkk..."],
    }
    cmap = {"k": "ink", "w": "paper", "h": "gold", "H": "lamp", "B": "sky", "r": "brick", "c": "stone",
            "C": "ice", "s": "sand", "n": "nose pink"}

    def mk(rows):
        rows = [r.ljust(12, ".")[:12] for r in rows]
        return [[cmap.get(ch) for ch in r] for r in rows]

    idle0 = mk(body + legs["stand"])
    blink = body[:6] + ["...kwwwwwnk."] + body[7:]
    idle1 = mk(blink + legs["stand"])
    bob = ["............"] + body[:-1]  # 1 px bob on the passing steps
    walk = [mk(body + legs["a"]), mk(bob + legs["b"]), mk(body + legs["a"]), mk(bob + legs["c"])]
    return [("idle", [idle0, idle1], 2, -1), ("walk", walk, 8, -1)]


def to_rgba(g):
    h, w = len(g), len(g[0])
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    img.putdata([(*C[c], 255) if c else (0, 0, 0, 0) for row in g for c in row])
    return img


def export_visitor(sprites_dir):
    states = visitor_frames()
    sheet = Image.new("RGBA", (4 * 12, len(states) * 14), (0, 0, 0, 0))
    atlas = {"frames": {}, "animations": {}, "meta": {"image": "visitor.png", "size": {"w": sheet.width, "h": sheet.height},
                                                      "scale": "1", "format": "RGBA8888", "facing": "right",
                                                      "frame": {"w": 12, "h": 14, "feet_y": 13}}}
    for r, (name, frames, fps, rep) in enumerate(states):
        keys = []
        for c, g in enumerate(frames):
            assert len(g) == 14 and all(len(row) == 12 for row in g), name
            assert {x for row in g for x in row if x} <= set(HEX)
            sheet.paste(to_rgba(g), (c * 12, r * 14))
            k = f"visitor_{name}_{c}"
            keys.append(k)
            atlas["frames"][k] = {"frame": {"x": c * 12, "y": r * 14, "w": 12, "h": 14}, "rotated": False,
                                  "trimmed": False, "spriteSourceSize": {"x": 0, "y": 0, "w": 12, "h": 14},
                                  "sourceSize": {"w": 12, "h": 14}}
        atlas["animations"][f"visitor_{name}"] = {"frames": keys, "frameRate": fps, "repeat": rep}
    sheet.save(os.path.join(sprites_dir, "visitor.png"))
    with open(os.path.join(sprites_dir, "visitor.json"), "w") as f:
        json.dump(atlas, f, indent=2)
        f.write("\n")
    prev = Image.new("RGB", (6 * 12 * 8 + 40, 14 * 8 + 40), C["paper"])
    for i, g in enumerate(states[0][1] + states[1][1]):
        im = to_rgba(g).resize((96, 112), Image.NEAREST)
        prev.paste(im, (20 + i * 104, 20), im)
    prev.save(os.path.join(sprites_dir, "visitor-preview.png"))


def export_map(cv, out):
    img = cv.to_image(1)
    img.save(os.path.join(out, "town-960x180.png"))
    meta = {
        "size": {"w": TW, "h": TH},
        "image": "town-960x180.png",
        "home_x": HOME_X,
        "home_note": "x 320..640 is scene-bg-320x180.png exactly. Add home_x to every coordinate on Mortimer's screen.",
        "ground_y": GROUND,
        "walk": {"surface": {"y": GROUND - 10, "x0": 6, "x1": TW - 6, "note": "visitor feet line, same as the viewer's"}},
        "blocked": [{"x0": 640 + 178, "x1": 640 + 236, "why": "the pond (the visitor walks around it on the path above)"}],
        "camera": {"bounds": {"x": 0, "y": 0, "w": TW, "h": TH}, "start_x": HOME_X,
                   "note": "follow the visitor horizontally; the world is one screen tall"},
        "places": [{"name": n, "x": x, "y": y, "caption": c} for n, x, y, c in PLACES],
        "underground": [{"name": n, "x": x, "y": y, "caption": c} for n, x, y, c in UNDERGROUND],
    }
    with open(os.path.join(out, "town.json"), "w") as f:
        json.dump(meta, f, indent=2)
        f.write("\n")
    # Tiled map: 60 x 12 tiles of 16 px (960 x 192). The image fills the top 180 px.
    objs = []
    for i, (n, x, y, c) in enumerate(PLACES + UNDERGROUND, start=1):
        objs.append({"id": i, "name": n, "type": "place" if (n, x, y, c) in PLACES else "underground",
                     "x": x, "y": y, "width": 0, "height": 0, "point": True, "rotation": 0, "visible": True,
                     "properties": [{"name": "caption", "type": "string", "value": c}]})
    nid = len(objs) + 1
    objs.append({"id": nid, "name": "walk_surface", "type": "walk", "x": 6, "y": GROUND - 10, "width": 0, "height": 0,
                 "polyline": [{"x": 0, "y": 0}, {"x": TW - 12, "y": 0}], "rotation": 0, "visible": True})
    tmj = {"type": "map", "version": "1.10", "tiledversion": "1.10.2", "orientation": "orthogonal",
           "renderorder": "right-down", "width": 60, "height": 12, "tilewidth": 16, "tileheight": 16,
           "infinite": False, "nextlayerid": 3, "nextobjectid": nid + 1, "tilesets": [],
           "layers": [
               {"id": 1, "name": "town", "type": "imagelayer", "image": "town-960x180.png", "x": 0, "y": 0,
                "offsetx": 0, "offsety": 0, "opacity": 1, "visible": True, "repeatx": False, "repeaty": False},
               {"id": 2, "name": "places", "type": "objectgroup", "draworder": "topdown", "objects": objs,
                "x": 0, "y": 0, "opacity": 1, "visible": True}]}
    with open(os.path.join(out, "town.tmj"), "w") as f:
        json.dump(tmj, f, indent=2)
        f.write("\n")
    # preview with places marked
    s = 2
    prev = img.resize((TW * s, TH * s), Image.NEAREST).convert("RGB")
    d = ImageDraw.Draw(prev)
    for x in (HOME_X, HOME_X + 320):
        d.line([x * s, 0, x * s, TH * s], fill=C["brick"], width=2)
    for n, x, y, c in PLACES:
        d.ellipse([x * s - 4, y * s - 4, x * s + 4, y * s + 4], fill=C["brick"], outline=C["ink"])
    for n, x, y, c in UNDERGROUND:
        d.ellipse([x * s - 4, y * s - 4, x * s + 4, y * s + 4], fill=C["gold"], outline=C["ink"])
    d.text((HOME_X * s + 8, 6), "Mortimer's home screen (unchanged)", font=font(16, True), fill=C["paper"])
    d.text((8, 6), "Old Town", font=font(16, True), fill=C["paper"])
    d.text(((HOME_X + 320) * s + 8, 6), "Edge of town", font=font(16, True), fill=C["paper"])
    prev.save(os.path.join(out, "town-preview.png"))
    return img


def check(cv, img):
    assert all(c for row in cv.px for c in row), "map must be opaque"
    assert {c for row in cv.px for c in row} <= set(HEX)
    home = build_scene(mortimer_in=False, frames=0, books=0)
    assert all(cv.px[y][HOME_X + x] == home.px[y][x] for y in range(TH) for x in range(320)), "home screen changed"
    stray = {c for _, c in img.getcolors(1 << 16)} - set(C.values())
    assert not stray, stray
    for n, x, y, _ in PLACES:
        assert 0 <= x < TW and y == GROUND - 10, n


def main():
    ap = argparse.ArgumentParser()
    here = os.path.dirname(__file__)
    ap.add_argument("--out", default=os.path.join(here, "..", "town"))
    ap.add_argument("--sprites", default=os.path.join(here, "..", "sprites"))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    cv = build_map()
    img = export_map(cv, a.out)
    check(cv, img)
    export_visitor(a.sprites)
    print(f"OK: town {TW}x{TH}, home screen unchanged at x {HOME_X}, {len(PLACES)} places, "
          f"{len(UNDERGROUND)} underground spots, visitor sprite 12x14 (idle 2, walk 4).")


if __name__ == "__main__":
    main()
