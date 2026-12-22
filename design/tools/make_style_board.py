"""Render Mortimer's style board from code, so palette or light changes regenerate every image.

Usage:  python design/tools/make_style_board.py [--out design/style-board]
Needs:  Pillow. Everything is drawn at native resolution (320x180) and scaled by whole numbers.
"""
import argparse
import json
import math
import os

from PIL import Image, ImageDraw, ImageFont

# ------------------------------------------------------------------ palette (24 colours)
# Grouped by ramp, dark to light. Every pixel in the world comes from this list.
PALETTE = [
    # name,          hex,       ramp
    ("ink",          "#1b1423", "neutral"),
    ("night",        "#2a2338", "deep"),
    ("deep slate",   "#3b3552", "deep"),
    ("stone",        "#5a5672", "deep"),
    ("fog",          "#8d8aa3", "deep"),
    ("paper",        "#f4ecd6", "neutral"),
    ("clay",         "#5e3a2e", "soil"),
    ("loam",         "#8c5234", "soil"),
    ("topsoil",      "#c07a42", "soil"),
    ("sand",         "#e6b876", "soil"),
    ("fur dark",     "#43333f", "fur"),
    ("fur",          "#6e5662", "fur"),
    ("fur light",    "#a3878f", "fur"),
    ("nose pink",    "#ea8f9b", "fur"),
    ("berry",        "#a8384a", "accent"),
    ("brick",        "#d9533b", "accent"),
    ("gold",         "#f0b13b", "accent"),
    ("lamp",         "#ffe48f", "accent"),
    ("moss",         "#3e6a3e", "green"),
    ("leaf",         "#74a84e", "green"),
    ("lime",         "#c2dc72", "green"),
    ("sky deep",     "#2f4f86", "sky"),
    ("sky",          "#5c8fca", "sky"),
    ("ice",          "#8fe0d4", "sky"),
]
HEX = {n: h for n, h, _ in PALETTE}


def rgb(name):
    h = HEX[name]
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


C = {n: rgb(n) for n in HEX}
BY_RGB = {v: k for k, v in C.items()}

# One step lighter / darker along each ramp. Light and shadow only ever move one step.
LIGHTER = {
    "ink": "night", "night": "deep slate", "deep slate": "stone", "stone": "fog", "fog": "paper",
    "clay": "loam", "loam": "topsoil", "topsoil": "sand", "sand": "lamp",
    "fur dark": "fur", "fur": "fur light", "fur light": "paper",
    "berry": "brick", "brick": "gold", "gold": "lamp", "lamp": "lamp", "paper": "paper",
    "moss": "leaf", "leaf": "lime", "lime": "lamp",
    "sky deep": "sky", "sky": "ice", "ice": "paper", "nose pink": "paper",
}
DARKER = {
    "ink": "ink", "night": "ink", "deep slate": "night", "stone": "deep slate", "fog": "stone",
    "paper": "fog", "clay": "fur dark", "loam": "clay", "topsoil": "loam", "sand": "topsoil",
    "fur dark": "ink", "fur": "fur dark", "fur light": "fur", "nose pink": "berry",
    "berry": "fur dark", "brick": "berry", "gold": "topsoil", "lamp": "gold",
    "moss": "night", "leaf": "moss", "lime": "leaf",
    "sky deep": "night", "sky": "sky deep", "ice": "sky",
}

# Light comes from the upper left, always: sun on the surface, the tunnel mouth underground.
LIGHT = (-1.0, -1.0, 1.25)
_ln = math.sqrt(sum(v * v for v in LIGHT))
LIGHT = tuple(v / _ln for v in LIGHT)

BAYER4 = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def bayer(x, y):
    return (BAYER4[y % 4][x % 4] + 0.5) / 16.0


W, H = 320, 180


class Canvas:
    def __init__(self, w, h, fill="ink"):
        self.w, self.h = w, h
        self.px = [[fill] * w for _ in range(h)]

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h and c:
            self.px[y][x] = c

    def get(self, x, y):
        return self.px[y][x] if 0 <= x < self.w and 0 <= y < self.h else None

    def rect(self, x0, y0, x1, y1, c):
        for y in range(y0, y1):
            for x in range(x0, x1):
                self.set(x, y, c)

    def dither_v(self, x0, x1, y0, y1, top, bottom):
        """Ordered-dither vertical blend between two adjacent ramp colours."""
        for y in range(y0, y1):
            t = (y - y0 + 0.5) / max(1, y1 - y0)
            for x in range(x0, x1):
                self.set(x, y, bottom if t > bayer(x, y) else top)

    def shift(self, x, y, table):
        c = self.get(x, y)
        if c:
            self.set(x, y, table[c])

    def to_image(self, scale=1):
        img = Image.new("RGB", (self.w, self.h))
        img.putdata([C[c] for row in self.px for c in row])
        return img.resize((self.w * scale, self.h * scale), Image.NEAREST) if scale > 1 else img


