"""Magpie & Sons, Fine Things for Moles: the shopfront on the street, the room inside, and Mrs. Magpie.

Usage:  python design/tools/make_shop.py [--preview out.png]
Writes (palette only, transparent where nothing is drawn) into design/shop:
  front.png     64x68, stands on the street at x 726 (same baseline as the street rows)
  room.png      384x240, the room without anybody, the goods or the jar's coins
  counter.png   the counter, drawn over Mrs. Magpie
  beams.png     sunlight through the window, drawn over everyone by day
  magpie.png    2 frames of 24x32, Mrs. Magpie facing left (idle, blink)
  jar.png       5 frames of 18x24: empty, 1/4, 1/2, 3/4, full
  shop.json     positions the viewer needs
"""
import argparse
import json
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
from make_style_board import BY_RGB, C, DARKER, GLYPHS, LIGHTER, Canvas, bayer, blit, lit_blobs, outline, text, text_w  # noqa: E402

GLYPHS.setdefault("&", "010101010101011")
GLYPHS.setdefault("/", "001001010100100")
GLYPHS.setdefault("J", "001001001101010")
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "design", "shop")
FRONT_X, FRONT_W, FRONT_H, GROUND = 726, 64, 68, 66


def box(cv, x0, y0, x1, y1, fill, edge="ink"):
    cv.rect(x0, y0, x1, y1, edge)
    cv.rect(x0 + 1, y0 + 1, x1 - 1, y1 - 1, fill)


