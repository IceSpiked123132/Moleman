"""The street, redrawn: tiled roofs, lit shop windows, cobbles, and stalls you stand behind.

Usage:  python design/tools/make_street.py [--preview out.png]
Same places and footprints as the first town map (design/town/town.json), so everything the viewer and the
captions point at is still there. Writes into design/world/parallax:
  street.png    the street with its sky cut out (rows 0..67 of the world)
  counters.png  the three stalls' counters and wares: the viewer puts them in front of the traders
  lights.png    windows and lamps with their glow, faded in by the viewer when night falls
"""
import argparse
import math
import os
import random

from PIL import Image

from make_deep import h2, rgba
from make_style_board import DARKER, LIGHTER, Canvas, bayer, text, text_w

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "design", "world", "parallax")
W, H, G = 960, 68, 66          # G: the ground, where feet are


def noise(x, s, k=0):
    i, f = math.floor(x / s), x / s - math.floor(x / s)
    f = f * f * (3 - 2 * f)
    return h2(i, k) * (1 - f) + h2(i + 1, k) * f - 0.5


class Street:
    def __init__(self):
        self.cv = Canvas(W, H, None)
        self.lit = Canvas(W, H, None)
        self.halo = Canvas(W, H, None)
        self.front = Canvas(W, H, None)


def glow(s, x, y, r, share=0.55):
    """A dithered pool of lamplight, only seen at night."""
    for yy in range(max(0, int(y - r)), min(H, int(y + r) + 1)):
        for xx in range(int(x - r), int(x + r) + 1):
            d = math.hypot(xx - x, yy - y) / r
            if d < 1 and bayer(xx, yy) < (1 - d) * share:
                s.halo.set(xx, yy, "gold")


# ---------------------------------------------------------------- the ground
def ground(cv):
    for x in range(W):
        town = x < 712
        if town:                                           # cobbles
            j, k = x // 5, x % 5
            v = h2(j, 1)
            cv.set(x, 64, "stone" if k == 4 else "fog" if v > .3 else "fur light")
            cv.set(x, 65, "deep slate" if k == 4 else "paper" if k == 0 and v > .6 else "fog" if k < 3 else "stone")
            cv.set(x, 66, "stone" if (x + 2) % 5 else "deep slate"); cv.set(x, 67, "deep slate" if (x + 2) % 5 else "night")
        else:
            cv.set(x, 64, "leaf"); cv.set(x, 65, "leaf" if x % 7 else "lime"); cv.set(x, 66, "moss"); cv.set(x, 67, "moss")
        if not town or noise(x, 9, 2) > .12:               # tufts between the stones and all over the meadow
            n = 1 + (h2(x, 3) > .5) + (h2(x, 4) > .8)
            for k in range(n):
                cv.set(x, 63 - k + (1 if town else 0), "lime" if k == n - 1 and x % 3 == 0 else "leaf" if k else "moss")
    for x in range(706, 720):
        if bayer(x, 64) < (x - 706) / 14:
            cv.set(x, 64, "leaf"); cv.set(x, 65, "leaf"); cv.set(x, 66, "moss"); cv.set(x, 67, "moss")


# ---------------------------------------------------------------- houses
def roof(cv, x0, x1, eave, rise, c, cap="ink"):
    """A gable of overlapping tiles, lit from the left."""
    cx = (x0 + x1 - 1) / 2
    for y in range(eave - rise, eave + 1):
        t = (eave - y) / rise
        a, b = x0 + (cx - x0) * t, x1 - 1 - (x1 - 1 - cx) * t
        row = (eave - y) // 3
        for x in range(math.floor(a) - 1, math.ceil(b) + 2):
            if x < a or x > b:
                cv.set(x, y, "ink")
                continue
            k = (x + row % 2 * 2) % 4
            v = 1.35 - (x - cx) / (x1 - x0) * 1.5
            if (eave - y) % 3 == 0:
                v -= 1.0 if k else 1.6
            elif k == 3:
                v -= .55
            if x - a < 1.6:
                v += 1
            tone = DARKER[DARKER[c]] if v + bayer(x, y) < .55 else DARKER[c] if v + bayer(x, y) < 1.4 else c if v + bayer(x, y) < 2.6 else LIGHTER[c]
            cv.set(x, y, tone)
    cv.set(int(cx), eave - rise - 1, "ink"); cv.set(int(cx) + 1, eave - rise - 1, "ink")
    cv.rect(x0 - 1, eave + 1, x1 + 1, eave + 2, "ink")


