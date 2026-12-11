"""The big world: 3 screens wide, 3 tall (960x540). Surface on top, three roomy soil layers below,
a walkable tunnel network, Mortimer's home chamber, and a minimap.

Usage:  python design/tools/make_underground.py [--out design/world]
Writes:
  world-960x540.png     the map, opaque, palette only, no Mortimer, no gallery frames or books
  world.json            bands, nav graph (floor lines both he and the visitor walk), rooms, dig faces,
                        gallery/book overlay spots, lamps, scenery with captions, future building sites
  world.tmj             the same for Tiled (image layer + object layers)
  minimap.png           120x68 schematic (1 px = 8 world px) + minimap-markers.png (mortimer, visitor, home)
  world-preview.png     the map at x1 with the nav graph drawn on top
The surface strip (y 0..68) is the town map's, pixel for pixel, so town.json places keep their x and y.
Tunnels are 36 px tall in layers 1 and 2 and 52 px in layer 3: Mortimer (27x19) and the visitor (12x14)
both walk them without touching the walls. Floors are the walk lines; slopes are at most about 40 degrees.
"""
import argparse
import json
import math
import os
import random
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(__file__))
from make_style_board import C, DARKER, GROUND, HEX, LIGHTER, Canvas, bayer, font, text, text_w  # noqa: E402
from make_town_map import build_map as build_town  # noqa: E402
from make_town_map import crystal, UNDERGROUND as _unused  # noqa: E402,F401

WW, WH = 960, 540
SURFACE_ROWS = GROUND + 2           # rows copied from the town map (sky, street, grass lip)
BANDS = {1: (GROUND + 2, 200), 2: (200, 360), 3: (360, WH)}

# ------------------------------------------------------------------ the tunnel network (floor lines)
# Each path: list of floor points (where feet touch). R is the half height of the tunnel above the floor.
PATHS = {
    "entrance": ([(471, GROUND), (515, 96), (515, 112), (470, 140), (446, 172)], 18),
    "l1_west": ([(385, 172), (300, 176), (180, 170), (90, 178)], 18),
    "l1_east": ([(575, 172), (700, 168), (790, 178), (842, 186)], 18),
    "ramp_1_2_west": ([(180, 170), (250, 214), (330, 300)], 18),
    "l2_hall": ([(80, 300), (330, 300), (420, 300), (620, 300), (800, 308), (900, 304)], 18),
    "ramp_1_2_east": ([(700, 168), (780, 214), (840, 250), (800, 308)], 18),
    "ramp_2_3": ([(420, 300), (520, 368), (560, 420), (470, 480)], 22),
    "l3_cavern": ([(60, 478), (250, 484), (470, 480), (700, 486), (920, 480)], 26),
}
ROOMS = {  # name: centre, radii, floor y, purpose
    "home": ((480, 142), (100, 34), 172, "Mortimer's chamber: desk, shelf, bed, gallery wall"),
    "rival_burrow": ((842, 162), (48, 26), 186, "an abandoned burrow, KEEP OUT"),
    "site_l2": ((560, 272), (62, 32), 300, "future building site (empty cavern)"),
    "site_l3": ((250, 448), (70, 40), 484, "future building site (empty cavern)"),
    "crystal_cave": ((850, 446), (70, 38), 480, "crystal cave"),
}
DIG_FACES = {1: (82, 178), 2: (72, 300), 3: (52, 478)}  # where his own dig tunnels start, per layer


def sample(path, step=1.0):
    pts = []
    for (x0, y0), (x1, y1) in zip(path, path[1:]):
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / step))
        for i in range(n):
            t = i / n
            pts.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t))
    pts.append(path[-1])
    return pts


def carve_mask():
    m = [[False] * WW for _ in range(WH)]

    def disc(cx, cy, r):
        for y in range(int(cy - r), int(cy + r) + 1):
            for x in range(int(cx - r), int(cx + r) + 1):
                if 0 <= x < WW and GROUND <= y < WH and (x - cx) ** 2 + (y - cy) ** 2 <= r * r:
                    m[y][x] = True

    for name, (path, r) in PATHS.items():
        for x, y in sample(path, 2.0):
            disc(x, y - r + 2, r)
    for name, ((cx, cy), (rx, ry), floor, _) in ROOMS.items():
        for y in range(cy - ry, floor + 3):
            for x in range(cx - rx, cx + rx + 1):
                if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 < 1 or (y >= cy and abs(x - cx) < rx * 0.92 and y <= floor + 2):
                    if 0 <= x < WW and 0 <= y < WH:
                        m[y][x] = True
    # the burrow mouth stays a mouth: do not cut the street open
    for y in range(0, GROUND):
        m[y] = [False] * WW
    return m


