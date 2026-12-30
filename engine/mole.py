#!/usr/bin/env python3
"""
Mortimer the mole, stage 2: market, drivers (energy, mood, boredom), workshop and creator letters.

One tick = one action. Each tick the brain sees the world and returns one JSON action
(or an option id); the world (world.py) accepts or refuses it.
Brains:
  heuristic  rule brain in engine/heuristic.py, no key needed (smoke test, fallback)
  gemini     Google Gemini free tier (needs GEMINI_API_KEY)        -> brain/ package
  ollama     a free local model on your own computer (Ollama)      -> brain/ package
  claude     Anthropic API (needs ANTHROPIC_API_KEY, paid)         -> brain/ package
No pip installs needed.

Usage (from the repo root or engine/):
  py engine/mole.py --brain heuristic --ticks 240
  py engine/mole.py --brain ollama --ticks 48 --run second
  py engine/mole.py --run second --message "I saw a train today. Have you ever seen one?"
  py engine/split.py runs/second

Files go to runs/<name>/ at the repo root: state.json, ledger.jsonl, diary.md, inbox.txt, projects/.
Shapes are in CONTRACTS.md (v1).
"""
import argparse
import copy
import json
import os
import random
import re
import shutil
import sys
import time

ENGINE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(ENGINE)
sys.path.insert(0, ENGINE)
sys.path.insert(1, ROOT)
import world as W  # noqa: E402
from heuristic import HeuristicBrain  # noqa: E402

DEFAULT_RUNS = os.path.join(ROOT, "runs")


def make_brain(args):
    if args.brain == "heuristic":
        return HeuristicBrain()
    import brain  # the Brain role's package, see CONTRACTS.md "Brain interface"
    kw = {"steps": args.steps} if args.steps > 1 else {}   # 1 is the default; older brains lack the keyword
    return brain.make_brain(args.brain, model=args.model, max_calls=args.max_calls,
                            delay=args.delay, base_url=args.base_url, **kw)


# ---------------------------------------------------------------- inbox
def read_postbox(path):
    """Visitor letters the runner approved: runs/<name>/postbox.jsonl, one JSON object a line. Bad lines are skipped."""
    out = []
    try:
        with open(path, encoding="utf8") as f:
            for raw in f:
                try:
                    out.append(json.loads(raw))
                except ValueError:
                    continue
    except OSError:
        pass
    return out


def read_inbox(path, already_read):
    """Creator letters: runs/<name>/inbox.txt, one message per line. Returns unread lines."""
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf8") as f:
        lines = f.read().splitlines()
    return lines[already_read:]


def post_letter(path, text):
    with open(path, "a", encoding="utf8") as f:
        f.write(W.clean_text(text, 2000) + "\n")


# ---------------------------------------------------------------- one tick
MAX_STEPS = 3   # --steps cap: the model call plus at most 2 follow-ups (CR-16)
# Follow-ups may use only ids that mean the same thing every tick. Sell/buy ids shift, so they stop the plan.
STABLE_ID = re.compile(r"^(d[1-3]|e[12]|r1|k1|p\d+|w0|a0|g0|ct|cj|po)$")
FOLLOW_KEYS = ("choice", "content", "new_title", "title", "strokes", "block")

# ---------------------------------------------------------------- the soul (CR-17): Brain-owned, the engine stores it
SOUL_ENTRIES, SOUL_TEXT, SOUL_NIGHT, SOUL_BYTES = 16, 160, 240, 16 * 1024
STAGE_NAMES = {0: "gone", 1: "a lingering thought", 2: "a notion", 3: "an idea", 4: "a belief"}


def rule_reflect():
    """brain.soul.rule_reflect, or None while the Brain package has no soul yet."""
    try:
        from brain import soul
        return soul.rule_reflect
    except ImportError:
        return None


def check_soul(soul):
    """Light checks on what a reflection returns. Returns the cleaned soul, or None to keep the old one."""
    if not isinstance(soul, dict) or not isinstance(soul.get("entries", []), list):
        return None
    soul = copy.deepcopy(soul)
    if len(soul.get("entries", [])) > SOUL_ENTRIES:
        return None
    for group in ("entries", "faded"):
        for e in soul.get(group, []) or []:
            if isinstance(e, dict) and "text" in e:
                e["text"] = W.clean_text(str(e["text"]), SOUL_TEXT)
    for n in soul.get("nights", []) or []:
        if isinstance(n, dict) and "line" in n:
            n["line"] = W.clean_text(str(n["line"]), SOUL_NIGHT)
    try:
        if len(json.dumps(soul)) >= SOUL_BYTES:
            return None
    except (TypeError, ValueError):
        return None
    return soul


