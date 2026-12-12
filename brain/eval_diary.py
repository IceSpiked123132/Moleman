#!/usr/bin/env python3
"""Score a run's diary against the stage 2 targets (brain/stage2-voice-and-decisions.md, section 4).

Usage: py brain/eval_diary.py runs/<name>        (reads ledger.jsonl, contract v1)
Prints a table and exits 0. Add --strict to exit 1 when a target is missed.
"""
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from brain import soul, voice  # noqa: E402
from brain.checks import STOP, THINGS, meta_word, stat_talk, words  # noqa: E402

TRADER_WORDS = {"pip", "bram", "vole", "badger", "shrew"}
# Wasted = illegal or impossible (section 4). A single refused haggle is a fair gamble that lost, so it is
# reported on its own line; repeat haggles at the same trader are blocked by the world (refused_grudge).
WASTED = {"refused_invalid", "refused_tired", "refused_no_worm", "refused_no_food", "refused_mood", "refused_grudge"}
GOODS_WORDS = {"worm", "worms", "root", "roots", "pebble", "pebbles", "crystal", "fossil", "jewel", "trinket", "chair",
               "burrow", "rent", "soil", "chapter", "drawing", "page"}
MARKET_WORDS = {"price", "prices", "coin", "coins", "sell", "sold", "buy", "bought", "haggle", "haggled",
                "trader", "traders", "market", "stall", "stalls", "deal", "profit"}


def load(run_dir):
    with open(os.path.join(run_dir, "ledger.jsonl"), encoding="utf8") as f:
        return [json.loads(line) for line in f if line.strip()]


def score(lines):
    every = lines
    # Short plans (CR-16): follow-up lines repeat the plan's thought and made no call, so the voice
    # metrics only look at step 1. Waste, meals and the time split still count every line.
    lines = [x for x in every if not x.get("plan")]
    n = len(lines) or 1
    model = [x for x in lines if x["brain"] not in ("heuristic", "fallback")]
    thoughts = [x["thought"] for x in lines]
    real = [t for t in thoughts if t != "(no thought given)" and len(t) >= 20]
    m = {}
    m["ticks"] = len(lines)
    m["model_ticks"] = len(model)
    m["real_thought"] = len(real) / n
    m["wasted"] = sum(1 for x in every if x["event"] in WASTED) / (len(every) or 1)
    m["plan_steps"] = sum(1 for x in every if x.get("plan"))
    m["plans_stopped"] = sum(1 for x in every if x.get("plan_stopped"))
    m["wasted_list"] = [f"t{x['tick']} {x['event']}: {x['result']}" for x in every if x["event"] in WASTED]
    m["haggles_refused"] = sum(1 for x in every if x["event"] == "haggle_refused")
    m["haggles_repeated"] = repeated_haggles(every)
    m["loss_round_trips"] = sum(1 for x in every if x["event"] == "sold_at_loss")
    m["banned_opener"] = sum(1 for t in real if voice.banned_opener(t)) / (len(real) or 1)
    openers = [" ".join(words(t)[:3]) for t in real]
    m["distinct_openers"] = len(set(openers)) / (len(openers) or 1)
    titles = {w for x in lines if x.get("project") for w in words(x["project"]["title"]) if len(w) > 3}
    specific = 0
    for t in real:
        ws = set(words(t))
        if ws & (TRADER_WORDS | GOODS_WORDS | titles) or any(ch.isdigit() for ch in t):
            specific += 1
    m["specific"] = specific / (len(real) or 1)
    m["meta"] = sum(1 for t in real if meta_word(t) or stat_talk(t)) / (len(real) or 1)
    runs = {}
    for t in real:
        w = words(t)
        for g in {tuple(w[i:i + 3]) for i in range(len(w) - 2)}:
            if any(len(x) >= 4 and x not in STOP and x not in THINGS for x in g):
                runs[g] = runs.get(g, 0) + 1
    m["pet_phrases"] = sorted(((n, " ".join(g)) for g, n in runs.items() if n >= 4), reverse=True)[:5]
    # The owner wants less market talk (2026-12-11), so this one is a ceiling, not a goal.
    m["market_talk"] = sum(1 for t in real if set(words(t)) & (TRADER_WORDS | MARKET_WORDS)) / (len(real) or 1)
    kinds = [x["kind"] for x in every if x["kind"] in ("market", "workshop")]
    m["market_share"] = kinds.count("market") / (len(kinds) or 1)
    m["workshop_share"] = kinds.count("workshop") / (len(kinds) or 1)
    m["fallback"] = sum(1 for x in lines if x["brain"] == "fallback") / n
    # Needs gate (planner/PROPOSAL_NEEDS_AND_FEELINGS.md): he eats at least once every game day,
    # and rest is not his only energy source. Only full days count.
    days = {}
    for x in every:
        days.setdefault(x["day"], []).append(x)
    full = [d for d, xs in days.items() if len(xs) >= 24]
    m["days_with_meal"] = (sum(1 for d in full if any(x["event"] == "ate" for x in days[d])) / len(full)) if full else None
    ate = sum(1 for x in every if x["event"] == "ate")
    rested = sum(1 for x in every if x["event"] == "rested")
    m["meals"], m["rests"] = ate, rested
    m.update(score_soul(every))
    m.update(score_post(every))
    return m