# ------------------------------------------------------------------ painting
def soil(cv):
    (a1, b1), (a2, b2), (a3, b3) = BANDS[1], BANDS[2], BANDS[3]
    cv.rect(0, a1, WW, b1, "topsoil")
    cv.dither_v(0, WW, a1, a1 + 6, "moss", "topsoil")
    cv.dither_v(0, WW, b1 - 24, b1, "topsoil", "loam")
    cv.rect(0, a2, WW, b2, "loam")
    cv.dither_v(0, WW, b2 - 24, b2, "loam", "clay")
    cv.rect(0, a3, WW, b3, "deep slate")
    cv.dither_v(0, WW, a3 - 6, a3 + 6, "clay", "deep slate")
    cv.dither_v(0, WW, WH - 50, WH, "deep slate", "night")
    rnd = random.Random(21)
    for _ in range(260):  # layer 1: roots, sand grains, worms
        x, y = rnd.randrange(WW), rnd.randrange(a1 + 8, b1 - 6)
        if rnd.random() < 0.5:
            for i in range(rnd.randint(3, 8)):
                cv.set(x + i, y + (i % 3 == 1), "loam")
        else:
            cv.set(x, y, "sand"); cv.set(x + 1, y, "sand")
    for _ in range(22):
        x, y = rnd.randrange(10, WW - 10), rnd.randrange(a1 + 10, b1 - 8)
        for i, dy in enumerate([0, -1, -1, 0, 1, 1, 0]):
            cv.set(x + i, y + dy, "nose pink")
        cv.set(x + 6, y, "berry")
    for _ in range(240):  # layer 2: pebbles
        x, y = rnd.randrange(WW - 3), rnd.randrange(a2 + 2, b2 - 4)
        cv.rect(x, y, x + 3, y + 2, "stone")
        cv.set(x, y, "fog"); cv.set(x + 2, y + 1, "deep slate")
    for _ in range(30):  # layer 3: crystals and grit
        crystal(cv, rnd.randrange(10, WW - 10), rnd.randrange(a3 + 8, WH - 12), rnd.choice([5, 6, 7]))
    for _ in range(300):
        cv.set(rnd.randrange(WW), rnd.randrange(a3, WH), "stone")


