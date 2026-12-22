"""The Fossil Dig's giant skeleton: thirty pieces of a prehistoric mole, reared up, claws out, grinning.

Used by make_deep.py. Coordinates are level pixels (the dig's floor is y 514); the beast faces left,
into the light, towards where Mortimer stands to work on it. Every piece is shaded as a round bone by
the board's upper-left light and quantised to the bone ramp: flat clusters, no dither.
"""
import math

from make_style_board import LIGHT

FLOOR = 514
NEAR = ["fur", "fur light", "sand", "paper", "paper"]
FAR = ["fur dark", "fur dark", "fur", "fur", "fur light"]


def spline(pts, n=10):
    """Catmull-Rom through (x, y, r) points."""
    p = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(1, len(p) - 2):
        for k in range(n):
            t = k / n
            out.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)
                             for a, b, c, d in zip(p[i - 1], p[i], p[i + 1], p[i + 2])))
    return out + [tuple(pts[-1])]


def render(balls, ramp=NEAR, edge="ink", lift=1.0):
    """Union of round blobs (x, y, r) or (x, y, rx, ry) -> {(x, y): colour}, lit and outlined."""
    hgt = {}
    for b in balls:
        x, y, rx = b[:3]
        ry = b[3] if len(b) > 3 else rx
        for py in range(int(y - ry - 1), int(y + ry + 2)):
            for px in range(int(x - rx - 1), int(x + rx + 2)):
                d = ((px + 0.5 - x) / rx) ** 2 + ((py + 0.5 - y) / ry) ** 2
                if d < 1:
                    v = math.sqrt(1 - d) * min(rx, ry)
                    if v > hgt.get((px, py), 0):
                        hgt[(px, py)] = v
    out = {}
    for (x, y) in hgt:
        gx = (hgt.get((x + 1, y), 0) - hgt.get((x - 1, y), 0)) / 2 * lift
        gy = (hgt.get((x, y + 1), 0) - hgt.get((x, y - 1), 0)) / 2 * lift
        lam = max(0.0, (-gx * LIGHT[0] - gy * LIGHT[1] + LIGHT[2]) / math.sqrt(gx * gx + gy * gy + 1))
        out[(x, y)] = ramp[min(len(ramp) - 1, int(lam * len(ramp)))]
    if edge:
        for (x, y) in hgt:
            for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if q not in hgt:
                    out[q] = edge
    return out


def long_bone(x0, y0, x1, y1, r, k0=1.5, k1=1.5):
    """A shaft with a double knob at each end, the way everyone draws a bone."""
    d = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / d, (y1 - y0) / d
    n = int(d * 2)
    b = []
    for i in range(n + 1):
        t = i / n
        waist = r * (0.72 + 0.5 * (2 * t - 1) ** 2)
        b.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, waist))
    for x, y, k in ((x0, y0, k0), (x1, y1, k1)):
        for s in (-1, 1):
            b.append((x - uy * r * 0.75 * s, y + ux * r * 0.75 * s, r * k * 0.72))
    return b


def claw(x, y, ang, length, r, bend):
    """One digging claw: a tapering curve from the knuckle."""
    b = [(x, y, r * 1.25)]
    n = int(length * 2)
    for i in range(n + 1):
        t = i / n
        a = ang + bend * t
        x += math.cos(a) * length / n
        y += math.sin(a) * length / n
        b.append((x, y, max(0.62, r * (1 - 0.72 * t))))
    return b


def hand(x, y, ang, size, spread=0.46, bend=0.55):
    """A mole's hand: a broad spade of a palm and five fat digging claws. [palm, claw, ...]"""
    parts = [[(x, y, 5.6 * size, 5.2 * size)]]
    for i, ln in enumerate((8, 11, 12.5, 11.5, 8.5)):
        a = ang + (i - 2) * spread
        parts.append(claw(x + math.cos(a) * 5.2 * size, y + math.sin(a) * 5.2 * size, a, ln * size, 2.3 * size, bend))
    return parts


def layered(parts, ramp=NEAR):
    """Several bones, each with its own outline, the first on top."""
    out = {}
    for b in reversed(parts):
        out.update(render(b, ramp))
    return out


def foot(x, size=1.0):
    y = FLOOR - 4 * size
    parts = [[(x, y - 0.5, 5.5 * size, 4 * size), (x - 6 * size, y + 0.8 * size, 5 * size, 3 * size)]]
    for i in range(3):
        parts.append(claw(x - (8 + 3 * i) * size + 4, y + 0.6, math.pi - 0.25, 8 * size, 2.1 * size, -0.3))
    return parts


SPINE = [(290, 466), (289, 454), (283, 442), (272, 433), (260, 427), (250, 422), (243, 413)]
TAIL = [(293, 473), (303, 482), (316, 491), (331, 498), (347, 501), (361, 498), (371, 489), (374, 479)]


