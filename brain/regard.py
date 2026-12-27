"""What Mortimer thinks of the people in his life: Pip, Bram, Madame Vole, Mrs. Magpie, the landlord and the Benefactor
(the stranger who writes under a wax seal; the key stays "creator" so the viewer and old history still match).

The owner, 12 Dec: "a system of how much he likes each perceived character". One number per character, -10
(cannot stand them) to +10 (fond of them), moved only by what happened in the ledger, never by what anyone
writes to him. It is worked out each night with the soul (no model call, so the bill does not move) and kept in
state["soul"]["regard"], which the engine stores as Brain data (CR-17).

What moves it (one ledger day at a time):
    a deal at all +0.5  above the usual price +2   below the usual -2   a haggle they took +2
    a commission offered +1, filled +3, let lapse -1 (rare goods, CR-21)
    a haggle they refused -3   sold at a loss to them -1   rent paid to the landlord -0.5 (nobody loves a landlord)
    rent short -3   the landlord raises the rent -2   a sealed letter from the Benefactor +2
    Mrs. Magpie (the shop): coins into her jar +1 (she adds some)   bought from her +3   took coins back -0.5
    let a want go -1   she sold the thing to Bram -2   it was still there when Bram came +1
    a want for something priced over three times his purse -0.5
(Her score never marks a shop option: how he feels about her is no reason the world gives him to save or buy.)
Each night every score drifts a tenth of the way back to 0: he forgets, slowly.

How it shows: options to trade with someone he feels strongly about are marked (e.g. [you distrust Pip]); the
night's reflection sees it, so his diary and his beliefs can lean on it; the viewer shows it in the Mind tab.
Shape: {"pip": {"name": "Pip", "score": -4.2, "word": "distrust", "label": "distrusts", "why": "refused my haggle",
               "day": 3, "deals": 5, "hist": [[1, 0.5], [2, -2.6], [3, -4.2]], "refused": [16, 39]}}
(day: the last day anything happened between them; hist: his score after each night, the last 30 nights;
 refused: ticks of his last 5 refused haggles there, read by brain/haggles.py)
"""
CAST = {
    "pip": {"name": "Pip", "match": ("Pip the shrew", "Pip")},
    "bram": {"name": "Bram", "match": ("Bram the badger", "Bram")},
    "vole": {"name": "Madame Vole", "match": ("Madame Vole",)},
    "magpie": {"name": "Mrs. Magpie", "match": ()},
    "landlord": {"name": "the landlord", "match": ()},
    "creator": {"name": "the Benefactor", "match": ()},
}
TRADERS = ("pip", "bram", "vole")
SHOP_ITEMS = {"hat": "the top hat", "spectacles": "the gilt spectacles", "plaque": "the brass name plaque"}
LIMIT, DRIFT, HIST = 10.0, 0.9, 30
WORDS = [(-6, "cannot stand", "can't stand"), (-3, "distrust", "distrusts"), (-1.5, "are wary of", "wary"),
         (1.5, "have no strong view of", "neutral"), (6, "rather like", "likes"), (LIMIT + 1, "are fond of", "fond")]


def word(score, i=1):
    """How he says it to himself (i=1, "you distrust Pip"), or a short label for the viewer (i=2)."""
    for row in WORDS:
        if score <= row[0]:
            return row[i]
    return WORDS[-1][i]


def _who(line):
    a = line.get("action") or {}
    if a.get("trader") in TRADERS:
        return a["trader"]
    text = line.get("result", "")
    for k in TRADERS:
        if any(m in text for m in CAST[k]["match"]):
            return k
    return None


def _named(text):
    for k in TRADERS:
        if any(m in text for m in CAST[k]["match"]):
            return k
    return None


def _item(i, text=""):
    """The shop item's name, from its id or else from the news text."""
    return SHOP_ITEMS.get(i) or next((n for n in SHOP_ITEMS.values() if n in text), "it")


def shop_events(x):
    """[("magpie", delta, why)] for one ledger line: only what really passed between him and the shop."""
    out, ev, a = [], x.get("event"), x.get("action") or {}
    name = _item(a.get("item"))
    if ev == "jar_deposit":
        out.append(("magpie", 1, "added coins of her own to my jar"))
    elif ev == "jar_bought":
        out.append(("magpie", 3, f"sold me {name}"))
    elif ev == "jar_taken":
        out.append(("magpie", -0.5, "I took my coins back out of her jar"))
    elif ev == "jar_let_go":
        out.append(("magpie", -1, "I talked myself out of her window"))
    for w in x.get("world") or []:
        kind, text = w.get("kind"), w.get("text", "")
        if kind == "shop_open":
            out.append(("magpie", 0, None))   # she is in his life from the day the shop opens
        elif kind != "shop":
            continue
        elif text.startswith("Bram bought"):
            out.append(("magpie", -2, f"sold {_item(w.get('item'), text)} to Bram"))
        elif "jar already full" in text:
            out.append(("magpie", 1, "still had it when Bram came"))
        elif "catches himself thinking" in text:
            price, coins = w.get("price"), x.get("coins")
            if isinstance(price, (int, float)) and isinstance(coins, (int, float)) and price > 3 * coins:
                out.append(("magpie", -0.5, f"asks {price} coins for {_item(w.get('item'), text)}"))
            else:
                out.append(("magpie", 0, None))
        elif "Bram has been seen eyeing" in text:
            out.append(("magpie", 0, None))
    return out


