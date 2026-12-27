"""Mortimer sprite sheet: 10 states, 32x32 frames, facing right (flip in the Viewer for left).

Usage:  python design/tools/make_mortimer_sprites.py [--out design/sprites]
Uses the approved palette and upper-left light from make_style_board.py.
Writes: mortimer.png (sheet, 1x), mortimer.json (Phaser JSON-hash atlas + animations),
        mortimer-preview.png (labelled, x6), mortimer-preview.gif (all states animated, x4).
"""
import argparse
import json
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(__file__))
from make_style_board import C, HEX, Canvas, font, lit_blobs, outline, text  # noqa: E402

FW, FH = 32, 32
BASE = 31  # feet rest on this row


# ------------------------------------------------------------------ the mole, posed
def mole(body=(0, 0), body_ry=7.0, head=(0, 0), ear="up", eye="open", brow="flat", mouth="smile",
         claws=None, foot=(0, 0), squash=0.0, specs=True):
    """Return a 32x32 grid. Offsets are in pixels from the neutral pose. specs=False: his spectacles are off.

    Neutral pose: body centre (13, 24), head centre (20.5, 20.5), snout (25.5, 21.5).
    """
    bx, by = body
    hx, hy = head
    g = lit_blobs([(13 + bx, BASE - body_ry - 0.5 + by, 9.5 + squash, body_ry),
                   (20.5 + hx, 20.5 + hy, 6, 5.2),
                   (25.5 + hx, 21.5 + hy, 2.8, 2.1)],
                  ["fur dark", "fur", "fur light"], FW, FH)

    def put(pts, c, dx=0, dy=0):
        for x, y in pts:
            x, y = x + dx, y + dy
            if 0 <= x < FW and 0 <= y < FH:
                g[y][x] = c

    ears = {"up": [(16, 15), (17, 15), (17, 14)], "perk": [(17, 13), (17, 12), (18, 12)],
            "flat": [(14, 17), (15, 17), (16, 18)]}
    put(ears[ear], "fur", hx, hy)
    put(ears[ear][:1], "fur light", hx, hy)
    if claws is None:
        claws = [(22, 26), (23, 26), (24, 26), (22, 27), (23, 27), (24, 27), (25, 27), (23, 28), (25, 28)]
    put(claws, "nose pink")
    put(claws[:1], "paper")
    fx, fy = foot
    put([(7, 30), (8, 30), (9, 30), (10, 30), (8, 29), (9, 29)], "nose pink", bx + fx, fy)
    put([(28, 21), (28, 20), (27, 21)], "nose pink", hx, hy)
    put([(28, 22)], "berry", hx, hy)
    g = outline(g)

    # face: spectacles, eye, brow, mouth (all move with the head)
    if specs:
        put([(21, 18), (22, 18), (23, 18), (20, 19), (24, 19), (20, 20), (24, 20), (21, 21), (22, 21), (23, 21)], "gold", hx, hy)
        put([(22, 19), (23, 19), (21, 20), (23, 20)], "fur light", hx, hy)
        put([(21, 19)], "paper", hx, hy)
    if eye == "open":
        put([(22, 20)], "ink", hx, hy)
    elif eye == "wide":
        put([(22, 20)], "ink", hx, hy); put([(22, 19), (23, 20)], "paper", hx, hy)
    elif eye == "half":
        put([(22, 20), (23, 20)], "ink", hx, hy); put([(21, 19), (22, 19), (23, 19)], "fur dark", hx, hy)
    elif eye == "closed":
        put([(21, 20), (22, 20), (23, 20)], "ink", hx, hy); put([(21, 19), (22, 19), (23, 19)], "fur", hx, hy)
    elif eye == "happy":  # ^ shape, eyes squeezed shut with joy
        put([(21, 20), (22, 19), (23, 20)], "ink", hx, hy); put([(22, 20)], "fur light", hx, hy)
    elif eye == "down":
        put([(22, 21)], "ink", hx, hy)
    brows = {"flat": [(21, 16), (22, 16), (23, 16)], "up": [(21, 15), (22, 15), (23, 16)],
             "smug": [(20, 16), (21, 16), (22, 17), (23, 17)], "sad": [(20, 17), (21, 17), (22, 16), (23, 16)],
             "focus": [(21, 17), (22, 16), (23, 16), (24, 17)]}
    b = brows[brow]
    put(b, "fur light", hx, hy)
    put(b[:1], "paper", hx, hy)
    mouths = {"smile": [(24, 23), (25, 23), (26, 22)], "flat": [(24, 23), (25, 23)],
              "frown": [(24, 24), (25, 23), (26, 23)], "open": [(24, 23), (25, 23), (25, 24), (24, 24)],
              "o": [(25, 23), (25, 24)]}
    put(mouths[mouth], "ink", hx, hy)
    if mouth == "open":
        put([(24, 24)], "berry", hx, hy)
    return g


