"""The street's depth: the sky and distant town as separate layers that the viewer scrolls slower than the street.

Usage:  python design/tools/make_parallax.py [--out design/world/parallax]
Writes (all 960 px wide; everything far away is palette colours seen through haze, see quiet.py):
  sky.png     opaque: the dithered sky and the sun
  clouds.png  transparent, wraps left to right (the viewer drifts it slowly)
  hills.png   transparent: two ridges, a windmill and Mount Molehill
  roofs.png   transparent: the far side of town
(the street itself, with its counters and night lights, is make_street.py)
  parallax.json  draw order and how fast each layer follows the camera (1 = with the street)
  preview.png    the layers put together at three camera positions
"""
import argparse
import json
import math
import os
import random
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
from make_style_board import C, GROUND, Canvas, bayer  # noqa: E402
from make_street import build as build_street  # noqa: E402
from make_town_map import HOME_X, TW  # noqa: E402
from quiet import CALM, far  # noqa: E402

H = GROUND + 2
LAYERS = [  # name, follow: the share of the camera's movement the layer makes on screen
    ("sky", 0.04), ("clouds", 0.12), ("hills", 0.25), ("roofs", 0.5),
]
DRIFT = {"clouds": 1.6}  # px a second, leftwards
AIR = {"clouds": (0.25, 0.4), "hills": (0.55, 0.68), "roofs": (0.4, 0.55)}  # how much haze lies in front, per CALM


def hush(cv, layer):
    """Push a finished layer back into the haze."""
    k = AIR[layer][CALM - 1]
    cv.px = [[far(c, k) if c else c for c in row] for row in cv.px]
    return cv


def at_home(name, screen_x):
    """Layer x that shows at screen_x when the camera frames Mortimer's home screen (scroll 0)."""
    return int(screen_x + HOME_X * dict(LAYERS)[name])


def sky():
    cv = Canvas(TW, H, "sky")
    # bands a small step apart, so the dither between them whispers
    bands = [far("sky deep", .3 + .1 * CALM), far("sky", .05 + .1 * CALM), far("sky", .3 + .1 * CALM), far("sky", .55 + .1 * CALM), far("ice", .55 + .1 * CALM)]
    ys = [0, 14, 28, 42, 58]
    for (y0, y1), (c0, c1) in zip(zip(ys, ys[1:]), zip(bands, bands[1:])):
        cv.dither_v(0, TW, y0, y1, c0, c1)
    cv.rect(0, 58, TW, H, bands[-1])
    sx, sy = at_home("sky", 26), 15          # the sun stays where the key light always was
    for y in range(sy - 12, sy + 13):
        for x in range(sx - 12, sx + 13):
            d = math.hypot(x - sx, y - sy)
            if d < 5:
                cv.set(x, y, far("lamp", .15))
            elif d < 6.5:
                cv.set(x, y, far("gold", .3))
            elif d < 12 and bayer(x, y) < (12 - d) / 14:
                cv.set(x, y, bands[min(4, bands.index(cv.get(x, y)) + 1)] if cv.get(x, y) in bands else None)
    return cv


def cloud(cv, cx, cy, w):
    """A flat-bottomed heap of puffs: paper on top, ice along the belly. Wraps round the edge."""
    puffs = [(-0.32, 0, 0.20), (-0.08, -2.5, 0.27), (0.20, -1, 0.23), (0.38, 1, 0.14)]
    pts = set()
    for dx, dy, r in puffs:
        px, py, rx = cx + dx * w, cy + dy, r * w
        ry = rx * 0.62
        for y in range(int(py - ry) - 1, cy + 3):
            for x in range(int(px - rx) - 1, int(px + rx) + 2):
                if ((x - px) / rx) ** 2 + ((y - py) / ry) ** 2 < 1:
                    pts.add((x, y))
    for x, y in pts:
        low = y - (cy - 1)
        c = "paper"
        if low >= 2 or (low >= 0 and bayer(x, y) < 0.4 + low * 0.25):
            c = "ice"
        cv.set(x % TW, y, c)


def clouds():
    cv = Canvas(TW, H, None)
    for cx, cy, w in [(70, 25, 34), (215, 12, 22), (318, 30, 44), (455, 17, 28), (560, 33, 20),
                      (655, 11, 38), (772, 27, 26), (905, 19, 42)]:
        cloud(cv, cx, cy, w)
    return cv


