"""He remembers a refused haggle and does not try the same push again soon.

Launch check, 12 Dec: he offered Pip the same 10% push four times in seven days and heard the same "no" each
time. The world only blocks a repeat for 4 ticks (engine GRUDGE_TICKS) and the brain's grudge book lives in
one run's memory, which a 20-minute Actions run forgets. So the refusals are kept where they last:
state["soul"]["regard"][who]["refused"] (ticks, written each night by regard.night) plus the live
state["traders"][who]["refused_tick"] for today's.

Rule: after a refusal he will not push that trader on price for 3 days, 6 days after a second refusal in
10 days, 7 at most. Push options at that trader are taken off his list (the plain price stays), unless the
world says the push is sure to work, and he is told why in one line, in his own terms.
"""
from . import regard

TICKS_PER_DAY = 24
HOLD = 3 * TICKS_PER_DAY      # per refusal in the window
WINDOW = 10 * TICKS_PER_DAY   # refusals older than this are forgiven
MOST = 7 * TICKS_PER_DAY
KEEP = 5                      # refusals kept per trader


def refusals(state, who):
    """Ticks of his refused haggles at `who`, oldest first, from the soul's record and today's live one."""
    r = regard.of(state).get(who) or {}
    ticks = {t for t in r.get("refused", []) or [] if isinstance(t, int)}
    live = ((state.get("traders") or {}).get(who) or {}).get("refused_tick")
    if isinstance(live, int):
        ticks.add(live)
    return sorted(ticks)


def held(state):
    """{who: tick he will push them again} for traders he is not haggling with yet."""
    now = state.get("tick", 0)
    out = {}
    for who in regard.TRADERS:
        recent = [t for t in refusals(state, who) if now - t < WINDOW]
        if not recent:
            continue
        until = recent[-1] + min(MOST, HOLD * len(recent))
        if now < until:
            out[who] = until
    return out


def is_push(o):
    a = o.get("action") or {}
    pct = a.get("price_pct", 1) or 1
    return (a.get("action") == "sell" and pct > 1) or (a.get("action") == "buy" and pct < 1)


def drop(options, state):
    """The option list without price pushes at traders who refused him lately (sure things stay)."""
    hold = held(state)
    if not hold:
        return options
    kept = [o for o in options
            if not (is_push(o) and (o.get("action") or {}).get("trader") in hold and "sure to work" not in o.get("preview", ""))]
    return kept or options


def line(state):
    """One line for his message, e.g. 'Pip has turned down your haggles twice lately. ...'."""
    hold = held(state)
    if not hold:
        return None
    now = state.get("tick", 0)
    parts = []
    for who, until in hold.items():
        n = len([t for t in refusals(state, who) if now - t < WINDOW])
        times = "once" if n == 1 else "twice" if n == 2 else f"{n} times"
        days = max(1, -(-(until - now) // TICKS_PER_DAY))
        parts.append(f"{regard.CAST[who]['name']} turned down your haggle {times} lately; you will not lower yourself "
                     f"to ask again for {days} day{'s' if days > 1 else ''}, so plain prices only there")
    return "Pride: " + "; ".join(parts) + "."