def held_ids(st):
    """Ids of soul entries at stage 2 or more (notion, idea, belief): the ones a choice may say it acts on."""
    soul = st.get("soul") if isinstance(st.get("soul"), dict) else {}
    return {e.get("id") for e in soul.get("entries", []) or [] if isinstance(e, dict) and (e.get("stage") or 0) >= 2}
class Runner:
    def __init__(self, st, brain, brain_name, run_dir=None, steps=1, articles=None):
        self.st, self.brain, self.brain_name, self.dir = st, brain, brain_name, run_dir
        self.articles = articles          # a callable (state, rng) -> offer or None, or None for no real articles
        self.steps = max(1, min(MAX_STEPS, int(steps)))
        self.fallback = HeuristicBrain()
        self.today = []          # this day's ledger lines, for the night's reflection
        if run_dir and "recent" not in (st.get("postbox") or {}):   # once: letters he read before he could remember them
            W.recall_old(st, read_postbox(os.path.join(run_dir, "ledger.jsonl")))
        if run_dir and "asks" not in (st.get("postbox") or {}):     # once: what they asked him to look up
            W.ask_old(st, read_postbox(os.path.join(run_dir, "ledger.jsonl")))

    def _day_lines(self, day):
        """That day's ledger lines: the run's ledger file (earlier processes wrote most of the day: live runs are
        4 ticks at a time), plus this process's lines not in the file yet, sorted by tick (CR-24)."""
        lines = []
        if self.dir:
            try:
                with open(os.path.join(self.dir, "ledger.jsonl"), encoding="utf8") as f:
                    lines = [x for x in map(json.loads, filter(str.strip, f)) if x.get("day") == day]
            except (OSError, ValueError):
                lines = []
        have = {x.get("tick") for x in lines}
        lines += [x for x in self.today if x["day"] == day and x["tick"] not in have]
        return sorted(lines, key=lambda x: x.get("tick", 0))

    def night(self):
        """Before the first tick of a new day, the brain reflects on the day that ended (CR-17).
        Returns {"day", "changes", "night"} for the ledger line, or None."""
        st = self.st
        day = st["tick"] // W.TICKS_PER_DAY
        soul = st.get("soul") if isinstance(st.get("soul"), dict) else {}
        if st["tick"] == 0 or st["tick"] % W.TICKS_PER_DAY or (soul.get("day") or 0) >= day:
            return None
        fallback = rule_reflect()
        own = getattr(self.brain, "reflect", None)
        fn = own or fallback
        if fn is None:
            return None
        view = {"state": copy.deepcopy(st), "day": day, "lines": self._day_lines(day)}
        try:
            r = fn(view)
        except StopIteration:
            raise
        except Exception as e:   # a broken night must not stop his life: the rule night runs instead
            if fallback is None or fn is fallback:
                print(f"night for day {day} failed ({type(e).__name__}), skipped", file=sys.stderr)
                return None
            print(f"reflect failed ({type(e).__name__}), rule night for day {day}", file=sys.stderr)
            try:
                r = fallback(view)
            except StopIteration:
                raise
            except Exception as e2:
                print(f"rule night for day {day} failed too ({type(e2).__name__}), skipped", file=sys.stderr)
                return None
        new = check_soul(r.get("soul")) if isinstance(r, dict) else None
        if new is None:
            print(f"night for day {day} returned a soul that failed the checks, kept the old one", file=sys.stderr)
            return None
        st["soul"] = new
        changes = r.get("changes") if isinstance(r.get("changes"), list) else []
        night = r.get("night")
        return {"day": day, "changes": changes, "night": W.clean_text(night, SOUL_NIGHT) if night else None}

    def _article(self):
        """The article on offer for this decision (brain/articles.py); never raises."""
        try:
            return self.articles(self.st, random.Random(self.st["seed"] * 7919 + self.st["tick"]))
        except Exception:
            return None

    def _next_step(self):
        """The next follow-up step of the current plan, if it is still offered. Else drop the plan.
        Returns (step or None, reason the plan stopped or None)."""
        plan = self.st.get("plan")
        if not plan:
            return None, None
        if not plan["steps"]:
            self.st["plan"] = None
            return None, None
        step = plan["steps"].pop(0)
        cid = str(step.get("choice", "")).strip()
        offered = {o["id"] for o in W.options(self.st)}
        if not STABLE_ID.match(cid):
            reason = f"{cid or 'step'} is not a stable option id"
        elif cid not in offered:
            reason = f"{cid} is no longer offered"
        else:
            return step, None
        self.st["plan"] = None
        return None, reason

    def tick(self):
        """Run one tick. Returns the ledger line (CONTRACTS.md v1). Raises StopIteration to stop."""
        st = self.st
        rng = random.Random(st["seed"] * 100000 + st["tick"])
        night = self.night()
        letters = []
        private_read = []
        because = None
        step, stopped = self._next_step()
        if step is not None:          # a follow-up step of his plan: no model call, no new letters
            plan = st["plan"]
            plan["step"] += 1
            a = {k: step[k] for k in FOLLOW_KEYS if k in step}
            used, th, step_no = plan["brain"], plan["thought"], plan["step"]
            if not plan["steps"]:
                st["plan"] = None
        else:
            if self.dir:
                unread = read_inbox(os.path.join(self.dir, "inbox.txt"), st["inbox_read"])
                st["inbox_read"] += len(unread)
                letters = W.deliver_letters(st, unread)
                W.set_postbox(st, read_postbox(os.path.join(self.dir, "postbox.jsonl")))
                shown, private_read = W.deliver_private(st, read_postbox(os.path.join(self.dir, "private.jsonl")))
                letters = letters + shown
            st["offer"] = self._article() if self.articles else None
            view = {"state": copy.deepcopy(st), "observation": W.observe(st), "options": W.options(st)}
            used = self.brain_name
            try:
                a = self.brain.decide(view)
            except StopIteration:
                raise
            except Exception as e:  # a failed model call: the rule brain covers this tick
                if isinstance(self.brain, HeuristicBrain):
                    raise
                print(f"brain failed ({type(e).__name__}), rule brain covers tick {st['tick']}", file=sys.stderr)
                a, used = self.fallback.decide(view), "fallback"
            if not isinstance(a, dict):
                a = {}
            th = W.clean_text(a.get("thought", ""), 240)
            if len(th) < 12:
                th = "(no thought given)"
                st["blank"] += 1
            step_no = 1
            if used != "fallback" and isinstance(a.get("because"), str) and a["because"] in held_ids(st):
                because = a["because"]
            then = a.get("then") if isinstance(a.get("then"), list) else []
            then = [x for x in then if isinstance(x, dict)][:self.steps - 1]
            st["plan"] = {"brain": used, "thought": th, "step": 1, "of": 1 + len(then),
                          "steps": [{k: x[k] for k in FOLLOW_KEYS if k in x} for x in then]} if then else None
            if a.get("note"):
                st["memory"] = (st["memory"] + [W.clean_text(a["note"], 160)])[-20:]
            st["thoughts"] = (st["thoughts"] + [th[:200]])[-20:]
        out = W.execute(st, rng, a)
        st["offer"] = None            # an article is on offer for one decision only
        if not out["accepted"] and st["plan"]:
            st["plan"] = None         # a refused step ends the plan; the next tick asks the brain again
            stopped = "a step was refused"
        st["last"] = (st["last"] + [out["result"]])[-6:]
        t = st["tick"]
        line = {
            "v": W.CONTRACT_VERSION, "tick": t, "day": t // W.TICKS_PER_DAY + 1, "brain": used,
            "step": step_no, "plan": step_no > 1, "plan_stopped": stopped,
            "because": because, "soul": night,
            "choice": a.get("choice"), "action": out["action"], "thought": th,
            "accepted": out["accepted"], "event": out["event"], "result": out["result"], "kind": out["kind"],
            "project": out["project"], "interest": out["interest"],
            "reading": st["reading"][-1] if st["reading"] and st["reading"][-1].get("url") and st["reading"][-1]["tick"] == t else None,
            "letters": letters,
            "letters_from": "benefactor" if letters else None, "private_read": private_read, "post_visit": out["post_visit"],
            "post_replies": out["post_replies"], "post_kept": out["post_kept"], "post_let_go": out["post_let_go"], "post_waiting": len(W.postbox(st)["mail"]),
            "coins": st["coins"], "debt": st["debt"], "energy": st["energy"],
            "fullness": st["fullness"], "feelings": dict(st["feelings"]),
            "mood": round(st["mood"], 1), "boredom": dict(st["boredom"]),
            "mood_delta": out["deltas"]["mood"], "mood_causes": out["mood_causes"],
            "deltas": out["deltas"], "net_worth": W.net_worth(st),
        }
        line["world"] = W.step_world(st, rng)
        self.today = [x for x in self.today if x["day"] == line["day"]] + [line]
        if self.dir and out["project"]:
            if out["project"]["content"]:
                self._save_project_line(out["project"], t)
            self._save_project_json(out["project"])
        return line

    def _save_project_json(self, p):
        """runs/<name>/projects/<id>.json: the project as the viewer needs it, rewritten after each step."""
        proj = W.find_project(self.st, p["id"]) or next((q for q in self.st.get("finished_work", []) if q["id"] == p["id"]), None)
        if not proj:
            return
        d = os.path.join(self.dir, "projects")
        os.makedirs(d, exist_ok=True)
        path = os.path.join(d, f"{p['id']:03d}.json")
        doc = {"v": W.CONTRACT_VERSION, **{k: v for k, v in proj.items() if k != "next_milestone_at"}}
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf8") as f:
            json.dump(doc, f)
        os.replace(tmp, path)

    def _save_project_line(self, p, t):
        d = os.path.join(self.dir, "projects")
        os.makedirs(d, exist_ok=True)
        slug = re.sub(r"[^a-z0-9]+", "-", p["title"].lower()).strip("-")[:40] or "untitled"
        path = os.path.join(d, f"{p['id']:03d}-{slug}.md")
        new = not os.path.exists(path)
        with open(path, "a", encoding="utf8") as f:
            if new:
                f.write(f"# {p['title']}\n\n{p['kind'].replace('_', ' ')} project #{p['id']}, by Mortimer\n\n")
            f.write(f"- t{t}: {p['content']}\n")


