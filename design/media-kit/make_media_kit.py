"""Mortimer social media kit: avatar, YouTube banner, X header, share image. Needs Pillow.
Run from repo root:  py design/media-kit/make_media_kit.py   (writes PNGs next to this script)
Style: approved palette only, dithered soil with random grit (no tileset), real sprites, big pixels.
No creator name anywhere."""
import json, os, random
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SPR = os.path.join(ROOT, "design", "sprites")
FONTS = os.path.join(ROOT, "web", "fonts")
P = {"ink": "#1b1423", "night": "#2a2338", "stone": "#5a5672", "paper": "#f4ecd6", "paper2": "#e3d6b4", "clay": "#5e3a2e",
     "loam": "#8c5234", "topsoil": "#c07a42", "sand": "#e6b876", "moss": "#3e6a3e", "leaf": "#74a84e", "gold": "#f0b13b",
     "lamp": "#ffe48f", "berry": "#a8384a", "brick": "#d9533b", "nose": "#ea8f9b", "sky": "#5c8fca", "skydeep": "#2f4f86"}
B4 = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def frame(sheet, name):
    j = json.load(open(os.path.join(SPR, f"{sheet}.json"), encoding="utf-8"))
    f = j["frames"][name]["frame"]
    im = Image.open(os.path.join(SPR, f"{sheet}.png")).convert("RGBA")
    return im.crop((f["x"], f["y"], f["x"] + f["w"], f["y"] + f["h"]))


def font(n, size):
    return ImageFont.truetype(os.path.join(FONTS, n), size)


PIX = lambda s: font("PixelifySans-Regular.ttf", s)