def ridge(cv, humps, colour, mix, lip):
    """A rolling skyline from (centre, crest_y, half_width) humps, flat, with a paler foot. mix = the foot, its share."""
    tops = [H] * TW
    for cx, cy, hw in humps:
        for x in range(max(0, cx - hw), min(TW, cx + hw)):
            t = math.cos((x - cx) / hw * math.pi / 2)
            tops[x] = min(tops[x], int(round(H - (H - cy) * t ** 0.6)))
    for x in range(TW):
        for y in range(tops[x], H):
            cv.set(x, y, mix[0] if bayer(x, y) < (y - tops[x]) / (H - tops[x] + 1) * 2 * mix[1] else colour)
        if tops[x] < H and x and tops[x] <= tops[x - 1]:  # the side that faces the sun
            if lip and x % 4 < 2:
                cv.set(x, tops[x], lip)
    return tops


def hills():
    cv = Canvas(TW, H, None)
    # far ridge: blue with distance
    ridge(cv, [(30, 34, 110), (190, 44, 120), (330, 33, 100), (500, 40, 130), (650, 36, 90), (790, 31, 120),
               (930, 40, 100)], "sky", ("sky deep", 0.45), "ice")
    # Mount Molehill: the tallest thing anyone here has heard of
    mx = at_home("hills", 112)
    for y in range(22, H):
        half = int(5 + (y - 22) * 1.35 + 2 * math.sin(y * 0.7))
        for x in range(mx - half, mx + half + 1):
            lit = x < mx - half * 0.25
            cv.set(x, y, "fog" if lit else "deep slate" if x > mx + half * 0.45 else "stone")
    for y in range(22, 25):
        cv.rect(mx - 3, y, mx + 4, y + 1, "deep slate" if y > 22 else "stone")  # the hole on top
    cv.rect(mx + 2, 13, mx + 3, 23, "deep slate")          # somebody has planted a flag
    for i, w in enumerate([8, 7, 5]):
        cv.rect(mx + 3, 13 + i, mx + 3 + w, 14 + i, "brick")
    # near ridge: greener, still hazy
    tops = ridge(cv, [(90, 48, 100), (190, 45, 80), (250, 55, 110), (420, 44, 120), (590, 52, 100), (720, 43, 110), (880, 48, 120)],
                 "moss", ("leaf", 0.4), "leaf")
    for bx, n in [(120, 5), (300, 3), (520, 6), (850, 4)]:  # little woods
        for i in range(n):
            x = bx + i * 6 + (i % 2)
            base = tops[x] + 2
            for dy, half in enumerate([0, 1, 1, 2, 2, 3]):
                cv.rect(x - half, base - 7 + dy, x + half + 1, base - 6 + dy, "moss")
            cv.set(x - 1, base - 4, "leaf")
    # the windmill
    wx = 405
    base = tops[wx] + 1
    for y in range(base - 17, base):
        half = 3 + (y - (base - 17)) // 5
        cv.rect(wx - half, y, wx + half + 1, y + 1, "stone")
        cv.set(wx - half, y, "paper")
        cv.set(wx - half + 1, y, "fog")
    cv.rect(wx - 3, base - 20, wx + 4, base - 17, "berry")
    cv.rect(wx, base - 6, wx + 2, base - 2, "deep slate")
    hub = (wx, base - 17)
    for dx, dy in [(-1, -1), (1, -1), (-1, 1), (1, 1)]:
        for i in range(1, 12):
            cv.set(hub[0] + dx * i, hub[1] + dy * i, "deep slate")
            if i > 3:
                cv.set(hub[0] + dx * i + dx, hub[1] + dy * i, "paper")
    cv.set(hub[0], hub[1], "ink")
    return cv