def vertebrae(pts, t0, t1, n, r0, r1, spike, side):
    """n vertebrae along a curve between t0 and t1, each a drum with a spike on its back side."""
    path = spline([(x, y, 0) for x, y in pts], 24)
    parts = []
    for i in range(n):
        b = []
        parts.append(b)
        t = t0 + (t1 - t0) * (i + 0.5) / n
        k = min(len(path) - 2, int(t * (len(path) - 1)))
        x, y, _ = path[k]
        dx, dy = path[k + 1][0] - x, path[k + 1][1] - y
        d = math.hypot(dx, dy) or 1
        nx, ny = -dy / d * side, dx / d * side
        r = r0 + (r1 - r0) * t
        b.append((x, y, r))
        for j in range(int(spike * 2)):
            q = j / (spike * 2)
            b.append((x + nx * (r * 0.6 + spike * q), y + ny * (r * 0.6 + spike * q), max(0.6, r * 0.42 * (1 - q * 0.5))))
    return parts


def drums(parts):
    """Vertebrae in a row, a thin shadow between neighbours instead of a full outline."""
    out = {}
    for b in parts:
        px = render(b)
        for q, c in px.items():
            if c != "ink" or q not in out:
                out[q] = c
            elif out[q] != "ink":
                out[q] = "fur"
    return out


def rib(i, far=False):
    """Rib i of five, from the spine round the belly; ribs get longer towards the middle."""
    path = spline([(x, y, 0) for x, y in SPINE], 24)
    x, y, _ = path[int((0.22 + 0.125 * i) * (len(path) - 1))]
    ln = [22, 30, 34, 33, 26][i]
    a = 2.32 - 0.02 * i            # out of the spine, down and forward
    ox = 5 if far else 0
    pts = []
    for k in range(6):
        t = k / 5
        pts.append((x + ox, y + (1 if far else 0), (1.75 if far else 2.05) * (1 - 0.35 * t)))
        ang = a - 1.05 + 1.75 * t
        x += math.cos(ang) * ln / 5
        y += math.sin(ang) * ln / 5
    return spline(pts, 12)


def skull(x, y):
    """Upper skull, snout to the left; (x, y) is the middle of the brain case. Returns painted pixels."""
    b = [(x, y, 13, 11.5), (x + 6, y + 2, 9, 8.5), (x - 9, y + 3, 11, 8), (x - 18, y + 5.5, 10, 6), (x - 28, y + 7, 9, 4.4),
         (x - 37, y + 5.5, 4.2, 4), (x + 1, y + 9, 10, 4)]
    g = render(b, lift=1.25)

    def hole(cx, cy, rx, ry, rim=True):
        for py in range(int(cy - ry - 2), int(cy + ry + 3)):
            for px in range(int(cx - rx - 2), int(cx + rx + 3)):
                d = ((px + 0.5 - cx) / rx) ** 2 + ((py + 0.5 - cy) / ry) ** 2
                if d < 1:
                    g[(px, py)] = "ink"
                elif rim and d < 1.75 and (px, py) in g and g[(px, py)] != "ink":
                    g[(px, py)] = "fur light" if (px - cx) + (py - cy) < 0 else "paper"
    hole(x - 7, y + 1, 4.6, 4.4)
    hole(x - 34, y + 4, 2.2, 1.5)
    hole(x + 8, y + 4, 2, 2.6, False)
    g[(int(x - 9), int(y - 1))] = "fur"                      # the glint of a very old opinion
    # a crack, mended
    for k, (dx, dy) in enumerate([(2, -11), (3, -10), (3, -9), (4, -8), (3, -7), (4, -6)]):
        g[(int(x + dx), int(y + dy))] = "fur"
    # cheekbone
    for k in range(13):
        g[(int(x - 9 + k), int(y + 8 - (k < 3) * (3 - k) * 0.6))] = "fur light"
    teeth(g, x - 37, x - 5, y + 11, 1)
    return g


def teeth(g, x0, x1, y, way):
    """A row of pegs, two big fangs at the front: a grin."""
    x = int(x0)
    k = 0
    while x < x1:
        ln = (6 if k == 1 else 3 if k % 2 == 0 else 4) if way > 0 else (3 if k % 2 else 2)
        w = 3 if k == 1 and way > 0 else 2
        for j in range(ln):
            for i in range(w):
                if j == ln - 1 and w == 3 and i != 1:
                    continue
                g[(x + i, int(y) + way * j)] = "paper" if i == 0 else "sand"
            for q in ((x - 1, int(y) + way * j), (x + w, int(y) + way * j)):
                g.setdefault(q, "ink")
        g.setdefault((x, int(y) + way * ln), "ink"); g.setdefault((x + 1, int(y) + way * ln), "ink")
        x += w + 1
        k += 1


