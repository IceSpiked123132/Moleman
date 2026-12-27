"""Mortimer's moves: what he does with his paws, his little habits, and the breaks he takes while working.

Usage:  python design/tools/make_mortimer_moves.py [--out design/sprites]
Same mole, palette and light as make_mortimer_sprites.py (32x32, facing right, feet on row 31).
Writes: moves.png (sheet), moves.json (Phaser atlas + animations + where the hat sits + how high each move reaches), moves-preview.png, moves-preview.gif

A move is a few drawn frames and a sequence of them, so a look can be held and a tap can repeat.
"""
import argparse
import json
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(__file__))
from make_style_board import C, HEX, font, lit_blobs, outline  # noqa: E402
import make_mortimer_sprites as M  # noqa: E402
from make_mortimer_sprites import FH, FW, flat, grid_to_rgba, over, prop, rect, coin  # noqa: E402

FUR = ["fur dark", "fur", "fur light"]
HATS = []  # one entry per drawn mole: where his head is, against the neutral pose. None = no room for a hat


def mole(hat=True, **k):
    HATS.append(list(k.get("head", (0, 0))) if hat else None)
    return M.mole(**k)


def stamp(g, by_colour, dx=0, dy=0):
    """Paint loose pixels on top."""
    return over(g, flat({c: [(x + dx, y + dy) for x, y in pts] for c, pts in by_colour.items()}))


def thing(by_colour, dx=0, dy=0):
    """A small outlined prop, moved."""
    return prop({c: [(x + dx, y + dy) for x, y in pts] for c, pts in by_colour.items()})


def mirror(pts):
    return [(31 - x, y) for x, y in pts]


# ------------------------------------------------------------------ seen from the front, and from behind
def front(lean=0, lift=0, eye="open", brow=0, mouth="flat", paws="belly", feet=(0, 0), ry=8.0):
    """He turns to face you. lean moves the head sideways, lift the whole of him."""
    HATS.append([lean - 4, lift - 5])
    hx, hy = lean, lift
    g = lit_blobs([(16 + lean * 0.4, 30.5 - ry + lift, 9, ry), (16 + hx, 16 + hy, 7.4, 6.2), (16 + hx, 19 + hy, 3.4, 2.4)], FUR, FW, FH)
    ear = [(10, 10), (11, 10), (9, 11), (10, 11)]
    g = stamp(g, {"fur": ear + mirror(ear), "fur light": [(10, 10)]}, hx, hy)
    foot = [(9, 30), (10, 30), (11, 30), (10, 29), (11, 29)]
    g = stamp(g, {"nose pink": [(x, y + feet[0]) for x, y in foot] + [(x, y + feet[1]) for x, y in mirror(foot)]})
    left = {"belly": [(10, 25), (11, 25), (12, 25), (11, 26), (12, 26), (13, 26)],
            "up": [(5, 15), (6, 15), (5, 14), (7, 14), (6, 16), (7, 16)],
            "hip": [(6, 25), (7, 25), (7, 26), (8, 26)]}
    a, b = (paws, paws) if isinstance(paws, str) else paws
    arms = left[a] + mirror(left[b])
    g = stamp(g, {"nose pink": arms}, 0, lift)
    g = outline(g)
    if a == "up":
        g = under_arm(g, 8, lift)
    if b == "up":
        g = under_arm(g, 23, lift)
    g = stamp(g, {"nose pink": arms, "paper": [left[a][0]]}, 0, lift)
    # face: two round lenses, a bridge, the pink snout
    ring = [(12, 13), (13, 13), (11, 14), (11, 15), (14, 14), (14, 15), (12, 16), (13, 16)]
    face = {"gold": ring + mirror(ring) + [(15, 14), (16, 14)],
            "fur light": [(13, 14), (12, 15), (13, 15)] + mirror([(12, 14), (13, 14), (12, 15), (13, 15)]),
            "paper": [(12, 14), (17, 14)]}
    g = stamp(g, face, hx, hy)
    look = {"open": [(13, 15), (18, 15)], "side": [(12, 15), (17, 15)], "up": [(13, 14), (18, 14)]}
    if eye == "closed":
        g = stamp(g, {"fur": [(12, 14), (13, 14), (17, 14), (18, 14)], "ink": [(12, 15), (13, 15), (17, 15), (18, 15)]}, hx, hy)
    elif eye == "happy":
        g = stamp(g, {"fur light": [(12, 14), (17, 14)], "ink": [(12, 15), (13, 14), (18, 14), (19, 15)]}, hx, hy)
    else:
        g = stamp(g, {"ink": look[eye]}, hx, hy)
    g = stamp(g, {"fur light": [(11, 11 + (brow > 1)), (12, 11), (13, 11 + (brow > 1)), (18, 11 - brow), (19, 11 - brow), (20, 11 - (brow > 0))]}, hx, hy)
    g = stamp(g, {"nose pink": [(15, 18), (16, 18), (14, 18), (17, 18), (15, 19), (16, 19)], "paper": [(14, 18)], "berry": [(17, 18), (16, 19)]}, hx, hy)
    m = {"flat": {"ink": [(15, 21), (16, 21)]}, "smirk": {"ink": [(14, 21), (15, 21), (16, 21), (17, 20)]},
         "open": {"ink": [(14, 21), (17, 21), (15, 22), (16, 22)], "berry": [(15, 21), (16, 21)]}}
    return stamp(g, m[mouth], hx, hy)


def under_arm(g, x, lift):
    """A short sleeve of fur between a raised paw and the shoulder."""
    pts = [(x, 17 + lift), (x, 18 + lift), (x, 19 + lift)] + [((x + 1 if x < 16 else x - 1), y + lift) for y in (18, 19, 20)]
    return stamp(g, {"fur": pts})


