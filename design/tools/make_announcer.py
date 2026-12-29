"""The thing he tells the town things with, in a cave of its own under the end of town.

Usage:  python design/tools/make_announcer.py [--out DIR]
Two designs to choose from, palette only, in level pixels. Writes per design (announcer, laptop):
  <name>.png      frames side by side: 0 waiting, 1 typing, 2 it has gone out
  <name>-top.png  what sticks out of the ground in the street above it
  announcer.json  where they go
"""
import argparse
import json
import os

from PIL import Image

from make_deep import rgba, sheet
from make_style_board import Canvas

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "design", "announcer")
X, Y, W, H = 785, 172, 44, 86          # the box, down to the floor of his home (y 170)
MAST = 27                             # how much taller the thing in the street stands
SOIL = 106                            # from the box up to the street
F = H                                 # floor, inside the box


def box(cv, x0, y0, x1, y1, fill, hi=None, lo=None):
    """A solid with an ink edge, lit from the upper left."""
    cv.rect(x0 - 1, y0 - 1, x1 + 1, y1 + 1, "ink")
    cv.rect(x0, y0, x1, y1, fill)
    if lo:
        cv.rect(x0, y1 - 1, x1, y1, lo); cv.rect(x1 - 1, y0, x1, y1, lo)
    if hi:
        cv.rect(x0, y0, x1, y0 + 1, hi); cv.rect(x0, y0, x0 + 1, y1, hi)


def dots(cv, x, y, rows, key):
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch != ".":
                cv.set(x + i, y + j, key[ch])