def jaw(x, y):
    """The lower jaw, hinged under the ear, hanging open in a grin; (x, y) as for skull()."""
    b = spline([(x + 5, y + 9, 3.4), (x + 3, y + 16, 3.8), (x - 6, y + 20, 3.4), (x - 17, y + 21.5, 3), (x - 27, y + 20.5, 2.6), (x - 33, y + 17.5, 2.2)], 12)
    g = render(b, lift=1.2)
    teeth(g, x - 31, x - 8, y + 18, -1)
    return g


HEAD = (238, 408)
CRATE = (237, 495)       # where the skull waits, on a crate, until the last fossil


def pieces():
    """[(name, {pixel: colour})], in the order he sets them. z order is given by Z below."""
    s = lambda a, b, n: drums(vertebrae(SPINE, a, b, n, 4.0, 3.4, 5.5, 1))
    t = lambda a, b, n: drums(vertebrae(TAIL, a, b, n, 4.2, 1.6, 2.6, -1))
    ribs = []
    for i in range(5):
        far = render(rib(i, True), FAR)
        near = render(rib(i))
        ribs.append({**far, **near})
    shoulder = render(spline([(266, 424, 2.2), (260, 433, 5), (254, 441, 4.4), (250, 446, 3)], 10))
    return [
        ("skull", skull(CRATE[0], CRATE[1] - 8)),
        ("near foot", layered(foot(271))),
        ("near shin", render(long_bone(262, 486, 273, 506, 2.7))),
        ("near thigh", render(long_bone(283, 470, 263, 484, 3.7))),
        ("far foot", layered(foot(299), FAR)),
        ("far shin", render(long_bone(289, 488, 298, 506, 2.5), FAR)),
        ("far thigh", render(long_bone(293, 471, 289, 487, 3.4), FAR)),
        ("hip", render([(289, 466, 8, 6.5), (283, 471, 6, 5), (295, 462, 5, 6), (284, 463, 4, 6)])),
        ("tail 1", t(0, .24, 4)), ("tail 2", t(.24, .48, 5)), ("tail 3", t(.48, .74, 6)), ("tail 4", t(.74, 1, 7)),
        ("back 1", s(.04, .24, 3)), ("back 2", s(.24, .44, 3)), ("back 3", s(.44, .64, 3)), ("back 4", s(.64, .80, 2)),
        ("shoulder", shoulder),
        *[(f"rib {i + 1}", r) for i, r in enumerate(ribs)],
        ("far arm", {**render(long_bone(250, 446, 238, 462, 2.8), FAR), **render(long_bone(238, 462, 224, 468, 2.4), FAR)}),
        ("far hand", layered(hand(216, 472, math.pi - .15, 1.0), FAR)),
        ("near upper arm", render(long_bone(251, 444, 233, 457, 3.9))),
        ("near forearm", render(long_bone(233, 457, 212, 448, 3.3))),
        ("near hand", layered(hand(204, 444, math.pi + .2, 1.45))),
        ("neck", s(.80, 1.0, 3)),
        ("jaw", jaw(*HEAD)),
        ("skull up", skull(*HEAD)),
    ]


# back to front
Z = ["far foot", "far shin", "far thigh", "far arm", "far hand", "tail 4", "tail 3", "tail 2", "tail 1", "neck", "back 4", "back 3", "back 2", "back 1",
     "rib 5", "rib 4", "rib 3", "rib 2", "rib 1", "hip", "near foot", "near shin", "near thigh", "shoulder", "near upper arm", "near forearm", "near hand",
     "jaw", "skull", "skull up"]


def beast(n, ps=None):
    """All pixels of the skeleton with n of 30 pieces set."""
    ps = ps or pieces()
    have = {name: px for name, px in ps[:n]}
    if n >= 30:
        have.pop("skull")
    out = {}
    for name in Z:
        out.update(have.get(name, {}))
    return out


def chalk(ps):
    """His sketch of the whole beast on the back wall: the outline of every piece, rubbed and broken."""
    whole = {}
    for name in Z:
        if name != "skull":
            px = dict(ps)[name]
            edge = {q for q in px if any((q[0] + dx, q[1] + dy) not in px for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))}
            for q in px:
                whole[q] = q in edge
    for k in range(20):                                     # an eye, so it can watch him work
        a = k * math.pi / 10
        whole[(round(HEAD[0] - 7 + 4 * math.cos(a)), round(HEAD[1] + 1 + 4 * math.sin(a)))] = True
    return {q for q, e in whole.items() if e and (q[0] * 7 + q[1] * 13 + (q[0] * q[1]) % 5) % 9 > 1}
