"""Workshop content the model authors: drawings as shapes, web pages as blocks, chapters as prose.

The owner (7 Dec): workshop lines were templated ("Added X in charcoal...") and drawings and pages
showed as text. The model now adds 1 to 3 shapes to a 32x32 canvas per drawing step, and one block
per page step. The Brain sanitises both (whitelisted shapes, colours, styles, clamped numbers), and
the engine enforces the same rules (CR-12), so the viewer can draw them without trusting model text.
"""
CANVAS = 32
COLORS = ("ink", "soil", "clay", "cream", "moss", "sky", "gold", "rose")
SHAPES = {"circle": ("x", "y", "r"), "rect": ("x", "y", "w", "h"), "line": ("x", "y", "x2", "y2"), "dot": ("x", "y")}
MAX_STROKES = 3
BLOCK_TYPES = ("heading", "text", "list", "quote", "marquee", "callout", "divider", "look")
BLOCK_STYLES = ("plain", "blink", "rainbow", "border", "shake", "shadow", "stamp", "glow", "tilt")
# The "look" block designs the whole site. Same lists as ops/pages.py (a test keeps them equal).
LOOK_OPTIONS = {
    "font": ("serif", "mono", "hand", "slab", "sans", "fancy"), "head": ("serif", "mono", "hand", "slab", "sans", "fancy"),
    "palette": ("paper", "night", "moss", "bubblegum", "sunset", "ocean", "clay", "lavender", "tomato", "mustard", "ink"),
    "layout": ("center", "left", "wide", "narrow", "framed", "sidebar"),
    "header": ("banner", "plain", "stamp", "underline", "big"),
    "deco": ("none", "stars", "dots", "stripes", "grid", "checker", "waves"),
    "frame": ("none", "double", "dashed", "thick", "round", "shadow"), "nav": ("tabs", "plain", "bottom")}

HOWTO = (
    'For a DRAW step also give "strokes": 1 to 3 shapes you add to a 32x32 canvas (0,0 is top left), e.g. '
    '[{"shape":"circle","x":16,"y":12,"r":6,"color":"gold"},{"shape":"line","x":4,"y":28,"x2":28,"y2":28,"color":"soil"}]. '
    "Shapes: circle (x,y,r), rect (x,y,w,h), line (x,y,x2,y2), dot (x,y). "
    f"Colours: {', '.join(COLORS)}. Build the picture up over several steps.\n"
    'For a BUILD step also give "block": one new part of your web page, e.g. '
    '{"type":"heading","text":"Welcome to the Burrow","style":"blink"}. '
    f"Types: {', '.join(t for t in BLOCK_TYPES if t != 'look')} (a list uses \" | \" between items). Styles: {', '.join(BLOCK_STYLES)}.\n"
    'Your site has its own look, and no two of your sites should match. A BUILD step may instead use type "look", text like '
    '"font=hand head=fancy palette=night layout=sidebar header=stamp deco=stars frame=dashed nav=plain" '
    '(any of these you like, and nothing else is read). Choose one on a new site, and again whenever you tire of it. '
    f"Values: {'; '.join(k + ' ' + '/'.join(v) for k, v in LOOK_OPTIONS.items())}.\n"
    'For a WRITE step, "content" is the next sentence or two of the story itself, not a summary of it.\n'
)


def _num(v, lo=0, hi=CANVAS - 1):
    try:
        return max(lo, min(hi, int(round(float(v)))))
    except (TypeError, ValueError):
        return None


def sanitize_strokes(raw):
    if isinstance(raw, dict):
        raw = [raw]
    if not isinstance(raw, list):
        return []
    out = []
    for s in raw:
        if not isinstance(s, dict) or s.get("shape") not in SHAPES:
            continue
        stroke = {"shape": s["shape"], "color": s.get("color") if s.get("color") in COLORS else "ink"}
        ok = True
        for k in SHAPES[s["shape"]]:
            v = _num(s.get(k), 1 if k in ("r", "w", "h") else 0)
            if v is None:
                ok = False
                break
            stroke[k] = v
        if ok:
            out.append(stroke)
        if len(out) >= MAX_STROKES:
            break
    return out


def sanitize_block(raw):
    if not isinstance(raw, dict) or raw.get("type") not in BLOCK_TYPES:
        return None
    text = " ".join(str(raw.get("text", "")).split())[:160]
    text = "".join(ch for ch in text if ch not in "<>{}")
    if not text:
        return None
    return {"type": raw["type"], "text": text, "style": raw.get("style") if raw.get("style") in BLOCK_STYLES else "plain"}


def describe_strokes(strokes):
    def one(s):
        if s["shape"] == "line":
            where = f"from {s['x']},{s['y']} to {s.get('x2')},{s.get('y2')}"
        else:
            where = f"at {s['x']},{s['y']}"
        return f"a {s['color']} {s['shape']} {where}"
    return ", ".join(one(s) for s in strokes)


def work_so_far(state):
    """One line per open draw/build project saying what is on the canvas or page now (needs CR-12 fields)."""
    lines = []
    for p in state.get("projects", []):
        if p["kind"] == "draw" and p.get("canvas"):
            lines.append(f'On the canvas of "{p["title"]}" so far: '
                         f'{describe_strokes([s for s in p["canvas"][-8:] if isinstance(s, dict) and "x" in s])}.')
        if p["kind"] == "build_page" and p.get("blocks"):
            lines.append(f'Your page "{p["title"]}" so far: '
                         + "; ".join(f'{b["type"]} "{b["text"][:40]}"' for b in p["blocks"][-5:]) + ".")
    return lines + step_hints(state)


ANGLES = ["a part of it you have not touched yet", "something small and wrong with it, which you admit",
          "how it looks from underneath", "who it is really for", "the joke it has been missing",
          "a detail only a mole would notice", "what a critic would sneer at, and your reply",
          "the next thing, not a repeat of the last one"]


def step_hints(state):
    """For each open project with earlier lines: show his last two and ask for a new angle (22 Dec review: the chair
    drawing went "a second leg, a third leg" for 10 steps). Deterministic, no model."""
    out = []
    for p in state.get("projects", []):
        prior = [ln for ln in p.get("lines", []) if ln][-2:]
        if not prior or p.get("steps", 0) < 2:
            continue
        angle = ANGLES[(int(p.get("id", 0)) * 5 + p.get("steps", 0)) % len(ANGLES)]
        out.append(f'Your last lines on "{p["title"]}": ' + " / ".join(f'"{ln[:90]}"' for ln in prior)
                   + f". If you work on it next, make the line about {angle}, not another of the same.")
    return out[:2]