def label(cv, cx, y, s, c="paper"):
    text(cv, cx - text_w(s) // 2, y, s, c)


# ---------- the goods (drawn small, standing on y) ----------
def top_hat(cv, cx, y):
    cv.rect(cx - 5, y - 2, cx + 6, y, "ink")
    cv.rect(cx - 3, y - 10, cx + 4, y - 2, "ink")
    cv.rect(cx - 3, y - 4, cx + 4, y - 2, "berry")
    cv.rect(cx - 2, y - 9, cx - 1, y - 4, "stone")


def spectacles(cv, cx, y):
    for x0 in (cx - 6, cx + 1):
        cv.rect(x0 + 1, y - 6, x0 + 4, y - 5, "gold"); cv.rect(x0 + 1, y - 2, x0 + 4, y - 1, "gold")
        cv.rect(x0, y - 5, x0 + 1, y - 2, "gold"); cv.rect(x0 + 4, y - 5, x0 + 5, y - 2, "gold")
        cv.rect(x0 + 1, y - 5, x0 + 4, y - 2, "ice"); cv.set(x0 + 1, y - 5, "paper")
    cv.set(cx - 1, y - 4, "gold"); cv.set(cx, y - 4, "gold")


def plaque(cv, cx, y):
    box(cv, cx - 6, y - 8, cx + 7, y, "gold", "topsoil")
    cv.rect(cx - 4, y - 6, cx + 5, y - 5, "clay"); cv.rect(cx - 3, y - 3, cx + 4, y - 2, "clay")
    cv.set(cx - 5, y - 7, "lamp")


# ---------- the shopfront ----------
def front():
    cv = Canvas(FRONT_W, FRONT_H, None)
    # walls and the name board
    cv.rect(2, 24, 62, GROUND, "moss")
    cv.rect(2, 24, 3, GROUND, "leaf"); cv.rect(61, 24, 62, GROUND, "night")
    box(cv, 0, 14, 64, 25, "night")
    cv.rect(1, 15, 63, 16, "stone")
    label(cv, 32, 17, "MAGPIE & SONS", "lamp")
    # awning
    for x in range(0, 64):
        c = "berry" if (x // 5) % 2 == 0 else "paper"
        cv.rect(x, 25, x + 1, 30, c)
        if x % 5 in (1, 2, 3):
            cv.set(x, 30, c)
    # window: three goods, a price under each
    box(cv, 4, 33, 41, 61, "night", "clay")
    cv.rect(5, 34, 40, 53, "sky deep")
    for i in range(10):
        cv.set(7 + i, 44 - i, "sky")
    cv.rect(5, 51, 40, 53, "sand")
    cv.rect(3, 61, 42, 63, "topsoil")
    # door, standing open
    box(cv, 43, 36, 61, GROUND, "lamp", "clay")
    cv.rect(45, 38, 59, GROUND, "gold")
    for y in range(38, GROUND):
        for x in range(45, 59):
            if bayer(x, y) < (y - 38) / 40:
                cv.set(x, y, "topsoil")
    cv.rect(55, 37, 60, GROUND, "loam"); cv.rect(55, 37, 56, GROUND, "topsoil")
    cv.set(57, 52, "lamp")
    cv.rect(43, GROUND, 61, GROUND + 2, "stone")
    cv.rect(2, GROUND, 43, GROUND + 2, "ink")
    return cv


# ---------- the room: its own map, walked into from the street ----------
# One picture bigger than any screen's view of it: rafters above, the shop floor, the cellar under the
# boards. web/js/indoor.js has the same floor, loft and ladder as cells; keep the two in step.
RW, RH, RF = 384, 240, 184                     # room width, height, floor line (feet)
DOOR = (8, 40)
WINDOW = (52, 92, 124, 156)
PEDESTALS = (150, 190, 230)                    # hat, spectacles, plaque
LOFT = (256, 112, 312)                         # x0, floor line, x1
LADDER_X = 248
COUNTER = (298, 376)
MAGPIE_AT, JAR_AT, LABEL_AT = (334, 134), (306, 139), (315, 170)


def disc(cv, cx, cy, r, c):
    for y in range(int(cy - r), int(cy + r) + 1):
        for x in range(int(cx - r), int(cx + r) + 1):
            if (x - cx) ** 2 + (y - cy) ** 2 <= r * r:
                cv.set(x, y, c)


def glow(cv, cx, cy, r, strength=1.0):
    """A lamp's light on what is behind it: one ramp step lighter, dithered out to the edge."""
    for y in range(cy - r, cy + r + 1):
        for x in range(cx - r, cx + r + 1):
            d = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
            if d < r and bayer(x, y) < (1 - d / r) * strength:
                cv.shift(x, y, LIGHTER)


def shade(cv, x0, y0, x1, y1, amount=1.0):
    for y in range(y0, y1):
        for x in range(x0, x1):
            if amount >= 1 or bayer(x, y) < amount:
                cv.shift(x, y, DARKER)


def view_outside(cv, x0, y0, x1, y1, off):
    """The town as it stands behind the street, seen through glass (the parallax layers)."""
    par = os.path.join(ROOT, "design", "world", "parallax")
    w, h = x1 - x0, y1 - y0
    out = Image.new("RGBA", (w, h), C["sky"] + (255,))
    for name, o in (("sky", off + 40), ("hills", off), ("roofs", off + 90), ("street", off + 200)):
        img = Image.open(os.path.join(par, f"{name}.png")).convert("RGBA")
        out.alpha_composite(img.crop((o % (img.width - w), GROUND + 4 - h, o % (img.width - w) + w, GROUND + 4)))
    px = out.load()
    for y in range(h):
        for x in range(w):
            cv.set(x0 + x, y0 + y, BY_RGB.get(px[x, y][:3], "sky"))


def lamp(cv, x, top, y):
    cv.rect(x, top, x + 1, y, "ink")
    cv.rect(x - 2, y, x + 3, y + 2, "topsoil")
    cv.rect(x - 4, y + 2, x + 5, y + 4, "berry"); cv.rect(x - 6, y + 4, x + 7, y + 6, "berry"); cv.rect(x - 5, y + 4, x - 2, y + 5, "brick")
    cv.rect(x - 2, y + 6, x + 3, y + 8, "lamp")


def walls(cv):
    cv.rect(0, 40, RW, 140, "deep slate")               # striped paper
    for x in range(0, RW, 14):
        cv.rect(x, 40, x + 6, 140, "night")
        for y in range(48, 138, 16):
            cv.set(x + 10, y, "stone"); cv.set(x + 9, y + 1, "stone"); cv.set(x + 11, y + 1, "stone"); cv.set(x + 10, y + 2, "stone")
    cv.rect(0, 140, RW, RF, "clay")                     # wainscot
    cv.rect(0, 140, RW, 141, "sand"); cv.rect(0, 141, RW, 143, "topsoil"); cv.rect(0, 143, RW, 144, "fur dark")
    for x in range(4, RW, 30):
        box(cv, x, 148, x + 24, 176, "clay", "fur dark")
        cv.rect(x + 1, 149, x + 23, 150, "loam")
    cv.rect(0, 179, RW, RF, "loam"); cv.rect(0, 179, RW, 180, "topsoil")


def ceiling(cv):
    cv.rect(0, 0, RW, 40, "ink")
    for x in range(0, RW, 48):                          # rafters going back into the dark
        cv.rect(x + 8, 0, x + 18, 34, "fur dark"); cv.rect(x + 8, 0, x + 10, 34, "clay")
    cv.rect(0, 32, RW, 41, "clay"); cv.rect(0, 32, RW, 33, "loam"); cv.rect(0, 39, RW, 41, "fur dark")
    for x in range(20, RW, 61):
        cv.set(x, 36, "fur dark"); cv.set(x + 1, 36, "fur dark")
    # things a magpie keeps up there: herbs, a birdcage with a spoon in it, a kettle, a lantern
    for x in (66, 74, 82):
        cv.rect(x, 41, x + 1, 47, "topsoil")
        for i, w in enumerate((1, 3, 3, 2, 1)):
            cv.rect(x - w + 1, 47 + i * 2, x + w, 49 + i * 2, "moss" if i % 2 else "leaf")
    cv.rect(108, 41, 109, 46, "fog")
    cv.rect(103, 46, 115, 47, "gold")
    for x in range(101, 118, 4):
        cv.rect(x, 49, x + 1, 62, "gold")
    cv.rect(102, 47, 116, 49, "gold"); cv.rect(100, 62, 118, 64, "topsoil")
    cv.rect(108, 53, 110, 60, "fog"); disc(cv, 108.5, 52, 2, "paper")
    cv.rect(214, 41, 215, 45, "fog"); box(cv, 208, 45, 222, 56, "brick", "ink"); cv.rect(222, 47, 225, 49, "brick"); cv.rect(211, 43, 219, 45, "ink")


def big(cv, cx, y, s, c):
    """A sign's lettering: M and W get five pixels, or they read as N and U."""
    wide = {"M": ("10001", "11011", "10101", "10001", "10001"), "W": ("10001", "10001", "10101", "11011", "10001")}
    x = cx - sum(6 if ch in wide else 4 for ch in s) // 2
    for ch in s:
        if ch in wide:
            for dy, row in enumerate(wide[ch]):
                for dx, bit in enumerate(row):
                    if bit == "1":
                        cv.set(x + dx, y + dy, c)
            x += 6
        else:
            text(cv, x, y, ch, c)
            x += 4


def shop_sign(cv):
    for x in (148, 232):
        cv.rect(x, 41, x + 1, 56, "fog")
    box(cv, 136, 56, 246, 80, "night", "gold")
    cv.rect(138, 58, 244, 59, "deep slate")
    big(cv, 191, 62, "MAGPIE & SONS", "lamp")
    big(cv, 191, 71, "FINE THINGS FOR MOLES", "gold")


def door(cv):
    x0, x1 = DOOR
    box(cv, x0 - 4, 122, x1 + 4, RF, "clay", "fur dark")
    cv.rect(x0 - 3, 123, x1 + 3, 125, "topsoil")
    view_outside(cv, x0, 128, x1, RF, 590)
    for x in (x0 + 15,):                                 # glazing bars
        cv.rect(x, 128, x + 2, RF - 14, "topsoil")
    cv.rect(x0, 154, x1, 156, "topsoil")
    cv.rect(x0, RF - 14, x1, RF, "topsoil"); box(cv, x0 + 4, RF - 11, x1 - 4, RF - 3, "loam", "clay")
    cv.rect(x1 - 6, 160, x1 - 4, 163, "lamp")
    # the bell that tells on you
    cv.rect(x1 + 2, 110, x1 + 8, 111, "ink"); cv.rect(x1 + 4, 111, x1 + 5, 113, "ink")
    cv.rect(x1 + 2, 113, x1 + 7, 117, "gold"); cv.rect(x1 + 1, 117, x1 + 8, 118, "gold"); cv.set(x1 + 3, 114, "lamp"); cv.set(x1 + 4, 118, "ink")
    box(cv, x0 + 4, 104, x0 + 28, 116, "paper", "topsoil"); label(cv, x0 + 16, 108, "OUT", "clay")


def window(cv):
    x0, y0, x1, y1 = WINDOW
    box(cv, x0 - 5, y0 - 6, x1 + 5, y1 + 6, "clay", "fur dark")
    cv.rect(x0 - 4, y0 - 5, x1 + 4, y0 - 4, "topsoil")
    view_outside(cv, x0, y0, x1, y1, 440)
    for i in range(22):                                  # shine on the glass
        cv.set(x0 + 6 + i, y0 + 34 - i, "ice"); cv.set(x0 + 9 + i, y0 + 37 - i, "ice") if i % 3 else None
    cv.rect(x0 + 35, y0, x0 + 37, y1, "topsoil"); cv.rect(x0, y0 + 26, x1, y0 + 28, "topsoil")
    for side, s in ((x0 - 5, 1), (x1 + 4, -1)):          # velvet curtains tied back
        for y in range(y0 - 5, y1 + 2):
            w = 14 - min(10, (y - y0) // 4) if y < y0 + 44 else 4 + (y - y0 - 44) // 3
            for i in range(max(3, w)):
                cv.set(side + i * s, y, "brick" if i % 4 == 1 else "berry")
        cv.rect(min(side, side + 5 * s), y0 + 43, max(side, side + 5 * s) + 1, y0 + 45, "gold")
    cv.rect(x0 - 8, y1 + 6, x1 + 8, y1 + 9, "sand"); cv.rect(x0 - 8, y1 + 9, x1 + 8, y1 + 10, "fur dark")
    # in the sill: a fern, and a sign she means
    box(cv, 108, 147, 122, 156, "brick", "ink")
    for dx, dy in ((0, -8), (-4, -6), (4, -6), (-6, -3), (6, -3), (-2, -9), (2, -10)):
        for k in range(1, 5):
            cv.set(115 + dx * k // 4, 147 + dy * k // 4, "leaf" if k < 3 else "lime")
    box(cv, 55, 146, 97, 156, "paper", "topsoil"); label(cv, 76, 148, "NO REFUNDS", "clay")


def pedestal(cv, cx):
    cv.rect(cx - 15, RF - 4, cx + 16, RF, "stone"); cv.rect(cx - 15, RF - 4, cx + 16, RF - 3, "fog")
    cv.rect(cx - 11, 156, cx + 12, RF - 4, "fog")
    for dx, c in ((-11, "paper"), (-10, "paper"), (-6, "stone"), (-1, "stone"), (4, "stone"), (9, "stone"), (11, "stone")):
        cv.rect(cx + dx, 156, cx + dx + 1, RF - 4, c)
    cv.rect(cx - 14, 151, cx + 15, 156, "fog"); cv.rect(cx - 14, 151, cx + 15, 152, "paper"); cv.rect(cx - 14, 155, cx + 15, 156, "stone")
    cv.rect(cx - 12, 148, cx + 13, 151, "berry"); cv.rect(cx - 12, 148, cx + 13, 149, "brick")
    # a glass dome: outline and shine only, the thing under it is drawn by the page
    for y in range(125, 148):
        w = 13 if y > 135 else int((max(0, 100 - (135 - y) ** 2)) ** 0.5 * 1.3)
        cv.set(cx - w, y, "ice"); cv.set(cx + w, y, "fog")
        if y == 125:
            cv.rect(cx - w, y, cx + w + 1, y + 1, "ice")
    cv.rect(cx - 2, 122, cx + 3, 125, "gold")
    cv.rect(cx - 9, 130, cx - 8, 140, "paper")


def loft(cv):
    x0, y, x1 = LOFT
    shade(cv, x0 + 2, y + 6, x1 - 2, y + 16, 0.7)
    cv.rect(x0, y, x1, y + 2, "sand"); cv.rect(x0, y + 2, x1, y + 5, "topsoil"); cv.rect(x0, y + 5, x1, y + 6, "fur dark")
    for bx in (x0 + 18, x1 - 6):
        for i in range(12):
            cv.rect(bx - i // 2, y + 17 - i, bx - i // 2 + 2, y + 18 - i, "clay")
        cv.rect(bx, y + 6, bx + 3, y + 18, "clay")
    for x in (LADDER_X - 3, LADDER_X + 3):               # the ladder
        cv.rect(x, y - 8, x + 2, RF, "topsoil"); cv.rect(x, y - 8, x + 1, RF, "sand")
    for yy in range(y + 4, RF - 2, 7):
        cv.rect(LADDER_X - 1, yy, LADDER_X + 3, yy + 2, "loam")
    # the hoard: a spoon, a button, a ring, one sock, marbles, coins nobody is allowed to count
    cv.rect(262, y - 12, 264, y, "fog"); disc(cv, 262.5, y - 14, 3, "fog"); cv.set(261, y - 15, "paper")
    disc(cv, 272, y - 4, 4, "brick"); cv.set(271, y - 5, "fur dark"); cv.set(273, y - 3, "fur dark")
    for dx, dy in ((0, 0), (1, -1), (2, -1), (3, 0), (3, 1), (2, 2), (1, 2), (0, 1)):
        cv.set(281 + dx, y - 4 + dy, "lamp")
    cv.set(282, y - 6, "ice"); cv.set(283, y - 6, "paper")
    cv.rect(290, y - 14, 296, y - 3, "leaf"); cv.rect(290, y - 14, 296, y - 12, "paper"); cv.rect(290, y - 9, 296, y - 7, "paper"); cv.rect(292, y - 5, 300, y, "leaf")
    for mx, c in ((303, "sky"), (308, "berry")):
        disc(cv, mx, y - 3, 2.5, c); cv.set(mx - 1, y - 4, "paper")


def freehold(cv):
    """A painting of what is not for sale: a burrow of his own under a hill (no price, on purpose)."""
    box(cv, 322, 58, 374, 108, "gold", "topsoil")
    cv.rect(323, 59, 373, 60, "lamp")
    cv.rect(326, 62, 370, 98, "sky deep")
    cv.dither_v(326, 370, 74, 88, "sky deep", "sky")
    disc(cv, 361, 68, 3, "paper")
    for x in range(326, 370):
        top = 80 + int(((x - 344) / 9) ** 2)
        cv.rect(x, min(98, top), x + 1, 98, "moss")
        if top < 98:
            cv.set(x, top, "leaf")
    disc(cv, 344, 93, 5, "lamp"); disc(cv, 344, 93, 3, "gold"); cv.rect(344, 90, 345, 97, "clay")
    cv.rect(326, 97, 370, 98, "moss")
    cv.rect(352, 76, 355, 82, "clay"); cv.set(354, 73, "fog"); cv.set(355, 71, "fog")
    box(cv, 326, 98, 370, 107, "night", "gold")
    label(cv, 348, 100, "FREEHOLD", "lamp")
    box(cv, 330, 110, 366, 119, "paper", "topsoil"); label(cv, 348, 112, "ONE DAY", "clay")
    cv.rect(347, 52, 349, 58, "fog")


def cellar(cv):
    cv.rect(0, RF, RW, RF + 20, "loam")                  # the boards
    cv.rect(0, RF, RW, RF + 1, "sand"); cv.rect(0, RF + 1, RW, RF + 2, "topsoil")
    for y in range(RF + 8, RF + 20, 7):
        cv.rect(0, y, RW, y + 1, "clay")
    for y0 in range(RF + 2, RF + 20, 7):
        for x in range((y0 * 5) % 41, RW, 47):
            cv.rect(x, y0, x + 1, min(RF + 20, y0 + 6), "clay")
    cv.rect(0, RF + 20, RW, RF + 23, "fur dark")
    cv.rect(0, RF + 23, RW, RH, "ink")
    for x in range(10, RW, 37):
        y = RF + 28 + (x * 7) % 20
        disc(cv, x, y, 2 + x % 3, "night"); cv.set(x - 1, y - 1, "deep slate")
    for x, y in ((64, 214), (65, 213), (66, 213), (67, 214), (68, 215), (69, 215), (70, 214)):
        cv.set(x, y, "nose pink"); cv.set(x, y + 1, "nose pink")
    disc(cv, 286, 220, 4, "gold"); cv.set(285, 218, "lamp"); label(cv, 286, 218, "1", "topsoil")     # a coin that fell through


def room():
    cv = Canvas(RW, RH, "ink")
    walls(cv)
    ceiling(cv)
    # a runner from the door to the counter
    for x in (150, 230, 334):
        lamp(cv, x if x != 334 else 290, 41, 84 if x != 334 else 62)
    for lx, ly in ((150, 98), (230, 98), (290, 76)):
        glow(cv, lx, ly, 34, 0.8)
    shop_sign(cv)
    door(cv)
    window(cv)
    freehold(cv)
    loft(cv)
    for cx in PEDESTALS:
        pedestal(cv, cx)
    # an umbrella stand by the door, and a cuckoo clock that is wrong
    box(cv, 130, 96, 146, 114, "clay", "fur dark")
    for i in range(6):
        cv.rect(131 + i, 95 - i, 145 - i, 96 - i, "berry")
    disc(cv, 138, 104, 4, "paper"); cv.rect(138, 101, 139, 105, "ink"); cv.rect(138, 104, 141, 105, "ink")
    cv.rect(134, 114, 135, 126, "gold"); cv.rect(133, 126, 136, 129, "gold"); cv.rect(141, 114, 142, 120, "gold"); cv.rect(140, 120, 143, 123, "gold")
    cellar(cv)
    cv.rect(46, RF, 366, RF + 1, "brick")
    for x in range(48, 366, 8):
        cv.rect(x, RF + 1, x + 4, RF + 2, "berry")
    shade(cv, 0, 41, 6, RF, 0.6); shade(cv, RW - 6, 41, RW, RF, 0.6)
    return cv


def counter():
    """Drawn over Mrs. Magpie, so she stands behind it."""
    cv = Canvas(RW, RH, None)
    x0, x1 = COUNTER
    cv.rect(x0, 162, x1, RF, "loam")
    cv.rect(x0 - 3, 157, x1 + 2, 160, "sand"); cv.rect(x0 - 3, 160, x1 + 2, 163, "topsoil"); cv.rect(x0 - 3, 163, x1 + 2, 164, "fur dark")
    for x in range(x0 + 4, x1 - 16, 36):
        box(cv, x, 167, x + 30, RF - 3, "loam", "clay")
    cv.rect(x0, RF - 2, x1, RF, "fur dark")
    # the till, a bell for service that nobody rings twice
    box(cv, 358, 143, 374, 157, "gold", "topsoil"); box(cv, 361, 146, 371, 151, "night", "topsoil"); cv.rect(359, 144, 373, 145, "lamp")
    cv.rect(323, 154, 329, 157, "fog"); cv.rect(325, 152, 327, 154, "fog"); cv.set(324, 154, "paper")
    return cv


def beams():
    """Sunlight through the window and the door, laid over the room by day."""
    img = Image.new("RGBA", (RW, RH), (0, 0, 0, 0))
    px = img.load()
    x0, y0, x1, y1 = WINDOW
    for a, b, top, alpha in ((x0 + 2, x0 + 33, y0 + 4, 46), (x0 + 39, x1 - 2, y0 + 4, 40), (12, 26, 132, 26)):
        for y in range(top, RF + 2):
            lean = (y - top) * 0.55
            for x in range(int(a + lean), int(b + lean)):
                if 0 <= x < RW:
                    px[x, y] = (*C["lamp"], alpha if y < RF else alpha + 40)
    return img


def magpie():
    """Mrs. Magpie, facing left: black hood, white front, a blue sheen on the wing, pearls, a tiny hat."""
    frames = []
    for blink in (False, True):
        g = lit_blobs([(13, 21, 7.5, 9), (11, 10, 6, 6)], ["ink", "night", "deep slate"], 24, 32)

        def put(x0, y0, x1, y1, c):
            for y in range(y0, y1):
                for x in range(x0, x1):
                    g[y][x] = c
        for y in range(16, 29):                          # white front
            for x in range(6, 14):
                if ((x - 9.5) / 3.8) ** 2 + ((y - 22) / 6.5) ** 2 < 1:
                    g[y][x] = "paper" if x < 11 else "fog"
        for i in range(7):                               # wing and long tail
            put(14 + i // 2, 18 + i, 20 + i // 3, 19 + i, "sky deep")
        put(15, 19, 18, 20, "sky")
        for i in range(8):
            put(17 + i // 2, 25 + i // 2, 21 + i // 2, 26 + i // 2, "night")
        put(2, 10, 6, 11, "gold"); put(3, 11, 6, 12, "topsoil"); put(1, 10, 2, 11, "gold")   # beak
        if blink:
            put(8, 9, 11, 10, "stone")
        else:
            put(8, 8, 11, 11, "paper"); put(8, 9, 10, 10, "ink")
        for x, y in [(7, 15), (9, 16), (11, 16), (13, 15)]:   # pearls
            g[y][x] = "paper"
        put(8, 3, 16, 5, "berry"); put(10, 1, 14, 3, "berry"); put(15, 0, 17, 3, "gold")     # hat and feather
        put(9, 29, 11, 32, "topsoil"); put(14, 29, 16, 32, "topsoil")
        frames.append(outline(g))
    return frames


def jar(level):
    """level 0..4. A glass jar with a lid slot; the coins heap up inside."""
    cv = Canvas(18, 24, None)
    cv.rect(4, 0, 14, 3, "clay"); cv.rect(4, 0, 14, 1, "topsoil"); cv.rect(7, 1, 11, 2, "ink")
    box(cv, 1, 3, 17, 24, "sky deep", "fog")
    for x, y in ((1, 3), (16, 3), (1, 23), (16, 23)):
        cv.px[y][x] = None
    top = 22 - level * 4 - (1 if level else 0)
    for y in range(top + 1, 23):
        for x in range(2, 16):
            cv.set(x, y, "topsoil" if (y % 3 == 0 and (x + y) % 2) else "lamp" if (x * 3 + y * 5) % 11 == 0 else "gold")
    if level:
        for x in range(3, 15):
            if x % 4 < 2:
                cv.set(x, top, "gold")
    cv.rect(3, 6, 4, 18, "ice")
    return cv


def items():
    """The goods, one 16x12 frame each, standing on the bottom row: hat, spectacles, plaque."""
    out = []
    for draw, lift in ((top_hat, 0), (spectacles, 1), (plaque, 0)):
        cv = Canvas(16, 12, None)
        draw(cv, 8, 12 + lift if draw is spectacles else 12)
        out.append(cv)
    return out


def rgba(rows):
    img = Image.new("RGBA", (len(rows[0]), len(rows)))
    img.putdata([(*C[c], 255) if c else (0, 0, 0, 0) for row in rows for c in row])
    return img


def strip(frames):
    out = Image.new("RGBA", (sum(f.width for f in frames), frames[0].height))
    x = 0
    for f in frames:
        out.paste(f, (x, 0))
        x += f.width
    return out


def sprite(sheet, name, flip=False):
    d = os.path.join(ROOT, "design", "sprites")
    with open(os.path.join(d, f"{sheet}.json")) as f:
        r = json.load(f)["frames"][name]["frame"]
    img = Image.open(os.path.join(d, f"{sheet}.png")).convert("RGBA").crop((r["x"], r["y"], r["x"] + r["w"], r["y"] + r["h"]))
    return img.transpose(Image.FLIP_LEFT_RIGHT) if flip else img


def stand(scene, img, cx, floor):
    """Put a sprite's lowest drawn pixel on the floor."""
    scene.alpha_composite(img, (cx - img.width // 2, floor - img.getbbox()[3]))


def preview(path, imgs):
    """The shopfront on the street and the room, with a sample state (jar 1308 of 2000, wishing for the hat)."""
    fr, rm, count, light, mags, jars, goods = imgs

    def tag(img, cx, y, txt, c="ink"):
        cv = Canvas(img.width, img.height, None)
        box(cv, cx - text_w(txt) // 2 - 3, y - 2, cx + (text_w(txt) + 1) // 2 + 3, y + 7, "paper")
        label(cv, cx, y, txt, c)
        img.alpha_composite(rgba(cv.px))
    s = rm.copy()
    for good, cx, price in zip(goods, PEDESTALS, ("2000", "6000", "15000")):
        s.alpha_composite(good, (cx - 8, 148 - 12))
        tag(s, cx, 165, price)
    s.alpha_composite(mags[0], MAGPIE_AT)
    s.alpha_composite(count)
    s.alpha_composite(jars[2], JAR_AT)
    tag(s, *LABEL_AT, "1308/2000")
    stand(s, sprite("mortimer", "idle_0"), 122, RF)
    stand(s, sprite("traders", "bram_idle_0", True), 214, RF)
    stand(s, sprite("visitor", "visitor_idle_0"), 52, RF)
    s.alpha_composite(light)
    s.convert("RGB").resize((RW * 4, RH * 4), Image.NEAREST).save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    fr, rm, count, light = rgba(front().px), rgba(room().px), rgba(counter().px), beams()
    mags = [rgba(g) for g in magpie()]
    jars = [rgba(jar(i).px) for i in range(5)]
    goods = [rgba(g.px) for g in items()]
    for name, img in (("front", fr), ("room", rm), ("counter", count), ("beams", light), ("magpie", strip(mags)),
                      ("jar", strip(jars)), ("items", strip(goods))):
        img.save(os.path.join(OUT, f"{name}.png"))
    with open(os.path.join(OUT, "shop.json"), "w") as f:
        json.dump({"items": ["hat", "spectacles", "plaque"], "item_frame": [16, 12],
                   "front": {"x": FRONT_X, "w": FRONT_W, "door_x": FRONT_X + 52, "slots": [11, 23, 34], "shelf_y": 51, "price_y": 54},
                   "room": {"w": RW, "h": RH, "floor_y": RF, "slots": list(PEDESTALS), "shelf_y": 148, "price_y": 165,
                            "magpie": list(MAGPIE_AT), "jar": list(JAR_AT), "jar_frame": [18, 24], "label": list(LABEL_AT)}}, f, indent=2)
        f.write("\n")
    if a.preview:
        preview(a.preview, (fr, rm, count, light, mags, jars, goods))
    print("OK")


if __name__ == "__main__":
    main()
