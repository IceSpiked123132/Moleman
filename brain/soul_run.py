#!/usr/bin/env python3
"""Run Mortimer with his soul before the engine carries it natively (Brain harness for Engine CR-17).

    py brain/soul_run.py --brain claude --ticks 240 --run soul1 --fresh --steps 2 --max-calls 400
    py brain/soul_run.py --brain heuristic --ticks 240 --run soulsmoke --fresh
    py brain/eval_diary.py runs/soul1

Same flags as engine/mole.py; it runs the engine's own loop unchanged and adds only what CR-17 asks the engine for:
- state["soul"], kept in state.json across restarts;
- once a game day, before the first tick of the next day, the brain's night: brain.reflect(view), or
  brain.soul.rule_reflect(view) for the rule brain and when reflect fails with anything but the call budget;
- ledger "because" (the soul entry a model call said it acts on) and "soul" (the night's changes, on the first
  line of the new day), and a diary line for the night.
Nothing in engine/ is changed. Once the engine has CR-17, use engine/mole.py and retire this file.
"""
import copy
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "engine"))
sys.path.insert(1, ROOT)
import mole  # noqa: E402
import world as W  # noqa: E402
from brain import soul  # noqa: E402


class Tagging:
    """Wraps a brain so the runner can read the last reply's "because"."""

    def __init__(self, inner):
        self.inner, self.last = inner, None

    def decide(self, view):
        self.last = self.inner.decide(view)
        return self.last

    def reflect(self, view):
        fn = getattr(self.inner, "reflect", None)
        return fn(view) if fn else soul.rule_reflect(view)


class SoulRunner(mole.Runner):
    def __init__(self, st, brain, brain_name, run_dir=None, steps=1, articles=None):
        super().__init__(st, Tagging(brain), brain_name, run_dir, steps, articles)
        self.today = []

    def day_lines(self, day):
        mine = [x for x in self.today if x["day"] == day]
        if mine or not self.dir:
            return mine
        try:
            with open(os.path.join(self.dir, "ledger.jsonl"), encoding="utf8") as f:
                return [x for x in map(json.loads, filter(str.strip, f)) if x.get("day") == day]
        except OSError:
            return []

    def night(self):
        st = self.st
        day = st["tick"] // W.TICKS_PER_DAY      # the day that just ended
        if st["tick"] == 0 or st["tick"] % W.TICKS_PER_DAY or soul.soul_of(st)["day"] >= day:
            return None
        view = {"state": copy.deepcopy(st), "day": day, "lines": self.day_lines(day)}
        try:
            r = self.brain.reflect(view)
        except StopIteration:
            raise
        except Exception as e:   # a broken night must not stop his life: the rules still run
            print(f"reflect failed ({type(e).__name__}: {e}), rule night for day {day}", file=sys.stderr)
            r = soul.rule_reflect(view)
        st["soul"] = r["soul"]
        return {"day": day, "changes": r["changes"], "night": r["night"]}

    def tick(self):
        night = self.night()
        self.brain.last = None
        line = super().tick()
        a = self.brain.last
        line["because"] = a.get("because") if a and line["step"] == 1 and line["brain"] != "fallback" else None
        line["soul"] = night
        self.today = [x for x in self.today if x["day"] == line["day"]] + [line]
        return line


def night_text(n):
    bits = []
    for c in n["changes"]:
        if c["from"] == 0:
            bits.append(f'new on his mind: "{c["text"]}"')
        elif c["to"] == 0:
            bits.append(f'let go of "{c["text"]}" ({c["why"]})')
        elif c["to"] > c["from"]:
            bits.append(f'{soul.A[c["from"]]} became {soul.A[c["to"]]}: "{c["text"]}"')
        else:
            bits.append(f'"{c["was"]}" is only {soul.A[c["to"]]} again ({c["why"]})')
    said = n["night"] or "(a quiet night)"
    return f"- Day {n['day']}, night: {said}" + (f" [{'; '.join(bits)}]" if bits else "") + "\n"


_diary = mole.diary_line


def diary_line(line):
    return (night_text(line["soul"]) if line.get("soul") else "") + _diary(line)


def arcs(st):
    s = soul.soul_of(st)
    out = []
    for e in sorted(s["entries"], key=lambda e: (-e["stage"], e["born"])):
        out.append(f"{e['id']} ({soul.STAGES[e['stage']]}, about {e.get('word') or e['key']}):")
        out += [f"  day {a['day']}: {soul.STAGES[a['stage']]:17} \"{a['text']}\"" for a in e["arc"]]
    for f in s.get("faded", []):
        out.append(f"{f['id']} let go on day {f['day']} ({f['why']}): \"{f['text']}\"")
    return out


def main(argv=None):
    mole.Runner = SoulRunner
    mole.diary_line = diary_line
    st = mole.main(argv)
    print("\nOn his mind:" if st.get("soul") else "\nNo nights yet, so nothing on his mind.")
    for ln in arcs(st):
        print(ln)
    return st


if __name__ == "__main__":
    main()
