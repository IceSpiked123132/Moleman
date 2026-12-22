"""The quiet colours: what stands BEHIND Mortimer, the rabbit, the traders and the signs.

Every quiet colour is one of the 24 palette colours mixed with a neutral, so the light and the ramps stay the
same and only the volume goes down. Import this module before drawing: it adds the names to C, LIGHTER and DARKER.
  "soft <name>"          the soil and the tunnels' back walls (mixed with umber)
  "paper 0" .. "paper 3"  the wallpaper in his home
  far(name, k)           the town and hills behind the street, k of the way into the haze
CALM is how far down it goes: 1 = softer (live, Jonathan's pick), 2 = quiet (try it: CALM=2 python design/tools/make_upper.py).
"""
import os

from make_style_board import C, DARKER, HEX, LIGHTER

CALM = int(os.environ.get("CALM", 1))
UMBER = (100, 78, 70)
HAZE = (138, 168, 196)
SHARE = {1: 0.34, 2: 0.58}[CALM]
# the darks are what gives a tunnel its depth, so they move less
WEIGHT = {"ink": 0, "night": 0.1, "deep slate": 0.3, "fur dark": 0.3, "clay": 0.5, "stone": 0.6, "loam": 0.85}
# the viewer's short names (web/js/levelart.js)
JS = {"deep slate": "slate", "fur dark": "furdark", "fur light": "furlight", "nose pink": "nose", "sky deep": "skydeep"}
PAPER = {1: ["#28303a", "#2f4a3c", "#3b5f41", "#517a49"], 2: ["#2b303a", "#33453f", "#3c5445", "#4a654d"]}[CALM]


def mix(a, b, k):
    return tuple(round(p + (q - p) * k) for p, q in zip(a, b))


def add(name, rgb):
    while rgb in C.values() and C.get(name) != rgb:      # one colour, one name: the viewer reads them back
        rgb = (rgb[0], rgb[1], rgb[2] + 1)
    C[name] = rgb


BASE = list(HEX)
for n in BASE:
    if WEIGHT.get(n, 1) == 0:
        continue
    add("soft " + n, mix(C[n], UMBER, SHARE * WEIGHT.get(n, 1)))


def soft(n):
    return "soft " + n if n and "soft " + n in C else n


for table in (LIGHTER, DARKER):
    for n in BASE:
        if n in table and soft(n) != n:
            table[soft(n)] = soft(table[n])
for i, h in enumerate(PAPER):
    add(f"paper {i}", tuple(int(h[k:k + 2], 16) for k in (1, 3, 5)))
    DARKER[f"paper {i}"] = f"paper {max(0, i - 1)}"
    LIGHTER[f"paper {i}"] = f"paper {min(3, i + 1)}"


def far(n, k):
    """A palette colour seen through k of haze; returns its name."""
    name = f"far {n} {k}"
    if name not in C:
        C[name] = mix(C[n], HAZE, k)
    return name


def for_viewer():
    """What web/js/levelart.js needs to know, by its own names."""
    out = {JS.get(n, n): "#%02x%02x%02x" % C[soft(n)] for n in BASE if soft(n) != n}
    out.update({f"paper{i}": "#%02x%02x%02x" % C[f"paper {i}"] for i in range(4)})
    return out
