"""
The rule brain. No model, no keys. The engine uses it for the smoke test and as the fallback
when a model brain fails. It follows the same interface as any brain (see CONTRACTS.md):
decide(view) -> action dict, where view = {"state", "observation", "options"}.
"""
import world as W
from rule_pieces import SUBJECTS, rule_piece

TITLES = {"write": ["Memoirs of a Misunderstood Mole", "A Brief History of Holes"],
          "draw": list(SUBJECTS),
          "build_page": ["mortimer.html", "grudges.html"]}
NOUN = {"write": "my memoirs", "draw": "a drawing", "build_page": "my web page"}


def inv_value(st):
    return sum(n for n in st["inv"].values())


class HeuristicBrain:
    name = "heuristic"
    BORED_AT = 50  # market boredom at which he goes to the workshop

    def decide(self, view):
        st = view["state"]
        inv = st["inv"]
        until_rent = W.RENT_EVERY - (st["tick"] % W.RENT_EVERY)
        food = "worm" if inv["worm"] else "root" if inv["root"] else None
        if food and (st["fullness"] < 45 or (st["energy"] < 30 and st["fullness"] < W.FULL_ENOUGH)):
            return {"action": "eat", "good": food, "thought": f"Stomach rumbling. A {food}, then dignity."}
        if st["energy"] < 30:
            if not food and st["fullness"] < W.HUNGRY_BELOW and inv_value(st) == 0 and st["coins"] >= 4:
                return {"action": "buy", "trader": "pip", "good": "worm", "qty": 2,
                        "thought": "Reduced to buying worms from Pip. History will not record this."}
            return {"action": "rest", "thought": "Too tired to be clever. Lying down for strategic reasons."}
        rent_soon = until_rent <= 4 and st["coins"] < W.rent_due(st["tick"]) + st["debt"]
        if len((st.get("postbox") or {}).get("mail", [])) >= 3 and W.post_open(st):
            return {"action": "post", "thought": "A stack of letters. My public awaits."}
        c = st.get("commission")
        if c and inv.get(c["good"]):
            return {"action": "fill", "thought": f"A {c['good']} for {c['trader']}, at a premium. Patronage suits me."}
        if st["boredom"]["market"] >= self.BORED_AT and not rent_soon and not W.desk_locked(st):
            work = self._workshop(st)
            if work:
                return work
        if inv["crystal"] >= 1 and inv["pebble"] >= 2:
            return {"action": "craft", "recipe": "jewel", "thought": "A polished jewel beats a raw crystal."}
        if inv["pebble"] >= 4 and inv["root"] >= 2:
            return {"action": "craft", "recipe": "trinket", "thought": "Pebbles and roots become trinkets."}
        if not rent_soon and not W.desk_locked(st) and not inv.get("jewel") \
                and st["coins"] >= 3 * W.rent_due(st["tick"]) + W.unit_ask(st, "vole", "jewel") \
                and st["traders"]["vole"]["stock"].get("jewel", 0) > 0:
            return {"action": "buy", "trader": "vole", "good": "jewel", "qty": 1,
                    "thought": "A jewel for the shelf. A mole of means should look like one."}
        sell = self._best_sale(st, rent_soon or W.desk_locked(st))
        if sell and (sell[0] >= 14 or rent_soon):
            _, tid, g, n = sell
            return {"action": "sell", "trader": tid, "good": g, "qty": n, "price_pct": 1.0,
                    "thought": f"{g} sells best to {tid} right now."}
        layer = 3 if st["energy"] >= 60 else 2 if st["energy"] >= 40 else 1
        return {"action": "dig", "layer": layer, "thought": f"Back to digging layer {layer}."}

    @staticmethod
    def _best_sale(st, pressed=False):
        inv, best = st["inv"], None
        c = st.get("commission")
        for g, n in inv.items():
            keep = 2 if g == "worm" else (2 if g == "pebble" and inv["crystal"] else 0)
            if g in W.CURIOS and not pressed:
                keep = max(keep, 1 + (c is not None and c["good"] == g))  # one on the shelf, one for the order
            if n - keep < 1:
                continue
            for tid, cfg in W.TRADERS.items():
                if g in cfg["buys"] and st["traders"][tid]["mood"] >= 0.5:
                    value = W.unit_bid(st, tid, g) * (n - keep)
                    if best is None or value > best[0]:
                        best = (value, tid, g, n - keep)
        return best

    @staticmethod
    def _workshop(st):
        b = st["boredom"]
        tired_and_fresh = st["energy"] < 35 and b["read"] < 20
        if tired_and_fresh or min(b[k] for k in ("write", "draw", "build_page")) >= 50:
            return {"action": "read", "title": "A Treatise on Soil",
                    "thought": "Bored of everything. Reading about soil, ironically."}
        last_used = {k: max((i for i, r in enumerate(st["recent"]) if r == k), default=-1)
                     for k in ("write", "draw", "build_page")}
        kind = min(last_used, key=lambda k: (last_used[k], b[k]))  # the one he has neglected longest
        if st["energy"] < W.WORKSHOP[kind]["energy"]:
            return None
        mine = [p for p in st["projects"] if p["kind"] == kind]
        project = mine[-1] if mine else None
        if project and project["milestones"] >= 2 and len(st["projects"]) < W.MAX_OPEN_PROJECTS \
                and len(mine) < len(TITLES[kind]):
            project = None  # enough of that one; start the next
        extra, line = rule_piece(kind, st, project)
        a = {"action": kind, "content": line, "thought": f"Bored of the market. Back to {NOUN[kind]}."}
        a.update(extra)
        if project:
            a["project"] = project["id"]
        else:
            a["new_title"] = TITLES[kind][len(mine) % len(TITLES[kind])]
        if not st["interests"] and any(p["steps"] >= 3 for p in st["projects"]):
            fav = max(st["projects"], key=lambda p: p["steps"])
            a["interest"] = {"write": "writing", "draw": "drawing", "build_page": "web pages"}[fav["kind"]]
        return a