def climb():
    """From behind: hand over hand, backside swaying, a stub of a tail."""
    out = []
    for i in range(4):
        reach = (0, 1, 0, -1)[i]            # which side reaches up
        sway = (0, 1, 0, -1)[i]
        HATS.append([-4 + sway, -11])
        g = lit_blobs([(16 - sway * 0.5, 20.5, 8, 8.5), (16 + sway * 0.5, 11, 6.2, 5.6)], FUR, FW, FH)
        ear = [(10, 7), (11, 7), (10, 6)]
        g = stamp(g, {"fur": ear + mirror(ear), "fur light": [(10, 7)]}, sway)
        ly, ry = 8 - 3 * reach, 8 + 3 * reach
        arm = lambda x, y, s: [(x, y + 3), (x + s, y + 4), (x, y + 4), (x + s, y + 5), (x + 2 * s, y + 6)]
        g = stamp(g, {"fur": arm(7, ly, 1) + arm(24, ry, -1)})
        paw = lambda x, y, s: [(x, y), (x, y + 1), (x + s, y), (x + s, y + 1), (x - s, y), (x, y + 2), (x + s, y + 2)]
        lf, rf = 29 - max(0, -reach) * 2, 29 - max(0, reach) * 2
        foot = lambda x, y, s: [(x, y), (x + s, y), (x + 2 * s, y), (x, y + 1), (x + s, y + 1)]
        pink = paw(7, ly, 1) + paw(24, ry, -1) + foot(9, lf, 1) + foot(22, rf, -1)
        g = outline(stamp(g, {"nose pink": pink}))
        g = stamp(g, {"nose pink": pink, "paper": [(7, ly), (23, ry)]})
        # the tail, and the arms of the spectacles hooked behind his ears
        g = stamp(g, {"nose pink": [(15 - sway, 26), (16 - sway, 26), (16 - sway * 2, 27)], "berry": [(15 - sway * 2, 28)],
                      "gold": [(10 + sway, 10), (21 + sway, 10)]})
        out.append(g)
    return out


def hop():
    up = mole(body=(0, -1), head=(1, -2), ear="flat", brow="up", mouth="o", claws=[(25, 22), (26, 22), (27, 21), (26, 23), (27, 23)],
              foot=(-3, -1), squash=0.6, body_ry=6.4)
    down = mole(body=(0, -1), head=(0, -1), ear="perk", eye="wide", mouth="open", claws=[(24, 26), (25, 26), (25, 27), (26, 27)], foot=(1, -1), body_ry=7.4)
    return [up, down]