def prop(points_by_colour, w=FW, h=FH, outlined=True):
    """A small prop: dict colour -> points. Gets an ink outline like every object."""
    g = [[None] * w for _ in range(h)]
    for c, pts in points_by_colour.items():
        for x, y in pts:
            if 0 <= x < w and 0 <= y < h:
                g[y][x] = c
    return outline(g) if outlined else g


def over(base, top):
    return [[t if t is not None else b for b, t in zip(rb, rt)] for rb, rt in zip(base, top)]


def under(base, bottom):
    return over(bottom, base)


def flat(points_by_colour):
    return prop(points_by_colour, outlined=False)


def rect(x0, y0, x1, y1):
    return [(x, y) for y in range(y0, y1) for x in range(x0, x1)]


# ------------------------------------------------------------------ states
def idle():
    return [mole(), mole(body_ry=7.4, head=(0, -1))]


def walk():
    out = []
    for i, (bob, cl, ft) in enumerate([(0, 0, 0), (-1, 1, -1), (0, 2, 0), (-1, 1, 1)]):
        claws = [(22 + cl, 27), (23 + cl, 27), (24 + cl, 27), (23 + cl, 28), (25 + cl, 28), (24 + cl, 28)]
        out.append(mole(body=(0, bob), head=(0, bob), claws=claws, foot=(-1 + ft, 0)))
    return out


