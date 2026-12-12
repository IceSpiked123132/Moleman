"""Makes the link-preview picture (web/share.png, 1200 x 630) and the tab icon (web/favicon.png).

Drawn in Art's palette from Art's sprites: sky, the street, dithered soil with random grit (no tiles),
Mortimer big, and one of his real lines. Needs Pillow. Run from the repo root:  py web/tools/make_share.py
"""
import json
import os
import random

from PIL import Image, ImageDraw, ImageFont

WEB = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(WEB)
SPR = os.path.join(ROOT, "design", "sprites")
P = {
    "ink": "#1b1423", "night": "#2a2338", "stone": "#5a5672", "paper": "#f4ecd6", "clay": "#5e3a2e",
    "loam": "#8c5234", "topsoil": "#c07a42", "sand": "#e6b876", "moss": "#3e6a3e", "gold": "#f0b13b",
    "lamp": "#ffe48f", "berry": "#a8384a", "nose": "#ea8f9b", "sky": "#5c8fca", "skydeep": "#2f4f86", "paper2": "#e3d6b4",
}
B4 = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
QUOTE = ("Some anonymous admirer paid my rent, which is flattering and also suspicious, "
         "since nobody has ever admired me that quietly.")


def frame(sheet, name):
    j = json.load(open(os.path.join(SPR, f"{sheet}.json"), encoding="utf-8"))
    f = j["frames"][name]["frame"]
    im = Image.open(os.path.join(SPR, f"{sheet}.png")).convert("RGBA")
    return im.crop((f["x"], f["y"], f["x"] + f["w"], f["y"] + f["h"]))


def wrap(d, text, font, width):
    lines, line = [], ""
    for w in text.split():
        t = f"{line} {w}".strip()
        if d.textlength(t, font=font) > width and line:
            lines.append(line)
            line = w
        else:
            line = t
    return lines + [line]


def share():
    W, H, px = 1200, 630, 6
    im = Image.new("RGB", (W, H), P["night"])
    d = ImageDraw.Draw(im)

    def band(y0, y1, a, b):
        for y in range(y0, y1):
            t = (y - y0 + 0.5) / (y1 - y0)
            for x in range(W // px + 1):
                d.rectangle([x * px, y * px, x * px + px - 1, y * px + px - 1], fill=P[b] if t > (B4[y & 3][x & 3] + 0.5) / 16 else P[a])

    band(0, 40, "skydeep", "sky")
    band(40, 43, "moss", "moss")
    band(43, 50, "moss", "topsoil")
    band(50, 75, "topsoil", "topsoil")
    band(75, 92, "topsoil", "loam")
    band(92, 106, "loam", "clay")
    r = random.Random(21)
    for _ in range(110):
        x, y, t = r.randrange(W // px), r.randrange(52, 104), r.random()
        if t < 0.55:
            d.rectangle([x * px, y * px, x * px + 2 * px - 1, y * px + px - 1], fill=P["loam"] if y < 92 else P["clay"])
        elif t < 0.85:
            d.rectangle([x * px, y * px, x * px + 3 * px - 1, y * px + 2 * px - 1], fill=P["stone"])
            d.rectangle([x * px, y * px, x * px + px - 1, y * px + px - 1], fill=P["sand"])
        else:
            d.rectangle([x * px, y * px, x * px + 3 * px - 1, y * px + px - 1], fill=P["nose"])
    pix = ImageFont.truetype(os.path.join(WEB, "fonts", "PixelifySans-Regular.ttf"), 76)
    pix2 = ImageFont.truetype(os.path.join(WEB, "fonts", "PixelifySans-Regular.ttf"), 34)
    txt = ImageFont.truetype(os.path.join(WEB, "fonts", "AtkinsonHyperlegible-Regular.ttf"), 30)
    d.text((64, 46), "Mortimer the Mole", font=pix, fill=P["clay"])
    d.text((60, 42), "Mortimer the Mole", font=pix, fill=P["lamp"])
    d.text((62, 136), "A mole who runs his own life. Live, all day.", font=pix2, fill=P["paper"])
    # Mortimer, big, standing on the street
    m = frame("mortimer", "write_0").resize((32 * 8, 32 * 8), Image.NEAREST)
    im.paste(m, (W - 64 - 256, 240 - 256 + 20), m)
    # his line, in a bubble
    bx, by, bw = 60, 300, 760
    lines = wrap(d, f"“{QUOTE}”", txt, bw - 64)
    bh = 34 + len(lines) * 40 + 20
    d.rectangle([bx - 6, by - 6, bx + bw + 6, by + bh + 6], fill=P["ink"])
    d.rectangle([bx + 10, by + bh + 6, bx + bw + 12, by + bh + 12], fill=P["ink"])
    d.rectangle([bx, by, bx + bw, by + bh], fill=P["paper"])
    d.rectangle([bx, by + bh - 8, bx + bw, by + bh], fill=P["paper2"])
    for k, line in enumerate(lines):
        d.text((bx + 32, by + 24 + k * 40), line, font=txt, fill=P["ink"])
    d.rectangle([0, H - 70, W, H], fill=P["ink"])
    d.text((60, H - 56), "Nobody tells him what to do.", font=pix2, fill=P["gold"])
    d.text((60 + d.textlength("Nobody tells him what to do.  ", font=pix2), H - 56), "Fake money, real sulking.", font=pix2, fill=P["paper"])
    im.save(os.path.join(WEB, "share.png"), optimize=True)


def favicon():
    m = frame("mortimer", "idle_0")
    box = m.getbbox()
    m = m.crop(box)
    s = max(m.size)
    sq = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    sq.paste(m, ((s - m.width) // 2, (s - m.height) // 2))
    sq.resize((64, 64), Image.NEAREST).save(os.path.join(WEB, "favicon.png"), optimize=True)


if __name__ == "__main__":
    share()
    favicon()
    print("Wrote web/share.png and web/favicon.png")