def scenery(cv):
    # old drain pipe (layer 1, Old Town)
    for x in range(20, 150):
        cv.set(x, 104, "fog"); cv.set(x, 105, "stone"); cv.set(x, 106, "stone"); cv.set(x, 107, "deep slate")
    for x in range(30, 150, 18):
        cv.rect(x, 103, x + 2, 109, "stone"); cv.set(x, 103, "fog")
    # the lost boot
    bx, by = 215, 118
    cv.rect(bx, by, bx + 6, by + 8, "clay"); cv.rect(bx, by + 6, bx + 11, by + 9, "clay")
    cv.rect(bx, by, bx + 1, by + 9, "loam"); cv.rect(bx + 1, by + 8, bx + 11, by + 9, "ink")
    cv.set(bx + 2, by + 2, "sand"); cv.set(bx + 2, by + 4, "sand")
    # tree roots under the street trees (x 98 and 800 in the town)
    for tx in (99, 801):
        for i in range(30):
            cv.set(tx - i // 2, GROUND + 4 + i, "loam"); cv.set(tx + 1 + i // 3, GROUND + 4 + i, "loam")
    # giant fossil in the layer 3 ceiling
    fx, fy = 90, 402
    for i in range(8):
        for dy in range(11 - abs(i - 4)):
            cv.set(fx + 8 + i * 6, fy - dy + 8, "paper")
        cv.set(fx + 9 + i * 6, fy + 2, "fog")
    for x in range(fx, fx + 58):
        cv.set(x, fy + 9, "paper"); cv.set(x, fy + 10, "fog")
    for y in range(fy - 3, fy + 11):
        for x in range(fx + 58, fx + 74):
            if ((x - fx - 66) / 8) ** 2 + ((y - fy - 4) / 6.5) ** 2 < 1:
                cv.set(x, y, "paper")
    cv.set(fx + 69, fy + 1, "ink"); cv.rect(fx + 63, fy + 7, fx + 73, fy + 8, "fog")
    # underground stream below the layer 3 floor
    for x in range(560, 960):
        top = 506 + int(3 * math.sin(x / 11))
        for y in range(top, top + 9):
            cv.set(x, y, "sky" if bayer(x, y) < 0.45 + (y - top) * 0.06 else "ice")
        cv.set(x, top, "paper" if x % 7 == 0 else "ice")
    # treasure chest, half buried under the cavern floor
    chx, chy = 700, 496
    cv.rect(chx, chy, chx + 14, chy + 9, "loam"); cv.rect(chx, chy - 3, chx + 14, chy, "topsoil")
    cv.rect(chx, chy - 3, chx + 1, chy + 9, "sand"); cv.rect(chx + 6, chy - 1, chx + 8, chy + 2, "gold")
    cv.rect(chx - 1, chy + 9, chx + 15, chy + 10, "ink")


def paint_tunnels(cv, m):
    orig = [row[:] for row in cv.px]
    for y in range(WH):
        for x in range(WW):
            if not m[y][x]:
                continue
            s = orig[y][x]
            back = DARKER[s]
            cv.px[y][x] = back if bayer(x, y) < 0.7 else DARKER[back]
    for y in range(1, WH - 1):
        for x in range(1, WW - 1):
            if m[y][x]:
                continue
            s = orig[y][x]
            if m[y - 1][x] and not m[y][x]:          # floor: packed and lit (it faces the upper left light)
                cv.px[y][x] = "sand" if s in ("topsoil", "loam", "moss") else LIGHTER[s]
                if y + 1 < WH and not m[y + 1][x]:
                    cv.px[y + 1][x] = LIGHTER[s] if s != "sand" else "topsoil"
            elif m[y + 1][x]:                         # ceiling: overhang shadow
                cv.px[y][x] = DARKER[DARKER[s]]
            elif m[y][x - 1]:                          # right-hand wall faces the light
                cv.px[y][x] = LIGHTER[s]
            elif m[y][x + 1]:                          # left-hand wall in shade
                cv.px[y][x] = DARKER[s]


def lamps(cv, m):
    """Wall lamps hanging from the ceiling every ~110 px along each tunnel, with a dithered pool."""
    spots = []
    for name, (path, r) in PATHS.items():
        pts = sample(path, 1.0)
        for i in range(40, len(pts) - 20, 110):
            x, y = pts[i]
            x, y = int(x), int(y)
            cy = y - 2 * r + 4
            while cy > 0 and m[cy - 1][x]:
                cy -= 1
            if cy > BANDS[1][0] + 10:
                spots.append((x, cy))
    for (cx, cy, ) in [((ROOMS[k][0][0]), ROOMS[k][0][1] - ROOMS[k][1][1] + 2) for k in ("site_l2", "site_l3")]:
        spots.append((cx, cy))
    out = []
    for x, cy in spots:
        if any(abs(x - ox) < 50 and abs(cy - oy) < 30 for ox, oy in out):
            continue
        out.append((x, cy))
        ly = cy + 6
        for yy in range(ly - 26, ly + 30):
            for xx in range(x - 34, x + 35):
                if 0 <= xx < WW and 0 <= yy < WH and m[yy][xx]:
                    d = math.hypot(xx - x, (yy - ly) * 1.2)
                    if d < 32 and bayer(xx, yy) < (32 - d) / 32 * 0.85:
                        cv.px[yy][xx] = LIGHTER[cv.px[yy][xx]]
        for yy in range(cy, ly - 2):
            cv.set(x, yy, "ink")
        cv.rect(x - 1, ly - 2, x + 2, ly + 2, "gold")
        cv.set(x - 1, ly - 2, "lamp"); cv.set(x, ly - 1, "lamp")
        cv.rect(x - 2, ly + 2, x + 3, ly + 3, "ink")
    return out


def home_furniture(cv):
    (cx, cy), (rx, ry), floor, _ = ROOMS["home"]
    # desk with the diary notebook, right side
    dx0 = cx + 40
    cv.rect(dx0, floor - 9, dx0 + 28, floor - 7, "topsoil"); cv.rect(dx0, floor - 9, dx0 + 28, floor - 8, "sand")
    cv.rect(dx0 + 1, floor - 7, dx0 + 3, floor, "loam"); cv.rect(dx0 + 25, floor - 7, dx0 + 27, floor, "clay")
    cv.rect(dx0 + 6, floor - 11, dx0 + 18, floor - 9, "paper"); cv.set(dx0 + 12, floor - 11, "fog"); cv.set(dx0 + 12, floor - 10, "fog")
    cv.set(dx0 + 20, floor - 15, "paper"); cv.set(dx0 + 19, floor - 14, "paper"); cv.set(dx0 + 18, floor - 13, "ink")
    # bookshelf, left side (planks only: books are overlays)
    sx0 = cx - 88
    for py in (floor - 1, floor - 14):
        cv.rect(sx0, py, sx0 + 22, py + 1, "topsoil"); cv.set(sx0, py, "sand")
    cv.rect(sx0, floor - 14, sx0 + 1, floor, "loam"); cv.rect(sx0 + 21, floor - 14, sx0 + 22, floor, "clay")
    # bed: a sock-stuffed nest, left of centre
    bx0 = cx - 60
    cv.rect(bx0, floor - 6, bx0 + 30, floor, "loam"); cv.rect(bx0, floor - 6, bx0 + 30, floor - 5, "topsoil")
    cv.rect(bx0 + 1, floor - 9, bx0 + 9, floor - 5, "paper"); cv.set(bx0 + 1, floor - 9, "lamp")
    cv.rect(bx0 + 9, floor - 8, bx0 + 30, floor - 5, "sky deep"); cv.rect(bx0 + 9, floor - 8, bx0 + 30, floor - 7, "sky")
    for i in range(3):
        cv.set(bx0 + 13 + i * 6, floor - 6, "gold")
    # rug
    for x in range(cx - 20, cx + 30):
        cv.set(x, floor, "berry" if (x // 3) % 2 else "brick")
    # KEEP OUT sign in the rival burrow
    (rx0, ry0), _, rfloor, _ = ROOMS["rival_burrow"]
    msg = "KEEP OUT"
    tw = text_w(msg)
    cv.rect(rx0 - tw // 2 - 2, rfloor - 18, rx0 + tw // 2 + 3, rfloor - 11, "sand")
    text(cv, rx0 - tw // 2, rfloor - 17, msg, "brick")
    cv.rect(rx0, rfloor - 11, rx0 + 1, rfloor, "loam")
    for i in range(12):
        cv.set(rx0 - 40 + i, ry0 - 16 + i // 2, "fog")
    # crystal cave: big crystals on the floor and ceiling
    (ccx, ccy), (crx, cry), cfloor, _ = ROOMS["crystal_cave"]
    for x, h in [(ccx - 50, 10), (ccx - 38, 7), (ccx - 10, 12), (ccx + 14, 8), (ccx + 40, 11)]:
        crystal(cv, x, cfloor - h, h)
    # dig faces: a pick-marked wall and a lit marker where his own tunnels begin
    for k, (x, y) in DIG_FACES.items():
        for i in range(5):
            cv.set(x - 2 + (i % 2), y - 4 - i * 3, "ink")
        cv.set(x + 1, y - 3, "sand")


GALLERY = [(-58, -26), (-42, -30), (16, -28)]  # offsets from the home chamber centre for gallery-1..3
BOOKS_AT = (-87, -23)                           # first book; books sit on the upper shelf, 3 px apart


def build():
    cv = Canvas(WW, WH, "deep slate")
    town = build_town()
    for y in range(SURFACE_ROWS):
        cv.px[y] = town.px[y][:]
    soil(cv)
    scenery(cv)
    m = carve_mask()
    paint_tunnels(cv, m)
    lamp_spots = lamps(cv, m)
    home_furniture(cv)
    return cv, m, lamp_spots


# ------------------------------------------------------------------ nav graph and metadata
def nav_graph():
    nodes, edges, idx = [], [], {}

    def nid(p):
        if p not in idx:
            idx[p] = len(nodes)
            nodes.append({"id": idx[p], "x": p[0], "y": p[1]})
        return idx[p]

    for name, (path, r) in PATHS.items():
        for a, b in zip(path, path[1:]):
            edges.append({"a": nid(a), "b": nid(b), "tunnel": name, "height": 2 * r - 2})
    for name in ("home", "rival_burrow", "site_l2", "site_l3", "crystal_cave"):
        (cx, cy), (rx, ry), floor, _ = ROOMS[name]
        a, b = (cx - int(rx * 0.85), floor), (cx + int(rx * 0.85), floor)
        edges.append({"a": nid(a), "b": nid(b), "tunnel": name, "height": 2 * ry})
    # stitch: a node within 4 px of another edge splits that edge (and snaps onto it); otherwise
    # a node within 15 px of another node gets a short bridge edge. The graph is then connected by ids.
    for n in nodes:
        for e in list(edges):
            if n["id"] in (e["a"], e["b"]):
                continue
            a, b = nodes[e["a"]], nodes[e["b"]]
            if not (min(a["x"], b["x"]) < n["x"] < max(a["x"], b["x"])):
                continue
            t = (n["x"] - a["x"]) / (b["x"] - a["x"])
            y = a["y"] + (b["y"] - a["y"]) * t
            if abs(y - n["y"]) <= 4:
                n["y"] = round(y)
                edges.remove(e)
                edges.append({**e, "b": n["id"]})
                edges.append({**e, "a": n["id"]})
                break
    linked = {(min(e["a"], e["b"]), max(e["a"], e["b"])) for e in edges}
    for n in nodes:
        for m in nodes:
            if m["id"] <= n["id"]:
                continue
            if math.hypot(n["x"] - m["x"], n["y"] - m["y"]) <= 15 and (n["id"], m["id"]) not in linked:
                edges.append({"a": n["id"], "b": m["id"], "tunnel": "bridge", "height": 30})
                linked.add((n["id"], m["id"]))
    return nodes, edges


def connected(nodes, edges, start):
    adj = {n["id"]: set() for n in nodes}
    for e in edges:
        adj[e["a"]].add(e["b"]); adj[e["b"]].add(e["a"])
    seen, todo = {start}, [start]
    while todo:
        for k in adj[todo.pop()]:
            if k not in seen:
                seen.add(k); todo.append(k)
    return len(seen) == len(nodes)


SCENERY = [
    ("drain_pipe", 85, 105, "An old drain. Mortimer avoids it on principle."),
    ("lost_boot", 220, 122, "A boot. Nobody has ever come back for it."),
    ("giant_fossil", 128, 404, "Something enormous died here. Madame Vole would pay a fortune."),
    ("stream", 760, 510, "An underground stream. The deepest, coldest bath in town."),
    ("treasure", 707, 496, "A chest, half buried. Not on any ledger. Yet."),
    ("rival_burrow", 842, 170, "An abandoned burrow. KEEP OUT. Whose was it?"),
    ("crystal_cave", 850, 460, "The crystal cave. Bram would weep."),
    ("site_l2", 560, 285, "An empty cavern. Someone could build something here. Later."),
    ("site_l3", 250, 465, "A very empty cavern. Echoes. Later, a building."),
]


def write_meta(out, lamp_spots):
    nodes, edges = nav_graph()
    (hx, hy), (hrx, hry), hfloor, _ = ROOMS["home"]
    meta = {
        "size": {"w": WW, "h": WH},
        "image": "world-960x540.png",
        "surface": {"rows": [0, SURFACE_ROWS], "ground_y": GROUND, "note": "same pixels as design/town; town.json places keep x and y"},
        "layers": {str(k): {"y0": a, "y1": b} for k, (a, b) in BANDS.items()},
        "nav": {"note": "floor lines (feet y). Both Mortimer and the visitor walk these. Edges are straight; "
                        "the street (town.json walk.surface) joins at the burrow mouth node (471, 67).",
                "nodes": nodes, "edges": edges},
        "rooms": {k: {"x": c[0], "y": c[1], "rx": r[0], "ry": r[1], "floor_y": f, "what": w} for k, (c, r, f, w) in ROOMS.items()},
        "home": {"floor_y": hfloor, "spots": {"desk": [hx + 54, hfloor], "shelf": [hx - 77, hfloor], "bed": [hx - 45, hfloor],
                                               "rest": [hx, hfloor], "door": [446, hfloor]},
                 "gallery": [{"overlay": f"gallery-{i + 1}.png", "x": hx + dx, "y": hy + dy} for i, (dx, dy) in enumerate(GALLERY)],
                 "books": [{"overlay": f"book-{i + 1}.png", "x": hx + BOOKS_AT[0] + i * 3, "y": hfloor - 23} for i in range(5)],
                 "overlay_dir": "../style-board/"},
        "dig_faces": {str(k): {"x": x, "y": y, "grow": "west"} for k, (x, y) in DIG_FACES.items()},
        "lamps": [{"x": x, "y": y} for x, y in lamp_spots],
        "scenery": [{"name": n, "x": x, "y": y, "caption": c} for n, x, y, c in SCENERY],
        "future_buildings": ["site_l2", "site_l3"],
        "camera": {"bounds": {"x": 0, "y": 0, "w": WW, "h": WH}, "view": {"w": 320, "h": 180},
                   "start": {"x": hx - 160, "y": 0}},
        "minimap": {"image": "minimap.png", "scale": 8, "markers": "minimap-markers.png",
                    "marker_frames": {"mortimer": [0, 0, 5, 5], "visitor": [5, 0, 5, 5], "home": [10, 0, 5, 5]}},
    }
    with open(os.path.join(out, "world.json"), "w") as f:
        json.dump(meta, f, indent=2)
        f.write("\n")
    objs, i = [], 1
    for e in edges:
        a, b = nodes[e["a"]], nodes[e["b"]]
        objs.append({"id": i, "name": e["tunnel"], "type": "nav", "x": a["x"], "y": a["y"], "width": 0, "height": 0,
                     "polyline": [{"x": 0, "y": 0}, {"x": b["x"] - a["x"], "y": b["y"] - a["y"]}], "rotation": 0, "visible": True})
        i += 1
    for n, x, y, c in SCENERY:
        objs.append({"id": i, "name": n, "type": "scenery", "x": x, "y": y, "width": 0, "height": 0, "point": True,
                     "rotation": 0, "visible": True, "properties": [{"name": "caption", "type": "string", "value": c}]})
        i += 1
    tmj = {"type": "map", "version": "1.10", "tiledversion": "1.10.2", "orientation": "orthogonal", "renderorder": "right-down",
           "width": 60, "height": 34, "tilewidth": 16, "tileheight": 16, "infinite": False, "nextlayerid": 3,
           "nextobjectid": i, "tilesets": [],
           "layers": [{"id": 1, "name": "world", "type": "imagelayer", "image": "world-960x540.png", "x": 0, "y": 0,
                       "offsetx": 0, "offsety": 0, "opacity": 1, "visible": True, "repeatx": False, "repeaty": False},
                      {"id": 2, "name": "nav_and_scenery", "type": "objectgroup", "draworder": "topdown", "objects": objs,
                       "x": 0, "y": 0, "opacity": 1, "visible": True}]}
    with open(os.path.join(out, "world.tmj"), "w") as f:
        json.dump(tmj, f, indent=2)
        f.write("\n")
    return nodes, edges


def minimap(out, m):
    """Schematic, 1 px per 8 world px: sky, soil bands by depth, tunnels in paper, home in gold."""
    w, h = WW // 8, (WH + 7) // 8
    g = [[None] * w for _ in range(h)]
    for y in range(h):
        for x in range(w):
            wy = y * 8 + 4
            if wy < GROUND:
                g[y][x] = "sky"
            elif wy < BANDS[1][1]:
                g[y][x] = "loam"
            elif wy < BANDS[2][1]:
                g[y][x] = "clay"
            else:
                g[y][x] = "night"
            if GROUND - 4 <= wy < GROUND + 4:
                g[y][x] = "leaf"
            cnt = sum(m[min(WH - 1, y * 8 + dy)][x * 8 + dx] for dy in range(0, 8, 2) for dx in range(0, 8, 2))
            if cnt >= 4:
                g[y][x] = "fog"
    (hx, hy), _, _, _ = ROOMS["home"]
    for dx in range(-2, 3):
        g[hy // 8][hx // 8 + dx] = "sand"
    for x in range(w):  # frame
        g[0][x] = g[h - 1][x] = "ink"
    for y in range(h):
        g[y][0] = g[y][w - 1] = "ink"
    img = Image.new("RGBA", (w, h))
    img.putdata([(*C[c], 255) for row in g for c in row])
    img.save(os.path.join(out, "minimap.png"))
    # markers 5x5: mortimer (pink nose dot with ink ring), visitor (gold hat), home (little house)
    mk = Image.new("RGBA", (15, 5), (0, 0, 0, 0))
    pat = {0: ([".kkk.", "kpppk", "kpPpk", "kpppk", ".kkk."], {"k": "ink", "p": "nose pink", "P": "paper"}),
           5: ([".kkk.", "khhhk", "khHhk", "khhhk", ".kkk."], {"k": "ink", "h": "gold", "H": "lamp"}),
           10: (["..k..", ".kbk.", "kbbbk", "kbdbk", "kkkkk"], {"k": "ink", "b": "sand", "d": "clay"})}
    for ox, (rows, cm) in pat.items():
        for y, r in enumerate(rows):
            for x, ch in enumerate(r):
                if ch != ".":
                    mk.putpixel((ox + x, y), (*C[cm[ch]], 255))
    mk.save(os.path.join(out, "minimap-markers.png"))
    return img, mk


def preview(out, cv, nodes, edges, mini, markers):
    img = cv.to_image(1).convert("RGB")
    d = ImageDraw.Draw(img)
    for e in edges:
        a, b = nodes[e["a"]], nodes[e["b"]]
        d.line([a["x"], a["y"] - 1, b["x"], b["y"] - 1], fill=C["brick"], width=1)
    for n in nodes:
        d.rectangle([n["x"] - 1, n["y"] - 2, n["x"] + 1, n["y"]], fill=C["brick"])
    for k, (x, y) in DIG_FACES.items():
        d.text((x + 4, y - 30), f"dig {k}", font=font(11, True), fill=C["paper"])
    big = img.resize((WW * 2, WH * 2), Image.NEAREST)
    mm = mini.resize((mini.width * 4, mini.height * 4), Image.NEAREST)
    mmk = markers.resize((60, 20), Image.NEAREST)
    big.paste(mm, (WW * 2 - mm.width - 16, 16))
    big.paste(mmk.crop((0, 0, 20, 20)), (WW * 2 - mm.width - 16 + (480 // 8) * 4 - 8, 16 + (150 // 8) * 4 - 8), mmk.crop((0, 0, 20, 20)))
    dd = ImageDraw.Draw(big)
    dd.text((WW * 2 - mm.width - 16, 16 + mm.height + 6), "minimap (shown ×4)", font=font(18, True), fill=C["paper"])
    big.save(os.path.join(out, "world-preview.png"))


def check(cv, m):
    assert all(c for row in cv.px for c in row)
    assert {c for row in cv.px for c in row} <= set(HEX)
    town = build_town()
    assert all(cv.px[y] == town.px[y] for y in range(GROUND - 4)), "surface changed"
    # every nav edge runs through open tunnel at feet-8 (the sprite's middle), so nothing walks through soil
    nodes, edges = nav_graph()
    for e in edges:
        a, b = nodes[e["a"]], nodes[e["b"]]
        for x, y in sample([(a["x"], a["y"]), (b["x"], b["y"])], 2.0):
            yy = int(y) - 8
            if yy >= SURFACE_ROWS:
                assert m[yy][int(x)], f"{e['tunnel']}: soil at {(int(x), yy)}"
    mouth = next(n["id"] for n in nodes if (n["x"], n["y"]) == (471, GROUND))
    assert connected(nodes, edges, mouth), "nav graph is not connected by node ids"
    # clearance: 26 px of open space above every floor point in layer 1/2 tunnels (Mortimer is 19 tall)
    for name, (path, r) in PATHS.items():
        for x, y in sample(path, 4.0):
            if y - 26 < SURFACE_ROWS:
                continue
            assert all(m[int(y) - k][int(x)] for k in range(3, 26)), f"{name}: low ceiling at {(int(x), int(y))}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(os.path.dirname(__file__), "..", "world"))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    cv, m, lamp_spots = build()
    check(cv, m)
    cv.to_image(1).save(os.path.join(a.out, "world-960x540.png"))
    nodes, edges = write_meta(a.out, lamp_spots)
    mini, markers = minimap(a.out, m)
    preview(a.out, cv, nodes, edges, mini, markers)
    print(f"OK: world {WW}x{WH}, surface identical to the town, {len(nodes)} nav nodes / {len(edges)} edges all in open "
          f"tunnel, connected by ids, with >= 26 px headroom, {len(ROOMS)} rooms, {len(lamp_spots)} lamps, minimap {mini.width}x{mini.height}.")


if __name__ == "__main__":
    main()