def dig():
    out = []
    for i in range(4):
        down = i % 2
        claws = ([(25, 27), (26, 27), (27, 28), (28, 28), (26, 28), (27, 29), (29, 29)] if down else
                 [(24, 24), (25, 24), (26, 24), (25, 25), (26, 25), (27, 25)])
        g = mole(body=(0, 0), head=(1, 2 + down), brow="focus", mouth="flat", claws=claws, squash=0.5)
        dirt = {"sand": [(3 - i, 22 - (i % 2) * 2), (1, 25 - i)], "topsoil": [(5, 20 + i), (2 + i, 18), (0, 27 - i)],
                "loam": [(4 - i // 2, 26), (6, 17 + i)]}
        g = over(g, flat(dirt))
        g = over(g, flat({"topsoil": rect(23, 30, 31, 32), "loam": [(26 + i % 3, 29)]}))
        out.append(g)
    return out


def carry():
    out = []
    for bob in (0, 1):
        y0 = 6 + bob
        claws = [(16, 14 + bob), (16, 15 + bob), (17, 15 + bob), (25, 14 + bob), (25, 15 + bob), (24, 15 + bob)]
        g = mole(body=(0, bob), head=(0, 1 + bob), brow="up", mouth="o", claws=claws, foot=(0, 0))
        sack = prop({"loam": rect(16, y0, 26, y0 + 9), "topsoil": rect(17, y0, 22, y0 + 4),
                     "clay": [(x, y0 + 8) for x in range(16, 26)] + [(25, y) for y in range(y0 + 1, y0 + 9)],
                     "sand": [(20, y0 - 2), (21, y0 - 1), (19, y0 - 1)]})
        g = over(g, sack)
        out.append(over(g, flat({"nose pink": claws})))
    return out


def sleep():
    out = []
    for i in range(2):
        g = mole(body=(0, 1), body_ry=6.2 + 0.4 * i, head=(-1, 4), ear="flat", eye="closed", brow="flat",
                 mouth="o" if i else "flat", claws=[(23, 30), (24, 30), (25, 30), (26, 30)], squash=0.8)
        cv = Canvas(FW, FH, None)
        # Z's float up and to the right, paper with an ink outline so they read on any background
        text(cv, 25, 8 - i, "Z", "paper")
        if i == 0:
            text(cv, 28, 2, "Z", "paper")
        out.append(over(g, outline([row[:] for row in cv.px])))
    return out


def write():
    out = []
    for i in range(2):
        g = mole(head=(0, 2), eye="down", brow="focus", mouth="flat",
                 claws=[(24 + i, 26), (25 + i, 26), (25 + i, 27)])
        book = prop({"paper": rect(23, 27, 31, 30), "fog": [(27, 27), (27, 28), (27, 29)],
                     "stone": [(24, 28), (25, 28), (28, 28), (29, 28 - i)]})
        quill = flat({"paper": [(27 + i, 22), (26 + i, 23), (28 + i, 21)], "ink": [(25 + i, 24), (24 + i, 25)]})
        out.append(over(over(g, book), quill))
    return out


def draw():
    out = []
    for i in range(2):
        g = mole(body=(-3, 0), head=(-4, 0), brow="up" if i else "focus", mouth="smile" if i else "flat",
                 claws=[(20, 24 - i), (21, 24 - i), (21, 25 - i)])
        # the easel stands one pixel further off and goes UNDER the mole, so his face stays in front of the canvas
        easel = prop({"loam": [(25, y) for y in range(26, 31)] + [(30, y) for y in range(26, 31)],
                      "paper": rect(23, 15, 31, 26), "sand": rect(23, 15, 31, 16)})
        paint = {"berry": [(25, 19), (26, 20)], "sky": [(28, 18)], "leaf": [(27, 22), (28, 22)]}
        if i:
            paint["gold"] = [(24, 21)]
        brush = flat({"loam": [(20 + i, 22 - i), (21 + i, 22 - i)], "gold" if i else "berry": [(22 + i, 21 - i)]})
        out.append(over(over(over(easel, flat(paint)), g), brush))
    return out


def build():
    out = []
    for i in range(2):
        up = i == 0
        g = mole(head=(0, 1), brow="focus", mouth="flat" if up else "open",
                 claws=[(23, 22), (24, 22), (24, 23)] if up else [(25, 25), (26, 25), (26, 26)])
        plank = prop({"topsoil": rect(22, 29, 32, 31), "sand": rect(22, 29, 32, 30)})
        if up:
            hammer = prop({"loam": [(24, 21), (25, 20), (26, 19)], "stone": rect(25, 16, 29, 19), "fog": [(25, 16), (26, 16)]})
        else:
            hammer = prop({"loam": [(26, 25), (27, 26)], "stone": rect(27, 26, 31, 29), "fog": [(27, 26), (28, 26)]})
            hammer = over(hammer, flat({"lamp": [(31, 24), (29, 23), (31, 27)]}))
        out.append(over(over(g, plank), hammer))
    return out


def coin(cx, cy, shine=False):
    """A big 6x6 coin, lit from the upper left, with an ink outline."""
    pts = {"gold": [], "lamp": [], "topsoil": []}
    for y in range(6):
        for x in range(6):
            if (x + 0.5 - 3) ** 2 + (y + 0.5 - 3) ** 2 < 9:
                k = "lamp" if x + y < 3 else ("topsoil" if x + y > 7 else "gold")
                pts[k].append((cx + x, cy + y))
    pts["topsoil"] += [(cx + 3, cy + 2), (cx + 3, cy + 3)]  # the stamp
    g = prop(pts)
    if shine:
        g = over(g, flat({"lamp": [(cx - 2, cy - 1), (cx - 3, cy - 1), (cx - 2, cy - 2), (cx - 2, cy),
                                   (cx + 8, cy + 1), (cx + 8, cy + 2), (cx + 7, cy + 2), (cx + 9, cy + 2),
                                   (cx + 8, cy + 3)]}))
    return g


def celebrate():
    """Crouch, leap with the coin held high, hang at the top, land. Reads as 'I got paid'."""
    out = []
    poses = [  # lift, squash, body_ry, coin raised?
        (0, 1.0, 6.0, False),
        (-3, -0.5, 7.6, True),
        (-5, -0.5, 7.6, True),
        (-1, 0.5, 6.8, True),
    ]
    for i, (lift, sq, ry, raised) in enumerate(poses):
        if raised:
            cy = 7 + lift
            claws = [(17, cy + 5), (18, cy + 5), (17, cy + 4), (24, cy + 5), (25, cy + 5), (25, cy + 4)]
        else:
            cy = 22
            claws = [(22, 27), (23, 27), (24, 27), (23, 26)]
        g = mole(body=(0, lift + (1 if i == 0 else 0)), body_ry=ry, head=(0, lift + (2 if i == 0 else 0)),
                 ear="perk", eye="happy", brow="up", mouth="open", claws=claws, foot=(0, min(0, lift + 1)), squash=sq)
        if raised:
            g = over(g, coin(18, cy, shine=(i == 2)))
            g = over(g, flat({"nose pink": claws}))
        else:
            g = over(g, coin(25, 24))
        if i == 0:  # anticipation dust
            g = over(g, flat({"sand": [(3, 30), (5, 29), (27, 30)]}))
        out.append(g)
    return out


def sulk():
    out = []
    for i in range(2):
        g = mole(body=(0, 1), body_ry=6.0, head=(-2, 4), ear="flat", eye="half", brow="sad", mouth="frown",
                 claws=[(23, 28), (24, 28), (24, 29)], squash=0.3)
        # the tiny violin, tucked under the snout and played very sadly
        violin = prop({"loam": rect(26, 26, 30, 30), "topsoil": [(26, 26), (27, 26)],
                       "clay": [(30, 25), (31, 24)]})
        bow = flat({"fog": [(23 + i, 23 - i), (24 + i, 24 - i), (25 + i, 25 - i), (26 + i, 26 - i)]})
        note = flat({"ink": [(28 - i, 14 - i), (28 - i, 15 - i), (27 - i, 16 - i), (29 - i, 13 - i)]})
        out.append(over(over(over(g, violin), bow), note))
    return out


def _eat(food):
    out = []
    for i in range(3):  # lift it, chomp, chew happily
        claws = [(25, 25), (26, 25), (26, 24)] if i == 0 else [(26, 24), (27, 24), (27, 23)]
        g = mole(head=(0, 1 if i == 1 else 0), eye="happy" if i == 2 else "open", brow="up",
                 mouth="open" if i == 1 else ("smile" if i == 2 else "o"), claws=claws)
        if food == "worm":
            pts = [(26, 22), (27, 21), (28, 22), (29, 23), (30, 22)] if i == 0 else ([(27, 23), (28, 22), (29, 23)] if i == 1 else [])
            g = over(g, prop({"nose pink": pts, "berry": pts[-1:]}) if pts else g)
        else:
            pts = [(26, 22), (27, 21), (28, 20), (29, 19), (30, 18)] if i == 0 else ([(27, 22), (28, 21)] if i == 1 else [])
            if pts:
                g = over(g, prop({"topsoil": pts, "leaf": [(31, 17)] if i == 0 else [], "sand": pts[:1]}))
        if i == 2:  # crumbs and a satisfied beat
            g = over(g, flat({"nose pink" if food == "worm" else "topsoil": [(29, 26), (30, 28)]}))
        out.append(g)
    return out


def eat():
    return _eat("worm")


def eat_root():
    return _eat("root")


STATES = [  # name, frames, frame rate, loop
    ("idle", idle, 2, True), ("walk", walk, 8, True), ("dig", dig, 10, True), ("carry", carry, 4, True),
    ("sleep", sleep, 1, True), ("write", write, 3, True), ("draw", draw, 3, True), ("build", build, 4, True),
    ("celebrate", celebrate, 8, False), ("sulk", sulk, 2, True),
    ("eat", eat, 4, False), ("eat_root", eat_root, 4, False),
]


# ------------------------------------------------------------------ export
def grid_to_rgba(g):
    img = Image.new("RGBA", (FW, FH), (0, 0, 0, 0))
    img.putdata([(*C[c], 255) if c else (0, 0, 0, 0) for row in g for c in row])
    return img


def build_all():
    return [(name, fn(), fps, loop) for name, fn, fps, loop in STATES]


def check(states):
    names = [s[0] for s in states]
    assert len(names) >= 10 and len(set(names)) == len(names)
    allowed = set(HEX)
    for name, frames, _, _ in states:
        assert 2 <= len(frames) <= 4, name
        for g in frames:
            assert len(g) == FH and all(len(r) == FW for r in g), name
            used = {c for r in g for c in r if c}
            assert used <= allowed, (name, used - allowed)
            assert sum(1 for r in g for c in r if c) > 120, f"{name}: frame nearly empty"
            assert any(g[BASE][x] or g[BASE - 1][x] for x in range(FW)) or name == "celebrate", f"{name}: not grounded"


def export(states, out):
    cols = max(len(f) for _, f, _, _ in states)
    sheet = Image.new("RGBA", (cols * FW, len(states) * FH), (0, 0, 0, 0))
    atlas = {"frames": {}, "meta": {"image": "mortimer.png", "size": {"w": sheet.width, "h": sheet.height},
                                    "scale": "1", "format": "RGBA8888", "facing": "right",
                                    "frame": {"w": FW, "h": FH, "feet_y": BASE}},
             "animations": {}}
    for r, (name, frames, fps, loop) in enumerate(states):
        keys = []
        for c, g in enumerate(frames):
            sheet.paste(grid_to_rgba(g), (c * FW, r * FH))
            key = f"{name}_{c}"
            keys.append(key)
            atlas["frames"][key] = {"frame": {"x": c * FW, "y": r * FH, "w": FW, "h": FH}, "rotated": False,
                                    "trimmed": False, "spriteSourceSize": {"x": 0, "y": 0, "w": FW, "h": FH},
                                    "sourceSize": {"w": FW, "h": FH}}
        atlas["animations"][name] = {"frames": keys, "frameRate": fps, "repeat": -1 if loop else 0}
    sheet.save(os.path.join(out, "mortimer.png"))
    with open(os.path.join(out, "mortimer.json"), "w") as f:
        json.dump(atlas, f, indent=2)
        f.write("\n")

    # labelled preview, x6 on paper
    s = 6
    lw = 150
    prev = Image.new("RGB", (lw + cols * (FW * s + 12) + 12, 70 + len(states) * (FH * s + 12)), C["paper"])
    d = ImageDraw.Draw(prev)
    d.text((12, 16), "Mortimer sprite sheet v0.1  ·  32×32 frames, facing right, shown ×6", font=font(26, True), fill=C["ink"])
    for r, (name, frames, fps, loop) in enumerate(states):
        y = 70 + r * (FH * s + 12)
        d.text((12, y + FH * s // 2 - 22), name, font=font(22, True), fill=C["ink"])
        d.text((12, y + FH * s // 2 + 6), f"{len(frames)} fr · {fps} fps", font=font(15), fill=C["stone"])
        for c, g in enumerate(frames):
            im = grid_to_rgba(g).resize((FW * s, FH * s), Image.NEAREST)
            x = lw + c * (FW * s + 12)
            d.rectangle([x - 1, y - 1, x + FW * s, y + FH * s], outline=C["fog"])
            prev.paste(im, (x, y), im)
    prev.save(os.path.join(out, "mortimer-preview.png"))

    # animated GIF: every state side by side, 2 rows of 5, x4, 100 ms ticks
    s, per_row = 4, 5
    cell_w, cell_h = FW * s + 16, FH * s + 34
    frames_out = []
    ticks = 24
    for t in range(ticks):
        im = Image.new("RGB", (per_row * cell_w, -(-len(states) // per_row) * cell_h), C["paper"])
        d = ImageDraw.Draw(im)
        for i, (name, frames, fps, loop) in enumerate(states):
            k = int(t * 0.1 * fps)
            k = k % len(frames) if loop else min(k, len(frames) - 1)
            spr = grid_to_rgba(frames[k]).resize((FW * s, FH * s), Image.NEAREST)
            x, y = (i % per_row) * cell_w + 8, (i // per_row) * cell_h + 4
            im.paste(spr, (x, y), spr)
            d.text((x, y + FH * s + 4), name, font=font(16, True), fill=C["ink"])
        frames_out.append(im)
    frames_out[0].save(os.path.join(out, "mortimer-preview.gif"), save_all=True, append_images=frames_out[1:],
                       duration=100, loop=0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(os.path.dirname(__file__), "..", "sprites"))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    states = build_all()
    check(states)
    export(states, a.out)
    n = sum(len(f) for _, f, _, _ in states)
    print(f"OK: {len(states)} states, {n} frames, all on palette. Wrote {os.path.abspath(a.out)}")


if __name__ == "__main__":
    main()
