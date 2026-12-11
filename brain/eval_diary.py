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
from brain import voice  # noqa: E402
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
    # Jonathan wants less market talk (2026-12-11), so this one is a ceiling, not a goal.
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
    return m


TARGETS = [  # (metric, label, test, target text)
    ("real_thought", "Ticks with a real thought", lambda v: v >= 0.95, "95%+"),
    ("wasted", "Wasted ticks (refused or impossible)", lambda v: v < 0.05, "under 5%"),
    ("loss_round_trips", "Round trips at a loss", lambda v: v == 0, "0"),
    ("banned_opener", "Thoughts with a banned opener", lambda v: v < 0.05, "under 5%"),
    ("distinct_openers", "Distinct first three words", lambda v: v >= 0.8, "80%+"),
    ("specific", "Thoughts with a concrete detail", lambda v: v >= 0.6, "60%+"),
    ("market_talk", "Thoughts about traders or prices", lambda v: v <= 0.3, "under 30%"),
    ("meta", "Thoughts naming machinery or stats", lambda v: v < 0.02, "under 2%"),
    ("days_with_meal", "Full days on which he ate", lambda v: v is None or v == 1.0, "every day"),
    ("meals", "Meals (rest is not his only energy)", lambda v: v > 0, "1+"),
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
    print(f"Time split: market {fmt(m['market_share'])}, workshop {fmt(m['workshop_share'])} (reported, no target)")
    sample = random.Random(0).sample([x for x in lines if not x.get("plan")], min(20, sum(1 for x in lines if not x.get("plan"))))
    print("\n20 random lines for the human read (does one in four make you smile?):")
    for x in sorted(sample, key=lambda x: x["tick"]):
        print(f"- t{x['tick']}: {x['thought']}")
    return 1 if strict and missed else 0


if __name__ == "__main__":
    sys.exit(main())