def lines(cv, x, y, w, frame, on, dim):
    """What the little screen shows."""
    if frame == 0:                                         # an empty page and a patient cursor
        cv.rect(x + 1, y + 1, x + 2, y + 4, on)
    elif frame == 1:
        for k, n in enumerate((w - 2, w - 5, w - 3, w // 2)):
            cv.rect(x + 1, y + 1 + k * 2, x + 1 + n, y + 2 + k * 2, on if k != 1 else dim)
            for g in range(3 + k, n, 5):                   # gaps between the words
                cv.set(x + 1 + g, y + 1 + k * 2, "deep slate")
        cv.rect(x + 2 + w // 2, y + 6, x + 4 + w // 2, y + 8, "paper")
    else:                                                  # gone: an arrow, straight up
        m = x + w // 2
        for k in range(4):
            cv.rect(m - k, y + 1 + k, m + k + 1, y + 2 + k, "paper")
        cv.rect(m - 1, y + 5, m + 2, y + 9, "paper")


def announcer(f):
    """Half church organ, half typewriter: a round-topped set on a cabinet, with a brass pipe to the street."""
    pipe, cv = Canvas(W, H, None), Canvas(W, H, None)
    body, cv = cv, pipe
    # the pipe: out of the set's shoulder, up through the roof
    for y in range(0, 50):
        for i, c in enumerate(("ink", "topsoil", "lamp", "gold", "topsoil", "ink")):
            cv.set(32 + i, y, c)
    for y in (6, 24, 42):                                  # collars
        cv.rect(31, y, 39, y + 4, "ink"); cv.rect(32, y + 1, 38, y + 3, "gold"); cv.set(33, y + 1, "paper"); cv.rect(32, y + 2, 38, y + 3, "topsoil")
    if f == 2:                                             # the words on their way up
        for y in (12, 18, 31, 36):
            cv.rect(33, y, 36, y + 2, "paper")
    cv = body
    for y in range(H):                                     # it goes up on his left
        for x in range(31, 39):
            if pipe.get(x, y):
                cv.set(x - 29, y, pipe.get(x, y))
    # elbow into the set
    cv.rect(2, 49, 14, 56, "ink"); cv.rect(3, 50, 13, 55, "gold"); cv.rect(3, 50, 13, 51, "lamp"); cv.rect(3, 54, 13, 55, "topsoil")
    front = Canvas(W, H, None)
    back, cv = cv, front
    # the set: an arch of polished wood
    arch = (9, 6, 4, 3, 2, 1, 1)
    for k, inset in enumerate(arch):
        cv.rect(1 + inset, 38 + k, 31 - inset, 41 + k, "ink")
    for k, inset in enumerate(arch):
        cv.rect(2 + inset, 39 + k, 30 - inset, 40 + k, "topsoil" if k < 2 else "loam")
        cv.rect(2 + inset, 39 + k, 4 + inset, 40 + k, "sand"); cv.set(29 - inset, 39 + k, "clay")
    cv.rect(11, 39, 20, 40, "sand")
    cv.rect(1, 46, 31, 66, "ink"); cv.rect(2, 46, 30, 65, "loam"); cv.rect(2, 46, 3, 65, "topsoil"); cv.rect(29, 46, 30, 65, "clay")
    cv.rect(2, 64, 30, 65, "clay")
    # the screen in a brass frame
    cv.rect(5, 45, 27, 60, "ink"); cv.rect(6, 46, 26, 59, "gold"); cv.rect(6, 46, 26, 47, "lamp"); cv.rect(6, 58, 26, 59, "topsoil")
    cv.rect(7, 47, 25, 58, "deep slate")
    lines(cv, 8, 48, 16, f, "lime", "leaf")
    cv.set(23, 48, "sky")
    # two knobs and a bulb that lights when it is live
    for x in (8, 12):
        cv.rect(x, 61, x + 2, 63, "gold"); cv.set(x, 61, "paper")
    cv.rect(21, 61, 24, 64, "ink"); cv.rect(21, 61, 23, 63, "brick" if f else "berry")
    if f:
        cv.set(21, 61, "nose pink")
    # the keyboard ledge
    cv.rect(0, 66, 34, 72, "ink"); cv.rect(1, 67, 33, 70, "topsoil"); cv.rect(1, 67, 33, 68, "sand"); cv.rect(1, 70, 33, 71, "clay")
    for r in range(2):
        for k in range(9):
            down = f == 1 and (k, r) in ((2, 0), (6, 1))
            cv.set(3 + k * 3 + r, 67 + r * 2, "clay" if down else "paper"); cv.set(4 + k * 3 + r, 67 + r * 2, "clay" if down else "fog")
    # the cabinet
    box(cv, 3, 72, 29, F, "loam", "topsoil", "clay")
    cv.rect(6, 75, 26, 83, "clay"); cv.rect(7, 76, 26, 83, "night")          # a speaker cloth
    for y in range(76, 83):
        for x in range(7, 26):
            if (x + y) % 2:
                cv.set(x, y, "berry")
    cv.rect(16, 75, 17, 83, "topsoil")
    cv.rect(3, 85, 6, F, "gold"); cv.rect(26, 85, 29, F, "gold")
    for y in range(H):
        for x in range(W - 9):
            if front.get(x, y):
                back.set(x + 9, y, front.get(x, y))
    return back


def footstool():
    """So a mole can reach the keys. A stool with ambitions."""
    cv = Canvas(26, 8, None)
    box(cv, 1, 1, 25, 4, "berry", "brick", "fur dark")
    for x in (3, 20):
        cv.rect(x - 1, 4, x + 4, 8, "ink"); cv.rect(x, 4, x + 3, 8, "loam"); cv.rect(x, 4, x + 1, 8, "topsoil")
    for x in range(3, 24, 4):
        cv.set(x, 1, "gold")
    return cv


def horn():
    """Its mouth, in the street."""
    cv = Canvas(26, 28, None)
    for y in range(12, 28):
        for i, c in enumerate(("ink", "topsoil", "lamp", "gold", "topsoil", "ink")):
            cv.set(3 + i, y, c)
    cv.rect(2, 24, 10, 28, "ink"); cv.rect(3, 25, 9, 27, "gold")
    # a gramophone's bell, facing the square
    for x in range(5, 24):
        t = (x - 5) / 18
        r = 2.6 + 7.4 * t ** 1.7
        for y in range(0, 26):
            d = (y - 10) / r
            if abs(d) <= 1:
                cv.set(x, y, "ink" if abs(d) > 1 - 1.1 / r else "lamp" if d < -.45 else "gold" if d < .3 else "topsoil")
    for y in range(0, 21):
        d = (y - 10) / 10
        w = 2.6 * max(0, 1 - d * d) ** .5
        for x in range(26):
            if abs(x - 22) <= w + .6:
                cv.set(x, y, "ink" if abs(x - 22) > w - .4 else "fur dark" if x < 23 else "berry")
    return cv


def laptop(f):
    """A laptop that fell off a cart, on two crates. The cable goes to a coat hanger in the street."""
    cv = Canvas(W, H, None)
    # the cable: out of the back, pinned to the wall, up through the roof
    pts = [(33, 62), (35, 60), (36, 56), (36, 48), (35, 40), (36, 30), (35, 20), (36, 10), (36, 0)]
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        n = max(abs(xb - xa), abs(yb - ya))
        for k in range(n + 1):
            x, y = round(xa + (xb - xa) * k / n), round(ya + (yb - ya) * k / n)
            cv.set(x, y, "ink"); cv.set(x + 1, y, "stone" if (y // 2) % 3 else "fog")
    for y in (18, 40):
        cv.rect(33, y, 40, y + 3, "ink"); cv.rect(34, y + 1, 39, y + 2, "gold")
    if f == 2:
        for y in (8, 26, 34, 50):
            cv.rect(35, y, 38, y + 2, "ice")
    # crates
    for x0, y0, x1, y1 in ((3, 75, 31, F), (6, 66, 29, 74)):
        box(cv, x0, y0, x1, y1, "topsoil", "sand", "clay")
        cv.rect(x0 + 1, (y0 + y1) // 2, x1 - 1, (y0 + y1) // 2 + 1, "ink")
        for x in (x0 + 2, x1 - 4):
            cv.rect(x, y0 + 1, x + 2, y1 - 1, "loam"); cv.set(x, y0 + 2, "fog"); cv.set(x, y1 - 2, "fog")
    dots(cv, 14, 76, ["..b..", "..b..", "b.b.b", ".bbb.", "..b.."], {"b": "berry"})     # this way up; it is not
    # the lid: a dented grey shell, a screen, and tape on the corner
    box(cv, 3, 43, 30, 62, "stone", "fog", "deep slate")
    cv.rect(5, 45, 28, 60, "ink"); cv.rect(6, 46, 27, 59, "sky deep"); cv.rect(6, 46, 27, 48, "sky"); cv.set(7, 46, "paper"); cv.set(9, 46, "paper")
    lines(cv, 8, 49, 16, f, "ice", "sky")
    for k in range(4):                                     # a crack
        cv.set(26 - k, 57 - k % 2 - k, "ice")
    cv.rect(26, 42, 32, 46, "sand"); cv.rect(27, 43, 31, 44, "lamp")
    # the keys: one is a pebble, one is a button
    cv.rect(0, 62, 35, 67, "ink"); cv.rect(1, 63, 34, 64, "fog"); cv.rect(1, 64, 34, 66, "stone")
    for k in range(10):
        cv.rect(3 + k * 3, 63, 5 + k * 3, 64, "night" if k not in (3, 7) else ("sand" if k == 3 else "brick"))
    if f == 1:
        cv.set(12, 63, "stone"); cv.set(24, 63, "stone")
    # a mug at its side
    cv.rect(31, 78, 38, F, "ink"); cv.rect(32, 79, 36, F - 1, "paper"); cv.rect(32, 79, 36, 80, "clay"); cv.set(37, 81, "paper"); cv.set(33, 82, "berry")
    return cv


def hanger():
    """Its aerial: a coat hanger, a fork and somebody's sock."""
    cv = Canvas(26, 28, None)
    cv.rect(11, 8, 15, 28, "ink"); cv.rect(12, 8, 14, 28, "topsoil"); cv.rect(12, 8, 13, 28, "sand")
    for k in range(11):
        for s in (-1, 1):
            x = 13 + s * k
            cv.set(x, 6 + k // 2, "fog"); cv.set(x, 7 + k // 2, "ink"); cv.set(x, 5 + k // 2, "ink")
    cv.rect(2, 11, 25, 12, "ink"); cv.rect(3, 12, 24, 13, "fog"); cv.rect(2, 13, 25, 14, "ink")
    dots(cv, 10, 0, [".kkkk.", "kffffk", "kfkkfk", ".k.kfk", "..kffk", "..kfk."], {"k": "ink", "f": "fog"})
    cv.rect(18, 13, 23, 20, "ink"); cv.rect(19, 13, 22, 19, "brick"); cv.rect(19, 15, 22, 16, "paper"); cv.rect(21, 17, 25, 21, "ink"); cv.rect(20, 17, 24, 20, "brick"); cv.rect(23, 18, 24, 20, "paper")
    return cv


def up_to_the_street(img):
    """The pipe or cable goes on through the soil: its plain stretch, repeated above the box."""
    out = Image.new(img.mode, (W, H + SOIL))
    if img.mode == "P":
        raise ValueError("expected RGBA")
    out.paste(img, (0, SOIL))
    for y in range(SOIL):
        out.paste(img.crop((0, 10 + y % 14, W, 11 + y % 14)), (0, y))
    return out


def mast(img):
    """High enough to clear the stalls' signs."""
    out = Image.new("RGBA", (26, 28 + MAST))
    out.paste(img.crop((0, 0, 26, 21)), (0, 0))
    for y in range(MAST):
        out.paste(img.crop((0, 21, 26, 22)), (0, 21 + y))
    out.paste(img.crop((0, 21, 26, 28)), (0, 21 + MAST))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=OUT)
    out = ap.parse_args().out
    os.makedirs(out, exist_ok=True)
    rgba(footstool(), 0, 0, 26, 8).save(os.path.join(out, "footstool.png"), optimize=True)
    meta = {"x": X, "y": Y - SOIL, "frame": [W, H + SOIL], "top": {"frame": [26, 28]}}
    for name, draw, top, tx in (("announcer", announcer, horn, 785), ("laptop", laptop, hanger, 498)):
        sheet([up_to_the_street(rgba(draw(f), 0, 0, W, H).convert("RGBA")) for f in range(3)], 3).save(os.path.join(out, f"{name}.png"), optimize=True)
        mast(rgba(top(), 0, 0, 26, 28).convert("RGBA")).save(os.path.join(out, f"{name}-top.png"), optimize=True)
        meta["top"][name] = [tx, 38 - MAST]
    with open(os.path.join(out, "announcer.json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh, indent=1)
        fh.write("\n")


if __name__ == "__main__":
    main()
