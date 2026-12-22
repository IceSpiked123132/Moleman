"""The two places in the deep, painted: the Fossil Dig (warm, lantern-lit) and the Deep Stream (cool, glowing).

Usage:  python design/tools/make_deep.py [--preview out.png]
Everything is palette only, in level pixels (960 x 546; the dig's floor and the bank are y 514).
Writes into design/deep:
  cave.png     what the cave walls look like where the level is open; the viewer cuts it to the tunnels
  spring.png   the mossy rocks the spring runs over (these lie on the soil, so they are not cut)
  dig.png      31 frames: everything that changes at the dig with 0..30 bones set, drawn over cave.png
  fall.png     6 frames of the waterfall          surface.png  4 frames of the pool's surface
  glow.png     2 halves of the glow-worms' light, for the viewer to breathe in and out
  bottle.png   today's bottle, plain and with a glint     kept.png  the seven kinds he keeps
  deep.json    where it all goes
"""
import argparse
import json
import math
import os
import re

from PIL import Image

from make_beast import CRATE, FLOOR, beast, chalk, pieces, render
from make_style_board import C, Canvas, bayer, text, text_w

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "design", "deep")
W, H, TOP, Y0 = 960, 546, 66, 340
WARM = ["ink", "night", "fur dark", "clay", "loam", "topsoil"]
COOL = ["ink", "night", "sky deep", "sky", "ice"]
BASE = 0.7                                        # an unlit cave wall, as levelart.js carves it
POOL = (608, 744, 514, 538)                       # x0, x1, surface, bed
CAVE = (64, Y0, 900, 540)                         # the part of the level the backdrop covers
DIG = (104, 384, 400, 514)                        # the part of it that changes bone by bone


def level_map():
    src = open(os.path.join(ROOT, "web", "js", "level.js"), encoding="utf-8").read()
    return re.findall(r"^  '([^']{120})',", src, re.M)


MAP = level_map()


