"""The upper two layers, painted to match the deep one: his home, the pantry tunnel, the rival's burrow, the
Old Root, the Mole Street line (never opened) and the mushroom cellar.

Usage:  python design/tools/make_upper.py [--preview out.png]
Everything is palette only (the back walls in the quiet colours of quiet.py), in level pixels (960 wide; the street is y 66, the deep layer starts at y 340).
Writes into design/upper:
  walls.png    what the back walls look like where the level is open; the viewer cuts it to the tunnels
  trim.png     what lies on or in the soil: floorboards, rails, buried odds and ends (cut to the soil)
  glow.png     2 halves of the mushrooms' light, for the viewer to breathe in and out
  eyes.png     whoever lives in the train: eyes open, eyes shut
  curios.png   the four things on his curio shelf, at shelf size
  upper.json   where it all goes
"""
import argparse
import json
import math
import os
import random

from PIL import Image

from make_deep import MAP, TOP, W, glow, h2, rgba, rock, sheet
from make_style_board import DARKER, GLYPHS, LIGHTER, Canvas, bayer, text, text_w
from quiet import for_viewer, soft

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "design", "upper")
Y1 = 340                                      # the deep layer's own walls start here
BOX = (0, TOP, W, Y1)
EARTH = ["ink", "night", "fur dark", "clay", "loam", "topsoil", "sand"]
GREEN = ["ink", "night", "moss", "leaf", "lime"]
PINK = ["ink", "night", "fur dark", "fur", "fur light", "nose pink"]
TILE = ["ink", "night", "deep slate", "stone", "fog", "paper"]
PAPER_G = ["paper 0", "paper 1", "paper 2", "paper 3"]    # his wallpaper: it hangs behind everything
BACK = [soft(c) for c in EARTH]               # packed soil and wainscot, quieter than the things in front
PAPER_B = ["ink", "fur dark", "berry", "brick"]   # the rival's
BROADCAST = 258
HOME, HALL, RIVAL, CELLAR, ROOTS = 170, 338, 186, 322, 322   # floors

GLYPHS.setdefault("X", "101101010101101")
GLYPHS.setdefault("J", "001001001101010")
GLYPHS.setdefault("'", "010010000000000")
GLYPHS.setdefault("<", "001010100010001")


# ---------------------------------------------------------------- the space
def solid(c, r):
    return not (0 <= c < 120 and 0 <= r < 60) or MAP[r][c] == "#"