def day_events(lines):
    """[(who, delta, why)] for one day of ledger lines."""
    out = []
    for x in lines:
        who, ev, res = _who(x), x.get("event"), x.get("result", "")
        a = x.get("action") or {}
        if who:
            if ev in ("sold", "bought", "sold_at_loss"):
                out.append((who, 0.5, None))
                if "Above the usual" in res:
                    out.append((who, 2, "paid above the usual"))
                elif "Below the usual" in res:
                    out.append((who, -2, "paid below the usual"))
                push = a.get("price_pct", 1)
                if (ev == "sold" and push > 1) or (ev == "bought" and push < 1):
                    out.append((who, 2, "took my haggle"))
                if ev == "sold_at_loss":
                    out.append((who, -1, "I lost coins dealing with them"))
            elif ev == "haggle_refused":
                out.append((who, -3, "refused my haggle"))
            elif ev == "refused_grudge":
                out.append((who, -1, "would not hear my offer"))
            elif ev == "commission_filled":
                out.append((who, 3, "I filled their commission"))
        for w in x.get("world") or []:
            if w.get("kind") == "rent_paid":
                out.append(("landlord", -0.5, "took my rent"))
            elif w.get("kind") == "rent_short":
                out.append(("landlord", -3, "I came up short on rent"))
            elif w.get("kind") == "event" and "landlord" in w.get("text", "").lower():
                out.append(("landlord", -2, "raised the rent"))
            elif w.get("kind") == "commission":
                k = _named(w.get("text", ""))
                if k:
                    out.append((k, 1, "offered me a commission"))
            elif w.get("kind") == "commission_missed":
                k = _named(w.get("text", ""))
                if k:
                    out.append((k, -1, "I let their commission lapse"))
        out += shop_events(x)
        for _ in x.get("letters") or []:
            out.append(("creator", 2, "sent me a sealed letter"))
    return out


def night(regard, lines, day):
    """Tonight's regard: yesterday's, drifted a little toward nothing, plus what the day brought."""
    out = {}
    for k, r in (regard or {}).items():
        if k in CAST and isinstance(r, dict):
            out[k] = dict(r, score=round(float(r.get("score", 0)) * DRIFT, 2))
    reasons = {}
    for who, delta, why in day_events(lines):
        r = out.setdefault(who, {"name": CAST[who]["name"], "score": 0.0, "why": None, "day": day, "deals": 0})
        r["score"] = round(max(-LIMIT, min(LIMIT, r["score"] + delta)), 2)
        r["day"] = day
        if who in TRADERS and delta == 0.5:
            r["deals"] = r.get("deals", 0) + 1
        if why:
            reasons.setdefault(who, []).append((delta, why))
    for x in lines:  # refused haggles by tick, so he does not try the same push again soon (brain/haggles.py)
        who = _who(x)
        if x.get("event") == "haggle_refused" and who in out and isinstance(x.get("tick"), int):
            out[who]["refused"] = sorted(set(out[who].get("refused", []) or []) | {x["tick"]})[-5:]
    for who, r in out.items():
        # one point a night for the Mind tab's graph (Viewer CR-23): [day, score], the last 30 nights
        r["hist"] = ([h for h in r.get("hist", []) if isinstance(h, list) and h and h[0] != day] + [[day, r["score"]]])[-HIST:]
        # the reason he gives is the day's biggest one that agrees with how he feels now
        agree = [(d, w) for d, w in reasons.get(who, []) if (d > 0) == (r["score"] > 0)]
        if agree:
            r["why"] = max(agree, key=lambda dw: abs(dw[0]))[1]
        r["word"], r["label"] = word(r["score"]), word(r["score"], 2)
    return out


def of(state):
    soul = state.get("soul") if isinstance(state.get("soul"), dict) else {}
    r = soul.get("regard")
    return r if isinstance(r, dict) else {}


def feeling(r):
    """'you distrust Pip (refused my haggle)'."""
    why = f" ({r['why']})" if r.get("why") else ""
    return f"you {r.get('word') or word(r.get('score', 0))} {r.get('name')}{why}"


def strong(state, at=1.5):
    return {k: r for k, r in of(state).items() if isinstance(r, dict) and abs(r.get("score", 0)) > at}


def annotate(options, state):
    """Mark trades with someone he feels strongly about. The world's options stay as they are."""
    feel = {k: r for k, r in strong(state).items() if k in TRADERS}
    if not feel:
        return options
    out = []
    for o in options:
        k = (o.get("action") or {}).get("trader")
        if k in feel:
            o = dict(o, preview=f"{o['preview']}  [you {feel[k]['word']} {feel[k]['name']}]")
        out.append(o)
    return out


def night_lines(regard):
    """For the night's reflection: how he feels about everyone he has dealt with."""
    rs = [r for r in (regard or {}).values() if isinstance(r, dict)]
    if not rs:
        return []
    rs.sort(key=lambda r: -abs(r.get("score", 0)))
    return ["How you feel about the people in your life: " + "; ".join(feeling(r) for r in rs) + "."]