def ceiling(x, y):
    """y of the ceiling over an open point."""
    r = (y - TOP) // 8
    while r > 0 and MAP[r - 1][x // 8] != "#":
        r -= 1
    return TOP + r * 8


def h2(a, b, s=0):
    v = (a * 374761393 + b * 668265263 + s * 974634777) & 0xFFFFFFFF
    v = ((v ^ (v >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((v ^ (v >> 16)) & 0xFFFF) / 65535


def rock(x, y, cw=15, ch=10):
    """Boulder relief: + on a face turned to the upper left, - in the cracks between."""
    x2, y2 = x + 3 * math.sin(y * 0.13), y + 2.5 * math.sin(x * 0.09)
    gx, gy = int(x2 // cw), int(y2 // ch)
    best = []
    for j in range(gy - 1, gy + 2):
        for i in range(gx - 1, gx + 2):
            cx, cy = (i + 0.15 + 0.7 * h2(i, j)) * cw, (j + 0.15 + 0.7 * h2(i, j, 1)) * ch
            dx, dy = (x2 - cx) / cw, (y2 - cy) / ch
            best.append((dx * dx + dy * dy, dx, dy, h2(i, j, 2)))
    best.sort()
    d1, d2 = math.sqrt(best[0][0]), math.sqrt(best[1][0])
    if d2 - d1 < 0.09:
        return -0.75
    return -0.55 * (best[0][1] + best[0][2]) + 0.35 * (best[0][3] - 0.5)


def glow(x, y, lights):
    v = 0
    for lx, ly, r, s in lights:
        d = math.hypot(x - lx, (y - ly) * 1.12) / r
        if d < 1:
            v += s * (1 - d) ** 1.35
    return v


def beam(x, y, x0, x1, ytop, slope, spread, ybot, s):
    """A shaft of light falling down and to the right from a gap x0..x1 at ytop."""
    if y < ytop or y > ybot:
        return 0
    k = y - ytop
    a, b = x0 + slope * k - spread * k * 0.4, x1 + slope * k + spread * k
    if not a < x < b:
        return 0
    edge = min(1, (x - a) / 12, (b - x) / 12)
    return s * edge * (1 - 0.45 * k / (ybot - ytop))


LANTERNS = [(204, 400), (332, 446), (170, 474)]
WARM_LIGHT = [(204, 402, 120, 1.9), (258, 452, 105, 1.35), (332, 448, 75, 1.7), (170, 476, 62, 1.5), (352, 505, 40, .5), (548, 498, 46, 1.15)]
COOL_LIGHT = [(676, 508, 150, 1.0), (651, 440, 60, .7), (770, 500, 60, .8), (560, 500, 60, .35), (626, 506, 38, .7)]


def put(cv, px):
    for (x, y), c in px.items():
        cv.set(x, y, c)


# ---------------------------------------------------------------- the back walls
def grotto(x, y):
    """The opening behind the stream: > 0 inside, by how far."""
    e = 1.6 * math.sin(x * 0.23) + 1.2 * math.sin(x * 0.51 + 1)
    a = 1 - ((x - 690) / 98) ** 2 - ((y - 512 + e) / 62) ** 2
    b = 1 - ((x - 620) / 27) ** 2 - ((y - 512 + e) / 44) ** 2
    return max(a, b)


def walls():
    cv = Canvas(W, H, None)
    for y in range(Y0, FLOOR + 26):
        for x in range(CAVE[0], CAVE[2]):
            if y >= FLOOR and not POOL[0] - 8 < x < POOL[1] + 8:
                continue
            w = glow(x, y, WARM_LIGHT) + beam(x, y, 206, 236, 384, .42, .22, 516, .75)
            c = glow(x, y, COOL_LIGHT) + beam(x, y, 634, 662, 340, .12, .25, 516, .8)
            lit = max(w, c)
            rel = rock(x, y) * min(1, 0.18 + lit * 0.75)
            if w > c:                                          # the fossil bed: strata in the dig's wall
                band = math.sin((y + 3 * math.sin(x * 0.035) + 0.06 * x) * 0.42)
                rel += 0.22 * band * min(1, w)
            v = BASE + lit + rel
            ramp = WARM if w > c else COOL
            v = min(v, 4.3 if w > c else 2.55)
            i = int(v)
            cv.set(x, y, ramp[max(0, min(len(ramp) - 1, i + (1 if v - i > bayer(x, y) else 0)))] if v > 0 else "ink")
    return cv


def far_grotto(cv):
    """Through the gap: another lake, further in, with its own light."""
    for y in range(440, FLOOR):
        for x in range(560, 800):
            g = grotto(x, y)
            if g <= 0:
                continue
            if g < 0.05:
                cv.set(x, y, "ink")
                continue
            d = math.hypot((x - 700) / 92, (y - 497) / 50)
            v = 3.15 - 2.3 * d
            v = max(v, 2.7 - 1.9 * math.hypot((x - 622) / 34, (y - 505) / 34))
            if y > 498:                                         # the far water: bands of light
                v = 2.6 - 1.5 * abs(x - 700) / 92 + (0.8 if (y * 5 + (x + y * 3) // 9) % 4 == 0 else -0.35)
            v = max(1.05, min(3.6, v))
            i = int(v)
            cv.set(x, y, COOL[min(4, i + (1 if v - i > bayer(x, y) else 0))])
    # teeth and pillars standing in front of it, furthest first
    def spike(cx, base, tip, half, c, lit):
        n = abs(base - tip)
        s = 1 if tip > base else -1
        for k in range(n):
            t = k / n
            hw = half * (1 - t) ** 0.75 + 0.4 + 0.5 * math.sin(k * 0.9 + cx) * (1 - t)
            for x in range(round(cx - hw), round(cx + hw) + 1):
                y = base + s * k
                if grotto(x, y) > 0.02:
                    cv.set(x, y, lit if x <= round(cx - hw) else c)
    for cx, base, tip, half in ((676, 498, 484, 4), (727, 499, 478, 5), (742, 499, 488, 4), (712, 452, 468, 3), (688, 449, 462, 3), (738, 458, 476, 3)):
        spike(cx, base, tip, half, "sky deep", "sky")
    for cx, base, tip, half in ((607, 512, 484, 5), (640, 510, 488, 4), (757, 510, 470, 8), (770, 510, 488, 5), (749, 462, 486, 4), (764, 470, 492, 4),
                                (662, 446, 470, 4), (630, 456, 474, 4), (616, 470, 482, 3), (630, 470, 480, 2)):
        spike(cx, base, tip, half, "night", "sky deep")
    # a second, far fall, thin as a ribbon
    for y in range(452, 499):
        if grotto(702, y) > 0.03:
            cv.set(702, y, "ice"); cv.set(703, y, "paper" if y % 5 else "ice"); cv.set(704, y, "sky")
    for x in range(696, 711):
        cv.set(x, 499, "ice" if x % 3 else "paper")


def ammonite(cv, cx, cy, r, light="fur light", dark="fur dark", mid="fur"):
    for y in range(cy - r, cy + r + 1):
        for x in range(cx - r, cx + r + 1):
            d = math.hypot(x - cx, y - cy)
            if d > r + 0.2:
                continue
            a = math.atan2(y - cy, x - cx)
            ring = (d / r * 1.9 - a / (2 * math.pi)) % 1
            c = dark if ring < 0.26 or d > r - 0.6 and (x - cx) + (y - cy) > 0 else light if ring < 0.7 and (x - cx) + (y - cy) < r * 0.5 else mid
            cv.set(x, y, c)


def fern_print(cv, x, y, n, way=1):
    for k in range(n):
        px, py = x + way * k, y - k // 2
        cv.set(px, py, "fur light")
        if k % 2 == 0:
            for j in range(1, max(1, (n - k) // 3) + 1):
                cv.set(px + way * (j // 2), py - j, "fur"); cv.set(px + way * j, py + j // 2 + 1, "fur")


def fish_print(cv, x, y):
    for k in range(15):
        cv.set(x + k, y, "fur light")
        if 3 < k < 13 and k % 2 == 0:
            ln = 3 - abs(k - 7) // 3
            for j in range(1, ln + 1):
                cv.set(x + k + j // 2, y - j, "fur light"); cv.set(x + k + j // 2, y + j, "fur")
    for dx, dy in ((0, -1), (0, 1), (1, -2), (1, 2), (2, -2), (2, 2), (3, -1), (3, 1), (15, -1), (16, -2), (15, 1), (16, 2), (17, -3), (17, 3)):
        cv.set(x + dx, y + dy, "fur light")
    cv.set(x + 2, y - 1, "ink")


def trilobite(cv, x, y):
    for j, hw in enumerate((2, 3, 4, 4, 4, 3, 3, 2, 1)):
        for i in range(-hw, hw + 1):
            cv.set(x + i, y + j, "fur dark" if i in (-1, 1) and j > 1 else ("fur" if j % 2 and j > 1 else "fur light"))


# ---------------------------------------------------------------- the dig's furniture
def lantern(cv, x, y, post=None):
    """A mine lantern hung at (x, y); post: draw a crook standing on the floor."""
    if post:
        cv.rect(x + post, y - 5, x + post + 2, FLOOR, "clay"); cv.rect(x + post, y - 5, x + post + 1, FLOOR, "loam")
        a, b = sorted((x, x + post + 1))
        cv.rect(a, y - 6, b + 1, y - 5, "topsoil"); cv.rect(a, y - 5, b + 1, y - 4, "clay")
    else:
        for yy in range(ceiling(x, y), y - 1):
            cv.set(x, yy, "ink")
    cv.rect(x - 1, y - 3, x + 2, y - 2, "ink")
    cv.rect(x - 3, y - 2, x + 4, y + 7, "ink")
    cv.rect(x - 2, y - 1, x + 3, y, "topsoil")
    cv.rect(x - 2, y, x + 3, y + 5, "gold"); cv.rect(x - 2, y, x + 1, y + 4, "lamp"); cv.rect(x - 1, y + 1, x + 1, y + 3, "paper")
    cv.rect(x - 2, y + 5, x + 3, y + 6, "loam")


def sign(cv, x, y, words, c="ink", board="sand", post=True):
    w = max(text_w(s) for s in words) + 6
    h = 6 * len(words) + 3
    if post:
        cv.rect(x + w // 2 - 1, y + h, x + w // 2 + 1, FLOOR, "clay"); cv.rect(x + w // 2 - 1, y + h, x + w // 2, FLOOR, "loam")
    cv.rect(x - 1, y - 1, x + w + 1, y + h + 1, "ink")
    cv.rect(x, y, x + w, y + h, board); cv.rect(x, y + h - 1, x + w, y + h, "topsoil")
    for i, s in enumerate(words):
        text(cv, x + (w - text_w(s)) // 2 + (text_w(s) % 2 and 0), y + 2 + 6 * i, s, c)
    return w


def scaffold(cv):
    """Poles, two decks and a hoist behind the beast; it comes down when the beast is finished."""
    def pole(x, y0):
        cv.rect(x - 1, y0, x + 3, FLOOR, "ink"); cv.rect(x, y0, x + 1, FLOOR, "loam"); cv.rect(x + 1, y0, x + 2, FLOOR, "clay")
    def brace(x0, y0, x1, y1):
        n = max(abs(x1 - x0), abs(y1 - y0))
        for k in range(n + 1):
            x, y = round(x0 + (x1 - x0) * k / n), round(y0 + (y1 - y0) * k / n)
            cv.set(x, y, "clay"); cv.set(x, y + 1, "ink")
    brace(312, 512, 344, 474); brace(344, 468, 312, 438)
    pole(310, 420); pole(345, 432)
    for x0, x1, y in ((304, 356, 470), (296, 352, 436)):
        cv.rect(x0 - 1, y - 1, x1 + 1, y + 4, "ink"); cv.rect(x0, y, x1, y + 1, "topsoil"); cv.rect(x0, y + 1, x1, y + 3, "loam")
        for x in range(x0 + 7, x1, 12):
            cv.set(x, y + 1, "clay"); cv.set(x, y + 2, "clay")
    # a jib over the beast with a pulley and a rope
    cv.rect(268, 397, 314, 400, "ink"); cv.rect(269, 398, 313, 399, "loam")
    pole(310, 396)
    for k in range(9):
        cv.set(301 + k, 399 + k, "clay")
    # paint pot, bone glue
    cv.rect(326, 461, 334, 470, "ink"); cv.rect(327, 463, 333, 469, "stone"); cv.rect(327, 463, 329, 469, "fog"); cv.rect(327, 462, 333, 463, "paper")
    cv.set(333, 460, "topsoil"); cv.set(332, 461, "topsoil"); cv.set(334, 459, "topsoil")


def crate(cv):
    x0, x1 = CRATE[0] - 36, CRATE[0] + 15
    y0 = CRATE[1] + 11
    cv.rect(x0 - 1, y0 - 1, x1 + 1, FLOOR, "ink")
    cv.rect(x0, y0, x1, FLOOR, "loam"); cv.rect(x0, y0, x1, y0 + 1, "sand"); cv.rect(x0, y0 + 1, x1, y0 + 3, "topsoil")
    for x in range(x0 + 6, x1, 7):
        cv.rect(x, y0 + 3, x + 1, FLOOR, "clay")
    # a cushion: he is not a barbarian
    cv.rect(x0, y0 - 5, x1, y0, "ink"); cv.rect(x0 + 1, y0 - 4, x1 - 1, y0, "berry"); cv.rect(x0 + 1, y0 - 4, x1 - 1, y0 - 3, "brick")
    for x in (x0, x1 - 1):
        cv.set(x, y0 - 2, "gold")


def spoil(cv, cx, w, h):
    """The heap of soil that came out, with odds and ends in it."""
    for x in range(cx - w, cx + w + 1):
        t = (x - cx) / w
        hh = h * (1 - abs(t) ** 1.7) + 1.3 * math.sin(x * 0.7)
        for y in range(round(FLOOR - hh), FLOOR):
            d = y - (FLOOR - hh)
            v = 3.4 - 1.5 * (t + 0.6) - d * 0.09
            v = max(1, min(4.4, v))
            i = int(v)
            cv.set(x, y, ["ink", "fur dark", "clay", "loam", "topsoil"][min(4, i + (1 if v - i > bayer(x, y) else 0))])


def shovel(cv, x, y):
    for k in range(22):
        cv.set(x + k // 5, y - k, "topsoil"); cv.set(x + 1 + k // 5, y - k, "clay")
    cv.rect(x + 2, y - 24, x + 8, y - 22, "loam")
    cv.rect(x - 3, y - 2, x + 4, y + 5, "ink"); cv.rect(x - 2, y - 1, x + 3, y + 4, "fog"); cv.rect(x + 1, y - 1, x + 3, y + 4, "stone")


def pegs(cv, x0, x1):
    """String and pegs along the edge of the dig."""
    for x in range(x0, x1 + 1, 18):
        cv.rect(x, FLOOR - 5, x + 1, FLOOR, "topsoil"); cv.set(x + 1, FLOOR - 4, "clay"); cv.set(x, FLOOR - 6, "berry")
    for x in range(x0, x1):
        k = ((x - x0) % 18) / 18
        cv.set(x, round(FLOOR - 4 + 1.4 * math.sin(math.pi * k)), "sand" if x % 2 else "topsoil")


def stanchions(cv, x0, x1, gap=30):
    """Museum ropes, for the finished beast."""
    for x in range(x0, x1 + 1, gap):
        cv.rect(x - 1, FLOOR - 13, x + 3, FLOOR, "ink"); cv.rect(x, FLOOR - 12, x + 2, FLOOR - 1, "gold"); cv.rect(x, FLOOR - 12, x + 1, FLOOR - 1, "lamp")
        cv.rect(x - 2, FLOOR - 2, x + 4, FLOOR, "topsoil"); cv.rect(x - 1, FLOOR - 15, x + 3, FLOOR - 12, "gold"); cv.set(x, FLOOR - 15, "lamp")
        if x + gap <= x1:
            for k in range(gap - 3):
                y = round(FLOOR - 11 + 5 * math.sin(math.pi * k / (gap - 4)))
                cv.set(x + 3 + k, y, "brick"); cv.set(x + 3 + k, y + 1, "berry"); cv.set(x + 3 + k, y + 2, "ink")


def bunting(cv, x0, y0, x1, y1, sag):
    n = x1 - x0
    for k in range(n + 1):
        t = k / n
        y = round(y0 + (y1 - y0) * t + sag * 4 * t * (1 - t))
        cv.set(x0 + k, y, "topsoil")
        m = k % 9
        if m < 6:
            c = ("berry", "gold", "sky", "paper")[(k // 9) % 4]
            for j in range(1, 6 - 2 * abs(m - 2.5).__int__()):
                cv.set(x0 + k, y + j, c)


def shadow(cv, px):
    """The beast's shadow on the wall behind it, to the lower right, one step darker."""
    for (x, y) in px:
        c = cv.get(x + 5, y + 3)
        if (x + 5, y + 3) not in px and c in WARM[1:]:
            cv.set(x + 5, y + 3, WARM[WARM.index(c) - 1])


def dig_wall(cv):
    """What is always at the dig: fossils in the wall, lanterns, the heap."""
    ammonite(cv, 160, 446, 8); ammonite(cv, 306, 404, 6); ammonite(cv, 372, 470, 7)
    ammonite(cv, 98, 466, 5); trilobite(cv, 140, 496); trilobite(cv, 361, 443)
    fern_print(cv, 78, 505, 18); fern_print(cv, 384, 498, 14, -1); fish_print(cv, 118, 462)
    lantern(cv, 204, 398)
    lantern(cv, 170, 474, post=-8)
    spoil(cv, 366, 24, 15)


def dig(cv, n, ps):
    """The dig with n of 30 bones set."""
    done = n >= 30
    if not done:
        scaffold(cv)
        for q in chalk(ps):
            cv.set(q[0], q[1], "fog" if (q[0] + q[1]) % 3 else "stone")
    lantern(cv, 332, 444)
    if not done:
        shovel(cv, 376, 499)
        crate(cv)
    else:
        bunting(cv, 228, 391, 330, 397, 5)
    px = beast(n, ps)
    shadow(cv, px)
    if not done and n > 7:                                 # ropes hold up what stands so far
        for y in range(400, 455 if n < 15 else 440):
            if (283, y) not in px:
                cv.set(283, y, "topsoil" if y % 3 else "clay")
    put(cv, px)
    if done:
        stanchions(cv, 200, 350)
        for x in (117, 139):
            cv.rect(x, 487, x + 1, 493, "sand")
        sign(cv, 110, 493, ["GRANDAD?"], "clay", "paper", post=False)
    else:
        pegs(cv, 252, 342)
        for x in (117, 139):
            cv.rect(x, 487, x + 1, 492, "sand")
        sign(cv, 114, 492, ["DO NOT", "LICK"], "berry", post=False)


# ---------------------------------------------------------------- the stream
def fall(cv, f=0):
    """The spring breaks out of the shaft's right wall and drops into the pool; f: frame 0..5."""
    sx, sy = 663, 393
    path = [(sx - 2.7 * math.sqrt(k) if k < 16 else sx - 10.8, sy + k) for k in range(FLOOR + 1 - sy)]
    for x, y in path:
        k = y - sy
        hw = 3.2 + min(3.2, k * 0.04)
        for i in range(math.floor(-hw), math.ceil(hw) + 1):
            px = round(x + i)
            u = (y - f * 4 - int(h2(px, 7) * 24)) % 24
            c = "sky"
            if i <= -hw + 1:
                c = "paper" if u < 15 else "ice"
            elif i >= hw - 2:
                c = "sky deep" if u < 12 else "sky"
            elif u < 5 + 6 * h2(px, 3):
                c = "ice" if u > 2 else "paper"
            if abs(i) > hw - 1 and k > 60 and h2(px, (y - f * 4) % 24) < 0.3:
                continue                                         # it frays on the way down
            cv.set(px, y, c)
    for y in range(FLOOR - 16, FLOOR + 1):
        for x in range(632, 675):
            d = math.hypot((x - 652) / 21, (y - FLOOR - 1) / 15)
            if d < 1 and bayer(x, y) < (1 - d) * 0.75:
                cv.set(x, y, "ice")
    # foam and mist
    for i in range(26):
        a = h2(i, 1, f) * math.pi
        r = 5 + 11 * h2(i, 2, f)
        x, y = 653 + r * math.cos(a), FLOOR + 1 - r * 0.55 * math.sin(a)
        cv.set(round(x), round(y), "paper" if i % 3 else "ice")
        if i % 2:
            cv.set(round(x) + 1, round(y), "ice")
    for x in range(640, 667):
        if (x + f) % 4:
            cv.set(x, FLOOR + (x % 3 == 0), "paper")


def ledge(cv):
    """The mossy lip the spring runs over."""
    lip = render([(666, 389, 9, 6), (661, 387, 5, 4), (672, 397, 8, 9), (666, 405, 8, 6), (661.5, 404, 4, 3.4)], ["night", "deep slate", "deep slate", "stone", "fog"])
    put(cv, {q: c for q, c in lip.items() if q[0] < 663 or c in ("stone", "fog")})      # it grows out of the soil: no edge there
    for x, y in ((657, 386), (659, 385), (660, 384), (662, 383), (664, 383), (666, 384), (668, 384), (671, 385), (658, 401), (660, 400)):
        cv.set(x, y, "lime" if x % 3 == 0 else "leaf"); cv.set(x + 1, y + 1, "leaf"); cv.set(x, y + 2, "moss")
    for x, n in ((657, 5), (660, 3), (671, 6), (674, 4)):       # moss hanging off it
        for k in range(n):
            cv.set(x, 391 + k, "moss" if k % 2 else "leaf")


def glow_worms(cv, x0, x1, seed=0):
    """Silk threads from the ceiling, each with beads of light: the cave's own stars."""
    x = x0
    while x < x1:
        s = int(x * 7 + seed)
        if not 630 <= x <= 668:
            top = ceiling(x, 505)
            ln = 6 + int(26 * h2(s, 1) ** 2)
            for k in range(0, ln):
                if k % 4 == 1:
                    cv.set(x, top + 2 + k, "ice" if k > ln * 0.5 else "sky")
                elif k % 2:
                    cv.set(x, top + 2 + k, "sky deep")
            cv.set(x, top + 2 + ln, "paper"); cv.set(x, top + 1 + ln, "ice"); cv.set(x, top + 3 + ln, "ice")
            if h2(s, 3) < 0.4:
                cv.set(x - 1, top + 2 + ln, "ice"); cv.set(x + 1, top + 2 + ln, "ice")
        x += 3 + int(8 * h2(s, 2))


def fern(cv, x, y, n, way=1):
    for f, (lean, ln) in enumerate(((0.9, n), (0.35, n * 0.95), (-0.5, n * 0.7), (1.5, n * 0.75))):
        px, py = x, y
        a = -math.pi / 2 + lean * 0.45 * way
        for k in range(int(ln)):
            a += 0.075 * lean * way
            px += math.cos(a); py += math.sin(a)
            c = "leaf" if f != 1 else "lime"
            cv.set(round(px), round(py), c)
            if k > 1 and k % 2 == 0:
                w = max(1, int((ln - k) * 0.25))
                for j in range(1, w + 1):
                    cv.set(round(px + j * math.sin(a)), round(py - j * math.cos(a) + 0.4 * j), "moss")
                    cv.set(round(px - j * math.sin(a)), round(py + j * math.cos(a) + 0.4 * j), "leaf" if j < w else "moss")


def shroom(cv, x, y, h, r):
    """A glowing mushroom; its light is on the wall already."""
    cv.rect(x, y - h, x + 2, y, "ice"); cv.rect(x + 1, y - h, x + 2, y, "sky")
    for j in range(r):
        hw = round(math.sqrt(1 - ((r - j - 0.5) / r) ** 2) * (r + 1.5))
        for i in range(-hw, hw + 2):
            cv.set(x + i, y - h - r + 1 + j, "paper" if i < -hw // 3 and j < r - 1 else ("ice" if i < hw * 0.6 else "sky"))
    for i in range(-r - 1, r + 3):
        cv.set(x + i, y - h + 1, "sky deep")


def boulder(cv, x, y, rx, ry):
    put(cv, render([(x, y, rx, ry), (x + rx * 0.5, y + 1, rx * 0.7, ry * 0.8)], ["night", "night", "deep slate", "stone", "fog"], lift=1.3))


def crystals(cv, x, y, spec):
    """A cluster: (dx, height, half width, lean) each, light side left."""
    for dx, ht, hw, lean in spec:
        for k in range(ht):
            t = k / ht
            w = hw * min(1, (1 - t) * 3.2)
            cx = x + dx + lean * k
            for i in range(math.floor(-w - 1), math.ceil(w + 1) + 1):
                px = round(cx + i)
                c = "ink" if abs(i) > w else "ice" if i < -w * 0.3 else "sky" if i < w * 0.4 else "sky deep"
                cv.set(px, y - k, c)
        cv.set(round(x + dx + lean * ht), y - ht, "paper")
        cv.set(round(x + dx + lean * ht * .5 - hw * .5), y - ht // 2, "paper")


def pool(cv):
    """The water seen from the side: light at the top, dark at the bed, shafts of light in it."""
    x0, x1, y0, y1 = POOL
    for y in range(y0 + 1, y1):
        for x in range(x0, x1):
            t = (y - y0) / (y1 - y0)
            v = 3.1 - 2.0 * t - 0.8 * (abs(x - 668) / 75) ** 2
            ray = math.sin((x - 0.55 * (y - y0)) * 0.21) + math.sin((x - 0.55 * (y - y0)) * 0.083 + 2)
            v += 0.42 * max(0, ray - 0.35) * (1 - t * 0.6)
            v = max(1.0, min(3.45, v))
            i = int(v)
            cv.set(x, y, COOL[min(4, i + (1 if v - i > bayer(x, y) else 0))])
    # the bed: gravel, weed
    for x in range(x0, x1):
        hh = 2 + round(1.2 * math.sin(x * 0.31) + 0.8 * math.sin(x * 0.13))
        cv.rect(x, y1 - hh, x + 1, y1, "night")
        if h2(x, 5) < 0.22:
            cv.set(x, y1 - hh, "stone")
        elif h2(x, 5) < 0.3:
            cv.set(x, y1 - hh, "sky")
    for wx, n in ((617, 12), (621, 9), (700, 13), (704, 9), (731, 14), (735, 10), (726, 7)):
        for k in range(n):
            cv.set(wx + round(1.4 * math.sin(k * 0.55 + wx)), y1 - 2 - k, "moss" if k < n * 0.6 else "leaf")


def surface(cv, f=0):
    """The top of the water, drifting left; f: frame 0..3."""
    x0, x1, y0, _ = POOL
    for x in range(x0, x1):
        dy = round(0.8 * math.sin(x / 5 + f * math.pi / 2) + 0.5 * math.sin(x / 11 + f * math.pi / 2))
        near = abs(x - 653) < 26
        u = x + 3 * f                                           # the pattern repeats every 12 px
        cv.set(x, y0 + 1 + dy, "paper" if u * 5 % 12 < (7 if near else 3) else "ice")
        cv.set(x, y0 + 2 + dy, "ice" if near or u % 12 < 5 else "sky")
        if u % 12 < 3 and h2(x // 12, 9) < 0.6:
            cv.set(x, y0 + 5 + dy, "ice")
        if (u + 6) % 12 < 4 and h2(x // 12, 11) < 0.45:
            cv.set(x, y0 + 8 + dy, "sky")


GLASS = {"green": ("moss", "leaf", "lime"), "blue": ("sky deep", "sky", "ice"), "amber": ("loam", "topsoil", "gold"), "rose": ("berry", "nose pink", "paper")}


def bottle(cv, x, y, kind="green", shape=0, note=True, tilt=0.0):
    """A bottle standing with its foot at (x, y), or leaning by tilt (radians, floating)."""
    d, m, l = GLASS[kind]
    #        half widths from the foot up, per shape
    prof = [[3.4] * 8 + [2.8, 1.8] + [1.3] * 3, [4.2, 4.6, 4.6, 4.6, 4.2, 3.2, 1.8, 1.3, 1.3], [2.5] * 9 + [2, 1.3, 1.3, 1.3], [4.3, 4.9] + [5] * 9 + [4.2, 3, 2.1] + [1.7] * 4][shape]
    ca, sa = math.cos(tilt), math.sin(tilt)
    n = len(prof)
    g = {}
    for py in range(-22, 8):
        for px in range(-16, 17):
            u, v = px * ca + py * sa, -(-px * sa + py * ca)      # u across, v up the bottle
            k = int(v)
            if 0 <= v < n and abs(u) <= prof[k]:
                c = l if u < -prof[k] * 0.45 else m if u < prof[k] * 0.45 else d
                if note and 1 <= v < (9 if n > 15 else min(7, n - 4)) and abs(u) < prof[k] - 1.1:
                    c = "berry" if (4 if n > 15 else 3) <= v < (6 if n > 15 else 4) else "paper"
                g[(px, py)] = c
            elif n <= v < n + 2 and abs(u) <= 1.4:
                g[(px, py)] = "sand" if u < 0 else "topsoil"
    for (px, py) in list(g):
        for q in ((px + 1, py), (px - 1, py), (px, py + 1), (px, py - 1)):
            g.setdefault(q, "ink")
    for (px, py), c in g.items():
        cv.set(x + px, y + py, c)


def daily_bottle(cv, x, y, glint):
    """Today's bottle, floating with its foot in the water at (x, y)."""
    bottle(cv, x, y, "green", 3, True, 0.36)
    if glint:
        gx, gy = x - 3, y - 13
        for k in range(1, 4):
            for dx, dy in ((k, 0), (-k, 0), (0, k), (0, -k)):
                cv.set(gx + dx, gy + dy, "paper" if k < 2 else "lamp")
        cv.set(gx, gy, "paper")


KEPT = [("blue", 1), ("green", 0), ("amber", 2), ("rose", 1), ("green", 2), ("amber", 1), ("blue", 0)]
RACK_X, RACK_Y = 512, 506                                       # on the stone step left of the bank


KEPT_AT = [(8, -20), (20, -20), (31, -20), (41, -20), (8, -3), (20, -3), (32, -3)]


def rack(cv):
    """Driftwood shelves for the bottles he keeps, a candle, and what he calls them."""
    x, y = RACK_X, RACK_Y
    for px in (x, x + 46):
        cv.rect(px - 1, y - 37, px + 3, y, "ink"); cv.rect(px, y - 36, px + 1, y, "topsoil"); cv.rect(px + 1, y - 36, px + 2, y, "clay")
    for sy in (y - 19, y - 2):
        cv.rect(x - 4, sy - 1, x + 52, sy + 3, "ink"); cv.rect(x - 3, sy, x + 51, sy + 1, "sand"); cv.rect(x - 3, sy + 1, x + 51, sy + 2, "loam")
    sign(cv, x + 2, y - 46, ["SOGGY POST"], "ink", "sand", False)
    cv.rect(x + 40, y - 8, x + 44, y - 2, "ink"); cv.rect(x + 41, y - 8, x + 43, y - 2, "paper")
    cv.set(x + 41, y - 10, "lamp"); cv.set(x + 42, y - 10, "gold"); cv.set(x + 41, y - 11, "lamp"); cv.set(x + 41, y - 9, "gold")


def stream(cv):
    """What is always at the stream."""
    far_grotto(cv)
    glow_worms(cv, 484, 800)
    crystals(cv, 778, FLOOR - 1, [(-7, 17, 3, -.32), (9, 15, 3, .35), (0, 30, 4.5, .06), (5, 20, 3, .25), (-3, 13, 2.6, -.12)])
    crystals(cv, 460, 505, [(-4, 9, 2.4, -.3), (3, 15, 3, .1), (8, 8, 2, .4)])
    boulder(cv, 751, 510, 8, 6); boulder(cv, 764, 512, 6, 4); boulder(cv, 601, 513, 5, 3)
    shroom(cv, 757, 505, 8, 4); shroom(cv, 764, 509, 5, 3); shroom(cv, 747, 505, 4, 2)
    shroom(cv, 575, FLOOR, 8, 4); shroom(cv, 581, FLOOR, 4, 2)
    fern(cv, 747, 508, 15, -1); fern(cv, 771, 513, 12, 1); fern(cv, 588, 514, 11, -1); fern(cv, 566, 506, 9, -1)
    pool(cv)
    rack(cv)


# ---------------------------------------------------------------- files
def rgba(cv, x0, y0, x1, y1):
    img = Image.new("RGBA", (x1 - x0, y1 - y0))
    img.putdata([C[c] + (255,) if (c := cv.get(x, y)) else (0, 0, 0, 0) for y in range(y0, y1) for x in range(x0, x1)])
    return img


def sheet(frames, cols):
    w, h = frames[0].size
    out = Image.new("RGBA", (w * cols, h * math.ceil(len(frames) / cols)))
    for i, f in enumerate(frames):
        out.paste(f, (w * (i % cols), h * (i // cols)))
    return out


def copy(cv):
    c = Canvas(W, H, None)
    c.px = [row[:] for row in cv.px]
    return c


def changed(cv, base, box):
    """Only the pixels of cv that differ from base."""
    d = Canvas(W, H, None)
    for y in range(box[1], box[3]):
        for x in range(box[0], box[2]):
            if cv.get(x, y) != base.get(x, y):
                d.set(x, y, cv.get(x, y))
    return d


def frames_of(draw, n, box):
    out = []
    for f in range(n):
        cv = Canvas(W, H, None)
        draw(cv, f)
        out.append(rgba(cv, *box))
    return out


def build(out):
    os.makedirs(out, exist_ok=True)
    save = lambda img, name: img.save(os.path.join(out, name), optimize=True)
    cave = walls()
    dig_wall(cave)
    stream(cave)
    save(rgba(cave, *CAVE), "cave.png")

    ps = pieces()
    digs = []
    for n in range(31):
        cv = copy(cave)
        dig(cv, n, ps)
        digs.append(rgba(changed(cv, cave, DIG), *DIG))
    save(sheet(digs, 6), "dig.png")

    spring = (650, 378, 684, 416)
    cv = Canvas(W, H, None)
    ledge(cv)
    save(rgba(cv, *spring), "spring.png")
    fall_box, top_box = (630, 390, 678, 518), (POOL[0], 512, POOL[1], 526)
    save(sheet(frames_of(fall, 6, fall_box), 6), "fall.png")
    save(sheet(frames_of(surface, 4, top_box), 1), "surface.png")

    # the glow-worms' beads, every other one: a brighter head with a halo
    glow_box = (480, 406, 804, 500)
    halves = [Canvas(W, H, None), Canvas(W, H, None)]
    k = 0
    for y in range(glow_box[1], glow_box[3]):
        for x in range(glow_box[0], glow_box[2]):
            if cave.get(x, y) == "paper" and cave.get(x, y - 1) == "ice" and cave.get(x, y + 1) == "ice" and not 640 < x < 716:
                h = halves[k % 2]
                k += 1
                for dx, dy, c in ((0, 0, "paper"), (1, 0, "paper"), (-1, 0, "paper"), (0, 1, "paper"), (0, -1, "paper"), (2, 0, "ice"), (-2, 0, "ice"),
                                  (0, 2, "ice"), (0, -2, "ice"), (1, 1, "sky"), (-1, 1, "sky"), (1, -1, "sky"), (-1, -1, "sky")):
                    h.set(x + dx, y + dy, c)
    save(sheet([rgba(h, *glow_box) for h in halves], 1), "glow.png")

    save(sheet(frames_of(lambda cv, f: daily_bottle(cv, 10, 22, f == 1), 2, (0, 0, 24, 26)), 2), "bottle.png")
    save(sheet(frames_of(lambda cv, f: bottle(cv, 6, 16, *KEPT[f]), 7, (0, 0, 13, 18)), 7), "kept.png")

    bones = []
    for name, px in ps:
        xs, ys = [q[0] for q in px], [q[1] for q in px]
        bones.append({"name": name, "x": (min(xs) + max(xs)) // 2, "y": (min(ys) + max(ys)) // 2})
    size = lambda b: [b[2] - b[0], b[3] - b[1]]
    meta = {
        "cave": {"x": CAVE[0], "y": CAVE[1]},
        "dig": {"x": DIG[0], "y": DIG[1], "frame": size(DIG), "bones": bones},
        "spring": {"x": spring[0], "y": spring[1]},
        "fall": {"x": fall_box[0], "y": fall_box[1], "frame": size(fall_box), "frames": 6},
        "surface": {"x": top_box[0], "y": top_box[1], "frame": size(top_box), "frames": 4},
        "glow": {"x": glow_box[0], "y": glow_box[1], "frame": size(glow_box)},
        "pool": {"x": POOL[0], "y": POOL[2] + 2, "w": POOL[1] - POOL[0], "h": POOL[3] - POOL[2] - 2},
        "bottle": {"x": 625, "y": 521, "frame": [24, 26], "foot": [10, 22]},
        "kept": {"frame": [13, 18], "foot": [6, 16], "at": [[RACK_X + x, RACK_Y + y] for x, y in KEPT_AT]},
    }
    with open(os.path.join(out, "deep.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=1)
        f.write("\n")
    return cave, ps


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--preview", help="also save both places as one still picture, x3")
    a = ap.parse_args()
    cave, ps = build(a.out)
    if a.preview:
        dig(cave, 30, ps)
        fall(cave)
        ledge(cave)
        surface(cave)
        rgba(cave, CAVE[0], 380, CAVE[2], CAVE[3]).resize(((CAVE[2] - CAVE[0]) * 3, (CAVE[3] - 380) * 3), Image.NEAREST).save(a.preview)


if __name__ == "__main__":
    main()