def night_line(n):
    """The diary line for a night: what he made of the day, and what moved on his mind."""
    bits = []
    for c in n.get("changes") or []:
        if not isinstance(c, dict):
            continue
        a, b, text = c.get("from", 0), c.get("to", 0), W.clean_text(str(c.get("text") or c.get("was") or ""), SOUL_TEXT)
        if a == 0:
            bits.append(f'new on his mind: "{text}"')
        elif b == 0:
            bits.append(f'let go of "{text}"' + (f" ({c['why']})" if c.get("why") else ""))
        elif b > a:
            bits.append(f'{STAGE_NAMES.get(a, "a thought")} became {STAGE_NAMES.get(b, "more")}: "{text}"')
        else:
            bits.append(f'"{text}" is only {STAGE_NAMES.get(b, "a thought")} again'
                        + (f" ({c['why']})" if c.get("why") else ""))
    said = n.get("night") or "(a quiet night)"
    return f"- Day {n['day']}, night: {said}" + (f" [{'; '.join(bits)}]" if bits else "") + "\n"


def diary_line(line):
    if line.get("soul"):
        return night_line(line["soul"]) + _tick_line(line)
    return _tick_line(line)


def _tick_line(line):
    mark = "" if line["accepted"] else " (refused)"
    extra = ""
    if line["letters"]:
        extra += " Letter: " + " / ".join(f'"{t}"' for t in line["letters"]) + "."
    if line["project"] and line["project"]["content"]:
        extra += f" Work: \"{line['project']['content']}\""
    if line["interest"]:
        extra += f" New interest: {line['interest']}."
    who = " (fallback brain)" if line["brain"] == "fallback" else ""
    said = "" if line.get("plan") else line["thought"] + " "   # a follow-up step has no thought of its own
    if line.get("plan_stopped"):
        extra += f" Plan dropped: {line['plan_stopped']}."
    return (f"- Day {line['day']}, t{line['tick']}{who}: {said}[{line['result']}{mark}] "
            f"(energy {line['energy']}, full {round(line['fullness'])}, joy {round(line['feelings']['joy'])}, "
            f"calm {round(line['feelings']['calm'])}, wonder {round(line['feelings']['wonder'])}){extra}\n")


