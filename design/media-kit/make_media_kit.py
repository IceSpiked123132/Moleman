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


TOWN = os.path.join(ROOT, "design", "town", "town-960x180.png")


def home(W, H, s, x0, top_ext):
    """Mortimer's real home screen (town-960x180.png, middle 320 px) cropped to x0.., pasted under a sky extension."""
    nw, nh = W // s, H // s
    t = Image.open(TOWN).convert("RGB").crop((320 + x0, 0, 320 + x0 + nw, nh - top_ext))
    im = Image.new("RGB", (nw, nh), P["skydeep"])
    im.paste(t, (0, top_ext))
    im = im.resize((W, H), Image.NEAREST)
    d = ImageDraw.Draw(im)
    r = random.Random(4)
    for _ in range(max(3, nw // 40)):  # little pixel clouds in the sky extension
        cx, cy, w = r.randrange(nw - 12) * s, r.randrange(2, max(3, top_ext - 6)) * s, r.randrange(7, 12)
        for k in range(3):
            d.rectangle([cx + (k * 2) * s, cy + (k % 2) * s * 0, cx + (w - k * 2) * s, cy + s * (2 - k % 2)], fill=P["paper"]) if False else None
        d.rectangle([cx + 2 * s, cy, cx + (w - 2) * s, cy + s - 1], fill=P["paper"])
        d.rectangle([cx, cy + s, cx + w * s, cy + 2 * s - 1], fill=P["paper"])
    return im


def banner(out, W, H, s, x0, top_ext, ground_row, title_px, tag_px, tagline, title_y, tag_y, cast, cx_title=None, plate=False):
    """cast = [(sheet, frame, x_px, scale, flip)] standing on ground_row (native rows from top)."""
    im = home(W, H, s, x0, top_ext)
    d = ImageDraw.Draw(im)
    cx = cx_title if cx_title is not None else W // 2
    ft, fg = PIX(title_px), PIX(tag_px)
    if plate:  # a dark sign behind the words so the busy town does not fight them
        tw = max(d.textlength("Mortimer the Mole", font=ft), d.textlength(tagline, font=fg))
        box = [cx - tw / 2 - 40, title_y - 14, cx + tw / 2 + 40, tag_y + tag_px + 22]
        d.rectangle(box, fill=P["ink"], outline=P["clay"], width=8)
    shadowtext(d, (cx, title_y), "Mortimer the Mole", ft, P["lamp"], shade=P["ink"], off=max(title_px // 14, 3), anchor="ma")
    shadowtext(d, (cx, tag_y), tagline, fg, P["paper"], shade=P["ink"], off=max(tag_px // 14, 2), anchor="ma")
    gy = (ground_row + top_ext) * s + 3 * s
    for sheet, name, x, k, flip in cast:
        put(im, frame(sheet, name), x, gy + 4 * k, k, flip)
    im.save(out)
    return im


def main():
    avatar(os.path.join(HERE, "avatar-800.png"))
    Image.open(os.path.join(HERE, "avatar-800.png")).resize((400, 400), Image.NEAREST).save(os.path.join(HERE, "avatar-400.png"))
    tag = "An autonomous AI mole who trades on the market."
    banner(os.path.join(HERE, "youtube-banner-2560x1440.png"), 2560, 1440, 8, 0, 40, 66, 112, 46, tag, 530, 664,
           [("traders", "pip_idle_0", 470, 9, False), ("mortimer", "idle_0", 1100, 10, False), ("traders", "vole_idle_0", 2130, 9, True)], plate=True)
    banner(os.path.join(HERE, "x-header-1500x500.png"), 1500, 500, 5, 10, 26, 66, 84, 32, tag, 30, 135,
           [("mortimer", "idle_0", 1010, 6, False), ("traders", "vole_idle_0", 1290, 5, True)], cx_title=750)
    banner(os.path.join(HERE, "share-1200x630.png"), 1200, 630, 6, 60, 30, 66, 88, 30, tag, 50, 160,
           [("mortimer", "idle_0", 780, 8, False), ("traders", "pip_idle_0", 1050, 6, False)])


if __name__ == "__main__":
    main()
    print("media kit written to", HERE)