# ------------------------------------------------------------------ what he does
def book(turn=0):
    """A real book, held up: berry cover away from him, pages towards him."""
    cover = [(x + (28 - y) // 5, y) for y in range(20, 29) for x in range(26, 30)]
    page = [(x + (28 - y) // 5, y) for y in range(20, 29) for x in (24, 25)]
    b = prop({"berry": cover, "paper": page})
    b = stamp(b, {"brick": [(26 + (28 - y) // 5, y) for y in range(20, 29)], "gold": [(28, 22), (29, 22), (28, 23), (27, 26), (28, 26)],
                  "fog": [(25, 21), (25, 23), (25, 25), (24, 27)]})
    if turn:
        b = over(b, thing({"paper": [(22, 19), (23, 18), (24, 17), (25, 17), (23, 19), (24, 18)]}, turn - 1, 0))
    return b


def read():
    paw = [(23, 27), (24, 27), (25, 27), (24, 28), (23, 26)]
    pose = [dict(eye="down", brow="flat", mouth="flat"), dict(eye="open", brow="flat", mouth="flat"),
            dict(eye="down", brow="flat", mouth="flat"), dict(eye="wide", brow="up", mouth="o")]
    out = []
    for i, p in enumerate(pose):
        g = over(mole(body=(-3, 0), head=(-3, 1 if i != 3 else -1), claws=[], **p), book(1 if i == 2 else 0))
        out.append(stamp(g, {"nose pink": [(23, 19), (22, 20), (23, 20)] if i == 2 else paw, "paper": paw[:1] if i != 2 else []}))
    return out


def letter():
    out = []
    paw = [(22, 26), (22, 27), (23, 27), (23, 28)]
    # the envelope and its seal
    env = thing({"paper": rect(23, 21, 31, 27)})
    env = stamp(env, {"fog": [(24, 22), (25, 23), (29, 22), (28, 23)], "berry": [(26, 24), (27, 24), (26, 25), (27, 25)], "brick": [(26, 24)]})
    g = over(mole(body=(-3, 0), head=(-3, 1), eye="wide", brow="up", mouth="o", claws=[]), env)
    out.append(stamp(g, {"nose pink": paw}))
    # out comes the letter
    sheet = thing({"paper": rect(24, 15, 30, 23)})
    sheet = stamp(sheet, {"fog": rect(25, 17, 29, 18) + rect(25, 19, 28, 20)})
    g = over(mole(body=(-3, 0), head=(-3, 0), eye="open", brow="focus", mouth="flat", claws=[]), over(sheet, env))
    out.append(stamp(g, {"nose pink": paw + [(23, 17), (23, 18), (24, 18)]}))
    # reading it, then what it does to him
    page = thing({"paper": rect(24, 17, 31, 28)})
    page = stamp(page, {"fog": rect(25, 19, 30, 20) + rect(25, 21, 29, 22) + rect(25, 23, 30, 24), "berry": [(28, 26), (29, 26)]})
    for k in (dict(head=(-3, 1), eye="down", brow="focus", mouth="flat"), dict(head=(-3, 1), eye="open", brow="up", mouth="flat")):
        out.append(stamp(over(mole(body=(-3, 0), claws=[], **k), page), {"nose pink": paw}))
    g = over(mole(body=(-3, 0), head=(-4, -1), eye="happy", brow="up", mouth="smile", ear="perk", claws=[], body_ry=7.4), page)
    out.append(stamp(g, {"nose pink": paw + [(17, 21)], "berry": [(24, 11), (26, 11), (24, 12), (25, 12), (26, 12), (25, 13)], "brick": [(24, 11)]}))
    return out


def rod(bend):
    """From his paw up to the tip, then the line straight down past the edge."""
    pole = [(21, 25), (22, 24), (23, 23), (24, 21), (25, 20), (26, 18), (27, 17), (28, 15 + bend // 2), (29, 13 + bend), (30, 12 + bend * 2)]
    g = stamp(prop({"topsoil": pole}), {"sand": pole[:4]})
    return stamp(g, {"paper": [(31, y) for y in range(13 + bend * 2, 32)]})


def fish():
    out = []
    for i, (bend, eye, brow, mouth, hy) in enumerate([(0, "half", "flat", "smile", 1), (0, "closed", "flat", "smile", 2), (1, "wide", "up", "o", -1)]):
        g = mole(body=(-4, 0), squash=-1.5, head=(-5, hy), eye=eye, brow=brow, mouth=mouth, ear="perk" if i == 2 else "up", claws=[], body_ry=7 + 0.3 * (i == 1))
        g = over(g, rod(bend))
        g = stamp(g, {"nose pink": [(20, 25), (21, 25), (21, 26), (22, 25), (22, 26)]})
        if i == 2:
            g = over(g, thing({"brick": [(24, 5), (24, 6), (24, 7), (24, 8), (24, 10)]}))
        out.append(g)
    return out


def haul():
    out = []
    for i in range(2):
        g = mole(body=(-4 - i, 0), head=(-6 - i, -1 + i), eye="closed", brow="focus", mouth="flat", ear="flat", claws=[], squash=-1.5 - i)
        pole = [(18 - i, 25), (19 - i, 24), (20 - i, 23), (21 - i, 21), (22, 20), (23, 19), (25, 18), (26, 18), (27, 18 + i), (28, 19 + i), (29, 20 + i), (30, 22 + i)]
        g = stamp(over(g, prop({"topsoil": pole + [(24, 18)]})), {"sand": pole[:4], "paper": [(31, y) for y in range(23 + i, 32)]})
        g = stamp(g, {"nose pink": [(17 - i, 25), (18 - i, 25), (18 - i, 26), (19 - i, 24), (19 - i, 25)], "ice": [(28, 29 - i), (30, 27 - i * 2), (26, 30)],
                      "paper": [(12, 13), (10, 12)] if i else [(13, 12)]})
        out.append(g)
    return out


BONE = {"paper": rect(18, 10, 28, 12) + [(17, 8), (18, 8), (17, 9), (18, 9), (17, 12), (18, 12), (17, 13), (18, 13), (16, 9), (16, 12),
                                       (28, 8), (27, 8), (28, 9), (27, 9), (28, 12), (27, 12), (28, 13), (27, 13), (29, 9), (29, 12)],
        }
BONE_SHADE = {"fog": rect(19, 11, 27, 12) + [(18, 13), (28, 13), (29, 12)]}


def bone(dx, dy):
    return stamp(thing(BONE, dx, dy), BONE_SHADE, dx, dy)


def set_bone():
    out = []
    for i in range(2):  # it weighs more than he does
        paws = [(18, 14 + i), (18, 15 + i), (19, 15 + i), (26, 14 + i), (26, 15 + i), (25, 15 + i)]
        g = over(mole(hat=False, body=(0, i), head=(0, 1 + i), brow="up", mouth="o", eye="wide" if i else "open", claws=paws, body_ry=6.8), bone(0, i))
        out.append(stamp(g, {"nose pink": paws}))
    for i in range(2):  # push, and tap it home
        paws = [(25, 17 + i), (26, 17 + i), (25, 18 + i), (26, 18 + i)]
        g = mole(hat=False, body=(0, 0), head=(0, -1 + i), ear="flat", eye="closed" if i else "open", brow="focus", mouth="flat", claws=[], body_ry=7.6, foot=(-1, 0))
        up = prop({"paper": rect(28, 9, 30, 20) + rect(27, 8, 29, 10) + rect(29, 8, 31, 10) + rect(27, 19, 31, 21)})
        g = over(g, stamp(up, {"fog": rect(29, 11, 30, 19)}))
        g = stamp(g, {"nose pink": paws + [(27, 18 + i)]})
        if i:
            g = stamp(g, {"sand": [(25, 9), (24, 7), (31, 6)], "paper": [(26, 6), (31, 22)]})
        out.append(g)
    # steps back; paws dusted, chin up
    g = mole(body=(-2, 0), head=(-2, -1), eye="half", brow="smug", mouth="smile", ear="perk", claws=[(21, 24), (22, 24), (22, 25), (23, 25), (24, 24)], body_ry=7.4)
    out.append(stamp(g, {"sand": [(25, 22), (26, 26), (23, 21)], "lamp": [(28, 9), (27, 10), (28, 10), (29, 10), (28, 11)]}))
    return out


def haggle():
    a = mole(body=(-1, 0), head=(0, -1), brow="up", mouth="open", claws=[(25, 25), (26, 24), (27, 24), (28, 23), (26, 25), (27, 25)])
    b = mole(body=(-1, 0), head=(0, 0), brow="focus", mouth="flat", claws=[(23, 26), (24, 26), (25, 26), (24, 27), (25, 27)])
    c = mole(body=(-1, 0), head=(-1, -2), eye="closed", brow="smug", mouth="frown", ear="flat", claws=[(20, 26), (21, 26), (22, 26), (21, 27), (22, 27)], body_ry=7.4)
    d = mole(body=(-1, 0), head=(-1, 0), eye="half", brow="up", mouth="smile", claws=[(24, 25), (25, 25), (25, 24), (26, 25)])
    d = over(d, thing({"gold": rect(26, 21, 29, 24), "lamp": [(26, 21), (27, 21)], "topsoil": [(28, 23)]}))
    # his price, in a bubble
    say = prop({"paper": rect(17, 3, 31, 10) + [(26, 10), (27, 10), (27, 11)]})
    a = over(a, stamp(say, {"gold": rect(19, 5, 21, 8) + rect(23, 5, 25, 8) + rect(27, 5, 29, 8), "topsoil": [(20, 7), (24, 7), (28, 7)]}))
    return [a, b, c, d]


def star(x, y):
    return {"lamp": [(x, y - 1), (x - 1, y), (x, y), (x + 1, y), (x, y + 1)], "paper": [(x, y)]}


def bonk():
    g = mole(hat=False, body=(0, 1), body_ry=5.6, head=(0, 4), ear="flat", eye="closed", brow="sad", mouth="o", squash=1.0, claws=[(23, 30), (24, 30), (25, 30)])
    rock = prop({"stone": rect(17, 8, 25, 14) + rect(18, 7, 24, 8) + rect(18, 14, 24, 15), "fog": rect(18, 8, 22, 10) + [(18, 10)], "deep slate": rect(23, 11, 25, 14) + rect(20, 14, 24, 15)})
    out = [stamp(over(g, rock), {"lamp": [(14, 14), (13, 13), (28, 14), (29, 13)], "sand": [(12, 18), (30, 17)]})]
    ring = [[(15, 12), (21, 14), (27, 11)], [(17, 10), (24, 14), (25, 9)], [(20, 9), (27, 13), (15, 13)]]
    for i in range(3):
        lean = (0, 1, -1)[i]
        g = mole(hat=False, body=(0, 1), body_ry=6.2, head=(lean, 3), ear="flat", eye="open", brow="sad", mouth="o" if i else "open", squash=0.4,
                 claws=[(23, 29), (24, 29), (24, 30), (25, 30)])
        g = stamp(g, {"fur light": [(22, 20)], "ink": [(21, 19), (23, 19), (22, 20), (21, 20)] if i % 2 else [(22, 19), (23, 20), (21, 20), (22, 20)]}, lean, 3)
        for k, (x, y) in enumerate(ring[i]):
            g = over(g, prop(star(x, y)))
        out.append(g)
    return out


GEMS = {
    "crystal": {"ice": [(3, 0), (2, 1), (3, 1), (2, 2), (3, 2), (2, 3), (3, 3), (2, 4), (3, 4), (0, 3), (0, 4), (1, 4), (1, 3)],
                "sky": [(4, 1), (4, 2), (4, 3), (4, 4), (5, 3), (5, 4), (1, 5), (2, 5), (3, 5), (4, 5)], "paper": [(3, 1), (2, 2), (0, 3)]},
    "fossil": {"sand": [(1, 0), (2, 0), (3, 0), (4, 0), (0, 1), (5, 1), (0, 2), (2, 2), (3, 2), (5, 2), (0, 3), (3, 3), (5, 3), (0, 4), (5, 4), (1, 5), (2, 5), (3, 5), (4, 5)],
               "topsoil": [(1, 1), (2, 1), (3, 1), (4, 1), (1, 2), (4, 2), (1, 3), (2, 3), (4, 3), (1, 4), (2, 4), (3, 4), (4, 4)], "paper": [(1, 0), (0, 1)]},
    "jewel": {"brick": [(1, 1), (2, 1), (3, 1), (4, 1), (0, 2), (1, 2), (2, 2), (3, 2), (1, 3), (2, 3)],
              "berry": [(4, 2), (5, 2), (3, 3), (4, 3), (2, 4), (3, 4), (3, 5), (2, 5)], "paper": [(1, 1), (1, 2)], "nose pink": [(2, 1), (3, 1)]},
}


def treasure(kind):
    def frames():
        gem = lambda x, y: thing(GEMS[kind], x, y)
        g = mole(body=(0, 0), head=(0, 2), eye="wide", brow="up", mouth="o", claws=[])
        out = [stamp(over(g, gem(25, 24)), {"nose pink": [(24, 28), (24, 29), (25, 30), (26, 30), (31, 29), (30, 30)]})]
        for i, (lift, eye, m) in enumerate([(0, "wide", "open"), (-1, "happy", "open"), (0, "happy", "smile")]):
            y = 5 + lift
            paws = [(17, y + 6), (18, y + 6), (18, y + 7), (25, y + 6), (26, y + 6), (25, y + 7)]
            g = mole(hat=False, body=(0, 0), head=(0, lift), ear="perk", eye=eye, brow="up", mouth=m, claws=paws, body_ry=7.4, foot=(0, 0))
            g = stamp(over(g, gem(19, y)), {"nose pink": paws})
            rays = [{}, {"lamp": [(14, 4), (13, 3), (15, 4), (14, 5), (14, 3), (29, 9), (30, 2)]},
                    {"lamp": [(29, 5), (28, 5), (30, 5), (29, 4), (29, 6), (13, 8), (16, 1)]}][i]
            out.append(stamp(g, rays))
        return out
    return frames


def gaze():
    """Nose against the glass. The glass fogs up; he does not notice."""
    out = []
    for i in range(4):
        g = mole(body=(0, 0), head=(1, 0 if i < 3 else 2), ear="perk" if i < 3 else "flat", eye="wide" if i < 3 else "closed", brow="up" if i < 3 else "sad",
                 mouth="o" if i in (1, 2) else "flat", claws=[(27, 25), (28, 25), (28, 26), (29, 25), (29, 24)], body_ry=7.2)
        fogs = [[], [(30, 23), (31, 22), (31, 24)], [(30, 22), (31, 21), (31, 22), (30, 24), (31, 23), (31, 25), (30, 20), (30, 25)], [(31, 22), (31, 24), (30, 21)]][i]
        out.append(stamp(g, {"paper": fogs[::2], "ice": fogs[1::2]}))
    return out


# ------------------------------------------------------------------ his habits, when nothing is going on
def blink():
    return [mole(eye="closed"), mole(eye="open", brow="up")]


def lens(x, y, gleam=False):
    ring = [(x + 1, y), (x + 2, y), (x, y + 1), (x + 3, y + 1), (x, y + 2), (x + 3, y + 2), (x + 1, y + 3), (x + 2, y + 3)]
    g = prop({"gold": ring, "ice": [(x + 1, y + 1), (x + 2, y + 1), (x + 1, y + 2), (x + 2, y + 2)], "paper": [(x + 1, y + 1)]})
    g = over(g, flat({"gold": [(x - 1, y + 1), (x - 2, y + 2)]}))
    return stamp(g, {"lamp": [(x + 5, y - 2), (x + 5, y - 3), (x + 5, y - 1), (x + 4, y - 2), (x + 6, y - 2)], "paper": [(x + 5, y - 2)]}) if gleam else g


def polish():
    out = []
    paw = lambda x, y: {"nose pink": [(x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1), (x - 1, y + 1)]}
    base = dict(body=(-2, 0), specs=False, claws=[])
    g = over(mole(head=(-2, 0), eye="open", brow="focus", mouth="flat", **base), lens(26, 24))
    out.append(stamp(g, paw(25, 28)))
    g = over(mole(head=(-1, 2), eye="closed", brow="up", mouth="o", **base), lens(27, 26))                         # hhhh
    out.append(stamp(g, {**paw(26, 30), "paper": [(28, 24), (30, 24)], "fog": [(29, 23), (31, 23)]}))
    for i in range(2):                                                                             # rub, rub
        g = over(mole(head=(-2, 1), eye="down", brow="focus", mouth="flat", **base), lens(25, 25))
        rag = {"brick": [(26 + i, 25 + i), (27 + i, 25 + i), (26 + i, 26 + i), (27 + i, 26 + i), (28 + i, 27 + i), (27 + i, 27 + i)], "berry": [(26 + i, 27 + i), (28 + i, 26 + i)]}
        out.append(stamp(g, {**rag, "nose pink": [(24, 28), (25, 29), (24, 29), (28 + i, 24 + i), (29 + i, 24 + i), (29 + i, 25 + i)]}))
    g = over(mole(head=(-2, -1), eye="open", brow="up", mouth="flat", **base), lens(26, 15, True))                  # up to the light
    out.append(stamp(g, {"nose pink": [(25, 19), (26, 20), (25, 20), (26, 19), (24, 21), (24, 20)]}))
    out.append(stamp(mole(body=(-1, 0), head=(-1, -1), eye="half", brow="smug", mouth="smile", ear="perk", claws=[(24, 24), (25, 23), (25, 24), (26, 23)], body_ry=7.4),
                     {"paper": [(20, 18), (22, 18), (21, 18)]}))
    return out


def scratch():
    out = []
    for i in range(2):  # the hind foot does the work, the face enjoys it
        g = mole(body=(0, 1), body_ry=6.6, head=(-1, 2), ear="flat", eye="closed" if i else "half", brow="up", mouth="open" if i else "smile", squash=0.2, foot=(-1, 0),
                 claws=[(23, 29), (24, 29), (24, 30), (25, 30)])
        leg = [(8, 25), (9, 25), (9, 24), (10, 24), (10, 23), (11, 23), (11, 22), (12, 22), (12, 21), (13, 21), (8, 24), (9, 23), (10, 22), (13, 20 - i), (12, 20 - i)]
        toes = [(x + i, y - i) for x, y in ((13, 18), (14, 18), (15, 18), (13, 19), (14, 19), (15, 17), (13, 17))]
        g = over(g, prop({"fur": leg, "fur light": leg[:1] + leg[2:3] + leg[4:5], "nose pink": toes}))
        g = stamp(g, {"fur light": [(10 + 2 * i, 14), (17 - i, 12)], "fur": [(12, 12 + i)]})
        out.append(g)
    out.append(stamp(mole(body=(0, 1), body_ry=6.4, head=(-1, 3), ear="flat", eye="closed", brow="up", mouth="smile", squash=0.6),
                     {"fur light": [(10, 27)], "fog": [(29, 19), (30, 18), (31, 18)]}))
    return out


def yawn():
    a = mole(head=(0, 1), eye="half", brow="up", mouth="o")
    b = stamp(mole(head=(-1, -1), eye="closed", brow="up", mouth="open", ear="flat", claws=[(24, 24), (25, 24), (25, 23), (26, 24)]), {"ink": [(24, 24), (23, 23)], "berry": [(24, 23)]}, -1, -1)
    # the big one: head back, whole mouth, claws out
    c = mole(head=(-2, -3), eye="closed", brow="up", mouth="flat", ear="flat", body_ry=7.8, claws=[(24, 22), (25, 21), (26, 20), (25, 22), (26, 22), (27, 21)])
    c = stamp(c, {"ink": [(21, 20), (22, 20), (23, 20), (24, 20), (21, 21), (25, 20), (22, 23), (23, 23), (24, 22), (21, 22), (25, 21)], "berry": [(22, 21), (23, 21), (24, 21), (22, 22)], "nose pink": [(23, 22)]})
    d = stamp(mole(head=(0, 2), eye="half", brow="flat", mouth="flat", body_ry=6.8), {"ice": [(20, 24)]})
    return [a, b, c, d]


def sneeze():
    a = stamp(mole(head=(0, 0), eye="half", brow="sad", mouth="flat"), {"fur light": [(30, 19), (30, 23), (31, 18)]})
    b = mole(head=(-1, -1), eye="closed", brow="up", mouth="o")
    c = mole(head=(-3, -3), eye="closed", brow="up", mouth="open", ear="flat", body_ry=7.7, claws=[(22, 25), (23, 25), (23, 24), (24, 24)])
    d = mole(hat=False, body=(-2, 1), head=(0, 4), eye="closed", brow="focus", mouth="open", ear="flat", body_ry=6, squash=0.8, foot=(-1, 0), specs=False)
    d = over(d, lens(25, 14))
    d = stamp(d, {"paper": [(30, 27), (31, 25), (31, 28), (30, 29)], "ice": [(31, 26), (30, 24), (31, 30), (29, 28)], "sand": [(3, 30), (1, 29), (5, 30)]})
    e = mole(head=(0, 1), eye="open", brow="up", mouth="flat", specs=False)  # the spectacles land crooked, down his nose
    ring = [(23, 21), (24, 20), (25, 21), (22, 22), (26, 22), (23, 23), (24, 24), (25, 23)]
    e = stamp(e, {"gold": ring + [(21, 21), (20, 20), (19, 19)], "ice": [(24, 21), (23, 22), (24, 22), (25, 22), (24, 23)], "paper": [(24, 21)]})
    return [a, b, c, d, e]


def pile(x, n):
    g = [[None] * FW for _ in range(FH)]
    for k in range(n):
        y = 29 - k * 2
        g = over(prop({"gold": rect(x, y, x + 4, y + 2), "lamp": [(x, y), (x + 1, y)], "topsoil": [(x + 3, y + 1), (x + 2, y + 1)]}), g) if k == 0 else \
            over(g, prop({"gold": rect(x, y, x + 4, y + 1), "lamp": [(x, y), (x + 1, y)], "topsoil": rect(x, y + 1, x + 4, y + 2)}))
    return g


def count():
    out = []
    looks = [dict(eye="down", brow="focus", mouth="flat"), dict(eye="down", brow="focus", mouth="o"), dict(eye="down", brow="focus", mouth="flat"),
             dict(eye="half", brow="smug", mouth="smile")]
    for i, k in enumerate(looks):
        g = mole(body=(-4, 0), squash=-1.5, head=(-4, 2 if i < 3 else 0), claws=[], ear="perk" if i == 3 else "up", **k)
        n = (3, 3, 4, 4)[i]
        g = over(g, pile(26, n))
        if i == 0:
            g = over(g, pile(21, 1))
            g = stamp(g, {"nose pink": [(20, 27), (21, 27), (22, 27), (20, 28)]})
        elif i == 1:
            g = over(g, thing({"gold": rect(23, 23, 27, 25), "lamp": [(23, 23), (24, 23)], "topsoil": [(26, 24)]}))
            g = stamp(g, {"nose pink": [(22, 25), (22, 24), (23, 26), (22, 26), (24, 26)]})
        elif i == 2:
            g = stamp(g, {"nose pink": [(24, 22), (25, 21), (25, 22), (24, 23)]})
        else:  # an arm round the lot
            g = stamp(g, {"nose pink": [(24, 24), (25, 24), (24, 25), (25, 25), (26, 25)], "lamp": [(30, 17), (29, 18), (30, 18), (31, 18), (30, 19)], "paper": [(30, 18)]})
        out.append(g)
    return out


def stare():
    return [front(), front(eye="closed"), front(eye="open", brow=1, lean=1), front(eye="side", lean=-1, mouth="smirk")]


def dance():
    note = lambda x, y: {"ink": [(x, y), (x + 1, y), (x + 1, y - 1), (x + 1, y - 2), (x + 1, y - 3), (x + 2, y - 3), (x + 2, y - 2)]}
    a = stamp(front(lean=-2, eye="happy", mouth="open", paws=("up", "hip"), feet=(0, -1)), note(26, 10))
    b = stamp(front(lean=0, lift=-1, eye="happy", mouth="smirk", paws="up", feet=(0, 0), ry=8.6), note(27, 8))
    c = stamp(front(lean=2, eye="happy", mouth="open", paws=("hip", "up"), feet=(-1, 0)), note(3, 10))
    d = stamp(front(lean=0, lift=-1, eye="happy", mouth="smirk", paws="up", feet=(0, 0), ry=8.6), note(2, 8))
    return [a, b, c, d]


# ------------------------------------------------------------------ breaks while he works or sleeps
def notebook(blank=False):
    b = prop({"paper": rect(23, 27, 31, 30), "fog": [(27, 27), (27, 28), (27, 29)]})
    return b if blank else stamp(b, {"stone": [(24, 28), (25, 28), (28, 28), (29, 28)]})


def think():
    """Quill to the chin, eyes on the ceiling, and now and then an actual idea."""
    out = []
    dots = [[], [(26, 13)], [(26, 13), (28, 11)], None]
    for i in range(4):
        idea = i == 3
        g = mole(head=(0, 0 if not idea else -1), eye="open" if not idea else "wide", brow="up", mouth="flat" if not idea else "open", ear="up" if not idea else "perk",
                 claws=[(23, 25), (24, 25), (24, 24)])
        if not idea:  # pupils up
            g = stamp(g, {"fur light": [(22, 20)], "ink": [(22, 19)]})
        g = over(g, notebook())
        g = stamp(g, {"paper": [(26, 24), (27, 23), (28, 22)], "ink": [(25, 25)]} if not idea else {"paper": [(26, 20), (27, 19), (28, 18)], "nose pink": [(25, 21), (24, 21), (25, 22)]})
        if idea:
            bulb = {"lamp": rect(25, 4, 30, 8) + rect(26, 3, 29, 4), "gold": [(29, 6), (29, 7), (28, 7)], "stone": rect(26, 8, 29, 10), "paper": [(26, 4), (26, 5)]}
            g = stamp(over(g, thing(bulb)), {"lamp": [(22, 5), (23, 1), (31, 1)]})
        else:
            for x, y in dots[i]:
                g = over(g, prop({"paper": rect(x, y, x + 2, y + 2)}))
        out.append(g)
    return out


def ball(x, y):
    return prop({"paper": rect(x, y, x + 4, y + 3) + rect(x + 1, y - 1, x + 3, y + 4), "fog": [(x + 2, y + 1), (x + 3, y + 2), (x + 1, y + 3)]})


def crumple():
    a = over(over(mole(head=(0, 2), eye="down", brow="focus", mouth="frown", claws=[]), notebook()), thing({"paper": [(24, 24), (25, 23), (26, 23), (27, 24), (25, 24), (26, 24), (25, 25), (26, 25), (27, 25)]}))
    a = stamp(a, {"nose pink": [(23, 25), (24, 25), (28, 24), (28, 25)], "ink": [(30, 23), (31, 22)]})
    b = over(over(mole(head=(0, 1), eye="closed", brow="focus", mouth="frown", claws=[], ear="flat"), notebook(True)), ball(24, 23))
    b = stamp(b, {"nose pink": [(23, 24), (23, 25), (28, 23), (28, 24), (24, 27), (27, 22)], "brick": [(16, 11), (18, 11), (17, 12), (16, 13), (18, 13)]})
    c = over(over(mole(hat=False, head=(-1, -1), eye="half", brow="smug", mouth="flat", claws=[(18, 13), (17, 13), (18, 14), (17, 12)]), notebook(True)), ball(6, 9))
    c = stamp(c, {"fog": [(11, 9), (12, 9), (13, 10), (14, 10)]})
    d = over(over(mole(body=(1, 0), head=(1, 1), eye="half", brow="flat", mouth="flat"), notebook(True)), ball(1, 27))
    return [a, b, c, d]


def squint():
    out = []
    for i in range(3):
        easel = prop({"loam": [(25, y) for y in range(26, 31)] + [(30, y) for y in range(26, 31)], "paper": rect(23, 15, 31, 26), "sand": rect(23, 15, 31, 16)})
        easel = stamp(easel, {"berry": [(25, 19), (26, 20)], "sky": [(28, 18), (29, 18)], "leaf": [(27, 22), (28, 22), (29, 23)], "gold": [(24, 21)]})
        g = mole(body=(-4, 0), squash=-1.5, head=(-6, (-1, -1, 0)[i]), brow=("focus", "up", "smug")[i], eye="closed" if i < 2 else "half", mouth="flat" if i < 2 else "smile", claws=[],
                 body_ry=7.3)
        if i < 2:  # one eye shut, thumb out, tongue out
            g = stamp(g, {"brick": [(20, 22), (20, 23)]})
        g = over(easel, g)
        y = 20 - i
        thumb = prop({"nose pink": [(20, y), (20, y - 1), (20, y + 1), (21, y + 1), (19, y + 1), (20, y + 2), (21, y + 2), (19, y + 2)], "paper": [(20, y - 1)]}) if i < 2 else \
            flat({"nose pink": [(18, 25), (19, 25), (19, 26), (20, 25)]})
        out.append(over(g, thumb))
    return out


def snore():
    """The bubble grows, the bubble goes. He sleeps through it."""
    out = []
    for i in range(4):
        g = mole(body=(0, 1), body_ry=6.2 + (0, 0.3, 0.6, 0)[i], head=(-1, 4), ear="flat", eye="closed", brow="up" if i == 3 else "flat", mouth="o" if i in (1, 2) else "flat",
                 claws=[(23, 30), (24, 30), (25, 30), (26, 30)], squash=0.8)
        if i < 3:
            r = (1, 2, 3)[i]
            cx, cy = 28 + (i == 0) - (i == 2), 24 - r
            disc = [(x, y) for y in range(cy - r, cy + r + 1) for x in range(cx - r, cx + r + 1) if (x - cx) ** 2 + (y - cy) ** 2 <= r * r + r * 0.6]
            rim = [(x, y) for x, y in disc if any((x + a, y + b) not in disc for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
            g = stamp(g, {"sky": rim}) if r > 1 else stamp(g, {"ice": disc})
            if r > 1:
                g = stamp(g, {"ice": [p for p in disc if p not in rim], "paper": [(cx - 1, cy - 1)]})
        else:
            g = stamp(g, {"ice": [(24, 18), (30, 17), (31, 22), (25, 15), (28, 14)], "paper": [(27, 16), (31, 19)]})
        out.append(g)
    return out


def sprawl():
    """On his back, paws in the air, dreaming of digging."""
    out = []
    for i in range(3):
        HATS.append(None)
        g = lit_blobs([(12, 25, 9.8, 5.6 + 0.3 * (i == 1)), (22, 26, 5.6, 4.6), (26.6, 24.4, 2.4, 2.2)], FUR, FW, FH)
        k = (0, 1, -1)[i]
        paws = [(7 + k, 17), (8 + k, 17), (7 + k, 18), (8, 18), (8, 19), (16 - k, 16), (17 - k, 16), (15 - k, 16), (16, 17), (17, 17), (16, 18), (3, 22), (4, 21), (4, 22)]
        g = outline(stamp(g, {"nose pink": paws + [(28, 22), (28, 23), (27, 22)], "berry": [(29, 23)]}))
        g = stamp(g, {"fur light": rect(8, 22, 16, 25) + rect(9, 21, 15, 22) + rect(10, 25, 14, 26), "paper": [(9, 22), (10, 22)]})
        ring = [(21, 24), (22, 24), (23, 24), (20, 25), (24, 25), (20, 26), (24, 26), (21, 27), (22, 27), (23, 27)]
        g = stamp(g, {"gold": ring, "fur": [(21, 25), (22, 25), (23, 25), (21, 26)], "ink": [(21, 26), (22, 26), (23, 26), (25, 28), (26, 28)] + ([(26, 29)] if i == 1 else [])})
        out.append(g)
    return out


# name, frames, sequence, frames a second, loops, what it is for
MOVES = [
    # what he does
    ("read", read, [0, 0, 0, 1, 1, 0, 0, 0, 2, 0, 0, 1, 1, 3, 3, 3, 2], 3, True, "reading"),
    ("letter", letter, [0, 0, 0, 0, 1, 1, 2, 2, 2, 3, 2, 2, 3, 4, 4, 4, 4], 4, False, "his post"),
    ("fish", fish, [0, 0, 1, 1, 0, 0, 1, 1, 2, 2], 3, True, "fishing"),
    ("haul", haul, [0, 1], 6, True, "a bite!"),
    ("set_bone", set_bone, [0, 1, 0, 1, 2, 3, 2, 3, 2, 3, 4, 4, 4, 4], 5, False, "setting a bone"),
    ("haggle", haggle, [0, 0, 0, 1, 2, 2, 2, 0, 0, 1, 3, 3, 3], 4, True, "haggling"),
    ("climb", climb, [0, 1, 2, 3], 8, True, "climbing"),
    ("hop", hop, [0, 1], 5, False, "a hop"),
    ("bonk", bonk, [0, 0, 1, 2, 3, 1, 2, 3, 1, 2, 3, 1], 7, False, "cave-in"),
    ("treasure_crystal", treasure("crystal"), [0, 0, 0, 1, 2, 3, 2, 3, 2, 3], 6, False, "rare: crystal"),
    ("treasure_fossil", treasure("fossil"), [0, 0, 0, 1, 2, 3, 2, 3, 2, 3], 6, False, "rare: fossil"),
    ("treasure_jewel", treasure("jewel"), [0, 0, 0, 1, 2, 3, 2, 3, 2, 3], 6, False, "rare: jewel"),
    ("gaze", gaze, [0, 0, 1, 2, 2, 1, 0, 1, 2, 2, 3, 3, 3], 3, True, "shop window"),
    # his habits
    ("blink", blink, [0, 1, 0], 8, False, "blink"),
    ("polish", polish, [0, 0, 0, 1, 1, 1, 2, 3, 2, 3, 2, 3, 4, 4, 4, 5, 5, 5], 5, False, "polishing specs"),
    ("scratch", scratch, [0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 2, 2, 2, 2, 2], 9, False, "an itch"),
    ("yawn", yawn, [0, 0, 1, 2, 2, 2, 2, 1, 3, 3, 3], 5, False, "a yawn"),
    ("sneeze", sneeze, [0, 0, 1, 1, 0, 2, 2, 2, 3, 3, 4, 4, 4, 4, 4], 6, False, "a sneeze"),
    ("count", count, [0, 0, 1, 1, 2, 2, 0, 0, 1, 1, 2, 2, 3, 3, 3, 3], 5, False, "counting coins"),
    ("stare", stare, [0, 0, 0, 0, 1, 0, 0, 0, 2, 2, 2, 1, 0, 3, 3, 3, 3], 4, False, "sees you"),
    ("dance", dance, [0, 1, 2, 3], 5, True, "a good day"),
    # breaks while he works or sleeps
    ("think", think, [0, 0, 1, 2, 0, 1, 2, 2, 3, 3, 3, 3], 4, False, "an idea"),
    ("crumple", crumple, [0, 0, 1, 1, 1, 2, 2, 3, 3, 3], 5, False, "a bad page"),
    ("squint", squint, [0, 0, 1, 1, 0, 0, 1, 1, 2, 2, 2], 4, False, "judging it"),
    ("snore", snore, [0, 1, 2, 2, 1, 2, 2, 3, 0, 0], 3, False, "snoring"),
    ("sprawl", sprawl, [0, 0, 1, 1, 0, 0, 1, 1, 2, 0, 2, 0, 2, 0, 1, 1], 4, False, "a digging dream"),
]


def build_all():
    out = []
    for name, fn, seq, fps, loop, label in MOVES:
        HATS.clear()
        frames = fn()
        assert len(HATS) == len(frames), (name, len(HATS), len(frames))
        out.append((name, frames, seq, fps, loop, label, list(HATS)))
    return out


def check(moves):
    names = [m[0] for m in moves]
    old = [s[0] for s in M.STATES] + ["joy", "calm", "wonder", "rattled", "flat", "hungry"]
    assert len(set(names)) == len(names) and not set(names) & set(old), "a name is taken"
    for name, frames, seq, *_ in moves:
        assert set(seq) == set(range(len(frames))), f"{name}: a drawn frame is never shown"
        for g in frames:
            assert len(g) == FH and all(len(r) == FW for r in g), name
            assert {c for r in g for c in r if c} <= set(HEX), name
            assert sum(1 for r in g for c in r if c) > 200, f"{name}: nearly empty"


def export(moves, out):
    cols = max(len(m[1]) for m in moves)
    sheet = Image.new("RGBA", (cols * FW, len(moves) * FH), (0, 0, 0, 0))
    atlas = {"frames": {}, "meta": {"image": "moves.png", "size": {"w": sheet.width, "h": sheet.height}, "scale": "1", "format": "RGBA8888",
                                    "facing": "right", "frame": {"w": FW, "h": FH, "feet_y": M.BASE},
                                    "hat": {}, "top": {}}, "animations": {}}
    for r, (name, frames, seq, fps, loop, _, hats) in enumerate(moves):
        for c, g in enumerate(frames):
            sheet.paste(grid_to_rgba(g), (c * FW, r * FH))
            atlas["frames"][f"{name}_{c}"] = {"frame": {"x": c * FW, "y": r * FH, "w": FW, "h": FH}, "rotated": False, "trimmed": False,
                                             "spriteSourceSize": {"x": 0, "y": 0, "w": FW, "h": FH}, "sourceSize": {"w": FW, "h": FH}}
            atlas["meta"]["hat"][f"{name}_{c}"] = hats[c]
        # the highest row this move reaches, so his thought bubble can stay clear of it
        atlas["meta"]["top"][name] = min(y for g in frames for y, row in enumerate(g) if any(row))
        atlas["animations"][name] = {"frames": [f"{name}_{k}" for k in seq], "frameRate": fps, "repeat": -1 if loop else 0}
    sheet.save(os.path.join(out, "moves.png"))
    with open(os.path.join(out, "moves.json"), "w") as f:
        json.dump(atlas, f, separators=(",", ":"))
        f.write("\n")
    preview(moves, out)


def preview(moves, out, s=4, per_row=7):
    # every drawn frame, for looking at
    cols = max(len(m[1]) for m in moves)
    k = 5
    im = Image.new("RGB", (2 * (150 + cols * (FW * k + 6)), -(-len(moves) // 2) * (FH * k + 8)), C["paper"])
    d = ImageDraw.Draw(im)
    for n, (name, frames, seq, fps, loop, label, _) in enumerate(moves):
        x0, y = (n % 2) * im.width // 2, (n // 2) * (FH * k + 8) + 4
        d.text((x0 + 8, y + 60), name, font=font(16, True), fill=C["ink"])
        for c, g in enumerate(frames):
            spr = grid_to_rgba(g).resize((FW * k, FH * k), Image.NEAREST)
            x = x0 + 140 + c * (FW * k + 6)
            d.rectangle([x - 1, y - 1, x + FW * k, y + FH * k], outline=C["fog"])
            im.paste(spr, (x, y), spr)
    im.save(os.path.join(out, "moves-preview.png"))
    # all of them moving
    cw, ch, tick = FW * s + 14, FH * s + 30, 0.1
    gif = []
    for t in range(60):
        im = Image.new("RGB", (per_row * cw, -(-len(moves) // per_row) * ch), C["paper"])
        d = ImageDraw.Draw(im)
        for n, (name, frames, seq, fps, loop, label, _) in enumerate(moves):
            at = int(t * tick * fps + 1e-6) % len(seq)
            spr = grid_to_rgba(frames[seq[at]]).resize((FW * s, FH * s), Image.NEAREST)
            x, y = (n % per_row) * cw + 7, (n // per_row) * ch + 4
            im.paste(spr, (x, y), spr)
            f = font(15, True)
            d.text((x + (FW * s - d.textlength(label, font=f)) / 2, y + FH * s + 4), label, font=f, fill=C["ink"])
        gif.append(im)
    gif[0].save(os.path.join(out, "moves-preview.gif"), save_all=True, append_images=gif[1:], duration=int(tick * 1000), loop=0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(os.path.dirname(__file__), "..", "sprites"))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    moves = build_all()
    check(moves)
    export(moves, a.out)
    print(f"OK: {len(moves)} moves, {sum(len(m[1]) for m in moves)} frames, all on palette. Wrote {os.path.abspath(a.out)}")


if __name__ == "__main__":
    main()