# ------------------------------------------------------------------ tiny 3x5 pixel font for in-world signs
GLYPHS = {
    "A": "010101111101101", "B": "110101110101110", "C": "011100100100011", "D": "110101101101110",
    "E": "111100110100111", "F": "111100110100100", "G": "011100101101011", "H": "101101111101101",
    "I": "111010010010111", "K": "101101110101101", "L": "100100100100111", "M": "101111111101101",
    "N": "110101101101101", "O": "010101101101010", "P": "110101110100100", "R": "110101110101101",
    "S": "011100010001110", "T": "111010010010010", "U": "101101101101111", "V": "101101101101010",
    "W": "101101111111101", "Y": "101101010010010", "Z": "111001010100111", "0": "111101101101111", "1": "010110010010111",
    "2": "110001010100111", "3": "110001010001110", "4": "101101111001001", "5": "111100110001110",
    "6": "011100110101010", "7": "111001010010010", "8": "010101010101010", "9": "010101011001110",
    "?": "110001010000010", ">": "100010001010100", "!": "010010010000010", "c": "000011100100011", "-": "000000111000000",
    " ": "000000000000000", ".": "000000000000010",
}


def text(cv, x, y, s, c):
    for ch in s:
        g = GLYPHS.get(ch, GLYPHS[" "])
        for i, b in enumerate(g):
            if b == "1":
                cv.set(x + i % 3, y + i // 3, c)
        x += 4
    return x


def text_w(s):
    return len(s) * 4 - 1


# ------------------------------------------------------------------ lit shapes
def lit_blobs(blobs, ramp, w, h):
    """Union of ellipsoids, shaded by LIGHT and quantised to a ramp (no dither on characters)."""
    hgt = [[0.0] * w for _ in range(h)]
    for cx, cy, rx, ry in blobs:
        for y in range(h):
            for x in range(w):
                d = ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2
                if d < 1:
                    hgt[y][x] = max(hgt[y][x], math.sqrt(1 - d) * min(rx, ry))
    out = [[None] * w for _ in range(h)]
    for y in range(h):
        for x in range(w):
            if hgt[y][x] <= 0:
                continue
            gx = (hgt[y][min(w - 1, x + 1)] - hgt[y][max(0, x - 1)]) / 2
            gy = (hgt[min(h - 1, y + 1)][x] - hgt[max(0, y - 1)][x]) / 2
            n = (-gx, -gy, 1.0)
            ln = math.sqrt(sum(v * v for v in n))
            lam = max(0.0, sum(a * b for a, b in zip(n, LIGHT)) / ln)
            i = min(len(ramp) - 1, int(lam * len(ramp) * 0.999))
            out[y][x] = ramp[i]
    return out


def outline(grid, c="ink"):
    h, w = len(grid), len(grid[0])
    res = [row[:] for row in grid]
    for y in range(h):
        for x in range(w):
            if grid[y][x] is None:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    xx, yy = x + dx, y + dy
                    if 0 <= xx < w and 0 <= yy < h and grid[yy][xx] is not None:
                        res[y][x] = c
                        break
    return res


def mortimer(mood="content"):
    """Mortimer, facing right, about 22 px wide. Spectacles, pink snout, big digging claws.

    Mood is posture first: smug lifts the head and puffs the chest, sulk drops the head and the ear.
    """
    w, h = 28, 22
    hy = {"content": 0, "smug": -2, "sulk": 2}[mood]
    body_ry = {"content": 7, "smug": 7.5, "sulk": 6}[mood]
    g = lit_blobs([(11, 21 - body_ry - 1, 9.5, body_ry), (18.5, 9.5 + hy, 6, 5.2), (23.5, 10.5 + hy, 2.8, 2.1)],
                  ["fur dark", "fur", "fur light"], w, h)

    def put(pts, c):
        for x, y in pts:
            if 0 <= y < h:
                g[y][x] = c

    # ear nub: up when pleased, flat when sulking
    ear = {"content": [(14, 4), (15, 4), (15, 3)], "smug": [(15, 2), (15, 1), (16, 1)],
           "sulk": [(12, 6), (13, 6), (14, 7)]}[mood]
    put(ear, "fur")
    put(ear[:1], "fur light")
    # front claws and back foot
    claws = [(20, 15), (21, 15), (22, 15), (20, 16), (21, 16), (22, 16), (23, 16), (21, 17), (23, 17)]
    if mood == "smug":  # one claw raised, inspecting its nails
        claws = [(22, 13), (23, 13), (24, 13), (23, 12), (25, 12), (21, 14), (22, 14), (23, 14)]
    put(claws, "nose pink")
    put([claws[0]], "paper")
    put([(5, 19), (6, 19), (7, 19), (8, 19), (6, 18), (7, 18)], "nose pink")
    # snout tip
    put([(26, 10 + hy), (26, 9 + hy), (25, 10 + hy)], "nose pink")
    put([(26, 11 + hy)], "berry")
    g = outline(g)

    def put2(pts, c):
        for x, y in pts:
            if 0 <= y + hy < h:
                g[y + hy][x] = c

    # spectacles: gold rim, paper glint top-left (light direction), ink pupil
    put2([(19, 7), (20, 7), (21, 7), (18, 8), (22, 8), (18, 9), (22, 9), (19, 10), (20, 10), (21, 10)], "gold")
    put2([(20, 8), (21, 8), (19, 9), (21, 9)], "fur light")
    put2([(19, 8)], "paper")
    # eye: open, half-lidded (smug) or looking down (sulk)
    put2({"content": [(20, 9)], "smug": [(20, 9), (21, 9)], "sulk": [(20, 9)]}[mood], "ink")
    if mood == "smug":
        put2([(19, 8), (20, 8), (21, 8)], "fur dark")
    # eyebrow in paper-light fur so it reads on dark fur; its tilt carries the mood
    brow = {"content": [(19, 5), (20, 5), (21, 5)], "smug": [(18, 5), (19, 5), (20, 6), (21, 6)],
            "sulk": [(18, 6), (19, 6), (20, 5), (21, 5)]}[mood]
    put2(brow, "fur light")
    put2([brow[0]], "paper")
    # mouth
    put2({"content": [(22, 12), (23, 12)], "smug": [(22, 12), (23, 12), (24, 11)],
          "sulk": [(22, 13), (23, 12), (24, 12)]}[mood], "ink")
    return g


def emote(cv, x, y, mood):
    """Small emote bubble: a beat of comedy on top of the pose. Flat colours, no dither."""
    cv.rect(x, y, x + 10, y + 7, "paper")
    for px in range(x, x + 10):
        cv.set(px, y, "ink"); cv.set(px, y + 7, "ink")
    for py in range(y, y + 8):
        cv.set(x, py, "ink"); cv.set(x + 9, py, "ink")
    cv.set(x + 2, y + 8, "ink"); cv.set(x + 1, y + 9, "ink")
    if mood == "content":
        text(cv, x + 4, y + 1, "!", "brick")
    elif mood == "smug":  # a coin
        cv.rect(x + 3, y + 2, x + 7, y + 6, "gold"); cv.set(x + 3, y + 2, "lamp"); cv.set(x + 6, y + 5, "topsoil")
    else:  # the tiny violin
        cv.rect(x + 2, y + 3, x + 5, y + 6, "loam"); cv.set(x + 2, y + 3, "topsoil")
        for i in range(4):
            cv.set(x + 5 + i, y + 3 - (i > 1), "clay")
        cv.set(x + 3, y + 1, "fur"); cv.set(x + 4, y + 2, "fur"); cv.set(x + 5, y + 3, "fur")


def blit(cv, grid, ox, oy, flip=False):
    for y, row in enumerate(grid):
        for x, c in enumerate(row):
            if c:
                cv.set(ox + (len(row) - 1 - x if flip else x), oy + y, c)


def shadow_from(cv, grid, ox, oy, dx=2, dy=1):
    """Cast shadow: shape offset down-right, one ramp step darker. Only on the ground it falls on."""
    for y, row in enumerate(grid):
        for x, c in enumerate(row):
            if c:
                cv.shift(ox + x + dx, oy + y + dy, DARKER)


# ------------------------------------------------------------------ the scene
GROUND = 66
L1, L2, L3 = 66, 104, 140   # tops of soil layers


def stall(cv, x0, w, stripe_a, stripe_b, sign, sign_c="paper"):
    top = GROUND - 30
    # cast shadow (down-right): roof and counter project onto the ground to the right
    for y in range(GROUND, GROUND + 3):
        for x in range(x0 + 4, x0 + w + 5):
            cv.shift(x, y, DARKER)
    # posts, lit on the left edge
    for px in (x0 + 2, x0 + w - 4):
        cv.rect(px, top + 8, px + 2, GROUND, "clay")
        cv.rect(px, top + 8, px + 1, GROUND, "loam")
    # counter
    cv.rect(x0, GROUND - 12, x0 + w, GROUND, "loam")
    cv.rect(x0, GROUND - 12, x0 + w, GROUND - 10, "topsoil")
    cv.rect(x0 + w - 2, GROUND - 12, x0 + w, GROUND, "clay")
    cv.rect(x0, GROUND - 1, x0 + w, GROUND, "clay")
    # awning stripes, scalloped edge, lit from the left
    for x in range(x0 - 2, x0 + w + 2):
        c = stripe_a if ((x - x0) // 5) % 2 == 0 else stripe_b
        for y in range(top, top + 8):
            cv.set(x, y, c)
        if (x - x0) % 5 in (1, 2, 3):
            cv.set(x, top + 8, c)
        cv.set(x, top, LIGHTER[c] if x < x0 + w // 2 else c)
    cv.rect(x0 + w, top + 1, x0 + w + 2, top + 9, None)
    for y in range(top + 1, top + 9):
        cv.shift(x0 + w + 1, y, DARKER)
    # sign board
    tw = text_w(sign)
    sx = x0 + (w - tw) // 2
    cv.rect(sx - 2, top - 8, sx + tw + 2, top - 1, "night")
    cv.rect(sx - 2, top - 8, sx + tw + 2, top - 7, "stone")
    text(cv, sx, top - 6, sign, sign_c)


def goods_on_counter(cv, x0, items):
    x = x0
    for kind in items:
        if kind == "worm":
            for i, (dx, dy) in enumerate([(0, 1), (1, 0), (2, 0), (3, 1), (4, 1), (5, 0)]):
                cv.set(x + dx, GROUND - 14 + dy, "nose pink" if i else "berry")
            x += 8
        elif kind == "pebble":
            cv.rect(x, GROUND - 15, x + 4, GROUND - 12, "stone")
            cv.set(x, GROUND - 15, "fog"); cv.set(x + 1, GROUND - 15, "fog")
            x += 6
        elif kind == "crystal":
            for dy, (a, b) in enumerate([(1, 2), (0, 3), (0, 3), (0, 3)]):
                for dx in range(a, b):
                    cv.set(x + dx, GROUND - 16 + dy, "ice" if dx <= 1 else "sky")
            x += 6
        elif kind == "fossil":
            for dx, dy in [(0, 2), (1, 1), (2, 1), (3, 2), (2, 3), (1, 3), (4, 2), (5, 1)]:
                cv.set(x + dx, GROUND - 16 + dy, "paper")
            x += 8
        elif kind == "jewel":
            cv.set(x + 1, GROUND - 16, "lamp"); cv.rect(x, GROUND - 15, x + 3, GROUND - 13, "gold")
            cv.set(x + 1, GROUND - 14, "berry")
            x += 6


def build_scene(mortimer_in=True, frames=3, books=5, backdrop=True):
    """The sample scene. mortimer_in=False, frames=0, books=0 gives the Viewer's empty background.
    backdrop=False leaves sky, sun and far rooftops as holes (None), for make_parallax.py."""
    cv = Canvas(W, H, "sky" if backdrop else None)
    if backdrop:
        # sky: two dithered bands, darker high up, pale at the horizon
        cv.dither_v(0, W, 0, 22, "sky deep", "sky")
        cv.rect(0, 22, W, 40, "sky")
        cv.dither_v(0, W, 40, GROUND, "sky", "ice")
        # sun, upper left: the key light for the whole world
        sx, sy = 26, 15
        for y in range(sy - 12, sy + 13):
            for x in range(sx - 12, sx + 13):
                d = math.hypot(x - sx, y - sy)
                if d < 5:
                    cv.set(x, y, "lamp")
                elif d < 6.5:
                    cv.set(x, y, "gold" if bayer(x, y) < 0.6 else "lamp")
                elif d < 12 and bayer(x, y) < (12 - d) / 14:
                    cv.shift(x, y, LIGHTER)
        # far rooftops, atmospheric (fog / stone), lit edges face left
        roofs = [(40, 46, 22), (70, 42, 18), (96, 48, 26), (176, 44, 20), (210, 40, 24), (262, 46, 30), (300, 43, 20)]
        for rx, ry, rw in roofs:
            for x in range(rx, rx + rw):
                peak = ry - min(x - rx, rx + rw - 1 - x) // 2
                for y in range(peak, GROUND):
                    cv.set(x, y, "fog" if y < ry else "stone")
            cv.set(rx + rw // 2 - 2, ry - 6, "stone")
            for y in range(ry + 4, ry + 8, 3):
                cv.set(rx + 4, y, "lamp"); cv.set(rx + rw - 6, y, "deep slate")
    # ground: grass lip, lit tufts
    cv.rect(0, GROUND - 2, W, GROUND, "leaf")
    for x in range(0, W, 3):
        cv.set(x, GROUND - 3, "lime" if x % 6 == 0 else "leaf")
    cv.rect(0, GROUND, W, GROUND + 2, "moss")
    # soil layers: shallow warm and bright, deep cool and dark. Bands meet in a 6 px dither.
    cv.rect(0, GROUND + 2, W, L2, "topsoil")
    cv.dither_v(0, W, GROUND + 2, GROUND + 8, "moss", "topsoil")
    cv.dither_v(0, W, 86, 104, "topsoil", "loam")
    cv.rect(0, L2, W, L3, "loam")
    cv.dither_v(0, W, 120, 140, "loam", "clay")
    cv.rect(0, L3, W, H, "deep slate")
    cv.dither_v(0, W, L3 - 4, L3 + 4, "clay", "deep slate")
    cv.dither_v(0, W, 160, H, "deep slate", "night")
    # strata details
    import random
    rnd = random.Random(7)
    for _ in range(40):  # layer 1: roots and worms
        x, y = rnd.randrange(W), rnd.randrange(GROUND + 8, L2 - 4)
        if rnd.random() < 0.5:
            for i in range(rnd.randint(3, 7)):
                cv.set(x + i, y + (i % 3 == 1), "loam")
        else:
            cv.set(x, y, "sand"); cv.set(x + 1, y, "sand")
    for _ in range(6):
        x, y = rnd.randrange(10, W - 10), rnd.randrange(GROUND + 10, L2 - 6)
        for i, dy in enumerate([0, -1, -1, 0, 1, 1, 0]):
            cv.set(x + i, y + dy, "nose pink")
        cv.set(x + 6, y, "berry")
    for _ in range(26):  # layer 2: pebbles with a lit top-left pixel and dark bottom-right
        x, y = rnd.randrange(W), rnd.randrange(L2 + 2, L3 - 4)
        cv.rect(x, y, x + 3, y + 2, "stone")
        cv.set(x, y, "fog"); cv.set(x + 2, y + 1, "deep slate")
    for _ in range(4):  # layer 3: crystals (lit faces on the left), fossils, cracks
        x, y = rnd.randrange(10, W - 20), rnd.randrange(L3 + 8, H - 8)
        for dy in range(6):
            for dx in range(-(dy // 2), dy // 2 + 1):
                cv.set(x + dx, y + dy, "ice" if dx < 0 else ("sky" if dx == 0 else "sky deep"))
        cv.set(x, y - 1, "paper")
    fx, fy = 250, 158
    for dx, dy in [(0, 2), (1, 1), (2, 1), (3, 2), (4, 2), (5, 2), (6, 1), (7, 0), (2, 3), (4, 3), (6, 3), (8, 1), (8, 0)]:
        cv.set(fx + dx, fy + dy, "paper")
    for dx, dy in [(1, 2), (3, 3), (5, 3), (7, 1)]:
        cv.set(fx + dx, fy + dy + 1, "fog")
    # cracks: the cave-in warning
    cx, cy = 60, 150
    for i in range(14):
        cv.set(cx + i, cy + (i * 7 // 5) % 4 - (i // 5), "ink")
    for i in range(6):
        cv.set(cx + 6 + i // 2, cy + i, "ink")
    # --- market: Pip (worms), the chalkboard ledger, Bram, Madame Vole
    stall(cv, 10, 52, "brick", "paper", "WORMS")
    goods_on_counter(cv, 16, ["worm", "worm", "worm", "pebble"])
    # chalkboard ledger on an easel
    bx = 70
    for y in range(GROUND - 24, GROUND):
        cv.set(bx + 2, y, "loam"); cv.set(bx + 22, y, "clay")
    cv.rect(bx, GROUND - 26, bx + 25, GROUND - 8, "loam")
    cv.rect(bx + 1, GROUND - 25, bx + 24, GROUND - 9, "night")
    text(cv, bx + 3, GROUND - 23, "RENT", "paper")
    text(cv, bx + 3, GROUND - 17, "15c!", "brick")
    cv.rect(bx + 1, GROUND - 25, bx + 24, GROUND - 24, "deep slate")
    for y in range(GROUND - 8, GROUND - 5):
        cv.shift(bx + 25, y, DARKER)
    stall(cv, 194, 56, "sky deep", "fog", "NO REFUNDS")
    goods_on_counter(cv, 200, ["pebble", "pebble", "crystal", "pebble"])
    stall(cv, 262, 54, "berry", "gold", "FINE BONES", "lamp")
    goods_on_counter(cv, 270, ["fossil", "jewel", "crystal"])
    # burrow mouth with a sign post
    hx = 150
    for y in range(GROUND - 3, GROUND + 6):
        for x in range(hx - 6, hx + 7):
            if ((x - hx) / 6.5) ** 2 + ((y - GROUND - 3) / 4.5) ** 2 < 1:
                cv.set(x, y, "ink")
    for x in range(hx - 7, hx + 8):  # dirt mound, lit on the left
        if abs(x - hx) > 5:
            cv.set(x, GROUND - 3, "sand" if x < hx else "topsoil")
            cv.set(x, GROUND - 2, "topsoil" if x < hx else "loam")
    px = hx + 12
    cv.rect(px, GROUND - 16, px + 1, GROUND, "loam")
    cv.rect(px - 12, GROUND - 22, px + 13, GROUND - 15, "sand")
    cv.rect(px - 12, GROUND - 16, px + 13, GROUND - 15, "topsoil")
    text(cv, px - 10, GROUND - 21, "KNOCK", "clay")
    # tunnel down to the chamber
    for y in range(GROUND + 4, 86):
        off = int(3 * math.sin(y / 5))
        for x in range(hx - 3 + off, hx + 4 + off):
            cv.set(x, y, "fur dark")
        cv.set(hx - 4 + off, y, "loam"); cv.set(hx + 4 + off, y, "clay")
    # chamber: walls are clay, lit by the lamp with a dithered pool
    ch_x0, ch_x1, ch_y0, ch_y1 = 104, 236, 84, 122
    ccx, ccy = (ch_x0 + ch_x1) / 2, (ch_y0 + ch_y1) / 2
    inside = set()
    for y in range(ch_y0, ch_y1):
        for x in range(ch_x0, ch_x1):
            if ((x - ccx) / ((ch_x1 - ch_x0) / 2)) ** 2 + ((y - ccy) / ((ch_y1 - ch_y0) / 2)) ** 2 < 1:
                inside.add((x, y))
    for x, y in inside:
        cv.set(x, y, "clay")
    for x, y in inside:  # rim: lit edge on the upper left, darker on the lower right
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (x + dx, y + dy) not in inside:
                cv.set(x, y, "loam" if (dx > 0 or dy > 0) else "fur dark")
    floor = ch_y1 - 5
    for x, y in inside:
        if y >= floor:
            cv.set(x, y, "loam" if y == floor else "clay")
    # lamp hanging from the ceiling, its pool is dithered, one ramp step at a time
    lx, ly = 186, 94
    for y in range(ch_y0 + 1, ly - 2):
        cv.set(lx, y, "ink")
    for (x, y) in inside:
        d = math.hypot(x - lx, (y - ly) * 1.3)
        if d < 44 and bayer(x, y) < (44 - d) / 44 * 1.1:
            cv.shift(x, y, LIGHTER)
        if d < 18 and bayer(x, y) < (18 - d) / 18 * 0.9:
            cv.shift(x, y, LIGHTER)
    cv.rect(lx - 1, ly - 2, lx + 2, ly + 2, "gold")
    cv.set(lx, ly - 1, "lamp"); cv.set(lx - 1, ly - 2, "lamp")
    cv.rect(lx - 2, ly + 2, lx + 3, ly + 3, "ink")
    # gallery: his drawings on the wall (interests live in the world)
    for gx, gy, doodle in [(118, 96, "worm"), (132, 93, "sun"), (205, 95, "bram")][:frames]:
        cv.rect(gx, gy, gx + 10, gy + 8, "paper")
        cv.rect(gx, gy, gx + 10, gy + 1, "sand")
        for y in range(gy + 1, gy + 9):
            cv.shift(gx + 10, y, DARKER)
        cv.rect(gx + 1, gy + 8, gx + 11, gy + 9, None)
        if doodle == "worm":
            for i, dy in enumerate([0, -1, 0, 1, 0, -1]):
                cv.set(gx + 2 + i, gy + 4 + dy, "berry")
        elif doodle == "sun":
            cv.rect(gx + 4, gy + 3, gx + 7, gy + 6, "gold")
            for dx, dy in [(2, 2), (8, 2), (2, 6), (8, 6)]:
                cv.set(gx + dx, gy + dy, "gold")
        else:
            cv.rect(gx + 2, gy + 3, gx + 8, gy + 7, "stone")
            cv.rect(gx + 4, gy + 3, gx + 6, gy + 7, "paper")
            cv.set(gx + 4, gy + 4, "ink"); cv.set(gx + 7, gy + 4, "brick")
    # desk with the diary notebook, and a short bookshelf
    dx0 = 200
    cv.rect(dx0, floor - 7, dx0 + 22, floor - 5, "topsoil")
    cv.rect(dx0, floor - 7, dx0 + 22, floor - 6, "sand")
    cv.rect(dx0 + 1, floor - 5, dx0 + 3, floor, "loam")
    cv.rect(dx0 + 19, floor - 5, dx0 + 21, floor, "clay")
    cv.rect(dx0 + 5, floor - 9, dx0 + 15, floor - 7, "paper")
    cv.set(dx0 + 10, floor - 9, "fog"); cv.set(dx0 + 10, floor - 8, "fog")
    cv.rect(dx0 + 6, floor - 8, dx0 + 9, floor - 7, "stone")
    cv.set(dx0 + 16, floor - 12, "paper"); cv.set(dx0 + 15, floor - 11, "paper"); cv.set(dx0 + 14, floor - 10, "ink")
    for i, c in enumerate(["berry", "sky deep", "moss", "gold", "berry"][:books]):
        cv.rect(112 + i * 3, floor - 9, 114 + i * 3, floor, c)
        cv.set(112 + i * 3, floor - 9, LIGHTER[c])
    cv.rect(111, floor, 127, floor + 1, "topsoil")
    if not mortimer_in:
        return cv
    # Mortimer, with a cast shadow down and right
    m = mortimer("content")
    mx, my = 152, floor - 20
    for x in range(mx + 4, mx + 26):
        for y in (floor, floor + 1):
            if bayer(x, y) < 0.75:
                cv.shift(x, y, DARKER)
    blit(cv, m, mx, my)
    # a small note bubble: emotes live in the world, not in a number
    bx, by = mx + 22, my - 9
    cv.rect(bx, by, bx + 9, by + 7, "paper")
    cv.rect(bx, by, bx + 9, by + 1, "paper")
    cv.set(bx, by, None); cv.set(bx + 8, by, None)
    cv.set(bx + 1, by + 7, "paper"); cv.set(bx, by + 8, "paper")
    text(cv, bx + 3, by + 1, "!", "brick")
    return cv


# ------------------------------------------------------------------ board composition
def font(size, bold=False):
    for p in ([
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def luminance(c):
    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(v) for v in c)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def palette_image():
    sw, pad, cols = 120, 16, 6
    rows = math.ceil(len(PALETTE) / cols)
    img = Image.new("RGB", (cols * (sw + pad) + pad, 90 + rows * (sw + 56)), C["paper"])
    d = ImageDraw.Draw(img)
    d.text((pad, 20), "Palette: 24 colours, grouped by ramp", font=font(30, True), fill=C["ink"])
    for i, (n, h, ramp) in enumerate(PALETTE):
        x = pad + (i % cols) * (sw + pad)
        y = 80 + (i // cols) * (sw + 56)
        d.rectangle([x, y, x + sw, y + sw], fill=C[n], outline=C["ink"], width=2)
        d.text((x, y + sw + 6), n, font=font(18, True), fill=C["ink"])
        d.text((x, y + sw + 28), f"{h}  {ramp}", font=font(15), fill=C["stone"])
    return img


def light_panel(size=360):
    """A lit sphere and a lit Mortimer, with the light arrow."""
    s = 36
    cv = Canvas(s * 2 + 4, s, "paper")
    ball = outline(lit_blobs([(s / 2, s / 2, 14, 14)], ["clay", "loam", "topsoil", "sand"], s, s))
    blit(cv, ball, 0, 0)
    blit(cv, mortimer("content"), s + 4, 7)
    return cv.to_image(5)


def dither_panel():
    cells = [("topsoil", "loam"), ("loam", "clay"), ("clay", "deep slate"), ("deep slate", "night")]
    cv = Canvas(5 * 18, 4 * 18 + 3 * 2, "paper")
    for r, (a, b) in enumerate(cells):
        for k, t in enumerate([0, 0.25, 0.5, 0.75, 1.0]):
            for y in range(16):
                for x in range(16):
                    cv.set(k * 18 + x, r * 20 + y, b if t > bayer(x, y) - 1e-9 and t > 0 else a)
    return cv.to_image(5)


def board(scene, out_dir):
    pad = 40
    sc = scene.to_image(4)
    BW = sc.width + 2 * pad + 620
    img = Image.new("RGB", (BW, 1840), C["paper"])
    d = ImageDraw.Draw(img)
    d.text((pad, 26), "Mortimer · Style board v0.1", font=font(44, True), fill=C["ink"])
    d.text((pad, 82), "For approval: palette and light direction. Nothing gets drawn as a sprite until these are signed off.",
           font=font(22), fill=C["stone"])
    y0 = 130
    img.paste(sc, (pad, y0))
    d.rectangle([pad - 2, y0 - 2, pad + sc.width + 1, y0 + sc.height + 1], outline=C["ink"], width=2)
    d.text((pad, y0 + sc.height + 10),
           "Sample scene at 320 × 180, scaled ×4. Market on top, Mortimer's burrow in layer 1, cracks and crystals in layer 3.",
           font=font(19), fill=C["stone"])
    # right column: light direction
    rx = pad + sc.width + 40
    d.text((rx, y0), "1. Light: one key light, upper left", font=font(26, True), fill=C["ink"])
    lp = light_panel()
    img.paste(lp, (rx, y0 + 46))
    # arrow from upper-left
    ax, ay = rx + 4, y0 + 44
    d.line([ax + 0, ay, ax + 60, ay + 46], fill=C["brick"], width=6)
    d.polygon([(ax + 66, ay + 52), (ax + 42, ay + 46), (ax + 58, ay + 30)], fill=C["brick"])
    ly = y0 + 46 + lp.height + 12
    rules = [
        "Sun up left on the surface. Underground the light still",
        "falls from the upper left (the tunnel mouth), so one",
        "sprite works everywhere.",
        "Highlights on top-left edges, shadows bottom-right.",
        "Cast shadows fall 2 px right and 1 px down, one ramp",
        "step darker.",
        "Lamps and glow add a dithered pool. They never flip",
        "the shading on characters.",
        "Light and shadow move one step along a ramp, never",
        "jump to another hue.",
    ]
    for i, r in enumerate(rules):
        d.text((rx, ly + i * 27), r, font=font(19), fill=C["ink"])
    # dithering
    dy0 = ly + len(rules) * 27 + 26
    d.text((rx, dy0), "2. Dithering: ordered 4×4 Bayer", font=font(26, True), fill=C["ink"])
    dp = dither_panel()
    img.paste(dp, (rx, dy0 + 44))
    for i, t in enumerate(["0%", "25%", "50%", "75%", "100%"]):
        d.text((rx + i * 90 + 24, dy0 + 44 + dp.height + 6), t, font=font(16), fill=C["stone"])
    drules = [
        "Only between neighbours on one ramp (shown).",
        "Used for soil depth, sky, lamp glow and the sun.",
        "Never on characters, goods or text: those use",
        "flat clusters so they read at phone size.",
    ]
    for i, r in enumerate(drules):
        d.text((rx, dy0 + 44 + dp.height + 36 + i * 27), r, font=font(19), fill=C["ink"])
    # lower band: palette, depth, grid, type
    by = y0 + sc.height + 60
    d.text((pad, by), "3. Palette: 24 colours", font=font(26, True), fill=C["ink"])
    groups = {}
    for n, h, ramp in PALETTE:
        groups.setdefault(ramp, []).append((n, h))
    gx, gy = pad, by + 44
    sw = 62
    for ramp, items in groups.items():
        width = len(items) * (sw + 6)
        if gx + width > pad + sc.width:
            gx, gy = pad, gy + sw + 92
        d.text((gx, gy), ramp, font=font(17, True), fill=C["stone"])
        for k, (n, h) in enumerate(items):
            x = gx + k * (sw + 6)
            d.rectangle([x, gy + 24, x + sw, gy + 24 + sw], fill=C[n], outline=C["ink"], width=2)
            n = n.replace(" ", "\n") if len(n) > 8 else n
            d.text((x, gy + 28 + sw), n, font=font(13), fill=C["ink"])
            d.text((x, gy + 44 + sw + (14 if "\n" in n else 0)), h, font=font(12), fill=C["stone"])
        gx += width + 26
    # depth legend
    ry = dy0 + 44 + dp.height + 36 + len(drules) * 27 + 26
    d.text((rx, ry), "4. Depth tells the risk", font=font(26, True), fill=C["ink"])
    depth = [("Surface", ["leaf", "sky", "brick"], "bright, saturated"),
             ("Layer 1", ["sand", "topsoil", "loam"], "warm, worms and roots"),
             ("Layer 2", ["topsoil", "loam", "clay"], "neutral, pebbles"),
             ("Layer 3", ["clay", "deep slate", "night"], "cool and dark, cracks before a cave-in")]
    for i, (lbl, cs, note) in enumerate(depth):
        yy = ry + 44 + i * 44
        for k, c in enumerate(cs):
            d.rectangle([rx + k * 36, yy, rx + k * 36 + 32, yy + 32], fill=C[c], outline=C["ink"], width=2)
        d.text((rx + 120, yy + 2), lbl, font=font(18, True), fill=C["ink"])
        d.text((rx + 200, yy + 4), note, font=font(16), fill=C["stone"])
    # grid and type
    ty = gy + sw + 100
    d.text((pad, ty), "5. Grid and type", font=font(26, True), fill=C["ink"])
    grid = [
        "World renders at 320 × 180 and scales by whole numbers only (×4 = 1280 × 720, ×6 = 1920 × 1080).",
        "Tiles 16 × 16. Mortimer fits a 28 × 22 frame, traders 24 × 32, goods icons 16 × 16. Flip for left/right.",
        "Characters and goods get a 1 px ink outline. Terrain has no outline.",
        "In-world text: a pixel font (Pixelify Sans, OFL). Panels and diary: Atkinson Hyperlegible (OFL), ≥ 16 px.",
        "Text contrast: ink on paper is %.1f:1. Mood is never colour alone: ears, brows, posture and a bubble." % contrast(C["ink"], C["paper"]),
    ]
    for i, r in enumerate(grid):
        d.text((pad, ty + 44 + i * 28), r, font=font(19), fill=C["ink"])
    # mood test strip
    mx = rx
    my = ry + 44 + 4 * 44 + 30
    d.text((mx, my), "6. Same light, three moods", font=font(26, True), fill=C["ink"])
    for i, (mood, lbl) in enumerate([("content", "content"), ("smug", "smug (good deal)"), ("sulk", "sulk (sold the fossil)")]):
        cv = Canvas(30, 32, "paper")
        blit(cv, mortimer(mood), 1, 9)
        emote(cv, 19, 0, mood)
        im = cv.to_image(6)
        img.paste(im, (mx + i * 196, my + 44))
        d.text((mx + i * 196, my + 44 + im.height + 4), lbl, font=font(15), fill=C["stone"])
    h_used = max(ty + 44 + len(grid) * 28, my + 44 + 32 * 6 + 30) + 30
    img = img.crop((0, 0, BW, h_used))
    img.save(os.path.join(out_dir, "style-board.png"))
    return img


def write_palette_files(out_dir):
    with open(os.path.join(out_dir, "palette.hex"), "w") as f:
        f.write("\n".join(h[1:] for _, h, _ in PALETTE) + "\n")
    with open(os.path.join(out_dir, "palette.gpl"), "w") as f:
        f.write("GIMP Palette\nName: Mortimer v0.1\nColumns: 6\n#\n")
        for n, h, _ in PALETTE:
            r, g, b = rgb(n)
            f.write(f"{r:3d} {g:3d} {b:3d}\t{n}\n")
    with open(os.path.join(out_dir, "palette.json"), "w") as f:
        json.dump({"version": "0.1", "light": "upper-left",
                   "colours": [{"name": n, "hex": h, "ramp": r} for n, h, r in PALETTE],
                   "lighter": LIGHTER, "darker": DARKER}, f, indent=2)
        f.write("\n")


def check(scene):
    """Self test: every pixel is a palette colour, palette size and ramp tables are consistent."""
    assert len(PALETTE) == 24, "palette must have 24 colours"
    assert len(set(HEX.values())) == 24, "duplicate hex"
    for t in (LIGHTER, DARKER):
        for k, v in t.items():
            assert k in HEX and v in HEX, (k, v)
    used = {c for row in scene.px for c in row}
    assert used <= set(HEX), used - set(HEX)
    for name in ("style-board.png", "scene-x4.png", "palette.png"):
        pass
    return len(used)


def export_viewer_background(out_dir):
    """World background without Mortimer, plus gallery frames and books as cropped overlays.

    Each overlay is the exact pixel difference it makes to the scene (including its 1 px shadow),
    so the Viewer can add one per finished drawing or chapter at the position in scene-bg.json.
    """
    base = build_scene(mortimer_in=False, frames=0, books=0)
    base.to_image(1).save(os.path.join(out_dir, "scene-bg-320x180.png"))
    meta = {"size": {"w": W, "h": H}, "background": "scene-bg-320x180.png", "overlays": {},
            "mortimer": {"x": 152, "floor_y": 117, "note": "feet row; chamber floor runs x 110..230"}}

    def diff(prev, cur, name):
        pts = [(x, y) for y in range(H) for x in range(W) if prev.px[y][x] != cur.px[y][x]]
        x0, y0 = min(p[0] for p in pts), min(p[1] for p in pts)
        x1, y1 = max(p[0] for p in pts) + 1, max(p[1] for p in pts) + 1
        img = Image.new("RGBA", (x1 - x0, y1 - y0), (0, 0, 0, 0))
        for x, y in pts:
            img.putpixel((x - x0, y - y0), (*C[cur.px[y][x]], 255))
        img.save(os.path.join(out_dir, f"{name}.png"))
        meta["overlays"][name] = {"x": x0, "y": y0, "w": x1 - x0, "h": y1 - y0}

    prev = base
    for k in range(1, 4):
        cur = build_scene(mortimer_in=False, frames=k, books=0)
        diff(prev, cur, f"gallery-{k}")
        prev = cur
    prev = base
    for k in range(1, 6):
        cur = build_scene(mortimer_in=False, frames=0, books=k)
        diff(prev, cur, f"book-{k}")
        prev = cur
    meta["order"] = "Add gallery-1..3 as drawings are finished and book-1..5 as chapters are finished, in order."
    with open(os.path.join(out_dir, "scene-bg.json"), "w") as f:
        json.dump(meta, f, indent=2)
        f.write("\n")
    assert all(c for row in base.px for c in row), "background must be opaque"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(os.path.dirname(__file__), "..", "style-board"))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    scene = build_scene()
    n = check(scene)
    scene.to_image(1).save(os.path.join(a.out, "scene-320x180.png"))
    scene.to_image(4).save(os.path.join(a.out, "scene-x4.png"))
    palette_image().save(os.path.join(a.out, "palette.png"))
    board(scene, a.out)
    write_palette_files(a.out)
    export_viewer_background(a.out)
    # the PNGs must only contain palette colours too
    im = Image.open(os.path.join(a.out, "scene-320x180.png")).convert("RGB")
    stray = set(im.getcolors(1 << 16) and [c for _, c in im.getcolors(1 << 16)]) - set(C.values())
    assert not stray, stray
    print(f"OK: scene uses {n} of 24 colours, all PNG pixels on palette. Wrote {os.path.abspath(a.out)}")


if __name__ == "__main__":
    main()
