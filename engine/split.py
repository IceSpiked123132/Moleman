#!/usr/bin/env python3
"""
Stage 2 gate report. Reads runs/<name>/ledger.jsonl only (CONTRACTS.md v1) and prints the
time split and the gate checks from docs/STAGE2_PLAN.md.

Usage: py engine/split.py runs/<name>
"""
import json
import os
import sys

WORKSHOP_ACTIONS = ("write", "draw", "build_page", "read")


def load(run_dir):
    with open(os.path.join(run_dir, "ledger.jsonl"), encoding="utf8") as f:
        return [json.loads(line) for line in f if line.strip()]


def daily_shares(lines):
    """Workshop share of non-care accepted ticks for each full 24-tick day."""
    days = {}
    for l in lines:
        if l["accepted"] and l["kind"] in ("market", "workshop"):
            d = days.setdefault(l["day"], [0, 0])
            d[l["kind"] == "workshop"] += 1
    full = {l["day"] for l in lines if l["tick"] % 24 == 23}
    return [round(w / (m + w), 2) for day, (m, w) in sorted(days.items()) if day in full and m + w]


def report(lines):
    acc = [l for l in lines if l["accepted"]]
    market = sum(1 for l in acc if l["kind"] == "market")
    workshop = sum(1 for l in acc if l["kind"] == "workshop")
    share = workshop / (market + workshop) if market + workshop else 0.0
    tried = sorted({l["action"].get("action") for l in acc if l["kind"] == "workshop"})
    steps = {}
    for l in acc:
        if l.get("project"):
            steps[l["project"]["id"]] = l["project"]["steps"]
    longest, run, prev = 0, 0, None
    for l in lines:
        name = l["action"].get("action")
        run = run + 1 if name == prev else 1
        prev = name
        longest = max(longest, run)
    empty = sum(1 for l in lines if l["thought"] == "(no thought given)")
    losses = 0  # buy then sell the same good at a loss within 3 ticks
    for i, l in enumerate(lines):
        if l["accepted"] and l["action"].get("action") == "buy":
            g = l["action"].get("good")
            for m in lines[i + 1:i + 4]:
                if m["accepted"] and m["action"].get("action") == "sell" and m["action"].get("good") == g \
                        and m.get("event") == "sold_at_loss":
                    losses += 1
                    break
    n = len(lines) or 1
    shares = daily_shares(lines)
    if len(shares) < 2:
        varies, varies_text = True, "under 2 full days, not judged"
    else:
        varies = len(set(shares)) > 1 and all(0.15 <= x <= 0.85 for x in shares)
        varies_text = "workshop " + ", ".join(f"{x:.0%}" for x in shares)
    days = max(1, -(-len(lines) // 24))
    ate_days = {l["day"] for l in acc if l["action"].get("action") == "eat"}
    energy_in = {"eat": 0, "rest": 0}
    for l in acc:
        if l["action"].get("action") in energy_in and l["deltas"]["energy"] > 0:
            energy_in[l["action"]["action"]] += l["deltas"]["energy"]
    checks = [
        ("Workshop share of non-care ticks", f"{share:.0%}", 0.20 <= share <= 0.60, "20% to 60%"),
        ("Workshop actions tried", f"{len(tried)} ({', '.join(tried) or 'none'})", len(tried) >= 2, "2 of 4"),
        ("Most steps on one project", str(max(steps.values(), default=0)), max(steps.values(), default=0) >= 3, "3+"),
        ("Longest run of the same action", str(longest), longest <= 6, "6 or fewer"),
        ("Empty thoughts", f"{empty} ({empty / n:.0%})", empty / n < 0.05, "under 5%"),
        ("Buy then sell at a loss within 3 ticks", str(losses), losses <= 2, "2 or fewer"),
        ("Days he ate at least once", f"{len(ate_days)} of {days}", len(ate_days) >= days, "every day"),
        ("Balance varies day to day", varies_text, varies, "differs, no day over 85% one side"),
        ("Energy from eating (not only rest)", str(energy_in["eat"]), energy_in["eat"] > 0, "above 0"),
    ]
    return {"ticks": len(lines), "market": market, "workshop": workshop,
            "care": sum(1 for l in acc if l["kind"] == "care"), "refused": len(lines) - len(acc),
            "checks": checks}


def main(argv=None):
    argv = argv if argv is not None else sys.argv[1:]
    if not argv:
        sys.exit(__doc__)
    r = report(load(argv[0]))
    print(f"{r['ticks']} ticks: market {r['market']}, workshop {r['workshop']}, care {r['care']}, refused {r['refused']}")
    print(f"{'Check':42} {'Value':44} {'Pass?':6} Target")
    for name, value, ok, target in r["checks"]:
        print(f"{name:42} {value:44} {'yes' if ok else 'NO':6} {target}")
    print("Not checked here: the smoke test, and whether 20 diary lines make Jonathan laugh.")
    return r


if __name__ == "__main__":
    main()