def wall(cv, x0, x1, y0, c, kind):
    for y in range(y0, G):
        for x in range(x0, x1):
            t = (x - x0) / (x1 - x0)
            v = 0.35 if y < y0 + 4 else 1.0                # the eave's shadow
            v -= max(0, t - .72) * 1.6
            if kind == "brick":
                row = (y - y0) // 3
                if (y - y0) % 3 == 0 or (x + row % 2 * 3) % 6 == 0:
                    v -= .7
            elif kind == "stone":
                row = (y - y0) // 5
                if (y - y0) % 5 == 0 or (x + row % 2 * 5) % 10 == 0:
                    v -= .75
                elif (y - y0) % 5 == 1:
                    v += .5
            elif h2(x // 3, y // 2, 9) < .07:              # plaster, a little tired
                v -= .6
            cv.set(x, y, DARKER[DARKER[c]] if v + bayer(x, y) < .5 else DARKER[c] if v + bayer(x, y) < 1.02 else LIGHTER[c] if v + bayer(x, y) > 2.2 else c)
        cv.set(x0 - 1, y, "ink"); cv.set(x1, y, "ink"); cv.set(x0, y, LIGHTER[c])


def timbers(cv, x0, x1, y0, y1, c="clay"):
    for x in (x0, x1 - 2):
        cv.rect(x, y0, x + 2, y1, c); cv.rect(x, y0, x + 1, y1, LIGHTER[c])
    cv.rect(x0, y1 - 2, x1, y1, c); cv.rect(x0, y1 - 2, x1, y1 - 1, LIGHTER[c])


def window(s, x, y, w=7, h=8, shutters=None, box=False, frame="sand"):
    cv = s.cv
    cv.rect(x - 1, y - 1, x + w + 1, y + h + 1, "ink"); cv.rect(x, y, x + w, y + h, frame)
    for yy in range(y + 1, y + h - 1):
        for xx in range(x + 1, x + w - 1):
            cv.set(xx, yy, "sky" if xx - x + yy - y in (4, 5) else "sky deep")
            s.lit.set(xx, yy, "lamp" if xx + yy < x + y + w - 1 else "gold")
    cv.rect(x + w // 2, y, x + w // 2 + 1, y + h, frame); cv.rect(x, y + h // 2, x + w, y + h // 2 + 1, frame)
    s.lit.rect(x + w // 2, y + 1, x + w // 2 + 1, y + h - 1, "loam"); s.lit.rect(x + 1, y + h // 2, x + w - 1, y + h // 2 + 1, "loam")
    glow(s, x + w / 2, y + h / 2, w + 3, .4)
    if shutters:
        for a in (x - 4, x + w + 1):
            cv.rect(a, y - 1, a + 3, y + h + 1, "ink"); cv.rect(a, y, a + 3, y + h, shutters)
            for k in range(y + 1, y + h, 2):
                cv.rect(a, k, a + 3, k + 1, DARKER[shutters])
    if box:
        cv.rect(x - 1, y + h, x + w + 1, y + h + 3, "ink"); cv.rect(x, y + h, x + w, y + h + 2, "loam")
        for k in range(w):
            cv.set(x + k, y + h - 1, "leaf" if k % 2 else "moss"); cv.set(x + k, y + h - 2, ("brick", None, "gold", None, "nose pink")[k % 5])


def door(cv, x, c, w=8, h=14, step=True, glass=False):
    cv.rect(x - 1, G - h - 1, x + w + 1, G, "ink"); cv.rect(x, G - h, x + w, G - 1, c)
    cv.rect(x, G - h, x + 1, G - 1, LIGHTER[c]); cv.rect(x + w - 1, G - h, x + w, G - 1, DARKER[c])
    for k in ((x + 2, G - h + 2), (x + 2, G - h + 8)):
        cv.rect(k[0], k[1], x + w - 2, k[1] + 4, DARKER[c])
    if glass:
        cv.rect(x + 2, G - h + 2, x + w - 2, G - h + 6, "lamp")
    cv.set(x + w - 2, G - h // 2, "gold")
    if step:
        cv.rect(x - 2, G - 2, x + w + 2, G, "stone"); cv.rect(x - 2, G - 2, x + w + 1, G - 1, "fog")


def sign(cv, cx, y, msg, bg="night", c="paper", rim="gold"):
    w = text_w(msg)
    x = cx - w // 2
    cv.rect(x - 4, y - 1, x + w + 4, y + 10, "ink"); cv.rect(x - 3, y, x + w + 3, y + 9, rim); cv.rect(x - 2, y + 1, x + w + 2, y + 8, bg)
    text(cv, x, y + 2, msg, c)


def chimney(cv, x, y0, y1, c="berry"):
    cv.rect(x - 1, y0, x + 7, y1, "ink"); cv.rect(x, y0 + 1, x + 6, y1, c); cv.rect(x, y0 + 1, x + 2, y1, LIGHTER[c])
    for y in range(y0 + 3, y1, 3):
        cv.rect(x, y, x + 6, y + 1, DARKER[c])
    cv.rect(x - 2, y0 - 1, x + 8, y0 + 2, "ink"); cv.rect(x - 1, y0, x + 7, y0 + 1, "fog")


def bakery(s):
    cv = s.cv
    chimney(cv, 35, 9, 26)
    wall(cv, 6, 46, 34, "sand", "plaster")
    timbers(cv, 6, 46, 35, 45)
    for x in (18, 32):
        cv.rect(x, 35, x + 2, 44, "clay"); cv.rect(x, 35, x + 1, 44, "loam")
    roof(cv, 3, 49, 34, 22, "brick")
    window(s, 22, 21, 7, 7, frame="paper")
    # the shop window: loaves
    cv.rect(8, 47, 27, 61, "ink"); cv.rect(9, 48, 26, 60, "topsoil"); cv.rect(10, 49, 25, 58, "night")
    s.lit.rect(10, 49, 25, 54, "lamp"); s.lit.dither_v(10, 25, 54, 58, "lamp", "gold"); glow(s, 17, 55, 16)
    for y, xs in ((53, (11, 16, 21)), (57, (12, 18))):
        cv.rect(10, y + 1, 25, y + 2, "loam")
        for x in xs:
            for c in (cv, s.lit):
                c.rect(x, y - 1, x + 4, y + 1, "topsoil"); c.rect(x, y - 2, x + 3, y - 1, "sand"); c.set(x + 1, y - 1, "sand")
    for x in range(7, 29):                                 # a little awning
        c = "brick" if (x - 7) // 3 % 2 == 0 else "paper"
        cv.rect(x, 45, x + 1, 49, c); cv.set(x, 45, LIGHTER[c]); cv.set(x, 49, "ink" if (x - 7) % 3 != 1 else c)
    door(cv, 33, "loam", 9, 15, glass=True); s.lit.rect(35, G - 13, 40, G - 9, "lamp"); glow(s, 37, 58, 10, .4)
    sign(cv, 27, 34, "BREAD", "clay", "lamp")


def socks(s):
    cv = s.cv
    chimney(cv, 58, 6, 22, "stone")
    wall(cv, 52, 86, 29, "fog", "stone")
    roof(cv, 49, 89, 28, 19, "sky deep")
    window(s, 57, 33, 7, 8, box=False); window(s, 74, 33, 7, 8)
    cv.rect(54, 52, 67, 62, "ink"); cv.rect(55, 53, 66, 61, "sky"); cv.rect(56, 54, 65, 60, "night"); s.lit.rect(56, 54, 65, 60, "lamp"); glow(s, 60, 57, 12)
    for c in (cv, s.lit):
        for x, a, b in ((57, "brick", "paper"), (61, "leaf", "gold")):
            for k in range(4):
                c.rect(x, 54 + k, x + 2, 55 + k, a if k % 2 else b)
            c.rect(x, 58, x + 4, 59, a)
    door(cv, 72, "berry", 8, 14)
    sign(cv, 69, 43, "SOCKS", "sky deep", "paper")
    # the washing line between the two of them
    for x in range(47, 52):
        cv.set(x, 30, "ink")


def town_hall(s):
    cv = s.cv
    # a clock turret with a flag
    cv.rect(221, 4, 235, 20, "ink"); cv.rect(222, 5, 234, 20, "topsoil"); cv.rect(222, 5, 224, 20, "sand"); cv.rect(232, 5, 234, 20, "loam")
    for k in range(5):
        cv.rect(220 + k, 4 - k, 236 - k, 5 - k, "berry" if k else "ink"); cv.set(220 + k, 4 - k, "ink"); cv.set(235 - k, 4 - k, "ink")
    for y in range(-4, 5):
        for x in range(-4, 5):
            q = math.hypot(x, y)
            if q < 4.6:
                cv.set(228 + x, 11 + y, "ink" if q > 3.7 else "paper"); q < 3.7 and s.lit.set(228 + x, 11 + y, "lamp")
    for c in (cv, s.lit):
        c.rect(228, 9, 229, 12, "ink"); c.rect(228, 11, 230, 12, "ink")
    wall(cv, 206, 250, 34, "topsoil", "brick")
    roof(cv, 203, 253, 33, 17, "berry")
    for x in (208, 217, 237, 246):                         # columns it could not really afford
        cv.rect(x - 1, 36, x + 4, 62, "ink"); cv.rect(x, 37, x + 3, 62, "fog"); cv.rect(x, 37, x + 1, 62, "paper"); cv.rect(x + 2, 37, x + 3, 62, "stone")
        cv.rect(x - 2, 35, x + 5, 38, "ink"); cv.rect(x - 1, 36, x + 4, 37, "paper"); cv.rect(x - 1, 61, x + 4, 63, "fog")
    door(cv, 223, "sky deep", 11, 15, step=False)
    cv.rect(228, G - 15, 229, G - 1, "ink")
    cv.rect(217, G - 4, 240, G - 2, "fog"); cv.rect(214, G - 2, 243, G, "stone"); cv.rect(214, G - 2, 242, G - 1, "paper")
    for x in (212, 241):
        cv.rect(x - 1, 46, x + 5, 57, "ink"); cv.rect(x, 47, x + 4, 56, "sky deep"); cv.set(x + 1, 49, "sky"); cv.set(x + 2, 48, "sky")
        s.lit.rect(x, 47, x + 4, 56, "lamp"); s.lit.rect(x + 1, 47, x + 2, 56, "loam"); glow(s, x + 2, 52, 10, .4)
    sign(cv, 228, 38, "TOWN HALL", "night", "lamp")


def tea(s):
    cv = s.cv
    chimney(cv, 671, 12, 30, "stone")
    wall(cv, 646, 682, 37, "paper", "plaster")
    roof(cv, 643, 685, 37, 20, "moss")
    window(s, 660, 25, 7, 7, frame="paper")
    window(s, 650, 48, 9, 10, box=True, frame="leaf")
    door(cv, 667, "berry", 9, 15, glass=True); s.lit.rect(669, G - 13, 674, G - 9, "lamp"); glow(s, 671, 57, 10, .4)
    sign(cv, 664, 36, "TEA", "moss", "paper")
    for x in range(646, 652):                              # ivy
        for y in range(39, 64):
            if h2(x, y, 4) < .62 - (x - 646) * .09:
                cv.set(x, y, "leaf" if h2(x, y, 5) < .4 else "moss")


def tree(cv, x, h=26, r=11):
    """Trunk at x..x+4, roots gripping the ground."""
    top = G - h // 2
    for y in range(top - 4, G):
        w = 0 if y < G - 5 else (y - G + 6) // 2
        cv.rect(x - 1 - w, y, x + 5 + w, y + 1, "ink"); cv.rect(x - w, y, x + 4 + w, y + 1, "loam")
        cv.rect(x - w, y, x + 1, y + 1, "topsoil"); cv.rect(x + 3, y, x + 4 + w, y + 1, "clay")
        if y % 4 == 0:
            cv.set(x + 2, y, "clay")
    puffs = [(0, 0, r), (-r * .75, 3, r * .62), (r * .8, 3, r * .6), (-r * .3, -r * .55, r * .66), (r * .42, -r * .45, r * .6)]
    cx, cy = x + 2, top - r * .72
    pts = {}
    for px, py, pr in puffs:
        for y in range(int(cy + py - pr) - 1, int(cy + py + pr) + 2):
            for xx in range(int(cx + px - pr) - 1, int(cx + px + pr) + 2):
                q = math.hypot(xx - cx - px, y - cy - py) / pr
                if q < 1:
                    v = 1.55 - ((xx - cx - px) + (y - cy - py)) / pr * .85 + (h2(xx // 2, y // 2, 6) - .5) * .9
                    pts[(xx, y)] = v if (xx, y) not in pts else max(pts[(xx, y)], v) if q < .8 else pts[(xx, y)]
    for (xx, y), v in pts.items():
        edge = any((xx + a, y + b) not in pts for a, b in ((1, 0), (0, 1), (-1, 0), (0, -1)))
        cv.set(xx, y, "ink" if edge else ("night", "moss", "leaf", "lime")[max(0, min(3, int(v + bayer(xx, y) - .15)))])


# ---------------------------------------------------------------- stalls
def stall(s, x0, w, a, b, msg, sign_c, bg, back):
    cv = s.cv
    top = 36
    for px in (x0 + 1, x0 + w - 4):
        cv.rect(px - 1, top + 6, px + 4, G, "ink"); cv.rect(px, top + 6, px + 3, G, "loam"); cv.rect(px, top + 6, px + 1, G, "topsoil"); cv.rect(px + 2, top + 6, px + 3, G, "clay")
    # the back cloth, in shadow, with a shelf of stock
    for y in range(top + 8, G - 1):
        for x in range(x0 + 5, x0 + w - 5):
            cv.set(x, y, "night" if bayer(x, y) < .75 - (y - top - 8) * .012 else back)
    cv.rect(x0 + 5, top + 17, x0 + w - 5, top + 18, "loam"); cv.rect(x0 + 5, top + 18, x0 + w - 5, top + 19, "ink")
    # the awning: folds, a lit ridge, scallops with a shadow under them
    for x in range(x0 - 3, x0 + w + 3):
        k = (x - x0 + 60) % 12
        c = a if k < 6 else b
        for y in range(top, top + 9):
            v = c
            if y == top:
                v = LIGHTER[c]
            elif k % 6 == 5 or y > top + 6 and k % 6 > 2 or x > x0 + w - 3:
                v = DARKER[c]
            cv.set(x, y, v)
        d = (1, 2, 2, 2, 1, 0)[k % 6]
        for y in range(top + 9, top + 9 + d):
            cv.set(x, y, DARKER[c] if y == top + 8 + d else c)
        cv.set(x, top + 9 + d, "ink"); cv.set(x, top - 1, "ink")
    cv.rect(x0 - 4, top, x0 - 3, top + 9, "ink"); cv.rect(x0 + w + 3, top, x0 + w + 4, top + 9, "ink")
    # name board on two pegs
    tw = text_w(msg)
    cx = x0 + w // 2
    for x in (cx - tw // 2 + 2, cx + tw // 2 - 3):
        cv.rect(x, top - 3, x + 2, top, "ink")
    sign(cv, cx, top - 13, msg, bg, sign_c, "topsoil")
    # a lantern at the corner for the evenings
    lx, ly = x0 + w + 1, top + 13
    cv.rect(lx, top + 9, lx + 1, ly, "ink"); cv.rect(lx - 2, ly, lx + 3, ly + 6, "ink"); cv.rect(lx - 1, ly + 1, lx + 2, ly + 5, "gold"); cv.set(lx - 1, ly + 1, "lamp")
    s.lit.rect(lx - 1, ly + 1, lx + 2, ly + 5, "lamp"); s.lit.set(lx, ly + 2, "paper"); glow(s, lx, ly + 3, 15)
    # the counter, which goes in front of whoever stands there
    f = s.front
    f.rect(x0 - 2, G - 12, x0 + w + 2, G - 8, "ink"); f.rect(x0 - 1, G - 11, x0 + w + 1, G - 10, "sand"); f.rect(x0 - 1, G - 10, x0 + w + 1, G - 9, "topsoil")
    f.rect(x0, G - 9, x0 + w, G, "ink")
    for x in range(x0 + 1, x0 + w - 1):
        k = (x - x0) % 9
        f.rect(x, G - 8, x + 1, G - 1, "ink" if k == 0 else "topsoil" if k == 1 else "clay" if x > x0 + w - 10 or k == 8 else "loam")
    f.rect(x0 + 1, G - 8, x0 + w - 1, G - 7, "clay")


def heap(f, x, kinds, y=G - 12):
    """Wares along a counter, from x, each about 8 wide."""
    for k, kind in enumerate(kinds):
        cx = x + k * 9
        if kind == "worms":                                # a bowl of them
            for i in range(8):
                f.set(cx + i, y - 4 - (i % 3 == 1), "nose pink"); f.set(cx + i, y - 3, "berry" if i % 3 else "nose pink")
            f.set(cx + 7, y - 6, "nose pink"); f.set(cx + 6, y - 5, "nose pink")
            f.rect(cx - 1, y - 3, cx, y - 1, "ink"); f.rect(cx + 8, y - 3, cx + 9, y - 1, "ink"); f.rect(cx, y - 2, cx + 8, y, "sky"); f.rect(cx, y - 2, cx + 3, y - 1, "ice"); f.rect(cx + 1, y, cx + 7, y + 1, "ink")
        elif kind == "pebbles":
            for a, b, r in ((1, 0, 2), (5, 0, 2), (3, -3, 2)):
                f.rect(cx + a - 1, y + b - 3, cx + a + r + 1, y + b, "ink"); f.rect(cx + a, y + b - 2, cx + a + r, y + b, "stone"); f.set(cx + a, y + b - 2, "paper")
        elif kind == "crystal":
            for dx, h in ((0, 5), (3, 8), (6, 4)):
                f.rect(cx + dx, y - h, cx + dx + 1, y, "ice"); f.rect(cx + dx + 1, y - h + 1, cx + dx + 2, y, "sky"); f.rect(cx + dx + 2, y - h + 2, cx + dx + 3, y, "sky deep"); f.set(cx + dx, y - h, "paper")
        elif kind == "bone":
            f.rect(cx, y - 3, cx + 8, y - 1, "paper"); f.rect(cx, y - 1, cx + 8, y, "fog")
            for a in (cx - 1, cx + 7):
                f.rect(a, y - 5, a + 2, y - 2, "paper"); f.rect(a, y - 1, a + 2, y + 1, "fog")
        elif kind == "skull":
            f.rect(cx + 1, y - 7, cx + 7, y - 2, "paper"); f.rect(cx + 2, y - 8, cx + 6, y - 7, "paper"); f.rect(cx + 2, y - 2, cx + 6, y, "fog"); f.rect(cx + 2, y - 5, cx + 4, y - 3, "ink"); f.rect(cx + 5, y - 5, cx + 7, y - 3, "ink")
        elif kind == "jewel":
            f.rect(cx + 1, y - 2, cx + 7, y, "berry"); f.rect(cx + 2, y - 5, cx + 6, y - 2, "gold"); f.rect(cx + 3, y - 7, cx + 5, y - 5, "ice"); f.set(cx + 3, y - 7, "paper")


def stalls(s):
    cv = s.cv
    stall(s, 330, 52, "brick", "paper", "WORMS", "paper", "berry", "fur dark")
    for k in range(5):                                     # worms hung out like sausages
        for y in range(7 + k % 2 * 2):
            cv.set(340 + k * 8 + (y // 2 % 2), 54 + y - 8, "nose pink" if y < 6 else "berry")
    heap(s.front, 362, ["worms", "worms"])      # clear of Pip, who is short
    stall(s, 514, 56, "sky deep", "fog", "NO REFUNDS", "paper", "night", "deep slate")
    for k, c in enumerate(("fog", "stone", "ice", "stone", "fog", "stone")):
        cv.rect(521 + k * 7, 49, 526 + k * 7, 53, "ink"); cv.rect(522 + k * 7, 50, 525 + k * 7, 53, c); cv.set(522 + k * 7, 50, LIGHTER[c])
    heap(s.front, 547, ["pebbles", "crystal"])
    stall(s, 582, 54, "berry", "gold", "FINE BONES", "lamp", "fur dark", "berry")
    for k in range(5):
        cv.rect(590 + k * 8, 47, 592 + k * 8, 53, "paper"); cv.rect(589 + k * 8, 46, 593 + k * 8, 48, "paper"); cv.set(591 + k * 8, 51, "fog")
    heap(s.front, 617, ["skull", "jewel"])


# ---------------------------------------------------------------- everything else along the street
def post_sign(cv, x, msg, board="sand", ink="clay"):
    cv.rect(x - 1, G - 15, x + 3, G, "ink"); cv.rect(x, G - 15, x + 2, G, "loam"); cv.rect(x, G - 15, x + 1, G, "topsoil")
    w = text_w(msg)
    a = x - w // 2 - 3
    cv.rect(a - 1, G - 24, a + w + 7, G - 13, "ink"); cv.rect(a, G - 23, a + w + 6, G - 14, board); cv.rect(a, G - 23, a + w + 6, G - 22, LIGHTER[board]); cv.rect(a, G - 15, a + w + 6, G - 14, DARKER[board])
    text(cv, a + 3, G - 21, msg, ink)
    cv.set(a + 1, G - 21, "clay"); cv.set(a + w + 4, G - 21, "clay")


def lamp_post(s, x):
    cv = s.cv
    cv.rect(x - 1, 34, x + 3, G, "ink"); cv.rect(x, 34, x + 2, G, "deep slate"); cv.rect(x, 34, x + 1, G, "fog")
    cv.rect(x - 3, G - 3, x + 5, G, "ink"); cv.rect(x - 2, G - 2, x + 4, G, "stone")
    cv.rect(x - 4, 24, x + 6, 35, "ink"); cv.rect(x - 3, 26, x + 5, 34, "sky"); cv.rect(x - 3, 26, x - 1, 33, "ice"); cv.rect(x, 28, x + 2, 34, "gold")
    cv.rect(x - 2, 22, x + 4, 25, "ink"); cv.rect(x, 20, x + 2, 22, "ink")
    s.lit.rect(x - 3, 26, x + 5, 34, "lamp"); s.lit.rect(x - 1, 28, x + 3, 33, "paper"); glow(s, x + 1, 30, 26, .6)


def notice_board(cv):
    x, y = 118, 40
    for px in (x + 2, x + 30):
        cv.rect(px - 1, y, px + 3, G, "ink"); cv.rect(px, y, px + 2, G, "loam")
    cv.rect(x - 2, y - 3, x + 36, y - 1, "ink"); cv.rect(x - 1, y - 2, x + 35, y, "berry"); cv.rect(x - 1, y - 2, x + 35, y - 1, "brick")
    cv.rect(x - 1, y, x + 35, y + 21, "ink"); cv.rect(x, y, x + 34, y + 20, "loam"); cv.rect(x + 1, y + 2, x + 33, y + 19, "topsoil")
    for a, b, w, h, c in ((3, 3, 17, 14, "paper"), (22, 3, 10, 6, "sand"), (22, 11, 9, 7, "paper")):
        cv.rect(x + a + 1, y + b + 1, x + a + w + 1, y + b + h + 1, "clay"); cv.rect(x + a, y + b, x + a + w, y + b + h, c); cv.set(x + a + w // 2, y + b, "brick")
    text(cv, x + 4, y + 5, "LOST", "berry")
    cv.rect(x + 6, y + 11, x + 17, y + 12, "stone"); cv.rect(x + 6, y + 13, x + 14, y + 14, "stone")
    for b in (5, 7):
        cv.rect(x + 23, y + b, x + 30, y + b + 1, "clay")
    cv.rect(x + 24, y + 13, x + 29, y + 16, "sky")


def well(cv):
    x = 168
    cv.rect(x - 1, G - 11, x + 20, G, "ink")
    for y in range(G - 10, G):
        for k in range(19):
            row = (y - G + 10) // 3
            edge = (y - G + 10) % 3 == 0 or (k + row % 2 * 3) % 6 == 0
            cv.set(x + k, y, "deep slate" if edge else "fog" if k < 9 and (y - G) % 3 == 0 or k < 4 else "stone")
    cv.rect(x - 2, G - 12, x + 21, G - 9, "ink"); cv.rect(x - 1, G - 11, x + 20, G - 10, "paper"); cv.rect(x - 1, G - 10, x + 20, G - 9, "fog")
    for px in (x + 1, x + 15):
        cv.rect(px - 1, 40, px + 3, G - 11, "ink"); cv.rect(px, 40, px + 2, G - 11, "loam"); cv.rect(px, 40, px + 1, G - 11, "topsoil")
    roof(cv, x - 4, x + 23, 40, 10, "berry")
    cv.rect(x + 2, 44, x + 16, 47, "ink"); cv.rect(x + 3, 45, x + 15, 46, "topsoil")
    cv.rect(x + 9, 47, x + 10, 50, "sand"); cv.rect(x + 6, 49, x + 13, 55, "ink"); cv.rect(x + 7, 50, x + 12, 54, "loam"); cv.rect(x + 7, 51, x + 12, 52, "stone"); cv.rect(x + 7, 50, x + 8, 54, "sand")


def bench(cv):
    for y in (G - 13, G - 10, G - 6):
        cv.rect(255, y - 1, 276, y + 2, "ink"); cv.rect(256, y, 275, y + 1, "topsoil"); cv.rect(256, y, 262, y + 1, "sand")
    for x in (258, 271):
        cv.rect(x - 1, G - 13, x + 2, G, "ink"); cv.rect(x, G - 5, x + 1, G, "stone")


def rent_board(cv):
    """A chalkboard on an easel. The viewer paints his real rent over the second line."""
    x = 390
    for k in range(24):
        cv.rect(x + 2 - k // 8, G - 24 + k, x + 4 - k // 8, G - 23 + k, "loam"); cv.rect(x + 21 + k // 8, G - 24 + k, x + 23 + k // 8, G - 23 + k, "clay")
    cv.rect(x - 1, G - 27, x + 26, G - 7, "ink"); cv.rect(x, G - 26, x + 25, G - 8, "topsoil"); cv.rect(x, G - 26, x + 25, G - 25, "sand"); cv.rect(x + 24, G - 25, x + 25, G - 8, "loam")
    cv.rect(x + 1, G - 25, x + 24, G - 9, "night")
    text(cv, x + 5, G - 23, "RENT", "paper"); text(cv, x + 5, G - 16, "15c!", "brick")
    cv.set(x + 10, G - 28, "ink"); cv.set(x + 14, G - 28, "ink")
    for k in range(3):                                     # chalk on the ledge
        cv.set(x + 17 + k, G - 9, "paper")


def burrow(cv):
    """His front door: a proper mound, a doormat, a knocker nobody uses."""
    hx = 470
    for x in range(hx - 17, hx + 18):
        t = abs(x - hx) / 17.5
        h = round(5.5 * (1 - t ** 2.2) + noise(x, 4, 7) * 1.2)
        for y in range(G - h, G):
            cv.set(x, y, "sand" if y == G - h and x < hx else "topsoil" if x < hx or bayer(x, y) < .4 else "loam")
        cv.set(x, G - h - 1, "leaf" if x % 3 else "lime" if x % 2 else "moss")
    for y in range(G - 5, G + 2):
        for x in range(hx - 6, hx + 7):
            if ((x - hx) / 6.5) ** 2 + ((y - G - 1) / 5.5) ** 2 < 1:
                cv.set(x, y, "ink")
    for x in range(hx - 8, hx + 9):                        # stones round the mouth
        y = round(G + 1 - 6.6 * math.sqrt(max(0, 1 - ((x - hx) / 8.5) ** 2)))
        cv.set(x, y, "fog" if x < hx else "stone"); cv.set(x, y + 1 if abs(x - hx) > 5 else y, "stone" if (x + 40) % 3 else "paper")
    post_sign(cv, 484, "KNOCK")


def fence(cv):
    for x in range(716, 798):
        cv.set(x, G - 10, "ink"); cv.set(x, G - 9, "sand"); cv.set(x, G - 8, "topsoil"); cv.set(x, G - 7, "ink")
        cv.set(x, G - 6, "ink"); cv.set(x, G - 5, "topsoil"); cv.set(x, G - 4, "ink")
    for x in range(717, 797, 7):
        cv.rect(x - 1, G - 12, x + 4, G, "ink"); cv.rect(x, G - 12, x + 3, G, "sand"); cv.rect(x + 2, G - 11, x + 3, G, "topsoil"); cv.set(x + 1, G - 13, "sand"); cv.set(x, G - 13, "ink"); cv.set(x + 2, G - 13, "ink")


def meadow(cv):
    # the pond: reeds, a lily pad, a frog who has opinions
    x0, x1 = 818, 878
    for x in range(x0, x1):
        d = math.sin((x - x0) / (x1 - x0) * math.pi)
        for y in range(G - 2, G + 2):
            if y - G + 2 <= d * 5:
                cv.set(x, y, "ice" if y == G - 2 and x % 5 else "paper" if y == G - 2 else "sky" if bayer(x, y) < .55 else "sky deep")
        cv.set(x, G - 3, None) if d > .25 else None
        for y in range(56, G - 2):
            if d > .25:
                cv.set(x, y, None)
    for x, h in ((820, 11), (823, 14), (826, 9), (870, 12), (873, 15), (876, 10)):
        cv.rect(x, G - h, x + 1, G, "leaf"); cv.set(x + 1, G - h + 3, "moss"); cv.set(x + 1, G - h + 4, "moss")
        if h > 10:
            cv.rect(x, G - h - 3, x + 2, G - h, "clay"); cv.set(x, G - h - 3, "loam")
    cv.rect(839, G - 3, 850, G - 2, "leaf"); cv.rect(840, G - 3, 844, G - 2, "lime"); cv.rect(838, G - 2, 851, G - 1, "moss")
    cv.rect(841, G - 8, 848, G - 3, "ink"); cv.rect(842, G - 7, 847, G - 3, "leaf"); cv.rect(842, G - 7, 844, G - 4, "lime")
    for x in (841, 846):
        cv.rect(x, G - 10, x + 3, G - 7, "ink"); cv.rect(x, G - 9, x + 2, G - 7, "lamp"); cv.set(x + 1, G - 8, "ink")
    cv.rect(843, G - 5, 847, G - 4, "moss")
    # flowers and long grass
    r = random.Random(6)
    for _ in range(46):
        x = r.choice((r.randint(880, 957), r.randint(806, 817), r.randint(884, 957)))
        h = r.randint(4, 9)
        cv.rect(x, G - h, x + 1, G - 2, "leaf" if r.random() < .6 else "moss")
        if h > 5:
            c = r.choice(("brick", "gold", "paper", "nose pink", "sky"))
            cv.rect(x - 1, G - h - 1, x + 2, G - h, c); cv.set(x, G - h - 2, c); cv.set(x, G - h, c); cv.set(x, G - h - 1, "lamp" if c != "gold" else "clay")
    post_sign(cv, 930, "MORE DIRT ->")
    # a scarecrow in a hat: the only one who applied for the job
    x = 887
    cv.rect(x - 1, 38, x + 3, G, "ink"); cv.rect(x, 38, x + 2, G, "loam"); cv.rect(x - 9, 45, x + 11, 48, "ink"); cv.rect(x - 8, 46, x + 10, 47, "loam")
    cv.rect(x - 5, 44, x + 7, 57, "ink"); cv.rect(x - 4, 45, x + 6, 56, "berry")
    for y in range(45, 56):
        for xx in range(x - 4, x + 6):
            if (xx + 20) % 4 == 0 or y % 4 == 0:
                cv.set(xx, y, "brick")
    cv.rect(x - 10, 45, x - 5, 49, "ink"); cv.rect(x + 7, 45, x + 12, 49, "ink"); cv.rect(x - 9, 46, x - 5, 48, "berry"); cv.rect(x + 7, 46, x + 11, 48, "berry"); cv.rect(x - 12, 46, x - 9, 48, "sand"); cv.rect(x + 11, 46, x + 14, 48, "sand")
    cv.rect(x - 3, 36, x + 5, 44, "ink"); cv.rect(x - 2, 37, x + 4, 43, "sand"); cv.set(x - 1, 39, "ink"); cv.set(x + 2, 39, "ink"); cv.rect(x - 1, 41, x + 3, 42, "clay")
    cv.rect(x - 5, 35, x + 7, 37, "ink"); cv.rect(x - 4, 35, x + 6, 36, "gold"); cv.rect(x - 3, 31, x + 5, 35, "ink"); cv.rect(x - 2, 32, x + 4, 35, "gold"); cv.rect(x - 2, 34, x + 4, 35, "berry")


def build():
    s = Street()
    cv = s.cv
    ground(cv)
    bakery(s)
    socks(s)
    tree(cv, 98, 30, 11)
    notice_board(cv)
    well(cv)
    lamp_post(s, 196)
    town_hall(s)
    bench(cv)
    post_sign(cv, 296, "MARKET ->")
    stalls(s)
    rent_board(cv)
    burrow(cv)
    tea(s)
    post_sign(cv, 706, "TOWN LIMIT")
    fence(cv)
    tree(cv, 800, 34, 12)
    meadow(cv)
    # a shadow at the foot of everything that stands on the cobbles
    for x in range(W):
        if cv.get(x, 63) and cv.get(x, 63) not in ("leaf", "lime", "moss") and cv.get(x, 66) in ("stone", "fog"):
            cv.set(x, 66, "deep slate")
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--preview", help="also save the street with its counters on a plain sky, x4")
    a = ap.parse_args()
    s = build()
    imgs = {n: rgba(c, 0, 0, W, H) for n, c in (("street", s.cv), ("counters", s.front), ("lights", s.halo))}
    imgs["lights"].putalpha(imgs["lights"].getchannel("A").point(lambda v: 95 if v else 0))
    imgs["lights"].alpha_composite(rgba(s.lit, 0, 0, W, H))
    for n, im in imgs.items():
        im.save(os.path.join(a.out, f"{n}.png"), optimize=True)
    if a.preview:
        out = Image.new("RGBA", (W, H * 2), (92, 143, 202, 255))
        out.paste((42, 35, 56, 255), (0, H, W, H * 2))
        for k in (0, 1):
            out.alpha_composite(imgs["street"], (0, H * k)); out.alpha_composite(imgs["counters"], (0, H * k))
        out.alpha_composite(imgs["lights"], (0, H))
        rows = [out.crop((x, y, x + 480, y + H)).resize((1920, H * 4), Image.NEAREST) for y in (0, H) for x in (0, 480)]
        sheet = Image.new("RGB", (1920, H * 16 + 24))
        for k, r in enumerate(rows):
            sheet.paste(r.convert("RGB"), (0, k * (H * 4 + 8)))
        sheet.save(a.preview)


if __name__ == "__main__":
    main()