# ---------------------------------------------------------------- main loop
def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--brain", choices=["heuristic", "gemini", "ollama", "claude"], default="heuristic")
    p.add_argument("--model", default=None, help="override the default model name for the chosen brain")
    p.add_argument("--delay", type=float, default=None, help="seconds to wait after each LLM call")
    p.add_argument("--base-url", default=None)
    p.add_argument("--ticks", type=int, default=None, help="ticks to run (default 240, or 0 with --message)")
    p.add_argument("--run", default="default")
    p.add_argument("--runs-dir", default=DEFAULT_RUNS)
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--fresh", action="store_true", help="delete the run folder and start over")
    p.add_argument("--steps", type=int, default=1,
                   help=f"actions per model call: 1 = one, up to {MAX_STEPS} lets him follow a short plan")
    p.add_argument("--articles", choices=["auto", "on", "off"], default="auto",
                   help="real Simple English Wikipedia articles to read: auto = on with a model brain, off with the rule brain")
    p.add_argument("--max-calls", type=int, default=100, help="hard cap on LLM calls this run")
    p.add_argument("--message", default=None, help="post a letter from you; he reads it as news on his next tick")
    args = p.parse_args(argv)

    d = os.path.join(args.runs_dir, args.run)
    if args.fresh and os.path.isdir(d):
        shutil.rmtree(d)
    os.makedirs(d, exist_ok=True)
    if args.message:
        post_letter(os.path.join(d, "inbox.txt"), args.message)
        print("Letter posted. He will read it on his next tick.")
    ticks = args.ticks if args.ticks is not None else (0 if args.message else 240)
    sp = os.path.join(d, "state.json")
    if os.path.exists(sp):
        with open(sp) as f:
            st = W.upgrade_state(json.load(f))
    else:
        st = W.new_state(args.seed)
    try:   # the neighbours' own lives (brain/neighbours.py writes folk.json); missing or broken = the usual rule-based ones
        with open(os.path.join(d, "folk.json"), encoding="utf8") as f:
            W.set_folk(st, json.load(f))
    except (OSError, ValueError):
        pass
    arts = None
    if args.articles == "on" or (args.articles == "auto" and args.brain != "heuristic"):
        try:
            from brain import articles as _a
            arts = _a.pick
        except ImportError:
            arts = None
    runner = Runner(st, make_brain(args), args.brain, d, steps=args.steps, articles=arts)

    end = st["tick"] + ticks
    with open(os.path.join(d, "ledger.jsonl"), "a") as ledger, open(os.path.join(d, "diary.md"), "a") as diary:
        while st["tick"] < end:
            st["wall"] = time.strftime("%Y-%m-%d", time.gmtime())   # real day: the Deep Stream brings one bottle a day
            try:
                line = runner.tick()
            except StopIteration as e:
                print("Stopped:", e)
                break
            line["ts"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())   # real time the tick was written
            ledger.write(json.dumps(line) + "\n")
            diary.write(diary_line(line))
            tmp = sp + ".tmp"
            with open(tmp, "w") as f:
                json.dump(W.saveable(st), f)
            os.replace(tmp, sp)
            if st["tick"] % W.TICKS_PER_DAY == 0:
                print(f"Day {st['tick'] // W.TICKS_PER_DAY} done: coins {st['coins']}, debt {st['debt']}, "
                      f"net worth {W.net_worth(st)}, mood {round(st['mood'])}")
    split = W.time_split(st)
    print(f"Time split (non-care ticks): market {round(split['market'] * 100)}%, "
          f"workshop {round(split['workshop'] * 100)}%. Refused actions: {st['attention'].get('refused', 0)}.")
    print(f"Projects: {len(st['projects'])}, milestones {sum(p['milestones'] for p in st['projects'])}. "
          f"Interests: {', '.join(i['name'] for i in st['interests']) or 'none yet'}.")
    print(f"Ticks with no thought: {st['blank']}")
    print(f"Finished at tick {st['tick']}. Net worth {W.net_worth(st)}. Files in {d}/")
    return st


if __name__ == "__main__":
    main()