def soul_arcs(every):
    """Each soul entry's arc, rebuilt from the ledger's nightly "soul" changes: {id: [(day, stage, text)]}."""
    arcs = {}
    for x in every:
        n = x.get("soul")
        for c in (n or {}).get("changes", []):
            arcs.setdefault(c["id"], []).append((n["day"], c["to"], c["text"]))
    return arcs


def score_post(every):
    """Visitor letters (soft gate, report only): visits, letters read, and days on which letters waited 6+ ticks
    and he never looked. Waiting needs the ledger's post_waiting count (Engine); without it only visits are counted."""
    days, visits, read = {}, 0, 0
    for x in every:
        d = days.setdefault(x.get("day", x["tick"] // 24), {"waited": 0, "visited": False})
        if (x.get("post_waiting") or 0) >= 1:
            d["waited"] += 1
        if x.get("event") == "post_read":
            d["visited"] = True
            visits += 1
            read += len(x.get("post_visit") or [])
    missed = sorted(k for k, d in days.items() if d["waited"] >= 6 and not d["visited"])
    return {"post_visits": visits, "post_read": read, "post_days_missed": missed,
            "post_known": any("post_waiting" in x for x in every)}


def score_soul(every):
    """Stage 3 soul gate (docs/PROPOSAL_SOUL.md): a thought reaches idea, and his diary mentions it afterwards."""
    if not any(x.get("soul") for x in every):
        return {"soul_ideas": None, "soul_in_diary": None, "soul_arcs": {}, "soul_because": 0}
    arcs = soul_arcs(every)
    keys = {c["id"]: c.get("key") for x in every for c in (x.get("soul") or {}).get("changes", [])}
    ideas, spoken = 0, 0
    for eid, arc in arcs.items():
        up = [d for d, stage, _ in arc if stage >= 3]
        if not up:
            continue
        ideas += 1
        texts = [t for _, stage, t in arc if stage >= 2]
        later = [x for x in every if x["day"] > up[0] and not x.get("plan")]
        idea_words = {soul.norm(w) for t in texts for w in words(t) if len(w) > 3 and w not in STOP and w not in soul.STOP}
        # his own words: a later thought shares two words with its wording, or names its subject while acting on it
        if any(len(idea_words & {soul.norm(w) for w in words(x["thought"])}) >= 2 or
               (x.get("because") == eid and soul.mentions(keys.get(eid), x["thought"])) for x in later):
            spoken += 1
    return {"soul_ideas": ideas, "soul_in_diary": (spoken / ideas) if ideas else 0.0, "soul_arcs": arcs,
            "soul_because": sum(1 for x in every if x.get("because"))}


def repeated_haggles(every):
    """Pushes at a trader who refused him less than 3 days before (launch check: Pip, 4 times in 7 days)."""
    last, n = {}, 0
    for x in every:
        a = x.get("action") or {}
        who, pct = a.get("trader"), a.get("price_pct", 1) or 1
        push = (a.get("action") == "sell" and pct > 1) or (a.get("action") == "buy" and pct < 1)
        if not (who and push):
            continue
        if who in last and x["tick"] - last[who] < 72:
            n += 1
        if x["event"] == "haggle_refused":
            last[who] = x["tick"]
    return n


TARGETS = [  # (metric, label, test, target text)
    ("real_thought", "Ticks with a real thought", lambda v: v >= 0.95, "95%+"),
    ("wasted", "Wasted ticks (refused or impossible)", lambda v: v < 0.05, "under 5%"),
    ("loss_round_trips", "Round trips at a loss", lambda v: v == 0, "0"),
    ("haggles_repeated", "Pushes within 3 days of a refusal there", lambda v: v == 0, "0"),
    ("banned_opener", "Thoughts with a banned opener", lambda v: v < 0.05, "under 5%"),
    ("distinct_openers", "Distinct first three words", lambda v: v >= 0.8, "80%+"),
    ("specific", "Thoughts with a concrete detail", lambda v: v >= 0.6, "60%+"),
    ("market_talk", "Thoughts about traders or prices", lambda v: v <= 0.3, "under 30%"),
    ("meta", "Thoughts naming machinery or stats", lambda v: v < 0.02, "under 2%"),
    ("days_with_meal", "Full days on which he ate", lambda v: v is None or v == 1.0, "every day"),
    ("meals", "Meals (rest is not his only energy)", lambda v: v > 0, "1+"),
    ("soul_ideas", "Thoughts that grew into an idea (soul)", lambda v: v is None or v >= 1, "1+"),
    ("soul_in_diary", "Ideas he later talks about in his diary", lambda v: v is None or v > 0, "some"),
]


def fmt(v):
    if v is None:
        return "n/a"
    return f"{v * 100:.0f}%" if isinstance(v, float) else str(v)


def main(argv=None):
    args = argv if argv is not None else sys.argv[1:]
    strict = "--strict" in args
    args = [a for a in args if a != "--strict"]
    if not args:
        print(__doc__)
        return 2
    lines = load(args[0])
    m = score(lines)
    print(f"{m['ticks'] + m['plan_steps']} ticks ({m['plan_steps']} plan follow-ups), {m['model_ticks']} by the model, fallback {fmt(m['fallback'])}")
    print(f"{'Metric':40} {'Value':>7}  {'Target':>9}  OK")
    missed = 0
    for key, label, ok, target in TARGETS:
        good = ok(m[key])
        missed += not good
        print(f"{label:40} {fmt(m[key]):>7}  {target:>9}  {'yes' if good else 'NO'}")
    if m["plan_steps"] or m["plans_stopped"]:
        print(f"Plan follow-ups run: {m['plan_steps']}, plans stopped early: {m['plans_stopped']} (reported, no target)")
    print(f"Haggles refused: {m['haggles_refused']} (a fair gamble, not counted as wasted)")
    if m["wasted_list"]:
        print("Wasted ticks:")
        for w in m["wasted_list"]:
            print(f"  {w}")
    if m["pet_phrases"]:
        print("Pet phrases (4+ thoughts): " + ", ".join(f'"{p}" x{n}' for n, p in m["pet_phrases"]))
    if m["post_visits"] or m["post_known"]:
        gap = (f", days letters waited 6+ ticks unread: {m['post_days_missed'] or 'none'} (soft gate: none)"
               if m["post_known"] else "")
        print(f"Post box: {m['post_visits']} visits, {m['post_read']} letters read{gap}")
    print(f"Time split: market {fmt(m['market_share'])}, workshop {fmt(m['workshop_share'])} (reported, no target)")
    if m["soul_arcs"]:
        names = {1: "lingering", 2: "notion", 3: "idea", 4: "belief", 0: "let go"}
        print(f"\nHis soul ({m['soul_because']} choices said which conviction they acted on):")
        for eid, arc in m["soul_arcs"].items():
            print(f"  {eid}: " + "  ->  ".join(f'day {d} {names[st]}: "{t}"' for d, st, t in arc))
    sample = random.Random(0).sample([x for x in lines if not x.get("plan")], min(20, sum(1 for x in lines if not x.get("plan"))))
    print("\n20 random lines for the human read (does one in four make you smile?):")
    for x in sorted(sample, key=lambda x: x["tick"]):
        print(f"- t{x['tick']}: {x['thought']}")
    return 1 if strict and missed else 0


if __name__ == "__main__":
    sys.exit(main())