def far_house(cv, x, w, top, roof, chimney=False, lit=()):
    """top = eaves. Hazy walls (fog), roofs one step stronger, lit from the upper left."""
    rise = min(w // 2, 9)
    cv.rect(x, top, x + w, H, "fog")
    cv.rect(x + w - 2, top, x + w, H, "stone")
    for i in range(rise):
        inset = int(i * (w / 2) / rise)
        cv.rect(x - 1 + inset, top - 1 - i, x + w + 1 - inset, top - i, roof)
        cv.set(x - 1 + inset, top - 1 - i, "fog")
    if chimney:
        cv.rect(x + w - 6, top - rise + 1, x + w - 3, top - 2, "stone")
        cv.rect(x + w - 7, top - rise, x + w - 2, top - rise + 1, "deep slate")
    for dx, dy in lit:
        cv.rect(x + dx, top + dy, x + dx + 2, top + dy + 3, "lamp")
    for dx in range(3, w - 4, 6):
        if not any(a - 3 < dx < a + 3 for a, _ in lit):
            cv.rect(x + dx, top + 3, x + dx + 2, top + 6, "stone")


def bush(cv, cx, cy, r):
    for y in range(cy - r, H):
        for x in range(cx - r - 1, cx + r + 2):
            if ((x - cx) / (r + 1)) ** 2 + (min(0, y - cy) / r) ** 2 < 1:
                lit = (x - cx) + (y - cy) < -r * 0.5
                cv.set(x, y, "leaf" if lit and bayer(x, y) < 0.6 else "stone" if bayer(x, y) < 0.3 else "moss")


def roofs():
    cv = Canvas(TW, H, None)
    rnd = random.Random(5)
    # clumps of houses with gaps between them, so the hills show through
    x = 8
    while x < TW - 40:
        for _ in range(rnd.randint(2, 3)):
            w = rnd.randrange(14, 25, 2)
            far_house(cv, x, w, rnd.randint(52, 58), rnd.choice(["stone", "stone", "deep slate", "berry"]),
                      chimney=rnd.random() < 0.5, lit=[(3, 3)] if rnd.random() < 0.35 else [])
            x += w + rnd.randint(-2, 3)
        bush(cv, x + 7, 60, rnd.randint(5, 7))
        x += rnd.randint(26, 58)
    # a church with a clock that nobody winds
    cx = at_home("roofs", 176)
    cv.rect(cx - 6, 37, cx + 7, H, "fog")
    cv.rect(cx + 4, 37, cx + 7, H, "stone")
    for i in range(15):
        half = 7 - i // 2
        cv.rect(cx - half, 36 - i, cx + half + 1, 37 - i, "deep slate")
        cv.set(cx - half, 36 - i, "stone")
    cv.rect(cx, 18, cx + 1, 22, "gold"); cv.rect(cx - 1, 19, cx + 2, 20, "gold")
    cv.rect(cx - 3, 40, cx + 4, 47, "paper"); cv.rect(cx, 41, cx + 1, 44, "ink"); cv.rect(cx, 43, cx + 3, 44, "ink")
    cv.rect(cx - 1, 51, cx + 2, 57, "deep slate")
    return cv


def rgba(cv):
    img = Image.new("RGBA", (cv.w, cv.h))
    img.putdata([(*C[c], 255) if c else (0, 0, 0, 0) for row in cv.px for c in row])
    return img


def street():
    return rgba(build_street().cv)


def compose(imgs, scroll, width=320):
    """What the viewer shows with the camera at this scroll (our x, home = 0)."""
    out = Image.new("RGBA", (width, H))
    for name, f in LAYERS:
        out.alpha_composite(imgs[name], (0, 0), (int(round(HOME_X * f + scroll * f)), 0))
    out.alpha_composite(imgs["street"], (0, 0), (HOME_X + scroll, 0))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(os.path.dirname(__file__), "..", "world", "parallax"))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    imgs = {"sky": rgba(sky()), "clouds": rgba(hush(clouds(), "clouds")), "hills": rgba(hush(hills(), "hills")), "roofs": rgba(hush(roofs(), "roofs")),
            "street": street()}
    for name, img in imgs.items():
        assert img.size == (TW, H), (name, img.size)
        assert {p[:3] for _, p in img.getcolors(1 << 16) if p[3]} <= set(C.values()), name
        img.save(os.path.join(a.out, f"{name}.png"))
    assert imgs["sky"].getextrema()[3] == (255, 255), "the sky must be opaque"
    with open(os.path.join(a.out, "parallax.json"), "w") as f:
        json.dump({"layers": [{"name": n, "image": f"{n}.png", "follow": v, "drift": DRIFT.get(n, 0)} for n, v in LAYERS],
                   "street": "street.png"}, f, indent=2)
        f.write("\n")
    prev = Image.new("RGBA", (320, 3 * H + 8), C["ink"] + (255,))
    for i, scroll in enumerate([-320, 0, 320]):
        prev.paste(compose(imgs, scroll), (0, i * (H + 4)))
    prev.resize((1280, prev.height * 4), Image.NEAREST).convert("RGB").save(os.path.join(a.out, "preview.png"))
    print(f"OK: {len(LAYERS)} layers + street, {TW}x{H}")


if __name__ == "__main__":
    main()
