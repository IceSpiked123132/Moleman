"""Magpie & Sons, Fine Things for Moles: the shopfront on the street, the room inside, and Mrs. Magpie.

Usage:  python design/tools/make_shop.py [--preview out.png]
Writes (palette only, transparent where nothing is drawn) into design/shop:
  front.png     64x68, stands on the street at x 726 (same baseline as the street rows)
  inside.png    176x144, the room without anybody or the jar's coins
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
from make_style_board import C, DARKER, GLYPHS, LIGHTER, Canvas, bayer, blit, lit_blobs, outline, text, text_w  # noqa: E402

GLYPHS.setdefault("&", "010101010101011")
GLYPHS.setdefault("/", "001001010100100")
GLYPHS.setdefault("J", "001001001101010")
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "design", "shop")
FRONT_X, FRONT_W, FRONT_H, GROUND = 726, 64, 68, 66
W, H, FLOOR = 176, 144, 120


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


# ---------- the room ----------
def inside():
    cv = Canvas(W, H, "fur dark")
    for x in range(W):                                   # striped wallpaper
        if x % 12 < 5:
            cv.rect(x, 0, x + 1, 84, "deep slate")
    for x in range(6, W, 12):
        for y in range(8, 80, 14):
            cv.set(x + 2, y, "stone")
    cv.rect(0, 84, W, FLOOR, "clay")                     # wainscot
    cv.rect(0, 84, W, 86, "topsoil")
    for x in range(8, W, 24):
        box(cv, x, 92, x + 18, 114, "clay", "fur dark")
    cv.rect(0, FLOOR, W, H, "loam")                      # plank floor
    cv.rect(0, FLOOR, W, FLOOR + 1, "topsoil")
    for y in range(FLOOR + 7, H, 8):
        cv.rect(0, y, W, y + 1, "clay")
        for x in range((y * 3) % 31, W, 37):
            cv.rect(x, y - 6, x + 1, y, "clay")
    # shop sign
    box(cv, 56, 4, 120, 26, "night", "gold")
    label(cv, 88, 9, "MAGPIE & SONS")
    label(cv, 88, 17, "FINE THINGS", "gold")
    # two lamps and their light
    for lx in (38, 138):
        cv.rect(lx, 0, lx + 1, 10, "ink")
        for y in range(10, 50):
            for x in range(lx - 22, lx + 23):
                d = ((x - lx) ** 2 + (y - 16) ** 2) ** 0.5
                if d < 24 and bayer(x, y) < (24 - d) / 34:
                    cv.shift(x, y, LIGHTER)
        cv.rect(lx - 4, 10, lx + 5, 13, "berry"); cv.rect(lx - 2, 13, lx + 3, 17, "lamp")
    # wall shelf: spectacles and the name plaque, priced
    cv.rect(36, 58, 104, 61, "topsoil"); cv.rect(36, 58, 104, 59, "sand")
    cv.rect(40, 61, 42, 66, "clay"); cv.rect(98, 61, 100, 66, "clay")
    # the Freehold: not for sale yet, something far away to dream about (no price on purpose)
    cv.rect(149, 40, 150, 44, "stone")
    box(cv, 130, 44, 170, 66, "paper", "topsoil")
    label(cv, 150, 47, "FREEHOLD", "clay")
    label(cv, 150, 57, "ONE DAY", "fog")
    # the way out
    box(cv, 3, 74, 28, FLOOR, "night", "topsoil")
    cv.rect(6, 78, 25, FLOOR, "sky deep")
    cv.dither_v(6, 25, 92, 108, "sky deep", "sky")
    cv.rect(6, 108, 25, FLOOR, "leaf"); cv.rect(6, 111, 25, FLOOR, "moss")
    label(cv, 16, 66, "OUT", "paper")
    # the glass case with the top hat on velvet
    cv.rect(31, 104, 57, FLOOR, "loam"); cv.rect(31, 104, 57, 106, "sand"); cv.rect(55, 106, 57, FLOOR, "clay")
    box(cv, 33, 84, 55, 105, "sky deep", "fog")
    cv.rect(34, 101, 54, 104, "berry")
    for i in range(7):
        cv.set(36 + i, 92 - i, "ice")
    return cv


def counter():
    cv = Canvas(W, H, None)
    cv.rect(110, 102, 176, 132, "loam")
    cv.rect(108, 100, 176, 104, "sand"); cv.rect(108, 104, 176, 106, "topsoil")
    for x in range(114, 172, 20):
        box(cv, x, 110, x + 16, 128, "loam", "clay")
    cv.rect(110, 130, 176, 132, "ink")
    return cv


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
    fr, room, mags, jars, count, goods = imgs
    """A still with a sample state (jar 1308 of 2000, wishing for the hat), as the viewer draws it."""
    def tag(img, cx, y, txt, c="ink", board=True):
        cv = Canvas(img.width, img.height, None)
        if board:
            box(cv, cx - text_w(txt) // 2 - 3, y - 2, cx + (text_w(txt) + 1) // 2 + 3, y + 7, "paper")
        label(cv, cx, y, txt, c)
        img.alpha_composite(rgba(cv.px))
    front_img = fr.copy()
    for good, cx, price in zip(goods, (11, 23, 34), ("2K", "6K", "15K")):
        front_img.alpha_composite(good, (cx - 8, 51 - 12))
        tag(front_img, cx, 54, price, "lamp", False)
    street = Image.new("RGBA", (176, 68), C["sky"] + (255,))
    par = os.path.join(ROOT, "design", "world", "parallax")
    for name, off in (("sky", 520), ("clouds", 300), ("hills", 420), ("roofs", 560), ("street", 660)):
        street.alpha_composite(Image.open(os.path.join(par, f"{name}.png")).convert("RGBA").crop((off, 0, off + 176, 68)))
    street.alpha_composite(front_img, (FRONT_X - 660, 0))
    stand(street, sprite("visitor", "visitor_idle_0", True), FRONT_X - 660 + 66, 67)
    out_img = Image.new("RGBA", (176, 78), C["topsoil"] + (255,))
    out_img.alpha_composite(street)
    s = room.copy()
    for good, cx, price in zip(goods, (46, 70, 96), ("2000", "6000", "15000")):
        s.alpha_composite(good, (cx - 8, 58 - 12))
        tag(s, cx, 66, price)
    s.alpha_composite(goods[0], (44 - 8, 101 - 12))
    tag(s, 44, 111, "WISH")
    stand(s, sprite("mortimer", "idle_0", True), 70, 124)
    stand(s, sprite("traders", "bram_idle_0"), 97, 124)
    s.alpha_composite(mags[0], (144, 72))
    s.alpha_composite(count)
    s.alpha_composite(jars[2], (116, 77))
    tag(s, 140, 111, "1308/2000")
    stand(s, sprite("visitor", "visitor_idle_0"), 18, 130)
    big = Image.new("RGB", (176 * 6, (78 + 4 + H) * 6), C["ink"])
    big.paste(out_img.convert("RGB").resize((176 * 6, 78 * 6), Image.NEAREST), (0, 0))
    big.paste(s.convert("RGB").resize((W * 6, H * 6), Image.NEAREST), (0, 82 * 6))
    big.save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    fr, room, count = rgba(front().px), rgba(inside().px), rgba(counter().px)
    mags = [rgba(g) for g in magpie()]
    jars = [rgba(jar(i).px) for i in range(5)]
    goods = [rgba(g.px) for g in items()]
    for name, img in (("front", fr), ("inside", room), ("counter", count), ("magpie", strip(mags)), ("jar", strip(jars)),
                      ("items", strip(goods))):
        img.save(os.path.join(OUT, f"{name}.png"))
    with open(os.path.join(OUT, "shop.json"), "w") as f:
        json.dump({"items": ["hat", "spectacles", "plaque"], "item_frame": [16, 12],
                   "front": {"x": FRONT_X, "w": FRONT_W, "door_x": FRONT_X + 52, "slots": [11, 23, 34], "shelf_y": 51, "price_y": 54},
                   "inside": {"w": W, "h": H, "floor_y": FLOOR + 4, "exit_x": 16, "stare_x": 70, "bram_x": 97,
                              "slots": [46, 70, 96], "shelf_y": 58, "price_y": 66, "case": [44, 101], "case_label_y": 111,
                              "label": [140, 111], "magpie": [144, 72], "jar": [116, 77], "jar_frame": [18, 24]}}, f, indent=2)
        f.write("\n")
    if a.preview:
        preview(a.preview, (fr, room, mags, jars, count, goods))
    print("OK")


if __name__ == "__main__":
    main()
