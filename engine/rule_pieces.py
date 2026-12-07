"""
Workshop pieces for the rule brain: varied drawings (shapes), pages (blocks) and chapter lines,
so smoke runs and fallback ticks don't read like one template on repeat.
A model brain writes its own; this is only the no-model stand-in. Deterministic per tick.
Shapes follow CONTRACTS.md (strokes: up to 3 per step on a 32x32 canvas, 8 colours; one block per page step).
"""
import random

SUBJECTS = {
    "Pip, Unflattering": "shrew", "The Worm Who Got Away": "worm", "My Burrow at Dusk": "burrow",
    "A Crystal, Smugly": "crystal", "The Chair I Deserve": "chair", "Moon Over the Market": "moon",
}


def _shapes(subject, r, step):
    j = lambda v, d=2: max(0, min(31, v + r.randint(-d, d)))  # noqa: E731
    plans = {
        "shrew": [[{"shape": "circle", "x": j(16), "y": j(18), "r": 7, "color": "clay"}],
                  [{"shape": "line", "x": 22, "y": 17, "x2": j(30), "y2": j(15), "color": "rose"},
                   {"shape": "dot", "x": j(19, 1), "y": j(15, 1), "color": "ink"}],
                  [{"shape": "line", "x": j(10), "y": 22, "x2": j(4), "y2": j(28), "color": "soil"},
                   {"shape": "rect", "x": 2, "y": 27, "w": 28, "h": 2, "color": "soil"}]],
        "worm": [[{"shape": "line", "x": 4, "y": j(20), "x2": 10, "y2": j(14), "color": "rose"},
                  {"shape": "line", "x": 10, "y": 14, "x2": 16, "y2": j(20), "color": "rose"}],
                 [{"shape": "line", "x": 16, "y": 20, "x2": 22, "y2": j(14), "color": "rose"},
                  {"shape": "dot", "x": 23, "y": 13, "color": "ink"}],
                 [{"shape": "rect", "x": 0, "y": 24, "w": 32, "h": 8, "color": "clay"}]],
        "burrow": [[{"shape": "rect", "x": 0, "y": j(14), "w": 32, "h": 18, "color": "soil"}],
                   [{"shape": "circle", "x": j(16), "y": 22, "r": 5, "color": "ink"}],
                   [{"shape": "dot", "x": j(16, 1), "y": 21, "color": "gold"},
                    {"shape": "circle", "x": j(26), "y": 5, "r": 2, "color": "gold"}]],
        "crystal": [[{"shape": "line", "x": 16, "y": 4, "x2": j(8), "y2": 18, "color": "sky"},
                     {"shape": "line", "x": 16, "y": 4, "x2": j(24), "y2": 18, "color": "sky"}],
                    [{"shape": "line", "x": 8, "y": 18, "x2": 16, "y2": j(28), "color": "sky"},
                     {"shape": "line", "x": 24, "y": 18, "x2": 16, "y2": 28, "color": "sky"}],
                    [{"shape": "dot", "x": j(14), "y": j(10), "color": "cream"},
                     {"shape": "dot", "x": j(19), "y": j(13), "color": "gold"}]],
        "chair": [[{"shape": "rect", "x": j(9), "y": 16, "w": 14, "h": 3, "color": "clay"}],
                  [{"shape": "rect", "x": 9, "y": 4, "w": 3, "h": 12, "color": "soil"},
                   {"shape": "line", "x": 10, "y": 19, "x2": 10, "y2": 28, "color": "clay"},
                   {"shape": "line", "x": 21, "y": 19, "x2": 21, "y2": 28, "color": "clay"}],
                  [{"shape": "rect", "x": 11, "y": 13, "w": 10, "h": 3, "color": "rose"}]],
        "moon": [[{"shape": "rect", "x": 0, "y": 0, "w": 32, "h": 20, "color": "sky"}],
                 [{"shape": "circle", "x": j(22), "y": j(8), "r": 4, "color": "gold"}],
                 [{"shape": "rect", "x": j(3), "y": 20, "w": 6, "h": 8, "color": "rose"},
                  {"shape": "rect", "x": j(13), "y": 18, "w": 7, "h": 10, "color": "gold"}]],
    }
    plan = plans[subject]
    return plan[step % len(plan)]


OPENERS = ["Chapter {n}, in which", "Part {n}:", "From chapter {n}:", "Chapter {n}, a correction:"]
MIDDLES = ["Pip sells me a worm that is mostly string", "the soil and I reach an understanding",
           "Madame Vole mistakes me for a lesser mole", "rent arrives early, as rent does",
           "I invent a chair in my mind and sit in it", "Bram calls my pebbles 'gravel'",
           "a crystal looks at me and I look back", "I dig a hole of historical importance"]
ENDINGS = ["and I am, once again, right.", "and nobody apologises.", "which I note for the record.",
           "and I rise above it, slowly.", "though I was tired at the time.", "and the reader will forgive me."]

HEADINGS = ["Welcome to Mortimer's Burrow", "Prices I Disagree With", "My Grudges, Ranked",
            "Under Construction (Like Me)", "The Tunnel Times", "A Page About Soil"]
TEXTS = ["This page was built by paw, between digs.", "Pip has not visited. Pip is not welcome.",
         "Today's worm price is an outrage. More below.", "Best viewed lying down after a long dig.",
         "I have added a second paragraph. Pace yourselves.", "Madame Vole, if you are reading: I saw that."]
LISTS = [["Pip (worms)", "Bram (manners)", "the landlord (everything)"],
         ["dig", "sell", "complain", "repeat"], ["a chair", "a bigger burrow", "an apology from Pip"]]


def rule_piece(kind, st, project):
    r = random.Random(st["seed"] * 7919 + st["tick"])
    step = project["steps"] if project else 0
    if kind == "draw":
        title = project["title"] if project else "Pip, Unflattering"
        subject = SUBJECTS.get(title, "shrew")
        return {"strokes": _shapes(subject, r, step)}, f"Worked on the {subject}, with more confidence than skill."
    if kind == "build_page":
        used = {b["text"] for b in (project or {}).get("blocks", [])}
        for _ in range(6):  # avoid repeating a block already on this page
            t = r.choice(["heading", "text", "list", "quote", "marquee"])
            text = {"heading": r.choice(HEADINGS), "list": " | ".join(r.choice(LISTS))}.get(t, r.choice(TEXTS))
            if text not in used:
                break
        block = {"type": t, "text": text, "style": r.choice(["plain", "plain", "blink", "rainbow", "border"])}
        return {"block": block}, f"Added a {t} to the page."
    n = (project["milestones"] + 1) if project else 1
    line = f"{r.choice(OPENERS).format(n=n)} {r.choice(MIDDLES)}, {r.choice(ENDINGS)}"
    return {}, line