def is_open(x, y):
    return y >= TOP and not solid(x // 8, (y - TOP) // 8)


def dug(x, y):
    """Where his own digging may reach past the map, on layers 1 and 2."""
    return x < 90 and (146 <= y < 170 or 298 <= y < 322)


def distances():
    """How far each open pixel is from the soil (chamfer, capped)."""
    h = Y1 + 12
    d = [[24.0 if is_open(x, y) or dug(x, y) else 0.0 for x in range(W)] for y in range(h)]
    for y in range(1, h):
        for x in range(1, W - 1):
            if d[y][x]:
                d[y][x] = min(d[y][x], d[y][x - 1] + 1, d[y - 1][x] + 1, d[y - 1][x - 1] + 1.4, d[y - 1][x + 1] + 1.4)
    for y in range(h - 2, -1, -1):
        for x in range(W - 2, 0, -1):
            if d[y][x]:
                d[y][x] = min(d[y][x], d[y][x + 1] + 1, d[y + 1][x] + 1, d[y + 1][x + 1] + 1.4, d[y + 1][x - 1] + 1.4)
    return d


def roof(x, y):
    """y of the ceiling over an open point."""
    r = (y - TOP) // 8
    while r > 0 and not solid(x // 8, r - 1):
        r -= 1
    return TOP + r * 8


def pick(ramp, v, x, y):
    v = max(0, min(len(ramp) - 1, v))
    i = int(v)
    return ramp[min(len(ramp) - 1, i + (1 if v - i > bayer(x, y) else 0))]


# ---------------------------------------------------------------- the lights: x, y, reach, strength
LANTERNS = [(156, 144), (241, 148), (322, 154), (638, 148), (768, 150), (862, 144),        # layer 1
            (150, 294), (300, 296), (403, 284), (494, 286), (716, 270)]                    # layer 2
SHADES = [(410, 118), (484, 104), (534, 110)]                                              # the lampshades at home
GLOBES = [(552, 250), (644, 250)]                                                          # the station's two working lamps
AMBER = ([(x, y + 3, 62, 2.1) for x, y in LANTERNS] + [(x, y + 8, 84, 2.0) for x, y in SHADES]
         + [(x, y + 3, 92, 2.3) for x, y in GLOBES] + [(545, 158, 34, 1.0), (888, 178, 26, .9), (236, 316, 22, 1.2), (640, 322, 46, 1.2),
            (66, 160, 44, 1.0), (16, 160, 44, .9), (46, 312, 46, .9),
            (403, 162, 36, .8), (437, 162, 40, 1.0), (146, 230, 34, 1.3), (584, 316, 66, 1.0), (750, 318, 44, 1.1), (230, 112, 36, 1.0), (887, 246, 34, 1.0), (756, 238, 34, 1.0)])
GREENS = [(118, 314, 48, 1.9), (196, 316, 44, 1.7), (252, 316, 34, 1.2), (180, 256, 46, 1.1), (100, 292, 40, 1.0), (204, 288, 36, .9),
          (817, 226, 62, 1.5)]                                                                      # the screen in the broadcasting cave
PINKS = [(808, 300, 56, 2.1), (846, 304, 50, 1.9), (884, 298, 46, 1.6), (836, 276, 40, .8)]


def lum(x, y):
    return max(glow(x, y, AMBER), glow(x, y, GREENS), glow(x, y, PINKS))


# ---------------------------------------------------------------- the bare walls
def noise(x, y, s, k=0):
    gx, gy = x / s, y / s
    i, j = math.floor(gx), math.floor(gy)
    u, v = gx - i, gy - j
    u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
    a = h2(i, j, k) * (1 - u) + h2(i + 1, j, k) * u
    b = h2(i, j + 1, k) * (1 - u) + h2(i + 1, j + 1, k) * u
    return a * (1 - v) + b * v - 0.5


def earth(x, y):
    """Packed soil: soft lumps lit from the upper left, in wavering layers."""
    f = lambda a, b: noise(a, b, 13, 3) + 0.5 * noise(a, b, 6, 4)
    lump = (f(x + 1.6, y + 1.6) - f(x - 1.6, y - 1.6)) * -2.4
    band = math.sin((y + 4 * math.sin(x * 0.03) + 2 * math.sin(x * 0.11)) * 0.5)
    return lump + 0.16 * band


def bare(cv, dist):
    for y in range(TOP, Y1):
        for x in range(W):
            if not is_open(x, y) and not dug(x, y):
                continue
            d = dist[y][x]
            a, g, p = glow(x, y, AMBER), glow(x, y, GREENS), glow(x, y, PINKS)
            deep = max(0, min(1, (y - 190) / 60))
            base = 2.75 - 1.15 * deep
            shade = -1.25 * max(0, 1 - d / 9)
            lit = max(a, g, p)
            rel = earth(x, y) * (1 - deep) + rock(x, y, 13, 9) * deep * 1.05
            rel *= 0.4 + 0.5 * min(1.3, lit)
            if g > a * 0.8 and g > p:
                cv.set(x, y, pick(GREEN, 0.95 + g * 1.0 + rel + shade, x, y))
            elif p > a * 0.8:
                cv.set(x, y, pick(PINK, 0.95 + p * 1.25 + rel + shade, x, y))
            else:
                cv.set(x, y, pick(BACK, min(5.4 - deep, base + a * (0.95 + 0.25 * deep) + rel + shade), x, y))


# ---------------------------------------------------------------- putting things in front of the walls
class Layer(Canvas):
    """Things drawn on their own sheet, then laid over the wall in the light that falls there."""

    def __init__(self):
        super().__init__(W, Y1 + 12, None)

    def lay(self, cv, lit=0.55, soft=True):
        # a thin cast shadow, down and to the right
        for y in range(TOP, Y1):
            for x in range(W):
                if self.px[y][x] and soft:
                    for k in (1, 2):
                        if not self.get(x + k, y + k) and bayer(x + k, y + k) < 0.7:
                            c = cv.get(x + k, y + k)
                            if c:
                                cv.px[y + k][x + k] = DARKER[c] if (x + k, y + k) not in self.dark else c
                                self.dark.add((x + k, y + k))
        for y in range(TOP, self.h):
            for x in range(W):
                c = self.px[y][x]
                if not c or y >= cv.h:
                    continue
                v = lum(x, y)
                if v < lit and bayer(x, y) < (lit - v) / lit * 0.8:
                    c = DARKER[c]
                cv.px[y][x] = c

    dark = property(lambda s: s.__dict__.setdefault("_dark", set()))


def boxed(cv, x0, y0, x1, y1, c, light=None, dark=None):
    cv.rect(x0 - 1, y0 - 1, x1 + 1, y1 + 1, "ink")
    cv.rect(x0, y0, x1, y1, c)
    cv.rect(x0, y0, x1, y0 + 1, light or LIGHTER[c]); cv.rect(x0, y0, x0 + 1, y1, light or LIGHTER[c])
    cv.rect(x1 - 1, y0 + 1, x1, y1, dark or DARKER[c]); cv.rect(x0 + 1, y1 - 1, x1, y1, dark or DARKER[c])


def board(cv, x, y, lines, c="ink", wood="sand", nails=True):
    w = max(text_w(s) for s in lines) + 6
    h = 6 * len(lines) + 4
    boxed(cv, x, y, x + w, y + h, wood, light=LIGHTER[wood] if wood != "sand" else "lamp")
    for i, s in enumerate(lines):
        text(cv, x + 3 + (w - 6 - text_w(s)) // 2, y + 2 + 6 * i + (0 if len(lines) > 1 else 0), s, c)
    if nails:
        cv.set(x + 1, y + 1, "clay"); cv.set(x + w - 2, y + 1, "clay")
    return w, h


def lantern(cv, x, y, top=None):
    for yy in range(top if top is not None else roof(x, y), y - 1):
        cv.set(x, yy, "ink")
    cv.rect(x - 1, y - 3, x + 2, y - 2, "ink")
    cv.rect(x - 3, y - 2, x + 4, y + 7, "ink")
    cv.rect(x - 2, y - 1, x + 3, y, "topsoil")
    cv.rect(x - 2, y, x + 3, y + 5, "gold"); cv.rect(x - 2, y, x + 1, y + 4, "lamp"); cv.rect(x - 1, y + 1, x + 1, y + 3, "paper")
    cv.rect(x - 2, y + 5, x + 3, y + 6, "loam")


def post(cv, x, y0, y1, w=5):
    cv.rect(x - 1, y0, x + w + 1, y1, "ink")
    cv.rect(x, y0, x + w, y1, "loam"); cv.rect(x, y0, x + 1, y1, "topsoil"); cv.rect(x + w - 1, y0, x + w, y1, "clay")
    for y in range(y0 + 3, y1, 7):                         # grain and the odd knot
        cv.set(x + 2, y, "clay"); cv.set(x + 2, y + 1, "clay")
        if h2(x, y) < 0.3:
            cv.rect(x + 1, y + 3, x + 3, y + 5, "clay")


def beam_(cv, x0, x1, y, h=5):
    cv.rect(x0 - 1, y - 1, x1 + 1, y + h + 1, "ink")
    cv.rect(x0, y, x1, y + h, "loam"); cv.rect(x0, y, x1, y + 1, "topsoil"); cv.rect(x0, y + h - 1, x1, y + h, "clay")
    for x in range(x0 + 4, x1 - 2, 9):
        cv.rect(x, y + 2, x + 3, y + 3, "clay")


def prop(cv, x, floor, w=46):
    """A pit prop: post, post and lintel, wedged under the ceiling. x is the middle."""
    a, b = x - w // 2, x + w // 2
    y = max(roof(a + 3, floor - 6), roof(b - 3, floor - 6), roof(x, floor - 6)) + 3
    post(cv, a + 3, y + 3, floor); post(cv, b - 8, y + 3, floor)
    for k in range(7):                                     # braces
        for s, bx in ((1, a + 9 + k), (-1, b - 10 - k)):
            cv.set(bx, y + 12 - k, "loam"); cv.set(bx, y + 13 - k, "clay"); cv.set(bx, y + 14 - k, "ink")
    beam_(cv, a, b, y)


def jar(cv, x, y, inside, n=0):
    """A pantry jar standing on y."""
    cv.rect(x, y - 8, x + 7, y, "ink"); cv.rect(x + 1, y - 9, x + 6, y - 7, "gold"); cv.set(x + 1, y - 9, "lamp")
    cv.rect(x + 1, y - 7, x + 6, y - 1, "sky deep")
    if inside == "worm":
        for i, (dx, dy) in enumerate(((1, 2), (2, 1), (3, 2), (4, 1), (5, 2), (1, 4), (2, 5), (3, 4), (4, 5), (5, 4))):
            cv.set(x + dx, y - 7 + dy, "nose pink" if (i + n) % 5 else "berry")
    elif inside == "root":
        for dx, h in ((1, 4), (3, 5), (5, 3)):
            cv.rect(x + dx, y - 1 - h, x + dx + 1, y - 1, "sand"); cv.set(x + dx, y - 1 - h, "leaf")
    elif inside == "one":
        for dx, dy in ((2, 4), (3, 3), (4, 4)):
            cv.set(x + dx, y - 7 + dy, "nose pink")
    cv.rect(x + 1, y - 6, x + 2, y - 3, "ice")


def shelf(cv, x0, x1, y):
    cv.rect(x0 - 1, y - 1, x1 + 1, y + 4, "ink"); cv.rect(x0, y, x1, y + 1, "sand"); cv.rect(x0, y + 1, x1, y + 3, "topsoil")
    for x in (x0 + 4, x1 - 6):
        for k in range(4):
            cv.rect(x, y + 3 + k, x + 4 - k, y + 4 + k, "loam")
        cv.set(x, y + 6, "clay")


def sack(cv, x, floor, w=13, h=14, tag=None, full="root"):
    for y in range(h):
        t = y / (h - 1)
        half = w / 2 * (0.62 + 0.5 * math.sin(min(1, t * 1.15 + .12) * math.pi * 0.62))
        for i in range(math.floor(-half) - 1, math.ceil(half) + 2):
            e = abs(i) > half - 0.2
            v = 3.3 - (i / half) * 1.1 - 0.5 * math.sin(i * 1.1 + y * .3) * .6
            cv.set(x + i, floor - h + y, "ink" if e or y == h - 1 and abs(i) > half - 1 else ["clay", "loam", "topsoil", "sand", "lamp"][max(0, min(4, int(v + bayer(x + i, y) - .5)))])
    for i in range(-4, 5):
        cv.set(x + i, floor - h - 1, "ink")
    if full == "root":
        for i, hh in ((-3, 4), (0, 6), (2, 5)):
            cv.rect(x + i, floor - h - hh, x + i + 2, floor - h, "sand"); cv.rect(x + i + 1, floor - h - hh, x + i + 2, floor - h, "topsoil")
            cv.set(x + i, floor - h - hh - 1, "leaf"); cv.set(x + i + 2, floor - h - hh - 2, "leaf"); cv.set(x + i + 1, floor - h - hh - 1, "moss")
    elif full == "pebble":
        for i in range(-4, 4, 3):
            cv.rect(x + i, floor - h - 3, x + i + 3, floor - h, "stone"); cv.set(x + i, floor - h - 3, "fog")
    if tag:
        tw = text_w(tag)
        cv.rect(x - tw // 2 - 1, floor - 9, x + tw // 2 + 2, floor - 2, "paper"); text(cv, x - tw // 2, floor - 8, tag, "berry")


def barrel(cv, x, floor, c="loam"):
    for y in range(17):
        half = 6 + (1 if 4 <= y <= 12 else 0)
        cv.rect(x - half - 1, floor - 17 + y, x + half + 1, floor - 16 + y, "ink")
        cv.rect(x - half, floor - 17 + y, x + half, floor - 16 + y, c)
        for i in range(-half, half):
            if i < -half + 3:
                cv.set(x + i, floor - 17 + y, LIGHTER[c])
            elif i > half - 4 or (i + 20) % 4 == 0:
                cv.set(x + i, floor - 17 + y, DARKER[c])
    for y in (3, 13):
        cv.rect(x - 7, floor - 17 + y, x + 7, floor - 15 + y, "stone"); cv.rect(x - 7, floor - 17 + y, x - 3, floor - 16 + y, "fog")
    cv.rect(x - 6, floor - 18, x + 6, floor - 17, "ink")


def bunch(cv, x, y):
    """Something hung up to dry."""
    for k in range(3):
        cv.set(x, y + k, "sand")
    for dx, h in ((-2, 7), (0, 9), (2, 6)):
        cv.rect(x + dx, y + 5, x + dx + 2, y + 5 + h, "topsoil"); cv.rect(x + dx, y + 5, x + dx + 1, y + 4 + h, "sand")
        cv.set(x + dx, y + 5 + h, "topsoil")
    for dx in range(-3, 5):
        cv.set(x + dx, y + 3 + abs(dx) % 2, "leaf"); cv.set(x + dx, y + 4, "moss")


def dangling(cv, seed, x0, x1, ymax, share=0.2):
    """Fine roots through the ceiling."""
    r = random.Random(seed)
    for x in range(x0, x1, 3):
        if r.random() > share:
            continue
        for y in range(TOP + 8, ymax):
            if is_open(x, y) and not is_open(x, y - 1):
                n, xx = r.randint(6, 17), x
                for k in range(n):
                    xx += r.choice((0, 0, 0, 1, -1))
                    cv.set(xx, y + k, "topsoil" if k < 3 else "loam" if k < n - 2 else "clay")
                    if k == n // 2:
                        for j in range(3):
                            cv.set(xx + 1 + j, y + k + 1 + j, "loam")


def worm(cv, x, y, n=7, c="nose pink"):
    for k in range(n):
        cv.set(x + k, y + (0, -1, -1, 0, 1, 1)[k % 6], c)
    cv.set(x + n - 1, y + (0, -1, -1, 0, 1, 1)[(n - 1) % 6], "berry")


def web(cv, x, y, n, sx=1, sy=1):
    """A cobweb in a corner."""
    for k in range(n):
        cv.set(x + sx * k, y, "fog"); cv.set(x, y + sy * k, "fog"); cv.set(x + sx * int(k * .7), y + sy * int(k * .7), "stone")
    for r in range(4, n, 4):
        for k in range(r + 1):
            cv.set(x + sx * k, y + sy * (r - k) , "stone" if k % 2 else "fog")


# ---------------------------------------------------------------- his home
def _dome():
    """The vault's line: an arch, pushed down where the soil hangs lower, and smoothed."""
    raw = {}
    for x in range(350, 612):
        t = (x - 480) / 116
        y = 172 - 84 * math.sqrt(max(0, 1 - t * t)) if abs(t) < 1 else 172
        up = roof(x, 160) + 3
        raw[x] = max(y, up if up > 80 else 0)
    top = {x: max(raw[min(611, max(350, x + k))] for k in range(-9, 10)) for x in raw}
    return {x: sum(top[min(611, max(350, x + k))] for k in range(-9, 10)) / 19 for x in raw}


DOME = _dome()


def dome(x):
    return DOME.get(x, 999)


def home_walls(cv, dist):
    for y in range(90, HOME):
        for x in range(374, 588):
            if not is_open(x, y):
                continue
            torn = noise(x, y, 9, 8) * 5
            edge = y - dome(x)
            if edge < 4 + torn * 0.8 and y < 150:
                continue
            a = glow(x, y, AMBER)
            shade = -0.7 * max(0, 1 - dist[y][x] / 10)
            if y >= 151:                                    # wainscot
                v = 2.35 + a * 0.75 + shade
                k = (x - 374) % 9
                if y in (151, 152):
                    v = 4.6 + min(.6, a * .4)
                elif y == 153 or y == 154 and k:
                    v = 1.6
                elif k == 0:
                    v -= 1.3
                elif k == 1:
                    v += 0.55
                elif y >= HOME - 3:
                    v = 3.6 if y == HOME - 3 else 2.4
                cv.set(x, y, pick(BACK, v, x, y))
                continue
            stripe = ((x - 374) // 6) % 2
            v = 1.12 + a * 0.36 + (0.3 if stripe else -0.16) + shade
            mx, my = (x - 374) % 24, (y - 90 + ((x - 374) // 24 % 2) * 7) % 14
            if (mx, my) in ((8, 5), (9, 4), (10, 5), (9, 6), (9, 2), (7, 3), (11, 3)):      # a small paw print, repeated
                v += 0.85
            cv.set(x, y, pick(PAPER_G, min(v, 3), x, y))
    # where the paper has come away
    for cx, cy, rx, ry in ((388, 140, 7, 8), (570, 128, 9, 6), (454, 101, 7, 4)):
        for y in range(cy - ry - 2, cy + ry + 3):
            for x in range(cx - rx - 2, cx + rx + 3):
                q = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 + noise(x, y, 4, 9)
                if q < 1 and is_open(x, y):
                    a = glow(x, y, AMBER)
                    brick = (y - cy) % 4 == 0 or (x + ((y - cy) // 4 % 2) * 4) % 8 == 0
                    cv.set(x, y, "ink" if q > 0.86 and x + y < cx + cy else pick(BACK, 2.1 if brick else 3.3 + a * .5, x, y))


def lampshade(cv, x, y, top):
    for yy in range(top, y):
        cv.set(x, yy, "ink")
    for k in range(6):
        cv.rect(x - 2 - k, y + k, x + 3 + k, y + k + 1, "brick"); cv.rect(x - 2 - k, y + k, x - k, y + k + 1, "gold")
        cv.set(x + 2 + k, y + k, "berry"); cv.set(x - 3 - k, y + k, "ink"); cv.set(x + 3 + k, y + k, "ink")
    cv.rect(x - 2, y - 1, x + 3, y, "ink")
    for i in range(-7, 8):
        cv.set(x + i, y + 6, "gold" if i % 2 else "berry")
    cv.rect(x - 2, y + 6, x + 3, y + 8, "lamp"); cv.rect(x - 1, y + 7, x + 2, y + 9, "paper")


def home_things(cv):
    f = HOME
    # ribs of the vault: a timber arch that follows the dome
    for x in range(372, 590):
        y = dome(x)
        if y > f - 20:
            continue
        y = round(y)
        for k in range(-1, 5):
            if is_open(x, y + k):
                cv.set(x, y + k, "ink" if k in (-1, 4) else "topsoil" if k == 0 else "clay" if k == 3 or (x // 2) % 11 == 0 else "loam")
    # door frames at either end
    for x in (373, 583):
        post(cv, x, 134, f)
        cv.rect(x - 2, 131, x + 7, 135, "ink"); cv.rect(x - 1, 132, x + 6, 134, "topsoil")
    for x, y in SHADES:
        lampshade(cv, x, y, roof(x, y))
    # his window. It looks out on dirt
    x0, y0, x1, y1 = 553, 126, 575, 147
    cv.rect(x0 - 2, y0 - 2, x1 + 2, y1 + 2, "ink"); cv.rect(x0 - 1, y0 - 1, x1 + 1, y1 + 1, "sand"); cv.rect(x0, y0, x1, y1, "ink")
    for y in range(y0 + 1, y1 - 1):
        for x in range(x0 + 1, x1 - 1):
            cv.set(x, y, pick(EARTH, 3.6 + earth(x, y) * 1.4 - (y - y0) * .03, x, y))
    for x, y in ((556, 131), (569, 140), (559, 142)):
        cv.rect(x, y, x + 3, y + 2, "stone"); cv.set(x, y, "fog")
    worm(cv, 565, 133, 7)
    cv.rect(563, y0, 565, y1, "sand"); cv.rect(x0, 136, x1, 137, "sand"); cv.rect(564, y0, 565, y1, "topsoil")
    for y in range(y0 - 1, y1 + 1):                       # curtains
        n = 5 if y < y1 - 6 else 6
        for k in range(n):
            cv.set(x0 - 2 + k, y, ("brick", "berry", "brick", "berry", "fur dark", "ink")[k]); cv.set(x1 + 1 - k, y, ("berry", "brick", "berry", "berry", "fur dark", "ink")[k])
    cv.rect(x0 - 5, y0 - 4, x1 + 5, y0 - 2, "topsoil"); cv.rect(x0 - 5, y0 - 4, x1 + 5, y0 - 3, "gold"); cv.rect(x0 - 5, y0 - 2, x1 + 5, y0 - 1, "ink")
    cv.rect(x0 - 4, y1 + 1, x1 + 4, y1 + 3, "sand"); cv.rect(x0 - 4, y1 + 3, x1 + 4, y1 + 4, "ink")
    cv.rect(566, y1 - 4, 571, y1 + 1, "brick"); cv.rect(566, y1 - 4, 571, y1 - 3, "gold")     # a pot, a brave plant
    for x, y in ((568, y1 - 5), (568, y1 - 6), (567, y1 - 7), (569, y1 - 7), (570, y1 - 8), (566, y1 - 8)):
        cv.set(x, y, "leaf")
    # the bookshelf: his chapters stand on top of it (x 392..415, top y 156)
    cv.rect(391, 155, 416, f, "ink"); cv.rect(392, 156, 415, f, "clay"); cv.rect(394, 159, 413, 168, "night")
    cv.rect(392, 156, 415, 157, "sand"); cv.rect(392, 157, 415, 159, "topsoil"); cv.rect(392, 157, 393, f, "topsoil"); cv.rect(394, 168, 413, 169, "loam")
    for x, h, c in ((395, 7, "berry"), (397, 6, "sky deep"), (399, 8, "moss"), (401, 7, "gold")):
        cv.rect(x, 168 - h, x + 2, 168, c); cv.set(x, 168 - h, LIGHTER[c])
    for x, y in ((404, 166), (407, 166), (405, 164)):          # rolled drawings
        cv.rect(x, y, x + 3, y + 2, "paper"); cv.set(x + 2, y + 1, "fog")
    cv.rect(409, 163, 413, 168, "stone"); cv.set(409, 163, "fog"); cv.set(410, 162, "leaf"); cv.set(411, 161, "leaf")
    # the bed: a headboard, a patchwork quilt, a pillow
    b = 420
    cv.rect(b - 2, f - 15, b + 3, f, "ink"); cv.rect(b - 1, f - 14, b + 2, f, "topsoil"); cv.rect(b - 1, f - 14, b, f, "sand"); cv.rect(b - 2, f - 16, b + 3, f - 14, "gold")
    cv.rect(b + 28, f - 10, b + 33, f, "ink"); cv.rect(b + 29, f - 9, b + 32, f, "loam"); cv.rect(b + 28, f - 11, b + 33, f - 9, "gold")
    cv.rect(b + 2, f - 5, b + 29, f - 2, "loam"); cv.rect(b + 2, f - 2, b + 29, f - 1, "ink")
    cv.rect(b + 2, f - 10, b + 11, f - 5, "paper"); cv.rect(b + 2, f - 11, b + 10, f - 10, "ink"); cv.rect(b + 3, f - 6, b + 11, f - 5, "fog")
    quilt = ["sky", "berry", "sky deep", "gold", "sky", "moss"]
    for x in range(b + 9, b + 29):
        top = f - 10 + (1 if x in (b + 9, b + 28) else 0) - (1 if b + 13 < x < b + 24 else 0)
        cv.set(x, top - 1, "ink")
        for y in range(top, f - 2 - (x % 7 == 3)):
            i, j = (x - b - 9) // 5, (y - f + 11) // 4
            c = quilt[(i + j * 2) % 6]
            cv.set(x, y, LIGHTER[c] if y == top else DARKER[c] if (x - b - 9) % 5 == 4 else c)
    # the desk: drawers, a candle, ink and too much paper
    d = 520
    cv.rect(d - 1, f - 10, d + 31, f - 5, "ink"); cv.rect(d, f - 9, d + 30, f - 8, "sand"); cv.rect(d, f - 8, d + 30, f - 6, "topsoil")
    cv.rect(d + 17, f - 6, d + 30, f, "ink"); cv.rect(d + 18, f - 6, d + 29, f - 1, "loam"); cv.rect(d + 18, f - 4, d + 29, f - 3, "clay")
    cv.set(d + 23, f - 5, "gold"); cv.set(d + 23, f - 2, "gold")
    cv.rect(d + 1, f - 5, d + 5, f, "ink"); cv.rect(d + 2, f - 6, d + 4, f, "loam")
    cv.rect(d + 6, f - 11, d + 19, f - 9, "paper"); cv.set(d + 12, f - 11, "fog"); cv.set(d + 12, f - 10, "fog")
    cv.rect(d + 6, f - 9, d + 19, f - 8, "berry")
    cv.set(d + 20, f - 15, "paper"); cv.set(d + 19, f - 14, "paper"); cv.set(d + 18, f - 13, "ink"); cv.rect(d + 17, f - 12, d + 20, f - 9, "sky deep")
    cv.rect(d + 24, f - 14, d + 27, f - 9, "paper"); cv.set(d + 26, f - 12, "fog"); cv.set(d + 25, f - 15, "ink")
    for x, y, c in ((25, 18, "gold"), (25, 17, "lamp"), (25, 16, "paper"), (24, 17, "gold"), (26, 17, "gold"), (25, 19, "gold")):
        cv.set(d + x, f - y, c)
    for k in range(4):                                     # paper that missed the basket
        cv.rect(d + 7 + k * 3 % 8, f - 2 - k % 2, d + 9 + k * 3 % 8, f - k % 2, "paper")
    # days he has paid the rent, scratched above the wainscot
    for g in range(3):
        for k in range(4):
            cv.rect(500 + g * 9 + k * 2, 142, 501 + g * 9 + k * 2, 147, "paper")
        if g < 2:
            for k in range(8):
                cv.set(499 + g * 9 + k, 146 - k // 2, "paper")


# ---------------------------------------------------------------- the top tunnels
def pantry(cv):
    f = HOME
    dangling(cv, 4, 88, 376, 150)
    for x, w in ((184, 46), (272, 50), (350, 34)):
        prop(cv, x, f, w)
    # his dig face
    board(cv, 110, 138, ["DAYS SINCE", "CAVE-IN  0"])
    for k in range(18):                                    # a pickaxe against the wall
        cv.set(170 + k // 3, f - 1 - k, "topsoil"); cv.set(171 + k // 3, f - 1 - k, "clay")
    for k in range(-6, 7):
        yy = f - 19 + abs(k) // 3
        cv.rect(176 + k, yy, 177 + k, yy + 2, "fog" if k < 0 else "stone"); cv.set(176 + k, yy - 1, "ink"); cv.set(176 + k, yy + 2, "ink")
    # a barrow of soil
    for x in range(134, 156):
        h = round(3.5 * math.sin((x - 134) / 21 * math.pi))
        cv.rect(x, f - 13 - h, x + 1, f - 11, "loam"); cv.set(x, f - 13 - h, "topsoil")
    for k in range(8):
        cv.rect(133 + k // 2, f - 12 + k, 157 - k, f - 11 + k, "berry"); cv.set(133 + k // 2, f - 12 + k, "brick")
    cv.rect(132, f - 13, 158, f - 12, "ink"); cv.rect(155, f - 11, 164, f - 10, "topsoil"); cv.rect(153, f - 5, 155, f, "clay")
    for y in range(-3, 4):
        for x in range(-3, 4):
            if x * x + y * y < 12:
                cv.set(139 + x, f - 4 + y, "ink" if x * x + y * y > 5 else "fog")
    # the pantry
    shelf(cv, 210, 233, 157)
    for k, w in enumerate(("worm", "root", "one")):
        jar(cv, 211 + k * 7, 157, w, k)
    sack(cv, 306, f, tag="MINE")
    sack(cv, 339, f, 11, 11, full="pebble")
    for x in (216, 226, 264, 280):
        bunch(cv, x, roof(x, 160))
    for x, y in LANTERNS[:3]:
        lantern(cv, x, y)


def drain(cv):
    """The town drain: from the bakery and the sock shop, straight past the old tree, up into the well."""
    top, low = 100, 109                                     # the main pipe
    IRON = ["deep slate", "stone", "fog", "paper"]
    lit = (1.0, 2.0, 2.55, 2.0, 1.45, 1.1, 0.8, 0.45, 0.1)  # round, with the light from above

    def across(x0, x1):
        for x in range(x0, x1):
            cv.set(x, top - 1, "ink"); cv.set(x, low, "ink")
            for k in range(low - top):
                cv.set(x, top + k, pick(IRON, lit[k] + noise(x, k, 9, 90) * .5, x, top + k))

    def down(x, y0, y1, w=7):
        for y in range(y0, y1):
            cv.set(x - 1, y, "ink"); cv.set(x + w, y, "ink")
            for k in range(w):
                cv.set(x + k, y, pick(IRON, (1.2, 2.3, 2.0, 1.4, 1.0, .6, .1)[k] + noise(k, y, 9, 91) * .4, x + k, y))

    def collar(x):
        cv.rect(x - 1, top - 3, x + 5, low + 3, "ink")
        for y in range(top - 2, low + 2):
            v = 2.6 - (y - top + 2) / (low - top + 4) * 2.5
            for k in range(4):
                cv.set(x + k, y, pick(IRON, v + (.5 if k == 0 else -.6 if k == 3 else 0), x + k, y))
        for y in (top, low - 2):
            cv.set(x + 1, y, "paper"); cv.set(x + 2, y + 1, "ink")

    def cuff(x, y, w=7):
        cv.rect(x - 3, y - 1, x + w + 3, y + 4, "ink"); cv.rect(x - 2, y, x + w + 2, y + 3, "stone")
        cv.rect(x - 2, y, x + w + 2, y + 1, "fog"); cv.rect(x + w - 1, y + 1, x + w + 2, y + 3, "deep slate"); cv.set(x, y + 1, "ink"); cv.set(x + w - 1, y + 1, "ink")

    for x in (24, 74, 183):                                 # the bakery's, the sock shop's, and the one nobody mentions
        down(x, TOP + 3, top)
    across(21, 193)
    for x in (24, 74, 183):
        cuff(x, 78); cuff(x, top - 5)
    for a, sx in ((20, 1), (193, -1)):                      # the ends are capped and round
        cv.rect(min(a, a + 2 * sx), top - 1, max(a, a + 2 * sx), low + 1, None)
        cv.rect(a, top + 1, a + 1, low - 1, "ink")
    for x in (42, 62, 116, 142, 166):
        collar(x)
    # rust runs down from the joints
    for x in (45, 67, 121, 147, 171, 33, 158):
        n = 3 + int(h2(x, 3) * 5)
        for k in range(n):
            cv.set(x + (k > 3), low - 6 + k, "loam" if k < n - 2 else "topsoil"); cv.set(x + 1, low - 6 + k // 2, "loam")
    # somebody mended it, with a sock
    cv.rect(125, top - 2, 138, low + 2, "ink")
    for k in range(11):
        cv.rect(126 + k, top - 1, 127 + k, low + 1, "paper" if k // 2 % 2 else "brick")
        cv.set(126 + k, low, "fog" if k // 2 % 2 else "berry")
    cv.rect(130, top - 6, 132, top - 1, "brick"); cv.rect(133, top - 5, 135, top - 1, "paper"); cv.set(129, top - 6, "ink"); cv.set(135, top - 6, "ink")
    # the valve nobody dares to turn, beside the shaft
    cv.rect(53, top - 5, 55, top, "stone"); cv.rect(52, top - 5, 53, top - 1, "ink"); cv.rect(55, top - 5, 56, top - 1, "ink")
    for a in range(-6, 7):
        for b in range(-6, 7):
            d = math.hypot(a, b)
            if d < 6.6 and (d > 3.2 or a == 0 or b == 0):
                cv.set(54 + a, top - 9 + b, "ink" if d > 5.6 or 3.2 < d < 3.8 else "brick" if a + b < 1 else "berry")
    cv.rect(53, top - 10, 55, top - 8, "gold")
    # in the shaft: a grating, moss, and the damp under it
    cv.rect(93, top + 1, 107, low - 1, "ink")
    for x in range(94, 107, 3):
        cv.rect(x, top + 1, x + 1, low - 1, "stone"); cv.set(x, top + 1, "fog")
    for x in range(90, 111):
        if noise(x, 5, 4, 93) > -.12:
            cv.set(x, low - 1, "moss"); cv.set(x, low, "leaf" if x % 3 else "moss")
            for k in range(int(h2(x, 7) * 5)):
                cv.set(x, low + 1 + k, "moss")


def stash(cv):
    """The worm stash: a cellar shelf of the good stuff."""
    f = 122
    shelf(cv, 212, 244, 107)
    for k in range(3):
        jar(cv, 214 + k * 10, 107, "worm", k)
    for x in range(203, 246):                              # a heap of them, all asleep
        h = 13 * (1 - abs((x - 224) / 22) ** 2.2)
        for y in range(round(f - h), f):
            k = math.sin(x * 0.9 + y * 1.3) + math.sin(x * 0.5 - y * 1.1)
            cv.set(x, y, "nose pink" if k > 0.1 else "berry" if k > -0.9 else "fur dark")
        cv.set(x, round(f - h) - 1, "ink")
    for k, (x, y) in enumerate(((212, 114), (224, 111), (233, 116), (218, 118), (228, 119))):
        worm(cv, x, y, 7, "paper" if k == 1 else "nose pink")
    board(cv, 249, 105, ["NOT", "WORMS"], nails=False)


def east(cv):
    f = HOME
    dangling(cv, 9, 592, 790, 150)
    prop(cv, 618, f, 44)
    prop(cv, 660, f, 36)
    barrel(cv, 612, f, "clay")
    sack(cv, 630, f, 12, 12, full="pebble")
    bunch(cv, 649, roof(649, 160))
    lantern(cv, *LANTERNS[3]); lantern(cv, *LANTERNS[4])
    w, h = board(cv, 645, 150, ["BIG", "HOLE"], "berry")
    cv.rect(653, 164, 655, f, "loam"); cv.rect(655, 164, 656, f, "ink")
    board(cv, 734, 150, ["KEEP", "OUT"], "berry")
    cv.rect(743, 167, 745, 171, "loam")


def rival_walls(cv, dist):
    for y in range(132, RIVAL):
        for x in range(822, 912):
            if not is_open(x, y) or y - roof(x, y) < 3 + noise(x, y, 7, 5) * 9:
                continue
            tear = noise(x, y, 11, 21) + 0.5 * noise(x, y, 5, 22)
            if tear > 0.2 - (0.12 if x < 830 or x > 902 else 0) - (.1 if y < 144 else 0):
                if tear < 0.24:
                    cv.set(x, y, "ink")
                continue
            a = glow(x, y, AMBER)
            v = 1.2 + a * 0.6 + (0.28 if ((x - 822) // 5) % 2 else -0.15) - 0.7 * max(0, 1 - dist[y][x] / 9)
            if y > 168:
                v -= (y - 168) * 0.05
            if ((x - 822) % 20, (y - 132 + (x - 822) // 20 % 2 * 6) % 12) in ((7, 4), (8, 5), (9, 4), (8, 3)):
                v += 0.7
            cv.set(x, y, pick(PAPER_B, min(2.7, v), x, y))


def rival(cv):
    f = RIVAL
    # Mortimer's portrait, used for darts
    x, y = 834, 134
    boxed(cv, x, y, x + 20, y + 17, "paper", "lamp", "fog")
    for yy in range(3, 16):
        for xx in range(2, 18):
            q = ((xx - 8) / 6.5) ** 2 + ((yy - 10) / (6.5 if yy < 10 else 9)) ** 2
            if q < 1:
                cv.set(x + xx, y + yy, "ink" if q > .82 else "fur light" if xx + yy < 15 else "fur")
    cv.rect(x + 13, y + 10, x + 17, y + 12, "nose pink"); cv.rect(x + 8, y + 6, x + 13, y + 11, "gold"); cv.rect(x + 9, y + 7, x + 12, y + 10, "ice"); cv.set(x + 11, y + 8, "ink")
    for a, b in ((5, 9), (11, 3), (15, 14)):
        cv.set(x + a, y + b, "ink"); cv.set(x + a - 1, y + b - 1, "stone"); cv.set(x + a - 2, y + b - 2, "brick"); cv.set(x + a - 3, y + b - 2, "brick"); cv.set(x + a - 2, y + b - 3, "brick")
    # the conspiracy board
    x0, y0 = 874, 146
    boxed(cv, x0, y0, x0 + 34, y0 + 22, "topsoil", "sand", "loam")
    notes = [(3, 3, "paper"), (13, 2, "paper"), (24, 4, "sand"), (4, 13, "sand"), (15, 11, "paper"), (25, 13, "paper")]
    for a, b, c in notes:
        cv.rect(x0 + a, y0 + b, x0 + a + 6, y0 + b + 6, c); cv.rect(x0 + a + 1, y0 + b + 2, x0 + a + 5, y0 + b + 3, "stone")
    worm(cv, x0 + 25, y0 + 16, 5)
    for i, j in ((0, 4), (1, 4), (2, 4), (3, 4), (5, 4), (0, 1)):
        (a, b, _), (c, d, _) = notes[i], notes[j]
        n = max(abs(a - c), abs(b - d))
        for k in range(n + 1):
            cv.set(x0 + 3 + round(a + (c - a) * k / n), y0 + 1 + round(b + (d - b) * k / n), "brick")
    cv.rect(x0 + 16, y0 + 12, x0 + 20, y0 + 15, "fur"); cv.set(x0 + 20, y0 + 14, "nose pink")
    # what is left: crates, a stub of candle, webs
    boxed(cv, 884, f - 11, 898, f - 1, "loam"); text(cv, 886, f - 8, "NO", "ink")
    cv.rect(888, f - 15, 891, f - 12, "paper"); cv.set(889, f - 16, "ink"); cv.set(889, f - 17, "gold"); cv.set(889, f - 18, "lamp"); cv.set(889, f - 19, "gold")
    boxed(cv, 899, f - 8, 909, f - 1, "clay")
    for k in range(9):
        cv.rect(822 + k * 2, f - 2 - (k * 7 % 5), 824 + k * 2, f - (k * 7 % 5), "loam" if k % 2 else "clay")
    web(cv, 911, 139, 15, -1, 1)
    lantern(cv, *LANTERNS[5])
    dangling(cv, 12, 776, 830, 150, .3)


# ---------------------------------------------------------------- layer 2, west: the Old Root
def root(cv, pts, w0, w1, moss=0.35):
    """A thick root along a line of points, round and lit from the upper left."""
    path = []
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        n = max(1, int(math.hypot(bx - ax, by - ay)))
        path += [(ax + (bx - ax) * k / n, ay + (by - ay) * k / n) for k in range(n)]
    n = len(path)
    sm = [(sum(p[0] for p in path[max(0, i - 7):i + 8]) / len(path[max(0, i - 7):i + 8]), sum(p[1] for p in path[max(0, i - 7):i + 8]) / len(path[max(0, i - 7):i + 8])) for i in range(n)]
    best = {}
    for i, (px, py) in enumerate(sm):
        t = i / n
        r = w0 + (w1 - w0) * t + 0.5 * math.sin(i * 0.33)
        for y in range(int(py - r) - 1, int(py + r) + 2):
            for x in range(int(px - r) - 1, int(px + r) + 2):
                q = math.hypot(x - px, y - py) / r
                if q <= 1.02 and q < best.get((x, y), (9,))[0]:
                    best[(x, y)] = (q, (x - px) / r, (y - py) / r, i)
    for (x, y), (q, dx, dy, i) in best.items():
        v = 2.7 - 1.35 * (dx + dy) * 0.8 - 0.7 * q
        v += 0.45 * math.sin((dx - dy) * 7 + i * 0.05)          # bark
        c = "ink" if (x + 1, y) not in best or (x, y + 1) not in best else ["fur dark", "clay", "loam", "topsoil", "sand"][max(0, min(4, int(v + bayer(x, y) - 0.5)))]
        if dy < -0.35 and noise(x, y, 6, 31) > 0.5 - moss - 0.12:
            c = "leaf" if bayer(x, y) < 0.45 - dx * .4 else "moss"
        cv.set(x, y, c)


def mush(cv, x, floor, h, r, cap=("moss", "leaf", "lime"), stem="fog", spots=True):
    """A mushroom that lights its own surroundings."""
    a, b, c = cap
    for y in range(floor - h, floor):
        k = 1 + (h > 14) + (y > floor - 3)
        lean = round(1.2 * math.sin((floor - y) / h * 2.2))
        cv.rect(x - k + lean - 1, y, x + k + lean + 1, y + 1, "ink")
        cv.rect(x - k + lean, y, x + k + lean, y + 1, stem); cv.set(x - k + lean, y, "paper"); cv.set(x + k - 1 + lean, y, DARKER[stem])
    lean = round(1.2 * math.sin(2.2))
    cx, cy = x + lean, floor - h
    ry = max(3, round(r * 0.75))
    for y in range(-ry - 1, 3):
        for i in range(-r - 1, r + 2):
            q = (i / (r + .4)) ** 2 + (y / (ry + .4)) ** 2 if y <= 0 else (i / (r + .4)) ** 2 + (y / 2.6) ** 2
            if q > 1.25:
                continue
            if q > 1:
                cv.set(cx + i, cy + y, cv.get(cx + i, cy + y) or "ink")
                continue
            v = 1.35 - i / r * .8 - y / -ry * -0.75
            cv.set(cx + i, cy + y, (b if i % 2 else a) if y > 0 else (a, b, c)[max(0, min(2, int(v + bayer(cx + i, cy + y) - .5)))])
    if spots and r > 4:
        for i, y in ((-r // 2, -ry // 2), (1, -ry + 1), (r // 2, -ry // 3)):
            cv.rect(cx + i, cy + y, cx + i + 2, cy + y + 1, "paper"); cv.set(cx + i, cy + y + 1, "paper")


GLOWERS = [(110, 322, 11, 6), (120, 322, 7, 4), (190, 322, 15, 8), (203, 322, 8, 5), (252, 330, 9, 5), (160, 322, 6, 3)]
PINKIES = [(800, 322, 24, 12), (851, 322, 27, 13), (886, 322, 19, 10), (788, 322, 9, 5)]


def old_root(cv):
    root(cv, [(108, 226), (112, 262), (128, 284), (170, 296), (214, 312), (262, 336)], 9, 3)
    root(cv, [(196, 226), (188, 250), (206, 272), (244, 284), (300, 280), (352, 300)], 8, 2)
    root(cv, [(86, 270), (80, 292), (90, 312), (84, 330)], 6, 3)
    root(cv, [(276, 236), (262, 256), (258, 282), (276, 304), (272, 340)], 6, 3)
    root(cv, [(140, 286), (134, 306), (144, 326)], 5, 3)
    dangling(cv, 7, 180, 290, 290, .4)
    # somebody lives in it
    x, f = 236, 322
    for y in range(-17, 1):
        for i in range(-9, 10):
            q = (i / 9) ** 2 + ((min(0, y + 8)) / 9) ** 2
            if q <= 1:
                cv.set(x + i, f + y - 1, "ink" if q > .8 or abs(i) > 7 else "loam" if abs(i) > 5 or q > .5 else "berry" if (i + 9) % 4 else "fur dark")
    cv.rect(x - 2, f - 13, x + 3, f - 9, "ink"); cv.rect(x - 1, f - 13, x + 2, f - 10, "lamp"); cv.set(x, f - 13, "gold")
    cv.set(x + 3, f - 6, "gold")
    cv.rect(x - 9, f - 1, x + 10, f + 1, "stone"); cv.rect(x - 9, f - 1, x + 2, f, "fog")
    board(cv, x - 1, f - 30, ["NO MOLES"])
    for m in GLOWERS[:-2] + GLOWERS[-1:]:
        mush(cv, *m)
    for x, f in ((104, 322), (150, 322), (176, 322), (212, 322)):       # ferns
        for a in range(-4, 5):
            for k in range(7 - abs(a) // 2):
                cv.set(x + round(a * k / 4), f - 1 - k + abs(a) * k // 9, "leaf" if (k + a) % 3 else "moss")
    lantern(cv, *LANTERNS[6])


def boot_nook(cv):
    f = 242
    cv.rect(133, 222, 144, 238, "ink"); cv.rect(134, 223, 143, 238, "loam"); cv.rect(134, 223, 136, 238, "topsoil"); cv.rect(133, 221, 145, 224, "clay")
    cv.rect(133, 233, 154, f, "ink"); cv.rect(134, 234, 153, 240, "loam"); cv.rect(134, 234, 151, 235, "topsoil"); cv.rect(147, 235, 153, 239, "clay")
    cv.rect(133, 240, 154, f, "fur dark")
    for y in (226, 229, 232):
        cv.rect(140, y, 143, y + 1, "sand")
    mush(cv, 138, 223, 4, 3)
    web(cv, 121, 214, 14)


# ---------------------------------------------------------------- layer 2, middle: the Mole Street line
def bricks(cv, x0, x1, y0, y1, dist, wear=0.2):
    for y in range(y0, y1):
        for x in range(x0, x1):
            if not is_open(x, y):
                continue
            gone = noise(x, y, 14, 41) + 0.4 * noise(x, y, 5, 42) + (0.25 if x - x0 < 10 or x1 - x < 10 else 0)
            if gone > wear:
                continue
            row = (y - y0) // 5
            k = (x + row % 2 * 5) % 10
            a = glow(x, y, AMBER)
            v = 2.2 + a * 0.85 - 0.9 * max(0, 1 - dist[y][x] / 9) + (h2(x // 10 + row * 7, row) - .5) * .5
            if (y - y0) % 5 == 0 or k == 0:
                v -= 1.1
            elif (y - y0) % 5 == 1 or k == 1:
                v += 0.4
            cv.set(x, y, pick(["ink", "fur dark", "clay", "loam", "topsoil"], min(3.9, v - .5), x, y))


def station_walls(cv, dist):
    f = HALL
    bricks(cv, 356, 512, 270, f, dist)
    bricks(cv, 668, 776, 262, f, dist, .12)
    for y in range(226, f):                                    # the tiled vault
        for x in range(528, 672):
            if not is_open(x, y) or (x > 664 and y < 300):
                continue
            gone = noise(x, y, 12, 51) + 0.4 * noise(x, y, 5, 52) + (0.3 if y - roof(x, y) < 7 else 0) + (.3 if x > 660 or x < 536 else 0)
            if gone > 0.4:
                if gone < 0.45:
                    cv.set(x, y, "ink")
                continue
            a = glow(x, y, AMBER)
            v = 2.05 + a * 0.95 - 0.9 * max(0, 1 - dist[y][x] / 9)
            if y % 6 == 0 or (x + (y // 6 % 2) * 5) % 10 == 0:
                v -= 0.85
            elif y % 6 == 1:
                v += 0.3
            elif h2((x + (y // 6 % 2) * 5) // 10, y // 6, 5) < .06:
                v -= 1.4
            ramp = TILE
            if 262 <= y < 266 or 238 <= y < 241:
                ramp, v = ["ink", "fur dark", "moss", "leaf"], 1.5 + a * .5
            cv.set(x, y, pick(ramp, min(4.5, v), x, y))


def poster(cv, x, y, kind):
    w, h = 18, 24
    boxed(cv, x, y, x + w, y + h, "paper", "paper", "fog")
    if kind == "pond":
        cv.dither_v(x + 1, x + w - 1, y + 1, y + 9, "sky", "ice"); cv.rect(x + 1, y + 9, x + w - 1, y + 16, "leaf"); cv.rect(x + 4, y + 11, x + 14, y + 14, "sky deep")
        cv.rect(x + 11, y + 3, x + 14, y + 6, "lamp"); text(cv, x + 2, y + 18, "POND", "berry")
    elif kind == "worm":
        cv.rect(x + 1, y + 1, x + w - 1, y + 16, "gold"); worm(cv, x + 4, y + 8, 10); worm(cv, x + 4, y + 9, 10); text(cv, x + 2, y + 18, "YUM!", "ink")
    else:
        cv.rect(x + 1, y + 1, x + w - 1, y + 16, "sky deep"); text(cv, x + 3, y + 3, "RUN", "lamp"); text(cv, x + 5, y + 9, "BY", "lamp"); text(cv, x + 2, y + 18, "MOLE", "berry")


def train(cv, x0, f):
    """One carriage, delivered. The rest of the line was not."""
    x1, y0 = x0 + 90, f - 47
    rail = f - 1
    # under the floor
    cv.rect(x0 + 3, f - 12, x1 - 2, f - 6, "ink"); cv.rect(x0 + 6, f - 10, x1 - 6, f - 8, "deep slate")
    for wx in (x0 + 12, x0 + 27, x1 - 28, x1 - 13):
        for y in range(-5, 6):
            for x in range(-5, 6):
                q = math.hypot(x, y)
                if q < 5.6:
                    cv.set(wx + x, rail - 5 + y, "ink" if q > 4.5 else "fog" if q > 3.3 and x + y < 0 else "stone" if q > 3.3 else "deep slate" if q > 1.3 else "gold")
    # the body: a rounded box, two thirds berry, a cream band of windows
    def edge(y):                                           # how far the ends round in
        k = y - y0
        return 6 if k < 1 else 4 if k < 2 else 2 if k < 4 else 1 if k < 7 else 0
    for y in range(y0, f - 10):
        e = edge(y)
        k = y - y0
        for x in range(x0 + e, x1 - e):
            if k < 4:
                c = "stone" if k else "fog"
                if k == 3:
                    c = "deep slate"
            elif k < 7:
                c = "sand" if k == 4 else "paper"
            elif k < 21:
                c = "paper" if x < x1 - 4 else "sand"
            elif k < 23:
                c = "gold"
            else:
                c = "brick" if k < 25 or x < x0 + e + 2 else "berry"
                if x > x1 - 5 or k > 34:
                    c = "fur dark" if bayer(x, y) < .55 else "berry"
            cv.set(x, y, c)
        cv.set(x0 + e - 1, y, "ink"); cv.set(x1 - e, y, "ink")
    cv.rect(x0 + 6, y0 - 1, x1 - 6, y0, "ink"); cv.rect(x0, f - 11, x1, f - 10, "ink")
    # windows: dust, a crack, and one that is lit
    for i, wx in enumerate((x0 + 5, x0 + 18, x0 + 47, x0 + 60)):
        cv.rect(wx, y0 + 8, wx + 11, y0 + 20, "ink")
        for y in range(y0 + 9, y0 + 19):
            for x in range(wx + 1, wx + 10):
                k = x - wx + (y - y0 - 9)
                cv.set(x, y, ("gold" if bayer(x, y) > .55 - (y - y0 - 9) * .05 else "lamp") if i == 1 else "sky deep" if k in (4, 5, 8) else "night")
    # someone's hat on the lit seat
    wx = x0 + 18
    cv.rect(wx + 3, y0 + 14, wx + 8, y0 + 17, "ink"); cv.rect(wx + 2, y0 + 17, wx + 9, y0 + 18, "ink"); cv.rect(wx + 1, y0 + 18, wx + 10, y0 + 19, "berry")
    # double doors
    dx = x0 + 32
    cv.rect(dx, y0 + 6, dx + 13, f - 11, "ink")
    for a in (dx + 1, dx + 7):
        cv.rect(a, y0 + 7, a + 5, f - 12, "berry"); cv.rect(a, y0 + 7, a + 1, f - 12, "brick"); cv.rect(a + 1, y0 + 9, a + 4, y0 + 20, "ink"); cv.rect(a + 1, y0 + 10, a + 3, y0 + 19, "sky deep")
    cv.set(dx + 5, y0 + 25, "gold"); cv.set(dx + 7, y0 + 25, "gold")
    # the cab: a slanted window, the lamp, the buffer
    cv.rect(x1 - 15, y0 + 8, x1 - 3, y0 + 20, "ink"); cv.rect(x1 - 14, y0 + 9, x1 - 4, y0 + 19, "night")
    for k in range(5):
        cv.set(x1 - 12 + k, y0 + 16 - k, "sky"); cv.set(x1 - 11 + k, y0 + 17 - k, "sky deep")
    cv.rect(x1 - 6, y0 + 26, x1 + 2, y0 + 33, "ink"); cv.rect(x1 - 5, y0 + 27, x1 + 1, y0 + 32, "gold"); cv.rect(x1 - 4, y0 + 27, x1 + 1, y0 + 31, "lamp"); cv.rect(x1 - 3, y0 + 28, x1, y0 + 30, "paper")
    cv.rect(x1, f - 15, x1 + 4, f - 9, "ink"); cv.rect(x1, f - 14, x1 + 3, f - 10, "fog"); cv.rect(x1 + 2, f - 14, x1 + 3, f - 10, "stone")
    text(cv, x0 + 3, y0 + 27, "MOLE ST", "gold"); text(cv, x0 + 49, y0 + 27, "NO 1", "gold")
    # the roof board, rust, moss
    cv.rect(x0 + 50, y0 - 9, x0 + 86, y0 - 1, "ink"); cv.rect(x0 + 51, y0 - 8, x0 + 85, y0 - 2, "night"); text(cv, x0 + 55, y0 - 7, "NOWHERE", "gold")
    r = random.Random(8)
    for _ in range(13):
        x, y = r.randint(x0 + 3, x1 - 14), r.randint(y0 + 30, f - 13)
        for k in range(r.randint(2, 5)):
            cv.set(x + k, y + k // 3, "topsoil" if k % 2 else "clay")
    for x in range(x0 + 3, x0 + 48):
        n = round(3 + 3 * noise(x, 3, 5, 61) + (3 if x < x0 + 14 else 0) + (x % 7 == 0) * 4)
        for k in range(max(0, n)):
            cv.set(x, y0 - 2 + k, "leaf" if k < 2 and bayer(x, k) < .7 else "moss")


def station(cv):
    f = HALL
    # the arch over the platform
    for x in (532, 663):
        cv.rect(x - 1, 262, x + 6, f, "ink"); cv.rect(x, 262, x + 5, f, "stone"); cv.rect(x, 262, x + 1, f, "fog"); cv.rect(x + 4, 262, x + 5, f, "deep slate")
        cv.rect(x - 2, 258, x + 7, 263, "ink"); cv.rect(x - 1, 259, x + 6, 262, "fog")
        cv.rect(x - 2, f - 5, x + 7, f, "ink"); cv.rect(x - 1, f - 4, x + 6, f, "stone")
    # the name, in tiles
    x0, y0 = 573, 243
    w = text_w("MOLE STREET") + 10
    cv.rect(x0 - 1, y0 - 1, x0 + w + 1, y0 + 12, "ink"); cv.rect(x0, y0, x0 + w, y0 + 11, "berry"); cv.rect(x0 + 1, y0 + 1, x0 + w - 1, y0 + 10, "paper"); cv.rect(x0 + 2, y0 + 2, x0 + w - 2, y0 + 9, "sky deep")
    text(cv, x0 + 5, y0 + 3, "MOLE STREET", "paper")
    # a clock that stopped, a lamp that did too
    for y in range(-7, 8):
        for x in range(-7, 8):
            q = math.hypot(x, y)
            if q < 7.6:
                cv.set(560 + x, 276 + y, "ink" if q > 6.6 else "gold" if q > 5.4 else "paper")
    for k in range(4):
        cv.set(560, 276 - k, "ink"); cv.set(560 + min(k, 3), 276 + k // 2, "brick")
    for x, y in GLOBES:
        for yy in range(roof(x, y), y - 3):
            cv.set(x, yy, "ink")
        for a in range(-5, 6):
            for b in range(-5, 6):
                q = math.hypot(a, b)
                if q < 5.4:
                    cv.set(x + a, y + b + 1, "ink" if q > 4.4 else "gold" if a + b > 3 else "paper" if a + b < 0 else "lamp")
        cv.rect(x - 3, y - 5, x + 4, y - 3, "ink"); cv.rect(x - 2, y - 5, x + 3, y - 4, "gold")
    train(cv, 538, f)
    # the end of the line
    board(cv, 640, f - 32, ["MIND", "THE", "GAP"], "paper", "berry")
    cv.rect(648, f - 9, 650, f, "stone"); cv.rect(650, f - 9, 651, f, "ink")


def platform(cv):
    """The bricked-in tunnel either side of the station."""
    f = HALL
    for x in (356, 436, 500):
        y = roof(x + 2, 330)
        cv.rect(x - 1, y, x + 6, f, "ink"); cv.rect(x, y, x + 5, f, "clay"); cv.rect(x, y, x + 1, f, "topsoil"); cv.rect(x + 4, y, x + 5, f, "fur dark")
        for yy in range(y, f, 5):
            cv.rect(x, yy, x + 5, yy + 1, "fur dark")
        cv.rect(x - 3, y + 3, x + 8, y + 8, "ink"); cv.rect(x - 2, y + 4, x + 7, y + 7, "loam"); cv.rect(x - 2, y + 4, x + 7, y + 5, "topsoil")
    poster(cv, 377, 291, "pond"); poster(cv, 412, 287, "worm"); poster(cv, 447, 298, "run")
    # benches and a ticket window
    cv.rect(478, 300, 498, 322, "ink"); cv.rect(479, 301, 497, 321, "topsoil"); cv.rect(479, 301, 497, 302, "sand"); cv.rect(481, 303, 495, 314, "ink")
    cv.rect(482, 304, 494, 313, "night"); cv.rect(481, 314, 495, 316, "sand")
    for k in range(482, 494, 3):
        cv.rect(k, 304, k + 1, 313, "gold")
    cv.rect(483, 306, 494, 312, "paper"); text(cv, 484, 307, "NO", "berry")
    for b in (384, ):
        cv.rect(b, f - 9, b + 34, f - 6, "ink"); cv.rect(b + 1, f - 9, b + 33, f - 7, "leaf"); cv.rect(b + 1, f - 9, b + 33, f - 8, "lime")
        for k in (b + 3, b + 28):
            cv.rect(k, f - 6, k + 3, f, "ink"); cv.rect(k, f - 6, k + 2, f, "stone")
    # a mine cart that got this far
    x0 = 296
    for x in range(x0 + 2, x0 + 30):
        h = round(5 * math.sin((x - x0 - 2) / 27 * math.pi) + h2(x // 4, 1) * 2)
        for y in range(f - 22 - h, f - 19):
            cv.set(x, y, ("fog", "stone", "deep slate")[int(h2(x // 3, y // 2) * 3)])
        cv.set(x, f - 23 - h, "ink")
    for y in range(f - 20, f - 7):
        e = (y - f + 20) // 4
        cv.rect(x0 + e - 1, y, x0 + 33 - e, y + 1, "ink"); cv.rect(x0 + e, y, x0 + 32 - e, y + 1, "stone"); cv.rect(x0 + e, y, x0 + e + 2, y + 1, "fog"); cv.rect(x0 + 29 - e, y, x0 + 32 - e, y + 1, "deep slate")
    cv.rect(x0 - 2, f - 21, x0 + 34, f - 18, "ink"); cv.rect(x0 - 1, f - 20, x0 + 33, f - 19, "fog")
    for k in (x0 + 8, x0 + 16, x0 + 24):
        cv.rect(k, f - 18, k + 1, f - 8, "deep slate"); cv.set(k + 1, f - 16, "fog"); cv.set(k + 1, f - 10, "fog")
    for wx in (x0 + 8, x0 + 24):
        for y in range(-4, 5):
            for x in range(-4, 5):
                q = math.hypot(x, y)
                if q < 4.5:
                    cv.set(wx + x, f - 5 + y, "ink" if q > 3.4 else "fog" if x + y < -1 else "stone" if q > 1 else "ink")
    # over the gap: the tunnel nobody dug
    cx, rx, ry = 748, 22, 44
    for y in range(f - ry - 4, f):
        for x in range(cx - rx - 4, cx + rx + 5):
            q = ((x - cx) / rx) ** 2 + (min(0, y - (f - 18)) / (ry - 18)) ** 2
            q2 = ((x - cx) / (rx + 4)) ** 2 + (min(0, y - (f - 18)) / (ry - 14)) ** 2
            if q <= 1:
                k = (x + ((y - f) // 5 % 2) * 4) % 9
                cv.set(x, y, "fur dark" if (y - f) % 5 == 0 or k == 0 else "topsoil" if (y - f) % 5 == 1 and x < cx else "loam")
            elif q2 <= 1:
                ang = math.atan2(y - (f - 18), x - cx)
                cv.set(x, y, "ink" if q < 1.08 or q2 > .95 else "deep slate" if y > f - 18 and y % 7 == 0 or y <= f - 18 and int(ang * 9) != int((ang + .06) * 9) else "fog" if x < cx else "stone")
    board(cv, cx - 18, f - 30, ["OPENS", "SOON"], "berry", "paper")
    lantern(cv, *LANTERNS[8]); lantern(cv, *LANTERNS[7]); lantern(cv, *LANTERNS[10], top=262)
    lantern(cv, *LANTERNS[9])


def specs(cv):
    f = 266
    cv.rect(438, f - 9, 464, f, "ink"); cv.rect(439, f - 8, 463, f, "fog"); cv.rect(439, f - 8, 441, f, "paper")
    for x in range(444, 463, 4):
        cv.rect(x, f - 7, x + 1, f, "stone")
    cv.rect(436, f - 12, 466, f - 8, "ink"); cv.rect(437, f - 12, 465, f - 9, "berry"); cv.rect(437, f - 12, 465, f - 11, "brick")
    for dx in (0, 12):
        cv.rect(440 + dx, f - 21, 450 + dx, f - 12, "ink"); cv.rect(441 + dx, f - 20, 449 + dx, f - 13, "gold"); cv.rect(442 + dx, f - 19, 448 + dx, f - 14, "ice")
        cv.set(443 + dx, f - 17, "paper"); cv.set(444 + dx, f - 18, "paper"); cv.rect(446 + dx, f - 16, 448 + dx, f - 14, "sky")
    cv.rect(449, f - 18, 453, f - 17, "gold"); cv.rect(449, f - 19, 453, f - 18, "ink")


# ---------------------------------------------------------------- layer 2, east: the mushroom cellar
def cellar(cv):
    f = CELLAR
    dangling(cv, 15, 780, 900, 290, .25)
    for m in PINKIES:
        mush(cv, *m, cap=("berry", "nose pink", "paper") if m[2] % 2 else ("fur", "nose pink", "paper"), stem="sand", spots=m[3] > 6)
    board(cv, 813, f - 24, ["DO NOT", "LICK"])
    cv.rect(826, f - 7, 828, f, "loam"); cv.rect(828, f - 7, 829, f, "ink")


PAINTED = {                                                # what moles posted before there were machines
    "mole": ["....bbbbbb....", "..bbbbbbbbbb..", ".bbbbbbbbb.bb.", "bbbbbbbbbbbbbb", "bbbbbbbbbbbbb.", ".bbbbbbbbbbb..", "..bb.b..bb.b.."],
    "worm": [".bb...b", "b..b.b.", "....b.."],
    "sun": ["b..b..b", ".bbbbb.", ".b...b.", "bb...bb", ".b...b.", ".bbbbb.", "b..b..b"],
    "paw": ["b.b.b", ".....", ".bbb.", "bbbbb", ".bbb."],
}


def cave(cv):
    """The broadcasting cave: old paintings, a candle, drafts on the floor and a bench for the audience."""
    f = BROADCAST
    def paint(name, x, y, c="brick"):
        for j, row in enumerate(PAINTED[name]):
            for i, ch in enumerate(row):
                if ch != "." and h2(x + i, y + j) > .06:
                    cv.set(x + i, y + j, c)
    paint("mole", 858, 219); paint("worm", 875, 223, "lamp"); paint("paw", 896, 231, "sand"); paint("paw", 859, 232, "sand")
    paint("sun", 889, 222, "gold")
    for k in range(5):                                     # five wins, one worm each
        cv.rect(874 + k * 2, 229, 875 + k * 2, 234, "lamp")
    # stone teeth
    for x, n in ((842, 9), (847, 5), (868, 6), (876, 10), (898, 7), (831, 6)):
        y = roof(x, f - 8)
        for k in range(n):
            w = (n - k) // 3
            cv.rect(x - w, y + k, x + w + 1, y + k + 1, "stone"); cv.set(x - w, y + k, "fog"); cv.set(x + w + 1, y + k, "ink"); cv.set(x - w - 1, y + k, "ink")
    # crystals nobody has found yet
    for x, h, w in ((896, 12, 3), (902, 17, 4), (908, 9, 3)):
        for k in range(h):
            q = min(w, k + 1)
            for i in range(-q, q + 1):
                cv.set(x + i, f - h + k, "ink" if abs(i) == q else "ice" if i < 0 else "sky" if i < q - 1 else "sky deep")
        cv.set(x - 1, f - h + 4, "paper")
    # a bench of three stones and a candle on the last of them
    for x, r in ((864, 5), (876, 5), (887, 4)):
        for i in range(-r, r + 1):
            hh = round(5 * math.sqrt(max(0, 1 - (i / (r + .6)) ** 2)))
            cv.rect(x + i, f - hh, x + i + 1, f, "stone"); cv.set(x + i, f - hh, "fog"); cv.set(x + i, f - hh - 1, "ink")
        cv.rect(x + r - 1, f - 3, x + r + 1, f, "deep slate")
    cv.rect(885, f - 11, 889, f - 5, "paper"); cv.rect(888, f - 10, 889, f - 5, "fog"); cv.set(887, f - 12, "ink")
    for x, y, c in ((887, 13, "gold"), (887, 14, "lamp"), (887, 15, "paper"), (886, 14, "gold"), (888, 14, "gold"), (887, 16, "gold")):
        cv.set(x, f - y, c)
    # two snails came to listen
    for x, c in ((863, "berry"), (875, "sky deep")):
        cv.rect(x - 1, f - 11, x + 4, f - 6, "ink"); cv.rect(x, f - 10, x + 3, f - 7, c); cv.set(x + 1, f - 9, "paper"); cv.set(x, f - 10, LIGHTER[c])
        cv.rect(x - 4, f - 7, x + 4, f - 6, "sand"); cv.set(x - 4, f - 8, "sand"); cv.set(x - 5, f - 9, "sand"); cv.set(x - 3, f - 9, "sand"); cv.set(x - 5, f - 10, "ink")
    for x, y in ((852, 2), (856, 3), (854, 5), (842, 2), (898, 2)):       # drafts that did not go out
        cv.rect(x, f - y, x + 3, f - y + 2, "paper"); cv.set(x + 2, f - y + 1, "fog")


# ---------------------------------------------------------------- on and in the soil
def trim(cv):
    def boards(x0, x1, y):
        for x in range(x0, x1):
            j = (x - x0) % 23
            cv.set(x, y, "sand" if j else "topsoil"); cv.set(x, y + 1, "topsoil" if j else "clay"); cv.set(x, y + 2, "loam" if j else "clay"); cv.set(x, y + 3, "ink" if bayer(x, y + 3) < .7 else "clay")
            if j in (2, 21):
                cv.set(x, y + 1, "clay")
    boards(372, 590, HOME)
    boards(822, 912, RIVAL)
    for x in range(458, 511):                                  # the rug, fringed
        c = "gold" if x in (458, 459, 509, 510) else ("berry", "brick", "berry", "sand")[(x // 3) % 4]
        cv.set(x, HOME, c); cv.set(x, HOME + 1, DARKER[c])
    # rails, with a drop at the end of them
    def rails(x0, x1):
        for x in range(x0, x1):
            cv.set(x, HALL, "fog" if x % 13 else "paper"); cv.set(x, HALL + 1, "stone")
            s = (x - x0) % 11
            if s < 6:
                cv.rect(x, HALL + 2, x + 1, HALL + 5, "loam" if s else "topsoil"); cv.set(x, HALL + 4, "clay"); cv.set(x, HALL + 5, "ink")
            else:
                cv.set(x, HALL + 2, "ink")
    rails(262, 512); rails(520, 632); rails(664, 772)
    # moss along the Old Root's floor
    for x in range(72, 248):
        if noise(x, 1, 7, 71) > -.2:
            cv.set(x, ROOTS, "leaf" if x % 3 else "lime"); cv.set(x, ROOTS + 1, "moss")
    for x in range(784, 896):
        if noise(x, 2, 6, 72) > -.1:
            cv.set(x, CELLAR, "nose pink" if x % 4 == 0 else "fur light"); cv.set(x, CELLAR + 1, "fur")
    lost = Canvas(cv.w, cv.h, None)
    buried(lost)
    drain(cv)
    for y in range(cv.h):
        for x in range(cv.w):
            if lost.px[y][x]:
                cv.set(x, y, soft(lost.px[y][x]))


def buried(cv):
    """Things people lost, in the soil he has not dug yet."""
    def teapot(x, y):
        cv.rect(x + 2, y, x + 10, y + 7, "sky"); cv.rect(x + 3, y - 1, x + 9, y, "ice"); cv.rect(x + 2, y + 1, x + 4, y + 3, "ice"); cv.rect(x + 8, y + 3, x + 10, y + 7, "sky deep")
        cv.set(x + 5, y - 2, "gold"); cv.rect(x, y + 1, x + 2, y + 2, "sky"); cv.set(x - 1, y, "sky"); cv.rect(x + 10, y + 1, x + 12, y + 2, "sky deep"); cv.rect(x + 11, y + 2, x + 12, y + 5, "sky deep")

    def bone(x, y, n=10):
        cv.rect(x, y, x + n, y + 2, "paper"); cv.rect(x, y + 2, x + n, y + 3, "fog")
        for a in (x - 1, x + n - 1):
            cv.rect(a, y - 1, a + 2, y + 1, "paper"); cv.rect(a, y + 2, a + 2, y + 4, "paper")

    def key(x, y):
        cv.rect(x, y, x + 5, y + 5, "gold"); cv.rect(x + 1, y + 1, x + 4, y + 4, "clay"); cv.rect(x + 5, y + 2, x + 12, y + 3, "gold"); cv.rect(x + 9, y + 3, x + 10, y + 5, "gold"); cv.rect(x + 11, y + 3, x + 12, y + 5, "gold")

    def sock(x, y):
        for k in range(8):
            cv.rect(x, y + k, x + 4, y + k + 1, "brick" if k // 2 % 2 else "paper")
        cv.rect(x, y + 7, x + 8, y + 10, "brick"); cv.rect(x + 6, y + 7, x + 8, y + 10, "paper")

    def shell(x, y, r=4):
        for b in range(-r, r + 1):
            for a in range(-r, r + 1):
                d = math.hypot(a, b)
                if d <= r + .2:
                    ring = (d / r * 1.7 - math.atan2(b, a) / (2 * math.pi)) % 1
                    cv.set(x + a, y + b, "clay" if ring < .3 else "sand" if a + b < 1 else "topsoil")

    def stone(x, y, rx, ry):
        for b in range(-ry, ry + 1):
            for a in range(-rx, rx + 1):
                q = (a / (rx + .3)) ** 2 + (b / (ry + .3)) ** 2
                if q <= 1:
                    v = 2.1 - (a / rx + b / ry) * .9
                    cv.set(x + a, y + b, ["deep slate", "stone", "fog", "fog"][max(0, min(3, int(v + bayer(x + a, y + b) - .5)))])

    def bulb(x, y):
        """An onion with opinions."""
        for k in range(6):
            cv.rect(x - (k + 1) // 2, y + k, x + (k + 1) // 2 + 1, y + k + 1, "paper" if k < 3 else "sand")
        cv.rect(x - 3, y + 5, x + 4, y + 9, "sand"); cv.rect(x - 3, y + 5, x - 1, y + 8, "paper"); cv.rect(x + 2, y + 6, x + 4, y + 9, "topsoil")
        for a in (-2, 0, 2):
            cv.set(x + a, y + 9, "loam"); cv.set(x + a, y + 10, "loam")

    teapot(150, 90); sock(300, 104); key(350, 88); bone(620, 96); shell(700, 104); teapot(880, 96); bulb(740, 80); bulb(66, 84); bone(40, 118, 8)
    bulb(604, 74); sock(930, 118); key(24, 180); shell(328, 108, 3)
    for x, y, a, b in ((40, 210, 9, 5), (52, 214, 4, 3), (330, 210, 8, 5), (392, 226, 6, 4), (560, 204, 9, 6), (572, 209, 4, 3), (752, 230, 10, 6), (930, 220, 8, 5), (930, 290, 9, 6),
                       (24, 330, 7, 4), (820, 236, 6, 4), (300, 194, 5, 3), (440, 208, 7, 4), (640, 196, 5, 3), (880, 212, 5, 3), (764, 238, 4, 3), (380, 196, 4, 2)):
        stone(x, y, a, b)
    shell(360, 246, 5); bone(610, 210, 12); key(850, 224); sock(460, 224); teapot(20, 240); shell(906, 244, 4); bone(396, 252, 9); shell(48, 262, 4)


# ---------------------------------------------------------------- what moves
def halves():
    """The mushrooms' caps with their light round them, every other one."""
    out = [Canvas(W, Y1, None), Canvas(W, Y1, None)]
    for k, (x, f, h, r) in enumerate(GLOWERS[:-2] + GLOWERS[-1:] + PINKIES):
        pink = x > 700
        cv, cx, cy, R = out[k % 2], x + 1, f - h - 1, r * 2.1 + 4
        for y in range(int(cy - R), int(cy + R) + 1):
            for xx in range(int(cx - R), int(cx + R) + 1):
                d = math.hypot(xx - cx, y - cy) / R
                if d < 1 and is_open(xx, y) and bayer(xx, y) < (1 - d) * 0.9:
                    cv.set(xx, y, "nose pink" if pink else "lime")
    return out


def eyes(cv, f):
    """Two eyes in the dark of the last window. They blink."""
    if not f:
        for x in (1, 5):
            cv.rect(x, 1, x + 2, 3, "lamp"); cv.set(x + 1, 2, "ink")


# his curios at the size they have on the shelf: drawn small, because a shrunken picture flickers when the camera moves
CURIOS = {
    "fossil": """..kkkkk... .kpppppk.. kppsssppk. kpspppspfk kpspsspsfk kpsppfpsfk kppsssfsfk .kpppfffk. ..kffffk.. ...kkkk...""",
    "crystal": """....kk.... ...kiyk... ..kiiydk.. .kiiiyddk. .kipiyddk. .kipiyddk. .kiiiyddk. ..kiiydk.. ...kiyk... ....kk....""",
    "trinket": """tk......kt ktk....ktk .ktkkkktk. ..kttttk.. .kkffsskk. kfffffsslk kffbfbsslk kfffbssllk .kssslllk. ..kkkkkk..""",
    "jewel": """..kkkkkk.. .krnnrrrk. .kbpnbbbk. .kbbnbbbk. ..kbbbbk.. ..kbbbbk.. ...kbbk... kgkkbbkkgk kggggggggk .kkkkkkkk.""",
}
KEY = {"k": "ink", "p": "paper", "f": "fog", "s": "stone", "l": "deep slate", "i": "ice", "y": "sky", "d": "sky deep", "t": "topsoil",
       "b": "berry", "r": "brick", "n": "nose pink", "g": "gold"}


def curios():
    out = []
    for name, art in CURIOS.items():
        cv = Canvas(10, 10, None)
        for y, row in enumerate(art.split()):
            assert len(row) == 10, (name, row)
            for x, c in enumerate(row):
                cv.set(x, y, KEY.get(c))
        out.append(rgba(cv, 0, 0, 10, 10))
    return out


def build(out):
    os.makedirs(out, exist_ok=True)
    dist = distances()
    cv = Canvas(W, Y1, None)
    bare(cv, dist)
    home_walls(cv, dist)
    rival_walls(cv, dist)
    station_walls(cv, dist)
    for things in ((drain,), (dangling_home, home_things), (pantry, stash, east, rival), (old_root, boot_nook, platform, station, specs, cellar, cave)):
        for t in things:
            ly = Layer()
            t(ly)
            ly.lay(cv)
    save = lambda img, name: img.save(os.path.join(out, name), optimize=True)
    save(rgba(cv, *BOX), "walls.png")
    tr = Canvas(W, 346, None)
    trim(tr)
    save(rgba(tr, 0, TOP, W, 346), "trim.png")
    glow_box = (70, 240, 900, 330)
    save(sheet([rgba(h, *glow_box) for h in halves()], 1), "glow.png")
    e = [Canvas(8, 4, None), Canvas(8, 4, None)]
    for f in (0, 1):
        eyes(e[f], f)
    save(sheet([rgba(c, 0, 0, 8, 4) for c in e], 2), "eyes.png")
    save(sheet(curios(), 4), "curios.png")
    meta = {
        "curios": {"frame": [10, 10], "names": list(CURIOS)},
        "walls": {"x": BOX[0], "y": BOX[1]},
        "trim": {"x": 0, "y": TOP},
        "glow": {"x": glow_box[0], "y": glow_box[1], "frame": [glow_box[2] - glow_box[0], glow_box[3] - glow_box[1]]},
        "soft": for_viewer(),
        "eyes": {"x": 600, "y": HALL - 47 + 12, "frame": [8, 4]},
    }
    with open(os.path.join(out, "upper.json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh, indent=1)
        fh.write("\n")
    return cv


def dangling_home(cv):
    dangling(cv, 3, 380, 580, 130, .16)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--preview", help="also save the walls as one picture, x2")
    a = ap.parse_args()
    cv = build(a.out)
    if a.preview:
        rgba(cv, *BOX).resize((W * 2, (Y1 - TOP) * 2), Image.NEAREST).save(a.preview)


if __name__ == "__main__":
    main()
