"""Short plans (CR-16): one model call may add up to N-1 follow-up steps in "then".

The engine runs each follow-up on its own tick, only if its id is stable and still offered, so the
brain keeps plans short and simple: stable ids only, no new project without a title, nothing after a
step that would make later ids meaningless. With --steps 1 there is no plan and no hint.
"""
import re

from . import workshop

STABLE_ID = re.compile(r"^(d[1-3]|e[12]|r1|k1|p\d+|w0|a0|g0|ct|cj)$")  # CONTRACTS.md "Short plans"
REST_FROM = 70   # a planned rest at this energy or above is a wasted turn (median energy before a rest was 96)
FOLLOW_KEYS = ("choice", "content", "new_title", "title", "strokes", "block")
NEW = {"w0", "a0", "g0"}


def hint(steps, options):
    """One line for the per-tick message, only when the run allows plans."""
    if steps <= 1:
        return None
    stable = [o["id"] for o in options if STABLE_ID.match(o["id"])]
    if not stable:
        return None
    n = steps - 1
    return (f'You may plan ahead: add "then", a list of up to {n} follow-up step{"s" if n > 1 else ""}, '
            f'e.g. "then":[{{"choice":"d2"}}]. Follow-ups can only use these ids: {", ".join(stable)}. '
            'A workshop follow-up needs its own "content" (and "strokes" or "block" when drawing or building). '
            "Your thought covers the whole plan. Plan ahead whenever the next steps are plain (more digging, a meal, "
            "a rest, carrying on with one project): a plan of the full length saves you a lot of thinking. "
            "Do not plan a rest unless you will be worn out by then; carry on with work or digging instead. "
            "Leave out \"then\" only when you cannot tell what comes next.")


def tidy(reply, steps, energy=None):
    """Keep only follow-ups the engine can run; cut the plan at the first one it could not."""
    then = reply.pop("then", None)
    if steps <= 1 or not isinstance(then, list):
        return reply
    keep = []
    for step in then[:steps - 1]:
        if not isinstance(step, dict):
            break
        cid = str(step.get("choice", "")).strip()
        if not STABLE_ID.match(cid):
            break
        if cid == "r1" and energy is not None and energy >= REST_FROM:
            continue
        if cid in NEW and not str(step.get("new_title") or step.get("title") or "").strip():
            break
        s = {k: step[k] for k in FOLLOW_KEYS if k in step}
        s["choice"] = cid
        if "strokes" in s:
            s["strokes"] = workshop.sanitize_strokes(s["strokes"])
        if "block" in s:
            s["block"] = workshop.sanitize_block(s["block"])
        keep.append(s)
    if keep:
        reply["then"] = keep
    return reply