def scene(nw, nh, s, horizon, seed, sky=True):
    """Native nw x nh grid, scale s. Sky above `horizon` (native rows), grass strip, dithered soil with grit below."""
    im = Image.new("RGB", (nw * s, nh * s), P["night"])
    d = ImageDraw.Draw(im)

    def band(y0, y1, a, b):
        for y in range(max(y0, 0), min(y1, nh)):
            t = (y - y0 + .5) / (y1 - y0)
            for x in range(nw):
                d.rectangle([x * s, y * s, x * s + s - 1, y * s + s - 1], fill=P[b] if t > (B4[y & 3][x & 3] + .5) / 16 else P[a])

    h = horizon
    band(0, h - 3, "skydeep", "sky")
    band(h - 3, h, "moss", "moss")
    band(h, h + 3, "moss", "topsoil")
    band(h + 3, h + (nh - h) // 3, "topsoil", "topsoil")
    band(h + (nh - h) // 3, h + 2 * (nh - h) // 3, "topsoil", "loam")
    band(h + 2 * (nh - h) // 3, nh, "loam", "clay")
    r = random.Random(seed)
    for _ in range(int(nw * (nh - h) * 0.014)):
        x, y, t = r.randrange(nw), r.randrange(h + 3, nh), r.random()
        c = P["loam"] if y < h + 2 * (nh - h) // 3 else P["clay"]
        if t < .55:
            d.rectangle([x * s, y * s, x * s + 2 * s - 1, y * s + s - 1], fill=c)
        elif t < .85:
            d.rectangle([x * s, y * s, x * s + 2 * s - 1, y * s + s - 1], fill=P["stone"])
            d.rectangle([x * s, y * s, x * s + s - 1, y * s + s - 1], fill=P["sand"])
        else:
            d.rectangle([x * s, y * s, x * s + 2 * s - 1, y * s + s - 1], fill=P["nose"])
    return im


def put(im, spr, x, y, k, flip=False):
    """Paste sprite scaled by k with its bbox bottom-centre at (x, y)."""
    box = spr.getbbox()
    c = spr.crop(box)
    if flip:
        c = c.transpose(Image.FLIP_LEFT_RIGHT)
    c = c.resize((c.width * k, c.height * k), Image.NEAREST)
    im.paste(c, (x - c.width // 2, y - c.height), c)
    return c.size


def shadowtext(d, xy, text, f, fill, shade=P["clay"], off=4, anchor="la"):
    d.text((xy[0] + off, xy[1] + off), text, font=f, fill=shade, anchor=anchor)
    d.text(xy, text, font=f, fill=fill, anchor=anchor)


def seal(im, cx, cy, u):
    """Wax seal, u = pixel size: berry disc, clay rim, brick glint, little drip, pressed paw mark."""
    d = ImageDraw.Draw(im)

    def px(xx, yy, c):
        d.rectangle([cx + xx * u, cy + yy * u, cx + xx * u + u - 1, cy + yy * u + u - 1], fill=P[c])
    for yy in range(-6, 8):
        for xx in range(-6, 7):
            q = xx * xx + yy * yy
            if q <= 36 or (abs(xx) <= 1 and 6 < yy <= 7):
                px(xx, yy, "clay" if q > 25 and yy < 7 else "berry")
    for xx, yy in [(-3, -3), (-2, -4), (-4, -2), (-3, -4)]:
        px(xx, yy, "brick")
    for xx, yy in [(-1, 1), (0, 1), (1, 1), (0, 2), (-3, -1), (-1, -2), (1, -2), (3, -1)]:
        px(xx, yy, "clay")


def coin(im, cx, cy, u):
    d = ImageDraw.Draw(im)
    for yy in range(-3, 4):
        for xx in range(-3, 4):
            if xx * xx + yy * yy <= 10:
                d.rectangle([cx + xx * u, cy + yy * u, cx + xx * u + u - 1, cy + yy * u + u - 1],
                            fill=P["lamp"] if (xx < 0 and yy < 0) else P["gold"] if xx * xx + yy * yy <= 6 else P["topsoil"])


def avatar(out):
    """800x800 close-up of his face (spectacles, nose), radial dithered glow, sparkles. Inside the round crop."""
    s, n = 8, 100
    im = Image.new("RGB", (n * s, n * s), P["night"])
    d = ImageDraw.Draw(im)
    rings = ["lamp", "gold", "topsoil", "loam", "clay"]
    for y in range(n):
        for x in range(n):
            r = ((x - 50) ** 2 + (y - 50) ** 2) ** .5 / 50 * (len(rings) - 1)
            r = min(r, len(rings) - 1.001)
            i = int(r)
            c = rings[i + 1] if (r - i) > (B4[y & 3][x & 3] + .5) / 16 else rings[i]
            d.rectangle([x * s, y * s, x * s + s - 1, y * s + s - 1], fill=P[c])
    f = frame("mortimer", "idle_0").crop((5, 12, 31, 30))
    k = 25
    f = f.resize((f.width * k, f.height * k), Image.NEAREST)
    im.paste(f, (400 - f.width // 2, 410 - f.height // 2), f)
    for cx, cy, u in [(150, 190, 8), (650, 170, 8), (120, 600, 6), (690, 620, 6)]:  # sparkles
        for dx, dy in [(0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (2, 0), (-2, 0), (0, 2), (0, -2)]:
            d.rectangle([cx + dx * u, cy + dy * u, cx + dx * u + u - 1, cy + dy * u + u - 1], fill=P["paper"] if (dx, dy) == (0, 0) else P["lamp"])
    im.save(out)
    return im


def banner(out, W, H, s, horizon, seed, title_px, tagline, mole_k, safe, note, note_px, note_y, tag_px=None):
    im = scene(W // s, H // s, s, horizon, seed)
    d = ImageDraw.Draw(im)
    sx0, sy0, sx1, sy1 = safe
    cx = (sx0 + sx1) // 2
    ft, fg = PIX(title_px), PIX(tag_px or title_px // 3)
    title = "Mortimer the Mole"
    tw = d.textlength(title, font=ft)
    mw = 26 * mole_k
    x0 = int(cx - (tw + mw + 30) / 2)
    ground = horizon * s + 3 * s
    ty = ground - mole_k * 24 - 20 - title_px - (tag_px or title_px // 3) - 24 if False else sy0 + 10
    shadowtext(d, (x0, ty), title, ft, P["lamp"], off=max(title_px // 16, 3))
    shadowtext(d, (x0 + 4, ty + title_px + 14), tagline, fg, P["paper"], off=max(title_px // 40, 2))
    put(im, frame("mortimer", "idle_0"), int(x0 + tw + 30 + mw / 2), ground + 6 * s, mole_k)
    # the Benefactor's note, on a paper card in the soil, with the wax seal
    fn = PIX(note_px)
    nw_ = int(d.textlength(note, font=fn))
    pad = note_px
    cw, ch = nw_ + pad * 3, note_px * 2 + pad
    bx, by = int(cx - cw / 2), note_y
    d.rectangle([bx - 6, by - 6, bx + cw + 6, by + ch + 6], fill=P["ink"])
    d.rectangle([bx, by, bx + cw, by + ch], fill=P["paper"])
    d.rectangle([bx, by + ch - 8, bx + cw, by + ch], fill=P["paper2"])
    d.text((bx + cw // 2, by + ch // 2), note, font=fn, fill=P["ink"], anchor="mm")
    im.save(out)
    return im


def main():
    avatar(os.path.join(HERE, "avatar-800.png"))
    Image.open(os.path.join(HERE, "avatar-800.png")).resize((400, 400), Image.NEAREST).save(os.path.join(HERE, "avatar-400.png"))
    note = "An anonymous AI mole. He trades on the market. Fake money."
    banner(os.path.join(HERE, "youtube-banner-2560x1440.png"), 2560, 1440, 8, 90, 5, 120, "A mole who runs his own life. Live, all day.", 12,
           (507, 508, 2053, 932), note, 32, 822, tag_px=44)
    banner(os.path.join(HERE, "x-header-1500x500.png"), 1500, 500, 5, 62, 7, 84, "Fake money. Real sulking. Live 24/7.", 7,
           (0, 20, 1500, 330), "Anonymous AI mole. Trades on the market. Fake money.", 22, 385, tag_px=32)
    banner(os.path.join(HERE, "share-1200x630.png"), 1200, 630, 6, 66, 9, 80, "A mole who runs his own life. Live, all day.", 9,
           (0, 40, 1200, 380), "Anonymous AI mole. Trades on the market. Fake money.", 26, 470, tag_px=30)


if __name__ == "__main__":
    main()
    print("media kit written to", HERE)
